import time

from rest_framework.permissions import BasePermission


class TotpRequired(BasePermission):
    message = "Требуется подтверждение через 2FA"

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True
        totp_timeout = request.session.get('totp_timeout', 0)
        if totp_timeout < int(time.time()):
            return False
        return bool(request.session.get('totp_activated', False))
