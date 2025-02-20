import os
import PyPDF2
import pytesseract
import json
import spacy
from PIL import Image
from django.shortcuts import render, redirect
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm, PasswordResetForm
from django.contrib.auth import login, logout
from django.http import JsonResponse, HttpResponse
from docx import Document

# Initialize OpenAI API key securely
#client = OpenAI(
#    api_key = os.getenv("OPENAI_API_KEY"),
#)


# Load SpaCy NLP model
nlp = spacy.load("en_core_web_lg")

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

def extract_text_from_file(file):
    """
    Extract text from different file types: .txt, .pdf, .docx
    """
    
    if file.content_type == 'text/plain':
        return file.read().decode('utf-8')
    
    elif file.content_type == 'application/pdf':
        text = ""
        pdf_reader = PyPDF2.PdfReader(file)
        for page in pdf_reader.pages:
            text += page.extract_text() or ""
        return text
    elif file.content_type in ['application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'application/msword']:
        return extract_text_from_docx(file)
    else:
        return "Unsupported file type"
    
def extract_text_from_docx(file):
    """
    Extract text from .docx file using the python-docx library.
    """
    doc = Document(file)
    return "\n".join([para.text for para in doc.paragraphs])

def compare_text_spacy(cv_text, job_spec_text):
    """
    Uses SpaCy to compare CV and Job Specification by:
    - Extracting keywords
    - Calculating exact keyword matches
    - Computing semantic similarity with word embeddings
    """
    # Process texts
    cv_doc = nlp(cv_text)
    job_spec_doc = nlp(job_spec_text)

    # Extract noun chunks (key phrases)
    cv_keywords = {chunk.text.lower() for chunk in cv_doc.noun_chunks}
    job_spec_keywords = {chunk.text.lower() for chunk in job_spec_doc.noun_chunks}

    # Compute the overlap of keywords
    matching_keywords = cv_keywords.intersection(job_spec_keywords)
    match_percentage = (len(matching_keywords) / len(job_spec_keywords)) * 100 if job_spec_keywords else 0

    # Compute semantic similarity using word vectors
    semantic_similarity = round(cv_doc.similarity(job_spec_doc) * 100, 2)    

    return {
        "matching_keywords": list(matching_keywords),
        "keyword_match_percentage": round(match_percentage, 2),  # Fixed variable name
        "semantic_similarity": semantic_similarity,
        "cv_highlighted": highlight_keywords(cv_text, matching_keywords),
        "job_spec_highlighted": highlight_keywords(job_spec_text, matching_keywords),
    }

    

def highlight_keywords(text, keywords):
    """
    Highlights matching keywords in the text for better visualization.
    """
    for keyword in keywords:
        text = text.replace(keyword, f"<mark>{keyword}</mark>")
    return text

    
def compare_results_view(request):
    """
    View to display the comparison results between CV and Job Specification using SpaCy.
    """
    cv_content = request.session.get('cv_content', 'No CV content available.')
    job_spec_content = request.session.get('job_spec_content', 'No Job Specification content available.')

    if cv_content and job_spec_content:
        comparison_results = compare_text_spacy(cv_content, job_spec_content)
    else:
        comparison_results = {
            "matching_keywords": [],
            "match_percentage": 0,
            "cv_highlighted": cv_content,
            "job_spec_highlighted": job_spec_content,
        }
        
    return render(request, 'resumeapp/compare_results.html', comparison_results)

    


    