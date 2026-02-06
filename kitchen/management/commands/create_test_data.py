# from django.core.management.base import BaseCommand
# from django.contrib.auth.models import User
# from kitchen.models import Employee, InventoryItem, FoodItem, Ingredient, MealSubscription, MealConsumption
# from datetime import date, timedelta
# from django.utils import timezone
# import random

# class Command(BaseCommand):
#     help = 'Create test data for kitchen management system'

#     def handle(self, *args, **options):
#         self.stdout.write('Creating test data...')
        
#         # Create admin user
#         admin_user, created = User.objects.get_or_create(
#             username='admin',
#             defaults={
#                 'email': 'admin@kitchen.com',
#                 'first_name': 'Admin',
#                 'last_name': 'User',
#                 'is_staff': True,
#                 'is_superuser': True
#             }
#         )
#         if created:
#             admin_user.set_password('admin123')
#             admin_user.save()
#             self.stdout.write(self.style.SUCCESS('✓ Admin user created'))
#         else:
#             self.stdout.write('✓ Admin user already exists')

#         # Create test employees
#         employees_created = 0
#         for i in range(1, 6):
#             user, created = User.objects.get_or_create(
#                 username=f'employee{i}',
#                 defaults={
#                     'email': f'employee{i}@kitchen.com',
#                     'first_name': f'Employee',
#                     'last_name': f'{i}',
#                 }
#             )
#             if created:
#                 user.set_password('password123')
#                 user.save()
                
#                 Employee.objects.create(
#                     user=user,
#                     employee_id=f'EMP00{i}',
#                     department='Engineering' if i <= 3 else 'HR',
#                     role='Developer' if i <= 3 else 'Manager',
#                     joining_date=date.today() - timedelta(days=30*i),
#                     phone=f'+91-9876543{i}0{i}'
#                 )
#                 employees_created += 1
        
#         self.stdout.write(self.style.SUCCESS(f'✓ {employees_created} employees created'))

#         # Create inventory items
#         inventory_items = [
#             {'name': 'Rice', 'category': 'Grains', 'quantity': 50, 'unit': 'kg', 'price_before_tax': 40, 'minimum_stock': 10},
#             {'name': 'Dal', 'category': 'Pulses', 'quantity': 25, 'unit': 'kg', 'price_before_tax': 80, 'minimum_stock': 5},
#             {'name': 'Oil', 'category': 'Cooking', 'quantity': 10, 'unit': 'liters', 'price_before_tax': 120, 'minimum_stock': 2},
#             {'name': 'Onions', 'category': 'Vegetables', 'quantity': 20, 'unit': 'kg', 'price_before_tax': 30, 'minimum_stock': 5},
#             {'name': 'Tomatoes', 'category': 'Vegetables', 'quantity': 15, 'unit': 'kg', 'price_before_tax': 40, 'minimum_stock': 3},
#             {'name': 'Potatoes', 'category': 'Vegetables', 'quantity': 25, 'unit': 'kg', 'price_before_tax': 25, 'minimum_stock': 8},
#             {'name': 'Salt', 'category': 'Spices', 'quantity': 5, 'unit': 'kg', 'price_before_tax': 20, 'minimum_stock': 1},
#             {'name': 'Sugar', 'category': 'Sweeteners', 'quantity': 10, 'unit': 'kg', 'price_before_tax': 45, 'minimum_stock': 2},
#         ]
        
#         inventory_created = 0
#         for item_data in inventory_items:
#             tax_amount = item_data['price_before_tax'] * 0.18
#             purchase_price = item_data['price_before_tax'] + tax_amount
            
#             item, created = InventoryItem.objects.get_or_create(
#                 name=item_data['name'],
#                 defaults={
#                     'category': item_data['category'],
#                     'quantity': item_data['quantity'],
#                     'unit': item_data['unit'],
#                     'purchase_date': date.today() - timedelta(days=random.randint(1, 30)),
#                     'price_before_tax': item_data['price_before_tax'],
#                     'tax_percentage': 18.0,
#                     'tax_amount': tax_amount,
#                     'purchase_price': purchase_price,
#                     'current_stock': item_data['quantity'] - random.randint(0, 10),
#                     'minimum_stock': item_data['minimum_stock'],
#                     'expiry_date': date.today() + timedelta(days=random.randint(30, 180))
#                 }
#             )
#             if created:
#                 inventory_created += 1
        
#         self.stdout.write(self.style.SUCCESS(f'✓ {inventory_created} inventory items created'))

#         # Create food items
#         food_items = [
#             {'name': 'Dal Rice', 'category': 'Main Course', 'serving_size': 250, 'cost': 25, 'meal_types': ['lunch', 'dinner']},
#             {'name': 'Vegetable Curry', 'category': 'Main Course', 'serving_size': 200, 'cost': 30, 'meal_types': ['lunch', 'dinner']},
#             {'name': 'Chapati', 'category': 'Bread', 'serving_size': 50, 'cost': 5, 'meal_types': ['lunch', 'dinner']},
#             {'name': 'Tea', 'category': 'Beverage', 'serving_size': 150, 'cost': 5, 'meal_types': ['breakfast', 'evening']},
#             {'name': 'Coffee', 'category': 'Beverage', 'serving_size': 150, 'cost': 8, 'meal_types': ['breakfast', 'evening']},
#             {'name': 'Upma', 'category': 'Breakfast', 'serving_size': 200, 'cost': 15, 'meal_types': ['breakfast']},
#             {'name': 'Sambar', 'category': 'Curry', 'serving_size': 150, 'cost': 20, 'meal_types': ['lunch', 'dinner']},
#         ]
        
#         food_created = 0
#         for item_data in food_items:
#             item, created = FoodItem.objects.get_or_create(
#                 name=item_data['name'],
#                 defaults={
#                     'category': item_data['category'],
#                     'serving_size': item_data['serving_size'],
#                     'serving_unit': 'grams',
#                     'preparation_time': random.randint(15, 45),
#                     'cost': item_data['cost'],
#                     'meal_types': item_data['meal_types'],
#                     'description': f'Delicious {item_data["name"]} prepared fresh daily'
#                 }
#             )
#             if created:
#                 food_created += 1
        
#         self.stdout.write(self.style.SUCCESS(f'✓ {food_created} food items created'))

#         # Create some ingredients (recipes)
#         ingredients_created = 0
#         try:
#             dal_rice = FoodItem.objects.get(name='Dal Rice')
#             rice_item = InventoryItem.objects.get(name='Rice')
#             dal_item = InventoryItem.objects.get(name='Dal')
#             oil_item = InventoryItem.objects.get(name='Oil')
            
#             # Create ingredients for Dal Rice
#             ingredients_data = [
#                 {'food_item': dal_rice, 'inventory_item': rice_item, 'quantity': 0.1, 'unit': 'kg'},
#                 {'food_item': dal_rice, 'inventory_item': dal_item, 'quantity': 0.05, 'unit': 'kg'},
#                 {'food_item': dal_rice, 'inventory_item': oil_item, 'quantity': 0.01, 'unit': 'liters'},
#             ]
            
#             for ing_data in ingredients_data:
#                 ingredient, created = Ingredient.objects.get_or_create(
#                     food_item=ing_data['food_item'],
#                     inventory_item=ing_data['inventory_item'],
#                     defaults={
#                         'quantity': ing_data['quantity'],
#                         'unit': ing_data['unit']
#                     }
#                 )
#                 if created:
#                     ingredients_created += 1
                    
#         except (FoodItem.DoesNotExist, InventoryItem.DoesNotExist):
#             self.stdout.write(self.style.WARNING('Some items not found for creating ingredients'))
        
#         self.stdout.write(self.style.SUCCESS(f'✓ {ingredients_created} ingredients created'))

#         # Create meal subscriptions
#         subscriptions_created = 0
#         employees = Employee.objects.all()[:3]  # First 3 employees
        
#         for employee in employees:
#             subscription, created = MealSubscription.objects.get_or_create(
#                 employee=employee,
#                 defaults={
#                     'subscribed_by': admin_user,
#                     'meal_types': ['breakfast', 'lunch'] if employee.id % 2 == 0 else ['lunch', 'dinner'],
#                     'start_date': date.today() - timedelta(days=30),
#                     'end_date': date.today() + timedelta(days=30),
#                     'is_active': True
#                 }
#             )
#             if created:
#                 subscriptions_created += 1
        
#         self.stdout.write(self.style.SUCCESS(f'✓ {subscriptions_created} meal subscriptions created'))

#         # Create some meal consumption records
#         consumption_created = 0
#         for employee in employees:
#             for i in range(5):  # 5 days of consumption
#                 consumption_date = timezone.now() - timedelta(days=i)
                
#                 # Create lunch consumption
#                 consumption, created = MealConsumption.objects.get_or_create(
#                     employee=employee,
#                     date=consumption_date.replace(hour=12, minute=30),
#                     meal='lunch',
#                     defaults={
#                         'rate': random.choice([25.0, 30.0, 35.0]),
#                         'notes': random.choice(['Dal Rice', 'Vegetable Curry', 'Sambar Rice'])
#                     }
#                 )
#                 if created:
#                     consumption_created += 1
        
#         self.stdout.write(self.style.SUCCESS(f'✓ {consumption_created} meal consumption records created'))

#         self.stdout.write(
#             self.style.SUCCESS(
#                 '\n🎉 Test data created successfully!\n'
#                 'Login credentials:\n'
#                 '  Admin: username=admin, password=admin123\n'
#                 '  Employee: username=employee1, password=password123\n'
#                 '  Employee IDs: EMP001, EMP002, EMP003, EMP004, EMP005'
#             )
#         )


from django.core.management.base import BaseCommand
from django.contrib.auth.models import CustomUser
from kitchen.models import Employee, InventoryItem, FoodItem, Ingredient, MealSubscription, MealConsumption, Recipe, RecipeIngredient
from datetime import date, timedelta
from django.utils import timezone
import random
from decimal import Decimal

class Command(BaseCommand):
    help = 'Create test data for kitchen management system'

    def handle(self, *args, **options):
        self.stdout.write('Creating test data...')
        
        # Create admin user
        admin_user, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@kitchen.com',
                'first_name': 'Admin',
                'last_name': 'User',
                'is_staff': True,
                'is_superuser': True
            }
        )
        if created:
            admin_user.set_password('admin123')
            admin_user.save()
            self.stdout.write(self.style.SUCCESS('✓ Admin user created'))
        else:
            self.stdout.write('✓ Admin user already exists')

        # Create test employees
        employees_created = 0
        for i in range(1, 6):
            user, created = User.objects.get_or_create(
                username=f'employee{i}',
                defaults={
                    'email': f'employee{i}@kitchen.com',
                    'first_name': f'Employee',
                    'last_name': f'{i}',
                }
            )
            if created:
                user.set_password('password123')
                user.save()
                
                Employee.objects.create(
                    user=user,
                    employee_id=f'EMP00{i}',
                    department='Engineering' if i <= 3 else 'HR',
                    role='Developer' if i <= 3 else 'Manager',
                    joining_date=date.today() - timedelta(days=30*i),
                    phone=f'+91-9876543{i}0{i}'
                )
                employees_created += 1
        
        self.stdout.write(self.style.SUCCESS(f'✓ {employees_created} employees created'))

        # Create inventory items
        inventory_items = [
            {'name': 'Rice', 'category': 'Grains', 'quantity': 50, 'unit': 'kg', 'price_before_tax': 40, 'minimum_stock': 10},
            {'name': 'Dal', 'category': 'Pulses', 'quantity': 25, 'unit': 'kg', 'price_before_tax': 80, 'minimum_stock': 5},
            {'name': 'Oil', 'category': 'Cooking', 'quantity': 10, 'unit': 'liters', 'price_before_tax': 120, 'minimum_stock': 2},
            {'name': 'Onions', 'category': 'Vegetables', 'quantity': 20, 'unit': 'kg', 'price_before_tax': 30, 'minimum_stock': 5},
            {'name': 'Tomatoes', 'category': 'Vegetables', 'quantity': 15, 'unit': 'kg', 'price_before_tax': 40, 'minimum_stock': 3},
            {'name': 'Potatoes', 'category': 'Vegetables', 'quantity': 25, 'unit': 'kg', 'price_before_tax': 25, 'minimum_stock': 8},
            {'name': 'Salt', 'category': 'Spices', 'quantity': 5, 'unit': 'kg', 'price_before_tax': 20, 'minimum_stock': 1},
            {'name': 'Sugar', 'category': 'Sweeteners', 'quantity': 10, 'unit': 'kg', 'price_before_tax': 45, 'minimum_stock': 2},
        ]
        
        inventory_created = 0
        for item_data in inventory_items:
            tax_amount = item_data['price_before_tax'] * 0.18
            purchase_price = item_data['price_before_tax'] + tax_amount
            
            item, created = InventoryItem.objects.get_or_create(
                name=item_data['name'],
                defaults={
                    'category': item_data['category'],
                    'quantity': item_data['quantity'],
                    'unit': item_data['unit'],
                    'purchase_date': date.today() - timedelta(days=random.randint(1, 30)),
                    'price_before_tax': item_data['price_before_tax'],
                    'tax_percentage': 18.0,
                    'tax_amount': tax_amount,
                    'purchase_price': purchase_price,
                    'current_stock': item_data['quantity'] - random.randint(0, 10),
                    'minimum_stock': item_data['minimum_stock'],
                    'expiry_date': date.today() + timedelta(days=random.randint(30, 180))
                }
            )
            if created:
                inventory_created += 1
        
        self.stdout.write(self.style.SUCCESS(f'✓ {inventory_created} inventory items created'))

        # Create food items
        food_items = [
            {'name': 'Dal Rice', 'category': 'Main Course', 'serving_size': 250, 'cost': 25, 'meal_types': ['lunch', 'dinner']},
            {'name': 'Vegetable Curry', 'category': 'Main Course', 'serving_size': 200, 'cost': 30, 'meal_types': ['lunch', 'dinner']},
            {'name': 'Chapati', 'category': 'Bread', 'serving_size': 50, 'cost': 5, 'meal_types': ['lunch', 'dinner']},
            {'name': 'Tea', 'category': 'Beverage', 'serving_size': 150, 'cost': 5, 'meal_types': ['breakfast', 'evening']},
            {'name': 'Coffee', 'category': 'Beverage', 'serving_size': 150, 'cost': 8, 'meal_types': ['breakfast', 'evening']},
            {'name': 'Upma', 'category': 'Breakfast', 'serving_size': 200, 'cost': 15, 'meal_types': ['breakfast']},
            {'name': 'Sambar', 'category': 'Curry', 'serving_size': 150, 'cost': 20, 'meal_types': ['lunch', 'dinner']},
        ]
        
        food_created = 0
        for item_data in food_items:
            item, created = FoodItem.objects.get_or_create(
                name=item_data['name'],
                defaults={
                    'category': item_data['category'],
                    'serving_size': item_data['serving_size'],
                    'serving_unit': 'grams',
                    'preparation_time': random.randint(15, 45),
                    'cost': item_data['cost'],
                    'meal_types': item_data['meal_types'],
                    'description': f'Delicious {item_data["name"]} prepared fresh daily'
                }
            )
            if created:
                food_created += 1
        
        self.stdout.write(self.style.SUCCESS(f'✓ {food_created} food items created'))

        # Create recipes and recipe ingredients
        recipes_created = 0
        ingredients_created = 0
        try:
            food_items_qs = FoodItem.objects.all()
            inventory_items_qs = InventoryItem.objects.all()

            recipe_data = [
                {
                    'food_item': food_items_qs.get(name='Dal Rice'),
                    'name': 'Dal Rice Recipe',
                    'description': 'A simple dal rice preparation',
                    'servings': 10,
                    'instructions': ['Cook rice', 'Prepare dal', 'Mix and serve'],
                    'preparation_time': 20,
                    'cooking_time': 30,
                    'total_time': 50,
                    'difficulty': 'Easy',
                    'is_active': True
                },
                {
                    'food_item': food_items_qs.get(name='Vegetable Curry'),
                    'name': 'Vegetable Curry Recipe',
                    'description': 'A mixed vegetable curry',
                    'servings': 8,
                    'instructions': ['Chop vegetables', 'Cook with spices', 'Simmer'],
                    'preparation_time': 15,
                    'cooking_time': 25,
                    'total_time': 40,
                    'difficulty': 'Medium',
                    'is_active': True
                },
                {
                    'food_item': food_items_qs.get(name='Chapati'),
                    'name': 'Chapati Recipe',
                    'description': 'Soft whole wheat flatbread',
                    'servings': 12,
                    'instructions': ['Knead dough', 'Roll and cook'],
                    'preparation_time': 10,
                    'cooking_time': 20,
                    'total_time': 30,
                    'difficulty': 'Easy',
                    'is_active': True
                }
            ]

            recipe_ingredients = [
                # Dal Rice Recipe
                {'recipe': 0, 'inventory_item': inventory_items_qs.get(name='Rice'), 'quantity': Decimal('0.2'), 'unit': 'kg'},
                {'recipe': 0, 'inventory_item': inventory_items_qs.get(name='Dal'), 'quantity': Decimal('0.1'), 'unit': 'kg'},
                {'recipe': 0, 'inventory_item': inventory_items_qs.get(name='Oil'), 'quantity': Decimal('0.02'), 'unit': 'liters'},
                # Vegetable Curry Recipe
                {'recipe': 1, 'inventory_item': inventory_items_qs.get(name='Onions'), 'quantity': Decimal('0.1'), 'unit': 'kg'},
                {'recipe': 1, 'inventory_item': inventory_items_qs.get(name='Tomatoes'), 'quantity': Decimal('0.1'), 'unit': 'kg'},
                {'recipe': 1, 'inventory_item': inventory_items_qs.get(name='Potatoes'), 'quantity': Decimal('0.15'), 'unit': 'kg'},
                {'recipe': 1, 'inventory_item': inventory_items_qs.get(name='Oil'), 'quantity': Decimal('0.03'), 'unit': 'liters'},
                # Chapati Recipe
                {'recipe': 2, 'inventory_item': inventory_items_qs.get(name='Rice'), 'quantity': Decimal('0.1'), 'unit': 'kg'},  # Assuming whole wheat flour as Rice for simplicity
                {'recipe': 2, 'inventory_item': inventory_items_qs.get(name='Salt'), 'quantity': Decimal('0.005'), 'unit': 'kg'},
                {'recipe': 2, 'inventory_item': inventory_items_qs.get(name='Oil'), 'quantity': Decimal('0.01'), 'unit': 'liters'},
            ]

            for data in recipe_data:
                recipe = Recipe.objects.create(**data)
                recipes_created += 1

            for ing_data in recipe_ingredients:
                recipe_index = ing_data.pop('recipe')
                recipe = Recipe.objects.all()[recipe_index]
                RecipeIngredient.objects.create(recipe=recipe, **ing_data)
                ingredients_created += 1

        except (FoodItem.DoesNotExist, InventoryItem.DoesNotExist, IndexError):
            self.stdout.write(self.style.WARNING('Some items not found for creating recipes or ingredients'))

        self.stdout.write(self.style.SUCCESS(f'✓ {recipes_created} recipes created'))
        self.stdout.write(self.style.SUCCESS(f'✓ {ingredients_created} recipe ingredients created'))

        # Create some ingredients (for food items, if needed separately)
        ingredients_created = 0
        try:
            dal_rice = FoodItem.objects.get(name='Dal Rice')
            rice_item = InventoryItem.objects.get(name='Rice')
            dal_item = InventoryItem.objects.get(name='Dal')
            oil_item = InventoryItem.objects.get(name='Oil')
            
            # Create ingredients for Dal Rice
            ingredients_data = [
                {'food_item': dal_rice, 'inventory_item': rice_item, 'quantity': 0.1, 'unit': 'kg'},
                {'food_item': dal_rice, 'inventory_item': dal_item, 'quantity': 0.05, 'unit': 'kg'},
                {'food_item': dal_rice, 'inventory_item': oil_item, 'quantity': 0.01, 'unit': 'liters'},
            ]
            
            for ing_data in ingredients_data:
                ingredient, created = Ingredient.objects.get_or_create(
                    food_item=ing_data['food_item'],
                    inventory_item=ing_data['inventory_item'],
                    defaults={
                        'quantity': ing_data['quantity'],
                        'unit': ing_data['unit']
                    }
                )
                if created:
                    ingredients_created += 1
                    
        except (FoodItem.DoesNotExist, InventoryItem.DoesNotExist):
            self.stdout.write(self.style.WARNING('Some items not found for creating ingredients'))
        
        self.stdout.write(self.style.SUCCESS(f'✓ {ingredients_created} ingredients created'))

        # Create meal subscriptions
        subscriptions_created = 0
        employees = Employee.objects.all()[:3]  # First 3 employees
        
        for employee in employees:
            subscription, created = MealSubscription.objects.get_or_create(
                employee=employee,
                defaults={
                    'subscribed_by': admin_user,
                    'meal_types': ['breakfast', 'lunch'] if employee.id % 2 == 0 else ['lunch', 'dinner'],
                    'start_date': date.today() - timedelta(days=30),
                    'end_date': date.today() + timedelta(days=30),
                    'is_active': True
                }
            )
            if created:
                subscriptions_created += 1
        
        self.stdout.write(self.style.SUCCESS(f'✓ {subscriptions_created} meal subscriptions created'))

        # Create some meal consumption records
        consumption_created = 0
        for employee in employees:
            for i in range(5):  # 5 days of consumption
                consumption_date = timezone.now() - timedelta(days=i)
                
                # Create lunch consumption
                consumption, created = MealConsumption.objects.get_or_create(
                    employee=employee,
                    date=consumption_date.replace(hour=12, minute=30),
                    meal='lunch',
                    defaults={
                        'rate': random.choice([25.0, 30.0, 35.0]),
                        'notes': random.choice(['Dal Rice', 'Vegetable Curry', 'Sambar Rice'])
                    }
                )
                if created:
                    consumption_created += 1
        
        self.stdout.write(self.style.SUCCESS(f'✓ {consumption_created} meal consumption records created'))

        self.stdout.write(
            self.style.SUCCESS(
                '\n🎉 Test data created successfully!\n'
                'Login credentials:\n'
                '  Admin: username=admin, password=admin123\n'
                '  Employee: username=employee1, password=password123\n'
                '  Employee IDs: EMP001, EMP002, EMP003, EMP004, EMP005'
            )
        )