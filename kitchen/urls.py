from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'employees', views.EmployeeViewSet, basename='employee')
router.register(r'inventory', views.InventoryItemViewSet, basename='inventory')
router.register(r'food-items', views.FoodItemViewSet, basename='food-item')
router.register(r'consumption', views.MealConsumptionViewSet, basename='consumption')
router.register(r'recipes', views.RecipeViewSet, basename='recipe')
router.register(r'ingredients', views.RecipeIngredientViewSet)
router.register(r'category', views.CategoryViewSet)
router.register(r'inventory-item-name', views.InventoryItemNameViewSet)
router.register(r'meal-tracker', views.MealConsumptionViewSet)
router.register(r'wastage', views.WastageRecordViewSet, basename='wastage')
router.register(r'kitchen-wastage', views.KitchenWastageRecordViewSet, basename='kitchenwastage')
router.register(r'inventory-wastage', views.InventoryWastageRecordViewSet, basename='inventorywastage')
router.register(r'users', views.UserViewSet, basename='user')
router.register(r'special-lunch-rate', views.SpecialLunchRateView)
router.register(r'serving-locations', views.ServingLocationViewSet)
router.register(r'kitchen-locations', views.KitchenLocationViewSet)
router.register(r'work-locations', views.WorkLocationViewSet)
router.register(r'daily-menu', views.DailyMenuViewSet)

urlpatterns = [
    path('', include(router.urls)),
    path('auth/login/', views.CustomAuthToken.as_view(), name='api_token_auth'),
    path('api/logout/', views.LogoutView.as_view(), name='api-logout'),
    path('dashboard/summary/', views.dashboard_summary, name='dashboard_summary'),
    path('wastage/monthly/', views.WastageMonthlyView.as_view(), name='wastage-monthly'),
    path('wastage/weekly/', views.WastageWeeklyView.as_view(), name='wastage-weekly'),
    path('wastage/by_employee/', views.WastageByEmployeeView.as_view(), name='wastage-by-employee'),
    path('kitchen-wastage/monthly/', views.KitchenWastageMonthlyView.as_view(), name='kitchen-wastage-monthly'),
    path('kitchen-wastage/weekly/', views.KitchenWastageWeeklyView.as_view(), name='kitchen-wastage-weekly'),
    path('DownloadFoodItems/', views.DownloadFoodItems.as_view(), name= 'DownloadFoodItems'),
    path('export-inventory/', views.InventoryExportExcelView.as_view(), name ='export-inventory')
]