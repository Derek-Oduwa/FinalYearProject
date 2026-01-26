from django.contrib.auth.models import AbstractUser
from django.db import models
from django import forms
from bson import ObjectId
from django.conf import settings
from .utils import extract_text_from_file
# Create your models here.
class User(AbstractUser):
    email = models.EmailField(unique=True)
    profile_picture = models.ImageField(upload_to='profile_pictures/', blank=True, null=True)
    bio = models.TextField(max_length=500, blank=True)
    is_job_seeker = models.BooleanField(default=True)
    location = models.CharField(max_length=100, blank=True, null=True)
    date_of_birth = models.DateField(blank=True, null=True)

    groups = models.ManyToManyField(
        'auth.Group',
        related_name='custom_user_groups',  # Custom related_name
        blank=True
    )
    user_permissions = models.ManyToManyField(
        'auth.Permission',
        related_name='custom_user_permissions',  # Custom related_name
        blank=True
    )

    def __str__(self):
        return self.username

    
class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    profile_picture = models.ImageField(upload_to='profile_pictures/', blank=True)
    bio = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
class UploadedFile(models.Model):
    name = models.CharField(max_length=255, null=True, blank=True)
    file = models.FileField(upload_to='uploads/', null=True, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.name or "Unnamed File"
    
    
def generate_object_id():
    return str(ObjectId())

class Resume(models.Model):
    id = models.CharField(primary_key=True, default=generate_object_id, max_length=24)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    file = models.FileField(upload_to="resumes/",null=True, blank=True)
    edited_content = models.TextField(blank=True, null=True)
    upload_date = models.DateTimeField(auto_now_add=True)
    
    def extract_and_store_content(self):
        """ Extracts and saves formatted content upon file upload. """
        if self.file:
            extracted_text = extract_text_from_file(self.file)
            self.edited_content = extracted_text
            self.save()

    def __str__(self):
        return f"{self.user.username}'s Resume - {self.upload_date.strftime('%Y-%m-%d %H:%M:%S')}"
    

    
class ResumeUpload(forms.ModelForm):
    class Meta:
        model = Resume
        fields = ['file']

class AnalysisResult(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    resume = models.ForeignKey(Resume, on_delete=models.CASCADE)
    cv_content = models.TextField()
    job_spec_content = models.TextField()
    matching_keywords = models.TextField(blank=True)  # You can store as a JSON string if it's a list.
    keyword_match_percentage = models.FloatField(default=0)
    semantic_similarity = models.FloatField(default=0)
    improvement_suggestions = models.TextField(blank=True)
    cv_highlighted = models.TextField(blank=True)
    job_spec_highlighted = models.TextField(blank=True)
    matching_skills = models.TextField(blank=True)  # Stored as comma-separated string, for example.
    missing_skills = models.TextField(blank=True)
    ai_feedback = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"AnalysisResult for {self.user.username} on {self.created_at:%Y-%m-%d}"
