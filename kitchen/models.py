import decimal
from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
import decimal
from decimal import Decimal
import datetime
# from django.contrib.auth.models import User
from django.contrib.auth.models import AbstractUser
from django.conf import settings
import logging
import json
from django.db import transaction
from django.utils.timezone import now
from .middleware import get_current_user
from simple_history.models import HistoricalRecords
model_logger = logging.getLogger('model_logger')

def make_serializable(value):
    try:
        if isinstance(value, (datetime.datetime, datetime.date)):
            return value.isoformat()
        if isinstance(value, decimal.Decimal):
            return float(value)
        if isinstance(value, models.Model):  # Handle ForeignKey
            return str(value)  # Use __str__ method of the model
        return value
    except Exception:
        return str(value)

def log_model_save(instance, created_msg=None, updated_msg=None):
    user = get_current_user()
    username = user.username if user else 'Anonymous'
    model_class = instance.__class__
    model_name = model_class.__name__

    if instance.pk:
        try:
            old_instance = model_class.objects.get(pk=instance.pk)
        except model_class.DoesNotExist:
            old_instance = None

        if old_instance:
            changes = {}
            for field in instance._meta.fields:
                field_name = field.name
                old_val = getattr(old_instance, field_name)
                new_val = getattr(instance, field_name)
                if old_val != new_val:
                    changes[field_name] = {
                        'old': make_serializable(old_val),
                        'new': make_serializable(new_val)}
            if changes:
                if username:
                    model_logger.info(f"[{now()}] {username} {updated_msg or f'Updated object in {model_name}'} - {instance}: {json.dumps(changes)}")
                else:
                    model_logger.info(f"[{now()}] {updated_msg or f'Updated object in {model_name}'} - {instance}: {json.dumps(changes)}")
    else:
        if username:
            model_logger.info(f"[{now()}] {username} {created_msg or f'Created new object in {model_name}'} - {instance}")
        else:
            model_logger.info(f"[{now()}] {created_msg or f'Created new object in {model_name}'} - {instance}")

def log_model_delete(instance):
    user = get_current_user()
    username = user.username if user else 'Anonymous'
    model_class = instance.__class__
    model_name = model_class.__name__
    try:
        old_instance = model_class.objects.get(pk=instance.pk)
    except model_class.DoesNotExist:
        old_instance = None

    if old_instance:
        old_values = {}
        for field in instance._meta.fields:
            field_name = field.name
            old_val = getattr(old_instance, field_name)
            if old_val is not None:
                old_values[field_name] = make_serializable(old_val)
        if username:
            model_logger.info(f"[{now()}] {username} Deleted object from {model_name} - {instance}: {json.dumps(old_values)}")
        else:
            model_logger.info(f"[{now()}] Deleted object from {model_name} - {instance}: {json.dumps(old_values)}")

class KitchenLocation(models.Model):
    name = models.CharField(max_length=50, unique=True)
    history = HistoricalRecords()

    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        log_model_save(self)
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        log_model_delete(self)
        super().delete(*args, **kwargs)

class ServingLocation(models.Model):
    name = models.CharField(max_length=50, unique=True)
    history = HistoricalRecords()

    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        log_model_save(self)
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        log_model_delete(self)
        super().delete(*args, **kwargs)
    
class WorkLocation(models.Model):
    name = models.CharField(max_length=50, unique=True)
    history = HistoricalRecords()

    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        log_model_save(self)
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        log_model_delete(self)
        super().delete(*args, **kwargs)
    
class CustomUser(AbstractUser):
    ROLE_CHOICES = (
        ('admin', 'Admin'),
        ('user', 'User'),('admin agent','Admin Agent'),
    )
    role = models.CharField(max_length=30, choices=ROLE_CHOICES)
    is_active = models.BooleanField(default=True)
    phone = models.CharField(max_length=15, blank=True, null=True)
    location =  models.ForeignKey(WorkLocation, on_delete=models.CASCADE, null=True,blank=True)

    def __str__(self):
        return self.username
    
    def save(self, *args, **kwargs):
        log_model_save(self)
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        log_model_delete(self)
        super().delete(*args, **kwargs)

class Employee(models.Model):
    employee_id = models.CharField(max_length=10, unique=True)
    full_name = models.CharField(max_length=20)
    email = models.CharField(max_length=30, unique=True)
    programme = models.CharField(max_length=50)
    function = models.CharField(max_length=50) 
    phone = models.CharField(max_length=20, blank=True)
    joining_date = models.DateField()
    is_active = models.BooleanField(default=True)
    profile_image = models.URLField(blank=True)
    work_location =  models.ForeignKey(WorkLocation, on_delete=models.CASCADE)
    history = HistoricalRecords()

    class Meta:
        unique_together = ('full_name', 'employee_id')

    def __str__(self):
        return f"{self.full_name} - {self.employee_id}"

    def save(self, *args, **kwargs):
        log_model_save(self)
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        log_model_delete(self)
        super().delete(*args, **kwargs)

unitchoices = [
    ('kg', 'KG'),
    ('g', 'Gram'),
    ('L', 'Liter'),
    ('ml', 'Milliliter'),
    ('pc', 'Piece'),
    ('dozen', 'Dozen'),
    ('box', 'Box'),
    ('packet', 'Packet'),
]

class Category(models.Model):
    id = models.AutoField(primary_key=True)
    category = models.CharField(max_length=20, unique=True)
    is_active = models.BooleanField(default=True)
    history = HistoricalRecords()

    def __str__(self):
        return self.category
    
    def save(self, *args, **kwargs):
        log_model_save(self)
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        log_model_delete(self)
        super().delete(*args, **kwargs)

class InventoryItemName(models.Model):
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=50, unique=True)
    unit = models.CharField(choices=unitchoices, max_length=20)
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    minimum_stock = models.DecimalField(max_digits=10, decimal_places=2)
    is_active = models.BooleanField(default=True)
    history = HistoricalRecords()

    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        log_model_save(self)
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        log_model_delete(self)
        super().delete(*args, **kwargs)

class InventoryItem(models.Model):
    kitchen_location = models.ForeignKey(KitchenLocation, on_delete=models.CASCADE)
    name = models.ForeignKey(InventoryItemName, on_delete=models.CASCADE)
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    unit = models.CharField(max_length=20, choices=unitchoices)
    purchase_date = models.DateField()
    expiry_date = models.DateField(null=True, blank=True)
    price_before_tax = models.DecimalField(max_digits=10, decimal_places=2)
    tax_percentage = models.DecimalField(max_digits=5, decimal_places=2)
    tax_amount = models.DecimalField(max_digits=10, decimal_places=2)
    purchase_price = models.DecimalField(max_digits=10, decimal_places=2)
    current_stock = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    purchase_quantity = models.DecimalField(max_digits=10, decimal_places=2)
    current_stock_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    created_at = models.DateField(auto_now_add=True,null=True, blank=True)
    last_updated = models.DateTimeField(auto_now=True)
    notes = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    history = HistoricalRecords()
    
    def __str__(self):
        return self.name.name
    
    def save(self, *args, **kwargs): 
        is_new = self.pk is None
        if is_new:
            self.current_stock_price = self.purchase_price
            self.current_stock = self.purchase_quantity
        if self.name:  
            self.unit = self.name.unit 
            self.category = self.name.category 
        log_model_save(self)
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        log_model_delete(self)
        super().delete(*args, **kwargs)


MEAL_CHOICES = [
        ('breakfast', 'Breakfast'),
        ('lunch', 'Lunch'),
        ('snacks', 'Snacks'),
        ('dinner', 'Dinner'),
    ]

class DailyMenu(models.Model):
    date = models.DateField() # serving date
    meal_type = models.CharField(max_length=20, choices=MEAL_CHOICES)
    kitchen_location = models.ForeignKey(KitchenLocation, on_delete=models.CASCADE)
    serving_location = models.ManyToManyField(ServingLocation) # multi select
    no_of_serves = models.PositiveIntegerField(null=True,blank=True)
    food_items = models.ManyToManyField('FoodItem') # multi select
    rate = models.DecimalField(max_digits=6, decimal_places=2)
    notes = models.TextField(blank=True)
    history = HistoricalRecords()
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    date_recorded = models.DateField(auto_now_add=True, blank=True, null=True)
    
    class Meta:
        unique_together = ('date', 'meal_type', 'kitchen_location')

    def __str__(self):
        return f"{self.kitchen_location.name} - {self.meal_type} on {self.date}"
    
    def save(self, *args, **kwargs):
        log_model_save(self)
        super().save(*args, **kwargs)
    
    def delete(self, *args, **kwargs):
        log_model_delete(self)
        super().delete(*args, **kwargs)

class FoodItem(models.Model):
    PREPARATION_TYPE_CHOICES = [
        ('prepared', 'Prepared'),
        ('purchased', 'Purchased'),  
    ]
    name = models.CharField(max_length=100, unique=True)
    meal_types = models.CharField(max_length=100, choices=MEAL_CHOICES)
    preparation_type = models.CharField(max_length=30,choices=PREPARATION_TYPE_CHOICES,default='prepared')
    history = HistoricalRecords()
    
    def __str__(self):
        return f"{self.name} - {self.meal_types} - {self.preparation_type}"

    class Meta:
        unique_together = ('name', 'meal_types', 'preparation_type')

    def save(self, *args, **kwargs):
        log_model_save(self)
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        log_model_delete(self)
        super().delete(*args, **kwargs)

class MealConsumption(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE)
    consumption_location = models.ForeignKey(ServingLocation, on_delete=models.CASCADE)
    date = models.DateField()
    meal_type = models.CharField(max_length=20)
    rate = models.DecimalField(max_digits=6, decimal_places=2)
    additional_people = models.JSONField(default=list) 
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    history = HistoricalRecords()

    class Meta:
        unique_together = ('employee', 'meal_type', 'date')

    def __str__(self):
        return f"{self.employee.full_name} - {self.meal_type} on {self.date}"
    
    def save(self, *args, **kwargs):
        log_model_save(self)
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        log_model_delete(self)
        super().delete(*args, **kwargs)

class SpecialLunchRate(models.Model):
    id = models.AutoField(primary_key=True)
    date = models.DateField(unique=True)
    rate = models.DecimalField(max_digits=6, decimal_places=2)
    # description = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.date} - ₹{self.rate}"
    
    def save(self, *args, **kwargs):
        log_model_save(self)
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        log_model_delete(self)
        super().delete(*args, **kwargs)
    
class Recipe(models.Model):
    food_item = models.OneToOneField(FoodItem, on_delete=models.CASCADE)
    description = models.TextField(blank=True, null=True)
    servings = models.PositiveIntegerField(validators=[MinValueValidator(1)], default=10) # get it for 10 serves
    instructions = models.JSONField(default=list) 
    preparation_time = models.PositiveIntegerField() 
    cooking_time = models.PositiveIntegerField()  
    DIFFICULTY_CHOICES = (
        ('Easy', 'Easy'),
        ('Medium', 'Medium'),
        ('Hard', 'Hard'),)
    difficulty = models.CharField(max_length=20, choices=DIFFICULTY_CHOICES, default='Medium')
    is_active = models.BooleanField(default=True) 
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    history = HistoricalRecords()

    def __str__(self):
        return f"{self.food_item.name}"
    
    def save(self, *args, **kwargs):
        log_model_save(self)
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        log_model_delete(self)
        super().delete(*args, **kwargs)

class RecipeIngredient(models.Model):
    food_item = models.ForeignKey(FoodItem, on_delete=models.CASCADE)
    inventory_item = models.ForeignKey(InventoryItemName, on_delete=models.CASCADE)
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    unit = models.CharField(max_length=20, choices=unitchoices)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    date_recorded = models.DateField(auto_now_add=True, blank=True, null=True)
    history = HistoricalRecords()

    def __str__(self):
        return f"{self.inventory_item.name} - {self.food_item.name}"
    
    class Meta:
        unique_together = ('food_item', 'inventory_item')

    def save(self, *args, **kwargs):
        if self.inventory_item:  
            self.unit = self.inventory_item.unit 
        log_model_save(self)
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        log_model_delete(self)
        super().delete(*args, **kwargs)

# class PlannedMeal(models.Model):
#     location = models.ForeignKey(KitchenLocation, on_delete=models.CASCADE)
#     date = models.DateField()
#     meal_type = models.CharField(max_length=20, choices=MEAL_CHOICES)
#     planned_count = models.PositiveIntegerField()
#     buffer_count = models.PositiveIntegerField(default=0)

#     def total_meals(self):
#         return self.planned_count + self.buffer_count

class KitchenWastageRecord(models.Model):
    kitchen_location = models.ForeignKey(KitchenLocation, on_delete=models.CASCADE)
    wastage_date = models.DateField()
    meal_type = models.CharField(max_length=20, choices=MEAL_CHOICES)
    food_item = models.ForeignKey(FoodItem, on_delete=models.CASCADE, related_name="kitckenwaste_food", null=True, blank=True)
    created_date_time = models.DateTimeField(auto_now_add=True)
    quantity = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    unit = models.CharField(max_length=20, choices=unitchoices)
    reason = models.CharField(max_length=100, choices=[
        ('spoilage', 'Spoilage'),
        ('overproduction', 'Overproduction'),
        ('preparation_error', 'Preparation Error'),
        ('other', 'Other'),
    ])
    reason_other = models.CharField(max_length=255, null=True, blank=True)
    notes = models.TextField(blank=True, null=True)
    history = HistoricalRecords()
    # recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    # date_recorded = models.DateField(auto_now_add=True, blank=True, null=True)

    def __str__(self):
        return f"{self.kitchen_location.name} - {self.meal_type} - {self.wastage_date}"
    
    def save(self, *args, **kwargs):
        log_model_save(self)
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        log_model_delete(self)
        super().delete(*args, **kwargs)

class WastageRecord(models.Model):
    location = models.CharField(max_length=25, blank=True, null=True)
    food_item = models.ForeignKey(FoodItem, on_delete=models.CASCADE, null=True, blank=True, related_name='wastage_records')
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE, null=True, blank=True, related_name='wastage_records')
    date_time = models.DateTimeField(auto_now_add=True)
    quantity = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    unit = models.CharField(max_length=20, choices=unitchoices)
    reason = models.CharField(max_length=100, choices=[
        ('spoilage', 'Spoilage'),
        ('overproduction', 'Overproduction'),
        ('preparation_error', 'Preparation Error'),
        ('other', 'Other'),
    ])
    notes = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    history = HistoricalRecords()

    def __str__(self):
        return f"Wastage of {self.quantity} {self.unit} by {self.employee} on {self.date_time}"

    class Meta:
        verbose_name = "Wastage Record"
        verbose_name_plural = "Wastage Records" 
    
    def save(self, *args, **kwargs):
        log_model_save(self)
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        log_model_delete(self)
        super().delete(*args, **kwargs)

class InventoryWastage(models.Model):
    inventory_item = models.ForeignKey(InventoryItem, on_delete=models.CASCADE, related_name='wastages')
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    unit = models.CharField(max_length=20, choices=unitchoices)
    wastage_date = models.DateField()
    reason = models.CharField( max_length=20,
        choices=[('expired', 'Expired'),
            ('spoiled', 'Spoiled'),
            ('damaged', 'Damaged'),
            ('other', 'Other'),])
    reason_other = models.CharField(max_length=255, null=True, blank=True)
    cost = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    date_recorded = models.DateField(auto_now_add=True)
    notes = models.TextField(blank=True, null=True)
    history = HistoricalRecords(excluded_fields=['wastage_date'])    
    
    def save(self, *args, **kwargs):
        is_new = self.pk is None  # Detect if creating or updating

        # Always align unit with inventory item
        if self.inventory_item:
            self.unit = self.inventory_item.unit

        with transaction.atomic():
            if not is_new:
                # Get previous state of the record
                old = InventoryWastage.objects.select_for_update().get(pk=self.pk)

                # Restore old quantity to stock
                self.inventory_item.current_stock += old.quantity
                self.inventory_item.current_stock_price += old.cost
                
            # Recalculate cost every time (not just when it's blank)
            if self.inventory_item.purchase_price and self.inventory_item.purchase_quantity and self.quantity:
                self.cost = (self.inventory_item.purchase_price/ self.inventory_item.purchase_quantity) * self.quantity
            else:
                self.cost = 0
            # Check if there's enough stock
            if self.inventory_item.current_stock < self.quantity:
                raise ValueError("Not enough stock to record this wastage.")

            # Deduct new quantity from stock
            self.inventory_item.current_stock -= self.quantity
            self.inventory_item.current_stock_price -= self.cost
            self.inventory_item.save()

            log_model_save(self)
            super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        log_model_delete(self)
        super().delete(*args, **kwargs)

    def __str__(self):
        return f"Wastage: {self.quantity} {self.inventory_item.unit} of {self.inventory_item.name}"
    
