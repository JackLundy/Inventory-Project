from rest_framework import serializers
from .models import TimesheetEntry

class TimesheetEntrySerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source='employee.username', read_only=True)
    locations = serializers.StringRelatedField(many=True)
    work_types = serializers.StringRelatedField(many=True)
    class Meta:
        model = TimesheetEntry
        fields = ['id', 'employee', 'employee_name', 'date', 'start_time', 'end_time',
                  'hours_worked', 'subsistence_filled', 'work_types', 'locations', 'notes', 'submitted_at']