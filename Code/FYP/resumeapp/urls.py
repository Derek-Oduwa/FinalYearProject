from django.urls import path
from . import views


app_name = "resumeapp"

urlpatterns = [
    path('post_CV/', views.post_CV_view, name='post_CV'),
    path('compare_results/', views.compare_results_view, name='compare_results'),
    path('register/', views.register_view, name='register'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('help/', views.help_view, name='help'),
    path('profile/', views.profile_view, name='profile'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('reset_password/', views.reset_password_view, name='reset_password'),
]