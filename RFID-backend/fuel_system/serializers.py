from rest_framework import serializers
from .models import (
    User, Vehicle, Driver, FuelStation, FuelPump, 
    FuelingTransaction, Alert, AuthorizationLog, 
    MLModelMetrics, VehicleFuelStation
)

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'role', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']

class DriverSerializer(serializers.ModelSerializer):
    vehicle_license_plate = serializers.CharField(source='vehicle.license_plate', read_only=True)
    
    class Meta:
        model = Driver
        fields = [
            'vehicle', 'driver_name', 'driver_license', 
            'contact_phone', 'contact_email', 'vehicle_license_plate',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']

class FuelingTransactionSerializer(serializers.ModelSerializer):
    vehicle_license_plate = serializers.CharField(source='vehicle.license_plate', read_only=True)
    pump_number = serializers.CharField(source='pump.pump_number', read_only=True)
    station_name = serializers.CharField(source='pump.station.station_name', read_only=True)
    authorized_by_username = serializers.CharField(source='authorized_by.username', read_only=True)
    
    class Meta:
        model = FuelingTransaction
        fields = [
            'id', 'vehicle', 'vehicle_license_plate', 'pump', 'pump_number',
            'station_name', 'rfid_tag', 'fuel_volume', 'fuel_cost',
            'transaction_time', 'duration_seconds', 'status',
            'ml_classification', 'ml_confidence', 'authorized_by',
            'authorized_by_username', 'notes', 'created_at'
        ]
        read_only_fields = ['id', 'transaction_time', 'created_at']

class VehicleSerializer(serializers.ModelSerializer):
    # Using the related_name='driver' from your models.py
    driver_details = DriverSerializer(source='driver', read_only=True)
    driver_name = serializers.SerializerMethodField()
    recent_fuel_history = serializers.SerializerMethodField()
    authorized_stations_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Vehicle
        fields = [
            'id', 'rfid_tag', 'license_plate', 'owner_name', 
            'vehicle_model', 'fuel_capacity', 'status', 
            'driver_details', 'driver_name', 'recent_fuel_history',
            'authorized_stations_count', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_driver_name(self, obj):
        # Because of OneToOneField related_name='driver', 
        # obj.driver refers to the Driver instance
        try:
            if hasattr(obj, 'driver'):
                return obj.driver.driver_name
            return "Unassigned"
        except Exception:
            return "Unassigned"

    def get_recent_fuel_history(self, obj):
        # Fetch last 5 transactions for the history panel in React
        try:
            transactions = FuelingTransaction.objects.filter(vehicle=obj).order_by('-transaction_time')[:5]
            return FuelingTransactionSerializer(transactions, many=True).data
        except Exception:
            return []

    def get_authorized_stations_count(self, obj):
        return obj.authorized_stations.count()

class FuelStationSerializer(serializers.ModelSerializer):
    pumps_count = serializers.SerializerMethodField()
    
    class Meta:
        model = FuelStation
        fields = [
            'id', 'station_name', 'location', 'latitude', 
            'longitude', 'status', 'pumps_count',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_pumps_count(self, obj):
        return obj.pumps.count()

class FuelPumpSerializer(serializers.ModelSerializer):
    station_name = serializers.CharField(source='station.station_name', read_only=True)
    
    class Meta:
        model = FuelPump
        fields = [
            'id', 'station', 'station_name', 'pump_number', 
            'pump_status', 'last_maintenance',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

class FuelingTransactionCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = FuelingTransaction
        fields = [
            'vehicle', 'pump', 'rfid_tag', 'fuel_volume', 
            'fuel_cost', 'duration_seconds', 'notes'
        ]
    
    def validate(self, data):
        if data['vehicle'].rfid_tag != data['rfid_tag']:
            raise serializers.ValidationError("RFID tag does not match the vehicle")
        return data

class AlertSerializer(serializers.ModelSerializer):
    transaction_id = serializers.IntegerField(source='transaction.id', read_only=True)
    resolved_by_username = serializers.CharField(source='resolved_by.username', read_only=True)
    
    class Meta:
        model = Alert
        fields = [
            'id', 'transaction', 'transaction_id', 'alert_type', 
            'severity', 'message', 'is_resolved', 'resolved_by',
            'resolved_by_username', 'resolved_at', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']

class AuthorizationLogSerializer(serializers.ModelSerializer):
    vehicle_license_plate = serializers.CharField(source='vehicle.license_plate', read_only=True, allow_null=True)
    pump_number = serializers.CharField(source='pump.pump_number', read_only=True, allow_null=True)
    
    class Meta:
        model = AuthorizationLog
        fields = [
            'id', 'rfid_tag', 'vehicle', 'vehicle_license_plate',
            'pump', 'pump_number', 'authorization_status',
            'denial_reason', 'timestamp'
        ]
        read_only_fields = ['id', 'timestamp']

class MLModelMetricsSerializer(serializers.ModelSerializer):
    class Meta:
        model = MLModelMetrics
        fields = [
            'id', 'model_version', 'accuracy', 'precision_score',
            'recall_score', 'f1_score', 'training_date',
            'deployment_date', 'is_active', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']

class VehicleFuelStationSerializer(serializers.ModelSerializer):
    vehicle_license_plate = serializers.CharField(source='vehicle.license_plate', read_only=True)
    station_name = serializers.CharField(source='station.station_name', read_only=True)
    authorized_by_username = serializers.CharField(source='authorized_by.username', read_only=True)
    
    class Meta:
        model = VehicleFuelStation
        fields = [
            'id', 'vehicle', 'vehicle_license_plate', 'station',
            'station_name', 'authorized_date', 'authorized_by',
            'authorized_by_username', 'is_active'
        ]
        read_only_fields = ['id', 'authorized_date']

class RFIDAuthorizationRequestSerializer(serializers.Serializer):
    rfid_tag = serializers.CharField(max_length=50)
    pump_id = serializers.IntegerField()

class RFIDAuthorizationResponseSerializer(serializers.Serializer):
    authorized = serializers.BooleanField()
    vehicle_id = serializers.IntegerField(allow_null=True)
    vehicle_license_plate = serializers.CharField(allow_null=True)
    message = serializers.CharField()
    denial_reason = serializers.CharField(allow_null=True, required=False)

class DashboardStatsSerializer(serializers.Serializer):
    total_vehicles = serializers.IntegerField()
    active_vehicles = serializers.IntegerField()
    total_stations = serializers.IntegerField()
    total_pumps = serializers.IntegerField()
    today_transactions = serializers.IntegerField()
    today_fuel_volume = serializers.DecimalField(max_digits=10, decimal_places=2)
    unresolved_alerts = serializers.IntegerField()
    suspicious_transactions_today = serializers.IntegerField()