from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import Lesson

# Create your views here.

@login_required(login_url='/login/')
def lessons_home_view(request):
    lessons = Lesson.objects.filter(order__gt=0).order_by('order')
    
    context = {
        'lessons': lessons,
    }
    return render(request, 'lessons/lessons_home.html', context)

def lesson_details(request, slug):
    lesson = get_object_or_404(Lesson, slug=slug)

    shown = Lesson.objects.filter(order__gt=0)
    previous_lesson = shown.filter(order__lt=lesson.order).order_by('-order').first()
    next_lesson = shown.filter(order__gt=lesson.order).order_by('order').first()

    context = {
        'lesson': lesson,
        'previous_lesson': previous_lesson,
        'next_lesson': next_lesson,
        'total_lessons': shown.count(),
    }
    return render(request, 'lessons/lesson_detail.html', context)

