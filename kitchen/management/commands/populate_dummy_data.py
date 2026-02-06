from django.core.management.base import BaseCommand
from kitchen.models import *
from datetime import date, timedelta
from decimal import Decimal
import random

class Command(BaseCommand):
    help = "Populate dummy data for testing"

    def handle(self, *args, **kwargs):
        self.stdout.write("Populating dummy data...")

        kitchen = KitchenLocation.objects.first()
        serve_location = ServingLocation.objects.first()
        work_location = WorkLocation.objects.first()

        if not kitchen or not serve_location or not work_location:
            self.stdout.write(self.style.ERROR("Please add KitchenLocation, ServingLocation, and WorkLocation first."))
            return

        # Categories
        cat1, _ = Category.objects.get_or_create(category='Food')
        cat2, _ = Category.objects.get_or_create(category='Beverage')

        # Inventory Item Names
        inv_name1, _ = InventoryItemName.objects.get_or_create(name="Curd", kitchen_location=kitchen)
        inv_name2, _ = InventoryItemName.objects.get_or_create(name="Pickle", kitchen_location=kitchen)

        # Inventory Items
        inv_item1, _ = InventoryItem.objects.get_or_create(
            name=inv_name1,
            category=cat1,
            defaults={
                'quantity': Decimal('20.00'),
                'unit': 'kg',
                'purchase_date': date.today(),
                'expiry_date': date.today() + timedelta(days=10),
                'price_before_tax': Decimal('200.00'),
                'tax_percentage': Decimal('5.00'),
                'tax_amount': Decimal('10.00'),
                'purchase_price': Decimal('210.00'),
                'current_stock': Decimal('15.00'),
                'minimum_stock': Decimal('5.00'),
                'notes': 'Fresh Curd'
            }
        )

        inv_item2, _ = InventoryItem.objects.get_or_create(
            name=inv_name2,
            category=cat2,
            defaults={
                'quantity': Decimal('10.00'),
                'unit': 'jar',
                'purchase_date': date.today(),
                'expiry_date': None,
                'price_before_tax': Decimal('100.00'),
                'tax_percentage': Decimal('5.00'),
                'tax_amount': Decimal('5.00'),
                'purchase_price': Decimal('105.00'),
                'current_stock': Decimal('8.00'),
                'minimum_stock': Decimal('2.00'),
                'notes': 'Spicy Pickle'
            }
        )

        # Employees
        emp1, _ = Employee.objects.get_or_create(
            employee_id="EMP001",
            defaults={
                'full_name': "John Doe",
                'email': "john@example.com",
                'programme': "Catering",
                'function': "Kitchen",
                'phone': "1234567890",
                'joining_date': date(2022, 1, 10),
                'profile_image': "http://example.com/profile1.jpg",
                'work_location': work_location
            }
        )

        # Food Items
        food1, _ = FoodItem.objects.get_or_create(
            name="Curd Bowl",
            kitchen_location=kitchen,
            defaults={
                'meal_types': "lunch",
                'preparation_type': "purchased"
            }
        )

        # Daily Menu
        menu, created = DailyMenu.objects.get_or_create(
            date=date.today(),
            meal_type="lunch",
            kitchen_location=kitchen,
            defaults={
                'no_of_serves': 100,
                'rate': Decimal("50.00"),
                'notes': "Regular lunch"
            }
        )
        if created:
            menu.serving_location.set([serve_location])
            menu.food_items.set([food1])

        # Meal Consumption
        MealConsumption.objects.get_or_create(
            employee=emp1,
            date=date.today(),
            meal_type="lunch",
            consumption_location=serve_location,
            defaults={
                'rate': Decimal("50.00"),
                'additional_people': 2,
                'notes': "Guest meal"
            }
        )

        # Special Lunch Rate
        SpecialLunchRate.objects.get_or_create(
            date=date.today() + timedelta(days=3),
            defaults={'rate': Decimal("80.00")}
        )

        # Recipe
        recipe, _ = Recipe.objects.get_or_create(
            food_item=food1,
            defaults={
                'description': "Simple curd recipe",
                'servings': 10,
                'instructions': ["Open curd", "Serve chilled"],
                'preparation_time': 10,
                'cooking_time': 0,
                'total_time': 10,
                'difficulty': "Easy"
            }
        )

        # Recipe Ingredient
        RecipeIngredient.objects.get_or_create(
            food_item=food1,
            inventory_item=inv_item1,
            defaults={
                'quantity': Decimal("2.00"),
                'unit': "kg"
            }
        )

        # Kitchen Wastage Record
        KitchenWastageRecord.objects.get_or_create(
            kitchen_location=kitchen,
            wastage_date=date.today(),
            meal_type="lunch",
            food_item=food1,
            defaults={
                'quantity': Decimal("1.00"),
                'unit': "kg",
                'reason': "overproduction",
                'notes': "Leftovers"
            }
        )

        self.stdout.write(self.style.SUCCESS("✅ Dummy data populated successfully!"))
