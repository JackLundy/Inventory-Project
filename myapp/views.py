from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .forms import TimesheetForm
from .models import TimesheetEntry, Location, WorkType, TimesheetLocationBlock, TimesheetLocationWorkHours, WeekLock
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth import authenticate, login as auth_login
from django.contrib.auth.models import User
from datetime import datetime, timedelta
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from .serializers import TimesheetEntrySerializer
from .sortmybooks import push_weekly_payroll, get_jobs, get_nominals
from dashboard.models import Job
from decimal import Decimal

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_timesheetentry(request):
    # Default to current week, but allow custom date range
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')

    if date_from and date_to:
        entries = TimesheetEntry.objects.filter(
            date__range=[date_from, date_to]
        ).order_by('-submitted_at')
    else:
        # Default to last 7 days
        week_ago = datetime.now().date() - timedelta(days=7)
        entries = TimesheetEntry.objects.filter(
            date__gte=week_ago
        ).order_by('-submitted_at')

    serializer = TimesheetEntrySerializer(entries, many=True)
    return Response({
        'count': entries.count(),
        'date_from': date_from or str(week_ago),
        'date_to': date_to or str(datetime.now().date()),
        'entries': serializer.data
    })


def parse_time(hour, minute, ampm):
    try:
        time_str = f"{hour}:{minute} {ampm}"
        return datetime.strptime(time_str, "%I:%M %p").time()
    except (ValueError, TypeError):
        return None

@login_required
def index(request):
    if request.method == 'POST':
        form = TimesheetForm(request.POST)
        if form.is_valid():
            # Calculate total hours from time selection
            total_shift_hours = float(request.POST.get('hours_worked') or 0)

            # Calculate total hours across all location blocks
            total_block_hours = 0
            block_index = 1
            while True:
                job_id = request.POST.get(f'loc_block_{block_index}_job')
                if not job_id:
                    break
                for wt in WorkType.objects.filter(is_active=True):
                    hrs_val = request.POST.get(f'loc_block_{block_index}_wt_{wt.id}')
                    if hrs_val:
                        try:
                            total_block_hours += float(hrs_val)
                        except ValueError:
                            pass
                block_index += 1

            # Check if hours match
            if total_block_hours > 0 and round(total_block_hours, 2) != round(total_shift_hours, 2):
                messages.error(
                    request,
                    f'Hours mismatch — your shift was {total_shift_hours}h but '
                    f'your work type hours add up to {total_block_hours}h. '
                    f'Please make sure they match before submitting.'
                )
                return render(request, 'timesheet/index.html', {
                    'form': form,
                    'in_progress_jobs': Job.objects.filter(status__in=['in_progress', 'confirmed', 'snag_stage']).order_by('customer_name'),
                })
            entry = form.save(commit=False)
            entry.employee = request.user

            entry.start_time = parse_time(
                request.POST.get('start_hour'),
                request.POST.get('start_min'),
                request.POST.get('start_ampm')
            )
            entry.end_time = parse_time(
                request.POST.get('end_hour'),
                request.POST.get('end_min'),
                request.POST.get('end_ampm')
            )

            entry.save()

            subsistence = request.POST.get('subsistence_filled')
            entry.subsistence_filled = True if subsistence == 'yes' else False
            entry.save()

            # Save split work type hours
            for wt in WorkType.objects.filter(is_active=True):
                split_val = request.POST.get(f'split_hours_{wt.id}')
                # stored for future use if needed

            # Save location blocks
            block_index = 1
            while True:
                job_id = request.POST.get(f'loc_block_{block_index}_job')
                if not job_id:
                    break
                try:
                    job = Job.objects.get(id=job_id)

                    block = TimesheetLocationBlock.objects.create(
                        entry=entry,
                        location=None,
                        job=job
                    )
                    # Save work hours for this block
                    block_total_hours = 0
                    for wt in WorkType.objects.filter(is_active=True):
                        hrs_val = request.POST.get(f'loc_block_{block_index}_wt_{wt.id}')
                        if hrs_val:
                            try:
                                hrs = float(hrs_val)
                                TimesheetLocationWorkHours.objects.create(
                                    block=block,
                                    work_type=wt,
                                    hours=hrs
                                )
                                block_total_hours += hrs
                            except ValueError:
                                pass
                    if block_total_hours > 0:
                        job.man_hours_worked = (job.man_hours_worked or Decimal('0')) + Decimal(str(block_total_hours))
                        job.save()

                except Job.DoesNotExist:
                    pass
                block_index += 1

            messages.success(request, 'Timesheet submitted successfully!')
            return redirect('dashboard-index')
    else:
        form = TimesheetForm()

    recent_entries = TimesheetEntry.objects.filter(
        employee=request.user
    ).order_by('-date')[:5]

    in_progress_jobs = Job.objects.filter(status__in=['in_progress', 'confirmed', 'snag_stage']).order_by('customer_name')


    return render(request, 'timesheet/index.html', {
        'form': form,
        'recent_entries': recent_entries,
        'in_progress_jobs': in_progress_jobs, 
    })



def staff(request):
    return render(request, 'dahsboard/staff.html')



def login(request):
    form = AuthenticationForm()
    if request.method == 'POST':
        form = AuthenticationForm(data=request.POST)
        if form.is_valid():
            user = form.get_user()
            auth_login(request, user)
            return redirect('dashboard-index')
        else:
            messages.error(request, 'Invalid username or password')
    
    return render(request, 'user/login.html', {'form': form})


@login_required
def recent_entries(request):
    thirty_days_ago = datetime.now().date() - timedelta(days=30)
    entries = TimesheetEntry.objects.filter(
        employee=request.user,
        date__gte=thirty_days_ago
    ).order_by('-date')

    # Tag each entry with lock status
    for entry in entries:
        entry.is_locked = WeekLock.is_locked(entry.date)

    return render(request, 'timesheet/recent_entries.html', {'entries': entries})


@login_required
def delete_entry(request, entry_id):
    entry = get_object_or_404(TimesheetEntry, id=entry_id, employee=request.user)
    
    if WeekLock.is_locked(entry.date):
        messages.error(request, 'This week is locked and cannot be edited.')
        return redirect('recent-entries')
    
    if request.method == 'POST':
        entry.delete()
        messages.success(request, 'Entry deleted successfully.')
    return redirect('recent-entries')

@login_required
def update_entry(request, entry_id):
    entry = get_object_or_404(TimesheetEntry, id=entry_id, employee=request.user)
    
    if WeekLock.is_locked(entry.date):
        messages.error(request, 'This week is locked and cannot be edited.')
        return redirect('recent-entries')
    
    if request.method == 'POST':
        form = TimesheetForm(request.POST, instance=entry)
        if form.is_valid():
            form.save()
            messages.success(request, 'Entry updated successfully.')
            return redirect('recent-entries')
    else:
        form = TimesheetForm(instance=entry)
    return render(request, 'timesheet/update_entry.html', {
        'form': form,
        'entry': entry
    })


@login_required
def push_payroll(request):
    if not request.user.is_staff:
        return redirect('dashboard')

    result = None

    if request.method == 'POST':
        week_end = datetime.now().date()
        week_start = week_end - timedelta(days=6)

        # Hourly rates per employee — you'll want to store these in DB later
        hourly_rates = {
            'Admin': 18.00,
            # add your employees here
        }

        # Your payroll nominal ID from SortMyBooks nominal/list
        nominal_id = 12345  # replace with real ID

        result = push_weekly_payroll(
            week_start, week_end, hourly_rates, nominal_id
        )
        messages.success(request, f'Payroll pushed for {len(result)} employees')

    return render(request, 'dashboard/push_payroll.html', {'result': result})