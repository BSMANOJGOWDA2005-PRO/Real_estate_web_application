import sqlite3
from werkzeug.security import generate_password_hash

def reset_admin():
    conn = sqlite3.connect('properties.db')
    cursor = conn.cursor()
    
    email = 'admin@gmail.com'
    password = 'admin123'
    hashed_password = generate_password_hash(password)
    username = 'admin'
    full_name = 'System Admin'
    role = 'admin'
    
    # Check if admin user exists
    cursor.execute("SELECT id FROM users WHERE email=?", (email,))
    user = cursor.fetchone()
    
    if user:
        cursor.execute("UPDATE users SET password=?, role=?, username=?, full_name=? WHERE email=?", 
                       (hashed_password, role, username, full_name, email))
        print(f"Admin account '{email}' updated successfully with password '{password}'.")
    else:
        cursor.execute("INSERT INTO users (username, password, full_name, email, role) VALUES (?, ?, ?, ?, ?)",
                       (username, hashed_password, full_name, email, role))
        print(f"Admin account '{email}' created successfully with password '{password}'.")
        
    conn.commit()
    conn.close()

if __name__ == '__main__':
    reset_admin()
