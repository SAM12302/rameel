"""Shared dependencies for FastAPI routes.

This module provides reusable FastAPI dependencies for authentication
and session management.
"""
from typing import Optional
from fastapi import Depends, HTTPException, Cookie
from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials
)
from core.database_async import get_session_async

security = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(
        security
    ),
    session_token: Optional[str] = Cookie(None)
) -> dict:
    """Dependency to get current authenticated user.

    Extracts session token from either Bearer token or cookie,
    validates it, and returns user information.

    Args:
        credentials: Optional Bearer token credentials.
        session_token: Optional session token from cookie.

    Returns:
        dict: User information with user_id, username, and email.

    Raises:
        HTTPException: If authentication fails or session is invalid.
    """
    token = None

    if credentials:
        token = credentials.credentials
    elif session_token:
        token = session_token

    if not token:
        raise HTTPException(
            status_code=401,
            detail="Authentication required"
        )

    # Remove 'Bearer ' prefix if present
    if token.startswith('Bearer '):
        token = token[7:]

    session_data = await get_session_async(token)
    if not session_data:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired session"
        )

    return {
        'user_id': session_data['user_id'],
        'username': session_data['username'],
        'email': session_data['email']
    }


def get_session_token(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(
        security
    ),
    session_token: Optional[str] = Cookie(None)
) -> Optional[str]:
    """Get session token from request.

    Extracts session token from either Bearer token or cookie.

    Args:
        credentials: Optional Bearer token credentials.
        session_token: Optional session token from cookie.

    Returns:
        Optional[str]: Session token if found, None otherwise.
    """
    token = None

    if credentials:
        token = credentials.credentials
    elif session_token:
        token = session_token

    if token and token.startswith('Bearer '):
        token = token[7:]

    return token
