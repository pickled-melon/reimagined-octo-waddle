from django.db.models import Count, Sum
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

    class Meta:
        model = Profile
        fields = [
            'id', 'user', 'username', 'user_display', 'role_display',
        ]
        read_only_fields = ['user']

    def get_user_display(self, obj):
        return user_full_name(obj.user, obj)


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
        if not hasattr(self, '_max_daily_slots'):
            self._max_daily_slots = BellSchedule.objects.values('start_time').distinct().count() or 7
        weekly = self.get_weekly_lessons(obj)
        return round(weekly / (self._max_daily_slots * 6) * 100, 1)

    def get_daily_load(self, obj):
            by_day = {}
            for lesson in obj.lessons.all():
                by_day[lesson.week_day] = by_day.get(lesson.week_day, 0) + 1
            return {str(day): by_day.get(day, 0) for day in range(1, 7)}

    def get_teachers_count(self, obj):
        return getattr(obj, 'teachers_count', 0)

    def get_groups_count(self, obj):
        return getattr(obj, 'groups_count', 0)

    def get_subjects_count(self, obj):
        return getattr(obj, 'subjects_count', 0)



class SubjectPictureSerializer(serializers.ModelSerializer):
    user_display = serializers.SerializerMethodField()

    class Meta:
        model = SubjectPicture
        fields = ['id', 'image', 'subject', 'user', 'user_display']

    def get_user_display(self, obj):
        return user_full_name(obj.user)


class SubjectSerializer(serializers.ModelSerializer):
    pictures = SubjectPictureSerializer(many=True, read_only=True)
    user_display = serializers.SerializerMethodField()
    total_hours = serializers.SerializerMethodField()
    avg_difficulty = serializers.SerializerMethodField()
    classrooms_count = serializers.SerializerMethodField()

    class Meta:
        model = Subject
        fields = [
            'id', 'title', 'classrooms', 'classrooms_count',
            'groups',
            'pictures', 'user', 'user_display', 'total_hours', 'avg_difficulty',
        ]

    def get_user_display(self, obj):
        return user_full_name(obj.user)

    def get_total_hours(self, obj):
        return sum(w.hours_count for w in obj.workloads.all())

    def get_avg_difficulty(self, obj):
        points = [d.points for d in obj.difficulties.all()]
        return round(sum(points) / len(points), 1) if points else 0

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
        return len(obj.groups.all())

    def get_avg_students(self, obj):
        groups = obj.groups.all()
        if not groups:
            return 0
        return round(sum(g.students_count for g in groups) / len(groups))

    def get_avg_difficulty(self, obj):
        points = [d.points for d in obj.difficulties.all()]
        return round(sum(points) / len(points), 1) if points else 0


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
        if hasattr(obj, 'assigned_hours'):
            return obj.assigned_hours or 0
        total = Workload.objects.filter(
            teacher_id=obj.user_id,
            subject_id=obj.subject_id,
        ).aggregate(total=Sum('hours_count'))['total']
        return total or 0

    def get_assigned_groups(self, obj):
        if hasattr(obj, 'assigned_groups'):
            return obj.assigned_groups
        return Workload.objects.filter(
            teacher_id=obj.user_id,
            subject_id=obj.subject_id,
        ).aggregate(count=Count('study_group', distinct=True))['count']


class DifficultySerializer(serializers.ModelSerializer):
    study_year_display = serializers.CharField(source='study_year.year', read_only=True)
    subject_display = serializers.CharField(source='subject.title', read_only=True)
    user_display = serializers.SerializerMethodField()

    class Meta:
        model = Difficulty
        fields = [
            'id', 'study_year', 'subject', 'points',
            'study_year_display', 'subject_display', 'user', 'user_display',
        ]

    def get_user_display(self, obj):
        return user_full_name(obj.user)


class StudyGroupSerializer(serializers.ModelSerializer):
    name = serializers.CharField(read_only=True)
    letter = serializers.CharField(max_length=1, required=True, allow_blank=False)
    user_display = serializers.SerializerMethodField()
    total_hours = serializers.SerializerMethodField()
    study_year_display = serializers.IntegerField(source='study_year.year', read_only=True)
    max_weekly_hours = serializers.IntegerField(source='study_year.max_weekly_hours', read_only=True)
    load_percent = serializers.SerializerMethodField()

    class Meta:
        model = StudyGroup
        fields = [
            'id', 'name', 'students_count', 'letter', 'study_year', 'study_year_display',
            'enrollment_year', 'user', 'user_display', 'total_hours', 'max_weekly_hours',
            'load_percent',
        ]

    def validate(self, attrs):
        study_year = attrs.get('study_year', getattr(self.instance, 'study_year', None))
        letter = attrs.get('letter', getattr(self.instance, 'letter', None))
        if study_year and letter:
            qs = StudyGroup.objects.filter(study_year=study_year, letter=letter)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError({
                    'study_year': f'Класс {study_year.year}{letter} уже существует'
                })
        return attrs

    def get_user_display(self, obj):
        return user_full_name(obj.user)

    def get_total_hours(self, obj):
        return sum(w.hours_count for w in obj.workloads.all())

    def get_load_percent(self, obj):
        hours = self.get_total_hours(obj)   
        max_h = obj.study_year.max_weekly_hours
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
    study_group_display = serializers.CharField(source='workload.study_group.name', read_only=True)
    subject_display = serializers.CharField(source='workload.subject.title', read_only=True)

    class Meta:
        model = Lesson
        fields = [
            'id', 'week_day', 'week_day_display', 'workload', 'classroom',
            'bell_schedule', 'workload_display', 'teacher_display', 'classroom_display',
            'bell_schedule_display', 'user', 'user_display',
            'study_group_display', 'subject_display',
        ]

    def get_user_display(self, obj):
        return user_full_name(obj.user)

    def get_workload_display(self, obj):
        return f"{obj.workload.study_group.name} - {obj.workload.subject.title}"

    def get_teacher_display(self, obj):
        return user_full_name(obj.workload.teacher)

    def get_bell_schedule_display(self, obj):
        return f"{obj.bell_schedule.lesson_number}-й урок"
