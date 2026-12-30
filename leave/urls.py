from django.urls import path
from . import views

urlpatterns = [
    path('types/', views.leave_type_list, name='leave_type_list'),
    path('types/add/', views.leave_type_add, name='leave_type_add'),
    path('types/<int:pk>/edit/', views.leave_type_edit, name='leave_type_edit'),
    path('types/<int:pk>/delete/', views.leave_type_delete, name='leave_type_delete'),

    path('holidays/', views.holiday_list, name='holiday_list'),
    path('holidays/add/', views.holiday_add, name='holiday_add'),
    path('holidays/<int:pk>/edit/', views.holiday_edit, name='holiday_edit'),
    path('holidays/<int:pk>/delete/', views.holiday_delete, name='holiday_delete'),

    path('blackouts/', views.blackout_list, name='blackout_list'),
    path('blackouts/add/', views.blackout_add, name='blackout_add'),
    path('blackouts/<int:pk>/edit/', views.blackout_edit, name='blackout_edit'),
    path('blackouts/<int:pk>/delete/', views.blackout_delete, name='blackout_delete'),

    path('apply/', views.apply_leave, name='apply_leave'),
    path('my-requests/', views.my_requests, name='my_requests'),
    path('my-requests/<int:pk>/cancel/', views.cancel_request, name='cancel_request'),
    path('balance/', views.leave_balance, name='leave_balance'),
    path('calendar/', views.team_calendar, name='team_calendar'),

    path('pending/', views.pending_requests, name='pending_requests'),
    path('pending/<int:pk>/decide/', views.decide_request, name='decide_request'),

    path('all/', views.all_requests, name='all_requests'),
    path('all/<int:pk>/decide/', views.admin_decide_request, name='admin_decide_request'),

    path('reports/', views.reports, name='reports'),
    path('reports/export/', views.export_report, name='export_report'),
]