import sqlite3

def migrate():
    conn = sqlite3.connect('properties.db')
    cursor = conn.cursor()

    # Add role column
    try:
        cursor.execute("ALTER TABLE users ADD COLUMN role TEXT DEFAULT 'user'")
        print("Added 'role' column to users table.")
    except sqlite3.OperationalError as e:
        print("Role column might already exist:", e)

    # Create bookings table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            property_id INTEGER,
            booking_date DATETIME DEFAULT CURRENT_TIMESTAMP,
            status TEXT DEFAULT 'Pending',
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(property_id) REFERENCES properties(id)
        )
    ''')
    print("Checked/Created 'bookings' table.")

    # Create property_images table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS property_images (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            property_id INTEGER,
            image TEXT,
            FOREIGN KEY(property_id) REFERENCES properties(id)
        )
    ''')
    print("Checked/Created 'property_images' table.")

    conn.commit()
    conn.close()
    print("Migration complete.")

if __name__ == '__main__':
    migrate()
