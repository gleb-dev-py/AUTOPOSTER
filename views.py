from django.shortcuts import render

from django.shortcuts import render
from django.utils import timezone
from .models import Event


def event_list(request):
    now = timezone.now()
    upcoming = Event.objects.filter(is_published=True, event_date__gte=now).order_by('event_date')
    past = Event.objects.filter(is_published=True, event_date__lt=now).order_by('-event_date')[:10]

    return render(request, 'PROJ/event_list.html', {
        'upcoming': upcoming,
        'past': past,
    })

# Create your views here.
