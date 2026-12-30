from django import forms
from django.contrib.auth import get_user_model

from .models import Department, EmployeeProfile

User = get_user_model()


class DepartmentForm(forms.ModelForm):
    class Meta:
        model = Department
        fields = ['name', 'description', 'min_present']


class EmployeeForm(forms.ModelForm):
    password = forms.CharField(
        widget=forms.PasswordInput,
        required=False,
        label='Temporary password',
    )
    department = forms.ModelChoiceField(
        queryset=Department.objects.all(),
        required=False,
    )
    manager = forms.ModelChoiceField(
        queryset=User.objects.filter(role='manager', is_active=True),
        required=False,
    )
    designation = forms.CharField(max_length=100, required=False)
    phone = forms.CharField(max_length=15, required=False)
    date_of_joining = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date'}),
    )

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'role']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['email'].required = True

        managers = User.objects.filter(role='manager', is_active=True)
        if self.instance.pk:
            managers = managers.exclude(pk=self.instance.pk)
        self.fields['manager'].queryset = managers
        self.fields['manager'].label_from_instance = (
            lambda user: user.get_full_name() or user.username
        )

        if self.instance.pk:
            self.fields['password'].help_text = 'Leave blank to keep the current password.'
            profile = getattr(self.instance, 'profile', None)
            if profile:
                self.fields['department'].initial = profile.department
                self.fields['manager'].initial = profile.manager
                self.fields['designation'].initial = profile.designation
                self.fields['phone'].initial = profile.phone
                self.fields['date_of_joining'].initial = profile.date_of_joining
        else:
            self.fields['password'].required = True

    def clean_email(self):
        email = self.cleaned_data['email']
        exists = User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk)
        if exists.exists():
            raise forms.ValidationError('An employee with this email already exists.')
        return email

    def save(self, commit=True):
        user = super().save(commit=False)

        password = self.cleaned_data.get('password')
        if password:
            user.set_password(password)
        user.save()

        EmployeeProfile.objects.update_or_create(
            user=user,
            defaults={
                'department': self.cleaned_data['department'],
                'manager': self.cleaned_data['manager'],
                'designation': self.cleaned_data['designation'],
                'phone': self.cleaned_data['phone'],
                'date_of_joining': self.cleaned_data['date_of_joining'],
            },
        )
        return user