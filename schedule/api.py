import time
import pyotp

from rest_framework import mixins, viewsets, serializers
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.filters import SearchFilter
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from django.contrib.auth.models import User
from django.contrib.auth import logout as django_logout
from django.contrib.auth import login as django_login
from django.contrib.auth import authenticate
from django.db.models import Avg, Count, Max, Min, Sum
from django.db.models.deletion import ProtectedError
from django.http import FileResponse
from django.utils import timezone

from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from schedule.models import *
from schedule.permissions import (
    CanModify,
    IsPrivilegedOrTeacher,
    TotpRequired,
    is_privileged,
    is_teacher,
)
from schedule.serializers import *

from datetime import datetime, date


class StatsSerializer(serializers.Serializer):
    count = serializers.IntegerField()
    avg = serializers.FloatField(required=False)
    max = serializers.IntegerField(required=False)
    min = serializers.IntegerField(required=False)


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
    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy', 'export']:
            return [IsAuthenticated(), CanModify(), TotpRequired()]
        return [IsAuthenticated(), IsPrivilegedOrTeacher()]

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
    filter_backends = [SearchFilter]
    search_fields = ['user__last_name', 'user__first_name', 'patronymic_name', 'user__username']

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
        stats = self.filter_queryset(self.get_queryset()).aggregate(count=Count("*"))
        serializer = StatsSerializer(instance=stats)

        return Response(serializer.data)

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

    @action(detail=False, url_path="validate-totp", methods=["POST"])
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
    filter_backends = [SearchFilter]
    search_fields = ['number']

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

        return qs.annotate(
            weekly_lessons=Count('lessons', distinct=True),
            teachers_count=Count('lessons__workload__teacher', distinct=True),
            groups_count=Count('lessons__workload__study_group', distinct=True),
            subjects_count=Count('lessons__workload__subject', distinct=True),
        )

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        distinct_slots = BellSchedule.objects.values('start_time').distinct().count()
        max_daily = distinct_slots or 7
        
        ctx['max_daily_slots'] = max_daily

        return ctx

    @action(detail=False, methods=["GET"], url_path="stats")
    def get_stats(self, request, *args, **kwargs):
        stats = self.filter_queryset(self.get_queryset()).aggregate(
            count=Count("id"),
            avg=Avg("capacity"),
            max=Max("capacity"),
            min=Min("capacity"),
        )
        serializer = StatsSerializer(instance=stats)
        return Response(serializer.data)


class SubjectViewSet(BaseScheduleViewSet):
    queryset = Subject.objects.prefetch_related('classrooms', 'groups', 'pictures').all().order_by('id')
    serializer_class = SubjectSerializer
    filter_backends = [SearchFilter]
    search_fields = ['title']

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
        qs = self.filter_queryset(self.get_queryset())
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
    filter_backends = [SearchFilter]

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
        stats = self.filter_queryset(self.get_queryset()).aggregate(count=Count("*"))
        serializer = StatsSerializer(instance=stats)

        return Response(serializer.data)


class StudyYearViewSet(BaseScheduleViewSet):
    queryset = StudyYear.objects.all().order_by('id')
    serializer_class = StudyYearSerializer
    filter_backends = [SearchFilter]
    search_fields = ['year']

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
        qs = self.filter_queryset(self.get_queryset())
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
    filter_backends = [SearchFilter]
    search_fields = ['lesson_number']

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
        qs = self.filter_queryset(self.get_queryset())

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
    filter_backends = [SearchFilter]
    search_fields = ['user__last_name', 'subject__title']

    def get_queryset(self):
        qs = super().get_queryset()

        if not self.request.user.is_authenticated:
            return qs.none()
        
        if is_privileged(self.request.user):
            user_id = self.request.query_params.get('user')

            if user_id:
                qs = qs.filter(creator_id=user_id)

        elif not is_teacher(self.request.user):
            return qs.none()

        return qs

    @action(detail=False, methods=["GET"], url_path="stats")
    def get_stats(self, request, *args, **kwargs):
        qs = self.filter_queryset(self.get_queryset())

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
    filter_backends = [SearchFilter]
    search_fields = ['subject__title', 'study_year__year']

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
        qs = self.filter_queryset(self.get_queryset())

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
    filter_backends = [SearchFilter]
    search_fields = ['name', 'letter']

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

        return qs.annotate(
            total_hours=Sum('workloads__hours_count'),
            subgroups_count=Count('subgroups', distinct=True)
        )

    @action(detail=False, methods=["GET"], url_path="stats")
    def get_stats(self, request, *args, **kwargs):
        stats = self.filter_queryset(self.get_queryset()).aggregate(
            count=Count("id"),
            total_students=Sum("students_count"),
            avg_students=Avg("students_count"),
        )

        return Response(stats)


class WorkloadViewSet(BaseScheduleViewSet):
    queryset = Workload.objects.select_related('study_group', 'teacher', 'subject').all().order_by('id')
    serializer_class = WorkloadSerializer
    filter_backends = [SearchFilter]
    search_fields = ['teacher__last_name', 'subject__title', 'study_group__name']
    
    filter_params = {
        'teacher': 'teacher_id',
        'subject': 'subject_id',
        'group': 'study_group_id',
    }

    def get_queryset(self):
        qs = super().get_queryset()

        if not self.request.user.is_authenticated:
            return qs.none()

        if is_privileged(self.request.user):
            user_id = self.request.query_params.get('user')

            if user_id:
                qs = qs.filter(user_id=user_id)
        elif is_teacher(self.request.user):
            qs = qs.filter(teacher=self.request.user)

        else:
            return qs.none()

        for param, field in self.filter_params.items():
            value = self.request.query_params.get(param)

            if value:
                try:
                    qs = qs.filter(**{field: value})
                except (ValueError, TypeError):
                    continue

        return qs.annotate(distributed_lessons=Count('lessons', distinct=True))

    @action(detail=False, methods=["GET"], url_path="stats")
    def get_stats(self, request, *args, **kwargs):
        qs = self.filter_queryset(self.get_queryset())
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
        qs = self.filter_queryset(self.get_queryset()).select_related(
            'study_group',
            'teacher__profile',
            'subject',
        )

        workbook = Workbook()
        sheet = workbook.active
        sheet.title = 'Нагрузки'
        headers = ['Группа', 'Учитель', 'Дисциплина', 'Часов по плану', 'Распределено', 'Остаток']
        sheet.append(headers)

        for cell in sheet[1]:
            cell.font = Font(bold=True)
            cell.fill = PatternFill('solid', fgColor='D9D9D9')

        for workload in qs:
            distributed = getattr(workload, 'distributed_lessons', 0)
            sheet.append([
                workload.study_group.name,
                user_short_name(workload.teacher),
                workload.subject.title,
                workload.hours_count,
                distributed,
                workload.hours_count - distributed,
            ])

        for index, column in enumerate(sheet.columns, start=1):
            length = max(len('' if cell.value is None else str(cell.value)) for cell in column)
            sheet.column_dimensions[get_column_letter(index)].width = length + 2

        buffer = BytesIO()
        workbook.save(buffer)
        buffer.seek(0)

        return FileResponse(
            buffer,
            as_attachment=True,
            filename=f"workloads_{timezone.now().strftime('%Y-%m-%d')}.xlsx",
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )


class LessonViewSet(BaseScheduleViewSet):
    queryset = Lesson.objects.select_related(
        'workload__study_group',
        'workload__teacher',
        'workload__subject',
        'classroom',
        'bell_schedule'
    ).all().order_by('id')

    serializer_class = LessonSerializer
    filter_backends = [SearchFilter]

    filter_params = {
        'week_day': 'week_day',
        'teacher': 'workload__teacher_id',
        'group': 'workload__study_group_id',
        'subject': 'workload__subject_id',
        'classroom': 'classroom_id',
    }

    search_fields = [
        'workload__teacher__last_name',
        'workload__subject__title',
        'classroom__number',
        'workload__study_group__name'
    ]

    def get_queryset(self):
        qs = super().get_queryset()
        if not self.request.user.is_authenticated:
            return qs.none()
        
        if is_privileged(self.request.user):
            user_id = self.request.query_params.get('user')

            if user_id:
                qs = qs.filter(user_id=user_id)
        elif is_teacher(self.request.user):
            qs = qs.filter(workload__teacher=self.request.user)
        else:
            return qs.none()

        for param, field in self.filter_params.items():
            value = self.request.query_params.get(param)

            if value:
                try:
                    qs = qs.filter(**{field: value})

                except (ValueError, TypeError):
                    continue

        return qs

    @action(detail=False, methods=["GET"], url_path="stats")
    def get_stats(self, request, *args, **kwargs):
        qs = self.filter_queryset(self.get_queryset())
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
        qs = self.filter_queryset(self.get_queryset()).select_related(
            'workload__study_group',
            'workload__subject',
            'workload__teacher__profile',
            'classroom',
            'bell_schedule',
        )

        workbook = Workbook()
        sheet = workbook.active
        sheet.title = 'Расписание'
        headers = ['День недели', '№ урока', 'Время', 'Группа', 'Предмет', 'Учитель', 'Кабинет', 'Контрольная']
        sheet.append(headers)

        for cell in sheet[1]:
            cell.font = Font(bold=True)
            cell.fill = PatternFill('solid', fgColor='D9D9D9')

        week_days = dict(Lesson.WEEK_DAYS)
        for lesson in qs:
            bell = lesson.bell_schedule
            sheet.append([
                week_days.get(lesson.week_day, ''),
                bell.lesson_number,
                f'{bell.start_time:%H:%M}-{bell.end_time:%H:%M}',
                lesson.workload.study_group.name,
                lesson.workload.subject.title,
                user_short_name(lesson.workload.teacher),
                lesson.classroom.number,
                'Да' if lesson.is_test else 'Нет',
            ])

        for index, column in enumerate(sheet.columns, start=1):
            length = max(len('' if cell.value is None else str(cell.value)) for cell in column)
            sheet.column_dimensions[get_column_letter(index)].width = length + 2

        buffer = BytesIO()
        workbook.save(buffer)
        buffer.seek(0)
        return FileResponse(
            buffer,
            as_attachment=True,
            filename=f"lessons_{timezone.now().strftime('%Y-%m-%d')}.xlsx",
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )