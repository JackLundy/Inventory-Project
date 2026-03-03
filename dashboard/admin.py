from django.contrib import admin
from .models import Product, Order
from django.contrib.auth.models import Group
from django.utils.safestring import mark_safe
from .models import JobType, JobMaterialRatio, MaterialCalculation, CalculationItem, CalculationJob


admin.site.site_header = 'Superior Inventory Dashboard'


class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'quantity')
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
class JobTypeAdmin(admin.ModelAdmin):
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


@admin.register(MaterialCalculation)
class MaterialCalculationAdmin(admin.ModelAdmin):
    list_display = ("name", "job_summary", "item_count",
                    "status", "created_at")
    list_filter = ("status",)
    search_fields = ("name", "notes")
    readonly_fields = ("created_at", "updated_at",
                       "item_count", "generated_table")
    inlines = (CalculationJobInline, CalculationItemInline)

    fieldsets = (
        ("Calculation Details", {"fields": ("name", "status", "notes")}),
        ("Summary", {"fields": ("item_count", "created_at", "updated_at")}),
        ("Generated Materials Table", {"fields": ("generated_table",)}),
    )

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)

    def save_related(self, request, form, formsets, change):
        # Save the inline jobs first, then generate items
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

    def generated_table(self, obj):
        items = obj.items.select_related(
            "product", "calculation_job__job_type").all()
        if not items:
            return "No items yet — add jobs above and save to generate the table."

        # Group rows by job
        current_job = None
        rows = ""
        for i, item in enumerate(items):
            job_label = ""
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
                    f'<td colspan="4" style="padding:8px 10px;font-weight:bold;color:#417690;">'
                    f'{job_label}</td>'
                    f'</tr>'
                )
            rows += (
                f'<tr style="border-bottom:1px solid #eee;">'
                f'<td style="padding:8px;">{i+1}</td>'
                f'<td style="padding:8px;"><strong>{item.product.name}</strong></td>'
                f'<td style="padding:8px;">{item.quantity_per_unit} / {current_job.job_type.get_measurement_unit_display() if current_job else ""}</td>'
                f'<td style="padding:8px;"><strong>{item.calculated_quantity}</strong></td>'
                f'</tr>'
            )

        return mark_safe(
            f'<table style="width:100%;border-collapse:collapse;font-size:14px;">'
            f'<thead><tr style="background:#417690;color:white;">'
            f'<th style="padding:10px;text-align:left;">#</th>'
            f'<th style="padding:10px;text-align:left;">Product</th>'
            f'<th style="padding:10px;text-align:left;">Ratio</th>'
            f'<th style="padding:10px;text-align:left;">Qty Needed</th>'
            f'</tr></thead>'
            f'<tbody>{rows}</tbody>'
            f'</table>'
        )
    generated_table.short_description = "Materials Breakdown"
