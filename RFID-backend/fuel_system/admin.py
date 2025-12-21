from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import (
    User, Vehicle, Driver, FuelStation, FuelPump, 
    FuelingTransaction, Alert, AuthorizationLog, 
    MLModelMetrics, VehicleFuelStation
)

# Custom User Admin
@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ['username', 'email', 'role', 'is_staff', 'is_active']
    list_filter = ['role', 'is_staff', 'is_active']
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Custom Fields', {'fields': ('role',)}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('Custom Fields', {'fields': ('role',)}),
    )

# Vehicle Admin
@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = ['license_plate', 'rfid_tag', 'owner_name', 'status', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['license_plate', 'rfid_tag', 'owner_name']
    readonly_fields = ['created_at', 'updated_at']

# Driver Admin
@admin.register(Driver)
class DriverAdmin(admin.ModelAdmin):
    list_display = ['driver_name', 'driver_license', 'vehicle', 'contact_phone']
    search_fields = ['driver_name', 'driver_license']
    readonly_fields = ['created_at', 'updated_at']

# Fuel Station Admin
@admin.register(FuelStation)
class FuelStationAdmin(admin.ModelAdmin):
    list_display = ['station_name', 'location', 'status', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['station_name', 'location']
    readonly_fields = ['created_at', 'updated_at']

# Fuel Pump Admin
@admin.register(FuelPump)
class FuelPumpAdmin(admin.ModelAdmin):
    list_display = ['pump_number', 'station', 'pump_status', 'last_maintenance']
    list_filter = ['pump_status', 'station']
    search_fields = ['pump_number', 'station__station_name']
    readonly_fields = ['created_at', 'updated_at']

# Fueling Transaction Admin
@admin.register(FuelingTransaction)
class FuelingTransactionAdmin(admin.ModelAdmin):
    list_display = ['id', 'vehicle', 'pump', 'fuel_volume', 'status', 'transaction_time']
    list_filter = ['status', 'ml_classification', 'transaction_time']
    search_fields = ['rfid_tag', 'vehicle__license_plate']
    readonly_fields = ['created_at', 'transaction_time']
    date_hierarchy = 'transaction_time'

# Alert Admin
@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ['alert_type', 'severity', 'is_resolved', 'created_at']
    list_filter = ['alert_type', 'severity', 'is_resolved']
    search_fields = ['message']
    readonly_fields = ['created_at']
    date_hierarchy = 'created_at'

# Authorization Log Admin
@admin.register(AuthorizationLog)
class AuthorizationLogAdmin(admin.ModelAdmin):
    list_display = ['rfid_tag', 'authorization_status', 'denial_reason', 'timestamp']
    list_filter = ['authorization_status', 'timestamp']
    search_fields = ['rfid_tag']
    readonly_fields = ['timestamp']
    date_hierarchy = 'timestamp'

# ML Model Metrics Admin
@admin.register(MLModelMetrics)
class MLModelMetricsAdmin(admin.ModelAdmin):
    list_display = ['model_version', 'accuracy', 'is_active', 'deployment_date']
    list_filter = ['is_active', 'created_at']
    readonly_fields = ['created_at']

# Vehicle Fuel Station Admin (Junction Table)
@admin.register(VehicleFuelStation)
class VehicleFuelStationAdmin(admin.ModelAdmin):
    list_display = ['vehicle', 'station', 'is_active', 'authorized_date', 'authorized_by']
    list_filter = ['is_active', 'authorized_date']
    search_fields = ['vehicle__license_plate', 'station__station_name']
    readonly_fields = ['authorized_date']