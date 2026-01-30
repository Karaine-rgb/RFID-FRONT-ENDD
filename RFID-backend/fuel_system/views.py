from rest_framework import viewsets, status
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Sum
from django.utils import timezone
from .models import Vehicle, Driver, FuelingTransaction, Alert
from .serializers import VehicleSerializer, DriverSerializer, AlertSerializer

# --- DASHBOARD STATS ---
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def dashboard_stats(request):
    today = timezone.now().date()
    
    # icontains handles 'active', 'Active', or 'ACTIVE'
    active_vehicles = Vehicle.objects.filter(status__icontains='active').count()
    
    today_txs = FuelingTransaction.objects.filter(transaction_time__date=today)
    
    return Response({
        "active_vehicles": active_vehicles,
        "today_transactions": today_txs.count(),
        "today_fuel_volume": today_txs.aggregate(Sum('fuel_volume'))['fuel_volume__sum'] or 0,
        "unresolved_alerts": Alert.objects.filter(is_resolved=False).count()
    })

# --- GLOBAL SEARCH ---
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def global_search(request):
    query = request.query_params.get('q', '')
    results = []

    if query:
        # Search drivers by name or license
        drivers = Driver.objects.filter(driver_name__icontains=query) | \
                  Driver.objects.filter(driver_license__icontains=query)
        
        for d in drivers:
            results.append({
                "id": d.vehicle.id,
                "label": d.driver_name,
                "type": "Driver",
                "extra": f"License: {d.driver_license} | Plate: {d.vehicle.license_plate}",
                "related_vehicle": {
                    "status": d.vehicle.status,
                    "plate": d.vehicle.license_plate
                }
            })
    return Response(results)

# --- VIEWSETS ---
class VehicleViewSet(viewsets.ModelViewSet):
    queryset = Vehicle.objects.all()
    serializer_class = VehicleSerializer
    permission_classes = [IsAuthenticated]

class DriverViewSet(viewsets.ModelViewSet):
    queryset = Driver.objects.all()
    serializer_class = DriverSerializer
    permission_classes = [IsAuthenticated]

class AlertViewSet(viewsets.ModelViewSet):
    queryset = Alert.objects.all()
    serializer_class = AlertSerializer
    permission_classes = [IsAuthenticated]

    @action(detail=True, methods=['post'])
    def resolve(self, request, pk=None):
        alert = self.get_object()
        alert.is_resolved = True
        alert.save()
        return Response({'status': 'resolved'})