from django.urls import path
from . import views

app_name = 'authentication'

urlpatterns = [
    # API endpoints
    path('api/send-otp/', views.send_otp, name='send_otp'),
    path('api/verify-otp/', views.verify_otp, name='verify_otp'),
    path('api/login/', views.login_with_password, name='login_with_password'),
    path('api/logout/', views.logout_view, name='logout'),
    path('api/profile/', views.profile_view, name='profile'),
    path('api/update-profile/', views.update_profile, name='update_profile'),
    
    # Web views
    path('login/', views.login_page, name='login_page'),
    path('logout/', views.logout_view_web, name='logout_web'),
]
