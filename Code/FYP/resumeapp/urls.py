from django.urls import path
from . import views

app_name = "resumeapp"

urlpatterns = [
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('custom-login/', views.custom_login_view, name='custom_login'),
    path('profile/', views.profile_view, name='profile'),
    path('edit-profile/', views.edit_profile_view, name='edit_profile'),
    path('post_CV/', views.post_CV_view, name='post_CV'),
    path('compare_results/', views.compare_results_view, name='compare_results'),
    path('help/', views.help_view, name='help'),
    path('settings/', views.settings_view, name='settings'),
    path('mybackground/', views.mybackground_view, name='mybackground'),
    path('blog/', views.blog_view, name='blog'),
    path('blog-details/', views.blog_details_view, name='blog-details'),
    path('reset_password/', views.reset_password_view, name='reset_password'),
    path('analysis-results/<str:result_id>/', views.analysis_results_view, name='analysis_results'),
    path('edit-cv/<str:cv_id>/', views.edit_cv_view, name='edit_cv'),
    path('edit-cv/save/<str:cv_id>/', views.save_edited_cv, name='save_edited_cv'),
    path('save-analysis-result/', views.save_analysis_result, name='save_analysis_result'),
    path('download-edited-cv/<str:cv_id>/<str:file_format>/', views.download_edited_cv_view, name="download_edited_cv"),
    path('cover-letter/', views.generate_cover_letter, name='cover_letter'),
]
