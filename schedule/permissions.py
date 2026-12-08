import time
from rest_framework.permissions import BasePermission
from schedule.models import Profile


def get_role(user):
    if not user or not user.is_authenticated:
        return None
    profile = getattr(user, 'profile', None)
    return profile.role if profile else None


def is_privileged(user):
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    return get_role(user) in (Profile.Role.METHODIST, Profile.Role.HEAD_TEACHER)


def is_teacher(user):
    return get_role(user) == Profile.Role.TEACHER


class CanModify(BasePermission):
    message = "Недостаточно прав для выполнения операции"

    def has_permission(self, request, view):
        return is_privileged(request.user)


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


class IsPrivileged(BasePermission):
    message = "Недостаточно прав"

    def has_permission(self, request, view):
        return is_privileged(request.user)


class IsTeacher(BasePermission):
    message = "Требуется роль учителя"

    def has_permission(self, request, view):
        return is_teacher(request.user)


class IsPrivilegedOrTeacher(BasePermission):
    message = "Недостаточно прав"

    def has_permission(self, request, view):
        return is_privileged(request.user) or is_teacher(request.user)