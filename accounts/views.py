from datetime import date

from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.shortcuts import redirect, render

from employees.models import Department
from leave.models import LeaveRequest, LeaveType
from leave.utils import check_conflict, get_leave_balance, leaves_on_day
from .permissions import role_required

User = get_user_model()


@login_required
def role_redirect(request):
    role = request.user.role
    if role == 'admin':
        return redirect('admin_dashboard')
    elif role == 'manager':
        return redirect('manager_dashboard')
    return redirect('employee_dashboard')


@login_required
@role_required('admin')
def admin_dashboard(request):
    today = date.today()
    stats = {
        'employees': User.objects.filter(is_active=True).exclude(role='admin').count(),
        'departments': Department.objects.count(),
        'pending': LeaveRequest.objects.filter(status=LeaveRequest.Status.PENDING).count(),
        'on_leave_today': leaves_on_day(today).order_by().values('employee').distinct().count(),
    }
    return render(request, 'dashboards/admin_dashboard.html', {'stats': stats})


@login_required
@role_required('manager')
def manager_dashboard(request):
    today = date.today()
    team = User.objects.filter(is_active=True, profile__manager=request.user)
    pending = list(
        LeaveRequest.objects.filter(
            status=LeaveRequest.Status.PENDING,
            employee__role='employee',
            employee__profile__manager=request.user,
        ).select_related('employee', 'employee__profile__department')
    )
    stats = {
        'team': team.count(),
        'pending': len(pending),
        'conflicts': sum(1 for leave in pending if check_conflict(leave)['status'] == 'conflict'),
        'on_leave_today': leaves_on_day(today).filter(
            employee__in=team
        ).order_by().values('employee').distinct().count(),
    }
    return render(request, 'dashboards/manager_dashboard.html', {'stats': stats})


@login_required
@role_required('employee')
def employee_dashboard(request):
    year = date.today().year
    my_requests = LeaveRequest.objects.filter(employee=request.user)
    stats = {
        'balance': sum(
            get_leave_balance(request.user, leave_type, year)['remaining']
            for leave_type in LeaveType.objects.all()
        ),
        'pending': my_requests.filter(status=LeaveRequest.Status.PENDING).count(),
        'approved_days': my_requests.filter(
            status=LeaveRequest.Status.APPROVED, start_date__year=year
        ).aggregate(total=Sum('days'))['total'] or 0,
    }
    return render(request, 'dashboards/employee_dashboard.html', {'stats': stats})