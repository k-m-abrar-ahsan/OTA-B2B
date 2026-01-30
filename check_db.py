import os
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ota_project.settings')
django.setup()

from agency.models import Booking, User
from django.db import connection

def check_bookings():
    print("--- Checking Database Content ---")
    
    # Execute Raw SQL to get Server Info
    with connection.cursor() as cursor:
        cursor.execute("SELECT version();")
        version = cursor.fetchone()[0]
        
        cursor.execute("SELECT current_database();")
        db_name = cursor.fetchone()[0]
        
        cursor.execute("SELECT inet_server_addr(), inet_server_port();")
        addr, port = cursor.fetchone()

        cursor.execute("SHOW data_directory;")
        data_dir = cursor.fetchone()[0]

    print(f"\n[SERVER INFO]")
    print(f"PostgreSQL Version: {version}")
    print(f"Connected Database: {db_name}")
    print(f"Server Address: {addr}")
    print(f"Server Port: {port}")
    print(f"Data Directory: {data_dir}")
    print("-" * 30)

    # Check Users
    try:
        user_count = User.objects.count()
        print(f"Total Users: {user_count}")
    except Exception as e:
        print(f"Error checking users: {e}")
    
    # Check Bookings
    try:
        booking_count = Booking.objects.count()
        print(f"Total Bookings: {booking_count}")
        
        if booking_count > 0:
            print("\nListing Bookings:")
            for booking in Booking.objects.all():
                print(f"ID: {booking.id} | PNR: {booking.pnr} | Agent: {booking.agent.username} | Passenger: {booking.first_name} {booking.last_name}")
        else:
            print("\nNo bookings found in the database.")
    except Exception as e:
        print(f"Error checking bookings: {e}")

if __name__ == "__main__":
    check_bookings()
