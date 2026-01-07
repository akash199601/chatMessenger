import os
from django.db import models
from django.conf import settings
from django.utils import timezone
from authentication.models import User


class Group(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    group_picture = models.ImageField(upload_to='group_pics/', blank=True, null=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_groups')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        db_table = 'groups'
        verbose_name = 'Group'
        verbose_name_plural = 'Groups'
        ordering = ['-created_at']
    
    def __str__(self):
        return self.name
    
    @property
    def member_count(self):
        return self.members.count()


class GroupMember(models.Model):
    ROLE_CHOICES = [
        ('admin', 'Admin'),
        ('member', 'Member'),
    ]
    
    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name='members')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='group_memberships')
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='member')
    joined_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        db_table = 'group_members'
        verbose_name = 'Group Member'
        verbose_name_plural = 'Group Members'
        unique_together = ['group', 'user']
        ordering = ['role', 'joined_at']
    
    def __str__(self):
        return f"{self.user.full_name} - {self.group.name} ({self.role})"


class Message(models.Model):
    MESSAGE_TYPE_CHOICES = [
        ('text', 'Text'),
        ('file', 'File'),
        ('image', 'Image'),
        ('video', 'Video'),
        ('audio', 'Audio'),
    ]
    
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    receiver = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_messages', null=True, blank=True)
    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name='messages', null=True, blank=True)
    message_type = models.CharField(max_length=10, choices=MESSAGE_TYPE_CHOICES, default='text')
    content = models.TextField(blank=True)
    file = models.FileField(upload_to='chat_files/', null=True, blank=True)
    file_name = models.CharField(max_length=255, blank=True)
    file_size = models.IntegerField(null=True, blank=True)
    is_deleted = models.BooleanField(default=False)
    is_read = models.BooleanField(default=False)
    edited_at = models.DateTimeField(null=True, blank=True)
    deleted_for_sender = models.BooleanField(default=False)
    deleted_for_all = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'messages'
        verbose_name = 'Message'
        verbose_name_plural = 'Messages'
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['sender', 'receiver']),
            models.Index(fields=['group']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        if self.receiver:
            return f"{self.sender.full_name} -> {self.receiver.full_name}: {self.content[:50]}"
        else:
            return f"{self.sender.full_name} -> {self.group.name}: {self.content[:50]}"
    
    @property
    def chat_type(self):
        return 'private' if self.receiver else 'group'
    
    @property
    def chat_partner(self):
        if self.receiver:
            return self.receiver
        else:
            return self.group


class MessageStatus(models.Model):
    STATUS_CHOICES = [
        ('sent', 'Sent'),
        ('delivered', 'Delivered'),
        ('read', 'Read'),
    ]
    
    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name='status_updates')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES)
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'message_status'
        verbose_name = 'Message Status'
        verbose_name_plural = 'Message Statuses'
        unique_together = ['message', 'user', 'status']
        ordering = ['timestamp']
    
    def __str__(self):
        return f"{self.message.id} - {self.user.full_name} - {self.status}"


class ChatFile(models.Model):
    file = models.FileField(upload_to='chat_files/')
    original_name = models.CharField(max_length=255)
    file_type = models.CharField(max_length=100)
    file_size = models.IntegerField()
    uploaded_by = models.ForeignKey(User, on_delete=models.CASCADE)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'chat_files'
        verbose_name = 'Chat File'
        verbose_name_plural = 'Chat Files'
        ordering = ['-uploaded_at']
    
    def __str__(self):
        return f"{self.original_name} by {self.uploaded_by.full_name}"
    
    @property
    def file_extension(self):
        return os.path.splitext(self.original_name)[1].lower()
    
    @property
    def is_image(self):
        return self.file_type.startswith('image/')
    
    @property
    def formatted_size(self):
        if self.file_size < 1024:
            return f"{self.file_size} B"
        elif self.file_size < 1024 * 1024:
            return f"{self.file_size / 1024:.1f} KB"
        else:
            return f"{self.file_size / (1024 * 1024):.1f} MB"


class UserPresence(models.Model):
    STATUS_CHOICES = [
        ('online', 'Online'),
        ('away', 'Away'),
        ('offline', 'Offline'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='presence')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='offline')
    last_seen = models.DateTimeField(null=True, blank=True)
    last_activity = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'user_presence'
        verbose_name = 'User Presence'
        verbose_name_plural = 'User Presences'
    
    def __str__(self):
        return f"{self.user.full_name} - {self.status}"
    
    def update_status(self, status):
        self.status = status
        self.last_activity = timezone.now()
        if status == 'offline':
            self.last_seen = timezone.now()
        self.save()
