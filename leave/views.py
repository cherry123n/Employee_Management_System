import calendar
import csv
from datetime import date

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, ProtectedError, Q, Sum
from django.db.models.functions import ExtractMonth
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.permissions import role_required
from audit.utils import log_action
from employees.models import Department
from .forms import LeaveTypeForm, HolidayForm, BlackoutPeriodForm, LeaveRequestForm
from .models import LeaveType, Holiday, BlackoutPeriod, LeaveRequest
from .utils import get_leave_balance, needs_admin_decision, check_conflict


# ---------- Leave Types (admin) ----------

@login_required
@role_required('admin')
def leave_type_list(request):
    leave_types = LeaveType.objects.all().order_by('name')
    return render(request, 'leave/leave_type_list.html', {'leave_types': leave_types})


@login_required
@role_required('admin')
def leave_type_add(request):
    form = LeaveTypeForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        leave_type = form.save()
        log_action(
            request, 'Leave type added',
            f'Added leave type {leave_type.name} ({leave_type.days_per_year} days per year)',
        )
        return redirect('leave_type_list')
    context = {'form': form, 'title': 'Add Leave Type', 'cancel_url': 'leave_type_list'}
    return render(request, 'leave/setup_form.html', context)


@login_required
@role_required('admin')
def leave_type_edit(request, pk):
    leave_type = get_object_or_404(LeaveType, pk=pk)
    form = LeaveTypeForm(request.POST or None, instance=leave_type)
    if request.method == 'POST' and form.is_valid():
        leave_type = form.save()
        log_action(
            request, 'Leave type updated',
            f'Updated leave type {leave_type.name} ({leave_type.days_per_year} days per year)',
        )
        return redirect('leave_type_list')
    context = {'form': form, 'title': 'Edit Leave Type', 'cancel_url': 'leave_type_list'}
    return render(request, 'leave/setup_form.html', context)


@login_required
@role_required('admin')
@require_POST
def leave_type_delete(request, pk):
    leave_type = get_object_or_404(LeaveType, pk=pk)
    name = leave_type.name
    try:
        leave_type.delete()
    except ProtectedError:
        messages.error(
            request,
            'This leave type is used in leave requests, so it cannot be deleted.',
        )
    else:
        log_action(request, 'Leave type deleted', f'Deleted leave type {name}')
    return redirect('leave_type_list')


# ---------- Holidays (admin) ----------

@login_required
@role_required('admin')
def holiday_list(request):
    holidays = Holiday.objects.all()
    return render(request, 'leave/holiday_list.html', {'holidays': holidays})


@login_required
@role_required('admin')
def holiday_add(request):
    form = HolidayForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        holiday = form.save()
        log_action(
            request, 'Holiday added',
            f'Added holiday {holiday.name} on {holiday.date:%d %b %Y}',
        )
        return redirect('holiday_list')
    context = {'form': form, 'title': 'Add Holiday', 'cancel_url': 'holiday_list'}
    return render(request, 'leave/setup_form.html', context)


@login_required
@role_required('admin')
def holiday_edit(request, pk):
    holiday = get_object_or_404(Holiday, pk=pk)
    form = HolidayForm(request.POST or None, instance=holiday)
    if request.method == 'POST' and form.is_valid():
        holiday = form.save()
        log_action(
            request, 'Holiday updated',
            f'Updated holiday {holiday.name} on {holiday.date:%d %b %Y}',
        )
        return redirect('holiday_list')
    context = {'form': form, 'title': 'Edit Holiday', 'cancel_url': 'holiday_list'}
    return render(request, 'leave/setup_form.html', context)


@login_required
@role_required('admin')
@require_POST
def holiday_delete(request, pk):
    holiday = get_object_or_404(Holiday, pk=pk)
    description = f'Deleted holiday {holiday.name} on {holiday.date:%d %b %Y}'
    holiday.delete()
    log_action(request, 'Holiday deleted', description)
    return redirect('holiday_list')


# ---------- Blackout Periods (admin) ----------

@login_required
@role_required('admin')
def blackout_list(request):
    blackouts = BlackoutPeriod.objects.all()
    return render(request, 'leave/blackout_list.html', {'blackouts': blackouts})


@login_required
@role_required('admin')
def blackout_add(request):
    form = BlackoutPeriodForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        blackout = form.save()
        log_action(
            request, 'Blackout period added',
            f'Added blackout period {blackout.reason} '
            f'({blackout.start_date:%d %b %Y} to {blackout.end_date:%d %b %Y})',
        )
        return redirect('blackout_list')
    context = {'form': form, 'title': 'Add Blackout Period', 'cancel_url': 'blackout_list'}
    return render(request, 'leave/setup_form.html', context)


@login_required
@role_required('admin')
def blackout_edit(request, pk):
    blackout = get_object_or_404(BlackoutPeriod, pk=pk)
    form = BlackoutPeriodForm(request.POST or None, instance=blackout)
    if request.method == 'POST' and form.is_valid():
        blackout = form.save()
        log_action(
            request, 'Blackout period updated',
            f'Updated blackout period {blackout.reason} '
            f'({blackout.start_date:%d %b %Y} to {blackout.end_date:%d %b %Y})',
        )
        return redirect('blackout_list')
    context = {'form': form, 'title': 'Edit Blackout Period', 'cancel_url': 'blackout_list'}
    return render(request, 'leave/setup_form.html', context)


@login_required
@role_required('admin')
@require_POST
def blackout_delete(request, pk):
    blackout = get_object_or_404(BlackoutPeriod, pk=pk)
    description = f'Deleted blackout period {blackout.reason}'
    blackout.delete()
    log_action(request, 'Blackout period deleted', description)
    return redirect('blackout_list')


# ---------- Employee leave pages (employee and manager) ----------

@login_required
@role_required('employee', 'manager')
def apply_leave(request):
    form = LeaveRequestForm(request.POST or None, user=request.user)
    if request.method == 'POST' and form.is_valid():
        leave = form.save()
        log_action(
            request, 'Leave applied',
            f'{request.user.username} applied for {leave.leave_type.name} from '
            f'{leave.start_date:%d %b %Y} to {leave.end_date:%d %b %Y} ({leave.days} day(s))',
        )
        messages.success(request, 'Your leave request has been submitted.')
        return redirect('my_requests')
    return render(request, 'leave/apply_leave.html', {'form': form})


@login_required
@role_required('employee', 'manager')
def my_requests(request):
    leave_requests = LeaveRequest.objects.filter(
        employee=request.user
    ).select_related('leave_type')
    return render(request, 'leave/my_requests.html', {'leave_requests': leave_requests})


@login_required
@role_required('employee', 'manager')
@require_POST
def cancel_request(request, pk):
    leave = get_object_or_404(LeaveRequest, pk=pk, employee=request.user)
    if leave.status == LeaveRequest.Status.PENDING:
        leave.status = LeaveRequest.Status.CANCELLED
        leave.save()
        log_action(
            request, 'Leave cancelled',
            f'{request.user.username} cancelled {leave.leave_type.name} leave from '
            f'{leave.start_date:%d %b %Y} to {leave.end_date:%d %b %Y}',
        )
        messages.success(request, 'Your leave request has been cancelled.')
    else:
        messages.error(request, 'Only pending requests can be cancelled.')
    return redirect('my_requests')


@login_required
@role_required('employee', 'manager')
def leave_balance(request):
    year = date.today().year
    balances = [
        get_leave_balance(request.user, leave_type, year)
        for leave_type in LeaveType.objects.all().order_by('name')
    ]
    return render(request, 'leave/leave_balance.html', {'balances': balances, 'year': year})


@login_required
@role_required('employee', 'manager')
def team_calendar(request):
    return render(request, 'leave/team_calendar.html')


# ---------- Approve or reject (shared by manager and admin) ----------

def apply_decision(request, leave):
    """Approves or rejects a pending request, using the posted action and comment."""
    action = request.POST.get('action')
    comment = request.POST.get('comment', '').strip()
    name = leave.employee.get_full_name() or leave.employee.username

    if action == 'approve':
        leave.status = LeaveRequest.Status.APPROVED
        verb = 'approved'
    elif action == 'reject':
        if not comment:
            messages.error(request, 'Please add a comment when rejecting a request.')
            return
        leave.status = LeaveRequest.Status.REJECTED
        verb = 'rejected'
    else:
        return

    leave.manager_comment = comment
    leave.save()
    messages.success(request, f"{verb.capitalize()} {name}'s leave request.")
    log_action(
        request, f'Leave {verb}',
        f"{request.user.username} {verb} {name}'s {leave.leave_type.name} leave from "
        f"{leave.start_date:%d %b %Y} to {leave.end_date:%d %b %Y}",
    )


# ---------- Manager: team requests ----------

@login_required
@role_required('manager')
def pending_requests(request):
    leave_requests = list(
        LeaveRequest.objects.filter(
            status=LeaveRequest.Status.PENDING,
            employee__role='employee',
            employee__profile__manager=request.user,
        ).select_related(
            'employee', 'leave_type', 'employee__profile__department'
        ).order_by('start_date')
    )
    for r in leave_requests:
        r.conflict = check_conflict(r)
    return render(request, 'leave/pending_requests.html', {'leave_requests': leave_requests})


@login_required
@role_required('manager')
@require_POST
def decide_request(request, pk):
    leave = get_object_or_404(
        LeaveRequest,
        pk=pk,
        employee__role='employee',
        employee__profile__manager=request.user,
    )
    if leave.status != LeaveRequest.Status.PENDING:
        messages.error(request, 'This request is no longer pending.')
        return redirect('pending_requests')

    apply_decision(request, leave)
    return redirect('pending_requests')


# ---------- Admin: all requests ----------

@login_required
@role_required('admin')
def all_requests(request):
    leave_requests = LeaveRequest.objects.select_related(
        'employee', 'leave_type', 'employee__profile__department'
    )

    status = request.GET.get('status', '')
    if status in LeaveRequest.Status.values:
        leave_requests = leave_requests.filter(status=status)
    else:
        status = ''

    department = request.GET.get('department', '')
    if department.isdigit():
        leave_requests = leave_requests.filter(employee__profile__department_id=department)
    else:
        department = ''

    leave_requests = list(leave_requests)
    for r in leave_requests:
        r.needs_admin = needs_admin_decision(r)
        if r.needs_admin:
            r.conflict = check_conflict(r)

    context = {
        'leave_requests': leave_requests,
        'departments': Department.objects.all().order_by('name'),
        'statuses': LeaveRequest.Status.choices,
        'selected_status': status,
        'selected_department': department,
    }
    return render(request, 'leave/all_requests.html', context)


@login_required
@role_required('admin')
@require_POST
def admin_decide_request(request, pk):
    leave = get_object_or_404(
        LeaveRequest.objects.select_related('employee'), pk=pk
    )
    if not needs_admin_decision(leave):
        messages.error(request, 'This request cannot be decided by the admin.')
        return redirect('all_requests')

    apply_decision(request, leave)
    return redirect('all_requests')


# ---------- Admin: reports ----------

def get_report_filters(request):
    """Reads the year and department from the page address."""
    year = request.GET.get('year', '')
    year = int(year) if year.isdigit() and 2000 <= int(year) <= 2100 else date.today().year

    department = request.GET.get('department', '')
    department = department if department.isdigit() else ''
    return year, department


def get_report_requests(year, department):
    leave_requests = LeaveRequest.objects.filter(start_date__year=year)
    if department:
        leave_requests = leave_requests.filter(employee__profile__department_id=department)
    return leave_requests


@login_required
@role_required('admin')
def reports(request):
    year, department = get_report_filters(request)
    leave_requests = get_report_requests(year, department)

    approved = LeaveRequest.Status.APPROVED
    pending = LeaveRequest.Status.PENDING

    totals = {
        'requests': leave_requests.count(),
        'approved_days': leave_requests.filter(status=approved).aggregate(
            total=Sum('days'))['total'] or 0,
        'pending': leave_requests.filter(status=pending).count(),
        'rejected': leave_requests.filter(status=LeaveRequest.Status.REJECTED).count(),
    }

    by_department = [
        {
            'name': row['employee__profile__department__name'],
            'requests': row['requests'],
            'approved_days': row['approved_days'] or 0,
            'pending_requests': row['pending_requests'],
        }
        for row in leave_requests.filter(employee__profile__department__isnull=False)
        .values('employee__profile__department__name')
        .annotate(
            requests=Count('id'),
            approved_days=Sum('days', filter=Q(status=approved)),
            pending_requests=Count('id', filter=Q(status=pending)),
        )
        .order_by('employee__profile__department__name')
    ]

    month_days = {
        row['month']: row['days']
        for row in leave_requests.filter(status=approved)
        .annotate(month=ExtractMonth('start_date'))
        .values('month')
        .annotate(days=Sum('days'))
        .order_by('month')
    }
    by_month = [(calendar.month_name[m], month_days.get(m, 0)) for m in range(1, 13)]

    by_employee = []
    rows = (
        leave_requests.values(
            'employee__username',
            'employee__first_name',
            'employee__last_name',
            'employee__profile__department__name',
        )
        .annotate(
            requests=Count('id'),
            approved_days=Sum('days', filter=Q(status=approved)),
            pending_days=Sum('days', filter=Q(status=pending)),
        )
        .order_by('employee__username')
    )
    for row in rows:
        full_name = f"{row['employee__first_name']} {row['employee__last_name']}".strip()
        by_employee.append({
            'name': full_name or row['employee__username'],
            'department': row['employee__profile__department__name'],
            'requests': row['requests'],
            'approved_days': row['approved_days'] or 0,
            'pending_days': row['pending_days'] or 0,
        })

    years = {d.year for d in LeaveRequest.objects.dates('start_date', 'year')}
    years.add(date.today().year)
    years.add(year)

    context = {
        'year': year,
        'years': sorted(years, reverse=True),
        'departments': Department.objects.all().order_by('name'),
        'selected_department': department,
        'totals': totals,
        'by_department': by_department,
        'by_month': by_month,
        'by_employee': by_employee,
    }
    return render(request, 'leave/reports.html', context)


@login_required
@role_required('admin')
def export_report(request):
    year, department = get_report_filters(request)
    leave_requests = get_report_requests(year, department).select_related(
        'employee', 'leave_type', 'employee__profile__department'
    ).order_by('start_date')

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="leave_report_{year}.csv"'

    writer = csv.writer(response)
    writer.writerow([
        'Employee', 'Username', 'Department', 'Leave Type',
        'From', 'To', 'Days', 'Status', 'Applied On',
    ])
    for r in leave_requests:
        profile = getattr(r.employee, 'profile', None)
        department_name = profile.department.name if profile and profile.department else ''
        writer.writerow([
            r.employee.get_full_name() or r.employee.username,
            r.employee.username,
            department_name,
            r.leave_type.name,
            r.start_date.isoformat(),
            r.end_date.isoformat(),
            r.days,
            r.get_status_display(),
            timezone.localtime(r.applied_on).strftime('%Y-%m-%d'),
        ])

    log_action(request, 'Report exported', f'Exported leave report for {year}')
    return response