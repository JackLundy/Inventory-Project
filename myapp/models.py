from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from dashboard.models import Job



class WorkType(models.Model):
    name = models.CharField(max_length=100, unique=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class Location(models.Model):
    name = models.CharField(max_length=255, unique=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class TimesheetEntry(models.Model):
    employee = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='timesheets')
    date = models.DateField(default=timezone.now)
    start_time = models.TimeField(null=True, blank=True)
    end_time = models.TimeField(null=True, blank=True)
    hours_worked = models.DecimalField(max_digits=4, decimal_places=2)
    subsistence_filled = models.BooleanField(null=True, blank=True)
    work_types = models.ManyToManyField(WorkType, blank=True)
    locations = models.ManyToManyField(Location, blank=True)
    notes = models.TextField(blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date']

    def __str__(self):
        return f"{self.employee.username} - {self.date} - {self.hours_worked}hrs"



class Report(models.Model):
    class Meta:
        verbose_name = 'Report'
        verbose_name_plural = 'Reports'
        managed = False

class TimesheetLocationBlock(models.Model):
    entry = models.ForeignKey(TimesheetEntry, on_delete=models.CASCADE, related_name='location_blocks')
    location = models.ForeignKey(Location, on_delete=models.SET_NULL, null=True, blank=True)
    job = models.ForeignKey(Job, on_delete=models.SET_NULL, null=True, blank=True, related_name='timesheet_blocks')

    def __str__(self):
        return f"{self.entry} - {self.location}"


class TimesheetLocationWorkHours(models.Model):
    block = models.ForeignKey(TimesheetLocationBlock, on_delete=models.CASCADE, related_name='work_hours')
    work_type = models.ForeignKey(WorkType, on_delete=models.SET_NULL, null=True, blank=True)
    hours = models.DecimalField(max_digits=4, decimal_places=2, default=0)

    def __str__(self):
        return f"{self.block} - {self.work_type} - {self.hours}h"
    

class WeekLock(models.Model):
    week_start = models.DateField()
    week_end = models.DateField()
    locked_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    locked_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Week {self.week_start} to {self.week_end} — Locked"

    @staticmethod
    def is_locked(date):
        return WeekLock.objects.filter(
            week_start__lte=date,
            week_end__gte=date
        ).exists()