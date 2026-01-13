"""Async authentication and security utilities.

This module provides the AuthManager class for user authentication,
password management, and security validation.
"""
import re
import bcrypt
import secrets
from datetime import datetime, timedelta
from typing import Optional, Tuple
from core.database_async import DatabaseManager


class AuthManager:
    """Manages authentication and security operations.

    Provides methods for user authentication, registration, password
    validation, and session management.
    """

    def __init__(self, db_manager: DatabaseManager = None):
        """Initialize auth manager with database dependency.

        Args:
            db_manager: Optional DatabaseManager instance. If None,
                      creates a new instance.
        """
        self._db = db_manager or DatabaseManager()
        self._max_login_attempts = 5
        self._lockout_duration_minutes = 30
        self._session_duration_hours = 24
        self._rate_limit_attempts = 10
        self._rate_limit_window_minutes = 15

    @staticmethod
    def hash_password(password: str) -> str:
        """Hash a password using bcrypt.

        Args:
            password: Plain text password to hash.

        Returns:
            str: Bcrypt hashed password.
        """
        return bcrypt.hashpw(
            password.encode('utf-8'),
            bcrypt.gensalt()
        ).decode('utf-8')

    @staticmethod
    def verify_password(password: str, password_hash: str) -> bool:
        """Verify a password against its hash.

        Args:
            password: Plain text password to verify.
            password_hash: Bcrypt hash to verify against.

        Returns:
            bool: True if password matches hash, False otherwise.
        """
        return bcrypt.checkpw(
            password.encode('utf-8'),
            password_hash.encode('utf-8')
        )

    @staticmethod
    def validate_password_strength(
        password: str
    ) -> Tuple[bool, str]:
        """Validate password strength.

        Checks for minimum length, uppercase, lowercase, digit,
        and special character requirements.

        Args:
            password: Password to validate.

        Returns:
            Tuple[bool, str]: (is_valid, message) tuple.
        """
        if len(password) < 8:
            return (
                False,
                "Password must be at least 8 characters long"
            )
        if not re.search(r'[A-Z]', password):
            return (
                False,
                "Password must contain at least one "
                "uppercase letter"
            )
        if not re.search(r'[a-z]', password):
            return (
                False,
                "Password must contain at least one "
                "lowercase letter"
            )
        if not re.search(r'\d', password):
            return (
                False,
                "Password must contain at least one digit"
            )
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
            return (
                False,
                "Password must contain at least one "
                "special character"
            )
        return True, "Password is valid"

    @staticmethod
    def validate_email(email: str) -> bool:
        """Validate email format.

        Args:
            email: Email address to validate.

        Returns:
            bool: True if email format is valid, False otherwise.
        """
        pattern = (
            r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        )
        return re.match(pattern, email) is not None

    @staticmethod
    def validate_username(username: str) -> Tuple[bool, str]:
        """Validate username format.

        Args:
            username: Username to validate.

        Returns:
            Tuple[bool, str]: (is_valid, message) tuple.
        """
        if len(username) < 3 or len(username) > 20:
            return (
                False,
                "Username must be between 3 and 20 characters"
            )
        if not re.match(r'^[a-zA-Z][a-zA-Z0-9_]*$', username):
            return (
                False,
                "Username must start with a letter and contain "
                "only letters, numbers, and underscores"
            )
        return True, "Username is valid"

    @staticmethod
    def generate_session_token() -> str:
        """Generate a secure random session token.

        Returns:
            str: URL-safe random token (32 bytes).
        """
        return secrets.token_urlsafe(32)

    async def check_rate_limit(
        self,
        username: str,
        ip_address: Optional[str]
    ) -> bool:
        """Check if user/IP has exceeded rate limit.

        Args:
            username: Username to check.
            ip_address: IP address to check.

        Returns:
            bool: True if under rate limit, False if exceeded.
        """
        attempts = await self._db.get_recent_login_attempts(
            username,
            ip_address,
            self._rate_limit_window_minutes
        )
        return attempts < self._rate_limit_attempts

    async def authenticate(
        self,
        username: str,
        password: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> Tuple[bool, str, Optional[str]]:
        """Authenticate a user and create session.

        Args:
            username: Username to authenticate.
            password: Password to verify.
            ip_address: Optional client IP address.
            user_agent: Optional user agent string.

        Returns:
            Tuple[bool, str, Optional[str]]: (success, message,
            session_token) tuple.
        """
        if not await self.check_rate_limit(
            username,
            ip_address or ''
        ):
            await self._db.record_login_attempt(
                username,
                ip_address,
                False
            )
            return (
                False,
                "Too many login attempts. "
                "Please try again later.",
                None
            )

        if await self._db.is_account_locked(username):
            return (
                False,
                "Account is temporarily locked due to too many "
                "failed login attempts. Please try again later.",
                None
            )

        user = await self._db.get_user_by_username(username)
        if not user:
            await self._db.record_login_attempt(
                username,
                ip_address,
                False
            )
            return False, "Invalid username or password", None

        if not user['is_active']:
            return (
                False,
                "Account is deactivated. "
                "Please contact administrator.",
                None
            )

        if not self.verify_password(
            password,
            user['password_hash']
        ):
            failed_attempts = (
                await self._db.increment_failed_login(username)
            )
            await self._db.record_login_attempt(
                username,
                ip_address,
                False
            )

            if failed_attempts >= self._max_login_attempts:
                await self._db.lock_user_account(
                    username,
                    self._lockout_duration_minutes
                )
                return (
                    False,
                    f"Account locked due to "
                    f"{self._max_login_attempts} failed login "
                    f"attempts. Please try again in "
                    f"{self._lockout_duration_minutes} minutes.",
                    None
                )

            remaining = self._max_login_attempts - failed_attempts
            return (
                False,
                f"Invalid username or password. "
                f"{remaining} attempts remaining.",
                None
            )

        await self._db.update_last_login(username)
        await self._db.record_login_attempt(
            username,
            ip_address,
            True
        )

        session_token = self.generate_session_token()
        expires_at = (
            datetime.now() +
            timedelta(hours=self._session_duration_hours)
        ).isoformat()
        await self._db.create_session(
            user['id'],
            session_token,
            expires_at,
            ip_address,
            user_agent
        )

        return True, "Login successful", session_token

    async def register(
        self,
        username: str,
        email: str,
        password: str,
        ip_address: Optional[str] = None
    ) -> Tuple[bool, str, Optional[int]]:
        """Register a new user.

        Args:
            username: Desired username.
            email: User email address.
            password: User password.
            ip_address: Optional client IP address.

        Returns:
            Tuple[bool, str, Optional[int]]: (success, message,
            user_id) tuple.
        """
        is_valid, msg = self.validate_username(username)
        if not is_valid:
            return False, msg, None

        if not self.validate_email(email):
            return False, "Invalid email format", None

        is_valid, msg = self.validate_password_strength(password)
        if not is_valid:
            return False, msg, None

        if await self._db.get_user_by_username(username):
            return False, "Username already exists", None

        if await self._db.get_user_by_email(email):
            return False, "Email already exists", None

        password_hash = self.hash_password(password)

        try:
            user_id = await self._db.create_user(
                username,
                email,
                password_hash
            )
            return True, "Registration successful", user_id
        except ValueError as e:
            return False, str(e), None
        except Exception as e:
            return (
                False,
                f"Registration failed: {str(e)}",
                None
            )


# Global instance for backward compatibility
_auth_manager = AuthManager()

# Backward compatibility functions
def hash_password(password: str) -> str:
    """Hash password - backward compatibility."""
    return AuthManager.hash_password(password)


def verify_password(
    password: str,
    password_hash: str
) -> bool:
    """Verify password - backward compatibility."""
    return AuthManager.verify_password(password, password_hash)


def validate_password_strength(
    password: str
) -> Tuple[bool, str]:
    """Validate password strength - backward compatibility."""
    return AuthManager.validate_password_strength(password)


def validate_email(email: str) -> bool:
    """Validate email - backward compatibility."""
    return AuthManager.validate_email(email)


def validate_username(username: str) -> Tuple[bool, str]:
    """Validate username - backward compatibility."""
    return AuthManager.validate_username(username)


def generate_session_token() -> str:
    """Generate session token - backward compatibility."""
    return AuthManager.generate_session_token()


async def check_rate_limit_async(
    username: str,
    ip_address: Optional[str]
) -> bool:
    """Check rate limit - backward compatibility."""
    return await _auth_manager.check_rate_limit(
        username,
        ip_address
    )


async def authenticate_user_async(
    username: str,
    password: str,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None
) -> Tuple[bool, str, Optional[str]]:
    """Authenticate user - backward compatibility."""
    return await _auth_manager.authenticate(
        username,
        password,
        ip_address,
        user_agent
    )


async def register_user_async(
    username: str,
    email: str,
    password: str,
    ip_address: Optional[str] = None
) -> Tuple[bool, str, Optional[int]]:
    """Register user - backward compatibility."""
    return await _auth_manager.register(
        username,
        email,
        password,
        ip_address
    )


def get_client_ip(request):
    """Get client IP address from request.

    Args:
        request: FastAPI Request object.

    Returns:
        str: Client IP address or "unknown" if not available.
    """
    if request.headers.get('X-Forwarded-For'):
        return (
            request.headers.get('X-Forwarded-For')
            .split(',')[0]
            .strip()
        )
    if request.client:
        return request.client.host
    return "unknown"


def get_user_agent(request):
    """Get user agent from request.

    Args:
        request: FastAPI Request object.

    Returns:
        str: User agent string or empty string if not available.
    """
    return request.headers.get('User-Agent', '')
