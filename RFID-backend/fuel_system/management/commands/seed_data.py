"""
Django Management Command for seeding database with sample data
Run with: python manage.py seed_data
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal
import random

from fuel_system.models import (
    Vehicle, Driver, FuelStation, FuelPump,
    FuelingTransaction, Alert, AuthorizationLog,
    MLModelMetrics, VehicleFuelStation
)

User = get_user_model()

class Command(BaseCommand):
    help = 'Seeds the database with sample data for RFID Fuel Automation System'

    def handle(self, *args, **kwargs):
        self.stdout.write(self.style.SUCCESS('Starting data seeding...'))
        
        # Clear existing data (optional)
        self.stdout.write('Clearing existing data...')
        FuelingTransaction.objects.all().delete()
        Alert.objects.all().delete()
        AuthorizationLog.objects.all().delete()
        VehicleFuelStation.objects.all().delete()
        Driver.objects.all().delete()
        Vehicle.objects.all().delete()
        FuelPump.objects.all().delete()
        FuelStation.objects.all().delete()
        MLModelMetrics.objects.all().delete()
        User.objects.filter(is_superuser=False).delete()
        
        # Create users
        self.stdout.write('Creating users...')
        admin_user = User.objects.filter(username='admin').first()
        if not admin_user:
            admin_user = User.objects.create_superuser(
                username='admin',
                email='admin@rfidsystem.com',
                password='admin123',
                role='admin'
            )
        
        manager_user, _ = User.objects.get_or_create(
            username='manager1',
            defaults={
                'email': 'manager@rfidsystem.com',
                'role': 'manager'
            }
        )
        manager_user.set_password('manager123')
        manager_user.save()
        
        operator_user, _ = User.objects.get_or_create(
            username='operator1',
            defaults={
                'email': 'operator@rfidsystem.com',
                'role': 'operator'
            }
        )
        operator_user.set_password('operator123')
        operator_user.save()
        
        self.stdout.write(self.style.SUCCESS('✓ Created 3 users'))
        
        # Create fuel stations
        self.stdout.write('Creating fuel stations...')
        stations = []
        station_data = [
            {
                'station_name': 'Shell Westlands',
                'location': 'Westlands, Nairobi',
                'latitude': Decimal('-1.2637'),
                'longitude': Decimal('36.8058'),
                'status': 'operational'
            },
            {
                'station_name': 'Total Karen',
                'location': 'Karen, Nairobi',
                'latitude': Decimal('-1.3156'),
                'longitude': Decimal('36.7121'),
                'status': 'operational'
            },
            {
                'station_name': 'Rubis Kilimani',
                'location': 'Kilimani, Nairobi',
                'latitude': Decimal('-1.2884'),
                'longitude': Decimal('36.7817'),
                'status': 'operational'
            },
            {
                'station_name': 'Engen Industrial Area',
                'location': 'Industrial Area, Nairobi',
                'latitude': Decimal('-1.3218'),
                'longitude': Decimal('36.8514'),
                'status': 'maintenance'
            }
        ]
        
        for data in station_data:
            station = FuelStation.objects.create(**data)
            stations.append(station)
        
        self.stdout.write(self.style.SUCCESS(f'✓ Created {len(stations)} fuel stations'))
        
        # Create fuel pumps
        self.stdout.write('Creating fuel pumps...')
        pumps = []
        pump_statuses = ['available', 'available', 'available', 'in_use', 'maintenance']
        
        for station in stations:
            for i in range(1, random.randint(4, 7)):
                pump = FuelPump.objects.create(
                    station=station,
                    pump_number=f'P{i:02d}',
                    pump_status=random.choice(pump_statuses),
                    last_maintenance=timezone.now() - timedelta(days=random.randint(1, 90))
                )
                pumps.append(pump)
        
        self.stdout.write(self.style.SUCCESS(f'✓ Created {len(pumps)} fuel pumps'))
        
        # Create vehicles
        self.stdout.write('Creating vehicles...')
        vehicles = []
        vehicle_models = [
            'Toyota Corolla', 'Honda Civic', 'Nissan X-Trail', 
            'Toyota Hilux', 'Mazda Demio', 'Subaru Impreza',
            'Mercedes Benz C-Class', 'BMW 3 Series', 'Audi A4',
            'Volkswagen Passat'
        ]
        
        for i in range(1, 21):
            vehicle = Vehicle.objects.create(
                rfid_tag=f'RFID{i:04d}{random.randint(1000, 9999)}',
                license_plate=f'KDA {random.randint(100, 999)}{chr(random.randint(65, 90))}',
                owner_name=f'Owner {i}',
                vehicle_model=random.choice(vehicle_models),
                fuel_capacity=Decimal(random.randint(40, 80)),
                status=random.choice(['active', 'active', 'active', 'active', 'suspended'])
            )
            vehicles.append(vehicle)
        
        self.stdout.write(self.style.SUCCESS(f'✓ Created {len(vehicles)} vehicles'))
        
        # Create drivers (One-to-One with vehicles)
        self.stdout.write('Creating drivers...')
        driver_names = [
            'John Kamau', 'Mary Wanjiku', 'Peter Omondi', 'Jane Akinyi',
            'David Mwangi', 'Grace Njeri', 'Samuel Otieno', 'Lucy Wambui',
            'James Kipchoge', 'Sarah Chebet', 'Michael Odhiambo', 'Catherine Muthoni',
            'Daniel Kariuki', 'Elizabeth Nyambura', 'Joseph Koech', 'Margaret Auma',
            'Patrick Kimani', 'Rose Wangari', 'Francis Kibet', 'Ann Njoki'
        ]
        
        for i, vehicle in enumerate(vehicles):
            Driver.objects.create(
                vehicle=vehicle,
                driver_name=driver_names[i],
                driver_license=f'DL{random.randint(100000, 999999)}',
                contact_phone=f'+254{random.randint(700000000, 799999999)}',
                contact_email=f'driver{i+1}@email.com'
            )
        
        self.stdout.write(self.style.SUCCESS(f'✓ Created {len(vehicles)} drivers'))
        
        # Authorize vehicles for stations (Many-to-Many)
        self.stdout.write('Creating vehicle-station authorizations...')
        authorization_count = 0
        
        for vehicle in vehicles:
            if vehicle.status == 'active':
                authorized_stations = random.sample(stations, random.randint(1, 3))
                for station in authorized_stations:
                    VehicleFuelStation.objects.create(
                        vehicle=vehicle,
                        station=station,
                        authorized_by=manager_user,
                        is_active=True
                    )
                    authorization_count += 1
        
        self.stdout.write(self.style.SUCCESS(f'✓ Created {authorization_count} vehicle-station authorizations'))
        
        # Create fueling transactions
        self.stdout.write('Creating fueling transactions...')
        transactions = []
        ml_classifications = ['normal', 'normal', 'normal', 'normal', 'suspicious', 'fault']
        
        for _ in range(150):
            vehicle = random.choice([v for v in vehicles if v.status == 'active'])
            
            authorized_stations = vehicle.authorized_stations.all()
            if not authorized_stations:
                continue
            
            station = random.choice(list(authorized_stations))
            available_pumps = station.pumps.filter(pump_status='available')
            
            if not available_pumps:
                continue
            
            pump = random.choice(list(available_pumps))
            
            transaction = FuelingTransaction.objects.create(
                vehicle=vehicle,
                pump=pump,
                rfid_tag=vehicle.rfid_tag,
                fuel_volume=Decimal(random.uniform(10, 60)).quantize(Decimal('0.01')),
                fuel_cost=Decimal(random.uniform(1500, 8000)).quantize(Decimal('0.01')),
                transaction_time=timezone.now() - timedelta(
                    days=random.randint(0, 30),
                    hours=random.randint(0, 23),
                    minutes=random.randint(0, 59)
                ),
                duration_seconds=random.randint(120, 600),
                status='completed',
                ml_classification=random.choice(ml_classifications),
                ml_confidence=Decimal(random.uniform(0.75, 0.99)).quantize(Decimal('0.0001')),
                authorized_by=operator_user if random.random() > 0.7 else None
            )
            transactions.append(transaction)
        
        self.stdout.write(self.style.SUCCESS(f'✓ Created {len(transactions)} fueling transactions'))
        
        # Create alerts
        self.stdout.write('Creating alerts...')
        alert_count = 0
        alert_types = ['suspicious_activity', 'fault_detected', 'unauthorized_access', 'system_error']
        severities = ['low', 'medium', 'high', 'critical']
        
        suspicious_transactions = [t for t in transactions if t.ml_classification in ['suspicious', 'fault']]
        
        for transaction in suspicious_transactions[:30]:
            Alert.objects.create(
                transaction=transaction,
                alert_type=random.choice(alert_types),
                severity=random.choice(severities),
                message=f'Alert for transaction {transaction.id}: {transaction.ml_classification} detected',
                is_resolved=random.choice([True, False]),
                resolved_by=manager_user if random.random() > 0.5 else None,
                resolved_at=timezone.now() if random.random() > 0.5 else None
            )
            alert_count += 1
        
        self.stdout.write(self.style.SUCCESS(f'✓ Created {alert_count} alerts'))
        
        # Create authorization logs
        self.stdout.write('Creating authorization logs...')
        log_count = 0
        
        for _ in range(200):
            vehicle = random.choice(vehicles)
            pump = random.choice(pumps)
            
            status = 'approved' if vehicle.status == 'active' and random.random() > 0.2 else 'denied'
            
            AuthorizationLog.objects.create(
                rfid_tag=vehicle.rfid_tag,
                vehicle=vehicle,
                pump=pump,
                authorization_status=status,
                denial_reason='Vehicle not active' if status == 'denied' else None,
                timestamp=timezone.now() - timedelta(
                    days=random.randint(0, 30),
                    hours=random.randint(0, 23)
                )
            )
            log_count += 1
        
        self.stdout.write(self.style.SUCCESS(f'✓ Created {log_count} authorization logs'))
        
        # Create ML model metrics
        self.stdout.write('Creating ML model metrics...')
        
        ml_models = [
            {
                'model_version': 'v1.0.0',
                'accuracy': Decimal('0.8523'),
                'precision_score': Decimal('0.8312'),
                'recall_score': Decimal('0.8745'),
                'f1_score': Decimal('0.8524'),
                'training_date': timezone.now() - timedelta(days=60),
                'deployment_date': timezone.now() - timedelta(days=50),
                'is_active': False
            },
            {
                'model_version': 'v1.1.0',
                'accuracy': Decimal('0.8892'),
                'precision_score': Decimal('0.8756'),
                'recall_score': Decimal('0.9023'),
                'f1_score': Decimal('0.8888'),
                'training_date': timezone.now() - timedelta(days=30),
                'deployment_date': timezone.now() - timedelta(days=20),
                'is_active': False
            },
            {
                'model_version': 'v2.0.0',
                'accuracy': Decimal('0.9234'),
                'precision_score': Decimal('0.9145'),
                'recall_score': Decimal('0.9318'),
                'f1_score': Decimal('0.9231'),
                'training_date': timezone.now() - timedelta(days=10),
                'deployment_date': timezone.now() - timedelta(days=5),
                'is_active': True
            }
        ]
        
        for model_data in ml_models:
            MLModelMetrics.objects.create(**model_data)
        
        self.stdout.write(self.style.SUCCESS(f'✓ Created {len(ml_models)} ML model metrics'))
        
        # Summary
        self.stdout.write(self.style.SUCCESS('\n' + '='*50))
        self.stdout.write(self.style.SUCCESS('DATABASE SEEDING COMPLETED SUCCESSFULLY!'))
        self.stdout.write(self.style.SUCCESS('='*50))
        self.stdout.write(f'Users: {User.objects.count()}')
        self.stdout.write(f'Vehicles: {Vehicle.objects.count()}')
        self.stdout.write(f'Drivers: {Driver.objects.count()}')
        self.stdout.write(f'Fuel Stations: {FuelStation.objects.count()}')
        self.stdout.write(f'Fuel Pumps: {FuelPump.objects.count()}')
        self.stdout.write(f'Transactions: {FuelingTransaction.objects.count()}')
        self.stdout.write(f'Alerts: {Alert.objects.count()}')
        self.stdout.write(f'Authorization Logs: {AuthorizationLog.objects.count()}')
        self.stdout.write(f'ML Models: {MLModelMetrics.objects.count()}')
        self.stdout.write(self.style.SUCCESS('\nLogin credentials:'))
        self.stdout.write('Admin: username=admin, password=admin123')
        self.stdout.write('Manager: username=manager1, password=manager123')
        self.stdout.write('Operator: username=operator1, password=operator123')