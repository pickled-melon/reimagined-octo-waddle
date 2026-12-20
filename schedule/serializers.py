from django.db.models import Avg, Count, Sum
from rest_framework import serializers

from schedule.models import (
    BellSchedule, Classroom, Difficulty, Lesson, Profile, StudyGroup,
    StudyYear, Subject, SubjectPicture, UserSubject, Workload,
)
from schedule.utils import minutes_between, user_full_name


class ProfileSerializer(serializers.ModelSerializer):
    role_display = serializers.CharField(source='get_role_display', read_only=True)
    username = serializers.CharField(source='user.username', read_only=True)
    user_display = serializers.SerializerMethodField()
    first_name = serializers.CharField(source='user.first_name', required=False, allow_blank=True)
    last_name = serializers.CharField(source='user.last_name', required=False, allow_blank=True)

    class Meta:
        model = Profile
        fields = [
            'id', 'user', 'username', 'user_display', 'last_name', 'first_name',
            'patronymic_name', 'role', 'role_display',
        ]
        read_only_fields = ['user']

    def get_user_display(self, obj):
        return user_full_name(obj.user)

    def update(self, instance, validated_data):
        user_data = validated_data.pop('user', {})
        user = instance.user
        if user is not None:
            if 'first_name' in user_data:
                user.first_name = user_data['first_name']
            if 'last_name' in user_data:
                user.last_name = user_data['last_name']
            user.save()
        return super().update(instance, validated_data)


class ClassroomSerializer(serializers.ModelSerializer):
    user_display = serializers.SerializerMethodField()
    weekly_lessons = serializers.SerializerMethodField()
    utilization_percent = serializers.SerializerMethodField()
    teachers_count = serializers.SerializerMethodField()
    groups_count = serializers.SerializerMethodField()
    subjects_count = serializers.SerializerMethodField()
    daily_load = serializers.SerializerMethodField()

    class Meta:
        model = Classroom
        fields = [
            'id', 'number', 'capacity', 'picture', 'user', 'user_display',
            'weekly_lessons', 'utilization_percent',
            'teachers_count', 'groups_count', 'subjects_count', 'daily_load',
        ]

    def get_user_display(self, obj):
        return user_full_name(obj.user)

    def get_weekly_lessons(self, obj):
        return getattr(obj, 'weekly_lessons', 0)

    def get_utilization_percent(self, obj):
        weekly = self.get_weekly_lessons(obj)
        max_daily_slots = BellSchedule.objects.values('start_time').distinct().count() or 7
        total = max_daily_slots * 6
        if not total:
            return 0
        return round(weekly / total * 100, 1)

    def get_teachers_count(self, obj):
        return getattr(obj, 'teachers_count', 0)

    def get_groups_count(self, obj):
        return getattr(obj, 'groups_count', 0)

    def get_subjects_count(self, obj):
        return getattr(obj, 'subjects_count', 0)

    def get_daily_load(self, obj):
        rows = Lesson.objects.filter(classroom=obj).values('week_day').annotate(count=Count('id'))
        by_day = {row['week_day']: row['count'] for row in rows}
        return {str(day): by_day.get(day, 0) for day in range(1, 7)}


class SubjectPictureSerializer(serializers.ModelSerializer):
    user_display = serializers.SerializerMethodField()

    class Meta:
        model = SubjectPicture
        fields = ['id', 'image', 'subject', 'user', 'user_display']

    def get_user_display(self, obj):
        return user_full_name(obj.user)


class SubjectSerializer(serializers.ModelSerializer):
    type_display = serializers.CharField(source='get_type_display', read_only=True)
    pictures = SubjectPictureSerializer(many=True, read_only=True)
    user_display = serializers.SerializerMethodField()
    total_hours = serializers.SerializerMethodField()
    avg_difficulty = serializers.SerializerMethodField()
    classrooms_count = serializers.SerializerMethodField()

    class Meta:
        model = Subject
        fields = [
            'id', 'title', 'type', 'type_display', 'classrooms', 'classrooms_count',
            'groups',
            'pictures', 'user', 'user_display', 'total_hours', 'avg_difficulty',
        ]

    def get_user_display(self, obj):
        return user_full_name(obj.user)

    def get_total_hours(self, obj):
        return obj.workloads.aggregate(total=Sum('hours_count'))['total'] or 0

    def get_avg_difficulty(self, obj):
        if obj.type == 'extracurricular':
            return None
        avg = obj.difficulties.aggregate(avg=Avg('points'))['avg']
        return round(avg, 1) if avg else 0

    def get_classrooms_count(self, obj):
        return obj.classrooms.count()


class StudyYearSerializer(serializers.ModelSerializer):
    user_display = serializers.SerializerMethodField()
    groups_count = serializers.SerializerMethodField()
    avg_students = serializers.SerializerMethodField()
    avg_difficulty = serializers.SerializerMethodField()

    class Meta:
        model = StudyYear
        fields = [
            'id', 'year', 'max_weekly_hours', 'max_daily_hours',
            'groups_count', 'avg_students', 'avg_difficulty',
            'user', 'user_display',
        ]

    def get_user_display(self, obj):
        return user_full_name(obj.user)

    def get_groups_count(self, obj):
        return obj.groups.count()

    def get_avg_students(self, obj):
        avg = obj.groups.aggregate(avg=Avg('students_count'))['avg']
        return round(avg) if avg else 0

    def get_avg_difficulty(self, obj):
        avg = obj.difficulties.aggregate(avg=Avg('points'))['avg']
        return round(avg, 1) if avg else 0


class BellScheduleSerializer(serializers.ModelSerializer):
    user_display = serializers.SerializerMethodField()
    duration_minutes = serializers.SerializerMethodField()
    lessons_count = serializers.SerializerMethodField()

    class Meta:
        model = BellSchedule
        fields = [
            'id', 'lesson_number', 'start_time', 'end_time',
            'duration_minutes', 'lessons_count', 'user', 'user_display',
        ]

    def get_user_display(self, obj):
        return user_full_name(obj.user)

    def get_duration_minutes(self, obj):
        return int(minutes_between(obj.start_time, obj.end_time))

    def get_lessons_count(self, obj):
        return getattr(obj, 'lessons_count', 0)


class UserSubjectSerializer(serializers.ModelSerializer):
    subject_display = serializers.CharField(source='subject.title', read_only=True)
    user_display = serializers.SerializerMethodField()
    creator_display = serializers.SerializerMethodField()
    assigned_hours = serializers.SerializerMethodField()
    assigned_groups = serializers.SerializerMethodField()

    class Meta:
        model = UserSubject
        fields = [
            'id', 'user', 'subject', 'user_display', 'subject_display',
            'creator', 'creator_display', 'assigned_hours', 'assigned_groups',
        ]

    def get_user_display(self, obj):
        return user_full_name(obj.user)

    def get_creator_display(self, obj):
        return user_full_name(obj.creator)

    def get_assigned_hours(self, obj):
        total = Workload.objects.filter(
            teacher_id=obj.user_id,
            subject_id=obj.subject_id,
        ).aggregate(total=Sum('hours_count'))['total']
        return total or 0

    def get_assigned_groups(self, obj):
        return Workload.objects.filter(
            teacher_id=obj.user_id,
            subject_id=obj.subject_id,
        ).aggregate(count=Count('study_group', distinct=True))['count']


class DifficultySerializer(serializers.ModelSerializer):
    study_year_display = serializers.CharField(source='study_year.year', read_only=True)
    subject_display = serializers.CharField(source='subject.title', read_only=True)
    user_display = serializers.SerializerMethodField()
    category = serializers.SerializerMethodField()

    class Meta:
        model = Difficulty
        fields = [
            'id', 'study_year', 'subject', 'points', 'category',
            'study_year_display', 'subject_display', 'user', 'user_display',
        ]

    def get_user_display(self, obj):
        return user_full_name(obj.user)

    def get_category(self, obj):
        if obj.points >= 8:
            return 'Высокая'
        if obj.points >= 5:
            return 'Средняя'
        return 'Низкая'


class StudyGroupSerializer(serializers.ModelSerializer):
    name = serializers.CharField(read_only=True)
    letter = serializers.CharField(max_length=1, required=True, allow_blank=False)
    user_display = serializers.SerializerMethodField()
    total_hours = serializers.SerializerMethodField()
    max_weekly_hours = serializers.IntegerField(source='study_year.max_weekly_hours', read_only=True)
    load_percent = serializers.SerializerMethodField()

    class Meta:
        model = StudyGroup
        fields = [
            'id', 'name', 'students_count', 'letter', 'study_year', 'enrollment_year',
            'user', 'user_display', 'total_hours', 'max_weekly_hours', 'load_percent',
        ]

    def get_user_display(self, obj):
        return user_full_name(obj.user)

    def get_total_hours(self, obj):
        return obj.workloads.aggregate(total=Sum('hours_count'))['total'] or 0

    def get_load_percent(self, obj):
        hours = self.get_total_hours(obj)
        max_h = obj.study_year.max_weekly_hours if obj.study_year else 0
        if not max_h:
            return 0
        return round(hours / max_h * 100, 1)


class WorkloadSerializer(serializers.ModelSerializer):
    study_group_display = serializers.CharField(source='study_group.name', read_only=True)
    teacher_display = serializers.SerializerMethodField()
    subject_display = serializers.CharField(source='subject.title', read_only=True)
    user_display = serializers.SerializerMethodField()
    distributed_lessons = serializers.SerializerMethodField()
    unassigned_hours = serializers.SerializerMethodField()
    progress_percent = serializers.SerializerMethodField()

    class Meta:
        model = Workload
        fields = [
            'id', 'hours_count', 'study_group', 'teacher', 'subject',
            'study_group_display', 'teacher_display', 'subject_display',
            'user', 'user_display', 'distributed_lessons', 'unassigned_hours', 'progress_percent',
        ]

    def get_user_display(self, obj):
        return user_full_name(obj.user)

    def get_teacher_display(self, obj):
        return user_full_name(obj.teacher)

    def get_distributed_lessons(self, obj):
        return getattr(obj, 'distributed_lessons', 0)

    def get_unassigned_hours(self, obj):
        distributed = self.get_distributed_lessons(obj)
        return max(0, obj.hours_count - distributed)

    def get_progress_percent(self, obj):
        if not obj.hours_count:
            return 0
        distributed = self.get_distributed_lessons(obj)
        return min(100, round(distributed / obj.hours_count * 100, 1))


class LessonSerializer(serializers.ModelSerializer):
    classroom_display = serializers.CharField(source='classroom.number', read_only=True)
    bell_schedule_display = serializers.SerializerMethodField()
    workload_display = serializers.SerializerMethodField()
    teacher_display = serializers.SerializerMethodField()
    week_day_display = serializers.CharField(source='get_week_day_display', read_only=True)
    user_display = serializers.SerializerMethodField()
    teacher_id = serializers.IntegerField(source='workload.teacher_id', read_only=True)
    study_group_id = serializers.IntegerField(source='workload.study_group_id', read_only=True)
    subject_id = serializers.IntegerField(source='workload.subject_id', read_only=True)
    study_group_display = serializers.CharField(source='workload.study_group.name', read_only=True)
    subject_display = serializers.CharField(source='workload.subject.title', read_only=True)

    class Meta:
        model = Lesson
        fields = [
            'id', 'week_day', 'week_day_display', 'workload', 'classroom',
            'bell_schedule', 'workload_display', 'teacher_display', 'classroom_display',
            'bell_schedule_display', 'user', 'user_display',
            'teacher_id', 'study_group_id', 'subject_id', 'study_group_display', 'subject_display',
        ]

    def get_user_display(self, obj):
        return user_full_name(obj.user)

    def get_workload_display(self, obj):
        workload = obj.workload
        if workload is None:
            return '-'
        return f"{workload.study_group.name} - {workload.subject.title}"

    def get_teacher_display(self, obj):
        if obj.workload is None:
            return '-'
        return user_full_name(obj.workload.teacher)

    def get_bell_schedule_display(self, obj):
        bell = obj.bell_schedule
        if bell is None:
            return '-'
        return f"{bell.lesson_number}-й урок"
