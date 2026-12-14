from django.conf import settings
from django.contrib import admin
from django.urls import path, include, re_path
from django.conf.urls.static import static
from rest_framework.routers import DefaultRouter

from debug_toolbar.toolbar import debug_toolbar_urls

from schedule.api import *
from schedule.views import protected_media

router = DefaultRouter()
router.register('profile', ProfileViewSet, basename='profile')
router.register('classrooms', ClassroomViewSet, basename='classrooms')
router.register('subjects', SubjectViewSet, basename='subjects')
router.register('subject-pictures', SubjectPictureViewSet, basename='subject-pictures')
router.register('study-years', StudyYearViewSet, basename='study-years')
router.register('bell-schedules', BellScheduleViewSet, basename='bell-schedules')
router.register('user-subjects', UserSubjectViewSet, basename='user-subjects')
router.register('difficulties', DifficultyViewSet, basename='difficulties')
router.register('study-groups', StudyGroupViewSet, basename='study-groups')
router.register('workloads', WorkloadViewSet, basename='workloads')
router.register('lessons', LessonViewSet, basename='lessons')

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include(router.urls)),
    re_path(r'^media/(?P<path>.*)$', protected_media, {'document_root': settings.MEDIA_ROOT}),
] + static(settings.STATIC_URL, document_root=settings.STATIC_ROOT) + debug_toolbar_urls()