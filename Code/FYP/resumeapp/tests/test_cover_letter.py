from unittest.mock import patch, MagicMock

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()

FORM_DATA = {
    "position_title": "Junior Python Developer",
    "company_name": "Acme Ltd",
    "cv_content": "Python, Django, SQL. Final year project: AI resume analyser.",
    "job_description": "We need a Python developer with Django experience.",
}


class CoverLetterViewTest(TestCase):
    def setUp(self):
        self.url = reverse("resumeapp:cover_letter")
        self.user = User.objects.create_user(username="testuser", password="testpass")

    def test_requires_login(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)
        response = self.client.post(self.url, FORM_DATA)
        self.assertEqual(response.status_code, 302)

    def test_get_shows_form(self):
        self.client.login(username="testuser", password="testpass")
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "resumeapp/cover_letter_form.html")

    @patch("resumeapp.views.client")
    def test_post_generates_cover_letter(self, mock_client):
        mock_client.models.generate_content.return_value = MagicMock(
            text="Dear Hiring Manager, this is a mock cover letter."
        )
        self.client.login(username="testuser", password="testpass")
        response = self.client.post(self.url, FORM_DATA)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "resumeapp/cover_letter_result.html")
        self.assertContains(response, "mock cover letter")
        self.assertContains(response, "Acme Ltd")

        # The prompt sent to Gemini should include the user's inputs
        kwargs = mock_client.models.generate_content.call_args.kwargs
        self.assertIn("Junior Python Developer", kwargs["contents"])
        self.assertIn("Acme Ltd", kwargs["contents"])
        self.assertIn("Django", kwargs["contents"])

    @patch("time.sleep")
    @patch("resumeapp.views.client")
    def test_post_handles_api_error(self, mock_client, mock_sleep):
        mock_client.models.generate_content.side_effect = Exception("429 RESOURCE_EXHAUSTED")
        self.client.login(username="testuser", password="testpass")
        response = self.client.post(self.url, FORM_DATA)

        # Page still renders instead of crashing with a 500
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "couldn&#x27;t generate your cover letter")
        # Raw API error details must not leak to the user
        self.assertNotContains(response, "RESOURCE_EXHAUSTED")
