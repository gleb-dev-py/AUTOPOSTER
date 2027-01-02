from django.urls import path
from . import views

urlpatterns = [
    path('', views.event_list, name='event_list'),
    path('post_text/', views.post_text, name='post_text'),
]
