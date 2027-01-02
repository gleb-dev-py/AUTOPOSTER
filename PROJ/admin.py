from django.contrib import admin
from .models import Event, PostedText

admin.site.site_header = 'Кафедра «Экономика АПК и природопользования»'
admin.site.site_title = 'Управление мероприятиями'
admin.site.index_title = 'Публикация мероприятий'


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ('title', 'event_date', 'location', 'is_published', 'image')
    list_editable = ('is_published',)
    ordering = ('-event_date',)


@admin.register(PostedText)
class PostedTextAdmin(admin.ModelAdmin):
    list_display = ('text', 'created_at')
    ordering = ('-created_at',)
