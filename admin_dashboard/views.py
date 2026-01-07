from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.db.models import Count, Q
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from authentication.models import User, LoginLog
from chatapp.models import Message, Group, ChatFile
from .models import SystemStats, ActivityLog, SecurityLog


@login_required
def dashboard(request):
    # Get dashboard stats
    total_users = User.objects.count()
    active_users = User.objects.filter(is_online=True).count()
    total_groups = Group.objects.count()
    total_messages = Message.objects.count()
    total_files = ChatFile.objects.count()
    
    # Recent activities
    recent_activities = ActivityLog.objects.select_related('user').order_by('-timestamp')[:10]
    
    # Recent security events
    recent_security = SecurityLog.objects.filter(is_resolved=False).order_by('-created_at')[:5]
    
    context = {
        'total_users': total_users,
        'active_users': active_users,
        'total_groups': total_groups,
        'total_messages': total_messages,
        'total_files': total_files,
        'recent_activities': recent_activities,
        'recent_security': recent_security,
    }
    
    return render(request, 'admin_dashboard/dashboard.html', context)


@login_required
def user_management(request):
    users = User.objects.all().order_by('-date_joined')
    
    # Search functionality
    search = request.GET.get('search', '')
    if search:
        users = users.filter(
            Q(first_name__icontains=search) |
            Q(last_name__icontains=search) |
            Q(mobile_number__icontains=search) |
            Q(email__icontains=search)
        )
    
    # Pagination
    from django.core.paginator import Paginator
    paginator = Paginator(users, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'search': search,
    }
    
    return render(request, 'admin_dashboard/user_management.html', context)


@login_required
def group_management(request):
    groups = Group.objects.all().order_by('-created_at')
    
    # Search functionality
    search = request.GET.get('search', '')
    if search:
        groups = groups.filter(name__icontains=search)
    
    # Pagination
    from django.core.paginator import Paginator
    paginator = Paginator(groups, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'search': search,
    }
    
    return render(request, 'admin_dashboard/group_management.html', context)


@login_required
def message_logs(request):
    messages = Message.objects.select_related('sender', 'receiver', 'group').order_by('-created_at')
    
    # Filters
    search = request.GET.get('search', '')
    message_type = request.GET.get('type', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    
    if search:
        messages = messages.filter(content__icontains=search)
    
    if message_type:
        messages = messages.filter(message_type=message_type)
    
    if date_from:
        messages = messages.filter(created_at__date__gte=date_from)
    
    if date_to:
        messages = messages.filter(created_at__date__lte=date_to)
    
    # Pagination
    from django.core.paginator import Paginator
    paginator = Paginator(messages, 50)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'search': search,
        'message_type': message_type,
        'date_from': date_from,
        'date_to': date_to,
    }
    
    return render(request, 'admin_dashboard/message_logs.html', context)


@login_required
def file_logs(request):
    files = ChatFile.objects.select_related('uploaded_by').order_by('-uploaded_at')
    
    # Search functionality
    search = request.GET.get('search', '')
    if search:
        files = files.filter(original_name__icontains=search)
    
    # Pagination
    from django.core.paginator import Paginator
    paginator = Paginator(files, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'search': search,
    }
    
    return render(request, 'admin_dashboard/file_logs.html', context)


@login_required
def security_logs(request):
    logs = SecurityLog.objects.select_related('user', 'resolved_by').order_by('-created_at')
    
    # Filters
    event_type = request.GET.get('event_type', '')
    severity = request.GET.get('severity', '')
    is_resolved = request.GET.get('resolved', '')
    
    if event_type:
        logs = logs.filter(event_type=event_type)
    
    if severity:
        logs = logs.filter(severity=severity)
    
    if is_resolved:
        logs = logs.filter(is_resolved=is_resolved == 'true')
    
    # Pagination
    from django.core.paginator import Paginator
    paginator = Paginator(logs, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'event_type': event_type,
        'severity': severity,
        'resolved': is_resolved,
    }
    
    return render(request, 'admin_dashboard/security_logs.html', context)


@login_required
def system_settings(request):
    if request.method == 'POST':
        # Handle settings update
        for key, value in request.POST.items():
            if key.startswith('setting_'):
                setting_key = key[8:]  # Remove 'setting_' prefix
                from .models import SystemConfig
                config, created = SystemConfig.objects.get_or_create(
                    key=setting_key,
                    defaults={'value': value, 'config_type': 'general'}
                )
                if not created:
                    config.value = value
                    config.save()
    
    # Get current settings
    from .models import SystemConfig
    settings = SystemConfig.objects.filter(is_active=True).order_by('config_type', 'key')
    
    context = {
        'settings': settings,
    }
    
    return render(request, 'admin_dashboard/system_settings.html', context)
