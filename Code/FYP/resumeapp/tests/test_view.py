# resumeapp/tests/test_views.py

from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from resumeapp.models import Resume
from io import BytesIO
from reportlab.pdfgen import canvas
from docx import Document
import shutil
import tempfile

User = get_user_model()

TEMP_MEDIA = tempfile.mkdtemp()


def make_pdf(name, text):
    """Build a small real PDF in memory so tests don't depend on fixture files."""
    buf = BytesIO()
    c = canvas.Canvas(buf)
    c.drawString(100, 750, text)
    c.save()
    return SimpleUploadedFile(name, buf.getvalue(), content_type="application/pdf")

def make_docx(name, text):
    """Build a small real .docx in memory."""
    buf = BytesIO()
    doc = Document()
    doc.add_paragraph(text)
    doc.save(buf)
    return SimpleUploadedFile(
        name,
        buf.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class FileUploadTest(TestCase):
    def setUp(self):
        self.client = Client()

    def test_file_upload(self):
        cv_file = make_pdf("test_resume.pdf", "Python developer with Django experience")
        job_spec_file = make_pdf("test_job_spec.pdf", "Looking for a Python Django developer")
        response = self.client.post(
            reverse("resumeapp:post_CV"),
            {"cv-file": cv_file, "job-spec-file": job_spec_file},
        )
        # Check that the response redirects (typically to compare_results)
        self.assertEqual(response.status_code, 302)

class RegistrationViewTest(TestCase):
    def setUp(self):
        self.client = Client()

    def test_registration_success(self):
        url = reverse("resumeapp:register")
        data = {
            "username": "newuser",
            "password1": "strongpassword123",
            "password2": "strongpassword123",
            "email": "newuser@example.com"
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 302)  # Expecting a redirect
        self.assertTrue(User.objects.filter(username="newuser").exists())

    def test_registration_failure(self):
        url = reverse("resumeapp:register")
        data = {
            "username": "newuser",
            "password1": "short",
            "password2": "short",
            "email": "invalid-email"
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 200)

@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class PostCVViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="testuser", password="testpass")
        self.client.login(username="testuser", password="testpass")

    def test_file_upload_success(self):
        url = reverse("resumeapp:post_CV")
        cv_file = make_pdf("test_resume.pdf", "Python developer with Django experience")
        job_file = make_pdf("test_job_spec.pdf", "Looking for a Python Django developer")
        response = self.client.post(url, data={
            "cv-file": cv_file,
            "job-spec-file": job_file,
        })
        self.assertEqual(response.status_code, 302)  # Expecting a redirect to compare results
        self.assertTrue(Resume.objects.filter(user=self.user).exists())

@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class DownloadCVTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="testuser", password="testpass")
        self.client.login(username="testuser", password="testpass")
        # Create a dummy resume for testing
        self.resume = Resume.objects.create(
            user=self.user,
            file=make_docx("dummy.docx", "Dummy CV"),
            edited_content="Dummy content for testing"
        )

    def test_download_docx(self):
        url = reverse("resumeapp:download_edited_cv", kwargs={"cv_id": self.resume.id, "file_format": "docx"})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get('Content-Type'), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
        self.assertIn(".docx", response.get("Content-Disposition"))

    def test_download_pdf(self):
        url = reverse("resumeapp:download_edited_cv", kwargs={"cv_id": self.resume.id, "file_format": "pdf"})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get('Content-Type'), "application/pdf")
        self.assertIn(".pdf", response.get("Content-Disposition"))

    def test_download_txt(self):
        url = reverse("resumeapp:download_edited_cv", kwargs={"cv_id": self.resume.id, "file_format": "txt"})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get('Content-Type'), "text/plain")
        self.assertIn(".txt", response.get("Content-Disposition"))


def tearDownModule():
    shutil.rmtree(TEMP_MEDIA, ignore_errors=True)
