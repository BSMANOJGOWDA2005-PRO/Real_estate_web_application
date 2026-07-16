import sqlite3

def clear_bookings():
    conn = sqlite3.connect('properties.db')
    cursor = conn.cursor()
    try:
        # Delete all records from bookings
        cursor.execute("DELETE FROM bookings")
        # Reset autoincrement sequence
        cursor.execute("DELETE FROM sqlite_sequence WHERE name='bookings'")
        conn.commit()
        print("Successfully cleared all bookings and reset sequences in 'properties.db'.")
    except Exception as e:
        print(f"Error clearing bookings: {e}")
    finally:
        conn.close()

if __name__ == '__main__':
    clear_bookings()
