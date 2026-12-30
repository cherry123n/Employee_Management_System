import calendar as pycalendar
from datetime import date, timedelta

from django.db.models import Sum

from .models import BlackoutPeriod, Holiday, LeaveRequest


def is_working_day(day):
    """False for Saturdays, Sundays and company holidays."""
    if day.weekday() >= 5:
        return False
    return not Holiday.objects.filter(date=day).exists()


def leaves_on_day(day):
    """Approved leave requests that cover the given day (none on weekends and holidays)."""
    if not is_working_day(day):
        return LeaveRequest.objects.none()
    return LeaveRequest.objects.filter(
        status=LeaveRequest.Status.APPROVED,
        start_date__lte=day,
        end_date__gte=day,
    )


def count_working_days(start, end):
    """Counts days between start and end, skipping Saturdays, Sundays and company holidays."""
    holidays = set(
        Holiday.objects.filter(date__range=(start, end)).values_list('date', flat=True)
    )
    days = 0
    current = start
    while current <= end:
        if current.weekday() < 5 and current not in holidays:
            days += 1
        current += timedelta(days=1)
    return days


def get_leave_balance(user, leave_type, year):
    """Returns allowed, approved, pending and remaining days for one leave type in a year."""
    requests = LeaveRequest.objects.filter(
        employee=user,
        leave_type=leave_type,
        start_date__year=year,
    )
    approved = requests.filter(
        status=LeaveRequest.Status.APPROVED
    ).aggregate(total=Sum('days'))['total'] or 0
    pending = requests.filter(
        status=LeaveRequest.Status.PENDING
    ).aggregate(total=Sum('days'))['total'] or 0

    return {
        'leave_type': leave_type,
        'total': leave_type.days_per_year,
        'approved': approved,
        'pending': pending,
        'remaining': leave_type.days_per_year - approved - pending,
    }


def needs_admin_decision(leave):
    """True for a pending request that only the admin can decide:
    the employee is a manager, or the employee has no manager assigned."""
    if leave.status != LeaveRequest.Status.PENDING:
        return False
    profile = getattr(leave.employee, 'profile', None)
    has_manager = profile is not None and profile.manager_id is not None
    return leave.employee.role == 'manager' or not has_manager


def check_conflict(leave):
    """Checks if approving this request leaves the department below its minimum present.
    Only approved leave of other employees is counted.
    Returns a dict with 'status' (ok, conflict or unknown) and a 'message'."""
    profile = getattr(leave.employee, 'profile', None)
    department = profile.department if profile else None

    if department is None:
        return {
            'status': 'unknown',
            'message': 'No department assigned, so team availability cannot be checked.',
        }

    headcount = department.employees.filter(user__is_active=True).count()

    approved = list(
        LeaveRequest.objects.filter(
            status=LeaveRequest.Status.APPROVED,
            employee__profile__department=department,
            start_date__lte=leave.end_date,
            end_date__gte=leave.start_date,
        )
        .exclude(employee=leave.employee)
        .values_list('employee_id', 'start_date', 'end_date')
    )

    holidays = set(
        Holiday.objects.filter(
            date__range=(leave.start_date, leave.end_date)
        ).values_list('date', flat=True)
    )

    problem_days = []
    current = leave.start_date
    while current <= leave.end_date:
        if current.weekday() < 5 and current not in holidays:
            on_leave = {emp for emp, start, end in approved if start <= current <= end}
            available = headcount - len(on_leave) - 1
            if available < department.min_present:
                problem_days.append((current, max(available, 0)))
        current += timedelta(days=1)

    if not problem_days:
        return {'status': 'ok', 'message': 'No conflict'}

    worst_day, worst_available = min(problem_days, key=lambda item: item[1])
    message = (
        f'Approving this leaves only {worst_available} of {headcount} people available '
        f'on {worst_day:%d %b %Y}. Minimum required: {department.min_present}.'
    )
    if len(problem_days) > 1:
        message += f' {len(problem_days)} working days are affected.'

    return {'status': 'conflict', 'message': message}


def get_month_calendar(user, year, month):
    """Builds the team calendar data: one entry for each day of the month,
    for the department of the given user."""
    profile = getattr(user, 'profile', None)
    department = profile.department if profile else None

    first = date(year, month, 1)
    last = date(year, month, pycalendar.monthrange(year, month)[1])

    holidays = {
        h.date: h.name for h in Holiday.objects.filter(date__range=(first, last))
    }
    blackouts = list(
        BlackoutPeriod.objects.filter(start_date__lte=last, end_date__gte=first)
    )

    headcount = 0
    min_present = 0
    leaves = []
    if department is not None:
        headcount = department.employees.filter(user__is_active=True).count()
        min_present = department.min_present
        leaves = list(
            LeaveRequest.objects.filter(
                status=LeaveRequest.Status.APPROVED,
                employee__profile__department=department,
                start_date__lte=last,
                end_date__gte=first,
            ).select_related('employee')
        )

    days = []
    current = first
    while current <= last:
        weekend = current.weekday() >= 5
        holiday = holidays.get(current)
        blackout = next(
            (b.reason for b in blackouts if b.start_date <= current <= b.end_date), None
        )

        on_leave = []
        if not weekend and not holiday:
            names = {
                leave.employee.get_full_name() or leave.employee.username
                for leave in leaves
                if leave.start_date <= current <= leave.end_date
            }
            on_leave = sorted(names)

        status = 'ok'
        available = None
        if weekend or holiday:
            status = 'off'
        elif department is not None:
            available = headcount - len(on_leave)
            if available < min_present:
                status = 'low'
            elif on_leave and available == min_present:
                status = 'limit'

        days.append({
            'date': current.isoformat(),
            'day': current.day,
            'weekend': weekend,
            'holiday': holiday,
            'blackout': blackout,
            'on_leave': on_leave,
            'available': available,
            'status': status,
        })
        current += timedelta(days=1)

    return {
        'year': year,
        'month': month,
        'month_name': pycalendar.month_name[month],
        'first_weekday': first.weekday(),
        'department': department.name if department else None,
        'headcount': headcount,
        'min_present': min_present,
        'days': days,
    }