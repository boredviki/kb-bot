import json
import bcrypt
import getpass
import os

USERS_FILE = 'users.json'

def is_sha256_hash(s):
    return isinstance(s, str) and len(s) == 64 and all(c in '0123456789abcdef' for c in s)

def migrate():
    if not os.path.exists(USERS_FILE):
        print('No users.json found.')
        return
    with open(USERS_FILE, 'r') as f:
        users = json.load(f)

    updated = False
    for username, info in users.items():
        pwd = info.get('password')
        if is_sha256_hash(pwd):
            print(f"User '{username}' has SHA-256 password hash.")
            # Prompt for password reset
            new_password = getpass.getpass(f"Enter new password for user '{username}': ")
            hashed = bcrypt.hashpw(new_password.encode(), bcrypt.gensalt()).decode()
            info['password'] = hashed
            updated = True
            print(f"Password for '{username}' updated to bcrypt hash.")

    if updated:
        with open(USERS_FILE, 'w') as f:
            json.dump(users, f, indent=2)
        print('Migration complete. All SHA-256 hashes replaced with bcrypt hashes.')
    else:
        print('No SHA-256 hashes found. No changes made.')

if __name__ == '__main__':
    migrate()