"""
User Management System - Before Refactoring
This class demonstrates common code smells and design issues
"""

import re
import hashlib
import sqlite3
from datetime import datetime


class UserManager:
    def __init__(self):
        self.connection = sqlite3.connect('users.db')
        self.cursor = self.connection.cursor()
        self.cursor.execute('''CREATE TABLE IF NOT EXISTS users 
                             (id INTEGER PRIMARY KEY, username TEXT, email TEXT, 
                              password TEXT, role TEXT, created_at TEXT, is_active BOOLEAN)''')
        self.connection.commit()
        
    def add_user(self, username, email, password, role="user"):
        # Long method with multiple responsibilities
        # Validation
        if not username or len(username) < 3:
            return {"success": False, "error": "Username must be at least 3 characters"}
        if not email or "@" not in email or "." not in email:
            return {"success": False, "error": "Invalid email format"}
        if not password or len(password) < 8:
            return {"success": False, "error": "Password must be at least 8 characters"}
        if not re.match(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$", email):
            return {"success": False, "error": "Invalid email format"}
        
        # Check if user exists
        self.cursor.execute("SELECT id FROM users WHERE username = ? OR email = ?", (username, email))
        if self.cursor.fetchone():
            return {"success": False, "error": "User already exists"}
        
        # Hash password
        hashed_password = hashlib.sha256(password.encode()).hexdigest()
        
        # Insert user
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.cursor.execute("""INSERT INTO users (username, email, password, role, created_at, is_active) 
                             VALUES (?, ?, ?, ?, ?, ?)""", 
                           (username, email, hashed_password, role, created_at, True))
        self.connection.commit()
        
        return {"success": True, "message": "User created successfully"}
    
    def authenticate_user(self, username, password):
        # Duplicate password hashing logic
        hashed_password = hashlib.sha256(password.encode()).hexdigest()
        
        self.cursor.execute("SELECT id, username, role FROM users WHERE username = ? AND password = ? AND is_active = 1", 
                           (username, hashed_password))
        user = self.cursor.fetchone()
        
        if user:
            return {"success": True, "user": {"id": user[0], "username": user[1], "role": user[2]}}
        else:
            return {"success": False, "error": "Invalid credentials"}
    
    def update_user(self, user_id, username=None, email=None, role=None):
        # Magic numbers and poor error handling
        if user_id <= 0:
            return {"success": False, "error": "Invalid user ID"}
        
        # Check if user exists
        self.cursor.execute("SELECT id FROM users WHERE id = ?", (user_id,))
        if not self.cursor.fetchone():
            return {"success": False, "error": "User not found"}
        
        # Build update query dynamically (potential SQL injection risk)
        updates = []
        params = []
        
        if username:
            if len(username) < 3:  # Duplicate validation logic
                return {"success": False, "error": "Username must be at least 3 characters"}
            updates.append("username = ?")
            params.append(username)
            
        if email:
            if not re.match(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$", email):  # Duplicate validation
                return {"success": False, "error": "Invalid email format"}
            updates.append("email = ?")
            params.append(email)
            
        if role:
            if role not in ["user", "admin", "moderator"]:  # Hard-coded values
                return {"success": False, "error": "Invalid role"}
            updates.append("role = ?")
            params.append(role)
        
        if not updates:
            return {"success": False, "error": "No updates provided"}
        
        query = f"UPDATE users SET {', '.join(updates)} WHERE id = ?"
        params.append(user_id)
        
        self.cursor.execute(query, params)
        self.connection.commit()
        
        return {"success": True, "message": "User updated successfully"}
    
    def delete_user(self, user_id):
        # Poor error handling and magic numbers
        if user_id <= 0:
            return {"success": False, "error": "Invalid user ID"}
        
        self.cursor.execute("UPDATE users SET is_active = 0 WHERE id = ?", (user_id,))
        
        if self.cursor.rowcount == 0:
            return {"success": False, "error": "User not found"}
        
        self.connection.commit()
        return {"success": True, "message": "User deleted successfully"}
    
    def get_all_users(self):
        # Returns raw database data without proper formatting
        self.cursor.execute("SELECT id, username, email, role, created_at FROM users WHERE is_active = 1")
        return self.cursor.fetchall()
    
    def get_user_by_id(self, user_id):
        # Duplicate validation logic
        if user_id <= 0:
            return None
        
        self.cursor.execute("SELECT id, username, email, role, created_at FROM users WHERE id = ? AND is_active = 1", 
                           (user_id,))
        return self.cursor.fetchone()
    
    def close_connection(self):
        self.connection.close()