from django import forms
from .models import Product, Order, Job, PreInstallSurvey


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['name', 'category', 'quantity', 'price']


class OrderForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ['product', 'order_quantity']


class CSVUploadForm(forms.Form):
    file = forms.FileField()


class WorkOrderUploadForm(forms.Form):
    csv_file = forms.FileField(
        label="Upload Work Order CSV",
        help_text="CSV must have columns: JobType, Quantity(m2). Rows with blank or 0 quantity will be skipped."
    )

class JobForm(forms.ModelForm):
    class Meta:
        model = Job
        fields = ['customer_name', 'address', 'eircode', 'phone', 'email', 'work_order_number', 'quote_number',
                  'house_type', 'house_style', 'wall_finish', 'deposit_received', 'man_hours_estimated', 'man_hours_worked', 'notes', 'status', 'date']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
            'deposit_received': forms.DateInput(attrs={'type': 'date'}),
        }

class PreInstallSurveyForm(forms.ModelForm):
    class Meta:
        model = PreInstallSurvey
        exclude = ['job', 'surveyed_by', 'surveyed_at', 'updated_at']
        widgets = {
            'attic_access_notes':        forms.Textarea(attrs={'rows': 2}),
            'attic_ventilation_notes':   forms.Textarea(attrs={'rows': 2}),
            'attic_obstructions_notes':  forms.Textarea(attrs={'rows': 2}),
            'existing_insulation_notes': forms.Textarea(attrs={'rows': 2}),
            'wall_condition_notes':      forms.Textarea(attrs={'rows': 2}),
            'wall_type_notes':           forms.Textarea(attrs={'rows': 2}),
            'scaffolding_notes':         forms.Textarea(attrs={'rows': 2}),
            'parking_notes':             forms.Textarea(attrs={'rows': 2}),
            'survey_notes':              forms.Textarea(attrs={'rows': 3}),
        }