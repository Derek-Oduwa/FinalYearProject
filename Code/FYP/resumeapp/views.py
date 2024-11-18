import os
import PyPDF2
import logging
from openai import OpenAI
import pytesseract
from PIL import Image
from django.shortcuts import render, redirect
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth import login, logout
from django.http import JsonResponse

# Initialize OpenAI API key securely
client = OpenAI(
    api_key = os.getenv("OPENAI_API_KEY"),
)

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


logger = logging.getLogger(__name__)

#Api key (if lost)
#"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"

# Create your views here.
def post_CV(request):
    return render(request, 'resumeapp/post_CV.html')

def register_view(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
           login(request, form.save())
           return redirect("resumeapp:login")
    else:
        form = UserCreationForm()
    return render(request, 'resumeapp/register.html', {'form': form})

def login_view(request): 
    if request.method == "POST": 
        form = AuthenticationForm(data=request.POST)
        if form.is_valid(): 
            login(request, form.get_user())
            return redirect("resumeapp:/")
    else: 
        form = AuthenticationForm()
    return render(request, "resumeapp/login.html", { "form": form })

def logout_view(request):
    if request.method == "POST":
        logout(request)
        return redirect("resumeapp:login")

def post_cv_view(request):
    cv_content = ""
    job_spec_content = ""
    comparison_result = ""


    if request.method == "POST":
        cv_file = request.FILES.get("cv-file")
        job_spec_file = request.FILES.get("job-spec-file")

        if cv_file and cv_file.content_type in ['text/plain', 'application/pdf']:
            cv_content = extract_text_from_file(cv_file)

        if job_spec_file and job_spec_file.content_type in ['text/plain', 'application/pdf']:
            job_spec_content = extract_text_from_file(job_spec_file)

        if cv_content and job_spec_content:
            comparison_result = compare_with_chatgpt(cv_content, job_spec_content)

        return JsonResponse({
            "comparison_result": comparison_result
        })

    return render(request, "resumeapp/post_CV.html")

def extract_text_from_file(file):
    if file.content_type == 'text/plain':
        return file.read().decode('utf-8')
    elif file.content_type == 'application/pdf':
        text = ""
        try:
            pdf_reader = PyPDF2.PdfReader(file)
            for page_number in range(len(pdf_reader.pages)):
                page = pdf_reader.pages[page_number]
                page_text = page.extract_text() or ""
                print(f"Page {page_number + 1} Text: {repr(page_text)}")  # Debug statement
                text += page_text
            if not text:
                print("No extractable text found in the PDF.")
        except Exception as e:
            print(f"Error reading PDF file: {str(e)}")
        return text
    else:
        return "Unsupported file type"

def parse_highlighting_and_explanations(response_text):
    # Initialize variables
    highlighted_cv = ""
    explanations = "No explanations provided."

    # Attempt to split the response into the CV content and explanations
    if "Explanations:" in response_text:
        parts = response_text.split("Explanations:")
        highlighted_cv = parts[0].strip() if len(parts) > 0 else ""
        explanations = parts[1].strip() if len(parts) > 1 else "No explanations provided."
    else:
        highlighted_cv = response_text.strip()

    return {
        "highlighted_cv": highlighted_cv,
        "explanations": explanations
    }


def compare_with_chatgpt(cv_content, job_spec_content):
    try:
        prompt = (
            "You are a resume reviewer. Compare the following CV and job specification. "
            "Highlight skills and experiences that match, and suggest areas of improvement "
            "where necessary:\n\n"
            f"CV:\n{cv_content}\n\nJob Specification:\n{job_spec_content}"
        )
        chat_completion = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {
                    "role": "system", 
                    "content": "You are a helpful assistant."},
                {
            "role": "user", 
            "content": prompt
        }],
        max_tokens=1500,
        temperature=0.7)

        result = chat_completion.choices[0].message.content.strip()
        return parse_highlighting_and_explanations(result)

    except Exception as e:
        logger.error(f"Error with OpenAI API: {str(e)}")
        return f"Error with OpenAI API: {str(e)}"
print(os.getenv("OPENAI_API_KEY"))
