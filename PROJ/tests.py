from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from django.contrib import admin
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import Event


def make_event(**kwargs):
    defaults = {
        'title': 'Тестовое мероприятие',
        'event_date': timezone.now() + timedelta(days=1),
        'location': 'Ауд. 101',
        'description': 'Описание',
        'is_published': True,
    }
    defaults.update(kwargs)
    return Event.objects.create(**defaults)


class EventModelTests(TestCase):
    def test_str_uses_local_date(self):
        # 22:30 UTC on 31.12 is already 01:30 on 01.01 in Moscow (UTC+3).
        event = make_event(
            title='Новогодний семинар',
            event_date=datetime(2026, 12, 31, 22, 30, tzinfo=ZoneInfo('UTC')),
        )
        self.assertEqual(str(event), 'Новогодний семинар (01.01.2027)')

    def test_default_is_published(self):
        event = Event.objects.create(
            title='Без флага',
            event_date=timezone.now(),
            location='Ауд. 101',
            description='Описание',
        )
        self.assertTrue(event.is_published)

    def test_default_ordering_is_by_event_date_ascending(self):
        later = make_event(title='Позже', event_date=timezone.now() + timedelta(days=5))
        sooner = make_event(title='Раньше', event_date=timezone.now() + timedelta(days=1))
        self.assertEqual(list(Event.objects.all()), [sooner, later])

    def test_verbose_names(self):
        self.assertEqual(Event._meta.verbose_name, 'Мероприятие')
        self.assertEqual(Event._meta.verbose_name_plural, 'Мероприятия')


@override_settings(STORAGES={
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
})
class EventListTests(TestCase):
    url = reverse('event_list')

    def test_url_resolves_to_root(self):
        self.assertEqual(self.url, '/')

    def test_upcoming_shows_published_future_events(self):
        event = make_event(title='Будущее мероприятие', event_date=timezone.now() + timedelta(days=1))
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'PROJ/event_list.html')
        self.assertContains(response, 'Будущее мероприятие')
        self.assertEqual(list(response.context['upcoming']), [event])

    def test_upcoming_ordered_soonest_first(self):
        later = make_event(title='Позже', event_date=timezone.now() + timedelta(days=5))
        sooner = make_event(title='Раньше', event_date=timezone.now() + timedelta(days=1))
        response = self.client.get(self.url)
        self.assertEqual(list(response.context['upcoming']), [sooner, later])

    def test_past_shows_published_past_events(self):
        event = make_event(title='Прошедшее мероприятие', event_date=timezone.now() - timedelta(days=1))
        response = self.client.get(self.url)
        self.assertContains(response, 'Прошедшее мероприятие')
        self.assertEqual(list(response.context['past']), [event])

    def test_past_ordered_most_recent_first(self):
        older = make_event(title='Старое', event_date=timezone.now() - timedelta(days=5))
        recent = make_event(title='Недавнее', event_date=timezone.now() - timedelta(days=1))
        response = self.client.get(self.url)
        self.assertEqual(list(response.context['past']), [recent, older])

    def test_past_limited_to_ten(self):
        for days in range(1, 13):
            make_event(event_date=timezone.now() - timedelta(days=days))
        response = self.client.get(self.url)
        self.assertEqual(len(response.context['past']), 10)

    def test_unpublished_events_hidden(self):
        make_event(title='Скрытое будущее', event_date=timezone.now() + timedelta(days=1), is_published=False)
        make_event(title='Скрытое прошлое', event_date=timezone.now() - timedelta(days=1), is_published=False)
        response = self.client.get(self.url)
        self.assertEqual(list(response.context['upcoming']), [])
        self.assertEqual(list(response.context['past']), [])
        self.assertNotContains(response, 'Скрытое будущее')
        self.assertNotContains(response, 'Скрытое прошлое')

    def test_empty_state_message(self):
        response = self.client.get(self.url)
        self.assertContains(response, 'Запланированных мероприятий пока нет.')
        self.assertNotContains(response, 'Прошедшие мероприятия')

    def test_public_page_has_no_login_or_registration_link(self):
        response = self.client.get(self.url)
        self.assertNotContains(response, '/admin/')
        self.assertNotContains(response, 'Вход для преподавателей')
        self.assertNotContains(response, 'Регистрация')

    def test_upcoming_event_with_photo_shows_image(self):
        make_event(title='С фото', image='events/photo.jpg')
        response = self.client.get(self.url)
        self.assertContains(response, 'src="/media/events/photo.jpg"')
        self.assertContains(response, 'class="photo"')

    def test_past_event_with_photo_shows_image(self):
        make_event(
            title='Прошлое с фото',
            event_date=timezone.now() - timedelta(days=1),
            image='events/past.jpg',
        )
        response = self.client.get(self.url)
        self.assertContains(response, 'src="/media/events/past.jpg"')

    def test_event_without_photo_renders_no_image(self):
        make_event(title='Без фото')
        response = self.client.get(self.url)
        self.assertNotContains(response, 'class="photo"')

    def test_header_has_logo_and_university_brand(self):
        response = self.client.get(self.url)
        self.assertContains(response, 'PROJ/logo.png')
        self.assertContains(response, 'УО «БГЭУ»')

    def test_event_date_formatted_in_moscow_time(self):
        make_event(
            title='Ночное мероприятие',
            event_date=datetime(2026, 12, 31, 22, 30, tzinfo=ZoneInfo('UTC')),
        )
        response = self.client.get(self.url)
        self.assertContains(response, '01.01.2027 в 01:30')


class SeedExamplesCommandTests(TestCase):
    def test_creates_two_upcoming_events_when_empty(self):
        from django.core.management import call_command
        call_command('seed_examples')
        self.assertEqual(Event.objects.count(), 2)
        for event in Event.objects.all():
            self.assertTrue(event.is_published)
            self.assertGreater(event.event_date, timezone.now())

    def test_does_nothing_when_events_exist(self):
        from django.core.management import call_command
        existing = make_event(title='Существующее')
        call_command('seed_examples')
        self.assertEqual(list(Event.objects.all()), [existing])


class EventAdminTests(TestCase):
    def test_event_registered(self):
        self.assertIn(Event, admin.site._registry)
