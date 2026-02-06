import threading
from rest_framework_simplejwt.authentication import JWTAuthentication
from django.contrib.auth.models import AnonymousUser

_user = threading.local()

class CurrentUserMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        self.jwt_authenticator = JWTAuthentication()  # Use JWTAuthentication now

    def __call__(self, request):
        try:
            user_auth_tuple = self.jwt_authenticator.authenticate(request)
            if user_auth_tuple is not None:
                request.user, _ = user_auth_tuple
                _user.value = request.user
            else:
                # If no JWT token or invalid, keep existing user if authenticated via session or set None
                _user.value = request.user if request.user.is_authenticated else None
        except Exception:
            _user.value = request.user if request.user.is_authenticated else None

        response = self.get_response(request)
        return response

def get_current_user():
    return getattr(_user, 'value', None)
