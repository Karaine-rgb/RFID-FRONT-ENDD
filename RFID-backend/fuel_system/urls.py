from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

# Create router and register viewsets
router = DefaultRouter()
router.register(r'vehicles', views.VehicleViewSet, basename='vehicle')
router.register(r'drivers', views.DriverViewSet, basename='driver')
router.register(r'fuel-stations', views.FuelStationViewSet, basename='fuelstation')
router.register(r'fuel-pumps', views.FuelPumpViewSet, basename='fuelpump')
router.register(r'transactions', views.FuelingTransactionViewSet, basename='transaction')
router.register(r'alerts', views.AlertViewSet, basename='alert')
router.register(r'authorization-logs', views.AuthorizationLogViewSet, basename='authorizationlog')
router.register(r'ml-model-metrics', views.MLModelMetricsViewSet, basename='mlmodelmetrics')
router.register(r'vehicle-authorizations', views.VehicleFuelStationViewSet, basename='vehicleauthorization')

urlpatterns = [
    # Router URLs (API endpoints)
    path('', include(router.urls)),
    
    # Custom endpoints
    path('rfid/authorize/', views.rfid_authorize, name='rfid-authorize'),
    path('dashboard/stats/', views.dashboard_stats, name='dashboard-stats'),
]