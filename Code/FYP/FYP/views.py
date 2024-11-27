from django.http import HttpResponse
from django.shortcuts import render


def homepage(request):
    if request.user.is_authenticated:
        username = request.user.username
    else:
        username = 'Guest'
        
    context = {
        'username': username
    }
    return render(request, 'home.html', context)

def about(request):
    return render(request, 'about.html')
