import os
import django
import json
import requests

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ota_project.settings')
django.setup()

from agency.sabre_service import SabreService

def debug_user_booking():
    service = SabreService()
    
    # User's specific parameters from the URL
    booking_details = {
        'first_name': 'abrar',
        'last_name': 'ahsan',
        'phone': '0987654321',
        'flight_number': '217',
        'airline_code': 'BS',
        'departure_time': '2026-02-20T09:50:00+06:00',
        'origin': 'DAC',
        'destination': 'BKK',
        'price': '28914 BDT'
    }
    
    print("--- Sending User Booking Request ---")
    try:
        # Call the service method directly to see how it processes the data
        response = service.create_pnr(booking_details)
        print("\n--- Full API Response ---")
        print(json.dumps(response, indent=2))
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    debug_user_booking()
