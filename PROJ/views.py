from django.shortcuts import render, redirect
from django.utils import timezone
from .models import Event, PostedText


def event_list(request):
    now = timezone.now()
    upcoming = Event.objects.filter(is_published=True, event_date__gte=now).order_by('event_date')
    past = Event.objects.filter(is_published=True, event_date__lt=now).order_by('-event_date')[:10]

    return render(request, 'PROJ/event_list.html', {
        'upcoming': upcoming,
        'past': past,
        'posted_texts': PostedText.objects.all()[:20],
    })


def post_text(request):
    if request.method == 'POST':
        text = request.POST.get('text', '').strip()
        if text:
            PostedText.objects.create(text=text)
    return redirect('event_list')
