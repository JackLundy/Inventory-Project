from django.db import models
from django.contrib.auth.models import User
from django.contrib.postgres.fields import ArrayField
from django.contrib.postgres.indexes import GinIndex, BrinIndex
from django.core.validators import MinValueValidator
from django.utils import timezone
import uuid

# Create your models here.
CATEGORY = (
    ('Attic', 'Attic'),
    ('External', 'External'),
    ('Misc', 'Misc'),
)


class Product(models.Model):
    name = models.CharField(max_length=100, unique=True)
    category = models.CharField(max_length=20, choices=CATEGORY, null=True)
    quantity = models.PositiveIntegerField(null=True)

    class Meta:
        verbose_name_plural = 'Product'

    def __str__(self):
        return f'{self.name}-{self.quantity}'


class Order(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, null=True)
    staff = models.ForeignKey(User, models.CASCADE, null=True)
    order_quantity = models.PositiveIntegerField(null=True)
    date = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = 'Order'

    def __str__(self):
        return f'{self.product} ordered by {self.staff.username}'


class JobType(models.Model):
    MEASUREMENT_UNITS = [
        ("m2", "m2 (Square Metres)"),
        ("m3", "m3 (Cubic Metres)"),
        ("lm", "Linear Metres"),
        ("each", "Each / Item"),
    ]
    name = models.CharField(max_length=200, unique=True)
    description = models.TextField(blank=True)
    measurement_unit = models.CharField(
        max_length=10, choices=MEASUREMENT_UNITS, default="m2")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} (per {self.get_measurement_unit_display()})"


class JobMaterialRatio(models.Model):
    job_type = models.ForeignKey(
        JobType, on_delete=models.CASCADE, related_name="material_ratios")
    product = models.ForeignKey(
        Product, on_delete=models.PROTECT, related_name="job_ratios")
    quantity_per_unit = models.DecimalField(
        max_digits=10, decimal_places=4,
        validators=[MinValueValidator(0.0001)],
        help_text="How much of this product per 1 unit of the job measurement.",
    )
    notes = models.CharField(max_length=255, blank=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "product__name"]
        unique_together = [("job_type", "product")]

    def __str__(self):
        return f"{self.product.name} x {self.quantity_per_unit} [{self.job_type.name}]"


# REPLACE your existing MaterialCalculation class with this:

class MaterialCalculation(models.Model):
    STATUS_CHOICES = [
        ("draft", "Draft"),
        ("finalised", "Finalised"),
        ("ordered", "Ordered"),
    ]
    name = models.CharField(max_length=255, help_text="e.g. 22 Main Street")
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default="draft")
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name

    def generate_items(self):
        self.items.all().delete()
        for job in self.jobs.select_related("job_type").all():
            ratios = job.job_type.material_ratios.select_related(
                "product").all()
            CalculationItem.objects.bulk_create([
                CalculationItem(
                    calculation=self,
                    calculation_job=job,
                    product=ratio.product,
                    quantity_per_unit=ratio.quantity_per_unit,
                    calculated_quantity=ratio.quantity_per_unit * job.measurement_quantity,
                    notes=ratio.notes,
                    sort_order=ratio.sort_order,
                )
                for ratio in ratios
            ])

    @property
    def item_count(self):
        return self.items.count()

    @property
    def total_cost(self):
        return sum(item.line_total for item in self.items.all())


class CalculationJob(models.Model):
    """One job type + quantity within a MaterialCalculation."""
    calculation = models.ForeignKey(
        MaterialCalculation, on_delete=models.CASCADE, related_name="jobs")
    job_type = models.ForeignKey(
        JobType, on_delete=models.PROTECT, related_name="calculation_jobs")
    measurement_quantity = models.DecimalField(
        max_digits=10, decimal_places=2,
        validators=[MinValueValidator(0.01)],
        help_text="e.g. 100 for 100 m2",
    )
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["sort_order"]

    def __str__(self):
        return f"{self.job_type.name} x {self.measurement_quantity} [{self.calculation.name}]"


class CalculationItem(models.Model):
    calculation = models.ForeignKey(
        MaterialCalculation, on_delete=models.CASCADE, related_name="items")
    calculation_job = models.ForeignKey(
        CalculationJob, on_delete=models.CASCADE, related_name="items", null=True)
    product = models.ForeignKey(
        Product, on_delete=models.PROTECT, related_name="calculation_items")
    quantity_per_unit = models.DecimalField(max_digits=10, decimal_places=4)
    calculated_quantity = models.DecimalField(max_digits=12, decimal_places=3)
    notes = models.CharField(max_length=255, blank=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["calculation_job__sort_order",
                    "sort_order", "product__name"]

    def __str__(self):
        return f"{self.product.name} x {self.calculated_quantity} [{self.calculation.name}]"

    @property
    def line_total(self):
        return self.calculated_quantity * self.product.quantity if self.product.quantity else self.calculated_quantity
