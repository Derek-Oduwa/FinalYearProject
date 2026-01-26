# resumeapp/forms.py
from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .models import Profile

CustomUser = get_user_model()

class CustomUserCreationForm(UserCreationForm):
    class Meta:
        model = CustomUser
        fields = ("username", "email")  # add any additional fields as needed
        
class CustomAuthenticationForm(AuthenticationForm):
    class Meta:
        model = CustomUser
        fields = ("username", "password")

class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ['profile_picture', 'bio']
        
    def save(self, commit=True):
        profile = super().save(commit=False)
        # Check if the user wants to remove the profile picture
        if self.cleaned_data.get('remove_picture'):
            profile.profile_picture.delete(save=False)
            profile.profile_picture = None
        if commit:
            profile.save()
        return profile