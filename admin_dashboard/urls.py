from django.urls import path
from . import views

app_name = 'admin_dashboard'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('users/', views.user_management, name='user_management'),
    path('groups/', views.group_management, name='group_management'),
    path('messages/', views.message_logs, name='message_logs'),
    path('files/', views.file_logs, name='file_logs'),
    path('security/', views.security_logs, name='security_logs'),
    path('settings/', views.system_settings, name='system_settings'),
]
