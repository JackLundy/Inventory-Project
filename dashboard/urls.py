from django.urls import path
from . import views
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('dashboard/', views.index, name='dashboard-index'),
    path('staff/', views.staff, name='dashboard-staff'),
    path('staff/detail/<int:pk>/', views.staff_detail,
         name='dashboard-staff-detail'),
    path('product/', views.product, name='dashboard-product'),
    path('product/delete/<int:pk>/', views.product_delete,
         name='dashboard-product-delete'),
    path('product/update/<int:pk>/', views.product_update,
         name='dashboard-product-update'),
    path('product/upload/', views.product_upload,
         name='dashboard-product-upload'),
    path('order/', views.order, name='dashboard-order'),
    path('jobs/', views.jobs, name='dashboard-jobs'),
    path('jobs/<int:pk>/', views.job_detail, name='dashboard-job-detail'),
    path('jobs/delete/<int:pk>/', views.job_delete, name='dashboard-job-delete'),
    path('jobs/update/<int:pk>/', views.job_update, name='dashboard-job-update'),
    path('jobs/sync/', views.job_sync, name='dashboard-job-sync'), 
    path('jobs/<int:pk>/generate-materials/', views.job_generate_materials, name='dashboard-job-generate-materials'),
    path('jobs/<int:pk>/survey/', views.job_survey, name='dashboard-job-survey'),
    path('jobs/<int:pk>/photos/upload/', views.job_photo_upload, name='dashboard-job-photo-upload'),
    path('jobs/<int:pk>/photos/delete/<int:photo_id>/', views.job_photo_delete, name='dashboard-job-photo-delete'),
    path('calculation-item/<int:item_id>/update/', views.calculation_item_update, name='calculation-item-update'),
    path('final-item/<int:item_id>/update/', views.final_item_update, name='final-item-update'),
    path('jobs/<int:pk>/final-calculate/', views.final_calculate, name='final-calculate'),
    path('calculation-item/<int:item_id>/delete/', views.calculation_item_delete, name='calculation-item-delete'),
    path('final-item/<int:item_id>/delete/', views.final_item_delete, name='final-item-delete'),

] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

