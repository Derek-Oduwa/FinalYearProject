# resumeapp/tests/test_views.py

from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from resumeapp.models import Resume
import os

User = get_user_model()

class FileUploadTest(TestCase):
    def setUp(self):
        self.client = Client()

    def test_file_upload(self):
        # Construct the path to your test file(s)
        cv_file_path = os.path.join(os.path.dirname(__file__), "test_files", "test_resume.pdf")
        job_spec_file_path = os.path.join(os.path.dirname(__file__), "test_files", "test_job_spec.pdf")
        
        with open(cv_file_path, "rb") as cv_file, open(job_spec_file_path, "rb") as job_spec_file:
            response = self.client.post(
                reverse("resumeapp:post_CV"),
                {
                    "cv-file": cv_file,
                    "job-spec-file": job_spec_file,
                }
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

class PostCVViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="testuser", password="testpass")
        self.client.login(username="testuser", password="testpass")

    def test_file_upload_success(self):
        url = reverse("resumeapp:post_CV")
        # Construct file paths relative to this test file's directory
        base_dir = os.path.dirname(__file__)
        cv_file_path = os.path.join(base_dir, "test_files", "test_resume.pdf")
        job_spec_file_path = os.path.join(base_dir, "test_files", "test_job_spec.pdf")
        
        with open(cv_file_path, "rb") as cv_file, open(job_spec_file_path, "rb") as job_file:
            response = self.client.post(url, data={
                "cv-file": cv_file,
                "job-spec-file": job_file
            })
        self.assertEqual(response.status_code, 302)  # Expecting a redirect to compare results
        self.assertTrue(Resume.objects.filter(user=self.user).exists())

class DownloadCVTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="testuser", password="testpass")
        self.client.login(username="testuser", password="testpass")
        # Create a dummy resume for testing
        self.resume = Resume.objects.create(
            user=self.user,
            file="dummy.pdf",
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
