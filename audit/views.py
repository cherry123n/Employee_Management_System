from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import render

from accounts.permissions import role_required
from .models import AuditLog


@login_required
@role_required('admin')
def audit_log(request):
    entries = AuditLog.objects.all()

    query = request.GET.get('q', '').strip()
    if query:
        entries = entries.filter(
            Q(username__icontains=query)
            | Q(action__icontains=query)
            | Q(description__icontains=query)
        )

    page = Paginator(entries, 25).get_page(request.GET.get('page'))
    return render(request, 'audit/audit_log.html', {'page': page, 'query': query})