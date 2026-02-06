from rest_framework import viewsets, permissions, status, generics
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny, IsAuthenticated
from django.contrib.auth.models import User
from django.contrib.auth import authenticate
from django.utils import timezone
from django.db.models import Count, Sum, F, Q
from datetime import date, datetime, timedelta
from decimal import Decimal
from .models import *
from .serializers import *
from django.db.models.functions import ExtractMonth, ExtractYear
from kitchen.permissions import IsAdmin
import logging, warnings
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
logger = logging.getLogger('django')
warnings.filterwarnings("ignore")
from collections import defaultdict
from rest_framework.parsers import JSONParser, MultiPartParser
import csv, io
from django.shortcuts import get_object_or_404
from django.http import HttpResponse
from io import BytesIO
from django.db.models.fields.related import ForeignKey
import pandas as pd
import re

def normalize(text):
    """Lowercase, remove special characters and spaces."""
    return re.sub(r'[^a-z0-9]', '', str(text).lower()) if text is not None else ''

class CustomAuthToken(APIView):
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        username = request.data.get('username')
        password = request.data.get('password')

        user = authenticate(username=username, password=password)
        if user is None:
            return Response({'error': 'Invalid credentials'}, status=401)

        refresh = RefreshToken.for_user(user)
        access_token = str(refresh.access_token)
        refresh_token = str(refresh)

        logger.info(f"🔐 {user.username} logged into the system.")
        location_data = None
        if user.location:
            location_data = {
                'id': user.location.id,
                'name': user.location.name,
            }

        return Response({
            'access': access_token,
            'refresh': refresh_token,
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'role': getattr(user, 'role', None),
                'full_name': user.get_full_name(),
                'location': location_data
            }
        })

class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            # Blacklist the refresh token
            refresh_token = request.data.get('refresh')
            if refresh_token:
                token = RefreshToken(refresh_token)
                token.blacklist()
            logger.info(f"🚪 {request.user.username} logged out of the system.")
            return Response({'detail': 'Successfully logged out.'})
        except Exception as e:
            logger.warning(f"⚠️ Logout failed for {request.user.username}: {str(e)}")
            return Response({'detail': 'Logout failed.'}, status=400)

class IsAdminOrReadOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user and request.user.is_staff

class UserViewSet(viewsets.ModelViewSet):
    queryset = CustomUser.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated, IsAdmin]

    def get_serializer_class(self):
        if self.action in ['create']:
            return CreateUserSerializer
        return UserSerializer

    def create(self, request, *args, **kwargs):
        if request.user.role != 'admin' and not request.user.is_superuser:
            return Response({'error': 'Not authorized to create users'}, status=403)

        # Only superuser can create another admin
        if request.data.get('role') == 'admin' and not request.user.is_superuser:
            return Response({'error': 'Only superuser can create admin'}, status=403)

        return super().create(request, *args, **kwargs)

    @action(detail=True, methods=['post'], permission_classes=[IsAdmin])
    def reset_password(self, request, pk=None):
        user = self.get_object()
        new_password = request.data.get('password')
        if new_password:
            user.set_password(new_password)
            user.save()
            return Response({'status': 'Password reset successfully'})
        return Response({'error': 'Password required'}, status=400)
    
    @action(detail=False, methods=['get'])
    def role_choices(self, request):
        choices = [
            {'key': key, 'label': label}
            for key, label in CustomUser.ROLE_CHOICES
        ]
        return Response(choices)
    
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def dashboard_summary(request):
    today = timezone.now().date()
    today_meals = MealConsumption.objects.filter(date=today)
    total_people_today = sum(1 + len(meal.additional_people or []) for meal in today_meals)
    summary = {
        'total_employees': Employee.objects.count(),
        'active_employees': Employee.objects.filter(is_active=True).count(),
        'total_inventory_items': InventoryItem.objects.filter(is_active=True).count(),
        'low_stock_items': InventoryItem.objects.filter(
            current_stock__lte=F('minimum_stock'), is_active=True
        ).count(),
        'total_food_items': FoodItem.objects.filter(is_active=True).count(),
        'active_subscriptions': 0,
        'today_consumption': total_people_today,
    }
    return Response(DashboardSummarySerializer(summary).data)

# Employee ViewSet
class EmployeeViewSet(viewsets.ModelViewSet):
    queryset = Employee.objects.all()
    serializer_class = EmployeeSerializer
    permission_classes = [IsAdminOrReadOnly]
    parser_classes = [JSONParser, MultiPartParser] 

    @action(detail=False, methods=['get'])
    def active(self, request):
        """Get only active employees"""
        active_employees = self.get_queryset().filter(is_active=True)
        serializer = self.get_serializer(active_employees, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'], url_path='mealtracker-data')
    def mealtracker_data(self, request):
        """Return active employees filtered by the work location ID provided or by the requesting user’s location if no location ID is specified."""
        location_id = request.query_params.get('location_id')
        if location_id:
            loc_obj = WorkLocation.objects.get(id=location_id)
            user_location_name = loc_obj.name
        else:
            user_location_name = request.user.location
        if not user_location_name:
            return Response({"detail": "User does not have a location set."}, status=400)
        work_location = WorkLocation.objects.filter(name__iendswith=user_location_name.strip()).first()
        employees = self.get_queryset().filter(is_active=True, work_location=work_location)

        serializer = self.get_serializer(employees, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def toggle_status(self, request, pk=None):
        """Toggle employee active status"""
        employee = self.get_object()
        employee.is_active = not employee.is_active
        employee.save()
        return Response({
            'success': True,
            'is_active': employee.is_active,
            'message': f'Employee {"activated" if employee.is_active else "deactivated"}'
        })

    @action(detail=False, methods=['post'], url_path='upload-csv')
    def upload_csv_or_excel(self, request):
        """Upload and create multiple employees from a CSV or Excel file"""
        file = request.FILES.get('file')
        if not file:
            return Response({'error': 'Please upload a file.'}, status=400)

        extension = file.name.split('.')[-1].lower()
        created = 0
        failed = []

        try:
            if extension == 'csv':
                decoded_file = file.read().decode('utf-8')
                io_string = io.StringIO(decoded_file)
                reader = csv.DictReader(io_string)
                rows = list(reader)

            elif extension in ['xls', 'xlsx']:
                df = pd.read_excel(file)
                df = df.replace([float('inf'), float('-inf')], 0).fillna('')
                rows = df.to_dict(orient='records')

            else:
                return Response({'error': 'Unsupported file type. Please upload a CSV or Excel file.'}, status=400)

        except Exception as e:
            return Response({'error': f'File parsing error: {str(e)}'}, status=400)

        for row in rows:
            location_name_raw = row.get('work_location', '')
            work_obj = WorkLocation.objects.filter(name__iendswith=location_name_raw.strip()).first()
            if not work_obj:
                failed.append({'row': row, 'errors': f'WorkLocation ending with "{location_name_raw}" not found'})
                continue
            work_loc_id = work_obj.id
            row['work_location_id'] = work_loc_id
            is_active_raw = row.get('is_active')
            if is_active_raw is None or is_active_raw == '':
                row['is_active'] = True  # default if not provided
            else:
                row['is_active'] = str(is_active_raw).lower() in ['true', '1', 'yes']

            serializer = self.get_serializer(data=row)
            if serializer.is_valid():
                try:
                    serializer.save()
                    created += 1
                except Exception as e:
                    failed.append({'row': row, 'errors': str(e)})
            else:
                failed.append({'row': row, 'errors': serializer.errors})

        return Response({
            'successfully_created': created,
            'failed_entries': failed
        }, status=status.HTTP_201_CREATED)
    
# Location ViewSet
class KitchenLocationViewSet(viewsets.ModelViewSet):
    queryset = KitchenLocation.objects.all()
    serializer_class = KitchenLocationSerializer

class ServingLocationViewSet(viewsets.ModelViewSet):
    queryset = ServingLocation.objects.all()
    serializer_class = ServingLocationSerializer

class WorkLocationViewSet(viewsets.ModelViewSet):
    queryset = WorkLocation.objects.all()
    serializer_class = WorkLocationSerializer

# def deduct_inventory_for_menu(daily_menu):
#     no_of_serves = daily_menu.no_of_serves or 10
#     scale_factor = Decimal(no_of_serves) / Decimal(10)

#     for food_item in daily_menu.food_items.all():
#         try:
#             recipe = Recipe.objects.get(food_item=food_item, is_active=True)
#         except Recipe.DoesNotExist:
#             continue

#         ingredients = RecipeIngredient.objects.filter(food_item=food_item)

#         for ingredient in ingredients:
#             scaled_qty = ingredient.quantity * scale_factor
#             inventory_item = ingredient.inventory_item

#             if inventory_item.current_stock >= scaled_qty:
#                 inventory_item.current_stock -= scaled_qty
#                 inventory_item.save()
#             else:
#                 raise ValueError(f"Insufficient stock for {inventory_item.name}")

class DailyMenuViewSet(viewsets.ModelViewSet):
    queryset = DailyMenu.objects.all()
    serializer_class = DailyMenuSerializer
    parser_classes = [JSONParser, MultiPartParser] 

    def perform_create(self, serializer):
        instance = serializer.save()
        # deduct_inventory_for_menu(instance)

    @action(detail=False, methods=['get'], url_path='calculate-availability')
    def calculate_availability(self, request):
        daily_menu_id = request.query_params.get('id')
        if not daily_menu_id:
            return Response({'error': 'Missing DailyMenu id'}, status=400)
        try:
            instance = DailyMenu.objects.get(id=daily_menu_id)
        except DailyMenu.DoesNotExist:
            return Response({'error': 'DailyMenu not found.'}, status=404)

        no_of_serves = instance.no_of_serves or 1
        food_items = instance.food_items.all()
        kitchen_location = instance.kitchen_location

        combined_ingredients = defaultdict(lambda: {'required': Decimal('0.0'), 'unit': ''})
        per_item_requirements = {}

        for food_item in food_items:
            item_results = []
            ingredients = RecipeIngredient.objects.filter(food_item=food_item)

            for ingredient in ingredients:
                per_serving_qty = ingredient.quantity / Decimal('10')
                required_qty = per_serving_qty * Decimal(no_of_serves)

                key = ingredient.inventory_item.name
                combined_ingredients[key]['required'] += required_qty
                combined_ingredients[key]['unit'] = ingredient.unit

                item_results.append({
                    'ingredient': key,
                    'required': f"{required_qty:.2f} {ingredient.unit}",
                })

            per_item_requirements[food_item.name] = item_results

        availability_summary = []

        for name, data in combined_ingredients.items():
            inventory_item_name = InventoryItemName.objects.filter(name=name).first()
            if not inventory_item_name:
                available = Decimal('0')
            else:
                available = InventoryItem.objects.filter(
                    name=inventory_item_name,
                    kitchen_location=kitchen_location,
                    is_active=True
                ).aggregate(total=Sum('current_stock'))['total'] or Decimal('0')

            status_label = 'Sufficient' if available >= data['required'] else 'Insufficient'

            availability_summary.append({
                'ingredient': name,
                'required': f"{data['required']:.2f} {data['unit']}",
                'available': f"{available:.2f} {data['unit']}",
                'status': status_label
            })

        return Response({
            'summary': availability_summary,
            'item_wise_requirements': per_item_requirements
        }, status=status.HTTP_200_OK)

    @action(detail=False, methods=['post'], url_path='upload-data')
    def upload_csv_or_excel(self, request):
        file = request.FILES.get('file')
        if not file:
            return Response({'error': 'No file uploaded.'}, status=400)

        extension = file.name.split('.')[-1].lower()
        created = 0
        failed = []
        SHEETNAME = "DailyMenu"
        try:
            if extension == 'csv':
                decoded_file = file.read().decode('utf-8')
                io_string = io.StringIO(decoded_file)
                reader = csv.DictReader(io_string)
                rows = list(reader)
            elif extension in ['xls', 'xlsx']:
                xls = pd.ExcelFile(file)
                if SHEETNAME not in xls.sheet_names:
                    return Response({'error': f"Sheet '{SHEETNAME}' not found in Excel file."}, status=400)

                df = pd.read_excel(xls, sheet_name=SHEETNAME)
                df = df.replace([float('inf'), float('-inf')], 0).fillna('')
                rows = df.to_dict(orient='records')
            else:
                return Response({'error': 'Unsupported file type. Please upload a CSV or Excel file.'}, status=400)
        except Exception as e:
            return Response({'error': f'File parsing error: {str(e)}'}, status=400)

        # Maps for KitchenLocation, ServingLocation, FoodItem by normalized name
        kitchen_map = {normalize(loc.name): loc.id for loc in KitchenLocation.objects.all()}
        serving_location_map = {normalize(loc.name): loc.id for loc in ServingLocation.objects.all()}
        food_item_map = {normalize(item.name): item.id for item in FoodItem.objects.all()}

        for row in rows:
            try:
                # Kitchen Location ID
                location_name_raw = row.get('kitchen_location', '')
                kitchen_obj = KitchenLocation.objects.filter(name__iendswith=location_name_raw.strip()).first()
                if not kitchen_obj:
                    failed.append({'row': row, 'errors': f'KitchenLocation ending with "{location_name_raw}" not found'})
                    continue
                kitchen_id = kitchen_obj.id

                # Serving Location IDs
                serving_locations_raw = row.get('serving_locations', '')
                serving_location_names = [s.strip() for s in serving_locations_raw.split(',') if s.strip()]
                serving_location_ids = []
                for name in serving_location_names:
                    obj = ServingLocation.objects.filter(name__iendswith=name).first()
                    if obj:
                        serving_location_ids.append(obj.id)
                    else:
                        failed.append({'row': row, 'errors': f'ServingLocation ending with "{name}" not found'})
                        break
                if failed and failed[-1]['row'] == row:
                    continue  # skip if any serving location not found

                # Food Item IDs
                food_items_raw = row.get('food_items', '')
                food_item_names = [f.strip() for f in food_items_raw.split(',') if f.strip()]
                food_item_ids = []
                for name in food_item_names:
                    obj = FoodItem.objects.filter(name__iendswith=name).first()
                    if obj:
                        food_item_ids.append(obj.id)
                    else:
                        failed.append({'row': row, 'errors': f'FoodItem ending with "{name}" not found'})
                        break
                if failed and failed[-1]['row'] == row:
                    continue  # skip if any food item not found

                no_of_serves = int(row['no_of_serves'])
                rate = float(row['rate'])

            except (ValueError, TypeError) as e:
                failed.append({'row': row, 'errors': 'Invalid numeric or list values'})
                continue

            data = row.copy()
            data.pop('serving_locations', None)
            data.pop('food_items', None)
            data['kitchen_location_id'] = kitchen_id
            data['serving_location_ids'] = serving_location_ids
            data['food_item_ids'] = food_item_ids
            data['no_of_serves'] = no_of_serves
            data['rate'] = rate

            serializer = self.get_serializer(data=data)
            if serializer.is_valid():
                try:
                    instance = serializer.save()
                    # If your serializer or model requires, you may still need to set M2M relations here:
                    if serving_location_ids:
                        instance.serving_location.set(serving_location_ids)
                    if food_item_ids:
                        instance.food_items.set(food_item_ids)
                    created += 1
                except Exception as e:
                    failed.append({'row': row, 'errors': str(e)})
            else:
                failed.append({'row': row, 'errors': serializer.errors})

        return Response({
            'successfully_created': created,
            'failed_entries': failed
        }, status=status.HTTP_201_CREATED)


class RecipeIngredientViewSet(viewsets.ModelViewSet):
    queryset = RecipeIngredient.objects.all()
    serializer_class = RecipeIngredientSerializer
    permission_classes = [IsAdminOrReadOnly]
    parser_classes = [JSONParser, MultiPartParser] 
    def get_queryset(self):
        queryset = RecipeIngredient.objects.all()
        food_item_id = self.request.query_params.get('food_item_id')
        if food_item_id:
            queryset = queryset.filter(food_item_id=food_item_id)
        return queryset

    @action(detail=False, methods=['post'], url_path='upload-data')
    def upload_recipe_ingredient(self, request):
        file = request.FILES.get('file')
        if not file:
            return Response({'error': 'No file uploaded.'}, status=400)

        extension = file.name.split('.')[-1].lower()
        created = 0
        failed = []
        SHEETNAME = "Ingredients"

        try:
            if extension == 'csv':
                decoded_file = file.read().decode('utf-8')
                io_string = io.StringIO(decoded_file)
                reader = csv.DictReader(io_string)
                rows = list(reader)
            elif extension in ['xls', 'xlsx']:
                xls = pd.ExcelFile(file)
                if SHEETNAME not in xls.sheet_names:
                    return Response({'error': f"Sheet '{SHEETNAME}' not found in Excel file."}, status=400)

                df = pd.read_excel(xls, sheet_name=SHEETNAME)
                df = df.replace([float('inf'), float('-inf')], 0).fillna('')
                rows = df.to_dict(orient='records')
            else:
                return Response({'error': 'Unsupported file type. Please upload CSV or Excel.'}, status=400)
        except Exception as e:
            return Response({'error': f'File parsing error: {str(e)}'}, status=400)

        for row in rows:
            try:
                food_item_name = row.get('food_item', '').strip()
                inventory_item_name = row.get('inventory_item', '').strip()

                food_item_obj = FoodItem.objects.get(name__iexact=food_item_name)
                inventory_item_obj = InventoryItemName.objects.get(name__iexact=inventory_item_name)

                data = row.copy()
                data['food_item_id'] = food_item_obj.id
                data['inventory_item_id'] = inventory_item_obj.id

                # Validate and convert quantity and unit if needed
                data['quantity'] = float(data.get('quantity', 0))

                serializer = self.get_serializer(data=data)
                if serializer.is_valid():
                    serializer.save(recorded_by=request.user)
                    created += 1
                else:
                    failed.append({'row': row, 'errors': serializer.errors})

            except FoodItem.DoesNotExist:
                failed.append({'row': row, 'errors': f'FoodItem "{food_item_name}" does not exist.'})
            except InventoryItemName.DoesNotExist:
                failed.append({'row': row, 'errors': f'InventoryItemName "{inventory_item_name}" does not exist.'})
            except ValueError as ve:
                failed.append({'row': row, 'errors': f'Invalid value: {str(ve)}'})
            except Exception as e:
                failed.append({'row': row, 'errors': str(e)})

        return Response({
            'successfully_created': created,
            'failed_entries': failed
        }, status=status.HTTP_201_CREATED)
   
# Inventory ViewSet
class InventoryItemNameViewSet(viewsets.ModelViewSet):
    queryset = InventoryItemName.objects.all()
    serializer_class = InventoryItemNameSerializer
    permission_classes = [IsAdminOrReadOnly]
    parser_classes = [JSONParser, MultiPartParser] 

    @action(detail=False, methods=['post'], url_path='upload-data')
    def upload_inventory_items(self, request):
        file = request.FILES.get('file')
        if not file:
            return Response({'error': 'No file uploaded.'}, status=400)

        extension = file.name.split('.')[-1].lower()
        created = 0
        failed = []
        SHEETNAME = "InventoryItemNames"

        try:
            if extension == 'csv':
                decoded_file = file.read().decode('utf-8')
                io_string = io.StringIO(decoded_file)
                reader = csv.DictReader(io_string)
                rows = list(reader)
            elif extension in ['xls', 'xlsx']:
                df = pd.read_excel(file, sheet_name=SHEETNAME)
                rows = df.to_dict(orient='records')
            else:
                return Response({'error': 'Unsupported file type. Please upload CSV or Excel.'}, status=400)
        except Exception as e:
            return Response({'error': f'File parsing error: {str(e)}'}, status=400)

        # Build normalized category map once
        category_map = {
            normalize(cat.category): cat.id
            for cat in Category.objects.all()
        }

        for row in rows:
            cat_name = row.get("category")
            if cat_name:
                normalized_key = normalize(cat_name)
                category_id = category_map.get(normalized_key)

                if not category_id:
                    failed.append({
                        'row': row,
                        'errors': f'Category "{cat_name}" not found (normalized as "{normalized_key}")'
                    })
                    continue

                row["category_id"] = category_id
                row.pop("category", None)  # Remove original name
            else:
                failed.append({'row': row, 'errors': 'Missing category'})
                continue

            serializer = self.get_serializer(data=row)
            if serializer.is_valid():
                try:
                    serializer.save()
                    created += 1
                except Exception as e:
                    failed.append({'row': row, 'errors': str(e)})
            else:
                failed.append({'row': row, 'errors': serializer.errors})

        return Response({
            'successfully_created': created,
            'failed_entries': failed
        }, status=status.HTTP_201_CREATED)

class InventoryItemViewSet(viewsets.ModelViewSet):
    queryset = InventoryItem.objects.all()
    serializer_class =  InventoryItemSerializer
    permission_classes = [IsAdminOrReadOnly]
    
    @action(detail=False, methods=['get'])
    def low_stock(self, request):
        """Get items with low stock"""
        items = self.queryset.filter(current_stock__lte=F('minimum_stock'), is_active=True)
        serializer = self.get_serializer(items, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def expiring_soon(self, request):
        """Get items expiring in next 7 days"""
        next_week = timezone.now().date() + timedelta(days=7)
        items = self.queryset.filter(
            expiry_date__lte=next_week,
            expiry_date__gte=timezone.now().date(),
            is_active=True
        )
        serializer = self.get_serializer(items, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def extend_expiry(self, request):
        """Extend expiry_date of all items by the no_days passed"""
        no_days = request.query_params.get('no_days')
        item_id = request.query_params.get('id')

        if not item_id or not no_days:
            return Response({'error': 'Both id and no_days parameters are required.'}, status=status.HTTP_400_BAD_REQUEST )

        try:
            item = InventoryItem.objects.get(id=item_id)
        except InventoryItem.DoesNotExist:
            return Response({'error': 'Inventory item not found.'}, status=status.HTTP_404_NOT_FOUND)

        try:
            days = int(no_days)
        except ValueError:
            return Response({'error': 'no_days must be an integer.'}, status=status.HTTP_400_BAD_REQUEST)

        if item.expiry_date:
            item.expiry_date += timedelta(days=days)
            item.save()
            serializer = self.get_serializer(item)
            return Response({
                'message': f'Expiry date extended by {days} days.',
                'updated_item': serializer.data})
        else:
            return Response({'error': 'Item does not have an expiry_date set.'}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['post'], url_path='upload-data')
    def upload_data(self, request):
        file = request.FILES.get('file')
        if not file:
            return Response({'error': 'No file uploaded.'}, status=400)

        extension = file.name.split('.')[-1].lower()
        created = 0
        failed = []

        SHEETNAME = "InventoryItems"

        try:
            if extension == 'csv':
                decoded_file = file.read().decode('utf-8')
                io_string = io.StringIO(decoded_file)
                reader = csv.DictReader(io_string)
                rows = list(reader)
            elif extension in ['xls', 'xlsx']:
                df = pd.read_excel(file, sheet_name=SHEETNAME)
                rows = df.to_dict(orient='records')
            else:
                return Response({'error': 'Unsupported file type. Please upload CSV or Excel.'}, status=400)
        except Exception as e:
            return Response({'error': f'File parsing error: {str(e)}'}, status=400)

        item_name_map = {normalize(item.name): item.id for item in InventoryItemName.objects.all()}
        kitchen_map = {normalize(loc.name): loc.id for loc in KitchenLocation.objects.all()}

        for row in rows:
            item_name_raw = row.get('name')
            location_name_raw = row.get('kitchen_location')

            norm_item = normalize(item_name_raw or "")
            norm_location = normalize(location_name_raw or "")

            # Match InventoryItemName
            item_id = item_name_map.get(norm_item)
            if not item_id:
                failed.append({'row': row, 'errors': f'InventoryItemName "{item_name_raw}" not found'})
                continue
            row['name_id'] = item_id

            # Match KitchenLocation
            kitchen_id = kitchen_map.get(norm_location)
            if not kitchen_id:
                failed.append({'row': row, 'errors': f'KitchenLocation "{location_name_raw}" not found'})
                continue
            row['kitchen_location_id'] = kitchen_id

            # category and unit will be derived from InventoryItemName in model.save()
            serializer = self.get_serializer(data=row)
            if serializer.is_valid():
                try:
                    serializer.save()
                    created += 1
                except Exception as e:
                    failed.append({'row': row, 'errors': str(e)})
            else:
                failed.append({'row': row, 'errors': serializer.errors})

        return Response({
            'successfully_created': created,
            'failed_entries': failed
        }, status=status.HTTP_201_CREATED)

class PurchasedInventoryItemsView(generics.ListAPIView):
    serializer_class = InventoryItemSerializer

    def get_queryset(self):
        return InventoryItem.objects.filter(category__category='Food', is_active=True)
    
class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer

    @action(detail=False, methods=['post'], url_path='upload-data')
    def upload_data(self, request):
        file = request.FILES.get('file')
        if not file:
            return Response({'error': 'No file uploaded.'}, status=400)

        extension = file.name.split('.')[-1].lower()
        created = 0
        failed = []
        SHEETNAME = "Category"
        try:
            if extension == 'csv':
                decoded_file = file.read().decode('utf-8')
                io_string = io.StringIO(decoded_file)
                reader = csv.DictReader(io_string)
                rows = list(reader)
            elif extension in ['xls', 'xlsx']:
                df = pd.read_excel(file, sheet_name=SHEETNAME)
                rows = df.to_dict(orient='records')
            else:
                return Response({'error': 'Unsupported file type. Please upload CSV or Excel.'}, status=400)
        except Exception as e:
            return Response({'error': f'File parsing error: {str(e)}'}, status=400)

        for row in rows:
            serializer = self.get_serializer(data=row)
            if serializer.is_valid():
                try:
                    serializer.save()
                    created += 1
                except Exception as e:
                    failed.append({'row': row, 'errors': str(e)})
            else:
                failed.append({'row': row, 'errors': serializer.errors})

        return Response({
            'successfully_created': created,
            'failed_entries': failed
        }, status=status.HTTP_201_CREATED)

# Food Item ViewSet
class FoodItemViewSet(viewsets.ModelViewSet):
    queryset = FoodItem.objects.all()
    serializer_class = FoodItemSerializer
    permission_classes = [IsAdminOrReadOnly]
    parser_classes = [JSONParser, MultiPartParser] 
    
    @action(detail=False, methods=['get'])
    def by_category(self, request):
        """Get food items grouped by category"""
        category = request.query_params.get('category')
        if category:
            items = self.queryset.filter(category=category, is_active=True)
        else:
            items = self.queryset.filter(is_active=True)
        serializer = self.get_serializer(items, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def categories(self, request):
        """Get all food categories"""
        categories = self.queryset.values_list('category', flat=True).distinct()
        return Response(list(categories))
    
    @action(detail=False, methods=['get'])
    def preparation_choices(self, request):
        choices = [{'key': key, 'label': label} for key, label in FoodItem.PREPARATION_TYPE_CHOICES]
        return Response(choices)

    @action(detail=False, methods=['get'])
    def meal_choices(self, request):
        choices = [{'key': key, 'label': label} for key, label in FoodItem._meta.get_field('meal_types').choices]
        return Response(choices)

    @action(detail=False, methods=['get'])
    def preparation_choices(self, request):
        choices = [{'key': key, 'label': label} for key, label in FoodItem.PREPARATION_TYPE_CHOICES]
        return Response(choices)

    @action(detail=False, methods=['get'])
    def meal_choices(self, request):
        choices = [{'key': key, 'label': label} for key, label in FoodItem._meta.get_field('meal_types').choices]
        return Response(choices)

    @action(detail=False, methods=['post'], url_path='upload-data')
    def upload_food_items(self, request):
        file = request.FILES.get('file')
        if not file:
            return Response({'error': 'No file uploaded.'}, status=400)

        extension = file.name.split('.')[-1].lower()
        created = 0
        failed = []
        SHEETNAME = "FoodItems"
        try:
            if extension == 'csv':
                decoded_file = file.read().decode('utf-8')
                io_string = io.StringIO(decoded_file)
                reader = csv.DictReader(io_string)
                rows = list(reader)
            elif extension in ['xls', 'xlsx']:
                df = pd.read_excel(file, sheet_name=SHEETNAME)
                rows = df.to_dict(orient='records')
            else:
                return Response({'error': 'Unsupported file type. Please upload CSV or Excel.'}, status=400)
        except Exception as e:
            return Response({'error': f'File parsing error: {str(e)}'}, status=400)

        # Map valid choices for easy normalization
        meal_type_map = {normalize(choice[0]): choice[0] for choice in FoodItem._meta.get_field('meal_types').choices}
        prep_type_map = { normalize(choice[0]): choice[0] for choice in FoodItem._meta.get_field('preparation_type').choices}

        for row in rows:
            raw_meal = row.get("meal_types", "")
            normalized_meal = normalize(raw_meal)
            if normalized_meal in meal_type_map:
                row["meal_types"] = meal_type_map[normalized_meal]
            else:
                failed.append({'row': row, 'errors': f'Meal type "{raw_meal}" is invalid'})
                continue

            raw_prep = row.get("preparation_type", "")
            normalized_prep = normalize(raw_prep)
            if normalized_prep in prep_type_map:
                row["preparation_type"] = prep_type_map[normalized_prep]
            else:
                failed.append({'row': row, 'errors': f'Preparation type "{raw_prep}" is invalid'})
                continue

            # Proceed with validation and save
            serializer = self.get_serializer(data=row)
            if serializer.is_valid():
                try:
                    serializer.save()
                    created += 1
                except Exception as e:
                    failed.append({'row': row, 'errors': str(e)})
            else:
                failed.append({'row': row, 'errors': serializer.errors})

        return Response({
            'successfully_created': created,
            'failed_entries': failed
        }, status=status.HTTP_201_CREATED)
    
    @action(detail=False, methods=['get'], url_path='calculate-availability')
    def calculate_availability(self, request):
        food_item_id = request.query_params.get('id')
        no_of_serves = request.query_params.get('no_of_serves')
        kitchen_location = request.query_params.get('kitchen_location')

        if not all([food_item_id, no_of_serves, kitchen_location]):
            return Response({'error': 'Missing required query parameters.'}, status=400)

        try:
            food_item = FoodItem.objects.get(id=food_item_id)
        except FoodItem.DoesNotExist:
            return Response({'error': 'Fooditem not found.'}, status=404)

        results = {}
        item_results = []
        ingredients = RecipeIngredient.objects.filter(food_item=food_item)
        
        for ingredient in ingredients:
            per_serving_qty = ingredient.quantity / Decimal('10')
            required_qty = per_serving_qty * Decimal(no_of_serves)
            available_stock = InventoryItem.objects.filter(
                name=ingredient.inventory_item,  
                kitchen_location=kitchen_location,
                is_active=True
            ).aggregate(total=Sum('current_stock'))['total'] or Decimal('0')

            item_results.append({
                'ingredient': ingredient.inventory_item.name,
                'required': f"{required_qty:.2f} {ingredient.unit}",
                'available': f"{available_stock:.2f} {ingredient.unit}",
                'status': "Sufficient" if available_stock >= required_qty else "Insufficient"
            })

        results[food_item.name] = item_results
        return Response(results, status=status.HTTP_200_OK)
    
# Meal Consumption ViewSet
class MealConsumptionViewSet(viewsets.ModelViewSet):
    queryset = MealConsumption.objects.all()
    serializer_class = MealConsumptionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = super().get_queryset().order_by('-date')
        params = self.request.query_params
        if params.get('employee_id'):
            qs = qs.filter(employee_id=params['employee_id'])
        if params.get('month') and params.get('year'):
            qs = qs.annotate(
                month=ExtractMonth('date'),
                year=ExtractYear('date')
            ).filter(month=params['month'], year=params['year'])
        else:
            if params.get('date_from'):
                qs = qs.filter(date__gte=params['date_from'])
            if params.get('date_to'):
                qs = qs.filter(date__lte=params['date_to'])
        return qs

    @action(detail=False, methods=['get'])
    def today(self, request):
        """Get today's records (including num_people)"""
        qs = self.get_queryset().filter(date=timezone.now().date())
        return Response(self.get_serializer(qs, many=True).data)

    @action(detail=False, methods=['get'])
    def report(self, request):
        """Get consumption report (grouped by meal_type, counting all people)"""
        date_from = request.query_params.get('date_from', timezone.now().date())
        date_to = request.query_params.get('date_to', timezone.now().date())

        records = self.queryset.filter(date__range=[date_from, date_to])

        report_data = defaultdict(lambda: {'count': 0, 'total_amount': 0.0})

        for record in records:
            meal_type = record.meal_type
            num_people = 1 + len(record.additional_people or [])
            report_data[meal_type]['count'] += num_people
            report_data[meal_type]['total_amount'] += float(record.rate)

        return Response([
            {
                'meal_type': meal_type,
                'count': data['count'],
                'total_amount': round(data['total_amount'], 2)
            }
            for meal_type, data in report_data.items()
        ])

    @action(detail=False, methods=['get'])
    def monthly_summary(self, request):
        """Get summary for employee in a specific month and year (with real people count)"""
        employee_id = request.query_params.get('employee_id')
        month = request.query_params.get('month')
        year = request.query_params.get('year')

        if not all([employee_id, month, year]):
            return Response({'error': 'employee_id, month, and year are required'}, status=400)

        queryset = self.queryset.filter(employee_id=employee_id).annotate(
            month_value=ExtractMonth('date'),
            year_value=ExtractYear('date')
        ).filter(
            month_value=month,
            year_value=year
        )

        total_people = 0
        total_amount = 0.0
        distribution = defaultdict(lambda: {'count': 0, 'total': 0.0})

        for record in queryset:
            meal_type = record.meal_type
            num_people = 1 + len(record.additional_people or [])
            total_people += num_people
            total_amount += float(record.rate)
            distribution[meal_type]['count'] += num_people
            distribution[meal_type]['total'] += float(record.rate)

        return Response({
            'total_meals': total_people,
            'total_amount': round(total_amount, 2),
            'meal_distribution': [
                {
                    'meal_type': meal_type,
                    'count': data['count'],
                    'total': round(data['total'], 2)
                } for meal_type, data in distribution.items()
            ]
        })

    @action(detail=False, methods=['get'])
    def by_location(self, request):
        """Get records by consumption location (with num_people in output)"""
        consumption_location = request.query_params.get('consumption_location')
        if consumption_location:
            consumption = self.queryset.filter(consumption_location=consumption_location)
        else:
            consumption = self.queryset.filter()
        return Response(self.get_serializer(consumption, many=True).data)
     
class SpecialLunchRateView(viewsets.ModelViewSet):
    queryset = SpecialLunchRate.objects.all()
    serializer_class = SpecialLunchRateSerializer
    
    
# Recipe ViewSet
class RecipeViewSet(viewsets.ModelViewSet):
    queryset = Recipe.objects.all()
    serializer_class = RecipeSerializer
    permission_classes = [IsAdminOrReadOnly]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        food_item_id = self.request.query_params.get('food_item_id')
        if food_item_id:
            queryset = queryset.filter(food_item_id=food_item_id)
        return queryset
    
    @action(detail=False, methods=['get'])
    def active(self, request):
        """Get active recipes"""
        active_recipes = self.queryset.filter(is_active=True)
        serializer = self.get_serializer(active_recipes, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def toggle_status(self, request, pk=None):
        """Toggle recipe active status"""
        recipe = self.get_object()
        recipe.is_active = not recipe.is_active
        recipe.save()
        return Response({
            'success': True,
            'is_active': recipe.is_active,
            'message': f'Recipe {"activated" if recipe.is_active else "deactivated"}'
        })
    
    @action(detail=True, methods=['get'], url_path='calculate-requirements')
    def calculate_requirements(self, request, pk=None):
        """Calculate recipe requirements for given servings"""
        try:
            recipe = self.get_object()
            servings = int(request.query_params.get('servings', recipe.servings))
            if recipe.servings == 0:
                return Response({"error": "Recipe servings cannot be zero"}, status=400)
            
            serving_ratio = Decimal(servings) / Decimal(recipe.servings)
            ingredients = []
            missing_ingredients = []
            
            for ingredient in recipe.ingredients.all():
                required_quantity = ingredient.quantity * serving_ratio
                inventory_item = ingredient.inventory_item
                available_quantity = inventory_item.current_stock
                
                ingredient_calc = {
                    'inventory_item_id': inventory_item.id,
                    'name': ingredient.name,
                    'required': float(required_quantity),
                    'available': float(available_quantity),
                    'unit': ingredient.unit,
                    'sufficient': available_quantity >= required_quantity
                }
                ingredients.append(ingredient_calc)
                
                if not ingredient_calc['sufficient']:
                    missing_ingredients.append({
                        'inventory_item_id': inventory_item.id,
                        'name': ingredient.name,
                        'quantity': float(required_quantity - available_quantity),
                        'unit': ingredient.unit
                    })
            
            calculation = {
                'recipe': RecipeSerializer(recipe).data,
                'required_servings': servings,
                'ingredients': ingredients,
                'can_prepare': len(missing_ingredients) == 0,
                'missing_ingredients': missing_ingredients
            }
            
            return Response(calculation)
        except Recipe.DoesNotExist:
            return Response({"error": "Recipe not found"}, status=404)
        except ValueError:
            return Response({"error": "Invalid servings value"}, status=400)
        except Exception as e:
            return Response({"error": str(e)}, status=500)

    @action(detail=False, methods=['post'], url_path='upload-data')
    def upload_recipes(self, request):
        file = request.FILES.get('file')
        if not file:
            return Response({'error': 'No file uploaded.'}, status=400)

        extension = file.name.split('.')[-1].lower()
        created = 0
        failed = []
        SHEETNAME = "Recipe"

        def normalize(text):
            return re.sub(r'[^a-z0-9]', '', str(text).lower()) if text else ''

        try:
            if extension == 'csv':
                decoded_file = file.read().decode('utf-8')
                io_string = io.StringIO(decoded_file)
                reader = csv.DictReader(io_string)
                rows = list(reader)
            elif extension in ['xls', 'xlsx']:
                xls = pd.ExcelFile(file)
                if SHEETNAME not in xls.sheet_names:
                    return Response({'error': f"Sheet '{SHEETNAME}' not found in Excel file."}, status=400)
                df = pd.read_excel(xls, sheet_name=SHEETNAME)
                df = df.replace([float('inf'), float('-inf')], 0).fillna('')
                rows = df.to_dict(orient='records')
            else:
                return Response({'error': 'Unsupported file type. Please upload a CSV or Excel file.'}, status=400)
        except Exception as e:
            return Response({'error': f'File parsing error: {str(e)}'}, status=400)

        food_map = {normalize(food.name): food for food in FoodItem.objects.all()}

        for row in rows:
            try:
                food_item_input = row.get('food_item')
                food_item_obj = None
                if str(food_item_input).isdigit():
                    try:
                        food_item_obj = FoodItem.objects.get(id=int(food_item_input))
                    except FoodItem.DoesNotExist:
                        pass
                if not food_item_obj:
                    food_key = normalize(food_item_input)
                    food_item_obj = food_map.get(food_key)

                if not food_item_obj:
                    raise ValueError(f'Food item "{food_item_input}" not found')
                row['food_item_id'] = food_item_obj.id

                row['servings'] = int(row.get('servings', 0))
                row['preparation_time'] = int(row.get('preparation_time', 0))
                row['cooking_time'] = int(row.get('cooking_time', 0))

                instructions_raw = row.get('instructions', '')
                if isinstance(instructions_raw, str):
                    # Split instructions on pattern like "1.", "2.", "3." etc.
                    # This regex splits by digit(s) followed by a dot
                    steps = re.split(r'\d+\.', instructions_raw)
                    # Remove empty strings and strip whitespace
                    instructions = [step.strip() for step in steps if step.strip()]
                    row['instructions'] = instructions
                elif isinstance(instructions_raw, list):
                    row['instructions'] = instructions_raw
                else:
                    row['instructions'] = []

            except (ValueError, TypeError, json.JSONDecodeError) as e:
                failed.append({'row': row, 'errors': str(e)})
                continue

            serializer = self.get_serializer(data=row)
            if serializer.is_valid():
                try:
                    serializer.save()
                    created += 1
                except Exception as e:
                    failed.append({'row': row, 'errors': str(e)})
            else:
                failed.append({'row': row, 'errors': serializer.errors})

        return Response({
            'successfully_created': created,
            'failed_entries': failed
        }, status=status.HTTP_201_CREATED)

class WastageRecordViewSet(viewsets.ModelViewSet):
    queryset = WastageRecord.objects.all()
    serializer_class = WastageRecordSerializer
    permission_classes = [IsAdminOrReadOnly]  # Reuse your existing permission class
   
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            self.perform_create(serializer)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['get'])
    def summary(self, request):
        """Get summary of wastage by reason and total quantity"""
        today = timezone.now().date()
        wastage_summary = WastageRecord.objects.filter(
            date_time__date=today, is_active=True
        ).values('reason').annotate(
            total_quantity=Sum('quantity')
        )
        return Response(list(wastage_summary))

    @action(detail=False, methods=['get'])
    def by_employee(self, request):
        """Get wastage records by employee"""
        employee_id = request.query_params.get('employee_id')
        if employee_id:
            wastage = self.queryset.filter(employee_id=employee_id, is_active=True)
        else:
            wastage = self.queryset.filter(is_active=True)
        serializer = self.get_serializer(wastage, many=True)
        return Response(serializer.data)
    
class WastageListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = WastageRecordSerializer
    queryset = WastageRecord.objects.all().order_by('date_time')

class WastageDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = WastageRecordSerializer
    queryset = WastageRecord.objects.all()

class WastageMonthlyView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = WastageRecordSerializer

    def get_queryset(self):
        year = self.request.query_params.get('year')
        month = self.request.query_params.get('month')
        
        if not (year and month):
            return WastageRecord.objects.none()
        
        try:
            year = int(year)
            month = int(month)
            start_date = datetime(year, month, 1)
            end_date = (
                datetime(year + 1, 1, 1) - timedelta(days=1) 
                if month == 12 
                else datetime(year, month + 1, 1) - timedelta(days=1)
            )
            return WastageRecord.objects.filter(
                date_time__range=(start_date, end_date)
            ).order_by('date_time')
        except (ValueError, TypeError):
            return WastageRecord.objects.none()


class WastageWeeklyView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = WastageRecordSerializer

    def get_queryset(self):
        year = self.request.query_params.get('year')
        month = self.request.query_params.get('month')
        week = self.request.query_params.get('week')
        if year and month and week:
            try:
                year = int(year)
                month = int(month)
                week = int(week)
                # Calculate start of the month
                start_date = datetime(year, month, 1)
                # Approximate week start (e.g., week 1 starts on 1st, week 2 on 8th, etc.)
                week_start = start_date + timedelta(days=(week - 1) * 7)
                week_end = week_start + timedelta(days=6)
                return WastageRecord.objects.filter(
                    date_time__range=(week_start, week_end)
                ).order_by('date_time')
            except ValueError:
                return WastageRecord.objects.none()
        return WastageRecord.objects.all()

class WastageSummaryView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = WastageRecordSerializer
    # Implement summary logic if needed

class WastageByEmployeeView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = WastageRecordSerializer

    def get_queryset(self):
        employee_id = self.request.query_params.get('employee_id')
        qs = WastageRecord.objects.all()
        if employee_id:
             qs = qs.filter(employee__id=employee_id)
        return qs.order_by('date_time')
    
# Kitchen waste
class KitchenWastageRecordViewSet(viewsets.ModelViewSet):
    queryset = KitchenWastageRecord.objects.all()
    serializer_class = KitchenWastageRecordSerializer
    permission_classes = [IsAdminOrReadOnly]  # Reuse your existing permission class
   
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            self.perform_create(serializer)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['get'])
    def summary(self, request):
        """Get summary of wastage by reason and total quantity"""
        today = timezone.now().date()
        wastage_summary = KitchenWastageRecord.objects.filter( wastage_date__date=today, is_active=True).values('reason').annotate( total_quantity=Sum('quantity'))
        return Response(list(wastage_summary))

    @action(detail=False, methods=['get'])
    def by_kitchen(self, request):
        """Get wastage records by kitchen location"""
        kitchen_location = request.query_params.get('kitchen_location')
        if kitchen_location:
            kitchenwastage = self.queryset.filter(kitchen_location=kitchen_location, is_active=True)
        else:
            kitchenwastage = self.queryset.filter(is_active=True)
        serializer = self.get_serializer(kitchenwastage, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def kitchen_wastage_options(self, request):
        choices = [
            {'key': key, 'label': label}
            for key, label in KitchenWastageRecord._meta.get_field('reason').choices
        ]
        return Response(choices)
    
class KitchenWastageListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = KitchenWastageRecordSerializer
    queryset = KitchenWastageRecord.objects.all().order_by('wastage_date')

class KitchenWastageDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = KitchenWastageRecordSerializer
    queryset = KitchenWastageRecord.objects.all()

class KitchenWastageMonthlyView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = KitchenWastageRecordSerializer

    def get_queryset(self):
        year = self.request.query_params.get('year')
        month = self.request.query_params.get('month')
        
        if not (year and month):
            return KitchenWastageRecord.objects.none()
        
        try:
            year = int(year)
            month = int(month)
            start_date = datetime(year, month, 1)
            end_date = (
                datetime(year + 1, 1, 1) - timedelta(days=1) 
                if month == 12 
                else datetime(year, month + 1, 1) - timedelta(days=1)
            )
            return KitchenWastageRecord.objects.filter(
                wastage_date__range=(start_date, end_date)
            ).order_by('wastage_date')
        except (ValueError, TypeError):
            return KitchenWastageRecord.objects.none()

class KitchenWastageWeeklyView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = KitchenWastageRecordSerializer

    def get_queryset(self):
        year = self.request.query_params.get('year')
        month = self.request.query_params.get('month')
        week = self.request.query_params.get('week')
        if year and month and week:
            try:
                year = int(year)
                month = int(month)
                week = int(week)
                # Calculate start of the month
                start_date = datetime(year, month, 1)
                # Approximate week start (e.g., week 1 starts on 1st, week 2 on 8th, etc.)
                week_start = start_date + timedelta(days=(week - 1) * 7)
                week_end = week_start + timedelta(days=6)
                return KitchenWastageRecord.objects.filter(
                    wastage_date__range=(week_start, week_end)
                ).order_by('wastage_date')
            except ValueError:
                return KitchenWastageRecord.objects.none()
        return KitchenWastageRecord.objects.all()

class KitchenWastageSummaryView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = KitchenWastageRecordSerializer
    # Implement summary logic if needed
 
class InventoryWastageRecordViewSet(viewsets.ModelViewSet):
    queryset = InventoryWastage.objects.all()
    serializer_class = InventoryWastageSerializer
    permission_classes = [IsAdminOrReadOnly]  
   
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            self.perform_create(serializer)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'])
    def by_kitchen(self, request):
        """Get wastage records by kitchen location"""
        kitchen_location = request.query_params.get('kitchen_location')
        if kitchen_location:
            kitchenwastage = self.queryset.filter(kitchen_location=kitchen_location, is_active=True)
        else:
            kitchenwastage = self.queryset.filter(is_active=True)
        serializer = self.get_serializer(kitchenwastage, many=True)
        return Response(serializer.data)
     
    @action(detail=False, methods=['get'])
    def inventory_wastage_options(self, request):
        choices = [
            {'key': key, 'label': label}
            for key, label in InventoryWastage._meta.get_field('reason').choices
        ]
        return Response(choices)

# Export Food item data
class DownloadFoodItems(generics.ListAPIView):
    permission_classes = [IsAdminOrReadOnly] 

    def get(self, request, *args, **kwargs):
        food_items = FoodItem.objects.all()
        recipes = Recipe.objects.all()
        ingredients = RecipeIngredient.objects.all()

        # Helper to flatten model instances into dict with model field names as keys
        def flatten_queryset(qs, model):
            data = []
            for obj in qs:
                row = {}
                for field in model._meta.fields:
                    name = field.name
                    value = getattr(obj, name, None)
                    if isinstance(field, ForeignKey):
                        # Use the related object's string representation
                        related_obj = value
                        value = str(related_obj) if related_obj else None
                    # Decode boolean fields
                    elif isinstance(value, bool):
                        value = "Yes" if value else "No"
                    # If the value is a dict (can happen if using serializer data), flatten it
                    elif isinstance(value, dict):
                        # flatten by joining key/value pairs, customize as needed
                        value = "; ".join(f"{k}: {v}" for k, v in value.items())
                    row[name] = value
                data.append(row)
            return pd.DataFrame(data)

        # Create DataFrames with model field headers and flattened data
        df_food_items = flatten_queryset(food_items, FoodItem)
        df_recipes = flatten_queryset(recipes, Recipe)
        df_ingredients = flatten_queryset(ingredients, RecipeIngredient)
        
        for df in [df_food_items, df_recipes, df_ingredients]:
            for col in df.select_dtypes(include=['datetimetz']).columns:
                df[col] = df[col].apply(lambda dt: dt.tz_convert(None) if hasattr(dt, 'tzinfo') else dt)

        # Write to Excel
        with BytesIO() as b:
            with pd.ExcelWriter(b, engine='openpyxl') as writer:
                df_food_items.to_excel(writer, sheet_name='FoodItemData', index=False)
                df_recipes.to_excel(writer, sheet_name='RecipeData', index=False)
                df_ingredients.to_excel(writer, sheet_name='RecipeIngredientData', index=False)

            b.seek(0)
            response = HttpResponse(
                b.read(),
                content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            )
            response['Content-Disposition'] = 'attachment; filename=FoodRecipesExport.xlsx'
            return response

# Excel export of inventory data
class InventoryExportExcelView(APIView):
    permission_classes = [IsAdminOrReadOnly]

    def get(self, request, *args, **kwargs):
        month = request.query_params.get('month')
        year = request.query_params.get('year')
        location = request.query_params.get('location')

        if not year:
            year = datetime.datetime.now().year
        else:
            try:
                year = int(year)
            except ValueError:
                return HttpResponse("Invalid year value", status=400)

        queryset = InventoryItem.objects.filter(purchase_date__year=year)

        try:
            month_int = int(month)
            if 1 <= month_int <= 12:
                queryset = queryset.filter(purchase_date__month=month_int)
        except (ValueError, TypeError):
            pass

        if location:
            queryset = queryset.filter(kitchen_location=location)

        data = []
        for obj in queryset:
            row = {}
            for field in InventoryItem._meta.fields:
                name = field.name
                value = getattr(obj, name, None)

                if isinstance(field, ForeignKey):
                    related_obj = value
                    value = str(related_obj) if related_obj else None

                elif isinstance(value, bool):
                    value = "Yes" if value else "No"

                row[name] = value
            data.append(row)
        if not data:
            return HttpResponse("No inventory data found.", status=204)
        df_inventory = pd.DataFrame(data)
        for col in df_inventory.select_dtypes(include=['datetimetz']).columns:
            df_inventory[col] = df_inventory[col].apply(lambda dt: dt.tz_convert(None) if hasattr(dt, 'tzinfo') else dt)
        df_inventory = df_inventory.drop(columns=['id'], errors='ignore')
        if 'kitchen_location' not in df_inventory.columns:
            df_inventory['kitchen_location'] = 'No Location'
        else:
            df_inventory['kitchen_location'] = df_inventory['kitchen_location'].fillna('No Location')

        with BytesIO() as b:
            with pd.ExcelWriter(b, engine='openpyxl') as writer:
                for location_name, group_df in df_inventory.groupby('kitchen_location'):
                    safe_sheet_name = location_name[:31] if location_name else "No Location"
                    group_df.to_excel(writer, sheet_name=safe_sheet_name, index=False)

            b.seek(0)
            response = HttpResponse(
                b.read(),
                content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            )
            response['Content-Disposition'] = 'attachment; filename=Inventory_Data_By_Location.xlsx'
            return response
           