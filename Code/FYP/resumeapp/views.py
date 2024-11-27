import os
import PyPDF2
import pytesseract
import json
from PIL import Image
from django.shortcuts import render, redirect
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm, PasswordResetForm
from django.contrib.auth import login, logout
from django.http import JsonResponse, HttpResponse

# Initialize OpenAI API key securely
#client = OpenAI(
#    api_key = os.getenv("OPENAI_API_KEY"),
#)##

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# Create your views here.
def register_view(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
           login(request, form.save())
           return redirect("resumeapp:login")
    else:
        form = UserCreationForm()
    return render(request, 'resumeapp/register.html', {'form': form})


def dashboard_view(request):
    return render(request, "resumeapp/dashboard.html")

def help_view(request):
    return render(request, "resumeapp/help.html")

def profile_view(request):
    return render(request, "resumeapp/profile.html")


def login_view(request): 
    if request.method == "POST": 
        form = AuthenticationForm(data=request.POST)
        if form.is_valid(): 
            login(request, form.get_user())
            return redirect("home")
    else: 
        form = AuthenticationForm()
    return render(request, "resumeapp/login.html", { "form": form })

def reset_password_view(request):
    if request.method == "POST":
        form = PasswordResetForm(request.POST)
        if form.is_valid():
            form.save(request=request, use_https=True, html_email_template_name="resumeapp/password_reset_email.html")
            return redirect("resumeapp/password_reset_done.html")
    else:
        form = PasswordResetForm()
    return render(request, "resumeapp/reset_password.html", {"form": form})

def logout_view(request):
    if request.method == "POST":
        logout(request)
        return redirect("resumeapp:login")
    

def post_CV_view(request):
    if request.method == 'POST':
        cv_file = request.FILES.get('cv-file')
        job_spec_file = request.FILES.get('job-spec-file')

        if not cv_file or not job_spec_file:
            return render(request, 'resumeapp/post_CV.html', {'error': 'Please upload both files.'})

        try:
            cv_content = extract_text_from_file(cv_file)
            job_spec_content = extract_text_from_file(job_spec_file)

            request.session['cv_content'] = cv_content
            request.session['job_spec_content'] = job_spec_content

            return redirect('resumeapp:compare_results')
        except Exception as e:
            return render(request, 'resumeapp/post_CV.html', {'error': f'Error processing files: {str(e)}'})

    return render(request, 'resumeapp/post_CV.html')

    
def compare_results_view(request):
    cv_content = request.session.get('cv_content', 'No CV content available.')
    job_spec_content = request.session.get('job_spec_content', 'No Job Specification content available.')

    return render(request, 'resumeapp/compare_results.html', {
        'cv_content': cv_content,
        'job_spec_content': job_spec_content,
    })

def extract_text_from_file(file):
    if file.content_type == 'text/plain':
        return file.read().decode('utf-8')
    elif file.content_type == 'application/pdf':
        text = ""
        pdf_reader = PyPDF2.PdfReader(file)
        for page in pdf_reader.pages:
            text += page.extract_text() or ""
        return text
    else:
        return "Unsupported file type"