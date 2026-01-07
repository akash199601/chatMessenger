from rest_framework import serializers
from django.contrib.auth import authenticate
from .models import User, OTP, LoginLog


class UserSerializer(serializers.ModelSerializer):
    full_name = serializers.ReadOnlyField()
    profile_picture_url = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name', 'full_name',
            'mobile_number', 'role', 'department', 'profile_picture', 
            'profile_picture_url', 'is_mobile_verified', 'is_online', 
            'last_seen', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'is_mobile_verified', 'is_online', 'last_seen', 'created_at', 'updated_at']
    
    def get_profile_picture_url(self, obj):
        if obj.profile_picture:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.profile_picture.url)
            return obj.profile_picture.url
        return None


class UserCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    password_confirm = serializers.CharField(write_only=True)
    
    class Meta:
        model = User
        fields = [
            'username', 'email', 'first_name', 'last_name', 'mobile_number',
            'role', 'department', 'password', 'password_confirm'
        ]
    
    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError("Passwords don't match")
        return attrs
    
    def create(self, validated_data):
        validated_data.pop('password_confirm')
        password = validated_data.pop('password')
        user = User.objects.create_user(**validated_data)
        user.set_password(password)
        user.save()
        return user


class OTPSerializer(serializers.ModelSerializer):
    class Meta:
        model = OTP
        fields = ['mobile_number', 'otp_code', 'is_verified', 'created_at', 'expires_at']
        read_only_fields = ['otp_code', 'is_verified', 'created_at', 'expires_at']


class LoginSerializer(serializers.Serializer):
    mobile_number = serializers.CharField(max_length=15)
    password = serializers.CharField(write_only=True)
    
    def validate(self, attrs):
        mobile_number = attrs.get('mobile_number')
        password = attrs.get('password')
        
        if not mobile_number or not password:
            raise serializers.ValidationError("Mobile number and password are required")
        
        try:
            user = User.objects.get(mobile_number=mobile_number)
            if not user.check_password(password):
                raise serializers.ValidationError("Invalid credentials")
            attrs['user'] = user
        except User.DoesNotExist:
            raise serializers.ValidationError("User not found")
        
        return attrs


class LoginLogSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.full_name', read_only=True)
    
    class Meta:
        model = LoginLog
        fields = [
            'id', 'user', 'user_name', 'ip_address', 'user_agent',
            'login_time', 'logout_time', 'is_successful'
        ]
        read_only_fields = ['id', 'login_time', 'logout_time']


class PasswordChangeSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)
    new_password_confirm = serializers.CharField(write_only=True)
    
    def validate_current_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError("Current password is incorrect")
        return value
    
    def validate(self, attrs):
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError("New passwords don't match")
        return attrs
    
    def save(self):
        user = self.context['request'].user
        user.set_password(self.validated_data['new_password'])
        user.save()
        return user
