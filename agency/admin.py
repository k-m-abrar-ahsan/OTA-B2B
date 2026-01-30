from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, Booking

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ('Agency Info', {'fields': ('role', 'agency_name')}),
    )
    list_display = UserAdmin.list_display + ('role', 'agency_name')
    list_filter = UserAdmin.list_filter + ('role',)

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('pnr', 'first_name', 'last_name', 'flight_number', 'departure_time', 'created_at')
    search_fields = ('pnr', 'first_name', 'last_name', 'flight_number')
    list_filter = ('created_at', 'airline_code')
