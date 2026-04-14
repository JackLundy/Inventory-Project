from django.contrib import admin, messages
from .models import Product, Order
from django.contrib.auth.models import Group
from django.utils.safestring import mark_safe
from .models import JobType, JobMaterialRatio, MaterialCalculation, CalculationItem, CalculationJob, CalculationManualItem, WorkOrderUpload, Product
from django import forms
from django.shortcuts import redirect, render
from django.urls import path, reverse
from django.utils.html import format_html
from .forms import WorkOrderUploadForm
from django.urls import reverse
from django.http import HttpRequest
from django.db import models
from .csv_parser import parse_work_order_csv
from unfold.admin import ModelAdmin


admin.site.site_header = 'Superior Inventory Dashboard'


class ProductAdmin(ModelAdmin):
    list_display = ('name', 'category', 'quantity', 'price')
    list_filter = ('category',)


# Register your models here.
admin.site.register(Product, ProductAdmin)
admin.site.register(Order)
# admin.site.unregister(Group)


class JobMaterialRatioInline(admin.TabularInline):
    model = JobMaterialRatio
    extra = 1
    fields = ("sort_order", "product", "quantity_per_unit", "notes")
    ordering = ("sort_order",)



@admin.register(JobType)
class JobTypeAdmin(ModelAdmin):
    list_display = ("name", "measurement_unit", "ratio_count", "is_active")
    list_filter = ("measurement_unit", "is_active")
    search_fields = ("name",)
    inlines = (JobMaterialRatioInline,)

    def ratio_count(self, obj):
        return obj.material_ratios.count()
    ratio_count.short_description = "# Products in Template"


class CalculationJobInline(admin.TabularInline):
    """The multiple job types + quantities inside one calculation."""
    model = CalculationJob
    extra = 1
    fields = ("sort_order", "job_type", "measurement_quantity")
    ordering = ("sort_order",)


class CalculationItemInline(admin.TabularInline):
    model = CalculationItem
    extra = 0
    readonly_fields = ("calculation_job_display", "product",
                       "quantity_per_unit", "calculated_quantity", "notes")
    fields = ("calculation_job_display", "product",
              "quantity_per_unit", "calculated_quantity", "notes")
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False

    def calculation_job_display(self, obj):
        if obj.calculation_job:
            return f"{obj.calculation_job.job_type.name} ({obj.calculation_job.measurement_quantity} {obj.calculation_job.job_type.get_measurement_unit_display()})"
        return "-"
    calculation_job_display.short_description = "Job"


class CalculationManualItemInline(admin.TabularInline):
    model = CalculationManualItem
    extra = 1
    fields = ("sort_order", "product", "quantity", "notes")
    verbose_name = "Manual Product"
    verbose_name_plural = "Manual Products (added outside of job templates)"


@admin.register(MaterialCalculation)
class MaterialCalculationAdmin(ModelAdmin):
    list_display = ("name", "job_summary", "item_count_display",
                    "status", "created_at")
    list_filter = ("status",)
    search_fields = ("name", "notes")
    readonly_fields = ("created_at", "updated_at", "item_count_display",
                       "generated_table", "upload_csv_button")
    inlines = (CalculationJobInline, CalculationItemInline,
               CalculationManualItemInline)

    fieldsets = (
        ("CSV Work Order", {"fields": ("upload_csv_button",)}),
        ("Calculation Details", {"fields": ("name", "status", "notes")}),
        ("Summary", {
         "fields": ("item_count_display", "created_at", "updated_at")}),
        ("Generated Materials Table", {"fields": ("generated_table",)}),
    )

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                "<int:calculation_id>/upload-csv/",
                self.admin_site.admin_view(self.upload_csv_view),
                name="dashboard_materialcalculation_upload_csv",
            ),
        ]
        return custom_urls + urls

    def upload_csv_button(self, obj):
        if obj and obj.pk:
            url = reverse(
                "admin:dashboard_materialcalculation_upload_csv", args=[obj.pk])
            return format_html(
                '<a class="button" href="{}" style="'
                'background:#417690;color:white;padding:8px 16px;'
                'border-radius:4px;text-decoration:none;font-size:13px;">'
                'Upload &amp; Parse Work Order CSV</a>',
                url
            )
        return "Save the calculation first, then upload a CSV."
    upload_csv_button.short_description = "Work Order CSV"

    def upload_csv_view(self, request: HttpRequest, calculation_id: int):
        from .models import JobType, Product
        from django.urls import reverse
        calculation = MaterialCalculation.objects.get(pk=calculation_id)
        form = WorkOrderUploadForm()

        if request.method == "POST":
            form = WorkOrderUploadForm(request.POST, request.FILES)
            if form.is_valid():
                csv_file = request.FILES["csv_file"]

                try:
                    all_job_types = JobType.objects.filter(is_active=True)
                    all_products = Product.objects.all()
                    job_matches, product_matches, raw_lines = parse_work_order_csv(
                        csv_file, all_job_types, all_products
                    )
                except Exception as e:
                    messages.error(request, f"Could not read CSV: {e}")
                    return redirect(reverse("admin:dashboard_materialcalculation_change", args=[calculation_id]))

                for match in job_matches:
                    CalculationJob.objects.get_or_create(
                        calculation=calculation,
                        job_type=match["job_type"],
                        defaults={"measurement_quantity": match["quantity"]}
                    )

            # Add matched products as manual items
                for match in product_matches:
                    if match["quantity"]:
                        CalculationManualItem.objects.get_or_create(
                            calculation=calculation,
                            product=match["product"],
                            defaults={
                                "quantity": match["quantity"], "notes": ""},
                        )

                calculation.save()
                calculation.generate_items()

                msg = (
                    f"CSV parsed. Matched {len(job_matches)} job type(s) "
                    f"and {len(product_matches)} product(s)."
                )
                if raw_lines:
                    unmatched = ", ".join(l["description"] for l in raw_lines)
                    msg += f" Unmatched (add manually if needed): {unmatched}"

                messages.success(request, msg)
                return redirect(reverse("admin:dashboard_materialcalculation_change", args=[calculation_id]))

        context: dict = {
            **self.admin_site.each_context(request),
            "form": form,
            "calculation": calculation,
            "title": f"Upload Work Order CSV — {calculation.name or 'New Calculation'}",
            "opts": self.model._meta,
        }
        return render(request, "dashboard/upload_csv.html", context)

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        form.instance.generate_items()

    def job_summary(self, obj):
        jobs = obj.jobs.select_related("job_type").all()
        if not jobs:
            return "No jobs added"
        return " | ".join(
            f"{j.job_type.name} {j.measurement_quantity}{j.job_type.get_measurement_unit_display()}"
            for j in jobs
        )
    job_summary.short_description = "Jobs"

    def item_count_display(self, obj):
        auto = obj.items.count()
        manual = obj.manual_items.count()
        return f"{auto} auto + {manual} manual"
    item_count_display.short_description = "Items"

    def generated_table(self, obj):
        auto_items = obj.items.select_related(
            "product", "calculation_job__job_type").all()
        manual_items = obj.manual_items.select_related("product").all()

        if not auto_items and not manual_items:
            return "No items yet — add jobs or manual products above and save."

        rows = ""
        counter = 1

        if auto_items:
            current_job = None
            for item in auto_items:
                if item.calculation_job != current_job:
                    current_job = item.calculation_job
                    job_label = (
                        f"{current_job.job_type.name} — "
                        f"{current_job.measurement_quantity} "
                        f"{current_job.job_type.get_measurement_unit_display()}"
                        if current_job else ""
                    )
                    rows += (
                        f'<tr style="background:#e8f0f7;">'
                        f'<td colspan="5" style="padding:8px 10px;font-weight:bold;color:#417690;">'
                        f'{job_label}</td></tr>'
                    )
                rows += (
                    f'<tr style="border-bottom:1px solid #eee;">'
                    f'<td style="padding:8px;">{counter}</td>'
                    f'<td style="padding:8px;"><strong>{item.product.name}</strong></td>'
                    f'<td style="padding:8px;">{item.quantity_per_unit} / {current_job.job_type.get_measurement_unit_display() if current_job else ""}</td>'
                    f'<td style="padding:8px;"><strong>{item.calculated_quantity}</strong></td>'
                    f'<td style="padding:8px;color:#888;">auto</td>'
                    f'</tr>'
                )
                counter += 1

        if manual_items:
            rows += (
                f'<tr style="background:#f0f7e8;">'
                f'<td colspan="5" style="padding:8px 10px;font-weight:bold;color:#5a7a3a;">'
                f'Manual Additions</td></tr>'
            )
            for item in manual_items:
                rows += (
                    f'<tr style="border-bottom:1px solid #eee;">'
                    f'<td style="padding:8px;">{counter}</td>'
                    f'<td style="padding:8px;"><strong>{item.product.name}</strong></td>'
                    f'<td style="padding:8px;">—</td>'
                    f'<td style="padding:8px;"><strong>{item.quantity}</strong></td>'
                    f'<td style="padding:8px;color:#5a7a3a;">manual</td>'
                    f'</tr>'
                )
                counter += 1

        return mark_safe(
            f'<table style="width:100%;border-collapse:collapse;font-size:14px;">'
            f'<thead><tr style="background:#417690;color:white;">'
            f'<th style="padding:10px;text-align:left;">#</th>'
            f'<th style="padding:10px;text-align:left;">Product</th>'
            f'<th style="padding:10px;text-align:left;">Ratio</th>'
            f'<th style="padding:10px;text-align:left;">Qty Needed</th>'
            f'<th style="padding:10px;text-align:left;">Type</th>'
            f'</tr></thead>'
            f'<tbody>{rows}</tbody>'
            f'</table>'
        )
    generated_table.short_description = "Materials Breakdown"
