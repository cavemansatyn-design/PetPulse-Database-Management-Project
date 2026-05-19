"""
Populate PetPulse database with demo data including passwords.
Run after schema setup. Execute: python seed_data.py
Default password for all users: demo123
"""

from db import get_connection
from werkzeug.security import generate_password_hash

DEMO_PASSWORD = "demo123"
PW_HASH = generate_password_hash(DEMO_PASSWORD)


def run_sql(cursor, sql, params=None):
    cursor.execute(sql, params or ())


def main():
    conn = get_connection()
    cursor = conn.cursor()

    try:
        # Clear existing data (comment out the 6 lines below to preserve existing data)
        cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
        cursor.execute("DELETE FROM vaccination")
        cursor.execute("DELETE FROM appointment")
        cursor.execute("DELETE FROM pet")
        cursor.execute("DELETE FROM veterinarian")
        cursor.execute("DELETE FROM pet_owner")
        cursor.execute("SET FOREIGN_KEY_CHECKS = 1")

        # Pet owners
        owners = [
            (1, "Rahul Sharma", "9876543210", "Mumbai, Maharashtra", PW_HASH),
            (2, "Anita Verma", "9123456789", "Delhi, NCR", PW_HASH),
            (3, "Priya Patel", "9988776655", "Bangalore, Karnataka", PW_HASH),
            (4, "Vikram Singh", "9876123456", "Pune, Maharashtra", PW_HASH),
            (5, "Sneha Reddy", "9123456780", "Hyderabad, Telangana", PW_HASH),
        ]
        for o in owners:
            run_sql(cursor, """
                INSERT INTO pet_owner (owner_id, name, contact, address, password_hash)
                VALUES (%s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE password_hash = VALUES(password_hash)
            """, o)

        # Veterinarians
        vets = [
            (101, "Dr. Mehta", "General Practice", "Mumbai Central", 700.00, PW_HASH),
            (102, "Dr. Singh", "Surgery", "Delhi South", 1200.00, PW_HASH),
            (103, "Dr. Nair", "Dermatology", "Bangalore East", 800.00, PW_HASH),
            (104, "Dr. Kapoor", "Emergency Care", "Pune West", 1500.00, PW_HASH),
            (105, "Dr. Reddy", "Exotic Animals", "Hyderabad Central", 900.00, PW_HASH),
        ]
        for v in vets:
            run_sql(cursor, """
                INSERT INTO veterinarian (license_no, name, specialization, clinic_location, consultation_fee, password_hash)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE password_hash = VALUES(password_hash)
            """, v)

        # Pets
        pets = [
            (201, "Rex", "German Shepherd", "2020-03-15", 28.5, "None", 1),
            (202, "Buddy", "Golden Retriever", "2019-07-22", 32.0, "Dust", 1),
            (203, "Whiskers", "Persian", "2021-01-10", 4.2, None, 2),
            (204, "Max", "Labrador", "2018-11-05", 30.0, "Chicken", 2),
            (205, "Luna", "Beagle", "2020-06-18", 12.5, None, 3),
            (206, "Charlie", "Poodle", "2022-02-12", 8.0, "Pollen", 3),
            (207, "Rocky", "Boxer", "2019-09-25", 35.0, None, 4),
            (208, "Coco", "Parrot", "2021-04-08", 0.5, None, 5),
        ]
        for p in pets:
            run_sql(cursor, """
                INSERT INTO pet (pet_id, name, breed, dob, weight, allergies, owner_id)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE name=VALUES(name), breed=VALUES(breed), weight=VALUES(weight)
            """, p)

        # Appointments
        from datetime import datetime, timedelta
        base = datetime.now().replace(hour=10, minute=0, second=0, microsecond=0)
        appointments = [
            (301, base + timedelta(days=1), "Scheduled", "Regular", 201, 101),
            (302, base + timedelta(days=2), "Scheduled", "Regular", 203, 101),
            (303, base - timedelta(days=5), "Scheduled", "Regular", 204, 102),  # Past - for trigger test
            (304, base + timedelta(days=3), "Scheduled", "Emergency", 205, 104),
            (305, base + timedelta(days=4), "Scheduled", "Surgery", 207, 102),
        ]
        for a in appointments:
            run_sql(cursor, """
                INSERT INTO appointment (appt_id, time_slot, status, category, pet_id, license_no)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE time_slot=VALUES(time_slot), status=VALUES(status)
            """, a)

        # Vaccinations
        vaccinations = [
            (1, 201, "Rabies", "2023-01-15", "2024-01-15"),
            (2, 201, "DHPP", "2023-02-20", "2024-02-20"),
            (1, 203, "Rabies", "2023-03-10", "2024-03-10"),
            (1, 204, "Rabies", "2022-11-01", "2023-11-01"),
        ]
        for vac in vaccinations:
            run_sql(cursor, """
                INSERT INTO vaccination (vac_id, pet_id, type, date_administered, next_due_date)
                VALUES (%s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE next_due_date=VALUES(next_due_date)
            """, vac)

        conn.commit()
        print("Seed data created successfully!")
        print(f"  - {len(owners)} pet owners")
        print(f"  - {len(vets)} veterinarians")
        print(f"  - {len(pets)} pets")
        print(f"  - {len(appointments)} appointments")
        print(f"  - {len(vaccinations)} vaccinations")
        print(f"\n  Default password for all users: {DEMO_PASSWORD}")

    except Exception as e:
        conn.rollback()
        print(f"Error: {e}")
        raise
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    main()
