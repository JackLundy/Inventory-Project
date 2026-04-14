from django.db import models
from django.contrib.auth.models import User
from django.contrib.postgres.fields import ArrayField
from django.contrib.postgres.indexes import GinIndex, BrinIndex
from django.core.validators import MinValueValidator
from django.utils import timezone
import uuid
from PIL import Image as PilImage
import os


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
    price    = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True,
                help_text="Cost price per unit")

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
    short_code = models.CharField(max_length=20, blank=True, null=True) 
    thickness = models.IntegerField(blank=True, null=True,
        help_text="Thickness in mm — used to match CRM line items e.g. 50, 100, 200")
    crm_service_id = models.IntegerField(blank=True, null=True,
        help_text="CRM insulationServiceId — most reliable way to match")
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
    
    @property
    def total_material_cost(self):
        total = 0
        for item in self.items.select_related('product').all():
            if item.product.price:
                total += item.calculated_quantity * item.product.price
        for item in self.manual_items.select_related('product').all():
            if item.product.price:
                total += item.quantity * item.product.price
        return round(total, 2)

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


class CalculationManualItem(models.Model):
    """Manually added product to a calculation, outside of any job type template."""
    calculation = models.ForeignKey(
        MaterialCalculation, on_delete=models.CASCADE, related_name="manual_items")
    product = models.ForeignKey(
        Product, on_delete=models.PROTECT, related_name="manual_calculation_items")
    quantity = models.DecimalField(
        max_digits=12, decimal_places=3,
        validators=[MinValueValidator(0.001)],
        help_text="Exact quantity needed — not calculated from a ratio.",
    )
    notes = models.CharField(max_length=255, blank=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "product__name"]

    def __str__(self):
        return f"{self.product.name} x {self.quantity} [{self.calculation.name}] (manual)"
    

class FinalCalculationItem(models.Model):
    calculation = models.ForeignKey(
        MaterialCalculation, on_delete=models.CASCADE, related_name="final_items")
    product = models.ForeignKey(
        Product, on_delete=models.PROTECT, related_name="final_calculation_items")
    quantity = models.DecimalField(max_digits=12, decimal_places=3)
    unit_price_override = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True)
    notes = models.CharField(max_length=255, blank=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "product__name"]

    @property
    def unit_price(self):
        return self.unit_price_override or self.product.price

    @property
    def line_total(self):
        if self.unit_price:
            return round(float(self.unit_price) * float(self.quantity), 2)
        return None

    def __str__(self):
        return f"{self.product.name} x {self.quantity} [final]"


class WorkOrderUpload(models.Model):
    calculation = models.OneToOneField(
        MaterialCalculation, on_delete=models.CASCADE, related_name="work_order"
    )
    pdf_file = models.FileField(upload_to="work_orders/")
    raw_text = models.TextField(
        blank=True, help_text="Extracted text from the PDF")
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Work Order for {self.calculation.name}"

class Job(models.Model):
    STATUS_CHOICES = [
        ('in_progress', 'In Progress'),
        ('confirmed', 'Confirmed'),
        ('snag', 'Snag Stage'),
        ('completed', 'Completed'),
    ]

    # Customer info
    customer_name   = models.CharField(max_length=200)
    address         = models.CharField(max_length=300)
    eircode         = models.CharField(max_length=20, blank=True, null=True)
    phone           = models.CharField(max_length=50, blank=True, null=True)
    email           = models.EmailField(blank=True, null=True)

    # Job info
    work_order_number = models.CharField(max_length=50, blank=True, null=True)
    quote_number      = models.CharField(max_length=50, blank=True, null=True)
    house_type        = models.CharField(max_length=100, blank=True, null=True)
    house_style       = models.CharField(max_length=100, blank=True, null=True)
    wall_finish       = models.CharField(max_length=100, blank=True, null=True)
    deposit_received  = models.DateField(blank=True, null=True)
    man_hours_estimated = models.DecimalField(max_digits=6, decimal_places=2, blank=True, null=True)
    man_hours_worked    = models.DecimalField(max_digits=6, decimal_places=2, blank=True, null=True)
    notes             = models.TextField(blank=True, null=True)

    # Status
    status          = models.CharField(max_length=20, choices=STATUS_CHOICES, default='in_progress')
    date            = models.DateField()
    created_at      = models.DateTimeField(auto_now_add=True)

    # CRM sync
    crm_id          = models.CharField(max_length=100, blank=True, null=True, unique=True)

    calculation = models.OneToOneField(MaterialCalculation, on_delete=models.SET_NULL, null=True,blank=True, related_name='job')

    hourly_rate         = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True,
                            help_text="Hourly rate for this job in €")
    estimated_material_cost = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    estimated_labour_cost   = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    final_material_cost     = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    final_labour_cost       = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    def __str__(self):
        return f"{self.customer_name} - {self.work_order_number}"
    
class JobItem(models.Model):
    job         = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='items')
    description = models.CharField(max_length=200)
    quantity    = models.DecimalField(max_digits=8, decimal_places=2, blank=True, null=True)
    size        = models.DecimalField(max_digits=8, decimal_places=2, blank=True, null=True)
    notes       = models.CharField(max_length=300, blank=True, null=True)
    short_code  = models.CharField(max_length=20, blank=True, null=True)
    crm_service_id = models.IntegerField(blank=True, null=True)

    def __str__(self):
        return f"{self.job.customer_name} - {self.description}"
    

class PreInstallSurvey(models.Model):
    job          = models.OneToOneField(Job, on_delete=models.CASCADE, related_name='survey')
    surveyed_by  = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    surveyed_at  = models.DateTimeField(auto_now_add=True)
    updated_at   = models.DateTimeField(auto_now=True)
    completed    = models.BooleanField(default=False)
    general_notes = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"Survey — {self.job.customer_name}"
    

class JobPhoto(models.Model):
    job         = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='photos')
    image       = models.ImageField(upload_to='job_photos/%Y/%m/')
    caption     = models.CharField(max_length=200, blank=True, null=True)
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Compress image after saving
        img_path = self.image.path
        img = PilImage.open(img_path)

        # Convert RGBA to RGB if needed (some phone photos)
        if img.mode in ('RGBA', 'P'):
            img = img.convert('RGB')

        # Resize if larger than 1920px wide
        max_width = 1920
        if img.width > max_width:
            ratio = max_width / img.width
            new_height = int(img.height * ratio)
            img = img.resize((max_width, new_height), PilImage.LANCZOS)

        # Save compressed — quality 75 gives good quality at ~80% smaller size
        img.save(img_path, 'JPEG', quality=75, optimize=True)

    def __str__(self):
        return f"Photo — {self.job.customer_name} — {self.uploaded_at.date()}"
    

class SurveyQuestion(models.Model):
    SECTION_CHOICES = [
        ('general', 'General'),
        ('house_info', 'Information about the House'),
        ('access', 'Access'),
        ('health_safety', 'Health and Safety'),
        ('electricity', 'Electricity'),
        ('ventilation', 'Ventilation'),
        ('attic', 'Attic'),
        ('cwi', 'CWI'),
        ('ewi', 'EWI'),
    ]
    ANSWER_TYPE_CHOICES = [
        ('yes_no', 'Yes / No'),
        ('text', 'Text'),
        ('number', 'Number'),
    ]
    section      = models.CharField(max_length=20, choices=SECTION_CHOICES)
    question     = models.CharField(max_length=500)
    answer_type  = models.CharField(max_length=10, choices=ANSWER_TYPE_CHOICES, default='yes_no')
    order        = models.PositiveIntegerField(default=0)
    is_active    = models.BooleanField(default=True)

    class Meta:
        ordering = ['section', 'order']

    def __str__(self):
        return f"{self.get_section_display()} — {self.question[:50]}"


class SurveyAnswer(models.Model):
    survey   = models.ForeignKey('PreInstallSurvey', on_delete=models.CASCADE, related_name='answers')
    question = models.ForeignKey(SurveyQuestion, on_delete=models.CASCADE)
    answer   = models.CharField(max_length=10, blank=True, null=True)  # yes/no
    notes    = models.TextField(blank=True, null=True)

    class Meta:
        unique_together = ['survey', 'question']

    def __str__(self):
        return f"{self.question} — {self.answer}"