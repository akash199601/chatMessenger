from django.db import models
from django.utils import timezone
from authentication.models import User


class SystemStats(models.Model):
    date = models.DateField(unique=True)
    total_users = models.IntegerField(default=0)
    active_users = models.IntegerField(default=0)
    total_messages = models.IntegerField(default=0)
    total_groups = models.IntegerField(default=0)
    total_files_shared = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'system_stats'
        verbose_name = 'System Stats'
        verbose_name_plural = 'System Stats'
        ordering = ['-date']
    
    def __str__(self):
        return f"Stats for {self.date}"


class ActivityLog(models.Model):
    ACTION_CHOICES = [
        ('user_login', 'User Login'),
        ('user_logout', 'User Logout'),
        ('message_sent', 'Message Sent'),
        ('file_uploaded', 'File Uploaded'),
        ('group_created', 'Group Created'),
        ('user_created', 'User Created'),
        ('user_deleted', 'User Deleted'),
        ('group_deleted', 'Group Deleted'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='activities')
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    description = models.TextField()
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'activity_logs'
        verbose_name = 'Activity Log'
        verbose_name_plural = 'Activity Logs'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['user', 'timestamp']),
            models.Index(fields=['action']),
            models.Index(fields=['timestamp']),
        ]
    
    def __str__(self):
        return f"{self.user.full_name} - {self.action} at {self.timestamp}"


class SecurityLog(models.Model):
    EVENT_TYPE_CHOICES = [
        ('failed_login', 'Failed Login'),
        ('multiple_failed_attempts', 'Multiple Failed Attempts'),
        ('suspicious_activity', 'Suspicious Activity'),
        ('file_access_violation', 'File Access Violation'),
        ('unauthorized_access', 'Unauthorized Access'),
        ('otp_abuse', 'OTP Abuse'),
    ]
    
    SEVERITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]
    
    event_type = models.CharField(max_length=30, choices=EVENT_TYPE_CHOICES)
    severity = models.CharField(max_length=10, choices=SEVERITY_CHOICES)
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    mobile_number = models.CharField(max_length=15, blank=True)
    ip_address = models.GenericIPAddressField()
    user_agent = models.TextField(blank=True)
    description = models.TextField()
    is_resolved = models.BooleanField(default=False)
    resolved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='resolved_security_logs')
    resolved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'security_logs'
        verbose_name = 'Security Log'
        verbose_name_plural = 'Security Logs'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['event_type']),
            models.Index(fields=['severity']),
            models.Index(fields=['created_at']),
            models.Index(fields=['is_resolved']),
        ]
    
    def __str__(self):
        return f"{self.event_type} - {self.ip_address} at {self.created_at}"
    
    def resolve(self, admin_user):
        self.is_resolved = True
        self.resolved_by = admin_user
        self.resolved_at = timezone.now()
        self.save()


class SystemConfig(models.Model):
    CONFIG_TYPE_CHOICES = [
        ('general', 'General'),
        ('security', 'Security'),
        ('messaging', 'Messaging'),
        ('file_upload', 'File Upload'),
    ]
    
    config_type = models.CharField(max_length=20, choices=CONFIG_TYPE_CHOICES)
    key = models.CharField(max_length=100)
    value = models.TextField()
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'system_config'
        verbose_name = 'System Config'
        verbose_name_plural = 'System Configs'
        unique_together = ['config_type', 'key']
        ordering = ['config_type', 'key']
    
    def __str__(self):
        return f"{self.config_type}.{self.key} = {self.value}"
