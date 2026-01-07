from django.utils.deprecation import MiddlewareMixin
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from django.http import JsonResponse

class JWTAuthenticationMiddleware(MiddlewareMixin):
    def process_request(self, request):
        # Skip for API endpoints (they handle their own auth)
        if request.path.startswith('/auth/api/') or request.path.startswith('/chat/api/'):
            return None
            
        # Try to get token from Authorization header
        auth_header = request.META.get('HTTP_AUTHORIZATION')
        token = None
        
        if auth_header and auth_header.startswith('Bearer '):
            token = auth_header.split(' ')[1]
        
        if token:
            try:
                jwt_auth = JWTAuthentication()
                validated_token = jwt_auth.get_validated_token(token)
                user = jwt_auth.get_user(validated_token)
                request.user = user
                request.auth = validated_token
            except (InvalidToken, TokenError):
                # Invalid token, clear user
                request.user = None
                request.auth = None
        
        return None
