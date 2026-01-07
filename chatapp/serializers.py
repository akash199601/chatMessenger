from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.utils import timezone
from .models import Group, GroupMember, Message, MessageStatus, ChatFile, UserPresence

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    full_name = serializers.ReadOnlyField()
    profile_picture_url = serializers.SerializerMethodField()
    online_status = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = [
            'id', 'username', 'first_name', 'last_name', 'full_name',
            'mobile_number', 'profile_picture', 'profile_picture_url',
            'online_status', 'last_seen', 'department', 'role'
        ]
    
    def get_profile_picture_url(self, obj):
        if obj.profile_picture:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.profile_picture.url)
            return obj.profile_picture.url
        return None
    
    def get_online_status(self, obj):
        try:
            presence = obj.presence
            return {
                'status': presence.status,
                'last_seen': presence.last_seen,
                'last_activity': presence.last_activity
            }
        except UserPresence.DoesNotExist:
            return {
                'status': 'offline',
                'last_seen': obj.last_seen,
                'last_activity': None
            }


class GroupMemberSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.full_name', read_only=True)
    user_profile_picture = serializers.ImageField(source='user.profile_picture', read_only=True)
    
    class Meta:
        model = GroupMember
        fields = ['id', 'user', 'user_name', 'user_profile_picture', 'role', 'joined_at', 'is_active']


class GroupSerializer(serializers.ModelSerializer):
    created_by_name = serializers.CharField(source='created_by.full_name', read_only=True)
    member_count = serializers.ReadOnlyField()
    members = GroupMemberSerializer(source='members', many=True, read_only=True)
    group_picture_url = serializers.SerializerMethodField()
    
    class Meta:
        model = Group
        fields = [
            'id', 'name', 'description', 'group_picture', 'group_picture_url',
            'created_by', 'created_by_name', 'created_at', 'updated_at',
            'is_active', 'member_count', 'members'
        ]
        read_only_fields = ['created_by', 'created_at', 'updated_at']
    
    def get_group_picture_url(self, obj):
        if obj.group_picture:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.group_picture.url)
            return obj.group_picture.url
        return None


class MessageSerializer(serializers.ModelSerializer):
    sender_name = serializers.CharField(source='sender.full_name', read_only=True)
    sender_profile_picture = serializers.ImageField(source='sender.profile_picture', read_only=True)
    receiver_name = serializers.CharField(source='receiver.full_name', read_only=True)
    group_name = serializers.CharField(source='group.name', read_only=True)
    file_url = serializers.SerializerMethodField()
    time_formatted = serializers.SerializerMethodField()
    is_own_message = serializers.SerializerMethodField()
    can_edit = serializers.SerializerMethodField()
    can_delete_for_everyone = serializers.SerializerMethodField()
    
    class Meta:
        model = Message
        fields = [
            'id', 'sender', 'sender_name', 'sender_profile_picture',
            'receiver', 'receiver_name', 'group', 'group_name',
            'message_type', 'content', 'file', 'file_url', 'file_name', 'file_size',
            'is_deleted', 'deleted_for_sender', 'deleted_for_all', 'edited_at',
            'created_at', 'updated_at', 'time_formatted', 'is_own_message',
            'can_edit', 'can_delete_for_everyone'
        ]
        read_only_fields = ['sender', 'created_at', 'updated_at']
    
    def get_file_url(self, obj):
        if obj.file:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.file.url)
            return obj.file.url
        return None
    
    def get_time_formatted(self, obj):
        return obj.created_at.strftime('%I:%M %p')
    
    def get_is_own_message(self, obj):
        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            return obj.sender == request.user
        return False
    
    def get_can_edit(self, obj):
        request = self.context.get('request')
        if request and hasattr(request, 'user') and obj.sender == request.user:
            # Can edit within 5 minutes
            time_diff = timezone.now() - obj.created_at
            return time_diff.total_seconds() <= 300  # 5 minutes
        return False
    
    def get_can_delete_for_everyone(self, obj):
        request = self.context.get('request')
        if request and hasattr(request, 'user') and obj.sender == request.user:
            # Can delete for everyone within 24 hours
            time_diff = timezone.now() - obj.created_at
            return time_diff.total_seconds() <= 86400  # 24 hours
        return False


class MessageCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = ['receiver', 'group', 'message_type', 'content', 'file', 'file_name', 'file_size']
    
    def validate(self, attrs):
        receiver = attrs.get('receiver')
        group = attrs.get('group')
        
        if not receiver and not group:
            raise serializers.ValidationError("Either receiver or group must be specified")
        
        if receiver and group:
            raise serializers.ValidationError("Cannot specify both receiver and group")
        
        return attrs


class MessageUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = ['content']
    
    def validate(self, attrs):
        message = self.instance
        request = self.context.get('request')
        
        # Check if user is the sender
        if message.sender != request.user:
            raise serializers.ValidationError("You can only edit your own messages")
        
        # Check if within 5-minute window
        from django.utils import timezone
        time_diff = timezone.now() - message.created_at
        if time_diff.total_seconds() > 300:  # 5 minutes
            raise serializers.ValidationError("Messages can only be edited within 5 minutes")
        
        return attrs
    
    def update(self, instance, validated_data):
        instance.content = validated_data.get('content', instance.content)
        instance.edited_at = timezone.now()
        instance.save()
        return instance


class MessageStatusSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.full_name', read_only=True)
    
    class Meta:
        model = MessageStatus
        fields = ['id', 'message', 'user', 'user_name', 'status', 'timestamp']
        read_only_fields = ['id', 'timestamp']


class ChatFileSerializer(serializers.ModelSerializer):
    uploaded_by_name = serializers.CharField(source='uploaded_by.full_name', read_only=True)
    file_url = serializers.SerializerMethodField()
    formatted_size = serializers.ReadOnlyField()
    is_image = serializers.ReadOnlyField()
    
    class Meta:
        model = ChatFile
        fields = [
            'id', 'file', 'file_url', 'original_name', 'file_type', 'file_size',
            'formatted_size', 'is_image', 'uploaded_by', 'uploaded_by_name', 'uploaded_at'
        ]
        read_only_fields = ['uploaded_by', 'uploaded_at']
    
    def get_file_url(self, obj):
        request = self.context.get('request')
        if request:
            return request.build_absolute_uri(obj.file.url)
        return obj.file.url


class UserPresenceSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.full_name', read_only=True)
    
    class Meta:
        model = UserPresence
        fields = ['id', 'user', 'user_name', 'status', 'last_seen', 'last_activity']
        read_only_fields = ['id', 'last_activity']


class ChatListSerializer(serializers.Serializer):
    user_id = serializers.IntegerField()
    user_name = serializers.CharField()
    profile_picture = serializers.ImageField()
    last_message = serializers.CharField()
    last_message_time = serializers.DateTimeField()
    unread_count = serializers.IntegerField()
    is_online = serializers.BooleanField()


class GroupChatListSerializer(serializers.Serializer):
    group_id = serializers.IntegerField()
    group_name = serializers.CharField()
    group_picture = serializers.ImageField()
    last_message = serializers.CharField()
    last_message_time = serializers.DateTimeField()
    unread_count = serializers.IntegerField()
    member_count = serializers.IntegerField()
