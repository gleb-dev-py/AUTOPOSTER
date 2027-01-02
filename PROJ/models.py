from django.db import models
from django.utils import timezone


class Event(models.Model):
    title = models.CharField(max_length=255, verbose_name='Название мероприятия')
    event_date = models.DateTimeField(verbose_name='Дата и время проведения')
    location = models.CharField(max_length=255, verbose_name='Аудитория или ссылка')
    description = models.TextField(verbose_name='Описание мероприятия')
    is_published = models.BooleanField(default=True, verbose_name='Опубликовано')
    image = models.ImageField(upload_to='events/', blank=True, null=True, verbose_name='Фото')

    class Meta:
        verbose_name = 'Мероприятие'
        verbose_name_plural = 'Мероприятия'
        ordering = ['event_date']

    def __str__(self):
        local_date = timezone.localtime(self.event_date)
        return f"{self.title} ({local_date.strftime('%d.%m.%Y')})"


class PostedText(models.Model):
    text = models.TextField(verbose_name='Текст')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата добавления')

    class Meta:
        verbose_name = 'Добавленный текст'
        verbose_name_plural = 'Добавленные тексты'
        ordering = ['-created_at']

    def __str__(self):
        return self.text[:50]
