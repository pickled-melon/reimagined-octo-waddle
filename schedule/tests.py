import time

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

    def create_user_with_role(self, role, username):
        user = User.objects.create(username=username)
        user.profile.role = role
        user.profile.save()
        return user

    def activate_totp(self):
        session = self.client.session
        session['totp_activated'] = True
        session['totp_timeout'] = int(time.time()) + 600
        session.save()


class ProfileViewSetTestCase(BaseTestCase):
    def test_register_endpoint_removed(self):
        client = APIClient()
        r = client.post('/api/profile/register/', {
            'username': 'newuser',
            'password': 'newpass123',
        })
        assert r.status_code in (403, 404)
        assert not User.objects.filter(username='newuser').exists()

    def test_profile_update_not_allowed(self):
        user = User.objects.create(
            username='profile-user',
            first_name='Старое',
            last_name='Старая',
        )
        profile = user.profile
        r = self.client.patch(f'/api/profile/{profile.id}/', {
            'first_name': 'Иван',
            'last_name': 'Петров',
            'patronymic_name': 'Сергеевич',
            'role': Profile.Role.METHODIST,
        }, format='json')
        assert r.status_code == 405
        user.refresh_from_db()
        profile.refresh_from_db()
        assert user.first_name == 'Старое'
        assert user.last_name == 'Старая'
        assert profile.patronymic_name == ''
        assert profile.role == Profile.Role.UNDEFINED

    def test_all_users_returns_display_name(self):
        user = User.objects.create(
            username='filter-user',
            first_name='Иван',
            last_name='Петров',
        )
        user.profile.patronymic_name = 'Сергеевич'
        user.profile.save()

        r = self.client.get('/api/profile/all/')
        assert r.status_code == 200
        items = {item['id']: item for item in r.json()}
        assert items[user.id]['display_name'] == 'Петров И.С.'
        assert items[self.user.id]['display_name'] == 'testadmin'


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
        classroom = Classroom.objects.get(number='999')
        assert classroom.user == self.user

    def test_list_load_fields(self):
        classroom = baker.make('schedule.Classroom', number='101')
        year = baker.make('schedule.StudyYear', year=5, max_weekly_hours=32, max_daily_hours=7)
        group = baker.make('schedule.StudyGroup', study_year=year, letter='А')
        subject = baker.make('schedule.Subject', title='Математика')
        teacher = baker.make(User)
        workload = baker.make('schedule.Workload', study_group=group, teacher=teacher, subject=subject)
        bell = baker.make('schedule.BellSchedule', lesson_number=1, start_time='08:00', end_time='08:45')
        baker.make('schedule.Lesson', workload=workload, classroom=classroom, bell_schedule=bell, week_day=1)
        baker.make('schedule.Lesson', workload=workload, classroom=classroom, bell_schedule=bell, week_day=2)

        r = self.client.get('/api/classrooms/')
        item = r.json()['results'][0]
        assert item['weekly_lessons'] == 2
        assert item['teachers_count'] == 1
        assert item['groups_count'] == 1
        assert item['subjects_count'] == 1
        assert item['utilization_percent'] == 33.3
        assert item['daily_load'] == {'1': 1, '2': 1, '3': 0, '4': 0, '5': 0, '6': 0}

    def test_stats_rounds_average(self):
        for number, capacity in [('stats-room-1', 25), ('stats-room-2', 30), ('stats-room-3', 31)]:
            baker.make('schedule.Classroom', number=number, capacity=capacity)
        r = self.client.get('/api/classrooms/stats/')
        assert r.status_code == 200
        data = r.json()
        assert data['count'] == 3
        assert data['avg'] == 28.7

    def test_stats_without_classrooms_keeps_null_average(self):
        r = self.client.get('/api/classrooms/stats/')
        assert r.status_code == 200
        assert r.json()['avg'] is None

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

    def test_create_subject(self):
        r = self.client.post('/api/subjects/', {
            'title': 'Физика',
        })
        assert r.status_code == 201
        subject = Subject.objects.get(title='Физика')
        assert subject.user == self.user

    def test_list_computed_fields(self):
        subject = baker.make('schedule.Subject', title='Химия')
        classroom1 = baker.make('schedule.Classroom', number='chem-room-1')
        classroom2 = baker.make('schedule.Classroom', number='chem-room-2')
        subject.classrooms.set([classroom1, classroom2])
        year1 = baker.make('schedule.StudyYear', year=8, max_weekly_hours=32, max_daily_hours=7)
        year2 = baker.make('schedule.StudyYear', year=9, max_weekly_hours=32, max_daily_hours=7)
        group = baker.make('schedule.StudyGroup', study_year=year1, letter='А')
        teacher = baker.make(User)
        baker.make('schedule.Workload', study_group=group, teacher=teacher, subject=subject, hours_count=10)
        baker.make('schedule.Difficulty', study_year=year1, subject=subject, points=8)
        baker.make('schedule.Difficulty', study_year=year2, subject=subject, points=5)

        r = self.client.get('/api/subjects/')
        items = {item['id']: item for item in r.json()['results']}
        assert items[subject.id]['total_hours'] == 10
        assert items[subject.id]['avg_difficulty'] == 6.5
        assert items[subject.id]['classrooms_count'] == 2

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
        year = StudyYear.objects.get(year=5)
        assert year.user == self.user

    def test_list_computed_fields(self):
        year = baker.make('schedule.StudyYear', year=6, max_weekly_hours=32, max_daily_hours=7)
        baker.make('schedule.StudyGroup', study_year=year, letter='А', students_count=20)
        baker.make('schedule.StudyGroup', study_year=year, letter='Б', students_count=30)
        subject1 = baker.make('schedule.Subject', title='year-subject-1')
        subject2 = baker.make('schedule.Subject', title='year-subject-2')
        baker.make('schedule.Difficulty', study_year=year, subject=subject1, points=8)
        baker.make('schedule.Difficulty', study_year=year, subject=subject2, points=9)

        r = self.client.get('/api/study-years/')
        item = r.json()['results'][0]
        assert item['groups_count'] == 2
        assert item['avg_students'] == 25
        assert item['avg_difficulty'] == 8.5

    def test_stats_rounds_averages(self):
        baker.make('schedule.StudyYear', year=20, max_weekly_hours=20, max_daily_hours=6)
        baker.make('schedule.StudyYear', year=21, max_weekly_hours=25, max_daily_hours=7)
        r = self.client.get('/api/study-years/stats/')
        assert r.status_code == 200
        data = r.json()
        assert data['avg_weekly'] == 22.5
        assert data['avg_daily'] == 6.5

    def test_delete_study_year_with_groups_returns_error(self):
        year = baker.make('schedule.StudyYear', year=7, max_weekly_hours=32, max_daily_hours=7)
        baker.make('schedule.StudyGroup', study_year=year, letter='А')
        r = self.client.delete(f'/api/study-years/{year.id}/')
        assert r.status_code == 400
        assert 'Нельзя удалить' in str(r.json())
        assert StudyYear.objects.filter(id=year.id).exists()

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
        assert data['results'][0]['duration_minutes'] == 45
        assert data['results'][0]['lessons_count'] == 0

    def test_create_bell_schedule(self):
        r = self.client.post('/api/bell-schedules/', {
            'lesson_number': 2,
            'start_time': '09:00:00',
            'end_time': '09:45:00',
        })
        assert r.status_code == 201
        bell = BellSchedule.objects.get(lesson_number=2)
        assert bell.user == self.user

    def test_stats(self):
        bell = baker.make('schedule.BellSchedule', lesson_number=1, start_time='08:00', end_time='08:45')
        baker.make('schedule.BellSchedule', lesson_number=2, start_time='08:00', end_time='08:45')
        year = baker.make('schedule.StudyYear', year=seq(1), max_weekly_hours=32, max_daily_hours=7)
        group = baker.make('schedule.StudyGroup', study_year=year, letter='А')
        subject = baker.make('schedule.Subject', title=seq('bell-subject-'))
        teacher = baker.make(User)
        workload = baker.make('schedule.Workload', study_group=group, teacher=teacher, subject=subject)
        classroom = baker.make('schedule.Classroom', number=seq('bell-room-'))
        baker.make('schedule.Lesson', workload=workload, classroom=classroom, bell_schedule=bell, week_day=1)
        baker.make('schedule.Lesson', workload=workload, classroom=classroom, bell_schedule=bell, week_day=2)

        r = self.client.get('/api/bell-schedules/stats/')
        assert r.status_code == 200
        data = r.json()
        assert data['count'] == 2
        assert data['avg_duration'] == 45.0
        assert data['total_lessons'] == 2
        assert data['avg_lessons_per_slot'] == 2.0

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
        item = UserSubject.objects.get()
        assert item.creator == self.user

    def test_stats(self):
        subject1 = baker.make('schedule.Subject', title='stats-subject-1')
        subject2 = baker.make('schedule.Subject', title='stats-subject-2')
        user1 = baker.make(User)
        user2 = baker.make(User)
        baker.make('schedule.UserSubject', user=user1, subject=subject1)
        baker.make('schedule.UserSubject', user=user1, subject=subject2)
        baker.make('schedule.UserSubject', user=user2, subject=subject1)

        r = self.client.get('/api/user-subjects/stats/')
        assert r.status_code == 200
        data = r.json()
        assert data['count'] == 3
        assert data['teachers_count'] == 2
        assert data['subjects_count'] == 2
        assert data['avg_subjects'] == 1.5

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
        difficulty = Difficulty.objects.get()
        assert difficulty.user == self.user

    def test_stats_rounds_average(self):
        year = baker.make('schedule.StudyYear', year=seq(1), max_weekly_hours=32, max_daily_hours=7)
        for index, points in enumerate([5, 8, 9], start=1):
            subject = baker.make('schedule.Subject', title=f'diff-stats-{index}')
            baker.make('schedule.Difficulty', study_year=year, subject=subject, points=points)
        r = self.client.get('/api/difficulties/stats/')
        assert r.status_code == 200
        data = r.json()
        assert data['avg'] == 7.3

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
        assert data['results'][0]['study_year_display'] == self.year.year

    def test_create_study_group(self):
        r = self.client.post('/api/study-groups/', {
            'students_count': 28,
            'letter': 'Б',
            'study_year': self.year.id,
        })
        assert r.status_code == 201
        group = StudyGroup.objects.get(name='7Б')
        assert group.user == self.user

    def test_list_computed_fields(self):
        group = baker.make('schedule.StudyGroup', study_year=self.year, letter='А')
        subject = baker.make('schedule.Subject', title=seq('group-subject-'))
        teacher = baker.make(User)
        baker.make('schedule.Workload', study_group=group, teacher=teacher, subject=subject, hours_count=5)

        r = self.client.get('/api/study-groups/')
        item = r.json()['results'][0]
        assert item['total_hours'] == 5
        assert item['max_weekly_hours'] == 32
        assert item['load_percent'] == 15.6

    def test_stats_rounds_average(self):
        for letter, students_count in [('А', 20), ('Б', 25), ('В', 26)]:
            baker.make(
                'schedule.StudyGroup',
                study_year=self.year,
                letter=letter,
                students_count=students_count,
            )
        r = self.client.get('/api/study-groups/stats/')
        assert r.status_code == 200
        data = r.json()
        assert data['total_students'] == 71
        assert data['avg_students'] == 23.7

    def test_create_study_group_without_letter(self):
        r = self.client.post('/api/study-groups/', {
            'students_count': 28,
            'study_year': self.year.id,
        })
        assert r.status_code == 400

    def test_create_study_group_conflict(self):
        baker.make('schedule.StudyGroup', study_year=self.year, letter='А')
        r = self.client.post('/api/study-groups/', {
            'students_count': 28,
            'letter': 'А',
            'study_year': self.year.id,
        })
        assert r.status_code == 400
        assert 'уже существует' in r.json()['study_year'][0]
        assert StudyGroup.objects.count() == 1

    def test_update_study_group(self):
        group = baker.make('schedule.StudyGroup', study_year=self.year, letter='А')
        r = self.client.patch(f'/api/study-groups/{group.id}/', {
            'students_count': 30,
        })
        assert r.status_code == 200
        group.refresh_from_db()
        assert group.students_count == 30

    def test_update_study_group_year(self):
        group = baker.make('schedule.StudyGroup', study_year=self.year, letter='А')
        other_year = baker.make('schedule.StudyYear', year=8, max_weekly_hours=36, max_daily_hours=8)
        r = self.client.patch(f'/api/study-groups/{group.id}/', {
            'study_year': other_year.id,
        })
        assert r.status_code == 200
        group.refresh_from_db()
        assert group.study_year == other_year
        assert group.name == '8А'
        assert r.json()['study_year_display'] == 8

    def test_update_study_group_year_conflict(self):
        group = baker.make('schedule.StudyGroup', study_year=self.year, letter='А')
        other_year = baker.make('schedule.StudyYear', year=8, max_weekly_hours=36, max_daily_hours=8)
        baker.make('schedule.StudyGroup', study_year=other_year, letter='А')
        r = self.client.patch(f'/api/study-groups/{group.id}/', {
            'study_year': other_year.id,
        })
        assert r.status_code == 400
        assert 'уже существует' in r.json()['study_year'][0]
        group.refresh_from_db()
        assert group.study_year == self.year
        assert group.name == '7А'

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
        workload = Workload.objects.get()
        assert workload.user == self.user

    def test_list_progress_fields_and_filters(self):
        workload = baker.make(
            'schedule.Workload', study_group=self.group, teacher=self.teacher,
            subject=self.subject, hours_count=5,
        )
        other_subject = baker.make('schedule.Subject', title=seq('wl-other-subject-'))
        other_teacher = baker.make(User)
        other_workload = baker.make(
            'schedule.Workload', study_group=self.group, teacher=other_teacher,
            subject=other_subject, hours_count=8,
        )
        classroom = baker.make('schedule.Classroom', number='201')
        bell = baker.make('schedule.BellSchedule', lesson_number=1, start_time='08:00', end_time='08:45')
        baker.make('schedule.Lesson', workload=workload, classroom=classroom, bell_schedule=bell, week_day=1)
        baker.make('schedule.Lesson', workload=workload, classroom=classroom, bell_schedule=bell, week_day=2)

        r = self.client.get('/api/workloads/')
        items = {item['id']: item for item in r.json()['results']}
        assert items[workload.id]['distributed_lessons'] == 2
        assert items[workload.id]['unassigned_hours'] == 3
        assert items[workload.id]['progress_percent'] == 40.0

        r = self.client.get('/api/workloads/', {'subject': other_subject.id})
        data = r.json()
        assert data['count'] == 1
        assert data['results'][0]['id'] == other_workload.id

    def test_stats(self):
        workload = baker.make(
            'schedule.Workload', study_group=self.group, teacher=self.teacher,
            subject=self.subject, hours_count=5,
        )
        classroom = baker.make('schedule.Classroom', number='202')
        bell = baker.make('schedule.BellSchedule', lesson_number=1, start_time='08:00', end_time='08:45')
        baker.make('schedule.Lesson', workload=workload, classroom=classroom, bell_schedule=bell, week_day=1)
        baker.make('schedule.Lesson', workload=workload, classroom=classroom, bell_schedule=bell, week_day=2)

        r = self.client.get('/api/workloads/stats/')
        assert r.status_code == 200
        data = r.json()
        assert data['count'] == 1
        assert data['planned'] == 5
        assert data['distributed'] == 2
        assert data['unassigned'] == 3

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
        lesson = Lesson.objects.get()
        assert lesson.user == self.user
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

    def test_stats_returns_count(self):
        classroom2 = baker.make('schedule.Classroom', number='lesson-room-2')
        baker.make(
            'schedule.Lesson', workload=self.workload, classroom=self.classroom,
            bell_schedule=self.bell, week_day=1,
        )
        baker.make(
            'schedule.Lesson', workload=self.workload, classroom=classroom2,
            bell_schedule=self.bell, week_day=1,
        )

        r = self.client.get('/api/lessons/stats/')
        assert r.status_code == 200
        assert r.json() == {'count': 2}


class AccessControlTestCase(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.methodist = self.create_user_with_role(Profile.Role.METHODIST, 'methodist')
        self.teacher = self.create_user_with_role(Profile.Role.TEACHER, 'teacher')
        self.other_teacher = self.create_user_with_role(Profile.Role.TEACHER, 'other-teacher')
        self.undefined_user = self.create_user_with_role(Profile.Role.UNDEFINED, 'undefined-user')

    def test_read_permissions_and_author_filter(self):
        classroom = baker.make('schedule.Classroom', number='101', user=self.teacher)
        classroom2 = baker.make('schedule.Classroom', number='102', user=self.other_teacher)
        year = baker.make('schedule.StudyYear', year=5, max_weekly_hours=32, max_daily_hours=7)
        group = baker.make('schedule.StudyGroup', study_year=year, letter='А')
        subject = baker.make('schedule.Subject', title='Физика')
        workload = baker.make(
            'schedule.Workload', user=self.teacher, teacher=self.teacher,
            study_group=group, subject=subject, hours_count=5,
        )
        other_workload = baker.make(
            'schedule.Workload', user=self.other_teacher, teacher=self.other_teacher,
            study_group=group, subject=subject, hours_count=3,
        )
        bell = baker.make('schedule.BellSchedule', lesson_number=1, start_time='08:00', end_time='08:45')
        lesson = baker.make(
            'schedule.Lesson', user=self.teacher, workload=workload,
            classroom=classroom, bell_schedule=bell, week_day=1,
        )
        baker.make(
            'schedule.Lesson', user=self.other_teacher, workload=other_workload,
            classroom=classroom2, bell_schedule=bell, week_day=1,
        )
        user_subject = baker.make(
            'schedule.UserSubject', creator=self.teacher, user=self.teacher, subject=subject,
        )
        baker.make(
            'schedule.UserSubject', creator=self.other_teacher, user=self.other_teacher, subject=subject,
        )

        self.client.force_authenticate(user=self.undefined_user)
        assert self.client.get('/api/classrooms/').status_code == 403
        assert self.client.get('/api/workloads/').status_code == 403

        self.client.force_authenticate(user=None)
        assert self.client.get('/api/classrooms/').status_code in (401, 403)

        self.client.force_authenticate(user=self.teacher)
        r = self.client.get('/api/classrooms/')
        assert r.status_code == 200
        assert r.json()['count'] == 2

        r = self.client.get('/api/workloads/')
        assert r.json()['count'] == 1
        assert r.json()['results'][0]['id'] == workload.id

        r = self.client.get('/api/workloads/', {'user': self.other_teacher.id})
        assert r.json()['count'] == 1
        assert r.json()['results'][0]['id'] == workload.id

        r = self.client.get('/api/lessons/')
        assert r.json()['count'] == 1
        assert r.json()['results'][0]['id'] == lesson.id

        r = self.client.get('/api/user-subjects/')
        assert r.json()['count'] == 2

        self.client.force_authenticate(user=self.methodist)
        r = self.client.get('/api/workloads/')
        assert r.json()['count'] == 2

        r = self.client.get('/api/workloads/', {'user': self.teacher.id})
        assert r.json()['count'] == 1
        assert r.json()['results'][0]['id'] == workload.id

        r = self.client.get('/api/classrooms/', {'user': self.teacher.id})
        assert r.json()['count'] == 1
        assert r.json()['results'][0]['id'] == classroom.id

        r = self.client.get('/api/user-subjects/', {'user': self.teacher.id})
        assert r.json()['count'] == 1
        assert r.json()['results'][0]['id'] == user_subject.id

        r = self.client.get('/api/lessons/', {'teacher': self.other_teacher.id})
        assert r.json()['count'] == 1

    def test_write_permissions_and_totp(self):
        self.client.force_authenticate(user=self.methodist)
        r = self.client.post('/api/classrooms/', {'number': '301', 'capacity': 25})
        assert r.status_code == 403

        self.activate_totp()
        r = self.client.post('/api/classrooms/', {'number': '301', 'capacity': 25})
        assert r.status_code == 201
        classroom = Classroom.objects.get(number='301')
        assert classroom.user == self.methodist

        self.client.force_authenticate(user=self.teacher)
        self.activate_totp()
        r = self.client.post('/api/classrooms/', {'number': '302', 'capacity': 25})
        assert r.status_code == 403

    def test_export_permissions(self):
        self.client.force_authenticate(user=self.teacher)
        assert self.client.get('/api/workloads/export/').status_code == 403
        assert self.client.get('/api/lessons/export/').status_code == 403

        self.client.force_authenticate(user=self.methodist)
        r = self.client.get('/api/workloads/export/')
        assert r.status_code == 200
        assert 'spreadsheetml' in r['Content-Type']
        r = self.client.get('/api/lessons/export/')
        assert r.status_code == 200
        assert 'spreadsheetml' in r['Content-Type']

    def test_stats_endpoints(self):
        self.client.force_authenticate(user=self.user)
        routes = [
            'profile', 'classrooms', 'subjects', 'subject-pictures',
            'study-years', 'bell-schedules', 'user-subjects',
            'difficulties', 'study-groups', 'workloads', 'lessons',
        ]
        for route in routes:
            r = self.client.get(f'/api/{route}/stats/')
            assert r.status_code == 200, route
            assert isinstance(r.json(), dict), route