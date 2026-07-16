import sqlite3

def clear_user():
    conn = sqlite3.connect('properties.db')
    cursor = conn.cursor()
    cursor.execute("DELETE FROM users WHERE email='testuser@gmail.com'")
    conn.commit()
    conn.close()
    print("Deleted testuser successfully.")

if __name__ == '__main__':
    clear_user()
