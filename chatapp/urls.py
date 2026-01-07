from django.urls import path
from . import views

app_name = 'chatapp'

urlpatterns = [
    # API endpoints
    path('api/users/', views.user_list, name='user_list'),
    path('api/chats/', views.chat_list, name='chat_list'),
    path('api/messages/', views.message_list, name='message_list'),
    path('api/send-message/', views.send_message, name='send_message'),
    path('api/messages/<int:message_id>/edit/', views.edit_message, name='edit_message'),
    path('api/messages/<int:message_id>/delete/', views.delete_message, name='delete_message'),
    path('api/upload-file/', views.upload_file, name='upload_file'),
    path('api/groups/', views.group_list, name='group_list'),
    path('api/groups/create/', views.create_group, name='create_group'),
    path('api/groups/<int:group_id>/', views.group_detail, name='group_detail'),
    path('api/groups/<int:group_id>/add-members/', views.add_group_members, name='add_group_members'),
    path('api/online-users/', views.online_users, name='online_users'),
    path('api/update-presence/', views.update_presence, name='update_presence'),
    
    # Web views
    path('', views.chat_interface, name='chat_interface'),
]
