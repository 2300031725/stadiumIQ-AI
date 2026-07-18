import re
import time
from collections import defaultdict
from fastapi import Request, HTTPException, status

# 1. Slide-Window Rate Limiter
class SlideWindowRateLimiter:
    """In-memory sliding window rate limiter for security compliance."""
    def __init__(self, limit: int = 60, window: int = 60):
        self.limit = limit
        self.window = window
        self.requests = defaultdict(list)

    def check_rate(self, ip: str):
        now = time.time()
        # Clean older requests outside the window
        self.requests[ip] = [t for t in self.requests[ip] if now - t < self.window]
        if len(self.requests[ip]) >= self.limit:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Please wait before retrying."
            )
        self.requests[ip].append(now)

# Global Instance: 100 requests per minute
rate_limiter = SlideWindowRateLimiter(limit=100, window=60)

async def rate_limit_dependency(request: Request):
    """FastAPI Dependency for rate limiting endpoints."""
    # Fallback to local ip if host is missing
    client_ip = request.client.host if request.client else "127.0.0.1"
    rate_limiter.check_rate(client_ip)
    return True

# 2. Password Complexity Validator
PASSWORD_REGEX = re.compile(
    r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]{8,}$"
)

def validate_password_strength(password: str):
    """Enforces high-entropy security rules for passwords."""
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters long.")
    if not any(c.isupper() for c in password):
        raise ValueError("Password must contain at least one uppercase letter.")
    if not any(c.islower() for c in password):
        raise ValueError("Password must contain at least one lowercase letter.")
    if not any(c.isdigit() for c in password):
        raise ValueError("Password must contain at least one number.")
    if not any(c in "@$!%*?&_-" for c in password):
        raise ValueError("Password must contain at least one special character (@$!%*?&_-).")

# 3. HTML Sanitizer
HTML_TAG_RE = re.compile(r"<[^>]*>")

def sanitize_html(text: str) -> str:
    """Strips out HTML elements to prevent Cross-Site Scripting (XSS) attacks."""
    if not text:
        return ""
    # Strip HTML tags
    clean = HTML_TAG_RE.sub("", text)
    # Escape common characters
    clean = (
        clean.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&#x27;")
    )
    return clean
