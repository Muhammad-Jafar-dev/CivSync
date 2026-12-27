"""
API layer: Accounts module (UC-02). Limits how often a login can be tried.

The counter is kept in Django's default cache, which is separate for each
server process. Several server workers need a shared cache.
"""
import hashlib

from rest_framework.throttling import SimpleRateThrottle

from .models import User


class LoginRateThrottle(SimpleRateThrottle):
    """At most 10 login attempts per minute for the same IP address and email (DEC-026)."""

    scope = "login"
    rate = "10/min"

    def get_cache_key(self, request, view):
        email = request.data.get("email") if hasattr(request.data, "get") else ""
        email = User.objects.normalize_email(str(email or ""))
        # REMOTE_ADDR is the real connection. X-Forwarded-For can be faked by the client.
        ident = f"{request.META.get('REMOTE_ADDR', '')}|{email}"
        # Hashed, so the key has a fixed length and holds no readable email.
        ident = hashlib.sha256(ident.encode("utf-8", "surrogatepass")).hexdigest()
        return self.cache_format % {"scope": self.scope, "ident": ident}
