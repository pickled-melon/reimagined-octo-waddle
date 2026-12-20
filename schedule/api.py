import time

import pyotp
from django.contrib.auth import authenticate
from django.contrib.auth import login as django_login
from django.contrib.auth import logout as django_logout
from django.contrib.auth.models import User
from django.db.models import Avg, Count, Max, Min, Sum
from django.db.models.deletion import ProtectedError
from rest_framework import mixins, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from schedule.export_utils import build_xlsx_response
from schedule.models import (
    BellSchedule, Classroom, Difficulty, Lesson, Profile, StudyGroup,
    StudyYear, Subject, SubjectPicture, UserSubject, Workload,
)
from schedule.permissions import (
    CanModify, IsPrivilegedOrTeacher, TotpRequired, is_privileged, is_teacher,
)
from schedule.serializers import (
    BellScheduleSerializer, ClassroomSerializer, DifficultySerializer,
    LessonSerializer, ProfileSerializer, StudyGroupSerializer,
    StudyYearSerializer, SubjectPictureSerializer, SubjectSerializer,
    UserSubjectSerializer, WorkloadSerializer,
)
from schedule.utils import minutes_between, user_short_name


def delete_protected(instance):
    try:
        instance.delete()
    except ProtectedError as error:
        protected_objects = list(error.protected_objects)[:3]
        names = ', '.join(str(obj) for obj in protected_objects)
        more = f' и ещё {len(error.protected_objects) - 3}' if len(error.protected_objects) > 3 else ''
        raise ValidationError({
            'detail': f'Нельзя удалить: объект используется в {len(error.protected_objects)} записях ({names}{more}). Сначала удалите связанные записи.'
        })


class ProfileViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    queryset = Profile.objects.select_related('user').all().order_by(
        'user__last_name', 'user__first_name', 'patronymic_name', 'id'
    )
    serializer_class = ProfileSerializer
    permission_classes = [IsAuthenticated, IsPrivilegedOrTeacher]

    def get_permissions(self):
        if self.action in ['update', 'partial_update']:
            return [IsAuthenticated(), CanModify(), TotpRequired()]
        return super().get_permissions()

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if is_privileged(user):
            user_id = self.request.query_params.get('user')
            if user_id:
                qs = qs.filter(user_id=user_id)
        elif not is_teacher(user):
            return qs.none()
        return qs

    @action(detail=False, methods=["GET"], url_path="stats")
    def get_stats(self, request, *args, **kwargs):
        stats = self.get_queryset().aggregate(count=Count('id'))
        return Response(stats)

    @action(detail=False, url_path="me", methods=['GET'], permission_classes=[IsAuthenticated])
    def get_me(self, request, *args, **kwargs):
        data = {'is_authenticated': self.request.user.is_authenticated}
        if self.request.user.is_authenticated:
            profile = getattr(self.request.user, 'profile', None)
            totp_remaining = 0
            if self.request.session.get('totp_activated'):
                totp_remaining = max(
                    0,
                    self.request.session.get('totp_timeout', 0) - int(time.time())
                )
            data.update({
                "username": self.request.user.username,
                "id": self.request.user.id,
                "role": profile.role if profile else 0,
                "is_superuser": self.request.user.is_superuser,
                "has_totp_setup": bool(profile.totp_key) if profile else False,
                "totp_remaining": totp_remaining,
            })
        return Response(data=data)

    @action(detail=False, url_path="logout", methods=['POST'], permission_classes=[IsAuthenticated])
    def logout(self, *args, **kwargs):
        django_logout(self.request)
        return Response()

    @action(detail=False, url_path="login", methods=['POST'], permission_classes=[AllowAny])
    def login(self, *args, **kwargs):
        username = self.request.data.get('username')
        password = self.request.data.get('password')
        user = authenticate(username=username, password=password)
        if user:
            django_login(self.request, user)
            return Response({'success': True}, status=200)
        return Response({'success': False}, status=403)

    @action(
        detail=False,
        url_path="all",
        methods=['GET'],
        permission_classes=[IsAuthenticated, CanModify],
    )
    def get_all(self, request, *args, **kwargs):
        users = User.objects.select_related('profile').order_by(
            'last_name', 'first_name', 'profile__patronymic_name', 'id'
        )
        data = []
        for user in users:
            profile = getattr(user, 'profile', None)
            data.append({
                'id': user.id,
                'username': user.username,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'profile__patronymic_name': profile.patronymic_name if profile else '',
                'display_name': user_short_name(user),
            })
        return Response(data)

    @action(detail=False, url_path="refresh-totp", methods=['POST'], permission_classes=[IsAuthenticated])
    def refresh_totp(self, request, *args, **kwargs):
        random_str = pyotp.random_base32()
        request.user.profile.totp_key = random_str
        request.user.profile.save()
        k = pyotp.totp.TOTP(request.user.profile.totp_key)
        url = k.provisioning_uri(name=request.user.username, issuer_name="Школьное расписание")
        return Response({"url": url})

    @action(detail=False, url_path="validate-totp", methods=["POST"], permission_classes=[IsAuthenticated])
    def validate_totp(self, request, *args, **kwargs):
        class InnerSerializer(serializers.Serializer):
            key = serializers.CharField()

        serializer = InnerSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if not request.user.profile.totp_key:
            return Response({'error': 'Сначала сгенерируйте код'}, status=400)
        k = pyotp.totp.TOTP(request.user.profile.totp_key)
        if k.verify(serializer.validated_data['key'], valid_window=0):
            request.session["totp_activated"] = True
            request.session['totp_timeout'] = int(time.time()) + 600
            return Response({'status': 'ok'})
        request.session["totp_activated"] = False
        return Response({'status': 'restricted'})


class ClassroomViewSet(
    mixins.CreateModelMixin,
    mixins.DestroyModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.ListModelMixin,
    viewsets.GenericViewSet,
):
    queryset = Classroom.objects.all().order_by('id')
    serializer_class = ClassroomSerializer
    permission_classes = [IsAuthenticated, IsPrivilegedOrTeacher]

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAuthenticated(), CanModify(), TotpRequired()]
        return super().get_permissions()

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if is_privileged(user):
            user_id = self.request.query_params.get('user')
            if user_id:
                qs = qs.filter(user_id=user_id)
        elif not is_teacher(user):
            return qs.none()
        return qs.annotate(
            weekly_lessons=Count('lessons', distinct=True),
            teachers_count=Count('lessons__workload__teacher', distinct=True),
            groups_count=Count('lessons__workload__study_group', distinct=True),
            subjects_count=Count('lessons__workload__subject', distinct=True),
        )

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def perform_destroy(self, instance):
        delete_protected(instance)

    @action(detail=False, methods=["GET"], url_path="stats")
    def get_stats(self, request, *args, **kwargs):
        stats = self.get_queryset().aggregate(
            count=Count("id"),
            avg=Avg("capacity"),
            max=Max("capacity"),
            min=Min("capacity"),
        )
        return Response(stats)


class SubjectViewSet(
    mixins.CreateModelMixin,
    mixins.DestroyModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.ListModelMixin,
    viewsets.GenericViewSet,
):
    queryset = Subject.objects.prefetch_related('classrooms', 'groups', 'pictures').all().order_by('id')
    serializer_class = SubjectSerializer
    permission_classes = [IsAuthenticated, IsPrivilegedOrTeacher]

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAuthenticated(), CanModify(), TotpRequired()]
        return super().get_permissions()

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if is_privileged(user):
            user_id = self.request.query_params.get('user')
            if user_id:
                qs = qs.filter(user_id=user_id)
        elif not is_teacher(user):
            return qs.none()
        return qs

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def perform_destroy(self, instance):
        delete_protected(instance)

    @action(detail=False, methods=["GET"], url_path="stats")
    def get_stats(self, request, *args, **kwargs):
        qs = self.get_queryset()
        total = qs.count()
        extra = qs.filter(type='extracurricular').count()
        extra_percent = round(extra / total * 100, 1) if total else 0
        total_hours = qs.aggregate(total=Sum('workloads__hours_count'))['total'] or 0
        avg_diff = qs.aggregate(avg=Avg('difficulties__points'))['avg'] or 0
        stats = {
            'count': total,
            'extracurricular_percent': extra_percent,
            'total_hours': total_hours,
            'avg_difficulty': round(avg_diff, 1),
        }
        return Response(stats)


class SubjectPictureViewSet(
    mixins.CreateModelMixin,
    mixins.DestroyModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.ListModelMixin,
    viewsets.GenericViewSet,
):
    queryset = SubjectPicture.objects.select_related('subject').all().order_by('id')
    serializer_class = SubjectPictureSerializer
    permission_classes = [IsAuthenticated, IsPrivilegedOrTeacher]

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAuthenticated(), CanModify(), TotpRequired()]
        return super().get_permissions()

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if is_privileged(user):
            user_id = self.request.query_params.get('user')
            if user_id:
                qs = qs.filter(user_id=user_id)
        elif not is_teacher(user):
            return qs.none()
        return qs

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def perform_destroy(self, instance):
        delete_protected(instance)

    @action(detail=False, methods=["GET"], url_path="stats")
    def get_stats(self, request, *args, **kwargs):
        stats = self.get_queryset().aggregate(count=Count('id'))
        return Response(stats)


class StudyYearViewSet(
    mixins.CreateModelMixin,
    mixins.DestroyModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.ListModelMixin,
    viewsets.GenericViewSet,
):
    queryset = StudyYear.objects.all().order_by('id')
    serializer_class = StudyYearSerializer
    permission_classes = [IsAuthenticated, IsPrivilegedOrTeacher]

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAuthenticated(), CanModify(), TotpRequired()]
        return super().get_permissions()

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if is_privileged(user):
            user_id = self.request.query_params.get('user')
            if user_id:
                qs = qs.filter(user_id=user_id)
        elif not is_teacher(user):
            return qs.none()
        return qs

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def perform_destroy(self, instance):
        delete_protected(instance)

    @action(detail=False, methods=["GET"], url_path="stats")
    def get_stats(self, request, *args, **kwargs):
        qs = self.get_queryset()
        count = qs.count()
        total_groups = StudyGroup.objects.filter(study_year__in=qs).count()
        avg_groups = round(total_groups / count, 1) if count else 0
        stats = qs.aggregate(
            avg_weekly=Avg("max_weekly_hours"),
            avg_daily=Avg("max_daily_hours"),
        )
        stats['count'] = count
        stats['avg_groups'] = avg_groups
        return Response(stats)


class BellScheduleViewSet(
    mixins.CreateModelMixin,
    mixins.DestroyModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.ListModelMixin,
    viewsets.GenericViewSet,
):
    queryset = BellSchedule.objects.all().order_by('id')
    serializer_class = BellScheduleSerializer
    permission_classes = [IsAuthenticated, IsPrivilegedOrTeacher]

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAuthenticated(), CanModify(), TotpRequired()]
        return super().get_permissions()

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if is_privileged(user):
            user_id = self.request.query_params.get('user')
            if user_id:
                qs = qs.filter(user_id=user_id)
        elif not is_teacher(user):
            return qs.none()
        return qs.annotate(lessons_count=Count('lessons', distinct=True))

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def perform_destroy(self, instance):
        delete_protected(instance)

    @action(detail=False, methods=["GET"], url_path="stats")
    def get_stats(self, request, *args, **kwargs):
        qs = self.get_queryset()
        count = qs.count()
        total_lessons = Lesson.objects.filter(bell_schedule__in=qs).count()
        unique_times = qs.order_by().values('start_time').distinct().count()
        avg_lessons_per_slot = round(total_lessons / unique_times, 1) if unique_times else 0
        durations = [
            minutes_between(b.start_time, b.end_time)
            for b in qs
        ]
        avg_duration = round(sum(durations) / count, 1) if count else 0
        stats = {
            'count': count,
            'avg_duration': avg_duration,
            'total_lessons': total_lessons,
            'avg_lessons_per_slot': avg_lessons_per_slot,
        }
        return Response(stats)


class UserSubjectViewSet(
    mixins.CreateModelMixin,
    mixins.DestroyModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.ListModelMixin,
    viewsets.GenericViewSet,
):
    queryset = UserSubject.objects.select_related('user', 'subject').all().order_by('id')
    serializer_class = UserSubjectSerializer
    permission_classes = [IsAuthenticated, IsPrivilegedOrTeacher]

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAuthenticated(), CanModify(), TotpRequired()]
        return super().get_permissions()

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if is_privileged(user):
            user_id = self.request.query_params.get('user')
            if user_id:
                qs = qs.filter(creator_id=user_id)
        elif not is_teacher(user):
            return qs.none()
        return qs

    def perform_create(self, serializer):
        serializer.save(creator=self.request.user)

    def perform_destroy(self, instance):
        delete_protected(instance)

    @action(detail=False, methods=["GET"], url_path="stats")
    def get_stats(self, request, *args, **kwargs):
        qs = self.get_queryset()
        count = qs.count()
        teachers_count = qs.order_by().values('user').distinct().count()
        subjects_count = qs.order_by().values('subject').distinct().count()
        avg_subjects = round(count / teachers_count, 1) if teachers_count else 0
        stats = {
            'count': count,
            'teachers_count': teachers_count,
            'subjects_count': subjects_count,
            'avg_subjects': avg_subjects,
        }
        return Response(stats)


class DifficultyViewSet(
    mixins.CreateModelMixin,
    mixins.DestroyModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.ListModelMixin,
    viewsets.GenericViewSet,
):
    queryset = Difficulty.objects.select_related('study_year', 'subject').all().order_by('id')
    serializer_class = DifficultySerializer
    permission_classes = [IsAuthenticated, IsPrivilegedOrTeacher]

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAuthenticated(), CanModify(), TotpRequired()]
        return super().get_permissions()

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if is_privileged(user):
            user_id = self.request.query_params.get('user')
            if user_id:
                qs = qs.filter(user_id=user_id)
        elif not is_teacher(user):
            return qs.none()
        return qs

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def perform_destroy(self, instance):
        delete_protected(instance)

    @action(detail=False, methods=["GET"], url_path="stats")
    def get_stats(self, request, *args, **kwargs):
        qs = self.get_queryset()
        stats = qs.aggregate(
            count=Count("id"),
            avg=Avg("points"),
            max=Max("points"),
            min=Min("points"),
        )
        stats['hard_count'] = qs.filter(points__gte=8).count()
        stats['easy_count'] = qs.filter(points__lte=4).count()
        return Response(stats)


class StudyGroupViewSet(
    mixins.CreateModelMixin,
    mixins.DestroyModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.ListModelMixin,
    viewsets.GenericViewSet,
):
    queryset = StudyGroup.objects.select_related('study_year').all().order_by('id')
    serializer_class = StudyGroupSerializer
    permission_classes = [IsAuthenticated, IsPrivilegedOrTeacher]

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAuthenticated(), CanModify(), TotpRequired()]
        return super().get_permissions()

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if is_privileged(user):
            user_id = self.request.query_params.get('user')
            if user_id:
                qs = qs.filter(user_id=user_id)
        elif not is_teacher(user):
            return qs.none()
        return qs

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def perform_destroy(self, instance):
        delete_protected(instance)

    @action(detail=False, methods=["GET"], url_path="stats")
    def get_stats(self, request, *args, **kwargs):
        stats = self.get_queryset().aggregate(
            count=Count("id"),
            total_students=Sum("students_count"),
            avg_students=Avg("students_count"),
        )
        return Response(stats)


class WorkloadViewSet(
    mixins.CreateModelMixin,
    mixins.DestroyModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.ListModelMixin,
    viewsets.GenericViewSet,
):
    queryset = Workload.objects.select_related('study_group', 'teacher', 'subject').all().order_by('id')
    serializer_class = WorkloadSerializer
    permission_classes = [IsAuthenticated, IsPrivilegedOrTeacher]

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAuthenticated(), CanModify(), TotpRequired()]
        return super().get_permissions()

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if is_privileged(user):
            user_id = self.request.query_params.get('user')
            if user_id:
                qs = qs.filter(user_id=user_id)
        elif is_teacher(user):
            qs = qs.filter(teacher=user)
        else:
            return qs.none()

        teacher = self.request.query_params.get('teacher')
        if teacher and teacher.isdigit():
            qs = qs.filter(teacher_id=int(teacher))
        subject = self.request.query_params.get('subject')
        if subject and subject.isdigit():
            qs = qs.filter(subject_id=int(subject))
        group = self.request.query_params.get('group')
        if group and group.isdigit():
            qs = qs.filter(study_group_id=int(group))

        return qs.annotate(distributed_lessons=Count('lessons', distinct=True))

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def perform_destroy(self, instance):
        delete_protected(instance)

    @action(detail=False, methods=["GET"], url_path="stats")
    def get_stats(self, request, *args, **kwargs):
        qs = self.get_queryset()
        total_planned = qs.aggregate(total=Sum('hours_count'))['total'] or 0
        total_distributed = Lesson.objects.filter(workload__in=qs).count()
        stats = {
            'count': qs.count(),
            'planned': total_planned,
            'distributed': total_distributed,
            'unassigned': max(0, total_planned - total_distributed),
        }
        return Response(stats)

    @action(
        detail=False,
        methods=['get'],
        permission_classes=[IsAuthenticated, CanModify],
    )
    def export(self, request):
        qs = self.get_queryset().select_related(
            'study_group',
            'teacher__profile',
            'subject',
        )
        headers = ['Группа', 'Учитель', 'Дисциплина', 'Часов по плану', 'Распределено', 'Остаток']
        rows = []
        for workload in qs:
            distributed = getattr(workload, 'distributed_lessons', 0)
            rows.append([
                workload.study_group.name,
                user_short_name(workload.teacher),
                workload.subject.title,
                workload.hours_count,
                distributed,
                workload.hours_count - distributed,
            ])
        return build_xlsx_response(headers, rows, 'Нагрузки', 'workloads')


class LessonViewSet(
    mixins.CreateModelMixin,
    mixins.DestroyModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.ListModelMixin,
    viewsets.GenericViewSet,
):
    queryset = Lesson.objects.select_related(
        'workload__study_group',
        'workload__teacher',
        'workload__subject',
        'classroom',
        'bell_schedule',
    ).all().order_by('id')
    serializer_class = LessonSerializer
    permission_classes = [IsAuthenticated, IsPrivilegedOrTeacher]

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAuthenticated(), CanModify(), TotpRequired()]
        return super().get_permissions()

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if is_privileged(user):
            user_id = self.request.query_params.get('user')
            if user_id:
                qs = qs.filter(user_id=user_id)
        elif is_teacher(user):
            qs = qs.filter(workload__teacher=user)
        else:
            return qs.none()

        week_day = self.request.query_params.get('week_day')
        if week_day and week_day.isdigit():
            qs = qs.filter(week_day=int(week_day))
        teacher = self.request.query_params.get('teacher')
        if teacher and teacher.isdigit():
            qs = qs.filter(workload__teacher_id=int(teacher))
        group = self.request.query_params.get('group')
        if group and group.isdigit():
            qs = qs.filter(workload__study_group_id=int(group))
        subject = self.request.query_params.get('subject')
        if subject and subject.isdigit():
            qs = qs.filter(workload__subject_id=int(subject))
        classroom = self.request.query_params.get('classroom')
        if classroom and classroom.isdigit():
            qs = qs.filter(classroom_id=int(classroom))
        return qs

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def perform_destroy(self, instance):
        delete_protected(instance)

    @action(detail=False, methods=["GET"], url_path="stats")
    def get_stats(self, request, *args, **kwargs):
        qs = self.get_queryset()
        total = qs.count()
        teacher_conflicts = qs.order_by().values(
            'week_day', 'bell_schedule', 'workload__teacher'
        ).annotate(c=Count('id')).filter(c__gt=1).count()
        group_conflicts = qs.order_by().values(
            'week_day', 'bell_schedule', 'workload__study_group'
        ).annotate(c=Count('id')).filter(c__gt=1).count()
        stats = {
            'count': total,
            'teacher_conflicts': teacher_conflicts,
            'group_conflicts': group_conflicts,
        }
        return Response(stats)

    @action(
        detail=False,
        methods=['get'],
        permission_classes=[IsAuthenticated, CanModify],
    )
    def export(self, request):
        qs = self.get_queryset().select_related(
            'workload__study_group',
            'workload__subject',
            'workload__teacher__profile',
            'classroom',
            'bell_schedule',
        )
        headers = ['День недели', '№ урока', 'Время', 'Группа', 'Предмет', 'Учитель', 'Кабинет']
        week_days = dict(Lesson.WEEK_DAYS)
        rows = []
        for lesson in qs:
            bell = lesson.bell_schedule
            rows.append([
                week_days.get(lesson.week_day, ''),
                bell.lesson_number,
                f'{bell.start_time:%H:%M}-{bell.end_time:%H:%M}',
                lesson.workload.study_group.name,
                lesson.workload.subject.title,
                user_short_name(lesson.workload.teacher),
                lesson.classroom.number,
            ])
        return build_xlsx_response(headers, rows, 'Расписание', 'lessons')
