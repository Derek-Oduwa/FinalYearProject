import os
import pytesseract
import json
import spacy
import re
import logging
import markdown
from django.utils.safestring import mark_safe
from io import BytesIO
from .utils import extract_text_from_file
from django.conf import settings
from django.contrib import messages
from django.core.paginator import Paginator, PageNotAnInteger, EmptyPage
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.forms import  AuthenticationForm, PasswordResetForm
from django.contrib.auth import login, logout
from django.http import HttpResponse, FileResponse
from django.contrib.auth.decorators import login_required
from .models import AnalysisResult, Resume, Profile
from.forms import CustomUserCreationForm, CustomAuthenticationForm, ProfileForm
from google import genai
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils.text import slugify
from docx import Document
from .analysis_utils import analyse_text_with_spacy, compare_text_spacy, highlight_keywords, strip_html, clean_html, save_text_as_docx, generate_docx, generate_pdf, validate_file, remove_asterisks
from dotenv import load_dotenv
from django.core.files.base import ContentFile


load_dotenv()

# Load spaCy NLP model

logger = logging.getLogger(__name__)

# Set up GenAI client using API key from environment variables
API_KEY = os.getenv("API_KEY")
if not API_KEY:
    raise ValueError("API_KEY not found in environment variables.")
client = genai.Client(api_key=API_KEY)
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")
GEMINI_FALLBACK_MODEL = os.getenv("GEMINI_FALLBACK_MODEL", "gemini-3.1-flash-lite")


def generate_text(prompt):
    """Call Gemini, retrying briefly on overload and falling back to a second model."""
    import time
    last_error = None
    for model_name in (GEMINI_MODEL, GEMINI_FALLBACK_MODEL):
        for attempt in range(2):
            try:
                response = client.models.generate_content(model=model_name, contents=prompt)
                return response.text
            except Exception as e:
                last_error = e
                msg = str(e)
                if "503" in msg or "UNAVAILABLE" in msg or "429" in msg:
                    time.sleep(2 * (attempt + 1))
                    continue
                raise
    raise last_error
model="gemini-1.5-flash" # Updated model name


# Set path for Tesseract OCR
if os.getenv("TESSERACT_CMD"):
    pytesseract.pytesseract.tesseract_cmd = os.getenv("TESSERACT_CMD")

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
            # Log the user in automatically 
            login(request, user)
            # Redirect 
            return redirect("resumeapp:login")
    else:
        user_form = CustomUserCreationForm()
    return render(request, 'resumeapp/register.html', {"user_form": user_form})

def login_view(request):
    # ✅ Prevent logged-in users from seeing the login page
    if request.user.is_authenticated:
        return redirect("home")  # Change "home" to whatever your main page is
        
    if request.method == "POST":
        form = CustomAuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect("home")
        else:
            messages.error(request, "Invalid login credentials. Please try again.")
    else:
            form = CustomAuthenticationForm()
    return render(request, 'resumeapp/login.html', {"form": form})

@login_required
def logout_view(request):
    """
    Logs out the user and redirects to the login page with a success message.
    """
    logout(request)
    messages.success(request, "You have been logged out successfully.")
    return redirect("resumeapp:login")

def custom_login_view(request):
    """
    Redirects users to a custom login page when they try to access a login-required page.
    Shows a message and offers login/register options.
    """
    messages.warning(request, "You must be logged in to continue.")
    return render(request, 'resumeapp/custom_login.html')

@login_required
def profile_view(request):
    # Safe retrieval, avoids MultipleObjectsReturned
    profile = Profile.objects.filter(user=request.user).first()

    if not profile:
        # If no profile exists (e.g., deleted accidentally), create one
        profile = Profile.objects.create(user=request.user)

    if request.method == 'POST':
        profile.phone = request.POST.get('phone')
        profile.location = request.POST.get('location')

        if 'profile_picture' in request.FILES:
            profile.profile_picture = request.FILES['profile_picture']

        profile.save()
        messages.success(request, "✅ Profile updated successfully.")
        return redirect('resumeapp:profile')

    return render(request, 'resumeapp/profile.html', {'profile': profile})


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_profile(sender, instance, created, **kwargs):
    """Automatically create a Profile when a new User is created."""
    if created:
        Profile.objects.create(user=instance)
        print(f"✅ Profile created automatically for {instance.username}")

@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def save_profile(sender, instance, **kwargs):
    # Clean up duplicates first.
    profile = clean_duplicate_profiles(instance)
    # If a profile exists (or has just been cleaned), save it.
    if profile:
        profile.save()


def clean_duplicate_profiles(user):
    """
    Handle multiple profile objects for a single user.
    Keep the most recently created profile and delete duplicates.
    """
    profiles = Profile.objects.filter(user=user)
    if profiles.count() > 1:
        sorted_profiles = profiles.order_by('-created_at')
        primary_profile = sorted_profiles.first()
        sorted_profiles.exclude(pk=primary_profile.pk).delete()
        return primary_profile
    return profiles.first()

@login_required
def edit_profile_view(request):
    profile = clean_duplicate_profiles(request.user)
    if not profile:
        profile = Profile.objects.create(user=request.user)
    
    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            return redirect('resumeapp:profile')
    else:
        form = ProfileForm(instance=profile)
    return render(request, 'resumeapp/edit_profile.html', {'form': form})

def blog_view(request):
    return render(request, "resumeapp/blog.html")

def blog_details_view(request):
    return render(request, "resumeapp/blog_details.html")

def settings_view(request):
    return render(request, "resumeapp/settings.html")
def mybackground_view(request):
    return render(request, "resumeapp/mybackground.html")

@login_required
def dashboard_view(request):
    user_cvs = Resume.objects.filter(user=request.user).order_by('-upload_date')
    user_results = AnalysisResult.objects.filter(user=request.user).order_by('-created_at')

    # Paginate results (4 per page)
    cv_paginator = Paginator(user_cvs, 4)
    results_paginator = Paginator(user_results, 4)

    page = request.GET.get('page', 1)

    try:
        user_cvs = cv_paginator.get_page(page)
        user_results = results_paginator.get_page(page)
    except PageNotAnInteger:
        # If page is not an integer, deliver first page.
        user_cvs = cv_paginator.get_page(1)
        user_results = results_paginator.get_page(1)
    except EmptyPage:
        # If page is out of range, deliver last page of results.
        user_cvs = cv_paginator.get_page(cv_paginator.num_pages)
        user_results = results_paginator.get_page(results_paginator.num_pages)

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



@login_required
def post_CV_view(request):
    """
    Accepts uploaded CV and job specification files, extracts their text using
    various methods (PDF, DOCX, TXT, etc.), validates the files, and stores the
    extracted text in the session before redirecting to the compare results view.
    """
    if not request.user.is_authenticated:
        messages.warning(request, "⚠️ You must be logged in to upload a CV.")
        return redirect("resumeapp:custom-login")
    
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



def compare_with_gemini(cv_content, job_spec_content):
    # Construct the prompt for Gemini API
    prompt = (
        "You are an expert resume reviewer. Please analyse the following CV and job specification with no longer than 200 words."
         "Your response MUST contain the following section:\n\n"
        "**Areas for Improvement & Suggestion:**\n"
        "Identify the areas where the CV can be improved to better align with the job specification, and provide specific suggestions.\n\n"
        f"CV:\n{cv_content}\n\nJob Specification:\n{job_spec_content}\n"
    )
        # Use Gemini API to generate content
    try:
        return generate_text(prompt)
    except Exception as e:
        logger.error(f"Gemini API Error: {e}")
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
    analysis_result = AnalysisResult.objects.filter(
        user=request.user,
        resume=resume
    ).order_by('-created_at').first()
    
    # ✅ Format AI feedback
    formatted_feedback = mark_safe(markdown.markdown(analysis_result.ai_feedback)) if analysis_result and analysis_result.ai_feedback else None
    
    context = {
        "resume": resume,
        "cv_content": cv_content,  # Load the correct CV text
        "analysis_result": analysis_result,  # Load AI feedback if available
        "formatted_feedback": formatted_feedback,  # Rendered HTML feedback
    }

    return render(request, "resumeapp/edit_cv.html", context)

    

@login_required
def save_edited_cv(request, cv_id):
    resume = get_object_or_404(Resume, id=cv_id, user=request.user)

    if request.method == "POST":
        edited_content = request.POST.get("edited_cv")
        if edited_content:
            # 1) Update the database text
            resume.edited_content = edited_content

            # 2) Re-generate a fresh .docx from that HTML/text
            doc_io = generate_docx(edited_content)  # your function that returns a BytesIO

            # 3) Overwrite the FileField itself
            new_name = f"edited_resume_{cv_id}.docx"
            resume.file.save(new_name,
                             ContentFile(doc_io.getvalue()),
                             save=False)   # don’t hit DB twice

            # 4) Persist both edited_content and the new file
            resume.save()

            messages.success(request, "✅ Your CV has been updated and re-saved!")
        return redirect("resumeapp:dashboard")
    return redirect("resumeapp:edit_cv", cv_id=cv_id)



@login_required
def download_edited_cv_view(request, cv_id, file_format):
    """
    Allows users to download their edited CV in the selected format (DOCX, PDF, TXT)
    with a user-defined file name.
    """
    resume = get_object_or_404(Resume, id=cv_id, user=request.user)

    if not resume.edited_content:
        messages.error(request, "No edited CV available for download.")
        return redirect("resumeapp:edit_cv", cv_id=cv_id)

    # ✅ Get the user-provided filename from URL query parameter
    file_name = request.GET.get("file_name", f"edited_resume_{cv_id}").strip()

    # ✅ Ensure safe filenames (Remove invalid characters, keep alphanumeric, dashes, and underscores)
    file_name = re.sub(r"[^a-zA-Z0-9_\-]", "", slugify(file_name))

    if not file_name:
        file_name = f"edited_resume_{cv_id}"

    # ✅ Append the correct file extension
    filename = f"{file_name}.{file_format.lower()}"

    # ✅ Convert HTML to plain text (for TXT format)
    raw_html = resume.edited_content
    plain_text = clean_html(raw_html)

    # ✅ Generate file based on format
    if file_format.lower() == "docx":
            f = resume.file.open("rb")
            response = FileResponse(
                f,
                content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            )
            # set the download filename
            filename = os.path.basename(resume.file.name)
            response["Content-Disposition"] = f'attachment; filename="{filename}"'
            return response
    elif file_format.lower() == "pdf":
        file_io = generate_pdf(raw_html)
        content_type = "application/pdf"
    elif file_format.lower() == "txt":
        file_io = BytesIO(plain_text.encode("utf-8"))
        content_type = "text/plain"
    else:
        messages.error(request, "Invalid file format.")
        return redirect("resumeapp:edit_cv", cv_id=cv_id)

    # ✅ Ensure file downloads with the correct filename
    response = HttpResponse(file_io, content_type=content_type)
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response



@login_required
def compare_results_view(request):
    """
    Retrieves the CV and job specification text from the session, runs spaCy
    analysis for highlighted texts, calls Gemini for AI feedback, ensures proper formatting,
    saves the results, and renders the compare_results template.
    """
    cv_content = request.session.get('cv_content', 'No CV content available.')
    job_spec_content = request.session.get('job_spec_content', 'No Job Specification content available.')

    if not cv_content or not job_spec_content:
        return render(request, 'resumeapp/compare_results.html', {
            'error': 'No CV or job specification content found. Please upload files again.'
        })

    # Retrieve the resume from session or default to the most recent
    resume_id = request.session.get('resume_id')
    resume = get_object_or_404(Resume, id=resume_id, user=request.user) if resume_id else Resume.objects.filter(user=request.user).order_by('-upload_date').first()

    if not resume:
        return render(request, 'resumeapp/compare_results.html', {
            'error': 'No resume found. Please upload your resume.'
        })

    # Perform Text Analysis using spaCy
    cv_analysis = analyse_text_with_spacy(cv_content)
    job_spec_analysis = analyse_text_with_spacy(job_spec_content)

    matching_skills = set(cv_analysis["skills"]).intersection(job_spec_analysis["skills"])
    missing_skills = set(job_spec_analysis["skills"]).difference(cv_analysis["skills"])
    spacy_comparison = compare_text_spacy(cv_content, job_spec_content)

    # Call Gemini AI for feedback
    ai_feedback = compare_with_gemini(cv_content, job_spec_content)

    # Process AI Feedback - Extract "Areas for Improvement"
    improvement_section = "No improvement suggestions available."
    try:
        match = re.search(r"Areas for Improvement.*?:\s*(.+)", ai_feedback, re.DOTALL)
        if match:
            improvement_section = match.group(1).strip()
    except Exception as e:
        improvement_section = f"Error parsing AI feedback: {str(e)}"
        
    improvement_section = remove_asterisks(improvement_section)

    # Highlight key terms in the extracted improvement section
    improvement_section_highlighted = highlight_keywords(improvement_section, matching_skills)
    # Clean matching_skills to remove leftover HTML
    clean_matching_skills = [strip_html(skill) for skill in matching_skills]
    highlighted_words = sorted(set(clean_matching_skills))

    
    # Convert AI feedback into clean HTML (supports Markdown-like formatting)
    formatted_feedback = mark_safe(markdown.markdown(ai_feedback)) if ai_feedback else "<i>No feedback available.</i>"

    # Avoid duplicate analysis results
    existing_analysis = AnalysisResult.objects.filter(
        user=request.user,
        resume=resume,
        cv_content=cv_content,
        job_spec_content=job_spec_content
    ).first()

    if not existing_analysis:
        AnalysisResult.objects.create(
            user=request.user,
            resume=resume,
            cv_content=cv_content,
            job_spec_content=job_spec_content,
            matching_keywords=json.dumps(list(matching_skills)),
            keyword_match_percentage=spacy_comparison["keyword_match_percentage"],
            semantic_similarity=spacy_comparison["semantic_similarity"],
            improvement_suggestions=improvement_section,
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
    'formatted_feedback': formatted_feedback,  # Markdown-processed feedback
    'cv_highlighted': spacy_comparison["cv_highlighted"],
    'job_spec_highlighted': spacy_comparison["job_spec_highlighted"],
    'matching_skills': matching_skills,
    'missing_skills': missing_skills,
    'improvement_section': improvement_section_highlighted,
    'improvement_section_text': improvement_section_highlighted,  # if needed
    'highlighted_words': highlighted_words,  # Use the cleaned, unique list
    }
    
    return render(request, 'resumeapp/compare_results.html', context)


@login_required
def save_analysis_result(request):
    if request.method == 'POST':
        cv_content = request.POST.get('cv_content')
        job_spec_content = request.POST.get('job_spec_content')
        
        # Get or create a Resume for this user
        resume, created = Resume.objects.get_or_create(
            user=request.user,
            defaults={'content': cv_content}
        )
        
        # Normalize the content or use a hash if needed
        existing_analysis = AnalysisResult.objects.filter(
            user=request.user,
            resume=resume,
            cv_content=cv_content,
            job_spec_content=job_spec_content
        ).first()

        if existing_analysis:
            existing_analysis.save() 
        else:
            AnalysisResult.objects.create(
                user=request.user,
                resume=resume,  # Added this required field
                cv_content=cv_content,
                job_spec_content=job_spec_content,
            )
        return redirect('resumeapp:dashboard')
    else:
        return redirect('resumeapp:compare_results')


@login_required
def analysis_results_view(request, result_id):
    """
    Fetches the analysis result and formats the AI feedback for better readability.
    """
    result = get_object_or_404(AnalysisResult, id=result_id, user=request.user)

    # **Convert Markdown-like AI feedback into proper HTML**
    formatted_feedback = mark_safe(markdown.markdown(result.ai_feedback))

    return render(request, 'resumeapp/analysis_results.html', {
        'result': result,
        'formatted_feedback': formatted_feedback
    })

@login_required
def generate_cover_letter(request):
    if request.method == 'POST':
        cv_content = request.POST.get('cv_content', '')
        job_description = request.POST.get('job_description', '')
        company_name = request.POST.get('company_name', '')
        position_title = request.POST.get('position_title', '')
        
        # Create prompt for Gemini
        prompt = f"""
        Write a professional cover letter based on the following information:
        
        Position: {position_title}
        Company: {company_name}
        
        Candidate's CV Summary: {cv_content[:2000]}
        
        Job Description: {job_description}
        
        Requirements:
        - 3-4 paragraphs
        - Professional but personable tone
        - Highlight relevant experience from the CV that matches the job requirements
        - Show genuine enthusiasm for the role and company
        - Include specific examples where possible
        - No generic phrases like "I am writing to express my interest"
        - Start with a strong opening that demonstrates knowledge of the company/role
        """
        
        try:
            cover_letter = generate_text(prompt)
        except Exception as e:
            logger.error(f"Gemini API Error (cover letter): {e}")
            cover_letter = (
                "Sorry, we couldn't generate your cover letter right now. "
                "The AI service may be busy. Please try again in a few minutes."
            )
        
        return render(request, 'resumeapp/cover_letter_result.html', {
            'cover_letter': cover_letter,
            'company_name': company_name,
            'position_title': position_title
        })
    
    # GET request - show the form
    return render(request, 'resumeapp/cover_letter_form.html')