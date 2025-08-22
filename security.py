"""
Security utilities for password hashing and authentication
"""

import bcrypt
import logging
from config import SecurityConfig

logger = logging.getLogger(__name__)


class SecurityService:
    """Handles password hashing and verification"""
    
    @staticmethod
    def hash_password(password: str) -> str:
        """Hash a password using bcrypt"""
        try:
            # Generate salt and hash password
            salt = bcrypt.gensalt(rounds=SecurityConfig.BCRYPT_ROUNDS)
            hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
            return hashed.decode('utf-8')
        except Exception as e:
            logger.error(f"Error hashing password: {e}")
            raise RuntimeError("Failed to hash password")
    
    @staticmethod
    def verify_password(password: str, hashed_password: str) -> bool:
        """Verify a password against its hash"""
        try:
            return bcrypt.checkpw(password.encode('utf-8'), hashed_password.encode('utf-8'))
        except Exception as e:
            logger.error(f"Error verifying password: {e}")
            return False
    
    @staticmethod
    def is_password_compromised(password: str) -> bool:
        """
        Check if password appears in common password lists
        This is a placeholder for integration with services like HaveIBeenPwned
        """
        # Common weak passwords (in a real implementation, this would be more comprehensive)
        weak_passwords = {
            'password', '123456', 'password123', 'admin', 'qwerty',
            'letmein', 'welcome', 'monkey', '1234567890', 'abc123'
        }
        
        return password.lower() in weak_passwords