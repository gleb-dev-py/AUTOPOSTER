from django.db import models

from django.db import models
from django.utils import timezone


class Event(models.Model):
    title = models.CharField(max_length=255, verbose_name='Название мероприятия')
    event_date = models.DateTimeField(verbose_name='Дата и время проведения')
    location = models.CharField(max_length=255, verbose_name='Аудитория или ссылка')
    description = models.TextField(verbose_name='Описание мероприятия')
    is_published = models.BooleanField(default=True, verbose_name='Опубликовано')

    class Meta:
        verbose_name = 'Мероприятие'
        verbose_name_plural = 'Мероприятия'
        ordering = ['event_date']

    def __str__(self):
        return f"{self.title} ({self.event_date.strftime('%d.%m.%Y')})"

# Create your models here.
