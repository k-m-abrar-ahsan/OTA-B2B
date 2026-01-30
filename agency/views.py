from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required, user_passes_test
from django.views.generic import CreateView, TemplateView, FormView
from django.urls import reverse_lazy
from django.contrib import messages
from .forms import AgentRegistrationForm, FlightSearchForm, BookingForm
from .sabre_service import SabreService
from .models import User, Booking
from datetime import datetime

class RegisterView(CreateView):
    form_class = AgentRegistrationForm
    template_name = 'registration/register.html'
    success_url = reverse_lazy('login')

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Registration successful. Please wait for admin approval before logging in.")
        return response

def is_admin(user):
    return user.is_authenticated and user.is_admin()

@login_required
def dashboard(request):
    # Check if user is superuser OR has ADMIN role
    if request.user.is_superuser or request.user.is_admin():
        pending_agents = User.objects.filter(role=User.Role.AGENT, is_active=False)
        active_agents = User.objects.filter(role=User.Role.AGENT, is_active=True)
        bookings = Booking.objects.all().select_related('agent').order_by('-created_at')
        return render(request, 'agency/admin_dashboard.html', {
            'pending_agents': pending_agents, 
            'active_agents': active_agents,
            'bookings': bookings
        })
    else:
        bookings = Booking.objects.filter(agent=request.user).order_by('-created_at')
        return render(request, 'agency/agent_dashboard.html', {
            'bookings': bookings
        })

@user_passes_test(lambda u: u.is_superuser or (u.is_authenticated and u.is_admin()), login_url='login')
def approve_agent(request, user_id):
    user = get_object_or_404(User, id=user_id)
    if user.role == User.Role.AGENT:
        user.is_active = True
        user.save()
        messages.success(request, f"Agent {user.username} approved.")
    return redirect('dashboard')

@user_passes_test(lambda u: u.is_superuser or (u.is_authenticated and u.is_admin()), login_url='login')
def delete_agent(request, user_id):
    user = get_object_or_404(User, id=user_id)
    if user.role == User.Role.AGENT:
        user.delete()
        messages.success(request, f"Agent {user.username} removed.")
    return redirect('dashboard')

@login_required
def flight_search(request):
    results = None
    if request.method == 'POST':
        form = FlightSearchForm(request.POST)
        if form.is_valid():
            service = SabreService()
            origin = form.cleaned_data['origin'].upper()
            destination = form.cleaned_data['destination'].upper()
            date = form.cleaned_data['departure_date'].strftime('%Y-%m-%d')
            
            api_response = service.search_flights(origin, destination, date)
            print(f"DEBUG: API Response: {api_response}") # Debugging line
            
            # Process results to a friendlier format
            results = []
            
            # Handle Sabre BFM v4 Response Structure (groupedItineraryResponse)
            if 'groupedItineraryResponse' in api_response:
                root = api_response['groupedItineraryResponse']
                
                # Build lookup maps for efficient resolution
                schedule_map = {s['id']: s for s in root.get('scheduleDescs', [])}
                leg_map = {l['id']: l for l in root.get('legDescs', [])}
                
                # Iterate groups
                for group in root.get('itineraryGroups', []):
                    for itin in group.get('itineraries', []):
                        try:
                            # Get first leg for basic info (simplified for display)
                            # In a real app, we'd handle multi-leg/connecting flights properly
                            first_leg_ref = itin['legs'][0]['ref']
                            first_leg = leg_map.get(first_leg_ref)
                            
                            if not first_leg: continue
                            
                            # Get first schedule of first leg
                            first_sched_ref = first_leg['schedules'][0]['ref']
                            schedule = schedule_map.get(first_sched_ref)
                            
                            if not schedule: continue
                            
                            # Price extraction
                            # Usually the first pricing option is the one we want
                            pricing_info = itin['pricingInformation'][0]
                            total_fare = pricing_info['fare']['totalFare']
                            price_amount = total_fare.get('totalPrice', total_fare.get('totalAmount', 'N/A'))
                            currency = total_fare.get('currency', 'USD')
                            
                            # Calculate correct departure datetime (YYYY-MM-DDTHH:MM:SS)
                            # Schedule time is usually HH:MM:SS±hh:mm or HH:MM:SS
                            time_part = schedule['departure']['time']
                            departure_dt = time_part
                            
                            # If time doesn't have date (length < 15 is a safe bet for no YYYY-MM-DD), prepend date
                            if len(time_part) < 15: 
                                # Use date from group description if available, else use search date
                                group_date = date
                                if 'groupDescription' in group and 'legDescriptions' in group['groupDescription']:
                                     leg_desc = group['groupDescription']['legDescriptions'][0]
                                     if 'departureDate' in leg_desc:
                                         group_date = leg_desc['departureDate']
                                
                                departure_dt = f"{group_date}T{time_part}"
                            
                            results.append({
                                'airline': schedule['carrier']['marketing'],
                                'flight_number': schedule['carrier']['marketingFlightNumber'],
                                'departure': departure_dt,
                                'arrival': schedule['arrival']['time'],
                                'price': f"{price_amount} {currency}",
                                'origin': schedule['departure']['airport'],
                                'destination': schedule['arrival']['airport']
                            })
                        except (KeyError, IndexError, TypeError) as e:
                            print(f"DEBUG: Error parsing itinerary: {e}")
                            continue

            # Legacy/Fallback Support (OTA_AirLowFareSearchRS)
            elif 'OTA_AirLowFareSearchRS' in api_response:
                print("DEBUG: Found OTA_AirLowFareSearchRS")
                priced_itineraries = api_response['OTA_AirLowFareSearchRS'].get('PricedItineraries', {}).get('PricedItinerary', [])
                # Handle single object vs list
                if isinstance(priced_itineraries, dict):
                    priced_itineraries = [priced_itineraries]
                    
                for itin in priced_itineraries:
                    # Simplify extraction for demo
                    try:
                        segments = itin['AirItinerary']['OriginDestinationOptions']['OriginDestinationOption'][0]['FlightSegment']
                        if isinstance(segments, dict): segments = [segments]
                        first_segment = segments[0]
                        
                        fare = itin['AirItineraryPricingInfo']['ItinTotalFare']['TotalFare']
                        
                        results.append({
                            'airline': first_segment['MarketingAirline']['Code'],
                            'flight_number': first_segment['FlightNumber'],
                            'departure': first_segment['DepartureDateTime'],
                            'arrival': first_segment.get('ArrivalDateTime', 'N/A'),
                            'price': f"{fare['Amount']} {fare['CurrencyCode']}",
                            'origin': first_segment['OriginLocation']['LocationCode'],
                            'destination': first_segment['DestinationLocation']['LocationCode']
                        })
                    except (KeyError, IndexError) as e:
                        print(f"DEBUG: Parsing Error for itinerary: {e}")
                        continue
            elif 'error' in api_response:
                print(f"DEBUG: API Error: {api_response['error']}")
                messages.error(request, f"Search Error: {api_response['error']}")
            else:
                print("DEBUG: Unexpected Response Structure")
                # print(api_response.keys())

    else:
        form = FlightSearchForm()
    
    return render(request, 'agency/flight_search.html', {'form': form, 'results': results})

@login_required
def book_flight(request):
    if request.method == 'POST':
        form = BookingForm(request.POST)
        if form.is_valid():
            service = SabreService()
            booking_response = service.create_pnr(form.cleaned_data)
            print(f"DEBUG: Booking Response: {booking_response}") # Debugging line
            
            if 'CreatePassengerNameRecordRS' in booking_response or 'pnr' in booking_response:
                # Extract PNR from real response or mock
                pnr = booking_response.get('pnr')
                
                if not pnr and 'CreatePassengerNameRecordRS' in booking_response:
                     rs = booking_response['CreatePassengerNameRecordRS']
                     if 'ItineraryRef' in rs and 'ID' in rs['ItineraryRef']:
                         pnr = rs['ItineraryRef']['ID']
                     else:
                         # Check for errors in ApplicationResults if PNR is missing
                         if 'ApplicationResults' in rs:
                             app_results = rs['ApplicationResults']
                             error_msgs = []
                             
                             # Collect Errors
                             if 'Error' in app_results:
                                 for err in app_results['Error']:
                                     sys_results = err.get('SystemSpecificResults', [])
                                     for sys_res in sys_results:
                                         for msg in sys_res.get('Message', []):
                                             error_msgs.append(msg.get('content', 'Unknown Error'))

                             # Collect Warnings (often contain the real reason like "CHECK FLIGHT NUMBER")
                             if 'Warning' in app_results:
                                 for warn in app_results['Warning']:
                                     sys_results = warn.get('SystemSpecificResults', [])
                                     for sys_res in sys_results:
                                         for msg in sys_res.get('Message', []):
                                             content = msg.get('content', '')
                                             # Filter out generic cascading errors
                                             if content and "Unable to recover" not in content and "ITINERARY REQUIRED" not in content:
                                                 error_msgs.append(content)

                             if error_msgs:
                                 # Join unique messages
                                 full_error_msg = "; ".join(sorted(list(set(error_msgs))))
                                 messages.error(request, f"Booking Failed: {full_error_msg}")
                                 return render(request, 'agency/book_flight.html', {'form': form})
                             
                         pnr = f"CONFIRMED (ID Missing). Keys: {list(rs.keys())}"
                
                # Save to Database
                try:
                    # Parse departure time to datetime object for DB
                    dep_str = form.cleaned_data['departure_time']
                    # Clean up the string just like in sabre_service to be safe, though form cleaned data should be ok
                    # If it comes as YYYY-MM-DDTHH:MM:SS, python fromisoformat handles it
                    # But if it has offset without colon, or space, we might need care.
                    # Simple approach: assume standard ISO or the format we prepped
                    if ' ' in dep_str: dep_str = dep_str.split(' ')[0]
                    if '+' in dep_str: dep_str = dep_str.split('+')[0]
                    if 'Z' in dep_str: dep_str = dep_str.split('Z')[0]
                    
                    booking = Booking.objects.create(
                        agent=request.user,
                        pnr=pnr,
                        airline_code=form.cleaned_data['airline_code'],
                        flight_number=form.cleaned_data['flight_number'],
                        origin=form.cleaned_data['origin'],
                        destination=form.cleaned_data['destination'],
                        departure_time=datetime.fromisoformat(dep_str),
                        price=form.cleaned_data['price'],
                        first_name=form.cleaned_data['first_name'],
                        last_name=form.cleaned_data['last_name'],
                        phone=form.cleaned_data['phone']
                    )
                except Exception as e:
                    print(f"DEBUG: Error saving to DB: {e}")
                    # Don't fail the request if DB save fails, just log it
                    pass

                return render(request, 'agency/booking_success.html', {'pnr': pnr, 'details': form.cleaned_data})
            else:
                messages.error(request, "Booking failed: " + str(booking_response.get('error', 'Unknown error')))
    else:
        # Pre-fill from query params if coming from search
        initial_data = {
            'flight_number': request.GET.get('flight_number'),
            'airline_code': request.GET.get('airline'),
            'departure_time': request.GET.get('departure'),
            'origin': request.GET.get('origin'),
            'destination': request.GET.get('destination'),
            'price': request.GET.get('price'),
        }
        form = BookingForm(initial=initial_data)

    return render(request, 'agency/book_flight.html', {'form': form})
