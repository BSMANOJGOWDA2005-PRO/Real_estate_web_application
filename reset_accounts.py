import sqlite3
from werkzeug.security import generate_password_hash

def reset_accounts():
    db_path = 'properties.db'
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    print("Starting database accounts reset...")
    
    try:
        # 1. Clear tables (clearing all existing user accounts, bookings, and saved properties)
        cursor.execute("DELETE FROM saved_properties")
        cursor.execute("DELETE FROM bookings")
        cursor.execute("DELETE FROM users")
        
        # Reset autoincrement sequence for users, bookings, saved_properties
        for table in ['users', 'bookings', 'saved_properties']:
            cursor.execute("DELETE FROM sqlite_sequence WHERE name=?", (table,))
            
        print("Cleared all existing user accounts, bookings, and saved properties successfully.")
        
        # 2. Define new accounts
        # Admin
        admin_email = 'admin@gmail.com'
        admin_password = 'admin123'
        admin_hashed = generate_password_hash(admin_password)
        admin_username = 'admin'
        admin_fullname = 'System Admin'
        admin_role = 'admin'
        
        # User 1: Manu
        user1_email = 'manu@gmail.com'
        user1_password = 'manu123'
        user1_hashed = generate_password_hash(user1_password)
        user1_username = 'manu'
        user1_fullname = 'Manu'
        user1_role = 'user'
        
        # User 2: Siddaraju
        user2_email = 'siddarju@gmail.com'
        user2_password = 'siddarju123'
        user2_hashed = generate_password_hash(user2_password)
        user2_username = 'siddarju'
        user2_fullname = 'Siddaraju'
        user2_role = 'user'
        
        # 3. Insert Admin
        cursor.execute("""
            INSERT INTO users (username, password, full_name, email, role) 
            VALUES (?, ?, ?, ?, ?)
        """, (admin_username, admin_hashed, admin_fullname, admin_email, admin_role))
        admin_id = cursor.lastrowid
        print(f"Created Admin account: {admin_email} / {admin_password} (ID: {admin_id})")
        
        # 4. Insert User 1 (Manu)
        cursor.execute("""
            INSERT INTO users (username, password, full_name, email, role) 
            VALUES (?, ?, ?, ?, ?)
        """, (user1_username, user1_hashed, user1_fullname, user1_email, user1_role))
        user1_id = cursor.lastrowid
        print(f"Created User account: {user1_email} / {user1_password} (ID: {user1_id})")
        
        # 5. Insert User 2 (Siddaraju)
        cursor.execute("""
            INSERT INTO users (username, password, full_name, email, role) 
            VALUES (?, ?, ?, ?, ?)
        """, (user2_username, user2_hashed, user2_fullname, user2_email, user2_role))
        user2_id = cursor.lastrowid
        print(f"Created User account: {user2_email} / {user2_password} (ID: {user2_id})")
        
        # 6. Re-assign any existing properties to the new Admin account
        cursor.execute("SELECT COUNT(*) FROM properties")
        prop_count = cursor.fetchone()[0]
        if prop_count > 0:
            cursor.execute("UPDATE properties SET owner_id = ?", (admin_id,))
            print(f"Re-assigned {prop_count} existing properties to Admin account (ID: {admin_id}).")
        
        conn.commit()
        print("All database updates committed successfully!")
        
    except Exception as e:
        conn.rollback()
        print(f"Error occurred: {e}")
    finally:
        conn.close()

if __name__ == '__main__':
    reset_accounts()
