from datetime import date, datetime


def user_full_name(user, profile=None):
    if user is None:
        return '-'
    if profile is None:
        profile = getattr(user, 'profile', None)
    patronymic = profile.patronymic_name if profile else ''
    parts = [user.last_name, user.first_name, patronymic]
    full = ' '.join(p for p in parts if p).strip()
    return full or user.username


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


def minutes_between(start_time, end_time):
    start = datetime.combine(date.today(), start_time)
    end = datetime.combine(date.today(), end_time)
    return (end - start).total_seconds() / 60
