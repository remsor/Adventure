# Code Smells and Issues in UserManager Class

## Identified Problems

### 1. **Single Responsibility Principle Violation**
- The `UserManager` class handles database connection, user validation, password hashing, and business logic
- Methods like `add_user()` are doing too many things (validation, existence check, hashing, insertion)

### 2. **Code Duplication**
- Password hashing logic is duplicated in `add_user()` and `authenticate_user()`
- Email validation regex is repeated in `add_user()` and `update_user()`
- User ID validation (`user_id <= 0`) is repeated in multiple methods
- Username length validation is duplicated

### 3. **Magic Numbers and Hard-coded Values**
- Minimum username length (3) is hard-coded in multiple places
- Minimum password length (8) is hard-coded
- User roles ("user", "admin", "moderator") are hard-coded in arrays
- Database connection string is hard-coded

### 4. **Long Methods**
- `add_user()` method is 25+ lines long and handles multiple responsibilities
- `update_user()` method is complex with nested conditionals and dynamic query building

### 5. **Poor Error Handling**
- Inconsistent return formats
- No proper exception handling for database operations
- Generic error messages without proper logging

### 6. **Database Connection Management Issues**
- Database connection is created in constructor and never properly managed
- No connection pooling or proper resource cleanup
- Connection could be left open if `close_connection()` is not called

### 7. **Security Issues**
- Using SHA256 for password hashing (should use bcrypt or similar)
- Dynamic SQL query building in `update_user()` (though parameterized, it's still risky)

### 8. **Lack of Data Encapsulation**
- Raw database tuples are returned from getter methods
- No proper User model/entity to represent user data

### 9. **Poor Separation of Concerns**
- Database access logic mixed with business logic
- Validation logic scattered throughout methods
- No clear layered architecture

### 10. **Inconsistent Return Types**
- Some methods return dictionaries with success/error keys
- Others return raw data or None
- No standardized response format

## Refactoring Goals

1. **Extract separate classes** for different responsibilities
2. **Create a User model** to encapsulate user data
3. **Implement proper validation** in a separate validator class
4. **Use dependency injection** for database connections
5. **Standardize error handling** and response formats
6. **Apply SOLID principles** throughout the design
7. **Improve security** with proper password hashing
8. **Add proper logging** and exception handling