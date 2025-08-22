"""
User input validation utilities
"""

import re
from typing import List
from models import UserRole, CreateUserRequest, UpdateUserRequest
from config import ValidationConfig


class ValidationError(Exception):
    """Custom exception for validation errors"""
    pass


class UserValidator:
    """Handles all user input validation"""
    
    @staticmethod
    def validate_username(username: str) -> None:
        """Validate username format and length"""
        if not username:
            raise ValidationError("Username is required")
        
        if not username.strip():
            raise ValidationError("Username cannot be empty or whitespace only")
        
        if len(username) < ValidationConfig.MIN_USERNAME_LENGTH:
            raise ValidationError(f"Username must be at least {ValidationConfig.MIN_USERNAME_LENGTH} characters")
        
        if len(username) > ValidationConfig.MAX_USERNAME_LENGTH:
            raise ValidationError(f"Username must not exceed {ValidationConfig.MAX_USERNAME_LENGTH} characters")
        
        if not username.replace('_', '').replace('-', '').isalnum():
            raise ValidationError("Username can only contain letters, numbers, hyphens, and underscores")
    
    @staticmethod
    def validate_email(email: str) -> None:
        """Validate email format"""
        if not email:
            raise ValidationError("Email is required")
        
        if not email.strip():
            raise ValidationError("Email cannot be empty or whitespace only")
        
        if not re.match(ValidationConfig.EMAIL_REGEX, email.strip()):
            raise ValidationError("Invalid email format")
    
    @staticmethod
    def validate_password(password: str) -> None:
        """Validate password strength and format"""
        if not password:
            raise ValidationError("Password is required")
        
        if len(password) < ValidationConfig.MIN_PASSWORD_LENGTH:
            raise ValidationError(f"Password must be at least {ValidationConfig.MIN_PASSWORD_LENGTH} characters")
        
        if len(password) > ValidationConfig.MAX_PASSWORD_LENGTH:
            raise ValidationError(f"Password must not exceed {ValidationConfig.MAX_PASSWORD_LENGTH} characters")
        
        # Check for at least one uppercase, lowercase, digit, and special character
        if not re.search(r'[A-Z]', password):
            raise ValidationError("Password must contain at least one uppercase letter")
        
        if not re.search(r'[a-z]', password):
            raise ValidationError("Password must contain at least one lowercase letter")
        
        if not re.search(r'\d', password):
            raise ValidationError("Password must contain at least one digit")
        
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
            raise ValidationError("Password must contain at least one special character")
    
    @staticmethod
    def validate_user_id(user_id: int) -> None:
        """Validate user ID"""
        if not isinstance(user_id, int):
            raise ValidationError("User ID must be an integer")
        
        if user_id <= 0:
            raise ValidationError("User ID must be a positive integer")
    
    @staticmethod
    def validate_role(role: UserRole) -> None:
        """Validate user role"""
        if not isinstance(role, UserRole):
            raise ValidationError("Invalid user role")
    
    @classmethod
    def validate_create_user_request(cls, request: CreateUserRequest) -> List[str]:
        """Validate complete user creation request"""
        errors = []
        
        try:
            cls.validate_username(request.username)
        except ValidationError as e:
            errors.append(str(e))
        
        try:
            cls.validate_email(request.email)
        except ValidationError as e:
            errors.append(str(e))
        
        try:
            cls.validate_password(request.password)
        except ValidationError as e:
            errors.append(str(e))
        
        try:
            cls.validate_role(request.role)
        except ValidationError as e:
            errors.append(str(e))
        
        return errors
    
    @classmethod
    def validate_update_user_request(cls, request: UpdateUserRequest) -> List[str]:
        """Validate user update request"""
        errors = []
        
        if request.username is not None:
            try:
                cls.validate_username(request.username)
            except ValidationError as e:
                errors.append(str(e))
        
        if request.email is not None:
            try:
                cls.validate_email(request.email)
            except ValidationError as e:
                errors.append(str(e))
        
        if request.role is not None:
            try:
                cls.validate_role(request.role)
            except ValidationError as e:
                errors.append(str(e))
        
        # Ensure at least one field is provided for update
        if all(field is None for field in [request.username, request.email, request.role]):
            errors.append("At least one field must be provided for update")
        
        return errors