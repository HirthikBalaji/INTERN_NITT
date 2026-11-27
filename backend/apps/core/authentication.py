"""API authentication helpers.

The ERP issues a DRF ``Token`` on login.  Tokens are rotated on every login and
expire after ``API_TOKEN_MAX_AGE_HOURS`` so that a leaked token cannot be used
indefinitely.
"""
from django.conf import settings
from django.utils import timezone
from rest_framework.authentication import TokenAuthentication
from rest_framework.exceptions import AuthenticationFailed


class ExpiringTokenAuthentication(TokenAuthentication):
    """Reject API tokens that are older than the configured maximum age."""

    def authenticate(self, request):
        result = super().authenticate(request)
        if result is None:
            return None

        user, token = result
        max_age_hours = getattr(settings, 'API_TOKEN_MAX_AGE_HOURS', 12)
        if max_age_hours and max_age_hours > 0:
            age_seconds = (timezone.now() - token.created).total_seconds()
            if age_seconds > max_age_hours * 3600:
                # The token is no longer usable: drop it so it cannot be replayed.
                token.delete()
                raise AuthenticationFailed('Session expired. Please sign in again.')

        return user, token
