from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User

class AgentRegistrationForm(UserCreationForm):
    agency_name = forms.CharField(required=True)
    
    class Meta(UserCreationForm.Meta):
        model = User
        fields = UserCreationForm.Meta.fields + ('agency_name', 'email')

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.AGENT
        user.is_active = False  # Deactivate until admin approves
        if commit:
            user.save()
        return user

class FlightSearchForm(forms.Form):
    origin = forms.CharField(max_length=3, label="Origin (IATA Code)")
    destination = forms.CharField(max_length=3, label="Destination (IATA Code)")
    departure_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}))

class BookingForm(forms.Form):
    first_name = forms.CharField(max_length=100)
    last_name = forms.CharField(max_length=100)
    phone = forms.CharField(max_length=20)
    # Hidden fields to carry flight info
    flight_number = forms.CharField(widget=forms.HiddenInput())
    airline_code = forms.CharField(widget=forms.HiddenInput())
    departure_time = forms.CharField(widget=forms.HiddenInput())
    origin = forms.CharField(widget=forms.HiddenInput())
    destination = forms.CharField(widget=forms.HiddenInput())
    price = forms.CharField(widget=forms.HiddenInput())
