"""
Add password_hash columns to pet_owner and veterinarian tables.
Run once if you have an existing database without passwords.
Execute: python migrate_add_password.py
"""

from db import get_connection
from werkzeug.security import generate_password_hash

# Default demo password for all pre-existing users
DEMO_PASSWORD = "demo123"

def main():
    conn = get_connection()
    cursor = conn.cursor()
    try:
        # Add password_hash to pet_owner if not exists
        try:
            cursor.execute("ALTER TABLE pet_owner ADD COLUMN password_hash VARCHAR(255)")
            conn.commit()
            print("Added password_hash to pet_owner")
        except Exception as e:
            if "Duplicate column" in str(e):
                print("pet_owner.password_hash already exists")
            else:
                raise

        # Add password_hash to veterinarian if not exists
        try:
            cursor.execute("ALTER TABLE veterinarian ADD COLUMN password_hash VARCHAR(255)")
            conn.commit()
            print("Added password_hash to veterinarian")
        except Exception as e:
            if "Duplicate column" in str(e):
                print("veterinarian.password_hash already exists")
            else:
                raise

        # Set default password for existing users
        pw_hash = generate_password_hash(DEMO_PASSWORD)
        cursor.execute("UPDATE pet_owner SET password_hash = %s WHERE password_hash IS NULL", (pw_hash,))
        cursor.execute("UPDATE veterinarian SET password_hash = %s WHERE password_hash IS NULL", (pw_hash,))
        conn.commit()
        print(f"Set default password '{DEMO_PASSWORD}' for existing users without password")
    finally:
        cursor.close()
        conn.close()
    print("Migration complete.")

if __name__ == "__main__":
    main()
