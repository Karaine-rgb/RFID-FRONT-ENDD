from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'vehicles', views.VehicleViewSet, basename='vehicle')
router.register(r'drivers', views.DriverViewSet, basename='driver')
router.register(r'alerts', views.AlertViewSet, basename='alert')

urlpatterns = [
    # API Stats
    path('api/dashboard-stats/', views.dashboard_stats, name='dashboard_stats'),
    
    # Global Search
    path('api/search/', views.global_search, name='global_search'),
    
    # Router (Vehicles, Drivers, Alerts) - This puts them at the root
    path('api/', include(router.urls)),
]