from django.urls import path
from . import api

urlpatterns = [
    path('calendar/', api.calendar_data, name='api_calendar'),
]