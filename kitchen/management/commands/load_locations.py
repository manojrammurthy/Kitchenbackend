from django.core.management.base import BaseCommand
from kitchen.models import WorkLocation, ServingLocation, KitchenLocation

class Command(BaseCommand):
    help = 'Create predefined WorkLocation, ServingLocation, and KitchenLocation entries'

    def handle(self, *args, **kwargs):
        work_locations = ['Bengaluru-BCC', 'Bengaluru-Annex1', 'Bengaluru-Annex2','Bengaluru-Annex3','Kengeri','Bengaluru-Tharangavana','Chennai', 'Delhi', 'Mumbai']
        serving_locations = ['Bengaluru-BCC', 'Bengaluru-Annex1', 'Bengaluru-Annex2','Bengaluru-Annex3','Kengeri','Bengaluru-Tharangavana']
        kitchen_locations = ['Tharangavana', 'Kengeri']

        created = {
            'work_locations': [],
            'serving_locations': [],
            'kitchen_locations': []
        }

        for name in work_locations:
            obj, created_flag = WorkLocation.objects.get_or_create(name=name)
            if created_flag:
                created['work_locations'].append(name)

        for name in serving_locations:
            obj, created_flag = ServingLocation.objects.get_or_create(name=name)
            if created_flag:
                created['serving_locations'].append(name)

        for name in kitchen_locations:
            obj, created_flag = KitchenLocation.objects.get_or_create(name=name)
            if created_flag:
                created['kitchen_locations'].append(name)

        self.stdout.write(self.style.SUCCESS("Location creation complete.\n"))
        for key, values in created.items():
            if values:
                self.stdout.write(self.style.SUCCESS(f"Created {key.replace('_', ' ')}: {', '.join(values)}"))
            else:
                self.stdout.write(self.style.WARNING(f"No new {key.replace('_', ' ')} were created."))
