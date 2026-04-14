"""
URL configuration for inventoryproject project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from user import views as user_view
from django.contrib.auth import views as auth_views
from django.conf import settings
from django.conf.urls.static import static
from dashboard import api_views

api_urlpatterns = [
    path('products/', api_views.ProductListAPI.as_view(), name='api-products'),
    path('products/low-stock/', api_views.ProductLowStockAPI.as_view(), name='api-low-stock'),
    path('products/<int:pk>/', api_views.ProductDetailAPI.as_view(), name='api-product-detail'),
    path('jobs/', api_views.JobListAPI.as_view(), name='api-jobs'),
    path('jobs/<int:pk>/', api_views.JobDetailAPI.as_view(), name='api-job-detail'),
    path('jobs/<int:pk>/status/', api_views.JobStatusUpdateAPI.as_view(), name='api-job-status'),
    path('timesheets/', api_views.TimesheetListAPI.as_view(), name='api-timesheets'),
]

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('dashboard.urls')),
    path('api/', include(api_urlpatterns)),
    path('timesheets/', include('myapp.urls')),
    path('register/', user_view.register, name='user-register'),
    path('profile/', user_view.profile, name='user-profile'),
    path('profile/update/', user_view.profile_update, name='user-profile-update'),
    path('', auth_views.LoginView.as_view(template_name='user/login.html'),
         name='user-login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='user-login'),
         name='user-logout'),
    path('password_reset/', auth_views.PasswordResetView.as_view(template_name='user/password_reset.html'),
         name='password_reset'),
    path('password_reset_done/', auth_views.PasswordResetDoneView.as_view(template_name='user/password_reset_done.html'),
         name='password_reset_done'),
    path('password_reset_confirm/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(template_name='user/password_reset_confirm.html'
                                                                                                 ), name='password_reset_confirm'),
    path('password_reset_complete', auth_views.PasswordResetCompleteView.as_view(template_name='user/password_reset_complete.html'
                                                                                 ), name='password_reset_complete')



] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
