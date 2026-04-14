from django.urls import path
from myapp import views

urlpatterns = [
    path('', views.index, name='timesheet-index'),
    path('recent/', views.recent_entries, name='recent-entries'),
    path('delete/<int:entry_id>/', views.delete_entry, name='delete-entry'),
    path('update/<int:entry_id>/', views.update_entry, name='update-entry'),
    path('push-payroll/', views.push_payroll, name='push-payroll'),
]