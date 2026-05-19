"""
Quick check that MySQL credentials match PetPulse settings.
Run from the petpulse folder:

  PowerShell:
    $env:DB_PASSWORD = "your_mysql_password"
    python test_db.py

If you leave DB_PASSWORD unset, this script tries an empty password (common for local root).
"""
from db import get_connection


def main():
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT DATABASE(), VERSION()")
        db, ver = cur.fetchone()
        cur.close()
        conn.close()
        print("OK — Connected to MySQL.")
        print(f"  Database: {db}")
        print(f"  Server:   {ver}")
    except Exception as e:
        print("FAILED — Could not connect.")
        print(f"  Error: {e}")
        print()
        print("Check:")
        print("  1. MySQL Server service is running (Services app or net start MySQL80).")
        print("  2. DB_NAME exists (CREATE DATABASE petpulse;).")
        print("  3. DB_USER / DB_PASSWORD match your MySQL user (often root + your install password).")
        print("  4. In PowerShell: $env:DB_PASSWORD = 'yourpassword'  then  python test_db.py")
        print("  5. If root uses no password, leave DB_PASSWORD unset (empty).")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
