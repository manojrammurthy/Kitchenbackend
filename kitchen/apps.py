from django.apps import AppConfig

class KitchenConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'kitchen'

    def ready(self):
        from kitchen.scheduler import start_schedulers
        start_schedulers()
