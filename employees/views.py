from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from accounts.permissions import role_required
from audit.utils import log_action
from .forms import DepartmentForm, EmployeeForm
from .models import Department

User = get_user_model()


# ---------- Departments ----------

@login_required
@role_required('admin')
def department_list(request):
    departments = Department.objects.all().order_by('name')
    return render(request, 'employees/department_list.html', {'departments': departments})


@login_required
@role_required('admin')
def department_add(request):
    form = DepartmentForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        department = form.save()
        log_action(request, 'Department added', f'Added department {department.name}')
        return redirect('department_list')
    return render(request, 'employees/department_form.html', {'form': form, 'title': 'Add Department'})


@login_required
@role_required('admin')
def department_edit(request, pk):
    department = get_object_or_404(Department, pk=pk)
    form = DepartmentForm(request.POST or None, instance=department)
    if request.method == 'POST' and form.is_valid():
        department = form.save()
        log_action(request, 'Department updated', f'Updated department {department.name}')
        return redirect('department_list')
    return render(request, 'employees/department_form.html', {'form': form, 'title': 'Edit Department'})


@login_required
@role_required('admin')
@require_POST
def department_delete(request, pk):
    department = get_object_or_404(Department, pk=pk)
    name = department.name
    department.delete()
    log_action(request, 'Department deleted', f'Deleted department {name}')
    return redirect('department_list')


# ---------- Employees (admin) ----------

@login_required
@role_required('admin')
def employee_list(request):
    employees = User.objects.select_related(
        'profile__department', 'profile__manager'
    ).order_by('username')

    selected = request.GET.get('department', '')
    if selected.isdigit():
        employees = employees.filter(profile__department_id=selected)

    context = {
        'employees': employees,
        'departments': Department.objects.all().order_by('name'),
        'selected': selected,
    }
    return render(request, 'employees/employee_list.html', context)


@login_required
@role_required('admin')
def employee_add(request):
    form = EmployeeForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        log_action(
            request, 'Employee added',
            f'Added {user.username} as {user.get_role_display()}',
        )
        return redirect('employee_list')
    return render(request, 'employees/employee_form.html', {'form': form, 'title': 'Add Employee'})


@login_required
@role_required('admin')
def employee_edit(request, pk):
    user = get_object_or_404(User, pk=pk)
    form = EmployeeForm(request.POST or None, instance=user)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        log_action(request, 'Employee updated', f'Updated details of {user.username}')
        return redirect('employee_list')
    return render(request, 'employees/employee_form.html', {'form': form, 'title': 'Edit Employee'})


@login_required
@role_required('admin')
@require_POST
def employee_toggle_active(request, pk):
    user = get_object_or_404(User, pk=pk)
    if user.pk != request.user.pk:
        user.is_active = not user.is_active
        user.save()
        state = 'activated' if user.is_active else 'deactivated'
        log_action(request, f'Employee {state}', f'{user.username} was {state}')
    return redirect('employee_list')


# ---------- My Team (manager) ----------

@login_required
@role_required('manager')
def my_team(request):
    members = User.objects.filter(
        profile__manager=request.user
    ).select_related('profile__department').order_by('username')
    return render(request, 'employees/my_team.html', {'members': members})