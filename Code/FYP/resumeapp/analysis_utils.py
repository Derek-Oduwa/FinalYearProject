import os
import pytesseract
import spacy
import mimetypes
import re
import logging
import html
from io import BytesIO
from reportlab.pdfgen import canvas
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required
from .models import AnalysisResult
import google.generativeai as genai
from docx import Document
from xhtml2pdf import pisa
from bs4 import BeautifulSoup, NavigableString
from docx.shared import Pt
from dotenv import load_dotenv
load_dotenv()

# Load spaCy NLP model (using the large model for better quality)
nlp = spacy.load("en_core_web_lg")

logger = logging.getLogger(__name__)

# Set up GenAI client using API key from environment variables
API_KEY = os.getenv("API_KEY")
if not API_KEY:
    raise ValueError("API_KEY not found in environment variables.")
genai.configure(api_key=API_KEY)
model = genai.GenerativeModel('gemini-pro')  # Or 'gemini-1.5-pro'


# Set path for Tesseract OCR
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# Define allowed extensions and MIME types for validation
ALLOWED_EXTENSIONS = {'.pdf', '.docx', '.txt'}
ALLOWED_MIME_TYPES = {
    'application/pdf',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'text/plain'
}

def remove_asterisks(text):
    """
    Removes asterisks from the text.
    """
    return text.replace("*", "").strip()

def analyse_text_with_spacy(text):
    """
    Analyses resume text using spaCy and regex to extract contact info,
    skills, and work experience from the uploaded resume.
    """
    doc = nlp(text)
    entities = {"contact_info": {}, "skills": [], "experience": []}

    # Extract emails and phone numbers
    emails = re.findall(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+', text)
    phones = re.findall(r'\+?\d[\d\s\-]{8,}\d', text)
    if emails: entities["contact_info"]["emails"] = list(set(emails))
    if phones: entities["contact_info"]["phones"] = list(set(phones))

    # Extract skills using noun chunks
    for chunk in doc.noun_chunks:
        entities["skills"].append(chunk.text.lower())

    # Look for a block of text under an "experience" section
    if "experience" in text.lower():
        exp_section = text.lower().split("experience", 1)[1]
        entities["experience"].append(exp_section.strip())

    # Extract named entities like organisations and dates
    for ent in doc.ents:
        if ent.label_ in ["ORG", "DATE", "GPE", "WORK_OF_ART"]:
            entities["experience"].append(ent.text)

    entities["skills"] = list(set(entities["skills"]))
    entities["experience"] = list(set(entities["experience"]))
    return entities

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

def highlight_keywords(text, keywords):
    """
    Wraps matching keywords in the text with <mark> tags using a case-insensitive regex.
    """
    for kw in keywords:
        pattern = re.compile(r'\b(' + re.escape(kw) + r')\b', re.IGNORECASE)
        text = pattern.sub(lambda m: f"<mark>{m.group(1)}</mark>", text)
    return text


def strip_html(text):
    # Remove all tags like <something>, plus any leftover angle brackets or slashes
    text = re.sub(r'<[^>]*>', '', text)   # remove full tags
    text = re.sub(r'[<>/]+', '', text)    # remove leftover <, >, /
    return text.strip()


def parse_ai_feedback_to_list(text):
    lines = text.strip().split("\n")
    return "<ul>" + "".join(f"<li>{line.strip()}</li>" for line in lines if line.strip()) + "</ul>"

def clean_html(html_content):
    """
    Converts HTML to plain text by stripping out tags but keeping line breaks.
    """
    text = re.sub(r'<br\s*/?>', '\n', html_content)  # Convert <br> tags to new lines
    text = re.sub(r'<[^>]+>', '', text)  # Remove all other HTML tags
    return html.unescape(text).strip()  # Unescape HTML entities (like &amp; to &)


def save_text_as_docx(text):
    """
    Saves the provided plain text as a DOCX file in memory.
    Returns a BytesIO object for Django to send as a download.
    """
    doc = Document()

    for paragraph in text.split("\n"):
        doc.add_paragraph(paragraph)

    # Save to memory instead of file system
    file_stream = BytesIO()
    doc.save(file_stream)
    file_stream.seek(0)  # Reset pointer to beginning

    return file_stream
    

def generate_docx(html_content):
    """
    Converts HTML content into a formatted DOCX file with better structure and styling.
    """
    doc = Document()
    soup = BeautifulSoup(html_content, "html.parser")

    for element in soup.body or soup:  # In case there's no <body> tag
        if element.name in ["h1", "h2", "h3", "h4", "h5"]:
            paragraph = doc.add_heading(element.get_text(), int(element.name[1]))
        elif element.name == "ul":
            for li in element.find_all("li"):
                doc.add_paragraph(li.get_text(), style='ListBullet')
        elif element.name == "ol":
            for li in element.find_all("li"):
                doc.add_paragraph(li.get_text(), style='ListNumber')
        elif element.name == "p":
            paragraph = doc.add_paragraph()
            for content in element.contents:
                run = paragraph.add_run(str(content))
                if content.name == "b" or content.name == "strong":
                    run.bold = True
                if content.name == "i" or content.name == "em":
                    run.italic = True
                run.font.size = Pt(11)  # Optional: Set font size
        elif isinstance(element, str):
            doc.add_paragraph(element.strip())

    doc_io = BytesIO()
    doc.save(doc_io)
    doc_io.seek(0)
    return doc_io
    
def generate_pdf(html_content):
    """
    Converts HTML to a PDF file.
    """
    file_io = BytesIO()
    pisa.CreatePDF(html_content, dest=file_io)
    file_io.seek(0)
    return file_io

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
