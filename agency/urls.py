from django.urls import path
from . import views

urlpatterns = [
    path('register/', views.RegisterView.as_view(), name='register'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('approve-agent/<int:user_id>/', views.approve_agent, name='approve_agent'),
    path('delete-agent/<int:user_id>/', views.delete_agent, name='delete_agent'),
    path('search/', views.flight_search, name='flight_search'),
    path('book/', views.book_flight, name='book_flight'),
]
