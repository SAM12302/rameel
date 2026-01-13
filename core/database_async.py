"""Async database operations for SEAL platform using aiosqlite.

This module provides the DatabaseManager class for all database
operations including user management, session management, and login
attempt tracking.
"""
import os
import aiosqlite
from typing import Optional, Dict


class DatabaseManager:
    """Manages all database operations for the SEAL platform.

    Provides methods for user management, session management,
    and security-related database operations.
    """

    def __init__(self, db_path: str = None):
        """Initialize database manager with path.

        Args:
            db_path: Path to SQLite database file. If None, uses
                    default path in frontend directory.
        """
        if db_path is None:
            db_path = os.path.join(
                os.path.dirname(__file__),
                '..',
                'seal.db'
            )
        self._db_path = os.path.abspath(db_path)
        self._timeout = 10.0

    async def initialize(self):
        """Initialize the database with required tables.

        Creates users, sessions, and login_attempts tables along
        with necessary indexes.

        Raises:
            Exception: If database initialization fails.
        """
        try:
            os.makedirs(
                os.path.dirname(self._db_path),
                exist_ok=True
            )
            async with aiosqlite.connect(
                self._db_path,
                timeout=self._timeout
            ) as conn:
                await conn.execute('PRAGMA foreign_keys = ON')
                await self._create_tables(conn)
                await self._create_indexes(conn)
                await conn.commit()
            print(
                f"Database initialized successfully at "
                f"{self._db_path}"
            )
        except Exception as e:
            print(f"Error initializing database: {e}")
            raise

    async def _create_tables(self, conn):
        """Create database tables.

        Creates users, sessions, and login_attempts tables.

        Args:
            conn: Database connection object.
        """
        # Users table
        await conn.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_login TIMESTAMP,
                is_active INTEGER DEFAULT 1,
                failed_login_attempts INTEGER DEFAULT 0,
                locked_until TIMESTAMP,
                password_changed_at TIMESTAMP DEFAULT
                    CURRENT_TIMESTAMP
            )
        ''')

        # Sessions table
        await conn.execute('''
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                session_token TEXT UNIQUE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expires_at TIMESTAMP NOT NULL,
                ip_address TEXT,
                user_agent TEXT,
                FOREIGN KEY (user_id) REFERENCES users(id)
                    ON DELETE CASCADE
            )
        ''')

        # Login attempts table
        await conn.execute('''
            CREATE TABLE IF NOT EXISTS login_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                ip_address TEXT,
                attempt_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                success INTEGER DEFAULT 0
            )
        ''')

    async def _create_indexes(self, conn):
        """Create database indexes for performance.

        Args:
            conn: Database connection object.
        """
        await conn.execute(
            'CREATE INDEX IF NOT EXISTS idx_users_username '
            'ON users(username)'
        )
        await conn.execute(
            'CREATE INDEX IF NOT EXISTS idx_users_email '
            'ON users(email)'
        )
        await conn.execute(
            'CREATE INDEX IF NOT EXISTS idx_sessions_token '
            'ON sessions(session_token)'
        )
        await conn.execute(
            'CREATE INDEX IF NOT EXISTS idx_sessions_user_id '
            'ON sessions(user_id)'
        )
        await conn.execute(
            'CREATE INDEX IF NOT EXISTS '
            'idx_login_attempts_username '
            'ON login_attempts(username)'
        )
        await conn.execute(
            'CREATE INDEX IF NOT EXISTS idx_login_attempts_time '
            'ON login_attempts(attempt_time)'
        )

    async def create_user(
        self,
        username: str,
        email: str,
        password_hash: str
    ) -> int:
        """Create a new user in the database.

        Args:
            username: Unique username for the user.
            email: Unique email address for the user.
            password_hash: Bcrypt hashed password.

        Returns:
            int: The ID of the newly created user.

        Raises:
            ValueError: If username or email already exists.
        """
        try:
            os.makedirs(
                os.path.dirname(self._db_path),
                exist_ok=True
            )
            async with aiosqlite.connect(
                self._db_path,
                timeout=self._timeout
            ) as conn:
                await conn.execute('PRAGMA foreign_keys = ON')

                # Ensure tables exist
                if not await self._table_exists(conn, 'users'):
                    await self.initialize()

                cursor = await conn.execute('''
                    INSERT INTO users (username, email, password_hash)
                    VALUES (?, ?, ?)
                ''', (username, email, password_hash))
                await conn.commit()
                return cursor.lastrowid
        except aiosqlite.IntegrityError:
            existing_user = await self.get_user_by_username(username)
            if existing_user:
                raise ValueError("Username already exists")
            existing_email = await self.get_user_by_email(email)
            if existing_email:
                raise ValueError("Email already exists")
            raise ValueError("Username or email already exists")
        except Exception as e:
            raise ValueError(f"Database error: {str(e)}")

    async def _table_exists(self, conn, table_name: str) -> bool:
        """Check if table exists in database.

        Args:
            conn: Database connection object.
            table_name: Name of the table to check.

        Returns:
            bool: True if table exists, False otherwise.
        """
        cursor = await conn.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type='table' AND name=?",
            (table_name,)
        )
        return await cursor.fetchone() is not None

    async def get_user_by_username(
        self,
        username: str
    ) -> Optional[Dict]:
        """Get user by username.

        Args:
            username: Username to search for.

        Returns:
            Optional[Dict]: User dictionary if found, None otherwise.
        """
        async with aiosqlite.connect(
            self._db_path,
            timeout=self._timeout
        ) as conn:
            conn.row_factory = aiosqlite.Row
            async with conn.execute(
                'SELECT * FROM users WHERE username = ?',
                (username,)
            ) as cursor:
                row = await cursor.fetchone()
                return dict(row) if row else None

    async def get_user_by_email(self, email: str) -> Optional[Dict]:
        """Get user by email.

        Args:
            email: Email address to search for.

        Returns:
            Optional[Dict]: User dictionary if found, None otherwise.
        """
        async with aiosqlite.connect(
            self._db_path,
            timeout=self._timeout
        ) as conn:
            conn.row_factory = aiosqlite.Row
            async with conn.execute(
                'SELECT * FROM users WHERE email = ?',
                (email,)
            ) as cursor:
                row = await cursor.fetchone()
                return dict(row) if row else None

    async def get_user_by_id(self, user_id: int) -> Optional[Dict]:
        """Get user by ID.

        Args:
            user_id: User ID to search for.

        Returns:
            Optional[Dict]: User dictionary if found, None otherwise.
        """
        async with aiosqlite.connect(
            self._db_path,
            timeout=self._timeout
        ) as conn:
            conn.row_factory = aiosqlite.Row
            async with conn.execute(
                'SELECT * FROM users WHERE id = ?',
                (user_id,)
            ) as cursor:
                row = await cursor.fetchone()
                return dict(row) if row else None

    async def update_last_login(self, username: str):
        """Update last login timestamp and reset failed attempts.

        Args:
            username: Username of the user to update.
        """
        async with aiosqlite.connect(
            self._db_path,
            timeout=self._timeout
        ) as conn:
            await conn.execute('''
                UPDATE users
                SET last_login = CURRENT_TIMESTAMP,
                    failed_login_attempts = 0
                WHERE username = ?
            ''', (username,))
            await conn.commit()

    async def increment_failed_login(self, username: str) -> int:
        """Increment failed login attempts counter.

        Args:
            username: Username of the user.

        Returns:
            int: New failed login attempts count.
        """
        async with aiosqlite.connect(
            self._db_path,
            timeout=self._timeout
        ) as conn:
            await conn.execute('''
                UPDATE users
                SET failed_login_attempts = failed_login_attempts + 1
                WHERE username = ?
            ''', (username,))
            async with conn.execute(
                'SELECT failed_login_attempts FROM users '
                'WHERE username = ?',
                (username,)
            ) as cursor:
                row = await cursor.fetchone()
                await conn.commit()
                return row[0] if row else 0

    async def lock_user_account(
        self,
        username: str,
        lock_duration_minutes: int = 30
    ):
        """Lock user account for specified duration.

        Args:
            username: Username of the account to lock.
            lock_duration_minutes: Duration of lockout in minutes.
        """
        async with aiosqlite.connect(
            self._db_path,
            timeout=self._timeout
        ) as conn:
            await conn.execute('''
                UPDATE users
                SET locked_until = datetime('now', '+' || ? || '
                    minutes')
                WHERE username = ?
            ''', (lock_duration_minutes, username))
            await conn.commit()

    async def is_account_locked(self, username: str) -> bool:
        """Check if account is currently locked.

        Args:
            username: Username to check.

        Returns:
            bool: True if account is locked, False otherwise.
        """
        async with aiosqlite.connect(
            self._db_path,
            timeout=self._timeout
        ) as conn:
            async with conn.execute('''
                SELECT locked_until FROM users
                WHERE username = ? AND locked_until > datetime('now')
            ''', (username,)) as cursor:
                row = await cursor.fetchone()
                return row is not None

    async def create_session(
        self,
        user_id: int,
        session_token: str,
        expires_at: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ):
        """Create a new session.

        Args:
            user_id: ID of the user.
            session_token: Unique session token.
            expires_at: ISO format expiration timestamp.
            ip_address: Optional IP address of the client.
            user_agent: Optional user agent string.
        """
        async with aiosqlite.connect(
            self._db_path,
            timeout=self._timeout
        ) as conn:
            await conn.execute('PRAGMA foreign_keys = ON')
            await conn.execute('''
                INSERT INTO sessions (
                    user_id, session_token, expires_at,
                    ip_address, user_agent
                )
                VALUES (?, ?, ?, ?, ?)
            ''', (
                user_id,
                session_token,
                expires_at,
                ip_address,
                user_agent
            ))
            await conn.commit()

    async def get_session(
        self,
        session_token: str
    ) -> Optional[Dict]:
        """Get session by token.

        Args:
            session_token: Session token to look up.

        Returns:
            Optional[Dict]: Session data if found and valid,
                          None otherwise.
        """
        async with aiosqlite.connect(
            self._db_path,
            timeout=self._timeout
        ) as conn:
            conn.row_factory = aiosqlite.Row
            async with conn.execute('''
                SELECT s.*, u.username, u.email, u.is_active
                FROM sessions s
                JOIN users u ON s.user_id = u.id
                WHERE s.session_token = ?
                    AND s.expires_at > datetime('now')
            ''', (session_token,)) as cursor:
                row = await cursor.fetchone()
                return dict(row) if row else None

    async def delete_session(self, session_token: str):
        """Delete a session.

        Args:
            session_token: Session token to delete.
        """
        async with aiosqlite.connect(
            self._db_path,
            timeout=self._timeout
        ) as conn:
            await conn.execute(
                'DELETE FROM sessions WHERE session_token = ?',
                (session_token,)
            )
            await conn.commit()

    async def delete_user_sessions(self, user_id: int):
        """Delete all sessions for a user.

        Args:
            user_id: ID of the user.
        """
        async with aiosqlite.connect(
            self._db_path,
            timeout=self._timeout
        ) as conn:
            await conn.execute(
                'DELETE FROM sessions WHERE user_id = ?',
                (user_id,)
            )
            await conn.commit()

    async def cleanup_expired_sessions(self):
        """Remove expired sessions from database."""
        async with aiosqlite.connect(
            self._db_path,
            timeout=self._timeout
        ) as conn:
            await conn.execute(
                "DELETE FROM sessions "
                "WHERE expires_at < datetime('now')"
            )
            await conn.commit()

    async def record_login_attempt(
        self,
        username: str,
        ip_address: Optional[str],
        success: bool
    ):
        """Record a login attempt for rate limiting.

        Args:
            username: Username used in the attempt.
            ip_address: IP address of the client.
            success: Whether the login attempt was successful.
        """
        async with aiosqlite.connect(
            self._db_path,
            timeout=self._timeout
        ) as conn:
            await conn.execute('''
                INSERT INTO login_attempts (
                    username, ip_address, success
                )
                VALUES (?, ?, ?)
            ''', (username, ip_address, 1 if success else 0))
            await conn.commit()

    async def get_recent_login_attempts(
        self,
        username: str,
        ip_address: Optional[str],
        minutes: int = 15
    ) -> int:
        """Get recent failed login attempts.

        Args:
            username: Username to check.
            ip_address: IP address to check.
            minutes: Time window in minutes.

        Returns:
            int: Number of failed attempts in the time window.
        """
        async with aiosqlite.connect(
            self._db_path,
            timeout=self._timeout
        ) as conn:
            async with conn.execute('''
                SELECT COUNT(*) as count
                FROM login_attempts
                WHERE (username = ? OR ip_address = ?)
                    AND success = 0
                    AND attempt_time > datetime('now', '-' || ?
                        || ' minutes')
            ''', (username, ip_address, minutes)) as cursor:
                row = await cursor.fetchone()
                return row[0] if row else 0


# Global instance for backward compatibility
_db_manager = DatabaseManager()

# Backward compatibility functions
async def init_db_async():
    """Initialize database - backward compatibility."""
    return await _db_manager.initialize()


async def create_user_async(
    username: str,
    email: str,
    password_hash: str
) -> int:
    """Create user - backward compatibility."""
    return await _db_manager.create_user(
        username,
        email,
        password_hash
    )


async def get_user_by_username_async(
    username: str
) -> Optional[Dict]:
    """Get user by username - backward compatibility."""
    return await _db_manager.get_user_by_username(username)


async def get_user_by_email_async(email: str) -> Optional[Dict]:
    """Get user by email - backward compatibility."""
    return await _db_manager.get_user_by_email(email)


async def get_user_by_id_async(user_id: int) -> Optional[Dict]:
    """Get user by ID - backward compatibility."""
    return await _db_manager.get_user_by_id(user_id)


async def update_last_login_async(username: str):
    """Update last login - backward compatibility."""
    return await _db_manager.update_last_login(username)


async def increment_failed_login_async(username: str) -> int:
    """Increment failed login - backward compatibility."""
    return await _db_manager.increment_failed_login(username)


async def lock_user_account_async(
    username: str,
    lock_duration_minutes: int = 30
):
    """Lock user account - backward compatibility."""
    return await _db_manager.lock_user_account(
        username,
        lock_duration_minutes
    )


async def is_account_locked_async(username: str) -> bool:
    """Check if account locked - backward compatibility."""
    return await _db_manager.is_account_locked(username)


async def create_session_async(
    user_id: int,
    session_token: str,
    expires_at: str,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None
):
    """Create session - backward compatibility."""
    return await _db_manager.create_session(
        user_id,
        session_token,
        expires_at,
        ip_address,
        user_agent
    )


async def get_session_async(
    session_token: str
) -> Optional[Dict]:
    """Get session - backward compatibility."""
    return await _db_manager.get_session(session_token)


async def delete_session_async(session_token: str):
    """Delete session - backward compatibility."""
    return await _db_manager.delete_session(session_token)


async def delete_user_sessions_async(user_id: int):
    """Delete user sessions - backward compatibility."""
    return await _db_manager.delete_user_sessions(user_id)


async def cleanup_expired_sessions_async():
    """Cleanup expired sessions - backward compatibility."""
    return await _db_manager.cleanup_expired_sessions()


async def record_login_attempt_async(
    username: str,
    ip_address: Optional[str],
    success: bool
):
    """Record login attempt - backward compatibility."""
    return await _db_manager.record_login_attempt(
        username,
        ip_address,
        success
    )


async def get_recent_login_attempts_async(
    username: str,
    ip_address: Optional[str],
    minutes: int = 15
) -> int:
    """Get recent login attempts - backward compatibility."""
    return await _db_manager.get_recent_login_attempts(
        username,
        ip_address,
        minutes
    )
