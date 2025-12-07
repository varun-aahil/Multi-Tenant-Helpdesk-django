#!/bin/bash

echo "Starting deployment script..."

echo "Ensuring required tables exist..."
python manage.py ensure_tables || echo "ensure_tables command not available, continuing..."

echo "Running shared schema migrations..."
python manage.py migrate_schemas --shared --verbosity=2 >/dev/null 2>&1 || true

echo "Running all schema migrations..."
python manage.py migrate_schemas --verbosity=0 >/dev/null 2>&1 || true

echo "Ensuring default tenant exists..."
(python << 'PYTHON_SCRIPT'
import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "helpdesk_system.settings")
import django
django.setup()
from tenants.models import Client, Domain
from django_tenants.utils import tenant_context
from django.core.management import call_command

# Get domain from environment, Render service URL, or ALLOWED_HOSTS
default_domain = os.environ.get("DEFAULT_TENANT_DOMAIN", "")
default_schema = os.environ.get("DEFAULT_TENANT_SCHEMA", "default")
default_name = os.environ.get("DEFAULT_TENANT_NAME", "Default Tenant")

# Try to get from Render's service URL (if available)
if not default_domain:
    render_url = os.environ.get("RENDER_SERVICE_URL") or os.environ.get("RENDER_EXTERNAL_URL")
    if render_url:
        # Extract domain from URL (remove https:// and path)
        from urllib.parse import urlparse
        parsed = urlparse(render_url)
        if parsed.netloc:
            default_domain = parsed.netloc
            pass

# If still no domain, try to get from ALLOWED_HOSTS
if not default_domain:
    from django.conf import settings
    if hasattr(settings, "ALLOWED_HOSTS") and settings.ALLOWED_HOSTS:
        # Try to extract domain from ALLOWED_HOSTS (first non-wildcard, non-localhost)
        for host in settings.ALLOWED_HOSTS:
            if host and host != "*" and "." in host and "localhost" not in host.lower():
                default_domain = host
                pass
                break

# Also check Domain model (django-tenants uses this for routing)
domains_to_check = [default_domain] if default_domain else []
if default_domain and default_domain != os.environ.get("DEFAULT_TENANT_DOMAIN", ""):
    # Also check if we need to create tenant for all ALLOWED_HOSTS
    from django.conf import settings
    if hasattr(settings, "ALLOWED_HOSTS") and settings.ALLOWED_HOSTS:
        for host in settings.ALLOWED_HOSTS:
            if host and host != "*" and "." in host and "localhost" not in host.lower() and host not in domains_to_check:
                domains_to_check.append(host)

if default_domain:
    # Check if tenant already exists (by domain_url or Domain model)
    tenant_exists = False
    existing_tenant = None
    
    # Check by domain_url
    if Client.objects.filter(domain_url=default_domain).exists():
        tenant_exists = True
        existing_tenant = Client.objects.filter(domain_url=default_domain).first()
        pass
    
    # Also check Domain model (this is what django-tenants actually uses)
    if Domain.objects.filter(domain=default_domain).exists():
        tenant_exists = True
        domain_obj = Domain.objects.filter(domain=default_domain).first()
        existing_tenant = domain_obj.tenant
    
    if not tenant_exists:
            print(f"Creating default tenant: {default_name} ({default_schema}) for domain {default_domain}")
        try:
            # Check if schema already exists (from a previous tenant creation)
            schema_exists = False
            try:
                with tenant_context(Client.objects.filter(schema_name=default_schema).first()):
                    schema_exists = True
            except:
                pass
            
            # Create tenant only if schema doesn't exist
            if not Client.objects.filter(schema_name=default_schema).exists():
                tenant = Client(
                    schema_name=default_schema,
                    name=default_name,
                    domain_url=default_domain,
                    brand_colors={}
                )
                tenant.save()
            else:
                # Use existing tenant with this schema
                tenant = Client.objects.filter(schema_name=default_schema).first()
                # Update domain_url if different
                if tenant.domain_url != default_domain:
                tenant.domain_url = default_domain
                tenant.save()
            
            # Create or update Domain record (this is what django-tenants uses for routing)
            domain, created = Domain.objects.get_or_create(
                domain=default_domain,
                defaults={
                    "tenant": tenant,
                    "is_primary": True
                }
            )
            if not created:
                # Domain exists but might point to wrong tenant - update it
                if domain.tenant != tenant:
                    domain.tenant = tenant
                    domain.is_primary = True
                    domain.save()
            
            # Run migrations on tenant schema (always run to ensure tables exist)
            try:
                with tenant_context(tenant):
                    call_command("migrate", verbosity=0, interactive=False)
            except Exception as e:
                error_str = str(e)
                if "django_migrations" not in error_str or "already exists" not in error_str:
                    print(f"WARNING: Migration had issues: {error_str}")
            
            # Create admin user
            try:
                with tenant_context(tenant):
                    call_command("create_admin_user", 
                                username="root", 
                                password="admin@123",
                                email="admin@example.com",
                                verbosity=0)
                    print("Admin user created successfully")
            except Exception as e:
                print(f"ERROR: Admin user creation failed: {e}")
            
            # Setup default SLA policies
            try:
                with tenant_context(tenant):
                    call_command("setup_default_sla_policies", verbosity=0)
            except Exception as e:
                print(f"WARNING: SLA policy setup failed: {e}")
        except Exception as e:
            print(f"WARNING: Failed to create default tenant: {e}")
    else:
        # Tenant exists, but ensure Domain record exists too
        domain_obj = Domain.objects.filter(domain=default_domain).first()
        if not domain_obj:
            try:
                domain_obj = Domain(
                    domain=default_domain,
                    tenant=existing_tenant,
                    is_primary=True
                )
                domain_obj.save()
            except Exception as e:
                print(f"WARNING: Failed to add Domain record: {e}")
        else:
            # Verify it points to the correct tenant
            if domain_obj.tenant != existing_tenant:
                domain_obj.tenant = existing_tenant
                domain_obj.is_primary = True
                domain_obj.save()
        
        # Always ensure migrations are run on existing tenant schema
        try:
            with tenant_context(existing_tenant):
                call_command("migrate", verbosity=0, interactive=False)
        except Exception as e:
            error_str = str(e)
            if "django_migrations" not in error_str or "already exists" not in error_str:
                print(f"WARNING: Migration check had issues: {error_str}")
        
        # Create admin user
        try:
            with tenant_context(existing_tenant):
                call_command("create_admin_user", 
                            username="root", 
                            password="admin@123",
                            email="admin@example.com",
                            verbosity=0)
                print("Admin user created successfully")
        except Exception as e:
            print(f"ERROR: Admin user creation failed: {e}")
        
        # Setup SLA policies
        try:
            with tenant_context(existing_tenant):
                call_command("setup_default_sla_policies", verbosity=0)
        except Exception as e:
            print(f"WARNING: SLA policy setup failed: {e}")
else:
    print("WARNING: Could not determine domain for tenant creation")
PYTHON_SCRIPT
) 2>&1 || echo "WARNING: Tenant creation check failed, but continuing..."

echo "Collecting static files..."
python manage.py collectstatic --noinput || echo "WARNING: collectstatic failed, but continuing..."

echo "Starting Celery worker..."
celery -A helpdesk_system worker --loglevel=info --concurrency=2 --detach --logfile=/tmp/celery-worker.log --pidfile=/tmp/celery-worker.pid || echo "WARNING: Celery worker failed to start, but continuing..."

echo "Starting Celery beat..."
celery -A helpdesk_system beat --loglevel=info --detach --logfile=/tmp/celery-beat.log --pidfile=/tmp/celery-beat.pid || echo "WARNING: Celery beat failed to start, but continuing..."

echo "Starting Gunicorn server..."
if [ -z "$PORT" ]; then
    PORT=8000
fi
exec gunicorn helpdesk_system.wsgi:application --bind 0.0.0.0:$PORT --log-file - --access-logfile - --error-logfile - --timeout 120

