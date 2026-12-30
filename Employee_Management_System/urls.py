from django.contrib import admin
from django.urls import path, include
from django.shortcuts import redirect

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('employees/', include('employees.urls')),
    path('leave/', include('leave.urls')),
    path('api/', include('leave.api_urls')),
    path('audit/', include('audit.urls')),
    path('', lambda request: redirect('role_redirect')),
]