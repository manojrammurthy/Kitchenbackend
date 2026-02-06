from django.contrib import admin
from .models import *
from simple_history.admin import SimpleHistoryAdmin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth import get_user_model

CustomUser = get_user_model()

@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    # Display these fields in the list view
    list_display = ('username', 'email', 'first_name', 'last_name', 'role', 'is_staff', 'is_active','location')
    
    # Add 'role' to the fieldsets so it's editable in admin
    fieldsets = UserAdmin.fieldsets + (
        ('Role Information', {'fields': ('role',)}),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Role Information', {'fields': ('role',)}),
    )

    search_fields = ('username', 'email', 'first_name', 'last_name')
    ordering = ('username',)


admin.site.register(WorkLocation, SimpleHistoryAdmin)
admin.site.register(Employee, SimpleHistoryAdmin)
admin.site.register(MealConsumption, SimpleHistoryAdmin)

admin.site.register(KitchenLocation, SimpleHistoryAdmin)
admin.site.register(ServingLocation, SimpleHistoryAdmin)
admin.site.register(DailyMenu, SimpleHistoryAdmin)
admin.site.register(SpecialLunchRate)
admin.site.register(FoodItem, SimpleHistoryAdmin)

admin.site.register(Category, SimpleHistoryAdmin)
class InventoryItemAdmin(SimpleHistoryAdmin):
    readonly_fields = ('category', 'unit')
    exclude = ('category', 'unit',)
admin.site.register(InventoryItem, SimpleHistoryAdmin)
admin.site.register(Recipe, SimpleHistoryAdmin)
admin.site.register(RecipeIngredient, SimpleHistoryAdmin)

admin.site.register(WastageRecord, SimpleHistoryAdmin)
admin.site.register(KitchenWastageRecord, SimpleHistoryAdmin)
admin.site.register(InventoryWastage, SimpleHistoryAdmin)

# class RecipeAdmin(admin.ModelAdmin):
#     list_display = [ 'food_item', 'servings', 'is_active']
#     list_filter = ['is_active', 'food_item']
#     search_fields = ['description']
#     filter_horizontal = []  # Add if using many-to-many fields
# admin.site.register(Recipe, RecipeAdmin)

# @admin.register(FoodItem)
# class FoodItemAdmin(admin.ModelAdmin):
#     list_display = ['name', 'category', 'is_active']

# @admin.register(InventoryItem)
# class InventoryItemAdmin(admin.ModelAdmin):
#     list_display = ['name', 'current_stock', 'is_active']