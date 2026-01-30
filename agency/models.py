from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Admin"
        AGENT = "AGENT", "Agent"

    role = models.CharField(max_length=50, choices=Role.choices, default=Role.AGENT)
    agency_name = models.CharField(max_length=255, blank=True, null=True)

    def is_agent(self):
        return self.role == self.Role.AGENT

    def is_admin(self):
        return self.role == self.Role.ADMIN

class Booking(models.Model):
    agent = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookings')
    pnr = models.CharField(max_length=10, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    # Flight Details
    airline_code = models.CharField(max_length=3)
    flight_number = models.CharField(max_length=10)
    origin = models.CharField(max_length=3)
    destination = models.CharField(max_length=3)
    departure_time = models.DateTimeField()
    price = models.CharField(max_length=50) # Storing as string to keep currency formatting
    
    # Passenger Details
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=20)

    def __str__(self):
        return f"PNR: {self.pnr} - {self.first_name} {self.last_name}"
