import requests
import os
import json
from datetime import datetime
from django.core.mail import send_mail
from django.conf import settings

class SabreService:
    def __init__(self):
        self.base_url = os.getenv('SABRE_ENV', 'https://api.cert.platform.sabre.com')
        self.token = os.getenv('SABRE_BEARER_TOKEN')
        self.headers = {
            'Authorization': f'Bearer {self.token}',
            'Content-Type': 'application/json'
        }
        self.pcc = os.getenv('SABRE_PCC', 'IPCC') # Pseudo City Code

    def _notify_admin_token_expired(self):
        """Sends an email notification that the Sabre token has expired."""
        try:
            send_mail(
                subject='URGENT: Sabre API Token Expired',
                message=(
                    'The Sabre Bearer Token for your OTA application has expired or is invalid.\n'
                    'The token is typically valid for only one week.\n\n'
                    'Please generate a new token and update the SABRE_BEARER_TOKEN in your .env file immediately to restore service.'
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=['abraradmission1@gmail.com'],
                fail_silently=False,
            )
            print("DEBUG: Token expiration email sent to abraradmission1@gmail.com")
        except Exception as e:
            print(f"DEBUG: Failed to send token expiration email: {e}")

    def search_flights(self, origin, destination, departure_date):
        # Endpoint for Bargain Finder Max (BFM)
        url = f"{self.base_url}/v4/offers/shop"
        
        # Ensure date is in YYYY-MM-DD format
        
        payload = {
            "OTA_AirLowFareSearchRQ": {
                "Version": "6.8.0",
                "POS": {
                    "Source": [{
                        "PseudoCityCode": self.pcc,
                        "RequestorID": {
                            "Type": "1",
                            "ID": "1",
                            "CompanyName": {
                                "Code": "TN"
                            }
                        }
                    }]
                },
                "OriginDestinationInformation": [{
                    "RPH": "0",
                    "DepartureDateTime": f"{departure_date}T00:00:00",
                    "OriginLocation": {"LocationCode": origin},
                    "DestinationLocation": {"LocationCode": destination}
                }],
                "TravelPreferences": {
                    "MaxStopsQuantity": 3
                },
                "TravelerInfoSummary": {
                    "AirTravelerAvail": [{
                        "PassengerTypeQuantity": [{
                            "Code": "ADT",
                            "Quantity": 1
                        }]
                    }]
                },
                "TPA_Extensions": {
                    "IntelliSellTransaction": {
                        "RequestType": {
                            "Name": "200ITINS"
                        }
                    }
                }
            }
        }
        
        try:
            # Removed mock data fallback as requested
            
            response = requests.post(url, headers=self.headers, json=payload)
            
            # Check for 401 Unauthorized specifically
            if response.status_code == 401:
                print("DEBUG: Received 401 Unauthorized. Token might be expired.")
                self._notify_admin_token_expired()
            
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Sabre API Error: {e}")
            return {"error": str(e), "details": response.text if 'response' in locals() else "No response"}

    def create_pnr(self, booking_details):
        # Endpoint for Create Passenger Name Record
        url = f"{self.base_url}/v2.4.0/passenger/records?mode=create"
        
        # Format departure time (strip timezone if present)
        departure_time = booking_details.get('departure_time')
        if departure_time:
             # Handle space (decoded from +) or actual + or Z or -
             for separator in [' ', '+', 'Z']:
                 if separator in departure_time:
                     departure_time = departure_time.split(separator)[0]
             
             # Also handle negative offset like 2026-01-01T10:00:00-05:00
             # We want to keep the T part but remove the offset at the end
             if 'T' in departure_time and '-' in departure_time.split('T')[1]:
                 departure_time = departure_time.split('T')[0] + 'T' + departure_time.split('T')[1].split('-')[0]

        payload = {
            "CreatePassengerNameRecordRQ": {
                "version": "2.4.0",
                "targetCity": self.pcc,
                "TravelItineraryAddInfo": {
                    "AgencyInfo": {
                        "Address": {
                            "AddressLine": "SABRE TRAVEL",
                            "CityName": "SOUTHLAKE",
                            "CountryCode": "US",
                            "PostalCode": "76092",
                            "StateCountyProv": {
                                "StateCode": "TX"
                            },
                            "StreetNmbr": "3150 SABRE DR"
                        },
                        "Ticketing": {
                            "TicketType": "7TAW"
                        }
                    },
                    "CustomerInfo": {
                        "ContactNumbers": {
                            "ContactNumber": [{
                                "NameNumber": "1.1",
                                "Phone": booking_details.get('phone', "817-555-1212"),
                                "PhoneUseType": "H"
                            }]
                        },
                        "PersonName": [{
                            "NameNumber": "1.1",
                            "GivenName": booking_details.get('first_name'),
                            "Surname": booking_details.get('last_name')
                        }]
                    }
                },
                "AirBook": {
                    "HaltOnStatus": [
                        {"Code": "NO"}, {"Code": "NN"}, {"Code": "UC"}, {"Code": "US"}
                    ],
                    "OriginDestinationInformation": {
                        "FlightSegment": [{
                            "DepartureDateTime": departure_time,
                            "FlightNumber": booking_details.get('flight_number'),
                            "NumberInParty": "1",
                            "ResBookDesigCode": "Y",
                            "Status": "NN",
                            "DestinationLocation": {
                                "LocationCode": booking_details.get('destination')
                            },
                            "MarketingAirline": {
                                "Code": booking_details.get('airline_code'),
                                "FlightNumber": booking_details.get('flight_number')
                            },
                            "OriginLocation": {
                                "LocationCode": booking_details.get('origin')
                            }
                        }]
                    }
                },
                "PostProcessing": {
                    "EndTransaction": {
                        "Source": {
                            "ReceivedFrom": "SPL_TEST"
                        }
                    }
                }
            }
        }

        try:
            if not self.token or self.token == 'your_sabre_bearer_token':
                return {"success": True, "pnr": "MOCK123"}

            print(f"DEBUG: PNR Creation Payload: {json.dumps(payload, indent=2)}")

            response = requests.post(url, headers=self.headers, json=payload)
            
            # Check for 401 Unauthorized specifically
            if response.status_code == 401:
                print("DEBUG: Received 401 Unauthorized during PNR creation. Token might be expired.")
                self._notify_admin_token_expired()

            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
             error_details = response.text if 'response' in locals() else "No response"
             print(f"DEBUG: PNR Creation Error Details: {error_details}")
             return {"error": str(e), "details": error_details}

    def _get_mock_flight_data(self, origin, destination, date):
        return {
            "OTA_AirLowFareSearchRS": {
                "PricedItineraries": {
                    "PricedItinerary": [
                        {
                            "SequenceNumber": 1,
                            "AirItinerary": {
                                "OriginDestinationOptions": {
                                    "OriginDestinationOption": [
                                        {
                                            "FlightSegment": [
                                                {
                                                    "DepartureDateTime": f"{date}T08:00:00",
                                                    "ArrivalDateTime": f"{date}T10:00:00",
                                                    "FlightNumber": "101",
                                                    "MarketingAirline": {"Code": "AA"},
                                                    "OriginLocation": {"LocationCode": origin},
                                                    "DestinationLocation": {"LocationCode": destination}
                                                }
                                            ]
                                        }
                                    ]
                                }
                            },
                            "AirItineraryPricingInfo": {
                                "ItinTotalFare": {
                                    "TotalFare": {"Amount": "250.00", "CurrencyCode": "USD"}
                                }
                            }
                        },
                        {
                            "SequenceNumber": 2,
                            "AirItinerary": {
                                "OriginDestinationOptions": {
                                    "OriginDestinationOption": [
                                        {
                                            "FlightSegment": [
                                                {
                                                    "DepartureDateTime": f"{date}T14:00:00",
                                                    "ArrivalDateTime": f"{date}T16:00:00",
                                                    "FlightNumber": "202",
                                                    "MarketingAirline": {"Code": "UA"},
                                                    "OriginLocation": {"LocationCode": origin},
                                                    "DestinationLocation": {"LocationCode": destination}
                                                }
                                            ]
                                        }
                                    ]
                                }
                            },
                            "AirItineraryPricingInfo": {
                                "ItinTotalFare": {
                                    "TotalFare": {"Amount": "280.00", "CurrencyCode": "USD"}
                                }
                            }
                        }
                    ]
                }
            }
        }
