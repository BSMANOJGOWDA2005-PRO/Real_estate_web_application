import sqlite3

def migrate_bookings():
    conn = sqlite3.connect('properties.db')
    cursor = conn.cursor()
    
    # Check if bookings table exists
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='bookings'")
    table_exists = cursor.fetchone()
    
    if not table_exists:
        print("Bookings table does not exist. Creating it now...")
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                property_id INTEGER,
                user_full_name TEXT,
                email_id TEXT,
                phone_number TEXT,
                property_name TEXT,
                booking_date DATETIME DEFAULT CURRENT_TIMESTAMP,
                status TEXT DEFAULT 'Pending',
                FOREIGN KEY(user_id) REFERENCES users(id),
                FOREIGN KEY(property_id) REFERENCES properties(id)
            )
        ''')
        print("Bookings table created successfully.")
    else:
        print("Bookings table exists. Checking columns...")
        # Get column names
        cursor.execute("PRAGMA table_info(bookings)")
        columns = [col[1] for col in cursor.fetchall()]
        
        columns_to_add = {
            'user_full_name': 'TEXT',
            'email_id': 'TEXT',
            'phone_number': 'TEXT',
            'property_name': 'TEXT'
        }
        
        for col_name, col_type in columns_to_add.items():
            if col_name not in columns:
                try:
                    cursor.execute(f"ALTER TABLE bookings ADD COLUMN {col_name} {col_type}")
                    print(f"Added column '{col_name}' to bookings table.")
                except sqlite3.OperationalError as e:
                    print(f"Error adding column '{col_name}': {e}")
            else:
                print(f"Column '{col_name}' already exists in bookings table.")
                
    conn.commit()
    conn.close()
    print("Database migration check completed.")

if __name__ == '__main__':
    migrate_bookings()
