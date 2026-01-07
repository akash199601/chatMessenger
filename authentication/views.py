import jwt
import random
from datetime import datetime, timedelta
from django.conf import settings
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from .models import User, OTP, LoginLog
from .serializers import UserSerializer, OTPSerializer, LoginSerializer


def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


@api_view(['POST'])
@permission_classes([AllowAny])
def send_otp(request):
    mobile_number = request.data.get('mobile_number')
    
    if not mobile_number:
        return Response({'error': 'Mobile number is required'}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        user = User.objects.get(mobile_number=mobile_number)
    except User.DoesNotExist:
        return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
    
    otp = OTP.generate_otp(mobile_number)
    
    return Response({
        'message': 'OTP sent successfully',
        'otp': otp.otp_code if settings.DEBUG else None,  # Only show OTP in debug mode
        'expires_at': otp.expires_at
    }, status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([AllowAny])
def verify_otp(request):
    mobile_number = request.data.get('mobile_number')
    otp_code = request.data.get('otp')
    
    if not mobile_number or not otp_code:
        return Response({'error': 'Mobile number and OTP are required'}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        otp = OTP.objects.get(mobile_number=mobile_number, otp_code=otp_code, is_active=True)
        
        if not otp.is_valid():
            return Response({'error': 'Invalid or expired OTP'}, status=status.HTTP_400_BAD_REQUEST)
        
        user = User.objects.get(mobile_number=mobile_number)
        user.is_mobile_verified = True
        user.save()
        
        otp.is_verified = True
        otp.is_active = False
        otp.save()
        
        # Generate JWT token
        payload = {
            'user_id': user.id,
            'mobile_number': user.mobile_number,
            'exp': datetime.utcnow() + timedelta(days=1),
            'iat': datetime.utcnow()
        }
        
        token = jwt.encode(payload, settings.SECRET_KEY, algorithm='HS256')
        
        # Create Django session for web views
        from django.contrib.auth import login
        login(request, user)
        
        # Log login
        LoginLog.objects.create(
            user=user,
            ip_address=get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
            is_successful=True
        )
        
        return Response({
            'message': 'Login successful',
            'token': token,
            'user': UserSerializer(user).data
        }, status=status.HTTP_200_OK)
        
    except OTP.DoesNotExist:
        return Response({'error': 'Invalid OTP'}, status=status.HTTP_400_BAD_REQUEST)
    except User.DoesNotExist:
        return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)


@api_view(['POST'])
@permission_classes([AllowAny])
def login_with_password(request):
    serializer = LoginSerializer(data=request.data)
    if serializer.is_valid():
        mobile_number = serializer.validated_data['mobile_number']
        password = serializer.validated_data['password']
        
        try:
            user = User.objects.get(mobile_number=mobile_number)
            
            if not user.check_password(password):
                return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)
            
            # Generate JWT token
            payload = {
                'user_id': user.id,
                'mobile_number': user.mobile_number,
                'exp': datetime.utcnow() + timedelta(days=1),
                'iat': datetime.utcnow()
            }
            
            token = jwt.encode(payload, settings.SECRET_KEY, algorithm='HS256')
            
            # Create Django session for web views
            from django.contrib.auth import login
            login(request, user)
            
            # Log login
            LoginLog.objects.create(
                user=user,
                ip_address=get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', ''),
                is_successful=True
            )
            
            return Response({
                'message': 'Login successful',
                'token': token,
                'user': UserSerializer(user).data
            }, status=status.HTTP_200_OK)
            
        except User.DoesNotExist:
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
def logout_view(request):
    try:
        # Log logout
        user = request.user
        latest_login = LoginLog.objects.filter(user=user, is_successful=True).latest('login_time')
        latest_login.logout_time = timezone.now()
        latest_login.save()
        
        return Response({'message': 'Logout successful'}, status=status.HTTP_200_OK)
    except LoginLog.DoesNotExist:
        return Response({'message': 'Logout successful'}, status=status.HTTP_200_OK)


@api_view(['GET'])
def profile_view(request):
    user_id = request.GET.get('user_id')
    if user_id:
        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
    else:
        user = request.user
    serializer = UserSerializer(user)
    return Response(serializer.data)


@api_view(['PUT'])
def update_profile(request):
    user = request.user
    data = request.data
    
    # Update allowed fields
    if 'first_name' in data:
        user.first_name = data['first_name']
    if 'last_name' in data:
        user.last_name = data['last_name']
    if 'email' in data:
        user.email = data['email']
    if 'profile_picture' in data:
        user.profile_picture = data['profile_picture']
    
    user.save()
    
    serializer = UserSerializer(user)
    return Response({
        'message': 'Profile updated successfully',
        'user': serializer.data
    })


# Web Views (for traditional Django templates)
def login_page(request):
    return render(request, 'authentication/login.html')


@login_required
def chat_page(request):
    return render(request, 'chat/chat.html')


@login_required
def logout_view_web(request):
    logout(request)
    return redirect('login_page')
