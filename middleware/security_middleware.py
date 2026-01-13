"""Basic Security Middleware for FastAPI Application.

This module provides essential security features:
- Security headers
- Request size limits
- Input sanitization
"""
import re
import os
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Add basic security headers to all responses."""

    async def dispatch(self, request: Request, call_next):
        """Process request and add security headers to response.

        Args:
            request: The incoming HTTP request.
            call_next: The next middleware/handler in the chain.

        Returns:
            Response with security headers added.
        """
        response = await call_next(request)

        # Basic security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = (
            "strict-origin-when-cross-origin"
        )

        return response


class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    """Limit request body size to prevent DoS attacks."""

    def __init__(self, app, max_size: int = 10 * 1024 * 1024):
        """Initialize request size limit middleware.

        Args:
            app: The FastAPI application.
            max_size: Maximum request body size in bytes (default 10MB).
        """
        super().__init__(app)
        self.max_size = max_size

    async def dispatch(self, request: Request, call_next):
        """Check request size and reject if too large.

        Args:
            request: The incoming HTTP request.
            call_next: The next middleware/handler in the chain.

        Returns:
            Response with 413 status if too large, otherwise normal
            response.
        """
        content_length = request.headers.get("content-length")

        if content_length:
            try:
                size = int(content_length)
                if size > self.max_size:
                    return JSONResponse(
                        status_code=413,
                        content={
                            "detail": (
                                f"Request body too large. "
                                f"Maximum size: {self.max_size} bytes"
                            )
                        }
                    )
            except ValueError:
                pass

        response = await call_next(request)
        return response


def sanitize_input(text: str, max_length: int = None) -> str:
    """Basic input sanitization to prevent XSS attacks.

    Args:
        text: Input string to sanitize.
        max_length: Maximum allowed length (None for no limit).

    Returns:
        str: Sanitized string.
    """
    if not isinstance(text, str):
        return ""

    # Remove null bytes
    text = text.replace('\x00', '')

    # Truncate if too long
    if max_length and len(text) > max_length:
        text = text[:max_length]

    # Remove script tags and javascript: protocol
    text = re.sub(
        r'<script[^>]*>.*?</script>',
        '',
        text,
        flags=re.IGNORECASE | re.DOTALL
    )
    text = re.sub(r'javascript:', '', text, flags=re.IGNORECASE)

    return text.strip()


def sanitize_filename(filename: str) -> str:
    """Sanitize filename to prevent path traversal attacks.

    Args:
        filename: Original filename.

    Returns:
        str: Sanitized filename safe for filesystem operations.
    """
    # Remove directory separators and dangerous characters
    filename = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '', filename)

    # Remove leading dots and spaces
    filename = filename.lstrip('. ')

    # Limit length
    if len(filename) > 255:
        name, ext = os.path.splitext(filename)
        filename = name[:255 - len(ext)] + ext

    return filename or "file"
