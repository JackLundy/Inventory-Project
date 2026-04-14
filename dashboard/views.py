from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required
from .models import Product, Order, Job, JobItem, MaterialCalculation, CalculationJob, CalculationItem, JobType, CalculationManualItem, JobPhoto, PreInstallSurvey, SurveyAnswer, SurveyQuestion, FinalCalculationItem
from .forms import ProductForm, OrderForm, CSVUploadForm, JobForm, PreInstallSurveyForm
from django.contrib.auth.models import User
from django.contrib import messages
import csv
from django.db import transaction
from django.db.models import F
import requests
import os
from django.utils import timezone
from decimal import Decimal



# Create your views here.


@login_required
def product_upload(request):
    if request.method == "POST":
        form = CSVUploadForm(request.POST, request.FILES)

        if form.is_valid():
            csv_file = request.FILES["file"]

            if not csv_file.name.endswith('.csv'):
                messages.error(request, "Please upload a CSV file.")
                return redirect('dashboard-product-upload')

            decoded_file = csv_file.read().decode("utf-8-sig").splitlines()
            reader = csv.DictReader(decoded_file)

            with transaction.atomic():
                for row in reader:
                    row = {key.strip(): value.strip()
                           for key, value in row.items()}
                    name = row["Name"]
                    category = row["Category"]
                    quantity = int(row["Quantity"])

                    updated = Product.objects.filter(
                        name__iexact=name
                    ).update(
                        quantity=F('quantity') + quantity
                    )

                    if updated == 0:
                        messages.warning(request, f"{name} not found.")

            messages.success(request, "Stock updated successfully.")
            return redirect('dashboard-product')
    else:
        form = CSVUploadForm()

    return render(request, "dashboard/product_upload.html", {"form": form})


@login_required
def index(request):
    orders = Order.objects.all()
    products = Product.objects.all()
    workers = User.objects.all()
    orders_count = orders.count()
    product_count = products.count()
    workers_count = workers.count()
    low_stock_count = Product.objects.filter(quantity__lt=10).count()
    low_stock_items = Product.objects.filter(quantity__lt=10) 
    top_10_low_stock = Product.objects.all().order_by('quantity')[:10]  
    recent_jobs = Job.objects.all().order_by('-created_at')[:5]  
    in_progress_count = Job.objects.filter(status__in=['confirmed', 'in_progress', 'snag']).count()  
    completed_count = Job.objects.filter(status='completed').count()
    if request.method == 'POST':
        form = OrderForm(request.POST)
        if form.is_valid():
            instance = form.save(commit=False)
            instance.staff = request.user
            instance.save()
            return redirect('dashboard-index')
    else:
        form = OrderForm()
    context = {
        'orders': orders,
        'form': form,
        'products': products,
        'orders_count': orders_count,
        'product_count': product_count,
        'workers_count': workers_count,
        'low_stock_count': low_stock_count,
        'low_stock_items': low_stock_items,  
        'in_progress_count': in_progress_count,  
        'completed_count': completed_count, 
        'top_10_low_stock': top_10_low_stock,
        'recent_jobs': recent_jobs,
        
    }
    return render(request, 'dashboard/index.html', context)


@login_required
def staff(request):
    workers = User.objects.all()
    workers_count = workers.count()
    orders_count = Order.objects.all().count()
    product_count = Product.objects.all().count()
    context = {
        'workers': workers,
        'workers_count': workers_count,
        'orders_count': orders_count,
        'product_count': product_count
    }
    return render(request, 'dashboard/staff.html', context)


@login_required
def staff_detail(request, pk):
    workers = User.objects.get(id=pk)
    context = {
        'workers': workers
    }
    return render(request, 'dashboard/staff_detail.html', context)


@login_required
def product(request):
    items = Product.objects.all().order_by('name')  # Using ORM
    product_count = items.count()
    # items = Product.objects.raw('SELECT * FROM dashboard_product')
    workers_count = User.objects.all().count()
    orders_count = Order.objects.all().count()
    if request.method == 'POST':
        form = ProductForm(request.POST)
        if form.is_valid():
            form.save()
            product_name = form.cleaned_data.get('name')
            messages.success(request, f'{product_name} has been added')
            return redirect('dashboard-product')
    else:
        form = ProductForm()
    context = {
        'items': items,
        'form': form,
        'workers_count': workers_count,
        'orders_count': orders_count,
        'product_count': product_count
    }
    return render(request, 'dashboard/product.html', context)


@login_required
def product_delete(request, pk):
    item = Product.objects.get(id=pk)
    if request.method == 'POST':
        item.delete()
        return redirect('dashboard-product')
    return render(request, 'dashboard/product_delete.html')


@login_required
def product_update(request, pk):
    item = Product.objects.get(id=pk)
    if request.method == 'POST':
        form = ProductForm(request.POST, instance=item)
        if form.is_valid():
            form.save()
            return redirect('dashboard-product')
    else:
        form = ProductForm(instance=item)
    context = {
        'form': form,
    }
    return render(request, 'dashboard/product_update.html', context)


@login_required
def order(request):
    orders = Order.objects.all()
    orders_count = orders.count()
    workers_count = User.objects.all().count()
    product_count = Product.objects.all().count()

    context = {
        'orders': orders,
        'workers_count': workers_count,
        'orders_count': orders_count,
        'product_count': product_count
    }
    return render(request, 'dashboard/order.html', context)

@login_required
def jobs(request):
    all_jobs        = Job.objects.all().order_by('-created_at')
    confirmed_count  = Job.objects.filter(status='confirmed').count()
    in_progress_count = Job.objects.filter(status='in_progress').count()
    snag_count       = Job.objects.filter(status='snag').count()
    completed_count  = Job.objects.filter(status='completed').count()

    if request.method == 'POST':
        form = JobForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Job added successfully')
            return redirect('dashboard-jobs')
        
    else:
        form = JobForm()

    context = {
        'jobs':        all_jobs,
        'form':        form,
        'confirmed_count':  confirmed_count,
        'in_progress_count': in_progress_count,
        'snag_count':       snag_count,
        'completed_count':  completed_count,
    }
    return render(request, 'dashboard/jobs.html', context)


@login_required
def job_delete(request, pk):
    job = Job.objects.get(id=pk)
    if request.method == 'POST':
        job.delete()
        messages.success(request, 'Job deleted')
        return redirect('dashboard-jobs')
    return render(request, 'dashboard/job_delete.html', {'job': job})


@login_required
def job_update(request, pk):
    job = Job.objects.get(id=pk)
    if request.method == 'POST':
        form = JobForm(request.POST, instance=job)
        if form.is_valid():
            form.save()
            messages.success(request, 'Job updated')
            return redirect('dashboard-jobs')
    else:
        form = JobForm(instance=job)
    return render(request, 'dashboard/job_update.html', {'form': form})


@login_required
def job_sync(request):
    if request.method == 'POST':
        CRM_API_URL = os.environ.get('CRM_API_URL')
        CRM_API_KEY = os.environ.get('CRM_API_KEY')

        try:
            # Step 1 — Get all jobs
            response = requests.get(
                CRM_API_URL,
                headers={"X-API-Key": CRM_API_KEY},
                timeout=10
            )
            response.raise_for_status()
            all_jobs = response.json()

            if isinstance(all_jobs, dict):
                all_jobs = [all_jobs]

            # Filter to only non-completed jobs
            all_jobs = [
                job for job in all_jobs
                if 'complete' not in (job.get('jobStatus') or '').lower()
            ]

            created = 0
            updated = 0

            for basic_job in all_jobs:
                job_id = basic_job['id']

                # Step 2 — Fetch full details for each job individually
                detail_response = requests.get(
                    f"{CRM_API_URL}/{job_id}",
                    headers={"X-API-Key": CRM_API_KEY},
                    timeout=10
                )
                detail_response.raise_for_status()
                job_data = detail_response.json()

                # Pull nested objects
                quote  = job_data.get('quote') or {}
                client = quote.get('client') or {}
                house  = quote.get('house') or {}

                # Build address
                address_parts = [
                    client.get('addressLine1', ''),
                    client.get('addressLine2', ''),
                    client.get('townCity', ''),
                    client.get('county', ''),
                ]
                address = ', '.join(p for p in address_parts if p)

                # Customer name
                customer_name = f"{client.get('forename', '')} {client.get('surname', '')}".strip()

                # Parse dates
                def parse_crm_date(val):
                    if val:
                        return val.split('T')[0]
                    return None

                # Determine status
                job_status_raw = (job_data.get('jobStatus') or '').lower()
                if 'snag' in job_status_raw:
                    status = 'snag'
                elif 'progress' in job_status_raw:
                    status = 'in_progress'
                else:
                    status = 'confirmed'

                defaults = {
                    'work_order_number': str(job_id),
                    'customer_name':        customer_name,
                    'address':              address,
                    'eircode':              (client.get('eircode') or '')[:20],
                    'phone':                (client.get('contactNumber') or '')[:50],
                    'email':                client.get('emailAddress') or '',
                    'quote_number':         str(quote.get('id', '') or ''),
                    'house_type':           house.get('houseType') or '',
                    'house_style':          house.get('houseStyle') or '',
                    'wall_finish':          house.get('exteriorFinish') or '',
                    'man_hours_estimated':  job_data.get('manHoursEstimated') or None,
                    'man_hours_worked':     job_data.get('manHoursWorked') or None,
                    'date':                 parse_crm_date(job_data.get('dateToInstall')) or parse_crm_date(job_data.get('jobConfirmedDate')) or str(timezone.now().date()),
                    'deposit_received':     parse_crm_date(job_data.get('depositReceivedDate')),
                    'status':               status,
                    'notes':                quote.get('notes') or '',
                }

                obj, was_created = Job.objects.update_or_create(
                    crm_id=str(job_id),
                    defaults=defaults
                )

                obj.items.all().delete()
                line_items = quote.get('lineItems') or []
                for item in line_items:
                    service = item.get('insulationService') or {}
                    option  = item.get('insulationServiceOption') or {}
                    JobItem.objects.create(
                        job=obj,
                        description=service.get('insulationType') or service.get('shortCode') or 'Unknown',
                        quantity=item.get('size'),
                        size=option.get('thickness'),
                        notes=item.get('notes') or '',
                        short_code=service.get('shortCode') or '',
                        crm_service_id=service.get('id'),
                    )

                if was_created:
                    created += 1
                else:
                    updated += 1

            messages.success(request, f"Sync complete — {created} added, {updated} updated")

        except requests.exceptions.ConnectionError:
            messages.error(request, "Could not connect to CRM")
        except requests.exceptions.Timeout:
            messages.error(request, "CRM request timed out")
        except Exception as e:
            messages.error(request, f"Sync failed: {str(e)}")

    return redirect('dashboard-jobs')


@login_required
def job_detail(request, pk):
    job = Job.objects.get(id=pk)
    HOURLY_RATE = 55

    # Get or create survey
    survey, _ = PreInstallSurvey.objects.get_or_create(job=job)

    if not job.calculation:
        calculation = MaterialCalculation.objects.create(
            name=f"{job.customer_name} - {job.work_order_number or job.address}",
            status='draft'
        )
        job.calculation = calculation
        job.save()

    calculation  = job.calculation
    calc_jobs    = calculation.jobs.select_related('job_type').all()
    calc_items   = calculation.items.select_related('product', 'calculation_job').all()
    manual_items = calculation.manual_items.select_related('product').all()
    job_types    = JobType.objects.filter(is_active=True)
    survey_form  = PreInstallSurveyForm(instance=survey)
    final_items = calculation.final_items.select_related('product').all()

    # ── Add this block before context ──
    calc_items_with_totals = []
    total_materials_cost = 0
    for item in calc_items:
        line_total = None
        if item.product.price:
            line_total = round(float(item.product.price) * float(item.calculated_quantity), 2)
            total_materials_cost += line_total
        calc_items_with_totals.append({
            'item': item,
            'line_total': line_total
        })

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'save_survey':
            survey_form = PreInstallSurveyForm(request.POST, instance=survey)
            if survey_form.is_valid():
                s = survey_form.save(commit=False)
                s.surveyed_by = request.user
                s.save()
                messages.success(request, 'Survey saved successfully')
            return redirect('dashboard-job-detail', pk=pk)

        elif action == 'add_job_type':
            job_type_id = request.POST.get('job_type')
            quantity    = request.POST.get('quantity')
            if job_type_id and quantity:
                CalculationJob.objects.create(
                    calculation=calculation,
                    job_type_id=job_type_id,
                    measurement_quantity=quantity
                )
                calculation.generate_items()
                messages.success(request, 'Job type added and materials calculated')

            return redirect('dashboard-job-detail', pk=pk)

        elif action == 'add_item':
            description = request.POST.get('description')
            quantity    = request.POST.get('quantity')
            size        = request.POST.get('size')
            notes       = request.POST.get('notes')
            if description:
                JobItem.objects.create(
                    job=job,
                    description=description,
                    quantity=quantity or None,
                    size=size or None,
                    notes=notes or ''
                )
                messages.success(request, 'Work item added')
            
            return redirect('dashboard-job-detail', pk=pk)

        elif action == 'remove_calc_job':
            calc_job_id = request.POST.get('calc_job_id')
            CalculationJob.objects.filter(id=calc_job_id).delete()
            calculation.generate_items()
            messages.success(request, 'Removed and recalculated')

            return redirect('dashboard-job-detail', pk=pk)

        elif action == 'delete_item':
            item_id = request.POST.get('item_id')
            JobItem.objects.filter(id=item_id).delete()
            messages.success(request, 'Item removed')

            return redirect('dashboard-job-detail', pk=pk)

        elif action == 'add_manual_item':
            product_id = request.POST.get('product_id')
            quantity   = request.POST.get('manual_quantity')
            notes      = request.POST.get('manual_notes')
            if product_id and quantity:
                CalculationManualItem.objects.create(
                    calculation=calculation,
                    product_id=product_id,
                    quantity=quantity,
                    notes=notes or ''
                )
                messages.success(request, 'Manual item added')

            return redirect('dashboard-job-detail', pk=pk)

        elif action == 'delete_manual_item':
            manual_item_id = request.POST.get('manual_item_id')
            CalculationManualItem.objects.filter(id=manual_item_id).delete()
            messages.success(request, 'Item removed')

            return redirect('dashboard-job-detail', pk=pk)

        elif action == 'finalise':
            if calculation.status == 'draft':
                # Lock the estimated cost
                material_cost = sum(
                    float(item.product.price or 0) * float(item.calculated_quantity)
                    for item in calculation.items.select_related('product').all()
                )
                job.estimated_material_cost = Decimal(str(round(material_cost, 2)))
                job.save()

                # Copy items into FinalCalculationItem (only if not already copied)
                if not calculation.final_items.exists():
                    for item in calculation.items.select_related('product').all():
                        FinalCalculationItem.objects.create(
                            calculation=calculation,
                            product=item.product,
                            quantity=item.calculated_quantity,
                            unit_price_override=item.product.price,
                            notes=item.notes,
                            sort_order=item.sort_order,
                        )

                calculation.status = 'finalised'
                calculation.save()
                messages.success(request, 'Calculation finalised — final list is now editable below.')
            return redirect('dashboard-job-detail', pk=pk)
        
        elif action == 'add_final_item':
            product_id = request.POST.get('product_id')
            quantity   = request.POST.get('final_quantity')
            unit_price = request.POST.get('final_unit_price')
            notes      = request.POST.get('final_notes')
            if product_id and quantity:
                FinalCalculationItem.objects.create(
                    calculation=calculation,
                    product_id=product_id,
                    quantity=quantity,
                    unit_price_override=unit_price or None,
                    notes=notes or ''
                )
                messages.success(request, 'Item added to final list.')
            return redirect('dashboard-job-detail', pk=pk)

        elif action == 'calculate_prices':

            material_cost = job.calculation.total_material_cost if job.calculation else Decimal('0')
            
            if job.status == 'completed':
                job.final_material_cost = material_cost
                job.final_labour_cost   = Decimal(str(job.man_hours_worked or 0)) * Decimal('55')
            else:
                job.estimated_material_cost = material_cost
                job.estimated_labour_cost   = Decimal(str(job.man_hours_estimated or 0)) * Decimal('55')

            job.save()
            messages.success(request, 'Prices calculated successfully')
            return redirect('dashboard-job-detail', pk=pk)
    


    context = {
        'job':          job,
        'calculation':  calculation,
        'calc_jobs':    calc_jobs,
        'calc_items':   calc_items,
        'calc_items_with_totals': calc_items_with_totals,
        'total_materials_cost': round(total_materials_cost, 2),
        'manual_items': manual_items,
        'job_types':    job_types,
        'job_items':    job.items.all(),
        'products':     Product.objects.all(),
        'survey':       survey,
        'survey_form':  survey_form,
        'photos':       job.photos.all().order_by('-uploaded_at'),
        'final_items': final_items,
    }
    return render(request, 'dashboard/job_detail.html', context)

def auto_generate_materials(job):
    if not job.calculation:
        calculation = MaterialCalculation.objects.create(
            name=f"{job.customer_name} - {job.work_order_number or job.address}",
            status='draft'
        )
        job.calculation = calculation
        job.save()
    else:
        calculation = job.calculation
        calculation.jobs.all().delete()
        calculation.items.all().delete()

    matched   = 0
    unmatched = []

    seen = set()
    for item in job.items.all():
        key = (item.short_code, str(item.size))
        if key in seen:
            continue
        seen.add(key)

        job_type = None

        # Try matching on crm_service_id first — most reliable
        if item.crm_service_id:
            job_type = JobType.objects.filter(
                crm_service_id=item.crm_service_id,
                is_active=True
            ).first()

        # Fall back to short_code + thickness
        if not job_type and item.short_code:
            if item.size:
                job_type = JobType.objects.filter(
                    short_code=item.short_code,
                    thickness=int(item.size),
                    is_active=True
                ).first()

            if not job_type:
                job_type = JobType.objects.filter(
                    short_code=item.short_code,
                    thickness__isnull=True,
                    is_active=True
                ).first()

        if job_type and item.quantity:
            CalculationJob.objects.create(
                calculation=calculation,
                job_type=job_type,
                measurement_quantity=item.quantity,
            )
            matched += 1
        else:
            unmatched.append(item.description)

    if matched > 0:
        calculation.generate_items()

    return matched, unmatched


@login_required
def job_generate_materials(request, pk):
    job = Job.objects.get(id=pk)
    matched, unmatched = auto_generate_materials(job)

    if matched > 0:
        messages.success(
            request,
            f'Materials generated — {matched} job types matched.'
            + (f' Could not match: {", ".join(unmatched)}' if unmatched else '')
        )
    else:
        messages.warning(
            request,
            f'No job types matched. Make sure job types are set up with correct short codes.'
            + (f' Unmatched items: {", ".join(unmatched)}' if unmatched else '')
        )

    return redirect('dashboard-job-detail', pk=pk)

@login_required
def job_survey(request, pk):
    job    = Job.objects.get(id=pk)
    survey, _ = PreInstallSurvey.objects.get_or_create(job=job)
    questions  = SurveyQuestion.objects.filter(is_active=True)

    # Build existing answers dict for quick lookup
    existing = {a.question_id: a for a in survey.answers.all()}

    if request.method == 'POST':
        if 'save_survey' in request.POST:
            for question in questions:
                answer  = request.POST.get(f'answer_{question.id}', '')
                notes   = request.POST.get(f'notes_{question.id}', '')
                if question.id in existing:
                    existing[question.id].answer = answer
                    existing[question.id].notes  = notes
                    existing[question.id].save()
                else:
                    SurveyAnswer.objects.create(
                        survey=survey,
                        question=question,
                        answer=answer,
                        notes=notes
                    )

            survey.general_notes = request.POST.get('general_notes', '')
            survey.completed     = 'completed' in request.POST
            survey.surveyed_by   = request.user
            survey.save()
            messages.success(request, 'Survey saved successfully')
            return redirect('dashboard-job-detail', pk=pk)

    # Group questions by section
    from itertools import groupby
    sections = {}
    for q in questions:
        if q.section not in sections:
            sections[q.section] = []
        sections[q.section].append({
            'question': q,
            'answer':   existing.get(q.id)
        })

    return render(request, 'dashboard/job_survey.html', {
        'job':      job,
        'survey':   survey,
        'sections': sections,
    })


@login_required
def job_photo_upload(request, pk):
    job = Job.objects.get(id=pk)
    if request.method == 'POST':
        images  = request.FILES.getlist('images')
        caption = request.POST.get('caption', '')

        if not images:
            messages.error(request, 'No images selected')
            return redirect('dashboard-job-detail', pk=pk)

        for image in images:
            JobPhoto.objects.create(
                job=job,
                image=image,
                caption=caption,
                uploaded_by=request.user,
            )

        messages.success(request, f'{len(images)} photo(s) uploaded successfully')

    return redirect('dashboard-job-detail', pk=pk)


@login_required
def job_photo_delete(request, pk, photo_id):
    photo = JobPhoto.objects.get(id=photo_id, job_id=pk)
    if request.method == 'POST':
        if photo.image and os.path.isfile(photo.image.path):
            os.remove(photo.image.path)
        photo.delete()
        messages.success(request, 'Photo deleted')
    return redirect('dashboard-job-detail', pk=pk)

@login_required
def calculation_item_update(request, item_id):
    item = get_object_or_404(CalculationItem, id=item_id)
    job_id = request.POST.get('job_id')

    if request.method == 'POST':
        # Update qty on the calculation item
        qty = request.POST.get('calculated_quantity')
        if qty:
            item.calculated_quantity = qty

        # Update notes on the calculation item
        item.notes = request.POST.get('notes', '')
        item.save()

        # Optionally update the product price if your model allows overrides
        unit_price = request.POST.get('unit_price')
        if unit_price and hasattr(item, 'unit_price_override'):
            item.unit_price_override = unit_price
            item.save()

        messages.success(request, 'Row updated.')

    return redirect('dashboard-job-detail', pk=job_id)

@login_required
def final_item_update(request, item_id):
    item = get_object_or_404(FinalCalculationItem, id=item_id)
    job_id = request.POST.get('job_id')

    if request.method == 'POST':
        qty = request.POST.get('quantity')
        if qty:
            item.quantity = qty
        unit_price = request.POST.get('unit_price')
        if unit_price:
            item.unit_price_override = unit_price
        item.notes = request.POST.get('notes', '')
        item.save()
        messages.success(request, 'Final item updated.')

    return redirect('dashboard-job-detail', pk=job_id)


@login_required  
def final_calculate(request, pk):
    """Recalculates job.final_material_cost from FinalCalculationItems."""
    job = get_object_or_404(Job, id=pk)
    if request.method == 'POST':
        total = sum(
            item.line_total or 0
            for item in job.calculation.final_items.select_related('product').all()
        )
        job.final_material_cost = Decimal(str(round(total, 2)))
        job.save()
        messages.success(request, 'Final material cost updated.')
    return redirect('dashboard-job-detail', pk=pk)

@login_required
def calculation_item_delete(request, item_id):
    item = get_object_or_404(CalculationItem, id=item_id)
    job_id = request.POST.get('job_id')
    item.delete()
    messages.success(request, 'Item removed.')
    return redirect('dashboard-job-detail', pk=job_id)

@login_required
def final_item_delete(request, item_id):
    item = get_object_or_404(FinalCalculationItem, id=item_id)
    job_id = request.POST.get('job_id')
    item.delete()
    messages.success(request, 'Item removed from final list.')
    return redirect('dashboard-job-detail', pk=job_id)