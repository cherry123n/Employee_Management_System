from django import forms

from .models import LeaveType, Holiday, BlackoutPeriod, LeaveRequest
from .utils import count_working_days, get_leave_balance


class LeaveTypeForm(forms.ModelForm):
    class Meta:
        model = LeaveType
        fields = ['name', 'days_per_year', 'description']


class HolidayForm(forms.ModelForm):
    class Meta:
        model = Holiday
        fields = ['name', 'date']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
        }


class BlackoutPeriodForm(forms.ModelForm):
    class Meta:
        model = BlackoutPeriod
        fields = ['reason', 'start_date', 'end_date']
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'end_date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
        }


class LeaveRequestForm(forms.ModelForm):
    class Meta:
        model = LeaveRequest
        fields = ['leave_type', 'start_date', 'end_date', 'reason']
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'end_date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'reason': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.days = 0

    def clean(self):
        cleaned = super().clean()
        leave_type = cleaned.get('leave_type')
        start = cleaned.get('start_date')
        end = cleaned.get('end_date')

        if not (leave_type and start and end):
            return cleaned

        if end < start:
            raise forms.ValidationError('End date cannot be before start date.')

        if start.year != end.year:
            raise forms.ValidationError(
                'Leave must start and end in the same year. Please submit two requests.'
            )

        blackout = BlackoutPeriod.objects.filter(
            start_date__lte=end, end_date__gte=start
        ).first()
        if blackout:
            raise forms.ValidationError(
                f'Leave is not allowed from {blackout.start_date:%d %b %Y} '
                f'to {blackout.end_date:%d %b %Y} ({blackout.reason}).'
            )

        days = count_working_days(start, end)
        if days == 0:
            raise forms.ValidationError(
                'These dates have no working days. Weekends and company holidays are not counted.'
            )

        overlap = LeaveRequest.objects.filter(
            employee=self.user,
            status__in=[LeaveRequest.Status.PENDING, LeaveRequest.Status.APPROVED],
            start_date__lte=end,
            end_date__gte=start,
        ).exists()
        if overlap:
            raise forms.ValidationError(
                'You already have a pending or approved leave request on these dates.'
            )

        balance = get_leave_balance(self.user, leave_type, start.year)
        if days > balance['remaining']:
            raise forms.ValidationError(
                f'You need {days} day(s), but only {balance["remaining"]} day(s) '
                f'are left for {leave_type.name}.'
            )

        self.days = days
        return cleaned

    def save(self, commit=True):
        leave = super().save(commit=False)
        leave.employee = self.user
        leave.days = self.days
        if commit:
            leave.save()
        return leave