"""
URL configuration for helpdesk_system project.
"""
from django.contrib import admin
from django.urls import path, include
from frontend import views as frontend_views

urlpatterns = [
    # Override admin login to use our custom login view (must come before admin.site.urls)
    path('admin/login/', frontend_views.admin_login, name='admin_login_override'),
    path('admin/', admin.site.urls),
    path('api/', include('tickets.urls')),
    path('api/', include('knowledgebase.urls')),
    path('api/', include('customers.urls')),
    path('', include('frontend.urls')),
]
