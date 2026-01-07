from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from .models import LoginLog

User = get_user_model()


@receiver(post_save, sender=User)
def create_user_presence(sender, instance, created, **kwargs):
    if created:
        from chatapp.models import UserPresence
        UserPresence.objects.get_or_create(user=instance)


@receiver(post_save, sender=LoginLog)
def log_user_activity(sender, instance, created, **kwargs):
    if created and instance.is_successful:
        # Update user's online status
        from chatapp.models import UserPresence
        presence, created = UserPresence.objects.get_or_create(user=instance.user)
        presence.update_status('online')
