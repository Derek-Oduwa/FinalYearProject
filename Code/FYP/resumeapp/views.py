import os
import pytesseract
import json
import spacy
import mimetypes
import re
import logging
from io import BytesIO
from .utils import extract_text_from_file
from django.contrib import messages
from django.core.paginator import Paginator
from reportlab.pdfgen import canvas
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.forms import  AuthenticationForm, PasswordResetForm
from django.contrib.auth import login, logout
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required
from .models import AnalysisResult, Resume
from.forms import CustomUserCreationForm, CustomAuthenticationForm, ProfileForm
from google import genai


# AIzaSyCpeo3ezRMYx0zQuxcPEdY3Rtn-4j5UBvY
# Load spaCy NLP model (using the large model for better quality)
nlp = spacy.load("en_core_web_lg")

logger = logging.getLogger(__name__)


client = genai.Client(api_key="AIzaSyCpeo3ezRMYx0zQuxcPEdY3Rtn-4j5UBvY")


# Set path for Tesseract OCR
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# Define allowed extensions and MIME types for validation
ALLOWED_EXTENSIONS = {'.pdf', '.docx', '.txt'}
ALLOWED_MIME_TYPES = {
    'application/pdf',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'text/plain'
}

# ===================== User Views =====================


def register_view(request):
    if request.method == 'POST':
        user_form = CustomUserCreationForm(request.POST)
        if user_form.is_valid():
            user = user_form.save()  # creates a new user
            # Log the user in automatically (optional)
            login(request, user)
            # Redirect 
            return redirect("resumeapp:login")
    else:
        user_form = CustomUserCreationForm()
    return render(request, 'resumeapp/register.html', {"user_form": user_form})

def login_view(request):
    if request.method == "POST":
        form = CustomAuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect("home")
    else:
        form = CustomAuthenticationForm()
    return render(request, 'resumeapp/login.html', {"form": form})

@login_required
def profile_view(request):
    """
    Displays the user's profile with their details and uploaded resumes.
    """
    user = request.user
    resumes = Resume.objects.filter(user=user).order_by('-upload_date')

    return render(request, 'resumeapp/profile.html', {
        'user': user,
        'resumes': resumes
    })

def logout_view(request):
    if request.method == "POST":
        logout(request)
        return redirect("resumeapp:login")

@login_required
def dashboard_view(request):
    user_cvs = Resume.objects.filter(user=request.user).order_by('-upload_date')
    user_results = AnalysisResult.objects.filter(user=request.user).order_by('-created_at')
    
    # Paginate results (5 per page)
    cv_paginator = Paginator(user_cvs, 5)
    results_paginator = Paginator(user_results, 5)

    page = request.GET.get('page', 1)
    user_cvs = cv_paginator.get_page(page)
    user_results = results_paginator.get_page(page)
    
    if not user_cvs:
        messages.info(request, "You haven't uploaded any CVs yet. Upload one to get started!")
    
    if not user_results:
        messages.info(request, "No analysis results found. Submit a CV for analysis!")
    
    return render(request, 'resumeapp/dashboard.html', {
        'user_cvs': user_cvs,
        'user_results': user_results
    })


def help_view(request):
    return render(request, "resumeapp/help.html")

def login_view(request):
    if request.method == "POST":
        form = AuthenticationForm(data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            return redirect("home")
    else:
        form = AuthenticationForm()
    return render(request, "resumeapp/login.html", {"form": form})


def reset_password_view(request):
    if request.method == "POST":
        form = PasswordResetForm(request.POST)
        if form.is_valid():
            form.save(
                request=request,
                use_https=True,
                html_email_template_name="resumeapp/password_reset_email.html"
            )
            return redirect("resumeapp/password_reset_done.html")
    else:
        form = PasswordResetForm()
    return render(request, "resumeapp/reset_password.html", {"form": form})


def logout_view(request):
    if request.method == "POST":
        logout(request)
        return redirect("resumeapp:login")


# ===================== File Upload and Comparison =====================

@login_required
def post_CV_view(request):
    """
    Accepts uploaded CV and job specification files, extracts their text using
    various methods (PDF, DOCX, TXT, etc.), validates the files, and stores the
    extracted text in the session before redirecting to the compare results view.
    """
    if request.method == 'POST':
        # Get uploaded files
        cv_file = request.FILES.get('cv-file')
        job_spec_file = request.FILES.get('job-spec-file')
        
        if not cv_file or not job_spec_file:
            return render(request, 'resumeapp/post_CV.html', {'error': 'Please upload both files.'})
        
        new_resume = Resume.objects.create(
            user=request.user,
            file=cv_file,
        )
        new_resume.save()
        
        try:
            # Validate file types
            validate_file(cv_file)
            validate_file(job_spec_file)
        except ValueError as ve:
            return render(request, 'resumeapp/post_CV.html', {'error': str(ve)})
        
        try:
            # Extract text from uploaded files
            cv_content = extract_text_from_file(cv_file)
            job_spec_content = extract_text_from_file(job_spec_file)
            
            # Store the extracted text in the session
            request.session['cv_content'] = cv_content
            request.session['job_spec_content'] = job_spec_content
            
            return redirect('resumeapp:compare_results')
        except Exception as e:
            return render(request, 'resumeapp/post_CV.html', {'error': f'Error processing files: {str(e)}'})
    else:
        return render(request, 'resumeapp/post_CV.html')


def validate_file(file):
    """
    Validates that the uploaded file has an allowed extension and MIME type.
    """
    file_extension = os.path.splitext(file.name)[-1].lower()
    mime_type, _ = mimetypes.guess_type(file.name)
    
    if file_extension not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Unsupported file extension: {file_extension}")
    if mime_type not in ALLOWED_MIME_TYPES:
        raise ValueError(f"Invalid MIME type for {file_extension}: {mime_type}")
    
    print("File is valid!")


def analyse_text_with_spacy(text):
    """
    Analyzes the resume text using spaCy and regex to extract:
    - Contact information (emails and phone numbers)
    - Skills (using noun chunks)
    - Work Experience (by detecting an "experience" section and named entities)
    Returns a dictionary of extracted sections.
    """
    doc = nlp(text)
    entities = {
        "contact_info": {},
        "skills": [],
        "experience": []
    }
    
# --- Extract Contact Information ---
    # Extract email addresses
    email_regex = r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+'
    emails = re.findall(email_regex, text)
    if emails:
        entities["contact_info"]["emails"] = list(set(emails))
    
    # Extract phone numbers (simple regex; adjust as needed)
    phone_regex = r'\+?\d[\d\s\-]{8,}\d'
    phones = re.findall(phone_regex, text)
    if phones:
        entities["contact_info"]["phones"] = list(set(phones))
    
    # --- Extract Skills ---
    # Use noun chunks as a basic approximation for skills.
    for chunk in doc.noun_chunks:
        entities["skills"].append(chunk.text.lower())
    
    # --- Extract Work Experience ---
    # Option 1: Look for a section labeled "experience" in the resume.
    text_lower = text.lower()
    if "experience" in text_lower:
        # Split on the word "experience" and take the following block
        exp_section = text_lower.split("experience", 1)[1]
        # Optionally, you can further refine this by splitting at a new header or newline.
        entities["experience"].append(exp_section.strip())
    
    # Option 2: Use named entity recognition to extract organizations, dates, etc.
    for ent in doc.ents:
        if ent.label_ in ["ORG", "DATE", "GPE", "WORK_OF_ART"]:
            entities["experience"].append(ent.text)
    
    # Remove duplicates from skills and experience lists
    entities["skills"] = list(set(entities["skills"]))
    entities["experience"] = list(set(entities["experience"]))
    
    return entities


def highlight_keywords(text, keywords):
    """
    Wraps matching keywords in the text with <mark> tags using a case-insensitive regex.
    """
    for kw in keywords:
        pattern = re.compile(r'\b(' + re.escape(kw) + r')\b', re.IGNORECASE)
        text = pattern.sub(lambda m: f"<mark>{m.group(1)}</mark>", text)
    return text


def compare_text_spacy(cv_text, job_spec_text):
    """
    Compares the CV and job specification texts using spaCy.
    - Extracts noun chunks (as keywords) from both texts.
    - Computes matching and missing keywords.
    - Calculates a keyword match percentage.
    - Computes overall semantic similarity.
    - Generates improvement suggestions.
    """
    cv_doc = nlp(cv_text)
    job_spec_doc = nlp(job_spec_text)
    
    cv_keywords = {chunk.text.lower() for chunk in cv_doc.noun_chunks}
    job_spec_keywords = {chunk.text.lower() for chunk in job_spec_doc.noun_chunks}
    
    matching_keywords = cv_keywords.intersection(job_spec_keywords)
    missing_keywords = job_spec_keywords.difference(cv_keywords)
    
    match_percentage = (len(matching_keywords) / len(job_spec_keywords)) * 100 if job_spec_keywords else 0
    semantic_similarity = round(cv_doc.similarity(job_spec_doc) * 100, 2)
    
    if missing_keywords:
        improvement_suggestions = "Consider including: " + ", ".join(missing_keywords)
    else:
        improvement_suggestions = "Your CV appears to cover all key points!"
    
    return {
        "matching_keywords": list(matching_keywords),
        "keyword_match_percentage": round(match_percentage, 2),
        "semantic_similarity": semantic_similarity,
        "improvement_suggestions": improvement_suggestions,
        "cv_highlighted": highlight_keywords(cv_text, matching_keywords),
        "job_spec_highlighted": highlight_keywords(job_spec_text, matching_keywords),
    }

def parse_ai_feedback_to_list(text):
    lines = text.strip().split("\n")
    return "<ul>" + "".join(f"<li>{line.strip()}</li>" for line in lines if line.strip()) + "</ul>"

@login_required
def download_analysis(request, result_id):
    analysis = AnalysisResult.objects.get(id=result_id, user=request.user)
    
    # Create a BytesIO buffer
    pdf_buffer = BytesIO()
    
    # Create a PDF canvas
    c = canvas.Canvas(pdf_buffer)
    
    # Draw something on the canvas (e.g. a simple text)
    c.drawString(100, 750, "Hello, world!")
    
    # Close the canvas
    c.showPage()
    c.save()
    
    # Set the buffer's position to the beginning
    pdf_buffer.seek(0)
    
    # Serve the PDF as a response
    response = HttpResponse(pdf_buffer, content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="analysis.pdf"'
    return response

def compare_with_gemini(cv_content, job_spec_content):
    prompt = (
        "You are an expert resume reviewer. Please analyze the following CV and job specification. "
        "Provide your review in two clearly labeled sections as follows:\n\n"
        "**Matching Skills & Experiences:**\n"
        "List and explain the skills and experiences in the CV that match the job specification.\n\n"
        "**Areas for Improvement & Suggestion:**\n"
        "Identify the areas where the CV can be improved to better align with the job specification, and provide specific suggestions.\n\n"
        f"CV:\n{cv_content}\n\nJob Specification:\n{job_spec_content}\n"
    )
    
    try:
        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=prompt,
        )
        return response.text
    except Exception as e:
        logger.error(f"Gemini API Error: {str(e)}")  # Log the error
        return "Sorry, we encountered an issue with AI processing. Please try again later."


@login_required
def edit_cv_view(request, cv_id):
    """
    Allows users to edit their CV while displaying AI-generated analysis results.
    """
    resume = get_object_or_404(Resume, id=cv_id, user=request.user)

    # Extract text for editing
    if resume.edited_content:
        cv_content = resume.edited_content
    else:
        try:
            cv_content = extract_text_from_file(resume.file)
            if not resume.edited_content:  # Only save if not already set
                resume.edited_content = cv_content
                resume.save()
        except Exception as e:
            cv_content = f"Error loading CV content: {str(e)}"

    # Retrieve Analysis Results (matching stored content to avoid mismatches)
    analysis_result = AnalysisResult.objects.filter(user=request.user).order_by('-created_at').first()

    return render(request, "resumeapp/edit_cv.html", {
        "resume": resume,
        "cv_content": cv_content,  # Ensure text is correctly passed
        "ai_feedback": analysis_result.ai_feedback if analysis_result else "No AI feedback available.",
        "uploaded_date": resume.upload_date  # Pass upload date to template
    })

    

@login_required
def save_edited_cv(request, cv_id):
    """
    Saves the edited CV content to the database.
    """
    resume = Resume.objects.get(id=cv_id, user=request.user)

    if request.method == "POST":
        edited_content = request.POST.get("edited_cv")
        resume.edited_content = edited_content
        resume.save()

        return redirect("resumeapp:dashboard")  # Redirect back to dashboard

    return redirect("resumeapp:edit_cv", cv_id=cv_id)



@login_required
def download_edited_cv_pdf(request, cv_id):
    resume = get_object_or_404(Resume, id=cv_id, user=request.user)

    if not resume.edited_content:
        messages.error(request, "No edited CV available for download.")
        return redirect("edit_cv", cv_id=cv_id)

    # Create a BytesIO buffer for the PDF
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer)
    
    # Set up PDF metadata
    pdf.setTitle(f"Edited_CV_{cv_id}")

    # Add content to PDF
    pdf.setFont("Helvetica", 12)
    pdf.drawString(100, 800, "Edited CV:")
    
    # Wrap and split text to fit in the PDF
    text_lines = resume.edited_content.split("\n")
    y_position = 780
    for line in text_lines:
        pdf.drawString(100, y_position, line[:100])  # Limit text width
        y_position -= 20  # Move to the next line

    pdf.save()
    buffer.seek(0)

    # Return response with PDF
    response = HttpResponse(buffer, content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="edited_resume_{cv_id}.pdf"'
    return response



@login_required
def compare_results_view(request):
    """
    Retrieves the CV and job specification text from the session, runs spaCy
    analysis for highlighted texts, calls Gemini for AI feedback, splits the Gemini
    response into two sections, saves the results, and renders the compare_results template.
    """
    cv_content = request.session.get('cv_content', 'No CV content available.')
    job_spec_content = request.session.get('job_spec_content', 'No Job Specification content available.')
    
    if cv_content in ["", "No CV content available."] or job_spec_content in ["", "No Job Specification content available."]:
        return render(request, 'resumeapp/compare_results.html', {
            'error': 'No CV or job specification content found. Please upload files again.'
        })
    
    # Analyze texts using spaCy
    cv_analysis = analyse_text_with_spacy(cv_content)
    job_spec_analysis = analyse_text_with_spacy(job_spec_content)
    
    matching_skills = set(cv_analysis["skills"]).intersection(job_spec_analysis["skills"])
    missing_skills = set(job_spec_analysis["skills"]).difference(cv_analysis["skills"])
    
    spacy_comparison = compare_text_spacy(cv_content, job_spec_content)
    
    ai_feedback = compare_with_gemini(cv_content, job_spec_content)
    
    matching_section = "No matching section available."
    improvement_section = "No improvement suggestions available."
    
    try:
        parts = ai_feedback.split("Areas for Improvement & Suggestion:")
        if len(parts) == 2:
            matching_section = parts[0].replace("Matching Skills & Experiences:", "").strip()
            improvement_section = parts[1].strip()
        else:
            matching_section = ai_feedback
    except Exception as e:
        matching_section = "Error parsing Gemini feedback."
        improvement_section = "Error parsing Gemini feedback."
    
    matching_section_highlighted = highlight_keywords(matching_section, matching_skills)
    
    if not improvement_section:
        improvement_section = "No improvement suggestions available."
    improvement_section_highlighted = highlight_keywords(improvement_section, matching_skills)

    # Check if analysis already exists to avoid duplicate entries
    existing_analysis = AnalysisResult.objects.filter(user=request.user, cv_content=cv_content, job_spec_content=job_spec_content).first()
    
    if not existing_analysis:
        AnalysisResult.objects.create(
            user=request.user,
            cv_content=cv_content,
            job_spec_content=job_spec_content,
            matching_keywords=json.dumps(spacy_comparison["matching_keywords"]),
            keyword_match_percentage=spacy_comparison["keyword_match_percentage"],
            semantic_similarity=spacy_comparison["semantic_similarity"],
            improvement_suggestions=spacy_comparison["improvement_suggestions"],
            cv_highlighted=spacy_comparison["cv_highlighted"],
            job_spec_highlighted=spacy_comparison["job_spec_highlighted"],
            matching_skills=json.dumps(list(matching_skills)),
            missing_skills=json.dumps(list(missing_skills)),
            ai_feedback=ai_feedback
        )
    
    context = {
        'cv_content': cv_content,
        'job_spec_content': job_spec_content,
        'matching_keywords': spacy_comparison["matching_keywords"],
        'keyword_match_percentage': spacy_comparison["keyword_match_percentage"],
        'semantic_similarity': spacy_comparison["semantic_similarity"],
        'improvement_suggestions': spacy_comparison["improvement_suggestions"],
        'cv_highlighted': spacy_comparison["cv_highlighted"],
        'job_spec_highlighted': spacy_comparison["job_spec_highlighted"],
        'matching_skills': matching_skills,
        'missing_skills': missing_skills,
        'matching_section': matching_section_highlighted,
        'improvement_section': improvement_section_highlighted,
        'ai_feedback': f"<p>{ai_feedback}</p>" if ai_feedback else "No feedback available."
    }
    
    return render(request, 'resumeapp/compare_results.html', context)




@login_required
def save_analysis_result(request):
    if request.method == 'POST':
        # retrieve fields from hidden inputs
        cv_content = request.POST.get('cv_content')
        job_spec_content = request.POST.get('job_spec_content')
        # ... gather other fields like matching_keywords, etc. ...
        
        AnalysisResult.objects.create(
            user=request.user,
            cv_content=cv_content,
            job_spec_content=job_spec_content,
            # ...
        )
        return redirect('resumeapp:dashboard')
    else:
        return redirect('resumeapp:compare_results')


@login_required
def analysis_results_view(request, result_id):
    result = AnalysisResult.objects.get(id=result_id, user=request.user)
    return render(request, 'resumeapp/analysis_results.html', {'result': result})
