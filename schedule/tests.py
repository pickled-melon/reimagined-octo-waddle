from django.test import TestCase
from rest_framework.test import APIClient
from model_bakery import baker
from model_bakery.recipe import seq
from django.contrib.auth.models import User
from schedule.models import *


class BaseTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_superuser(
            username='testadmin',
            password='testpass123'
        )
        self.client.force_authenticate(user=self.user)


class ProfileViewSetTestCase(BaseTestCase):
    def test_register_endpoint_removed(self):
        client = APIClient()
        r = client.post('/api/profile/register/', {
            'username': 'newuser',
            'password': 'newpass123',
        })
        assert r.status_code in (403, 404)
        assert not User.objects.filter(username='newuser').exists()


class ClassroomViewSetTestCase(BaseTestCase):
    def test_get_list(self):
        classroom = baker.make('schedule.Classroom', number=seq('room-'))
        r = self.client.get('/api/classrooms/')
        data = r.json()
        assert len(data['results']) == 1
        assert data['results'][0]['number'] == classroom.number
        assert data['results'][0]['capacity'] == classroom.capacity

    def test_create_classroom(self):
        r = self.client.post('/api/classrooms/', {
            'number': '999',
            'capacity': 30,
        })
        assert r.status_code == 201
        assert Classroom.objects.filter(number='999').exists()

    def test_update_classroom(self):
        classroom = baker.make('schedule.Classroom', number=seq('room-'), capacity=20)
        r = self.client.patch(f'/api/classrooms/{classroom.id}/', {
            'capacity': 35,
        })
        assert r.status_code == 200
        classroom.refresh_from_db()
        assert classroom.capacity == 35

    def test_delete_classroom(self):
        classrooms = baker.make('schedule.Classroom', 10, number=seq('room-'))
        r = self.client.get('/api/classrooms/')
        assert r.json()['count'] == 10
        id_to_delete = classrooms[3].id
        self.client.delete(f'/api/classrooms/{id_to_delete}/')
        r = self.client.get('/api/classrooms/')
        data = r.json()
        assert data['count'] == 9
        assert id_to_delete not in [i['id'] for i in data['results']]


class SubjectViewSetTestCase(BaseTestCase):
    def test_get_list(self):
        subject = baker.make('schedule.Subject', title=seq('subject-'))
        r = self.client.get('/api/subjects/')
        data = r.json()
        assert len(data['results']) == 1
        assert data['results'][0]['title'] == subject.title
        assert data['results'][0]['type'] == subject.type

    def test_create_subject(self):
        r = self.client.post('/api/subjects/', {
            'title': 'Физика',
            'type': 'classroom',
        })
        assert r.status_code == 201
        assert Subject.objects.filter(title='Физика').exists()

    def test_update_subject(self):
        subject = baker.make('schedule.Subject', title=seq('subject-'))
        r = self.client.patch(f'/api/subjects/{subject.id}/', {
            'title': 'Алгебра',
        })
        assert r.status_code == 200
        subject.refresh_from_db()
        assert subject.title == 'Алгебра'

    def test_delete_subject(self):
        subjects = baker.make('schedule.Subject', 5, title=seq('subject-'))
        r = self.client.get('/api/subjects/')
        assert r.json()['count'] == 5
        id_to_delete = subjects[2].id
        self.client.delete(f'/api/subjects/{id_to_delete}/')
        r = self.client.get('/api/subjects/')
        data = r.json()
        assert data['count'] == 4
        assert id_to_delete not in [i['id'] for i in data['results']]


class StudyYearViewSetTestCase(BaseTestCase):
    def test_get_list(self):
        year = baker.make('schedule.StudyYear', year=seq(1), max_weekly_hours=32, max_daily_hours=7)
        r = self.client.get('/api/study-years/')
        data = r.json()
        assert len(data['results']) == 1
        assert data['results'][0]['year'] == year.year
        assert data['results'][0]['max_weekly_hours'] == year.max_weekly_hours
        assert data['results'][0]['max_daily_hours'] == year.max_daily_hours

    def test_create_study_year(self):
        r = self.client.post('/api/study-years/', {
            'year': 5,
            'max_weekly_hours': 29,
            'max_daily_hours': 6,
        })
        assert r.status_code == 201
        assert StudyYear.objects.filter(year=5).exists()

    def test_update_study_year(self):
        year = baker.make('schedule.StudyYear', year=seq(1), max_weekly_hours=32, max_daily_hours=7)
        r = self.client.patch(f'/api/study-years/{year.id}/', {
            'max_weekly_hours': 35,
        })
        assert r.status_code == 200
        year.refresh_from_db()
        assert year.max_weekly_hours == 35

    def test_delete_study_year(self):
        years = baker.make('schedule.StudyYear', 5, year=seq(1), max_weekly_hours=30, max_daily_hours=6)
        r = self.client.get('/api/study-years/')
        assert r.json()['count'] == 5
        id_to_delete = years[2].id
        self.client.delete(f'/api/study-years/{id_to_delete}/')
        r = self.client.get('/api/study-years/')
        data = r.json()
        assert data['count'] == 4
        assert id_to_delete not in [i['id'] for i in data['results']]


class BellScheduleViewSetTestCase(BaseTestCase):
    def test_get_list(self):
        bell = baker.make('schedule.BellSchedule', lesson_number=seq(1), start_time='08:00', end_time='08:45')
        r = self.client.get('/api/bell-schedules/')
        data = r.json()
        assert len(data['results']) == 1
        assert data['results'][0]['lesson_number'] == bell.lesson_number

    def test_create_bell_schedule(self):
        r = self.client.post('/api/bell-schedules/', {
            'lesson_number': 2,
            'start_time': '09:00:00',
            'end_time': '09:45:00',
        })
        assert r.status_code == 201
        assert BellSchedule.objects.filter(lesson_number=2).exists()

    def test_update_bell_schedule(self):
        bell = baker.make('schedule.BellSchedule', lesson_number=seq(1), start_time='08:00', end_time='08:45')
        r = self.client.patch(f'/api/bell-schedules/{bell.id}/', {
            'start_time': '08:15:00',
        })
        assert r.status_code == 200
        bell.refresh_from_db()
        assert bell.start_time.strftime('%H:%M') == '08:15'

    def test_delete_bell_schedule(self):
        bells = baker.make('schedule.BellSchedule', 5, lesson_number=seq(1), start_time='08:00', end_time='08:45')
        r = self.client.get('/api/bell-schedules/')
        assert r.json()['count'] == 5
        id_to_delete = bells[2].id
        self.client.delete(f'/api/bell-schedules/{id_to_delete}/')
        r = self.client.get('/api/bell-schedules/')
        data = r.json()
        assert data['count'] == 4
        assert id_to_delete not in [i['id'] for i in data['results']]


class UserSubjectViewSetTestCase(BaseTestCase):
    def test_get_list(self):
        user = baker.make(User)
        subject = baker.make('schedule.Subject', title=seq('subject-'))
        us = baker.make('schedule.UserSubject', user=user, subject=subject)
        r = self.client.get('/api/user-subjects/')
        data = r.json()
        assert len(data['results']) == 1
        assert data['results'][0]['user'] == us.user_id
        assert data['results'][0]['subject'] == us.subject_id

    def test_assigned_load_uses_workload_teacher(self):
        teacher = baker.make(User)
        other_teacher = baker.make(User)
        author = baker.make(User)
        subject = baker.make('schedule.Subject', title=seq('subject-'))
        year = baker.make('schedule.StudyYear', year=seq(1), max_weekly_hours=32, max_daily_hours=7)
        group1 = baker.make('schedule.StudyGroup', study_year=year, letter='А')
        group2 = baker.make('schedule.StudyGroup', study_year=year, letter='Б')
        group3 = baker.make('schedule.StudyGroup', study_year=year, letter='В')
        baker.make('schedule.UserSubject', user=teacher, subject=subject)
        baker.make('schedule.Workload', teacher=teacher, subject=subject, study_group=group1, hours_count=4, user=author)
        baker.make('schedule.Workload', teacher=teacher, subject=subject, study_group=group2, hours_count=6, user=author)
        baker.make('schedule.Workload', teacher=other_teacher, subject=subject, study_group=group3, hours_count=8, user=teacher)
        r = self.client.get('/api/user-subjects/')
        data = r.json()
        assert data['results'][0]['assigned_hours'] == 10
        assert data['results'][0]['assigned_groups'] == 2

    def test_create_user_subject(self):
        user = baker.make(User)
        subject = baker.make('schedule.Subject', title=seq('subject-'))
        r = self.client.post('/api/user-subjects/', {
            'user': user.id,
            'subject': subject.id,
        })
        assert r.status_code == 201
        assert UserSubject.objects.count() == 1

    def test_update_user_subject(self):
        user1 = baker.make(User)
        user2 = baker.make(User)
        subject = baker.make('schedule.Subject', title=seq('subject-'))
        us = baker.make('schedule.UserSubject', user=user1, subject=subject)
        r = self.client.patch(f'/api/user-subjects/{us.id}/', {
            'user': user2.id,
        })
        assert r.status_code == 200
        us.refresh_from_db()
        assert us.user == user2

    def test_delete_user_subject(self):
        subject = baker.make('schedule.Subject', title=seq('subject-'))
        users = baker.make(User, 5, username=seq('user-'))
        items = [
            baker.make('schedule.UserSubject', user=u, subject=subject)
            for u in users
        ]
        r = self.client.get('/api/user-subjects/')
        assert r.json()['count'] == 5
        id_to_delete = items[2].id
        self.client.delete(f'/api/user-subjects/{id_to_delete}/')
        r = self.client.get('/api/user-subjects/')
        data = r.json()
        assert data['count'] == 4
        assert id_to_delete not in [i['id'] for i in data['results']]


class DifficultyViewSetTestCase(BaseTestCase):
    def test_get_list(self):
        year = baker.make('schedule.StudyYear', year=seq(1), max_weekly_hours=32, max_daily_hours=7)
        subject = baker.make('schedule.Subject', title=seq('subject-'))
        d = baker.make('schedule.Difficulty', study_year=year, subject=subject, points=8)
        r = self.client.get('/api/difficulties/')
        data = r.json()
        assert len(data['results']) == 1
        assert data['results'][0]['study_year'] == d.study_year_id
        assert data['results'][0]['subject'] == d.subject_id
        assert data['results'][0]['points'] == 8

    def test_create_difficulty(self):
        year = baker.make('schedule.StudyYear', year=seq(1), max_weekly_hours=32, max_daily_hours=7)
        subject = baker.make('schedule.Subject', title=seq('subject-'))
        r = self.client.post('/api/difficulties/', {
            'study_year': year.id,
            'subject': subject.id,
            'points': 10,
        })
        assert r.status_code == 201
        assert Difficulty.objects.count() == 1

    def test_update_difficulty(self):
        year = baker.make('schedule.StudyYear', year=seq(1), max_weekly_hours=32, max_daily_hours=7)
        subject = baker.make('schedule.Subject', title=seq('subject-'))
        d = baker.make('schedule.Difficulty', study_year=year, subject=subject, points=8)
        r = self.client.patch(f'/api/difficulties/{d.id}/', {
            'points': 12,
        })
        assert r.status_code == 200
        d.refresh_from_db()
        assert d.points == 12

    def test_delete_difficulty(self):
        year = baker.make('schedule.StudyYear', year=seq(1), max_weekly_hours=32, max_daily_hours=7)
        subjects = baker.make('schedule.Subject', 5, title=seq('subject-'))
        difficulties = [
            baker.make('schedule.Difficulty', study_year=year, subject=s, points=i + 1)
            for i, s in enumerate(subjects)
        ]
        r = self.client.get('/api/difficulties/')
        assert r.json()['count'] == 5
        id_to_delete = difficulties[2].id
        self.client.delete(f'/api/difficulties/{id_to_delete}/')
        r = self.client.get('/api/difficulties/')
        data = r.json()
        assert data['count'] == 4
        assert id_to_delete not in [i['id'] for i in data['results']]


class StudyGroupViewSetTestCase(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.year = baker.make('schedule.StudyYear', year=7, max_weekly_hours=32, max_daily_hours=7)

    def test_get_list(self):
        group = baker.make('schedule.StudyGroup', study_year=self.year, letter='А')
        r = self.client.get('/api/study-groups/')
        data = r.json()
        assert len(data['results']) == 1
        assert data['results'][0]['name'] == '7А'
        assert data['results'][0]['students_count'] == group.students_count
        assert data['results'][0]['study_year'] == self.year.id

    def test_create_study_group(self):
        r = self.client.post('/api/study-groups/', {
            'students_count': 28,
            'letter': 'Б',
            'study_year': self.year.id,
        })
        assert r.status_code == 201
        assert StudyGroup.objects.filter(name='7Б').exists()

    def test_create_study_group_without_letter(self):
        r = self.client.post('/api/study-groups/', {
            'students_count': 28,
            'study_year': self.year.id,
        })
        assert r.status_code == 400

    def test_update_study_group(self):
        group = baker.make('schedule.StudyGroup', study_year=self.year, letter='А')
        r = self.client.patch(f'/api/study-groups/{group.id}/', {
            'students_count': 30,
        })
        assert r.status_code == 200
        group.refresh_from_db()
        assert group.students_count == 30

    def test_delete_study_group(self):
        letters = ['А', 'Б', 'В', 'Г', 'Д']
        groups = [
            baker.make('schedule.StudyGroup', study_year=self.year, letter=letter)
            for letter in letters
        ]
        r = self.client.get('/api/study-groups/')
        assert r.json()['count'] == 5
        id_to_delete = groups[2].id
        self.client.delete(f'/api/study-groups/{id_to_delete}/')
        r = self.client.get('/api/study-groups/')
        data = r.json()
        assert data['count'] == 4
        assert id_to_delete not in [i['id'] for i in data['results']]


class WorkloadViewSetTestCase(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.year = baker.make('schedule.StudyYear', year=7, max_weekly_hours=32, max_daily_hours=7)
        self.group = baker.make('schedule.StudyGroup', study_year=self.year, letter='А')
        self.subject = baker.make('schedule.Subject', title=seq('wl-subject-'))
        self.teacher = baker.make(User)

    def test_get_list(self):
        w = baker.make('schedule.Workload', study_group=self.group, teacher=self.teacher, subject=self.subject, hours_count=5)
        r = self.client.get('/api/workloads/')
        data = r.json()
        assert len(data['results']) == 1
        assert data['results'][0]['hours_count'] == 5
        assert data['results'][0]['study_group'] == self.group.id
        assert data['results'][0]['teacher'] == self.teacher.id
        assert data['results'][0]['subject'] == self.subject.id

    def test_create_workload(self):
        r = self.client.post('/api/workloads/', {
            'hours_count': 5,
            'study_group': self.group.id,
            'teacher': self.teacher.id,
            'subject': self.subject.id,
        })
        assert r.status_code == 201
        assert Workload.objects.count() == 1

    def test_update_workload(self):
        w = baker.make('schedule.Workload', study_group=self.group, teacher=self.teacher, subject=self.subject, hours_count=5)
        r = self.client.patch(f'/api/workloads/{w.id}/', {
            'hours_count': 6,
        })
        assert r.status_code == 200
        w.refresh_from_db()
        assert w.hours_count == 6

    def test_delete_workload(self):
        subjects = baker.make('schedule.Subject', 5, title=seq('wl-del-subject-'))
        workloads = [
            baker.make('schedule.Workload', study_group=self.group, teacher=self.teacher, subject=s)
            for s in subjects
        ]
        r = self.client.get('/api/workloads/')
        assert r.json()['count'] == 5
        id_to_delete = workloads[2].id
        self.client.delete(f'/api/workloads/{id_to_delete}/')
        r = self.client.get('/api/workloads/')
        data = r.json()
        assert data['count'] == 4
        assert id_to_delete not in [i['id'] for i in data['results']]


class LessonViewSetTestCase(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.year = baker.make('schedule.StudyYear', year=7, max_weekly_hours=32, max_daily_hours=7)
        self.group = baker.make('schedule.StudyGroup', study_year=self.year, letter='А')
        self.subject = baker.make('schedule.Subject', title=seq('lesson-subject-'))
        self.teacher = baker.make(User)
        self.workload = baker.make('schedule.Workload', study_group=self.group, teacher=self.teacher, subject=self.subject)
        self.classroom = baker.make('schedule.Classroom', number=seq('room-'))
        self.bell = baker.make('schedule.BellSchedule', lesson_number=1, start_time='08:00', end_time='08:45')

    def test_get_list(self):
        baker.make('schedule.Lesson', workload=self.workload, classroom=self.classroom, bell_schedule=self.bell, week_day=1)
        r = self.client.get('/api/lessons/')
        data = r.json()
        assert len(data['results']) == 1
        assert data['results'][0]['week_day'] == 1
        assert 'is_test' not in data['results'][0]
        assert data['results'][0]['workload'] == self.workload.id
        assert data['results'][0]['classroom'] == self.classroom.id
        assert data['results'][0]['bell_schedule'] == self.bell.id

    def test_create_lesson(self):
        r = self.client.post('/api/lessons/', {
            'week_day': 2,
            'workload': self.workload.id,
            'classroom': self.classroom.id,
            'bell_schedule': self.bell.id,
        })
        assert r.status_code == 201
        assert Lesson.objects.count() == 1
        lesson = Lesson.objects.first()
        assert lesson.week_day == 2

    def test_update_lesson(self):
        lesson = baker.make('schedule.Lesson', workload=self.workload, classroom=self.classroom, bell_schedule=self.bell, week_day=1)
        r = self.client.patch(f'/api/lessons/{lesson.id}/', {
            'week_day': 2,
        })
        assert r.status_code == 200
        lesson.refresh_from_db()
        assert lesson.week_day == 2

    def test_delete_lesson(self):
        bells = baker.make('schedule.BellSchedule', 5, lesson_number=seq(2), start_time='08:00', end_time='08:45')
        lessons = [
            baker.make('schedule.Lesson', workload=self.workload, classroom=self.classroom, bell_schedule=b, week_day=1)
            for b in bells
        ]
        r = self.client.get('/api/lessons/')
        assert r.json()['count'] == 5
        id_to_delete = lessons[2].id
        self.client.delete(f'/api/lessons/{id_to_delete}/')
        r = self.client.get('/api/lessons/')
        data = r.json()
        assert data['count'] == 4
        assert id_to_delete not in [i['id'] for i in data['results']]