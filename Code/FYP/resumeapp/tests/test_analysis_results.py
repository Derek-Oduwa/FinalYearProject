from django.test import TestCase, Client
from django.urls import reverse
from resumeapp.models import Resume, AnalysisResult
from django.contrib.auth import get_user_model

User = get_user_model()

class AnalysisResultsViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        # Create a test user and login
        self.user = User.objects.create_user(username="testuser", password="testpass")
        self.client.login(username="testuser", password="testpass")
        # Create a dummy resume for testing
        self.resume = Resume.objects.create(user=self.user, file="dummy.pdf", edited_content="Test resume content")
        # Create a dummy analysis result
        self.analysis = AnalysisResult.objects.create(
            user=self.user,
            resume=self.resume,
            cv_content="Test resume content",
            job_spec_content="Test job specification content",
            matching_keywords="[]",
            keyword_match_percentage=50,
            semantic_similarity=80,
            improvement_suggestions="Test improvement text",
            cv_highlighted="Test resume content",
            job_spec_highlighted="Test job specification content",
            matching_skills="[]",
            missing_skills="[]",
            ai_feedback="Test AI feedback"
        )
    
    def test_analysis_results_view(self):
        response = self.client.get(reverse("resumeapp:analysis_results", kwargs={"result_id": self.analysis.id}))
        self.assertEqual(response.status_code, 200)
        # Check that the feedback (formatted) is in the response
        self.assertContains(response, "Test AI feedback")
