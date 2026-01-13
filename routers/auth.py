"""Authentication router.

This module provides API endpoints for user authentication,
registration, session management, and user information.
"""
from typing import Optional
from fastapi import (
    APIRouter,
    Request,
    HTTPException,
    Depends,
    Cookie
)
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials

from models import SignupRequest, LoginRequest
from core.auth_utils_async import (
    authenticate_user_async,
    register_user_async,
    get_client_ip,
    get_user_agent
)
from core.database_async import (
    get_user_by_username_async,
    get_session_async,
    delete_session_async
)
from dependencies import get_current_user, security

router = APIRouter(prefix="/api", tags=["authentication"])


@router.post("/signup")
async def signup(request_data: SignupRequest, request: Request):
    """Register a new user.

    Args:
        request_data: Signup request with username, email, password.
        request: FastAPI Request object for IP extraction.

    Returns:
        dict: Success message and user_id.

    Raises:
        HTTPException: If registration fails (400) or server error
                      (500).
    """
    try:
        ip_address = get_client_ip(request)
        success, message, user_id = await register_user_async(
            request_data.username,
            request_data.email,
            request_data.password,
            ip_address
        )

        if success:
            return {"message": message, "user_id": user_id}
        else:
            raise HTTPException(status_code=400, detail=message)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Registration failed: {str(e)}"
        )


@router.post("/login")
async def login(request_data: LoginRequest, request: Request):
    """Authenticate user and create session.

    Args:
        request_data: Login request with username and password.
        request: FastAPI Request object for IP and user agent.

    Returns:
        JSONResponse: Success response with session token cookie.

    Raises:
        HTTPException: If authentication fails (401) or rate limited
                      (429) or server error (500).
    """
    try:
        ip_address = get_client_ip(request)
        user_agent = get_user_agent(request)

        success, message, session_token = (
            await authenticate_user_async(
                request_data.username,
                request_data.password,
                ip_address,
                user_agent
            )
        )

        if success:
            user = await get_user_by_username_async(
                request_data.username
            )

            response = JSONResponse({
                "message": message,
                "session_token": session_token,
                "username": user['username'],
                "email": user['email']
            })

            # Set secure cookie
            response.set_cookie(
                key="session_token",
                value=session_token,
                max_age=86400,  # 24 hours
                httponly=True,
                secure=False,  # Set True in production with HTTPS
                samesite="lax",
                path="/"
            )

            return response
        else:
            status_code = (
                429 if "Too many login attempts" in message else 401
            )
            raise HTTPException(
                status_code=status_code,
                detail=message
            )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail="Login failed. Please try again."
        )


@router.post("/logout")
async def logout(
    current_user: dict = Depends(get_current_user),
    session_token: Optional[str] = Cookie(None),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(
        security
    )
):
    """Logout user and invalidate session.

    Args:
        current_user: Current authenticated user (from dependency).
        session_token: Optional session token from cookie.
        credentials: Optional Bearer token credentials.

    Returns:
        JSONResponse: Success message with cleared cookie.

    Raises:
        HTTPException: If logout fails (500).
    """
    try:
        token = None
        if credentials:
            token = credentials.credentials
        elif session_token:
            token = session_token

        if token and token.startswith('Bearer '):
            token = token[7:]

        if token:
            await delete_session_async(token)

        response = JSONResponse(
            {"message": "Logged out successfully"}
        )
        response.delete_cookie("session_token", path="/")
        response.headers["Cache-Control"] = (
            "no-cache, no-store, must-revalidate"
        )
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
        return response

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail="Logout failed"
        )


@router.get("/verify-session")
async def verify_session(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(
        security
    ),
    session_token: Optional[str] = Cookie(None)
):
    """Verify if session is valid.

    Args:
        credentials: Optional Bearer token credentials.
        session_token: Optional session token from cookie.

    Returns:
        dict: Session validity status and user info if valid.
    """
    try:
        token = None
        if credentials:
            token = credentials.credentials
        elif session_token:
            token = session_token

        if not token:
            return {
                "valid": False,
                "error": "No session token provided"
            }

        if token.startswith('Bearer '):
            token = token[7:]

        session_data = await get_session_async(token)

        if session_data:
            return {
                "valid": True,
                "username": session_data['username'],
                "email": session_data['email']
            }
        else:
            return {
                "valid": False,
                "error": "Invalid or expired session"
            }

    except Exception as e:
        return {
            "valid": False,
            "error": "Session verification failed"
        }


@router.get("/user-info")
async def user_info(
    current_user: dict = Depends(get_current_user)
):
    """Get current user information.

    Args:
        current_user: Current authenticated user (from dependency).

    Returns:
        dict: User information including username, email, timestamps.

    Raises:
        HTTPException: If user not found (404) or server error (500).
    """
    try:
        from core.database_async import get_user_by_id_async
        user = await get_user_by_id_async(current_user['user_id'])

        if user:
            return {
                "username": user['username'],
                "email": user['email'],
                "created_at": user['created_at'],
                "last_login": user['last_login']
            }
        else:
            raise HTTPException(
                status_code=404,
                detail="User not found"
            )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail="Failed to get user info"
        )
