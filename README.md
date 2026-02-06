# Kitchen Backend

Django REST API backend for kitchen management system.

## Features

- Kitchen managment and food managment 
- Custom permissions and authentication
- Background task scheduling
- Admin dashboard
- RESTful API endpoints

## Tech Stack

- **Django** 4.x/5.x
- **Django REST Framework**
- **Python** 3.10+
- **pipenv** for dependency management
- Scheduled tasks with APScheduler/Celery

## Prerequisites

- Python 3.10 or higher
- pipenv (recommended) or pip
- PostgreSQL/MySQL (for production)

## Installation & Setup

### 1. Clone the repository
```bash
git clone https://github.com/manojrammurthy/Kitchenbackend.git
cd kitchen-backend

pipenv install
pipenv shell
or
pip install -r requirements.txt

```
create .env file
```
SECRET_KEY=your-secret-key-here
DEBUG=True
DATABASE_URL=postgresql://user:password@localhost:5432/kitchen_db
ALLOWED_HOSTS=localhost,127.0.0.1
```
### Database setup
```
python manage.py migrate
python manage.py createsuperuser
```
## load inital data 
```
# Load location data
python manage.py load_locations

# Generate test employees
python manage.py generate_employee

# Populate dummy data for testing
python manage.py populate_dummy_data

# Create comprehensive test dataset
python manage.py create_test_data
```
#run development server 
```
python manage.py runserver
```

Project structure 

kitchen-backend/
├── kitchen/                      # Main application
│   ├── admin.py                  # Django admin configuration
│   ├── models.py                 # Database models
│   ├── views.py                  # API views
│   ├── serializers.py            # DRF serializers
│   ├── urls.py                   # App URL routing
│   ├── permissions.py            # Custom permissions
│   ├── middleware.py             # Custom middleware
│   ├── scheduler.py              # Background task scheduler
│   └── management/
│       └── commands/             # Custom management commands
│           ├── create_test_data.py
│           ├── generate_employee.py
│           ├── load_locations.py
│           └── populate_dummy_data.py
├── kitchen_backend/              # Project configuration
│   ├── settings.py               # Django settings
│   ├── urls.py                   # Root URL configuration
│   └── wsgi.py                   # WSGI application
├── manage.py                     # Django management script
├── Pipfile                       # Pipenv dependencies
├── Pipfile.lock                  # Locked dependencies
├── requirements.txt              # Pip dependencies
├── Procfile                      # Deployment configuration
├── Insomnia_*.yaml              # API collection exports
└── README.md


