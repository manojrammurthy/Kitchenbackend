from rest_framework import serializers
from django.utils import timezone
from decimal import Decimal
from django.contrib.auth import get_user_model
from .models import *

User = get_user_model()

class KitchenLocationSerializer(serializers.ModelSerializer):
    class Meta:
        model = KitchenLocation
        fields = '__all__'

class ServingLocationSerializer(serializers.ModelSerializer):
    class Meta:
        model = ServingLocation
        fields = '__all__'

class WorkLocationSerializer(serializers.ModelSerializer):
    class Meta:
        model = WorkLocation
        fields = '__all__'

class FoodItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = FoodItem
        fields = '__all__'

class DailyMenuSerializer(serializers.ModelSerializer):
    kitchen_location = KitchenLocationSerializer(read_only=True)
    kitchen_location_id = serializers.PrimaryKeyRelatedField(queryset=KitchenLocation.objects.all(), write_only=True, source='kitchen_location')

    serving_location = ServingLocationSerializer(many=True, read_only=True)
    serving_location_ids = serializers.PrimaryKeyRelatedField(queryset=ServingLocation.objects.all(), many=True, write_only=True, source='serving_location')

    food_items = FoodItemSerializer(many=True, read_only=True)
    food_item_ids = serializers.PrimaryKeyRelatedField(queryset=FoodItem.objects.all(), many=True, write_only=True, source='food_items')

    class Meta:
        model = DailyMenu
        fields = '__all__'

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomUser
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'role', 'is_active', 'phone', 'location']

class CreateUserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = CustomUser
        fields = ['username', 'email', 'password', 'first_name', 'last_name', 'role', 'phone', 'location']

    def create(self, validated_data):
        password = validated_data.pop('password')
        user = CustomUser(**validated_data)
        user.set_password(password)
        user.save()
        return user

class EmployeeSerializer(serializers.ModelSerializer):
    work_location = WorkLocationSerializer(read_only=True)
    work_location_id = serializers.PrimaryKeyRelatedField(queryset=WorkLocation.objects.all(), write_only=True, source='work_location')
    days_since_joining = serializers.SerializerMethodField()

    class Meta:
        model = Employee
        fields = '__all__'

    def get_days_since_joining(self, obj):
        return (timezone.now().date() - obj.joining_date).days

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = '__all__'

class InventoryItemNameSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    category_id = serializers.PrimaryKeyRelatedField(queryset=Category.objects.all(), write_only=True, source='category')

    class Meta:
        model = InventoryItemName
        fields = '__all__' 

class InventoryItemSerializer(serializers.ModelSerializer):
    kitchen_location = KitchenLocationSerializer(read_only=True)
    kitchen_location_id = serializers.PrimaryKeyRelatedField(queryset=KitchenLocation.objects.all(), write_only=True, source='kitchen_location')

    name = InventoryItemNameSerializer(read_only=True)
    name_id = serializers.PrimaryKeyRelatedField(queryset=InventoryItemName.objects.all(), write_only=True, source='name')

    stock_status = serializers.SerializerMethodField()
    days_until_expiry = serializers.SerializerMethodField()

    class Meta:
        model = InventoryItem
        fields = '__all__'
        read_only_fields = ('unit','category')

    def get_stock_status(self, obj):
        if obj.current_stock <= obj.name.minimum_stock:
            return 'low'
        elif obj.current_stock <= obj.name.minimum_stock * Decimal('1.5'):
            return 'medium'
        return 'good'

    def get_days_until_expiry(self, obj):
        if obj.expiry_date:
            return (obj.expiry_date - timezone.now().date()).days
        return None


class RecipeIngredientSerializer(serializers.ModelSerializer):
    inventory_item = InventoryItemNameSerializer(read_only=True)
    inventory_item_id = serializers.PrimaryKeyRelatedField(queryset=InventoryItemName.objects.all(), write_only=True, source='inventory_item')

    food_item = FoodItemSerializer(read_only=True)
    food_item_id = serializers.PrimaryKeyRelatedField(queryset=FoodItem.objects.all(), write_only=True, source='food_item')

    class Meta:
        model = RecipeIngredient
        fields = '__all__'
        read_only_fields = ('unit',)

class MealConsumptionSerializer(serializers.ModelSerializer):
    employee = EmployeeSerializer(read_only=True)
    employee_id = serializers.PrimaryKeyRelatedField(queryset=Employee.objects.all(), write_only=True, source='employee')
    consumption_location = ServingLocationSerializer(read_only=True)
    consumption_location_id = serializers.PrimaryKeyRelatedField(queryset=ServingLocation.objects.all(), write_only=True, source='consumption_location')
    additional_people = serializers.ListField(child=serializers.CharField(), required=False)
    num_people = serializers.SerializerMethodField()
    class Meta:
        model = MealConsumption
        fields = '__all__'
    
    def get_num_people(self, obj):
        return 1 + len(obj.additional_people or [])

class SpecialLunchRateSerializer(serializers.ModelSerializer):
    class Meta:
        model = SpecialLunchRate
        fields = '__all__'

class DashboardSummarySerializer(serializers.Serializer):
    total_employees = serializers.IntegerField()
    active_employees = serializers.IntegerField()
    total_inventory_items = serializers.IntegerField()
    low_stock_items = serializers.IntegerField()
    total_food_items = serializers.IntegerField()
    active_subscriptions = serializers.IntegerField()
    today_consumption = serializers.IntegerField()

class RecipeSerializer(serializers.ModelSerializer):
    food_item = FoodItemSerializer(read_only=True)
    food_item_id = serializers.PrimaryKeyRelatedField(queryset=FoodItem.objects.all(), write_only=True, source='food_item')
    total_time = serializers.SerializerMethodField()
    class Meta:
        model = Recipe
        fields = '__all__'
        
    def get_total_time(self, obj):
        prep_time = obj.preparation_time or 0
        cook_time = obj.cooking_time or 0
        return prep_time + cook_time

class WastageRecordSerializer(serializers.ModelSerializer):
    food_item = FoodItemSerializer(read_only=True)
    food_item_id = serializers.PrimaryKeyRelatedField(queryset=FoodItem.objects.all(), write_only=True, source='food_item')
    
    class Meta:
        model = WastageRecord
        fields = '__all__'

class KitchenWastageRecordSerializer(serializers.ModelSerializer):
    kitchen_location = KitchenLocationSerializer(read_only=True)
    food_item = FoodItemSerializer(read_only=True)
    kitchen_location_id = serializers.PrimaryKeyRelatedField(queryset=KitchenLocation.objects.all(), write_only=True, source='kitchen_location')
    food_item_id = serializers.PrimaryKeyRelatedField(queryset=FoodItem.objects.all(), write_only=True, source='food_item')

    class Meta:
        model = KitchenWastageRecord
        fields = '__all__'

class InventoryWastageSerializer(serializers.ModelSerializer):
    inventory_item = InventoryItemSerializer(read_only=True)
    inventory_item_id = serializers.PrimaryKeyRelatedField(queryset=InventoryItem.objects.all(), write_only=True, source='inventory_item')
 
    class Meta:
        model = InventoryWastage
        fields = '__all__'
        read_only_fields = ('unit',)

