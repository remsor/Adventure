"""
User Models and Data Structures
"""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional


class UserRole(Enum):
    """User role enumeration"""
    USER = "user"
    ADMIN = "admin"
    MODERATOR = "moderator"


@dataclass
class User:
    """User model representing a user entity"""
    id: Optional[int] = None
    username: str = ""
    email: str = ""
    password_hash: str = ""
    role: UserRole = UserRole.USER
    created_at: Optional[datetime] = None
    is_active: bool = True
    
    def to_dict(self) -> dict:
        """Convert user to dictionary representation"""
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "role": self.role.value,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "is_active": self.is_active
        }
    
    @classmethod
    def from_db_row(cls, row: tuple) -> 'User':
        """Create User instance from database row"""
        return cls(
            id=row[0],
            username=row[1],
            email=row[2],
            password_hash=row[3],
            role=UserRole(row[4]),
            created_at=datetime.fromisoformat(row[5]) if row[5] else None,
            is_active=bool(row[6])
        )


@dataclass
class CreateUserRequest:
    """Data class for user creation requests"""
    username: str
    email: str
    password: str
    role: UserRole = UserRole.USER


@dataclass
class UpdateUserRequest:
    """Data class for user update requests"""
    username: Optional[str] = None
    email: Optional[str] = None
    role: Optional[UserRole] = None


class OperationResult:
    """Standardized result class for operations"""
    
    def __init__(self, success: bool, data: any = None, error: str = None, message: str = None):
        self.success = success
        self.data = data
        self.error = error
        self.message = message
    
    @classmethod
    def success_result(cls, data: any = None, message: str = None) -> 'OperationResult':
        return cls(success=True, data=data, message=message)
    
    @classmethod
    def error_result(cls, error: str) -> 'OperationResult':
        return cls(success=False, error=error)
    
    def to_dict(self) -> dict:
        result = {"success": self.success}
        if self.data is not None:
            result["data"] = self.data
        if self.message:
            result["message"] = self.message
        if self.error:
            result["error"] = self.error
        return result