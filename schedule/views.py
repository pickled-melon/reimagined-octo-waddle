from django.conf import settings
from django.http import HttpResponseForbidden
from django.views.static import serve


def protected_media(request, path, document_root=None):
    if not request.user.is_authenticated:
        return HttpResponseForbidden("Authentication required")
    return serve(request, path, document_root=document_root or settings.MEDIA_ROOT)