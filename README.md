# Multi-Tenant Helpdesk System

A modern, multi-tenant helpdesk system built with Django, featuring customer and admin portals, ticket management, SLA policies, and knowledge base.

## Features

- **Multi-Tenant Architecture**: Isolated tenant schemas using django-tenants
- **Customer Portal**: Ticket creation, tracking, and knowledge base access
- **Admin Panel**: Comprehensive ticket management, customer management, and SLA configuration
- **SLA Management**: Automatic deadline calculation and monitoring
- **Knowledge Base**: Article management with tags and categories
- **Authentication**: JWT-based authentication for API and frontend
- **Dark Theme UI**: Modern, responsive dark-themed interface

## Tech Stack

- Django 5.0.8
- PostgreSQL (with django-tenants for multi-tenancy)
- Redis (for Celery and caching)
- Celery (background tasks and scheduled jobs)
- Docker (containerization)

## Quick Start

### Prerequisites

- Python 3.10+
- PostgreSQL
- Redis

### Installation

1. Clone the repository
2. Install dependencies: `pip install -r requirements.txt`
3. Set up environment variables (see `.env.example`)
4. Run migrations: `python manage.py migrate_schemas --shared && python manage.py migrate_schemas`
5. Create a tenant: `python manage.py create_tenant_custom --schema_name default --name "Default Tenant" --domain_url yourdomain.com`
6. Create admin user: `python manage.py create_admin_user --username admin --password yourpassword`
7. Run server: `python manage.py runserver`

## Deployment

The project is configured for deployment on Render using Docker. See `render.yaml` for service configuration.

### Environment Variables

- `DJANGO_ENV`: Set to `prod` for production
- `DATABASE_URL`: PostgreSQL connection string
- `REDIS_URL`: Redis connection string
- `SECRET_KEY`: Django secret key
- `ALLOWED_HOSTS`: Comma-separated list of allowed hosts

## Project Structure

- `helpdesk_system/`: Main project configuration
- `tickets/`: Ticket management app
- `customers/`: Customer management app
- `knowledgebase/`: Knowledge base app
- `tenants/`: Multi-tenant configuration
- `frontend/`: Frontend views and templates

## License

MIT
