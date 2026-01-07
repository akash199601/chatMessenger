import os
from django.conf import settings
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse, Http404
from django.db.models import Q, F, Max, Count
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from .models import Group, GroupMember, Message, MessageStatus, ChatFile, UserPresence
from .serializers import (
    UserSerializer, GroupSerializer, MessageSerializer, MessageCreateSerializer,
    MessageUpdateSerializer, ChatFileSerializer, UserPresenceSerializer, ChatListSerializer, GroupChatListSerializer
)
from authentication.models import User


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def user_list(request):
    search = request.GET.get('search', '')
    users = User.objects.filter(
        Q(mobile_number__icontains=search) |
        Q(first_name__icontains=search) |
        Q(last_name__icontains=search)
    ).exclude(id=request.user.id).order_by('first_name')
    
    serializer = UserSerializer(users, many=True, context={'request': request})
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def chat_list(request):
    # Get private chats
    private_chats = Message.objects.filter(
        Q(sender=request.user) | Q(receiver=request.user),
        receiver__isnull=False
    ).values(
        'sender_id', 'receiver_id'
    ).annotate(
        last_message_time=Max('created_at'),
        unread_count=Count('id', filter=Q(receiver=request.user, status_updates__status='sent'))
    ).order_by('-last_message_time')
    
    chat_data = []
    for chat in private_chats:
        other_user_id = chat['receiver_id'] if chat['sender_id'] == request.user.id else chat['sender_id']
        other_user = User.objects.get(id=other_user_id)
        
        last_message = Message.objects.filter(
            (Q(sender=request.user) & Q(receiver=other_user)) |
            (Q(sender=other_user) & Q(receiver=request.user))
        ).order_by('-created_at').first()
        
        chat_data.append({
            'id': other_user.id,
            'type': 'private',
            'name': other_user.full_name,
            'profile_picture': other_user.profile_picture.url if other_user.profile_picture else None,
            'last_message': last_message.content if last_message else '',
            'last_message_time': last_message.created_at if last_message else None,
            'unread_count': Message.objects.filter(
                sender=other_user, receiver=request.user, 
                status_updates__status='sent'
            ).count()
        })
    
    # Get group chats
    group_chats = GroupMember.objects.filter(
        user=request.user, is_active=True
    ).select_related('group').annotate(
        last_message_time=Max('group__messages__created_at')
    ).order_by('-last_message_time')
    
    for membership in group_chats:
        group = membership.group
        last_message = group.messages.order_by('-created_at').first()
        
        chat_data.append({
            'id': group.id,
            'type': 'group',
            'name': group.name,
            'profile_picture': group.group_picture.url if group.group_picture else None,
            'last_message': last_message.content if last_message else '',
            'last_message_time': last_message.created_at if last_message else None,
            'unread_count': 0  # TODO: Implement group message unread count
        })
    
    # Sort by last message time
    chat_data.sort(key=lambda x: x['last_message_time'] or '', reverse=True)
    
    return Response(chat_data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def message_list(request):
    chat_type = request.GET.get('type')  # 'private' or 'group'
    chat_id = request.GET.get('chat_id')
    
    if not chat_type or not chat_id:
        return Response({'error': 'Chat type and ID are required'}, status=status.HTTP_400_BAD_REQUEST)
    
    paginator = PageNumberPagination()
    paginator.page_size = 50
    
    if chat_type == 'private':
        other_user = get_object_or_404(User, id=chat_id)
        messages = Message.objects.filter(
            (Q(sender=request.user) & Q(receiver=other_user)) |
            (Q(sender=other_user) & Q(receiver=request.user))
        ).exclude(
            # Exclude messages deleted for everyone
            Q(deleted_for_all=True) |
            # Exclude messages deleted for sender (only for sender's view)
            Q(deleted_for_sender=True, sender=request.user)
        ).order_by('created_at')
        
        # Mark messages as read
        Message.objects.filter(
            sender=other_user, receiver=request.user
        ).exclude(
            status_updates__user=request.user, status_updates__status='read'
        ).update(is_read=True)
        
    elif chat_type == 'group':
        group = get_object_or_404(Group, id=chat_id)
        if not GroupMember.objects.filter(group=group, user=request.user, is_active=True).exists():
            return Response({'error': 'Not a member of this group'}, status=status.HTTP_403_FORBIDDEN)
        
        messages = group.messages.exclude(
            # Exclude messages deleted for everyone
            Q(deleted_for_all=True) |
            # Exclude messages deleted for sender (only for sender's view)
            Q(deleted_for_sender=True, sender=request.user)
        ).order_by('created_at')
    else:
        return Response({'error': 'Invalid chat type'}, status=status.HTTP_400_BAD_REQUEST)
    
    result_page = paginator.paginate_queryset(messages, request)
    serializer = MessageSerializer(result_page, many=True, context={'request': request})
    return paginator.get_paginated_response(serializer.data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def send_message(request):
    # Handle both regular POST data and multipart form data
    data = request.data.copy() if hasattr(request.data, 'copy') else request.data
    
    serializer = MessageCreateSerializer(data=data)
    if serializer.is_valid():
        message = serializer.save(sender=request.user)
        
        # Set file details if file uploaded
        if message.file:
            message.file_name = message.file.name
            message.file_size = message.file.size
            message.save()
        
        # Create message status for sent
        MessageStatus.objects.create(
            message=message,
            user=request.user,
            status='sent'
        )
        
        # Create delivered status for receiver
        if message.receiver:
            MessageStatus.objects.create(
                message=message,
                user=message.receiver,
                status='delivered'
            )
        
        # Send WebSocket notification
        try:
            from channels.layers import get_channel_layer
            from asgiref.sync import async_to_sync
            
            channel_layer = get_channel_layer()
            
            if message.receiver:
                # Private message
                async_to_sync(channel_layer.group_send)(
                    f"user_{message.receiver.id}",
                    {
                        'type': 'new_message',
                        'message': MessageSerializer(message, context={'request': request}).data
                    }
                )
            elif message.group:
                # Group message
                members = GroupMember.objects.filter(
                    group=message.group, is_active=True
                ).exclude(user=request.user)
                
                for member in members:
                    async_to_sync(channel_layer.group_send)(
                        f"user_{member.user.id}",
                        {
                            'type': 'new_message',
                            'message': MessageSerializer(message, context={'request': request}).data
                        }
                    )
        except Exception as e:
            # Ignore WebSocket errors for now
            pass
        
        return Response(
            MessageSerializer(message, context={'request': request}).data,
            status=status.HTTP_201_CREATED
        )
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def edit_message(request, message_id):
    try:
        message = Message.objects.get(id=message_id)
    except Message.DoesNotExist:
        return Response({'error': 'Message not found'}, status=status.HTTP_404_NOT_FOUND)
    
    serializer = MessageUpdateSerializer(message, data=request.data, context={'request': request})
    if serializer.is_valid():
        updated_message = serializer.save()
        
        # Send WebSocket notification for message edit
        try:
            from channels.layers import get_channel_layer
            from asgiref.sync import async_to_sync
            
            channel_layer = get_channel_layer()
            
            if message.receiver:
                # Private message
                async_to_sync(channel_layer.group_send)(
                    f"user_{message.receiver.id}",
                    {
                        'type': 'message_edited',
                        'message': MessageSerializer(updated_message, context={'request': request}).data
                    }
                )
                # Also notify sender
                if message.sender != request.user:
                    async_to_sync(channel_layer.group_send)(
                        f"user_{message.sender.id}",
                        {
                            'type': 'message_edited',
                            'message': MessageSerializer(updated_message, context={'request': request}).data
                        }
                    )
            elif message.group:
                # Group message
                members = GroupMember.objects.filter(
                    group=message.group, is_active=True
                )
                
                for member in members:
                    async_to_sync(channel_layer.group_send)(
                        f"user_{member.user.id}",
                        {
                            'type': 'message_edited',
                            'message': MessageSerializer(updated_message, context={'request': request}).data
                        }
                    )
        except Exception as e:
            pass
        
        return Response(
            MessageSerializer(updated_message, context={'request': request}).data,
            status=status.HTTP_200_OK
        )
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_message(request, message_id):
    try:
        message = Message.objects.get(id=message_id)
    except Message.DoesNotExist:
        return Response({'error': 'Message not found'}, status=status.HTTP_404_NOT_FOUND)
    
    delete_type = request.data.get('delete_type', 'for_me')  # 'for_me' or 'for_everyone'
    
    # Check if user is the sender
    if message.sender != request.user:
        return Response({'error': 'You can only delete your own messages'}, status=status.HTTP_403_FORBIDDEN)
    
    if delete_type == 'for_everyone':
        # Check if within 24-hour window
        from django.utils import timezone
        time_diff = timezone.now() - message.created_at
        if time_diff.total_seconds() > 86400:  # 24 hours
            return Response({'error': 'Messages can only be deleted for everyone within 24 hours'}, status=status.HTTP_400_BAD_REQUEST)
        
        message.deleted_for_all = True
        message.save()
        
        # Send WebSocket notification for message deletion
        try:
            from channels.layers import get_channel_layer
            from asgiref.sync import async_to_sync
            
            channel_layer = get_channel_layer()
            
            if message.receiver:
                # Private message
                async_to_sync(channel_layer.group_send)(
                    f"user_{message.receiver.id}",
                    {
                        'type': 'message_deleted',
                        'message_id': message.id,
                        'delete_type': 'for_everyone'
                    }
                )
                # Also notify sender
                async_to_sync(channel_layer.group_send)(
                    f"user_{message.sender.id}",
                    {
                        'type': 'message_deleted',
                        'message_id': message.id,
                        'delete_type': 'for_everyone'
                    }
                )
            elif message.group:
                # Group message
                members = GroupMember.objects.filter(
                    group=message.group, is_active=True
                )
                
                for member in members:
                    async_to_sync(channel_layer.group_send)(
                        f"user_{member.user.id}",
                        {
                            'type': 'message_deleted',
                            'message_id': message.id,
                            'delete_type': 'for_everyone'
                        }
                    )
        except Exception as e:
            pass
        
    elif delete_type == 'for_me':
        message.deleted_for_sender = True
        message.save()
        
        # For delete for me, we don't need WebSocket notifications
        # as it's only visible to the sender
    
    return Response({'message': 'Message deleted successfully'}, status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def upload_file(request):
    if 'file' not in request.FILES:
        return Response({'error': 'No file provided'}, status=status.HTTP_400_BAD_REQUEST)
    
    file = request.FILES['file']
    
    # Validate file type
    if file.content_type not in settings.ALLOWED_FILE_TYPES:
        return Response({'error': 'File type not allowed'}, status=status.HTTP_400_BAD_REQUEST)
    
    # Validate file size
    if file.size > settings.MAX_FILE_SIZE:
        return Response({'error': 'File too large'}, status=status.HTTP_400_BAD_REQUEST)
    
    chat_file = ChatFile.objects.create(
        file=file,
        original_name=file.name,
        file_type=file.content_type,
        file_size=file.size,
        uploaded_by=request.user
    )
    
    serializer = ChatFileSerializer(chat_file, context={'request': request})
    return Response(serializer.data, status=status.HTTP_201_CREATED)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def group_list(request):
    groups = GroupMember.objects.filter(
        user=request.user, is_active=True
    ).select_related('group').order_by('-joined_at')
    
    group_data = []
    for membership in groups:
        group = membership.group
        group_data.append({
            'id': group.id,
            'name': group.name,
            'description': group.description,
            'group_picture': group.group_picture.url if group.group_picture else None,
            'member_count': group.members.filter(is_active=True).count(),
            'role': membership.role,
            'created_at': group.created_at
        })
    
    return Response(group_data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_group(request):
    name = request.data.get('name')
    description = request.data.get('description', '')
    member_ids = request.data.get('members', [])
    
    if not name:
        return Response({'error': 'Group name is required'}, status=status.HTTP_400_BAD_REQUEST)
    
    group = Group.objects.create(
        name=name,
        description=description,
        created_by=request.user
    )
    
    # Add creator as admin
    GroupMember.objects.create(
        group=group,
        user=request.user,
        role='admin'
    )
    
    # Add other members
    for member_id in member_ids:
        try:
            user = User.objects.get(id=member_id)
            GroupMember.objects.create(
                group=group,
                user=user,
                role='member'
            )
        except User.DoesNotExist:
            continue
    
    return Response({
        'message': 'Group created successfully',
        'group': GroupSerializer(group, context={'request': request}).data
    }, status=status.HTTP_201_CREATED)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def group_detail(request, group_id):
    group = get_object_or_404(Group, id=group_id)
    
    # Check if user is a member
    if not GroupMember.objects.filter(group=group, user=request.user, is_active=True).exists():
        return Response({'error': 'Not a member of this group'}, status=status.HTTP_403_FORBIDDEN)
    
    serializer = GroupSerializer(group, context={'request': request})
    return Response(serializer.data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def add_group_members(request, group_id):
    group = get_object_or_404(Group, id=group_id)
    
    # Check if user is admin
    membership = GroupMember.objects.filter(
        group=group, user=request.user, is_active=True, role='admin'
    ).first()
    
    if not membership:
        return Response({'error': 'Only group admins can add members'}, status=status.HTTP_403_FORBIDDEN)
    
    member_ids = request.data.get('members', [])
    added_members = []
    
    for member_id in member_ids:
        try:
            user = User.objects.get(id=member_id)
            member, created = GroupMember.objects.get_or_create(
                group=group,
                user=user,
                defaults={'role': 'member'}
            )
            if created:
                added_members.append(UserSerializer(user, context={'request': request}).data)
        except User.DoesNotExist:
            continue
    
    return Response({
        'message': f'Added {len(added_members)} members to the group',
        'members': added_members
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def online_users(request):
    online_presences = UserPresence.objects.filter(
        status='online'
    ).select_related('user').exclude(user=request.user)
    
    users = [presence.user for presence in online_presences]
    serializer = UserSerializer(users, many=True, context={'request': request})
    return Response(serializer.data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def update_presence(request):
    status = request.data.get('status', 'online')
    
    if status not in ['online', 'away', 'offline']:
        return Response({'error': 'Invalid status'}, status=status.HTTP_400_BAD_REQUEST)
    
    presence, created = UserPresence.objects.get_or_create(user=request.user)
    presence.update_status(status)
    
    return Response({'message': 'Presence updated successfully'})


# Web Views
@login_required
def chat_interface(request):
    return render(request, 'chatapp/chat_interface.html')
