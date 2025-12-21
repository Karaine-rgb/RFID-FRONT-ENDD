from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator
from decimal import Decimal

class User(AbstractUser):
    """Custom User model for authentication and authorization"""
    ROLE_CHOICES = [
        ('admin', 'Administrator'),
        ('manager', 'Station Manager'),
        ('operator', 'Pump Operator'),
    ]
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='operator')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'users'

class Vehicle(models.Model):
    """Vehicle model with RFID tag"""
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('suspended', 'Suspended'),
        ('inactive', 'Inactive'),
    ]
    
    rfid_tag = models.CharField(max_length=50, unique=True, db_index=True)
    license_plate = models.CharField(max_length=20, unique=True)
    owner_name = models.CharField(max_length=255)
    vehicle_model = models.CharField(max_length=100, blank=True, null=True)
    fuel_capacity = models.DecimalField(
        max_digits=10, 
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        blank=True,
        null=True
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Many-to-Many with FuelStation through junction table
    authorized_stations = models.ManyToManyField(
        'FuelStation',
        through='VehicleFuelStation',
        related_name='authorized_vehicles'
    )

    class Meta:
        db_table = 'vehicles'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.license_plate} - {self.rfid_tag}"

class Driver(models.Model):
    """Driver model with One-to-One relationship to Vehicle"""
    vehicle = models.OneToOneField(
        Vehicle,
        on_delete=models.CASCADE,
        related_name='driver',
        primary_key=True
    )
    driver_name = models.CharField(max_length=255)
    driver_license = models.CharField(max_length=50, unique=True)
    contact_phone = models.CharField(max_length=20, blank=True, null=True)
    contact_email = models.EmailField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'drivers'

    def __str__(self):
        return f"{self.driver_name} - {self.driver_license}"

class FuelStation(models.Model):
    """Fuel Station model"""
    STATUS_CHOICES = [
        ('operational', 'Operational'),
        ('maintenance', 'Under Maintenance'),
        ('closed', 'Closed'),
    ]
    
    station_name = models.CharField(max_length=255)
    location = models.CharField(max_length=255)
    latitude = models.DecimalField(
        max_digits=10, 
        decimal_places=8,
        blank=True,
        null=True
    )
    longitude = models.DecimalField(
        max_digits=11, 
        decimal_places=8,
        blank=True,
        null=True
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='operational')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'fuel_stations'
        ordering = ['station_name']

    def __str__(self):
        return self.station_name

class FuelPump(models.Model):
    """Fuel Pump model with One-to-Many relationship to FuelStation"""
    PUMP_STATUS_CHOICES = [
        ('available', 'Available'),
        ('in_use', 'In Use'),
        ('maintenance', 'Under Maintenance'),
        ('fault', 'Fault Detected'),
    ]
    
    station = models.ForeignKey(
        FuelStation,
        on_delete=models.CASCADE,
        related_name='pumps'
    )
    pump_number = models.CharField(max_length=10)
    pump_status = models.CharField(max_length=20, choices=PUMP_STATUS_CHOICES, default='available')
    last_maintenance = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'fuel_pumps'
        unique_together = ['station', 'pump_number']
        ordering = ['station', 'pump_number']

    def __str__(self):
        return f"{self.station.station_name} - Pump {self.pump_number}"

class FuelingTransaction(models.Model):
    """Fueling Transaction model"""
    STATUS_CHOICES = [
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('suspicious', 'Suspicious'),
        ('in_progress', 'In Progress'),
    ]
    
    ML_CLASSIFICATION_CHOICES = [
        ('normal', 'Normal'),
        ('suspicious', 'Suspicious'),
        ('fault', 'Fault Related'),
    ]
    
    vehicle = models.ForeignKey(
        Vehicle,
        on_delete=models.RESTRICT,
        related_name='transactions'
    )
    pump = models.ForeignKey(
        FuelPump,
        on_delete=models.RESTRICT,
        related_name='transactions'
    )
    rfid_tag = models.CharField(max_length=50, db_index=True)
    fuel_volume = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )
    fuel_cost = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        blank=True,
        null=True
    )
    transaction_time = models.DateTimeField(auto_now_add=True, db_index=True)
    duration_seconds = models.IntegerField(blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='completed')
    ml_classification = models.CharField(
        max_length=20,
        choices=ML_CLASSIFICATION_CHOICES,
        blank=True,
        null=True
    )
    ml_confidence = models.DecimalField(
        max_digits=5,
        decimal_places=4,
        validators=[MinValueValidator(0), MaxValueValidator(1)],
        blank=True,
        null=True
    )
    authorized_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='authorized_transactions'
    )
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'fueling_transactions'
        ordering = ['-transaction_time']
        indexes = [
            models.Index(fields=['-transaction_time']),
            models.Index(fields=['rfid_tag', '-transaction_time']),
        ]

    def __str__(self):
        return f"Transaction {self.id} - {self.vehicle.license_plate} - {self.transaction_time}"

class Alert(models.Model):
    """Alert model for suspicious activities and faults"""
    ALERT_TYPE_CHOICES = [
        ('suspicious_activity', 'Suspicious Activity'),
        ('fault_detected', 'Fault Detected'),
        ('unauthorized_access', 'Unauthorized Access'),
        ('system_error', 'System Error'),
    ]
    
    SEVERITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]
    
    transaction = models.ForeignKey(
        FuelingTransaction,
        on_delete=models.CASCADE,
        related_name='alerts',
        blank=True,
        null=True
    )
    alert_type = models.CharField(max_length=50, choices=ALERT_TYPE_CHOICES)
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES, default='medium')
    message = models.TextField()
    is_resolved = models.BooleanField(default=False)
    resolved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='resolved_alerts'
    )
    resolved_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = 'alerts'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.alert_type} - {self.severity} - {self.created_at}"

class AuthorizationLog(models.Model):
    """Authorization log for tracking RFID authorization attempts"""
    AUTHORIZATION_STATUS_CHOICES = [
        ('approved', 'Approved'),
        ('denied', 'Denied'),
    ]
    
    rfid_tag = models.CharField(max_length=50, db_index=True)
    vehicle = models.ForeignKey(
        Vehicle,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='authorization_logs'
    )
    pump = models.ForeignKey(
        FuelPump,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='authorization_logs'
    )
    authorization_status = models.CharField(max_length=20, choices=AUTHORIZATION_STATUS_CHOICES)
    denial_reason = models.CharField(max_length=255, blank=True, null=True)
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = 'authorization_logs'
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.rfid_tag} - {self.authorization_status} - {self.timestamp}"

class MLModelMetrics(models.Model):
    """ML Model metrics for tracking model performance"""
    model_version = models.CharField(max_length=50)
    accuracy = models.DecimalField(
        max_digits=5,
        decimal_places=4,
        validators=[MinValueValidator(0), MaxValueValidator(1)],
        blank=True,
        null=True
    )
    precision_score = models.DecimalField(
        max_digits=5,
        decimal_places=4,
        validators=[MinValueValidator(0), MaxValueValidator(1)],
        blank=True,
        null=True
    )
    recall_score = models.DecimalField(
        max_digits=5,
        decimal_places=4,
        validators=[MinValueValidator(0), MaxValueValidator(1)],
        blank=True,
        null=True
    )
    f1_score = models.DecimalField(
        max_digits=5,
        decimal_places=4,
        validators=[MinValueValidator(0), MaxValueValidator(1)],
        blank=True,
        null=True
    )
    training_date = models.DateTimeField(blank=True, null=True)
    deployment_date = models.DateTimeField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'ml_model_metrics'
        ordering = ['-created_at']

    def __str__(self):
        return f"Model {self.model_version} - Accuracy: {self.accuracy}"

class VehicleFuelStation(models.Model):
    """Junction table for Many-to-Many relationship between Vehicle and FuelStation"""
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE)
    station = models.ForeignKey(FuelStation, on_delete=models.CASCADE)
    authorized_date = models.DateTimeField(auto_now_add=True)
    authorized_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='vehicle_authorizations'
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'vehicle_fuel_stations'
        unique_together = ['vehicle', 'station']
        ordering = ['-authorized_date']

    def __str__(self):
        return f"{self.vehicle.license_plate} authorized at {self.station.station_name}"