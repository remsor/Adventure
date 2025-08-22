"""
User Management System - After Refactoring
This demonstrates clean architecture with proper separation of concerns
"""

import logging
from datetime import datetime
from typing import List, Optional

from models import User, UserRole, CreateUserRequest, UpdateUserRequest, OperationResult
from validators import UserValidator, ValidationError
from security import SecurityService
from database import UserRepository, DatabaseError
from config import LoggingConfig

# Configure logging
logging.basicConfig(
    format=LoggingConfig.LOG_FORMAT,
    level=LoggingConfig.LOG_LEVEL
)
logger = logging.getLogger(__name__)


class UserService:
    """
    User management service with clean architecture
    Follows Single Responsibility Principle and uses dependency injection
    """
    
    def __init__(self, 
                 repository: UserRepository = None,
                 validator: UserValidator = None,
                 security_service: SecurityService = None):
        """
        Initialize with dependency injection
        """
        self.repository = repository or UserRepository()
        self.validator = validator or UserValidator()
        self.security_service = security_service or SecurityService()
        
        logger.info("UserService initialized")
    
    def create_user(self, request: CreateUserRequest) -> OperationResult:
        """Create a new user with proper validation and error handling"""
        try:
            logger.info(f"Attempting to create user: {request.username}")
            
            # Validate input
            validation_errors = self.validator.validate_create_user_request(request)
            if validation_errors:
                logger.warning(f"Validation failed for user creation: {validation_errors}")
                return OperationResult.error_result("; ".join(validation_errors))
            
            # Check for weak passwords
            if self.security_service.is_password_compromised(request.password):
                logger.warning(f"User {request.username} attempted to use compromised password")
                return OperationResult.error_result("Password is too common and easily guessed")
            
            # Check if user already exists
            if self.repository.user_exists(request.username, request.email):
                logger.warning(f"User creation failed: user already exists ({request.username}, {request.email})")
                return OperationResult.error_result("User with this username or email already exists")
            
            # Hash password
            password_hash = self.security_service.hash_password(request.password)
            
            # Create user object
            user = User(
                username=request.username,
                email=request.email,
                password_hash=password_hash,
                role=request.role,
                created_at=datetime.now(),
                is_active=True
            )
            
            # Save to database
            user_id = self.repository.create_user(user)
            user.id = user_id
            
            logger.info(f"User created successfully: {request.username} (ID: {user_id})")
            return OperationResult.success_result(
                data=user.to_dict(),
                message="User created successfully"
            )
            
        except DatabaseError as e:
            logger.error(f"Database error during user creation: {e}")
            return OperationResult.error_result(str(e))
        except Exception as e:
            logger.error(f"Unexpected error during user creation: {e}")
            return OperationResult.error_result("An unexpected error occurred")
    
    def authenticate_user(self, username: str, password: str) -> OperationResult:
        """Authenticate user with username and password"""
        try:
            logger.info(f"Authentication attempt for user: {username}")
            
            # Basic input validation
            if not username or not password:
                return OperationResult.error_result("Username and password are required")
            
            # Get user from database
            user = self.repository.get_user_by_username(username)
            if not user:
                logger.warning(f"Authentication failed: user not found ({username})")
                return OperationResult.error_result("Invalid credentials")
            
            # Verify password
            if not self.security_service.verify_password(password, user.password_hash):
                logger.warning(f"Authentication failed: invalid password ({username})")
                return OperationResult.error_result("Invalid credentials")
            
            logger.info(f"User authenticated successfully: {username}")
            return OperationResult.success_result(
                data={
                    "id": user.id,
                    "username": user.username,
                    "role": user.role.value
                },
                message="Authentication successful"
            )
            
        except DatabaseError as e:
            logger.error(f"Database error during authentication: {e}")
            return OperationResult.error_result("Authentication service temporarily unavailable")
        except Exception as e:
            logger.error(f"Unexpected error during authentication: {e}")
            return OperationResult.error_result("An unexpected error occurred")
    
    def update_user(self, user_id: int, request: UpdateUserRequest) -> OperationResult:
        """Update user information"""
        try:
            logger.info(f"Attempting to update user: {user_id}")
            
            # Validate user ID
            try:
                self.validator.validate_user_id(user_id)
            except ValidationError as e:
                return OperationResult.error_result(str(e))
            
            # Validate update request
            validation_errors = self.validator.validate_update_user_request(request)
            if validation_errors:
                logger.warning(f"Validation failed for user update: {validation_errors}")
                return OperationResult.error_result("; ".join(validation_errors))
            
            # Check if user exists
            existing_user = self.repository.get_user_by_id(user_id)
            if not existing_user:
                logger.warning(f"Update failed: user not found ({user_id})")
                return OperationResult.error_result("User not found")
            
            # Prepare update data
            update_data = {}
            if request.username is not None:
                update_data['username'] = request.username
            if request.email is not None:
                update_data['email'] = request.email
            if request.role is not None:
                update_data['role'] = request.role
            
            # Perform update
            success = self.repository.update_user(user_id, **update_data)
            
            if not success:
                return OperationResult.error_result("Update failed")
            
            # Get updated user
            updated_user = self.repository.get_user_by_id(user_id)
            
            logger.info(f"User updated successfully: {user_id}")
            return OperationResult.success_result(
                data=updated_user.to_dict(),
                message="User updated successfully"
            )
            
        except DatabaseError as e:
            logger.error(f"Database error during user update: {e}")
            return OperationResult.error_result(str(e))
        except Exception as e:
            logger.error(f"Unexpected error during user update: {e}")
            return OperationResult.error_result("An unexpected error occurred")
    
    def delete_user(self, user_id: int) -> OperationResult:
        """Soft delete a user"""
        try:
            logger.info(f"Attempting to delete user: {user_id}")
            
            # Validate user ID
            try:
                self.validator.validate_user_id(user_id)
            except ValidationError as e:
                return OperationResult.error_result(str(e))
            
            # Check if user exists
            user = self.repository.get_user_by_id(user_id)
            if not user:
                logger.warning(f"Delete failed: user not found ({user_id})")
                return OperationResult.error_result("User not found")
            
            # Perform soft delete
            success = self.repository.soft_delete_user(user_id)
            
            if not success:
                return OperationResult.error_result("Delete operation failed")
            
            logger.info(f"User deleted successfully: {user_id}")
            return OperationResult.success_result(message="User deleted successfully")
            
        except DatabaseError as e:
            logger.error(f"Database error during user deletion: {e}")
            return OperationResult.error_result(str(e))
        except Exception as e:
            logger.error(f"Unexpected error during user deletion: {e}")
            return OperationResult.error_result("An unexpected error occurred")
    
    def get_user_by_id(self, user_id: int) -> OperationResult:
        """Get user by ID"""
        try:
            # Validate user ID
            try:
                self.validator.validate_user_id(user_id)
            except ValidationError as e:
                return OperationResult.error_result(str(e))
            
            user = self.repository.get_user_by_id(user_id)
            
            if not user:
                return OperationResult.error_result("User not found")
            
            return OperationResult.success_result(data=user.to_dict())
            
        except DatabaseError as e:
            logger.error(f"Database error while retrieving user: {e}")
            return OperationResult.error_result("Failed to retrieve user")
        except Exception as e:
            logger.error(f"Unexpected error while retrieving user: {e}")
            return OperationResult.error_result("An unexpected error occurred")
    
    def get_all_users(self) -> OperationResult:
        """Get all active users"""
        try:
            users = self.repository.get_all_users()
            user_data = [user.to_dict() for user in users]
            
            return OperationResult.success_result(data=user_data)
            
        except DatabaseError as e:
            logger.error(f"Database error while retrieving users: {e}")
            return OperationResult.error_result("Failed to retrieve users")
        except Exception as e:
            logger.error(f"Unexpected error while retrieving users: {e}")
            return OperationResult.error_result("An unexpected error occurred")
    
    def get_users_by_role(self, role: UserRole) -> OperationResult:
        """Get users by role"""
        try:
            all_users = self.repository.get_all_users()
            filtered_users = [user for user in all_users if user.role == role]
            user_data = [user.to_dict() for user in filtered_users]
            
            return OperationResult.success_result(data=user_data)
            
        except DatabaseError as e:
            logger.error(f"Database error while retrieving users by role: {e}")
            return OperationResult.error_result("Failed to retrieve users")
        except Exception as e:
            logger.error(f"Unexpected error while retrieving users by role: {e}")
            return OperationResult.error_result("An unexpected error occurred")