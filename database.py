"""
Database access layer for user operations
"""

import sqlite3
import logging
from datetime import datetime
from typing import List, Optional
from contextlib import contextmanager

from models import User, UserRole
from config import DatabaseConfig

logger = logging.getLogger(__name__)


class DatabaseError(Exception):
    """Custom exception for database errors"""
    pass


class UserRepository:
    """Repository for user database operations"""
    
    def __init__(self, db_path: str = DatabaseConfig.DEFAULT_DB_PATH):
        self.db_path = db_path
        self._init_database()
    
    def _init_database(self) -> None:
        """Initialize the database and create tables"""
        try:
            with self._get_connection() as conn:
                conn.execute(DatabaseConfig.CREATE_USERS_TABLE)
                conn.commit()
        except Exception as e:
            logger.error(f"Failed to initialize database: {e}")
            raise DatabaseError(f"Database initialization failed: {e}")
    
    @contextmanager
    def _get_connection(self):
        """Context manager for database connections"""
        conn = None
        try:
            conn = sqlite3.connect(
                self.db_path,
                timeout=DatabaseConfig.CONNECTION_TIMEOUT
            )
            conn.row_factory = sqlite3.Row  # Enable column access by name
            yield conn
        except Exception as e:
            if conn:
                conn.rollback()
            logger.error(f"Database connection error: {e}")
            raise DatabaseError(f"Database operation failed: {e}")
        finally:
            if conn:
                conn.close()
    
    def create_user(self, user: User) -> int:
        """Create a new user and return the user ID"""
        try:
            with self._get_connection() as conn:
                cursor = conn.execute(
                    DatabaseConfig.INSERT_USER,
                    (
                        user.username,
                        user.email,
                        user.password_hash,
                        user.role.value,
                        user.created_at.isoformat(),
                        user.is_active
                    )
                )
                conn.commit()
                return cursor.lastrowid
        except sqlite3.IntegrityError as e:
            if "username" in str(e):
                raise DatabaseError("Username already exists")
            elif "email" in str(e):
                raise DatabaseError("Email already exists")
            else:
                raise DatabaseError("User already exists")
        except Exception as e:
            logger.error(f"Failed to create user: {e}")
            raise DatabaseError(f"Failed to create user: {e}")
    
    def get_user_by_id(self, user_id: int) -> Optional[User]:
        """Get user by ID"""
        try:
            with self._get_connection() as conn:
                cursor = conn.execute(DatabaseConfig.SELECT_USER_BY_ID, (user_id,))
                row = cursor.fetchone()
                
                if row:
                    return User.from_db_row(tuple(row))
                return None
        except Exception as e:
            logger.error(f"Failed to get user by ID {user_id}: {e}")
            raise DatabaseError(f"Failed to retrieve user: {e}")
    
    def get_user_by_username(self, username: str) -> Optional[User]:
        """Get user by username"""
        try:
            with self._get_connection() as conn:
                cursor = conn.execute(DatabaseConfig.SELECT_USER_BY_USERNAME, (username,))
                row = cursor.fetchone()
                
                if row:
                    return User.from_db_row(tuple(row))
                return None
        except Exception as e:
            logger.error(f"Failed to get user by username {username}: {e}")
            raise DatabaseError(f"Failed to retrieve user: {e}")
    
    def get_all_users(self) -> List[User]:
        """Get all active users"""
        try:
            with self._get_connection() as conn:
                cursor = conn.execute(DatabaseConfig.SELECT_ALL_ACTIVE_USERS)
                rows = cursor.fetchall()
                
                return [User.from_db_row(tuple(row)) for row in rows]
        except Exception as e:
            logger.error(f"Failed to get all users: {e}")
            raise DatabaseError(f"Failed to retrieve users: {e}")
    
    def user_exists(self, username: str, email: str) -> bool:
        """Check if user exists by username or email"""
        try:
            with self._get_connection() as conn:
                cursor = conn.execute(DatabaseConfig.CHECK_USER_EXISTS, (username, email))
                return cursor.fetchone() is not None
        except Exception as e:
            logger.error(f"Failed to check user existence: {e}")
            raise DatabaseError(f"Failed to check user existence: {e}")
    
    def update_user(self, user_id: int, **kwargs) -> bool:
        """Update user fields"""
        try:
            # Build dynamic update query
            valid_fields = {'username', 'email', 'role'}
            updates = []
            params = []
            
            for field, value in kwargs.items():
                if field in valid_fields and value is not None:
                    updates.append(f"{field} = ?")
                    if field == 'role' and isinstance(value, UserRole):
                        params.append(value.value)
                    else:
                        params.append(value)
            
            if not updates:
                return False
            
            params.append(user_id)
            query = f"UPDATE users SET {', '.join(updates)} WHERE id = ? AND is_active = 1"
            
            with self._get_connection() as conn:
                cursor = conn.execute(query, params)
                conn.commit()
                return cursor.rowcount > 0
                
        except sqlite3.IntegrityError as e:
            if "username" in str(e):
                raise DatabaseError("Username already exists")
            elif "email" in str(e):
                raise DatabaseError("Email already exists")
            else:
                raise DatabaseError("Update failed: constraint violation")
        except Exception as e:
            logger.error(f"Failed to update user {user_id}: {e}")
            raise DatabaseError(f"Failed to update user: {e}")
    
    def soft_delete_user(self, user_id: int) -> bool:
        """Soft delete user by setting is_active to False"""
        try:
            with self._get_connection() as conn:
                cursor = conn.execute(DatabaseConfig.SOFT_DELETE_USER, (user_id,))
                conn.commit()
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Failed to delete user {user_id}: {e}")
            raise DatabaseError(f"Failed to delete user: {e}")
    
    def hard_delete_user(self, user_id: int) -> bool:
        """Permanently delete user (use with caution)"""
        try:
            with self._get_connection() as conn:
                cursor = conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
                conn.commit()
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Failed to permanently delete user {user_id}: {e}")
            raise DatabaseError(f"Failed to permanently delete user: {e}")