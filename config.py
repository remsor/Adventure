"""
Configuration constants for the user management system
"""

class ValidationConfig:
    """Validation configuration constants"""
    MIN_USERNAME_LENGTH = 3
    MAX_USERNAME_LENGTH = 50
    MIN_PASSWORD_LENGTH = 8
    MAX_PASSWORD_LENGTH = 128
    EMAIL_REGEX = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"


class DatabaseConfig:
    """Database configuration"""
    DEFAULT_DB_PATH = "users.db"
    CONNECTION_TIMEOUT = 30
    
    # SQL Queries
    CREATE_USERS_TABLE = """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user',
            created_at TEXT NOT NULL,
            is_active BOOLEAN NOT NULL DEFAULT 1
        )
    """
    
    INSERT_USER = """
        INSERT INTO users (username, email, password, role, created_at, is_active)
        VALUES (?, ?, ?, ?, ?, ?)
    """
    
    SELECT_USER_BY_USERNAME = """
        SELECT id, username, email, password, role, created_at, is_active
        FROM users WHERE username = ? AND is_active = 1
    """
    
    SELECT_USER_BY_ID = """
        SELECT id, username, email, password, role, created_at, is_active
        FROM users WHERE id = ? AND is_active = 1
    """
    
    SELECT_ALL_ACTIVE_USERS = """
        SELECT id, username, email, password, role, created_at, is_active
        FROM users WHERE is_active = 1
    """
    
    CHECK_USER_EXISTS = """
        SELECT id FROM users WHERE (username = ? OR email = ?) AND is_active = 1
    """
    
    SOFT_DELETE_USER = """
        UPDATE users SET is_active = 0 WHERE id = ?
    """


class SecurityConfig:
    """Security configuration"""
    BCRYPT_ROUNDS = 12
    
    
class LoggingConfig:
    """Logging configuration"""
    LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    LOG_LEVEL = "INFO"