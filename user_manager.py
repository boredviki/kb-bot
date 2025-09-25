import json
import hashlib
import os
from datetime import datetime

USERS_FILE = 'users.json'

def load_users():
    if not os.path.exists(USERS_FILE):
        return {}
    with open(USERS_FILE, 'r') as f:
        return json.load(f)

def save_users(users):
    with open(USERS_FILE, 'w') as f:
        json.dump(users, f, indent=2)

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

class UserManager:
    def __init__(self):
        self.users = load_users()

    def add_user(self, username, password, is_admin=False):
        if username in self.users:
            raise ValueError('User already exists')
        self.users[username] = {
            'password': hash_password(password),
            'is_admin': is_admin,
            'created': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'active': True,
            'upload_allowed': True  # Default to allowing uploads
        }
        save_users(self.users)

    def authenticate(self, username, password):
        user = self.users.get(username)
        if not user or not user.get('active', True):
            return False
        return user['password'] == hash_password(password)

    def change_password(self, username, new_password):
        if username not in self.users:
            raise ValueError('User does not exist')
        self.users[username]['password'] = hash_password(new_password)
        save_users(self.users)

    def is_admin(self, username):
        user = self.users.get(username)
        return user and user.get('is_admin', False)

    def deactivate_user(self, username):
        if username in self.users:
            self.users[username]['active'] = False
            save_users(self.users)

    def activate_user(self, username):
        if username in self.users:
            self.users[username]['active'] = True
            save_users(self.users)

    def delete_user(self, username):
        if username in self.users and not self.users[username].get('active', True):
            del self.users[username]
            save_users(self.users)

    def set_upload_permission(self, username, allowed):
        """Set upload permission for a user"""
        if username in self.users:
            self.users[username]['upload_allowed'] = allowed
            save_users(self.users)

    def can_upload(self, username):
        """Check if user is allowed to upload files"""
        user = self.users.get(username)
        if not user or not user.get('active', True):
            return False
        return user.get('upload_allowed', True)  # Default to True for backward compatibility

    def get_all_users(self):
        # Ensure all users have created, active, and upload_allowed fields for backward compatibility
        changed = False
        for u, data in self.users.items():
            if 'created' not in data:
                data['created'] = 'N/A'
                changed = True
            if 'active' not in data:
                data['active'] = True
                changed = True
            if 'upload_allowed' not in data:
                data['upload_allowed'] = True  # Default to allowing uploads
                changed = True
        if changed:
            save_users(self.users)
        return [
            {
                'username': u,
                'is_admin': data.get('is_admin', False),
                'created': data.get('created', 'N/A'),
                'active': data.get('active', True),
                'upload_allowed': data.get('upload_allowed', True)
            }
            for u, data in self.users.items()
        ]
