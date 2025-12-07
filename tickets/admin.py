from django.contrib import admin
from django.contrib.auth import get_user_model

from .models import Ticket, SLAPolicy
from .services import TicketService

User = get_user_model()


@admin.register(SLAPolicy)
class SLAPolicyAdmin(admin.ModelAdmin):
    list_display = ('name', 'priority', 'resolution_time', 'response_time', 'business_hours_only', 'is_active')
    list_filter = ('is_active', 'priority', 'business_hours_only')
    search_fields = ('name', 'priority')
    
    def save_model(self, request, obj, form, change):
        """
        Handle unique_together constraint: only one active policy per priority.
        If creating a new active policy, deactivate existing active policy for same priority.
        Save directly to bypass admin logging and avoid foreign key issues when user doesn't exist in tenant schema.
        """
        if obj.is_active and not change:  # Creating new active policy
            # Deactivate existing active policy for this priority
            SLAPolicy.objects.filter(
                priority=obj.priority,
                is_active=True
            ).exclude(pk=obj.pk if obj.pk else None).update(is_active=False)
        
        # Save directly to bypass admin logging (prevents foreign key errors)
        obj.save()
        
        # Add success message manually
        from django.contrib import messages
        if change:
            messages.success(request, f'The {obj._meta.verbose_name} "{obj}" was changed successfully.')
        else:
            messages.success(request, f'The {obj._meta.verbose_name} "{obj}" was added successfully.')
    
    def log_addition(self, request, object, message):
        """Disable admin logging to avoid foreign key issues."""
        pass
    
    def log_change(self, request, object, message):
        """Disable admin logging to avoid foreign key issues."""
        pass
    
    def log_deletion(self, request, object, object_repr):
        """Disable admin logging to avoid foreign key issues."""
        pass


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ('title', 'status', 'priority', 'customer', 'assignee', 'due_at', 'created_at')
    list_filter = ('status', 'priority', 'created_at', 'assignee')
    search_fields = ('title', 'description', 'customer__name', 'customer__email')
    readonly_fields = ('created_at', 'updated_at', 'first_response_at', 'resolved_at')
    date_hierarchy = 'created_at'

    def save_model(self, request, obj, form, change):
        """
        Ensure SLA due_at is calculated for tickets created/edited via admin.

        - If due_at is empty but we have an SLA policy (or at least a priority),
          compute it using TicketService.
        - If due_at is already set (e.g. manually overridden), respect that.
        """
        if not obj.due_at:
            obj.due_at = TicketService.calculate_due_at(obj, obj.sla_policy if hasattr(obj, "sla_policy") else None)
        super().save_model(request, obj, form, change)
