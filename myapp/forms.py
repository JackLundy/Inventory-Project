from django import forms
from .models import TimesheetEntry, Location, WorkType
from django.utils import timezone


class TimesheetForm(forms.ModelForm):
    class Meta:
        model = TimesheetEntry
        fields = ['date', 'hours_worked', 'work_types', 'locations', 'notes']
        widgets = {
            'date': forms.DateInput(attrs={
                'type': 'date',
                'class': 'form-control',
            }),
            'hours_worked': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.5',
                'min': '0',
                'max': '24',
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Any additional notes...',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['date'].initial = timezone.now().date()
        self.fields['work_types'].required = False
        self.fields['locations'].required = False
