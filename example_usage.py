"""
Example usage of the refactored User Management System
"""

from models import UserRole, CreateUserRequest, UpdateUserRequest
from user_manager_after import UserService


def main():
    """Demonstrate the refactored user management system"""
    
    # Initialize the service (dependencies are injected automatically)
    user_service = UserService()
    
    print("=== User Management System Demo ===\n")
    
    # Example 1: Create a new user
    print("1. Creating a new user...")
    create_request = CreateUserRequest(
        username="john_doe",
        email="john.doe@example.com",
        password="SecurePass123!",
        role=UserRole.USER
    )
    
    result = user_service.create_user(create_request)
    print(f"Result: {result.to_dict()}\n")
    
    if result.success:
        user_id = result.data['id']
        
        # Example 2: Authenticate user
        print("2. Authenticating user...")
        auth_result = user_service.authenticate_user("john_doe", "SecurePass123!")
        print(f"Authentication result: {auth_result.to_dict()}\n")
        
        # Example 3: Update user
        print("3. Updating user...")
        update_request = UpdateUserRequest(
            email="john.doe.updated@example.com",
            role=UserRole.MODERATOR
        )
        
        update_result = user_service.update_user(user_id, update_request)
        print(f"Update result: {update_result.to_dict()}\n")
        
        # Example 4: Get user by ID
        print("4. Getting user by ID...")
        get_result = user_service.get_user_by_id(user_id)
        print(f"Get user result: {get_result.to_dict()}\n")
        
        # Example 5: Create another user
        print("5. Creating an admin user...")
        admin_request = CreateUserRequest(
            username="admin_user",
            email="admin@example.com",
            password="AdminPass456!",
            role=UserRole.ADMIN
        )
        
        admin_result = user_service.create_user(admin_request)
        print(f"Admin creation result: {admin_result.to_dict()}\n")
        
        # Example 6: Get all users
        print("6. Getting all users...")
        all_users_result = user_service.get_all_users()
        print(f"All users: {all_users_result.to_dict()}\n")
        
        # Example 7: Get users by role
        print("7. Getting admin users...")
        admin_users_result = user_service.get_users_by_role(UserRole.ADMIN)
        print(f"Admin users: {admin_users_result.to_dict()}\n")
        
        # Example 8: Delete user (soft delete)
        print("8. Deleting user...")
        delete_result = user_service.delete_user(user_id)
        print(f"Delete result: {delete_result.to_dict()}\n")
    
    # Example 9: Demonstrate validation errors
    print("9. Demonstrating validation errors...")
    invalid_request = CreateUserRequest(
        username="ab",  # Too short
        email="invalid-email",  # Invalid format
        password="weak",  # Too weak
        role=UserRole.USER
    )
    
    invalid_result = user_service.create_user(invalid_request)
    print(f"Validation error result: {invalid_result.to_dict()}\n")
    
    # Example 10: Demonstrate authentication failure
    print("10. Demonstrating authentication failure...")
    failed_auth = user_service.authenticate_user("nonexistent", "wrongpassword")
    print(f"Failed authentication: {failed_auth.to_dict()}\n")
    
    print("=== Demo Complete ===")


if __name__ == "__main__":
    main()