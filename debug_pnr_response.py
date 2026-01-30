import os
import django
import json
import requests

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ota_project.settings')
django.setup()

from agency.sabre_service import SabreService
from datetime import datetime, timedelta

def debug_pnr_structure():
    service = SabreService()
    
    # Construct a sample booking payload
    future_date = (datetime.now() + timedelta(days=45)).strftime('%Y-%m-%d')
    departure_time = f"{future_date}T10:00:00"
    
    booking_details = {
        'first_name': 'DEBUG',
        'last_name': 'TESTER',
        'phone': '9195551212',
        'flight_number': '100',
        'airline_code': 'AA',
        'departure_time': departure_time,
        'origin': 'JFK',
        'destination': 'LHR',
        'price': '100.00 USD'
    }
    
    print("--- Sending Booking Request ---")
    try:
        response = service.create_pnr(booking_details)
        print("\n--- Full API Response ---")
        print(json.dumps(response, indent=2))
        
        # Test extraction logic
        print("\n--- Testing Extraction Logic ---")
        pnr = response.get('pnr')
        if not pnr and 'CreatePassengerNameRecordRS' in response:
             rs = response['CreatePassengerNameRecordRS']
             if 'ItineraryRef' in rs and 'ID' in rs['ItineraryRef']:
                 pnr = rs['ItineraryRef']['ID']
                 print(f"Success! Extracted PNR: {pnr}")
             else:
                 print("Failed to find ItineraryRef.ID")
                 if 'ApplicationResults' in rs:
                     print("ApplicationResults:", json.dumps(rs['ApplicationResults'], indent=2))
        else:
            print(f"PNR found directly or root key missing: {pnr}")

    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    debug_pnr_structure()
