# resumeapp/tests/test_analysis_utils.py

from django.test import TestCase, Client
from resumeapp.analysis_utils import strip_html, highlight_keywords
from django.urls import reverse
from django.contrib.auth import get_user_model
import re

class AnalysisUtilsTest(TestCase):

    def test_strip_html_removes_tags(self):
        # Given HTML text with extra tags
        html_text = "<p>Hello <b>World</b></p>"
        expected = "Hello World"
        self.assertEqual(strip_html(html_text), expected)

    def test_highlight_keywords_wraps_terms(self):
        text = "This resume shows excellent communication and teamwork."
        keywords = {"excellent", "teamwork"}
        highlighted = highlight_keywords(text, keywords)
        # Check that the keywords are wrapped with <mark> tags
        self.assertTrue("<mark>excellent</mark>" in highlighted)
        self.assertTrue("<mark>teamwork</mark>" in highlighted)
    

User = get_user_model()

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