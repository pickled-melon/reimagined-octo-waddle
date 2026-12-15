import time
import pyotp
from datetime import datetime, date
from rest_framework import mixins, viewsets, serializers
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.contrib.auth.models import User
from django.contrib.auth import logout as django_logout
from django.contrib.auth import login as django_login
from django.contrib.auth import authenticate
from django.db.models import (
    Avg, BigIntegerField, Count, Max, Min, OuterRef, Subquery, Sum,
)
from django.db.models.deletion import ProtectedError
from django.db.models.functions import Coalesce
from schedule.models import *
from schedule.permissions import (
    CanModify, IsPrivilegedOrTeacher, TotpRequired,
    is_privileged, is_teacher,
)
from schedule.serializers import *
from schedule.export_utils import build_xlsx_response


def user_short_name(user):
    if user is None:
        return '-'
    profile = getattr(user, 'profile', None)
    patronymic = (profile.patronymic_name if profile else '') or ''
    initials = ''
    if user.first_name:
        initials += f'{user.first_name[0]}.'
    if patronymic:
        initials += f'{patronymic[0]}.'
    name = ' '.join(part for part in (user.last_name, initials) if part).strip()
    return name or user.username


class BaseScheduleViewSet(viewsets.ModelViewSet):
    author_filter_field = 'user_id'
    filter_params = None

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAuthenticated(), CanModify(), TotpRequired()]
        
        if self.action == 'export':
            return [IsAuthenticated(), CanModify()]
            
        return [IsAuthenticated(), IsPrivilegedOrTeacher()]

    def get_queryset(self):
        qs = super().get_queryset()
        if not self.request.user.is_authenticated:
            return qs.none()
        if is_privileged(self.request.user):
            user_id = self.request.query_params.get('user')
            if user_id:
                qs = qs.filter(**{self.author_filter_field: user_id})
        elif is_teacher(self.request.user):
            qs = self.get_teacher_queryset(qs)
        else:
            return qs.none()
        qs = self.apply_query_filters(qs)
        return self.annotate_queryset(qs)

    def get_teacher_queryset(self, qs):
        return qs

    def apply_query_filters(self, qs):
        if not self.filter_params:
            return qs
        for param, field in self.filter_params.items():
            value = self.request.query_params.get(param)
            if value:
                try:
                    qs = qs.filter(**{field: value})
                except (ValueError, TypeError):
                    continue
        return qs

    def annotate_queryset(self, qs):
        return qs

    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError as e:
            protected_objects = list(e.protected_objects)[:3]
            names = ', '.join(str(obj) for obj in protected_objects)
            more = f' и ещё {len(e.protected_objects) - 3}' if len(e.protected_objects) > 3 else ''
            raise ValidationError({
                'detail': f'Нельзя удалить: объект используется в {len(e.protected_objects)} записях ({names}{more}). Сначала удалите связанные записи.'
            })


class ProfileViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet
):
    queryset = Profile.objects.select_related('user').all().order_by(
        'user__last_name', 'user__first_name', 'patronymic_name', 'id'
    )
    serializer_class = ProfileSerializer

    def get_permissions(self):
        if self.action in ['login', 'register']:
            return []
        if self.action in ['update', 'partial_update']:
            return [IsAuthenticated(), CanModify(), TotpRequired()]
        if self.action in ['get_me', 'logout', 'refresh_totp', 'validate_totp', 'logout_totp']:
            return [IsAuthenticated()]
        if self.action in ['get_all']:
            return [IsAuthenticated(), CanModify()]
        return [IsAuthenticated(), IsPrivilegedOrTeacher()]

    def get_queryset(self):
        qs = super().get_queryset()
        if not self.request.user.is_authenticated:
            return qs.none()
        if is_privileged(self.request.user):
            user_id = self.request.query_params.get('user')
            if user_id:
                qs = qs.filter(user_id=user_id)
        elif not is_teacher(self.request.user):
            return qs.none()
        return qs

    @action(detail=False, methods=["GET"], url_path="stats")
    def get_stats(self, request, *args, **kwargs):
        stats = self.get_queryset().aggregate(count=Count("*"))
        return Response(stats)

    @action(detail=False, url_path="me", methods=['GET'])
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

    @action(detail=False, url_path="logout", methods=['POST'])
    def logout(self, *args, **kwargs):
        django_logout(self.request)
        return Response()

    @action(detail=False, url_path="login", methods=['POST'])
    def login(self, *args, **kwargs):
        username = self.request.data.get('username')
        password = self.request.data.get('password')
        user = authenticate(username=username, password=password)
        if user:
            django_login(self.request, user)
            return Response({'success': True}, status=200)
        return Response({'success': False}, status=403)

    @action(detail=False, url_path="register", methods=['POST'])
    def register(self, *args, **kwargs):
        username = self.request.data.get('username')
        password = self.request.data.get('password')
        if User.objects.filter(username=username).exists():
            return Response({'error': 'Пользователь существует'}, status=400)
        user = User.objects.create_user(username=username, password=password)
        django_login(self.request, user)
        return Response({'success': True}, status=201)

    @action(detail=False, url_path="all", methods=['GET'])
    def get_all(self, request, *args, **kwargs):
        users = User.objects.all().values(
            'id', 'username', 'first_name', 'last_name',
            'profile__patronymic_name'
        ).order_by('last_name', 'first_name', 'profile__patronymic_name', 'id')
        return Response(users)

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

    @action(detail=False, url_path="logout-totp", methods=['POST'], permission_classes=[IsAuthenticated])
    def logout_totp(self, request, *args, **kwargs):
        request.session.pop('totp_activated', None)
        request.session.pop('totp_timeout', None)
        return Response({'status': 'ok'})


class ClassroomViewSet(BaseScheduleViewSet):
    queryset = Classroom.objects.all().order_by('id')
    serializer_class = ClassroomSerializer

    def annotate_queryset(self, qs):
        return qs.annotate(
            weekly_lessons=Count('lessons', distinct=True),
            teachers_count=Count('lessons__workload__teacher', distinct=True),
            groups_count=Count('lessons__workload__study_group', distinct=True),
            subjects_count=Count('lessons__workload__subject', distinct=True),
        )

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        distinct_slots = BellSchedule.objects.values('start_time').distinct().count()
        ctx['max_daily_slots'] = distinct_slots or 7
        ctx['daily_load_map'] = getattr(self, '_daily_load_map', {})
        return ctx

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        target = page if page is not None else queryset
        ids = [c.id for c in target]
        daily_rows = (
            Lesson.objects.filter(classroom_id__in=ids)
            .values('classroom_id', 'week_day')
            .annotate(c=Count('id'))
        )
        daily_map = {}
        for r in daily_rows:
            daily_map.setdefault(r['classroom_id'], {})[str(r['week_day'])] = r['c']
        self._daily_load_map = daily_map
        serializer = self.get_serializer(target, many=True)
        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)

    @action(detail=False, methods=["GET"], url_path="stats")
    def get_stats(self, request, *args, **kwargs):
        stats = self.get_queryset().aggregate(
            count=Count("id"),
            avg=Avg("capacity"),
            max=Max("capacity"),
            min=Min("capacity"),
        )
        return Response(stats)


class SubjectViewSet(BaseScheduleViewSet):
    queryset = Subject.objects.prefetch_related('classrooms', 'groups', 'pictures').all().order_by('id')
    serializer_class = SubjectSerializer

    def annotate_queryset(self, qs):
        hours_sq = (
            Workload.objects.filter(subject=OuterRef('pk'))
            .values('subject').annotate(total=Sum('hours_count')).values('total')
        )
        avg_diff_sq = (
            Difficulty.objects.filter(subject=OuterRef('pk'))
            .values('subject').annotate(avg=Avg('points')).values('avg')
        )
        return qs.annotate(
            total_hours=Coalesce(Subquery(hours_sq), 0, output_field=BigIntegerField()),
            avg_difficulty=Subquery(avg_diff_sq),
            classrooms_count=Count('classrooms', distinct=True),
        )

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


class SubjectPictureViewSet(BaseScheduleViewSet):
    queryset = SubjectPicture.objects.select_related('subject').all().order_by('id')
    serializer_class = SubjectPictureSerializer

    @action(detail=False, methods=["GET"], url_path="stats")
    def get_stats(self, request, *args, **kwargs):
        stats = self.get_queryset().aggregate(count=Count("*"))
        return Response(stats)


class StudyYearViewSet(BaseScheduleViewSet):
    queryset = StudyYear.objects.all().order_by('id')
    serializer_class = StudyYearSerializer

    def annotate_queryset(self, qs):
        groups_sq = (
            StudyGroup.objects.filter(study_year=OuterRef('pk'), type='group')
            .values('study_year').annotate(cnt=Count('id')).values('cnt')
        )
        avg_students_sq = (
            StudyGroup.objects.filter(study_year=OuterRef('pk'))
            .values('study_year').annotate(avg=Avg('students_count')).values('avg')
        )
        avg_diff_sq = (
            Difficulty.objects.filter(study_year=OuterRef('pk'))
            .values('study_year').annotate(avg=Avg('points')).values('avg')
        )
        return qs.annotate(
            groups_count=Coalesce(Subquery(groups_sq), 0, output_field=BigIntegerField()),
            avg_students=Subquery(avg_students_sq),
            avg_difficulty=Subquery(avg_diff_sq),
        )

    @action(detail=False, methods=["GET"], url_path="stats")
    def get_stats(self, request, *args, **kwargs):
        qs = self.get_queryset()
        count = qs.count()
        total_groups = StudyGroup.objects.filter(study_year__in=qs, type='group').count()
        avg_groups = round(total_groups / count, 1) if count else 0
        stats = qs.aggregate(
            avg_weekly=Avg("max_weekly_hours"),
            avg_daily=Avg("max_daily_hours"),
        )
        stats['count'] = count
        stats['avg_groups'] = avg_groups
        return Response(stats)


class BellScheduleViewSet(BaseScheduleViewSet):
    queryset = BellSchedule.objects.all().order_by('id')
    serializer_class = BellScheduleSerializer

    def annotate_queryset(self, qs):
        return qs.annotate(
            lessons_count=Count('lessons', distinct=True)
        )

    @action(detail=False, methods=["GET"], url_path="stats")
    def get_stats(self, request, *args, **kwargs):
        qs = self.get_queryset()
        count = qs.count()
        total_lessons = Lesson.objects.filter(bell_schedule__in=qs).count()
        unique_times = qs.values('start_time').distinct().count()
        avg_lessons_per_slot = round(total_lessons / unique_times, 1) if unique_times else 0
        durations = []
        for b in qs:
            start = datetime.combine(date.today(), b.start_time)
            end = datetime.combine(date.today(), b.end_time)
            durations.append((end - start).total_seconds() / 60)
        avg_duration = round(sum(durations) / count, 1) if count else 0
        stats = {
            'count': count,
            'avg_duration': avg_duration,
            'total_lessons': total_lessons,
            'avg_lessons_per_slot': avg_lessons_per_slot,
        }
        return Response(stats)


class UserSubjectViewSet(BaseScheduleViewSet):
    queryset = UserSubject.objects.select_related('user', 'subject').all().order_by('id')
    serializer_class = UserSubjectSerializer
    author_filter_field = 'creator_id'

    def annotate_queryset(self, qs):
        hours_sq = (
            Workload.objects.filter(user=OuterRef('user'), subject=OuterRef('subject'))
            .values('user', 'subject').annotate(total=Sum('hours_count')).values('total')
        )
        groups_sq = (
            Workload.objects.filter(user=OuterRef('user'), subject=OuterRef('subject'))
            .values('user', 'subject').annotate(cnt=Count('study_group', distinct=True)).values('cnt')
        )
        return qs.annotate(
            assigned_hours=Coalesce(Subquery(hours_sq), 0, output_field=BigIntegerField()),
            assigned_groups=Coalesce(Subquery(groups_sq), 0, output_field=BigIntegerField()),
        )

    @action(detail=False, methods=["GET"], url_path="stats")
    def get_stats(self, request, *args, **kwargs):
        qs = self.get_queryset()
        count = qs.count()
        teachers_count = qs.values('user').distinct().count()
        subjects_count = qs.values('subject').distinct().count()
        avg_subjects = round(count / teachers_count, 1) if teachers_count else 0
        stats = {
            'count': count,
            'teachers_count': teachers_count,
            'subjects_count': subjects_count,
            'avg_subjects': avg_subjects,
        }
        return Response(stats)


class DifficultyViewSet(BaseScheduleViewSet):
    queryset = Difficulty.objects.select_related('study_year', 'subject').all().order_by('id')
    serializer_class = DifficultySerializer

    @action(detail=False, methods=["GET"], url_path="stats")
    def get_stats(self, request, *args, **kwargs):
        qs = self.get_queryset()
        stats = qs.aggregate(
            count=Count("*"),
            avg=Avg("points"),
            max=Max("points"),
            min=Min("points")
        )
        stats['hard_count'] = qs.filter(points__gte=8).count()
        stats['easy_count'] = qs.filter(points__lte=4).count()
        return Response(stats)


class StudyGroupViewSet(BaseScheduleViewSet):
    queryset = StudyGroup.objects.select_related('study_year', 'parent').all().order_by('id')
    serializer_class = StudyGroupSerializer

    def annotate_queryset(self, qs):
        hours_sq = (
            Workload.objects.filter(study_group=OuterRef('pk'))
            .values('study_group')
            .annotate(total=Sum('hours_count'))
            .values('total')
        )
        subgroups_sq = (
            StudyGroup.objects.filter(parent=OuterRef('pk'))
            .values('parent')
            .annotate(cnt=Count('id'))
            .values('cnt')
        )
        return qs.annotate(
            total_hours=Coalesce(Subquery(hours_sq), 0, output_field=BigIntegerField()),
            subgroups_count=Coalesce(Subquery(subgroups_sq), 0, output_field=BigIntegerField()),
        )

    @action(detail=False, methods=["GET"], url_path="stats")
    def get_stats(self, request, *args, **kwargs):
        stats = self.get_queryset().aggregate(
            count=Count("id"),
            total_students=Sum("students_count"),
            avg_students=Avg("students_count"),
        )
        return Response(stats)


class WorkloadViewSet(BaseScheduleViewSet):
    queryset = Workload.objects.select_related('study_group', 'teacher', 'subject').all().order_by('id')
    serializer_class = WorkloadSerializer
    filter_params = {
        'teacher': 'teacher_id',
        'subject': 'subject_id',
        'group': 'study_group_id',
    }

    def get_teacher_queryset(self, qs):
        return qs.filter(teacher=self.request.user)

    def annotate_queryset(self, qs):
        return qs.annotate(distributed_lessons=Count('lessons', distinct=True))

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

    @action(detail=False, methods=['get'])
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


class LessonViewSet(BaseScheduleViewSet):
    queryset = Lesson.objects.select_related(
        'workload__study_group',
        'workload__teacher',
        'workload__subject',
        'classroom',
        'bell_schedule'
    ).all().order_by('id')
    serializer_class = LessonSerializer
    filter_params = {
        'week_day': 'week_day',
        'teacher': 'workload__teacher_id',
        'group': 'workload__study_group_id',
        'subject': 'workload__subject_id',
        'classroom': 'classroom_id',
    }

    def get_teacher_queryset(self, qs):
        return qs.filter(workload__teacher=self.request.user)

    @action(detail=False, methods=["GET"], url_path="stats")
    def get_stats(self, request, *args, **kwargs):
        qs = self.get_queryset()
        total = qs.count()
        test_count = qs.filter(is_test=True).count()
        teacher_conflicts = qs.values('week_day', 'bell_schedule', 'workload__teacher').annotate(c=Count('id')).filter(c__gt=1).count()
        group_conflicts = qs.values('week_day', 'bell_schedule', 'workload__study_group').annotate(c=Count('id')).filter(c__gt=1).count()
        stats = {
            'count': total,
            'test_count': test_count,
            'teacher_conflicts': teacher_conflicts,
            'group_conflicts': group_conflicts,
        }
        return Response(stats)

    @action(detail=False, methods=['get'])
    def export(self, request):
        qs = self.get_queryset().select_related(
            'workload__study_group',
            'workload__subject',
            'workload__teacher__profile',
            'classroom',
            'bell_schedule',
        )
        headers = ['День недели', '№ урока', 'Время', 'Группа', 'Предмет', 'Учитель', 'Кабинет', 'Контрольная']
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
                'Да' if lesson.is_test else 'Нет',
            ])
        return build_xlsx_response(headers, rows, 'Расписание', 'lessons')