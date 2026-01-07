from django.urls import path
from . import consumers


websocket_urlpatterns = [
    # Assumes you have a ChatConsumer in chatapp/consumers.py
    path('ws/chat/', consumers.ChatConsumer.as_asgi()),
    # Assumes you have a PresenceConsumer in chatapp/consumers.py
    path('ws/presence/', consumers.PresenceConsumer.as_asgi()),
]