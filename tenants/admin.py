from django import forms
from django.contrib import admin
from django_tenants.utils import schema_context, get_public_schema_name
import json

from .models import Client, Domain


class ClientAdminForm(forms.ModelForm):
    """Custom form for Client admin with improved JSON field help"""
    
    class Meta:
        model = Client
        fields = '__all__'
        widgets = {
            'brand_colors': forms.Textarea(attrs={
                'rows': 4,
                'placeholder': '{"primary": "#3b82f6", "secondary": "#64748b"}'
            })
        }
        help_texts = {
            'brand_colors': 'Enter valid JSON. Examples: {"primary": "#3b82f6", "secondary": "#64748b"} or {} for empty',
        }
    
    def clean_brand_colors(self):
        """Validate that brand_colors is valid JSON"""
        data = self.cleaned_data.get('brand_colors')
        
        # If it's already a dict (from existing object), return as-is
        if isinstance(data, dict):
            return data
        
        # If it's a string, try to parse it
        if isinstance(data, str):
            # Handle empty string
            if not data.strip():
                return {}
            try:
                parsed = json.loads(data)
                if not isinstance(parsed, dict):
                    raise forms.ValidationError('Brand colors must be a JSON object (dictionary), not an array or other type.')
                return parsed
            except json.JSONDecodeError as e:
                raise forms.ValidationError(
                    f'Invalid JSON format: {str(e)}. '
                    f'Example: {{"primary": "#3b82f6", "secondary": "#64748b"}} or {{}} for empty.'
                )
        
        # Default to empty dict
        return data if data is not None else {}


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    """
    Admin for tenants (clients).

    Only the global superuser should be able to view or manage tenants.
    Tenant-specific staff/admins must not see or edit these objects, which
    prevents them from seeing cross-tenant history.
    
    Note: We don't use TenantAdminMixin here because we need full control
    over schema context to ensure operations happen in public schema.
    """
    
    form = ClientAdminForm

    list_display = ("name", "schema_name", "domain_url", "is_active", "created_at")
    list_filter = ("is_active", "created_at")
    search_fields = ("name", "schema_name", "domain_url")
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'schema_name', 'domain_url', 'is_active')
        }),
        ('Branding', {
            'fields': ('brand_colors',),
            'description': 'Enter brand colors as JSON. Example: {"primary": "#3b82f6", "secondary": "#64748b"}. Leave as {} for default colors.'
        }),
    )

    def has_view_permission(self, request, obj=None):
        return bool(request.user and request.user.is_superuser)

    def has_add_permission(self, request):
        return bool(request.user and request.user.is_superuser)

    def has_change_permission(self, request, obj=None):
        return bool(request.user and request.user.is_superuser)

    def has_delete_permission(self, request, obj=None):
        return bool(request.user and request.user.is_superuser)

    def get_queryset(self, request):
        """Always query from public schema"""
        public_schema = get_public_schema_name()
        with schema_context(public_schema):
            return super().get_queryset(request)

    def changeform_view(self, request, object_id=None, form_url='', extra_context=None):
        """Override to ensure entire view runs in public schema"""
        public_schema = get_public_schema_name()
        with schema_context(public_schema):
            return super().changeform_view(request, object_id, form_url, extra_context)

    def save_model(self, request, obj, form, change):
        """Save tenant in public schema context"""
        public_schema = get_public_schema_name()
        with schema_context(public_schema):
            # Save directly to bypass admin logging (prevents foreign key errors)
            obj.save()
            
            # Add success message manually
            from django.contrib import messages
            if change:
                messages.success(request, f'The {obj._meta.verbose_name} "{obj}" was changed successfully.')
            else:
                messages.success(request, f'The {obj._meta.verbose_name} "{obj}" was added successfully.')

    def delete_model(self, request, obj):
        """Delete tenant in public schema context"""
        public_schema = get_public_schema_name()
        with schema_context(public_schema):
            super().delete_model(request, obj)
    
    def delete_queryset(self, request, queryset):
        """Delete multiple tenants in public schema context"""
        public_schema = get_public_schema_name()
        with schema_context(public_schema):
            super().delete_queryset(request, queryset)
    
    def log_addition(self, request, object, message):
        """Disable admin logging to avoid foreign key issues."""
        pass
    
    def log_change(self, request, object, message):
        """Disable admin logging to avoid foreign key issues."""
        pass
    
    def log_deletion(self, request, object, object_repr):
        """Disable admin logging to avoid foreign key issues."""
        pass


@admin.register(Domain)
class DomainAdmin(admin.ModelAdmin):
    """
    Admin for tenant domains.

    Also restricted to the global superuser only.
    """

    list_display = ("domain", "tenant", "is_primary")

    def has_view_permission(self, request, obj=None):
        return bool(request.user and request.user.is_superuser)

    def has_add_permission(self, request):
        return bool(request.user and request.user.is_superuser)

    def has_change_permission(self, request, obj=None):
        return bool(request.user and request.user.is_superuser)

    def has_delete_permission(self, request, obj=None):
        return bool(request.user and request.user.is_superuser)

    def get_queryset(self, request):
        """Always query from public schema"""
        public_schema = get_public_schema_name()
        with schema_context(public_schema):
            return super().get_queryset(request)

    def changeform_view(self, request, object_id=None, form_url='', extra_context=None):
        """Override to ensure entire view runs in public schema"""
        public_schema = get_public_schema_name()
        with schema_context(public_schema):
            return super().changeform_view(request, object_id, form_url, extra_context)

    def save_model(self, request, obj, form, change):
        """Save domain in public schema context"""
        public_schema = get_public_schema_name()
        with schema_context(public_schema):
            # Save directly to bypass admin logging (prevents foreign key errors)
            obj.save()
            
            # Add success message manually
            from django.contrib import messages
            if change:
                messages.success(request, f'The {obj._meta.verbose_name} "{obj}" was changed successfully.')
            else:
                messages.success(request, f'The {obj._meta.verbose_name} "{obj}" was added successfully.')

    def delete_model(self, request, obj):
        """Delete domain in public schema context"""
        public_schema = get_public_schema_name()
        with schema_context(public_schema):
            super().delete_model(request, obj)
    
    def delete_queryset(self, request, queryset):
        """Delete multiple domains in public schema context"""
        public_schema = get_public_schema_name()
        with schema_context(public_schema):
            super().delete_queryset(request, queryset)
    
    def log_addition(self, request, object, message):
        """Disable admin logging to avoid foreign key issues."""
        pass
    
    def log_change(self, request, object, message):
        """Disable admin logging to avoid foreign key issues."""
        pass
    
    def log_deletion(self, request, object, object_repr):
        """Disable admin logging to avoid foreign key issues."""
        pass


