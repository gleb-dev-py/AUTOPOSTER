from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from PROJ.models import Event

EXAMPLES = [
    {
        'title': 'Научно-практический семинар «Экономика АПК: вызовы и решения»',
        'days_from_now': 7,
        'location': 'Ауд. 312',
        'description': (
            'Семинар для студентов и преподавателей кафедры. '
            'Обсуждаем актуальные вопросы экономики агропромышленного комплекса '
            'и рационального природопользования.'
        ),
    },
    {
        'title': 'Круглый стол «Природопользование и устойчивое развитие региона»',
        'days_from_now': 21,
        'location': 'https://zoom.us/j/0000000000',
        'description': (
            'Онлайн-встреча с практиками отрасли. '
            'Приглашаются все желающие, ссылка на подключение — в описании.'
        ),
    },
]


class Command(BaseCommand):
    help = 'Create two example events if the database has no events yet.'

    def handle(self, *args, **options):
        if Event.objects.exists():
            self.stdout.write('Events already exist, skipping example events.')
            return

        now = timezone.now()
        for example in EXAMPLES:
            Event.objects.create(
                title=example['title'],
                event_date=(now + timedelta(days=example['days_from_now'])).replace(
                    hour=14, minute=0, second=0, microsecond=0
                ),
                location=example['location'],
                description=example['description'],
                is_published=True,
            )
        self.stdout.write(self.style.SUCCESS(f'Created {len(EXAMPLES)} example events.'))
