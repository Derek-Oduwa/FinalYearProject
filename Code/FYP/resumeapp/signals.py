from django.contrib.auth.signals import user_logged_in
from django.contrib.auth.models import update_last_login
from django.dispatch import receiver
from django.utils import timezone
from django.conf import settings
from django.db.models.signals import post_save
from .models import Profile


# ✅ Custom last login timestamp updater
def custom_update_last_login(sender, user, **kwargs):
    user.last_login = timezone.now()
    user.save()


# Disconnect Django's default last login updater to use our custom one
user_logged_in.disconnect(update_last_login)
user_logged_in.connect(custom_update_last_login)


# ✅ Automatically create or fix a user's profile when user is saved
@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_or_update_user_profile(sender, instance, created, **kwargs):
    if created:
        # Get or create to prevent duplicate profiles
        Profile.objects.get_or_create(user=instance)
        print(f"✅ Created profile for {instance.username}")
    else:
        profiles = Profile.objects.filter(user=instance)
        if profiles.count() > 1:
            print(f"⚠️ Fixing duplicate profiles for {instance.username}")
            # Keep only the latest created
            primary = profiles.order_by('-created_at').first()
            profiles.exclude(pk=primary.pk).delete()

        # Ensure the profile is saved if it exists
        if hasattr(instance, 'profile'):
            instance.profile.save()
