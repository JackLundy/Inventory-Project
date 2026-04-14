from django.contrib import admin
from .models import TimesheetEntry, Location, WorkType, Report, TimesheetLocationBlock, TimesheetLocationWorkHours
from django.utils import timezone
import csv
from django.shortcuts import render, redirect
from django.http import HttpResponse
from django.urls import path
import openpyxl
from import_export import resources
from openpyxl import Workbook
from openpyxl.styles import Font
from django.contrib.auth.models import User
from unfold.admin import ModelAdmin

admin.site.site_header = 'Superior Dashboard'
admin.site.site_title = 'Superior Dashboard'
admin.site.index_title = 'Admin Dashboard'


@admin.register(WorkType)
class WorkTypeAdmin(ModelAdmin):
    list_display = ('name', 'is_active')
    list_editable = ('is_active',)
    search_fields = ('name',)

@admin.register(Location)
class LocationAdmin(ModelAdmin):
    list_display = ('name', 'is_active')
    list_editable = ('is_active',)
    search_fields = ('name',)

class LocationWorkHoursInline(admin.TabularInline):
    model = TimesheetLocationWorkHours
    extra = 0

class LocationBlockInline(admin.TabularInline):
    model = TimesheetLocationBlock
    extra = 0
    readonly_fields = ('location', 'job', 'get_work_hours')
    inlines = [LocationWorkHoursInline]

    def get_work_hours(self, obj):
        return ", ".join([f"{wh.work_type.name}: {wh.hours}h" for wh in obj.work_hours.all()])
    get_work_hours.short_description = 'Work Hours'

@admin.register(TimesheetEntry)
class TimesheetEntryAdmin(admin.ModelAdmin):
    list_display = ('employee', 'date', 'start_time', 'end_time', 'hours_worked', 'get_work_types', 'get_locations', 'subsistence_filled')
    list_filter = ('date', 'work_types', 'locations')
    search_fields = ('employee__username',)
    inlines = [LocationBlockInline]

    def get_work_types(self, obj):
        return ", ".join([w.name for w in obj.work_types.all()])
    get_work_types.short_description = 'Work Types'

    def get_locations(self, obj):
        blocks = obj.location_blocks.all()
        parts = []
        for block in blocks:
            if block.job:
                parts.append(f"{block.job.customer_name}")
            elif block.location:
                parts.append(f"{block.location.name}")
        return ", ".join(parts) if parts else "—"
    get_locations.short_description = 'Locations/Jobs'


@admin.register(Report)
class ReportAdmin(ModelAdmin):

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False


    def changelist_view(self, request, extra_context=None):
        date_from = request.GET.get('date_from', '')
        date_to = request.GET.get('date_to', '')
        selected_employees = request.GET.getlist('employee')
        selected_locations = request.GET.getlist('location')
        selected_work_types = request.GET.getlist('work_type')

        entries = TimesheetEntry.objects.all().order_by('-date')

        if date_from:
            entries = entries.filter(date__gte=date_from)
        if date_to:
            entries = entries.filter(date__lte=date_to)
        if selected_employees:
            entries = entries.filter(employee__username__in=selected_employees)
        if selected_locations:
            entries = entries.filter(
                location_blocks__location__id__in=selected_locations
            ).distinct()
        if selected_work_types:
            entries = entries.filter(
                location_blocks__work_hours__work_type__id__in=selected_work_types
            ).distinct()

        entries = entries.distinct()

        context = {
            **self.admin_site.each_context(request),
            'entries': entries,
            'total_hours': sum(e.hours_worked for e in entries),
            'total_entries': entries.count(),
            'locations': Location.objects.filter(is_active=True),
            'work_types': WorkType.objects.filter(is_active=True),
            'employees': User.objects.filter(is_active=True),
            'date_from': date_from,
            'date_to': date_to,
            'selected_employees': selected_employees,
            'selected_locations': selected_locations,
            'selected_work_types': selected_work_types,
            'opts': self.model._meta,
            'title': 'Reports',
        }
        return render(request, 'admin/myapp/report/change_list.html', context)

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('export/', self.admin_site.admin_view(self.export_excel),
                 name='myapp_report_export'),
        ]
        return custom_urls + urls

    def export_excel(self, request):
        headers = ['Employee', 'Date', 'Start Time', 'End Time', 'Hours Worked', 'Work Types', 'Locations', 'Notes']
        date_from = request.GET.get('date_from', '')
        date_to = request.GET.get('date_to', '')
        selected_employees = request.GET.getlist('employee')
        selected_locations = request.GET.getlist('location')
        selected_work_types = request.GET.getlist('work_type')

        entries = TimesheetEntry.objects.all().order_by('-date')

        if date_from:
            entries = entries.filter(date__gte=date_from)
        if date_to:
            entries = entries.filter(date__lte=date_to)
        if selected_employees:
            entries = entries.filter(employee__username__in=selected_employees)
        if selected_locations:
            entries = entries.filter(location_blocks__location__id__in=selected_locations)
        if selected_work_types:
            entries = entries.filter(location_blocks__work_hours__work_type__id__in=selected_work_types)

        entries = entries.distinct()


        # Build Excel file
        wb = Workbook()
        ws = wb.active
        ws.title = 'Timesheet Report'

        headers = ['Employee', 'Date', 'Start Time', 'End Time', 'Hours Worked', 'Location', 'Work Type', 'Work Hours', 'Notes']
        ws.append(headers)
        for cell in ws[1]:
            cell.font = Font(bold=True)

        for entry in entries:
            blocks = entry.location_blocks.all()
            if blocks:
                for block in blocks:
                    work_hours = block.work_hours.all()
                    if work_hours:
                        for wh in work_hours:
                            ws.append([
                                entry.employee.get_full_name() or entry.employee.username,
                                str(entry.date),
                                str(entry.start_time) if entry.start_time else '',
                                str(entry.end_time) if entry.end_time else '',
                                float(entry.hours_worked),
                                block.location.name if block.location else '',
                                wh.work_type.name if wh.work_type else '',
                                float(wh.hours),
                                entry.notes,
                            ])
                    else:
                        ws.append([
                            entry.employee.get_full_name() or entry.employee.username,
                            str(entry.date),
                            str(entry.start_time) if entry.start_time else '',
                            str(entry.end_time) if entry.end_time else '',
                            float(entry.hours_worked),
                            block.location.name if block.location else '',
                            '',
                            '',
                            entry.notes,
                        ])
            else:
                ws.append([
                    entry.employee.get_full_name() or entry.employee.username,
                    str(entry.date),
                    str(entry.start_time) if entry.start_time else '',
                    str(entry.end_time) if entry.end_time else '',
                    float(entry.hours_worked),
                    '',
                    '',
                    '',
                    entry.notes,
                ])

        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename="report_{timezone.now().date()}.xlsx"'
        wb.save(response)
        return response
