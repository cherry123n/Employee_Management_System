from .models import AuditLog


def log_action(request, action, description):
    """Saves one audit entry: who did what."""
    user = request.user if request.user.is_authenticated else None
    AuditLog.objects.create(
        user=user,
        username=user.username if user else '',
        action=action,
        description=description[:300],
    )