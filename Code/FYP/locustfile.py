from locust import HttpUser, task, between
import os

class ResumePerformanceUser(HttpUser):
    host = "http://127.0.0.1:8000"  # Ensure this matches your Django server
    wait_time = between(1, 3)  # Simulate users waiting 1-3 seconds between actions

    @task(3)
    def view_dashboard(self):
        # Simulate user visiting the dashboard
        self.client.get("/resumeapp/dashboard")

    @task(2)
    def upload_cv(self):
        # Simulate file upload
        base_path = os.path.join(os.path.dirname(__file__), "test_files")
        cv_file_path = os.path.join(base_path, "test_resume.pdf")
        job_spec_file_path = os.path.join(base_path, "test_job_spec.pdf")
        if os.path.exists(cv_file_path) and os.path.exists(job_spec_file_path):
            files = {
                "cv-file": ("test_resume.pdf", open(cv_file_path, "rb"), "application/pdf"),
                "job-spec-file": ("test_job_spec.pdf", open(job_spec_file_path, "rb"), "application/pdf"),
            }
            self.client.post("/resumeapp/post_CV/", files=files)
        else:
            print("Test files not found.")

    @task(1)
    def download_analysis_docx(self):
        # Simulate downloading an analysis report in DOCX format.
        # Make sure to replace 'dummy_resume_id' with a valid ID from your test records.
        dummy_resume_id = "dummy_resume_id"  
        self.client.get(f"/resumeapp/download_edited_cv/{dummy_resume_id}/docx")

    @task(1)
    def save_analysis(self):
        # Simulate saving analysis data.
        # These values are dummy and should correspond to what your form expects.
        data = {
            "cv_content": "Dummy CV content",
            "job_spec_content": "Dummy job specification content",
        }
        self.client.post("/resumeapp/save_analysis_result/", data=data)
