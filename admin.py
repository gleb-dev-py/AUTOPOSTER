from django.contrib import admin

from django.contrib import admin
from .models import Event

admin.site.site_header = 'Кафедра «Экономика АПК и природопользования»'
admin.site.site_title = 'Управление мероприятиями'
admin.site.index_title = 'Публикация мероприятий'


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ('title', 'event_date', 'location', 'is_published')
    list_editable = ('is_published',)
    ordering = ('-event_date',)

# Register your models here.
