from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.db.models import Sum, Count, Q
from django.utils import timezone
from datetime import timedelta
from .models import (
    Vehicle, Driver, FuelStation, FuelPump,
    FuelingTransaction, Alert, AuthorizationLog,
    MLModelMetrics, VehicleFuelStation
)
from .serializers import (
    VehicleSerializer, DriverSerializer, FuelStationSerializer,
    FuelPumpSerializer, FuelingTransactionSerializer,
    FuelingTransactionCreateSerializer, AlertSerializer,
    AuthorizationLogSerializer, MLModelMetricsSerializer,
    VehicleFuelStationSerializer, RFIDAuthorizationRequestSerializer,
    RFIDAuthorizationResponseSerializer, DashboardStatsSerializer
)

class VehicleViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Vehicle CRUD operations
    """
    queryset = Vehicle.objects.all().select_related('driver')
    serializer_class = VehicleSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['status', 'rfid_tag', 'license_plate']
    search_fields = ['rfid_tag', 'license_plate', 'owner_name', 'vehicle_model']
    ordering_fields = ['created_at', 'license_plate']
    
    @action(detail=True, methods=['get'])
    def transactions(self, request, pk=None):
        """Get all transactions for a specific vehicle"""
        vehicle = self.get_object()
        transactions = vehicle.transactions.all()[:50]  # Last 50 transactions
        serializer = FuelingTransactionSerializer(transactions, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def authorize_station(self, request, pk=None):
        """Authorize a vehicle for a specific fuel station"""
        vehicle = self.get_object()
        station_id = request.data.get('station_id')
        
        if not station_id:
            return Response(
                {'error': 'station_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            station = FuelStation.objects.get(id=station_id)
            VehicleFuelStation.objects.get_or_create(
                vehicle=vehicle,
                station=station,
                defaults={'authorized_by': request.user}
            )
            return Response({'message': 'Vehicle authorized successfully'})
        except FuelStation.DoesNotExist:
            return Response(
                {'error': 'Station not found'},
                status=status.HTTP_404_NOT_FOUND
            )

class DriverViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Driver CRUD operations
    """
    queryset = Driver.objects.all().select_related('vehicle')
    serializer_class = DriverSerializer
    permission_classes = [IsAuthenticated]
    search_fields = ['driver_name', 'driver_license', 'contact_phone']

class FuelStationViewSet(viewsets.ModelViewSet):
    """
    ViewSet for FuelStation CRUD operations
    """
    queryset = FuelStation.objects.all().prefetch_related('pumps')
    serializer_class = FuelStationSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['status', 'station_name']
    search_fields = ['station_name', 'location']
    
    @action(detail=True, methods=['get'])
    def pumps(self, request, pk=None):
        """Get all pumps for a specific station"""
        station = self.get_object()
        pumps = station.pumps.all()
        serializer = FuelPumpSerializer(pumps, many=True)
        return Response(serializer.data)

class FuelPumpViewSet(viewsets.ModelViewSet):
    """
    ViewSet for FuelPump CRUD operations
    """
    queryset = FuelPump.objects.all().select_related('station')
    serializer_class = FuelPumpSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['pump_status', 'station']
    search_fields = ['pump_number']
    
    @action(detail=True, methods=['patch'])
    def update_status(self, request, pk=None):
        """Update pump status"""
        pump = self.get_object()
        new_status = request.data.get('pump_status')
        
        if new_status not in dict(FuelPump.PUMP_STATUS_CHOICES):
            return Response(
                {'error': 'Invalid pump status'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        pump.pump_status = new_status
        pump.save()
        
        serializer = self.get_serializer(pump)
        return Response(serializer.data)

class FuelingTransactionViewSet(viewsets.ModelViewSet):
    """
    ViewSet for FuelingTransaction CRUD operations
    """
    queryset = FuelingTransaction.objects.all().select_related(
        'vehicle', 'pump', 'pump__station', 'authorized_by'
    )
    permission_classes = [IsAuthenticated]
    filterset_fields = ['status', 'ml_classification', 'vehicle', 'pump']
    search_fields = ['rfid_tag', 'vehicle__license_plate']
    ordering_fields = ['transaction_time', 'fuel_volume']
    
    def get_serializer_class(self):
        if self.action == 'create':
            return FuelingTransactionCreateSerializer
        return FuelingTransactionSerializer
    
    def perform_create(self, serializer):
        transaction = serializer.save()
        # Run ML classification (placeholder - integrate actual ML model)
        self._classify_transaction(transaction)
    
    def _classify_transaction(self, transaction):
        """
        Placeholder for ML classification
        In production, this would call your actual ML model
        """
        # Simple rule-based classification for demo
        classification = 'normal'
        confidence = 0.95
        
        # Check for suspicious patterns
        recent_transactions = FuelingTransaction.objects.filter(
            vehicle=transaction.vehicle,
            transaction_time__gte=timezone.now() - timedelta(hours=1)
        ).count()
        
        if recent_transactions > 3:
            classification = 'suspicious'
            confidence = 0.85
            
            # Create alert
            Alert.objects.create(
                transaction=transaction,
                alert_type='suspicious_activity',
                severity='high',
                message=f'Multiple transactions detected for vehicle {transaction.vehicle.license_plate} within 1 hour'
            )
        
        transaction.ml_classification = classification
        transaction.ml_confidence = confidence
        transaction.save()
    
    @action(detail=False, methods=['get'])
    def recent(self, request):
        """Get recent transactions (last 24 hours)"""
        recent = self.queryset.filter(
            transaction_time__gte=timezone.now() - timedelta(hours=24)
        )[:100]
        serializer = self.get_serializer(recent, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def suspicious(self, request):
        """Get all suspicious transactions"""
        suspicious = self.queryset.filter(
            Q(ml_classification='suspicious') | Q(status='suspicious')
        )[:50]
        serializer = self.get_serializer(suspicious, many=True)
        return Response(serializer.data)

class AlertViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Alert CRUD operations
    """
    queryset = Alert.objects.all().select_related('transaction', 'resolved_by')
    serializer_class = AlertSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['alert_type', 'severity', 'is_resolved']
    ordering_fields = ['created_at', 'severity']
    
    @action(detail=True, methods=['post'])
    def resolve(self, request, pk=None):
        """Resolve an alert"""
        alert = self.get_object()
        alert.is_resolved = True
        alert.resolved_by = request.user
        alert.resolved_at = timezone.now()
        alert.save()
        
        serializer = self.get_serializer(alert)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def unresolved(self, request):
        """Get all unresolved alerts"""
        unresolved = self.queryset.filter(is_resolved=False)
        serializer = self.get_serializer(unresolved, many=True)
        return Response(serializer.data)

class AuthorizationLogViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for AuthorizationLog (read-only)
    """
    queryset = AuthorizationLog.objects.all().select_related('vehicle', 'pump')
    serializer_class = AuthorizationLogSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['authorization_status', 'rfid_tag']
    ordering_fields = ['timestamp']

class MLModelMetricsViewSet(viewsets.ModelViewSet):
    """
    ViewSet for MLModelMetrics CRUD operations
    """
    queryset = MLModelMetrics.objects.all()
    serializer_class = MLModelMetricsSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['is_active', 'model_version']
    ordering_fields = ['created_at']
    
    @action(detail=True, methods=['post'])
    def activate(self, request, pk=None):
        """Activate a model version (deactivates others)"""
        model = self.get_object()
        MLModelMetrics.objects.all().update(is_active=False)
        model.is_active = True
        model.deployment_date = timezone.now()
        model.save()
        
        serializer = self.get_serializer(model)
        return Response(serializer.data)

class VehicleFuelStationViewSet(viewsets.ModelViewSet):
    """
    ViewSet for VehicleFuelStation (Many-to-Many relationship)
    """
    queryset = VehicleFuelStation.objects.all().select_related(
        'vehicle', 'station', 'authorized_by'
    )
    serializer_class = VehicleFuelStationSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['vehicle', 'station', 'is_active']

# RFID Authorization Endpoint (for microcontroller)
@api_view(['POST'])
@permission_classes([AllowAny])  # Consider using API key authentication
def rfid_authorize(request):
    """
    Endpoint for RFID authorization from microcontroller
    Returns authorization status for fueling
    """
    serializer = RFIDAuthorizationRequestSerializer(data=request.data)
    
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    rfid_tag = serializer.validated_data['rfid_tag']
    pump_id = serializer.validated_data['pump_id']
    
    # Log authorization attempt
    log_data = {
        'rfid_tag': rfid_tag,
        'pump_id': pump_id,
        'authorization_status': 'denied',
        'denial_reason': 'Unknown error'
    }
    
    try:
        # Check if vehicle exists and is active
        vehicle = Vehicle.objects.get(rfid_tag=rfid_tag)
        
        if vehicle.status != 'active':
            log_data['denial_reason'] = 'Vehicle is not active'
            log_data['vehicle_id'] = vehicle.id
            AuthorizationLog.objects.create(**log_data)
            
            response_serializer = RFIDAuthorizationResponseSerializer({
                'authorized': False,
                'vehicle_id': vehicle.id,
                'vehicle_license_plate': vehicle.license_plate,
                'message': 'Vehicle is not active',
                'denial_reason': 'Vehicle status: ' + vehicle.status
            })
            return Response(response_serializer.data)
        
        # Check if pump exists
        pump = FuelPump.objects.get(id=pump_id)
        
        if pump.pump_status != 'available':
            log_data['denial_reason'] = 'Pump is not available'
            log_data['vehicle_id'] = vehicle.id
            log_data['pump_id'] = pump.id
            AuthorizationLog.objects.create(**log_data)
            
            response_serializer = RFIDAuthorizationResponseSerializer({
                'authorized': False,
                'vehicle_id': vehicle.id,
                'vehicle_license_plate': vehicle.license_plate,
                'message': 'Pump is not available',
                'denial_reason': f'Pump status: {pump.pump_status}'
            })
            return Response(response_serializer.data)
        
        # Check if vehicle is authorized for this station
        is_authorized = VehicleFuelStation.objects.filter(
            vehicle=vehicle,
            station=pump.station,
            is_active=True
        ).exists()
        
        if not is_authorized:
            log_data['denial_reason'] = 'Vehicle not authorized for this station'
            log_data['vehicle_id'] = vehicle.id
            log_data['pump_id'] = pump.id
            AuthorizationLog.objects.create(**log_data)
            
            response_serializer = RFIDAuthorizationResponseSerializer({
                'authorized': False,
                'vehicle_id': vehicle.id,
                'vehicle_license_plate': vehicle.license_plate,
                'message': 'Vehicle not authorized for this station',
                'denial_reason': 'Station authorization required'
            })
            return Response(response_serializer.data)
        
        # Authorization successful
        log_data['authorization_status'] = 'approved'
        log_data['denial_reason'] = None
        log_data['vehicle_id'] = vehicle.id
        log_data['pump_id'] = pump.id
        AuthorizationLog.objects.create(**log_data)
        
        response_serializer = RFIDAuthorizationResponseSerializer({
            'authorized': True,
            'vehicle_id': vehicle.id,
            'vehicle_license_plate': vehicle.license_plate,
            'message': 'Authorization successful',
            'denial_reason': None
        })
        return Response(response_serializer.data)
        
    except Vehicle.DoesNotExist:
        log_data['denial_reason'] = 'Vehicle not found'
        AuthorizationLog.objects.create(**log_data)
        
        response_serializer = RFIDAuthorizationResponseSerializer({
            'authorized': False,
            'vehicle_id': None,
            'vehicle_license_plate': None,
            'message': 'RFID tag not recognized',
            'denial_reason': 'Vehicle not registered'
        })
        return Response(response_serializer.data)
        
    except FuelPump.DoesNotExist:
        response_serializer = RFIDAuthorizationResponseSerializer({
            'authorized': False,
            'vehicle_id': None,
            'vehicle_license_plate': None,
            'message': 'Invalid pump ID',
            'denial_reason': 'Pump not found'
        })
        return Response(response_serializer.data)

# Dashboard Statistics Endpoint
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def dashboard_stats(request):
    """
    Get dashboard statistics
    """
    today = timezone.now().date()
    today_start = timezone.make_aware(timezone.datetime.combine(today, timezone.datetime.min.time()))
    
    stats = {
        'total_vehicles': Vehicle.objects.count(),
        'active_vehicles': Vehicle.objects.filter(status='active').count(),
        'total_stations': FuelStation.objects.count(),
        'total_pumps': FuelPump.objects.count(),
        'today_transactions': FuelingTransaction.objects.filter(
            transaction_time__gte=today_start
        ).count(),
        'today_fuel_volume': FuelingTransaction.objects.filter(
            transaction_time__gte=today_start
        ).aggregate(total=Sum('fuel_volume'))['total'] or 0,
        'unresolved_alerts': Alert.objects.filter(is_resolved=False).count(),
        'suspicious_transactions_today': FuelingTransaction.objects.filter(
            transaction_time__gte=today_start,
            ml_classification='suspicious'
        ).count()
    }
    
    serializer = DashboardStatsSerializer(stats)
    return Response(serializer.data)
