from django.shortcuts import render, redirect
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from resumeapp.models import Resume, AnalysisResult
from django.core.mail import send_mail
from django.contrib import messages
from django.conf import settings
import traceback
def homepage(request):
    user_cvs = None 
    user_results = None
    
    if request.user.is_authenticated:
        username = request.user.username
        user_cvs = Resume.objects.filter(user=request.user).order_by('-upload_date')
        user_results = AnalysisResult.objects.filter(user=request.user).order_by('-created_at')
        paginator = Paginator(user_cvs, 4)  # Show 5 CVs per page
        page_number = request.GET.get('page')
        try:
            user_cvs = paginator.page(page_number)
        except PageNotAnInteger:
            user_cvs = paginator.page(1)
        except EmptyPage:
            user_cvs = paginator.page(paginator.num_pages)
    else:
        username = 'Guest'
        
    context = {
        'username': username,
        'user_cvs': user_cvs,
        'user_results': user_results
    }
    
    return render(request, 'home.html', context)

def about(request):
    return render(request, 'about.html')

def contact(request):
    if request.method == "POST":
        # Retrieve form fields
        name = request.POST.get("name")
        email = request.POST.get("email")
        subject = request.POST.get("subject")
        message = request.POST.get("message")

        # Combine message with sender details (optional)
        full_message = f"Message from {name} ({email}):\n\n{message}"

        # Wrap the send_mail call in a try/except block for debugging
        try:
            send_mail(
                subject,
                full_message,
                settings.DEFAULT_FROM_EMAIL,
                [settings.CONTACT_RECIPIENT_EMAIL],
                fail_silently=False,
            )
            messages.success(request, "Your message has been sent. Thank you!")
        except Exception as e:
            messages.error(request, f"An error occurred: {str(e)}")
            print(traceback.format_exc())
        
        return redirect("contact")  # Redirect back to the contact page after submission
    
    return render(request, "contact.html")