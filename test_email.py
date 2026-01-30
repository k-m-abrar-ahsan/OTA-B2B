import os
import django
from django.conf import settings

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ota_project.settings')
django.setup()

from agency.sabre_service import SabreService

def test_email_notification():
    print("--- Testing Token Expiration Email Notification ---")
    
    service = SabreService()
    
    # Manually trigger the notification method
    # In a real scenario, this is called when a 401 error occurs
    print(f"Sending email from: {settings.DEFAULT_FROM_EMAIL}")
    print(f"Sending email to: abraradmission1@gmail.com")
    
    try:
        service._notify_admin_token_expired()
        print("\n[SUCCESS] The notification method executed without raising an exception.")
        print("Please check the inbox of 'abraradmission1@gmail.com' to confirm receipt.")
    except Exception as e:
        print(f"\n[FAILURE] Error triggering notification: {e}")

if __name__ == "__main__":
    test_email_notification()
