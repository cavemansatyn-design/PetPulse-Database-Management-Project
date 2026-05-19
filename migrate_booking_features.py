"""
Run once on an existing PetPulse database to add booking/payment tables and pet.row_version.
Execute: python migrate_booking_features.py
"""

from db import get_connection


def main():
    conn = get_connection()
    cur = conn.cursor()
    stmts = [
        """
        CREATE TABLE IF NOT EXISTS slot_hold (
            hold_id INT PRIMARY KEY AUTO_INCREMENT,
            license_no INT NOT NULL,
            slot_time DATETIME NOT NULL,
            owner_id INT NOT NULL,
            pet_id INT NOT NULL,
            category VARCHAR(50) NOT NULL,
            session_ref VARCHAR(64) NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (license_no) REFERENCES veterinarian(license_no) ON DELETE CASCADE,
            FOREIGN KEY (owner_id) REFERENCES pet_owner(owner_id) ON DELETE CASCADE,
            FOREIGN KEY (pet_id) REFERENCES pet(pet_id) ON DELETE CASCADE,
            UNIQUE KEY uq_vet_slot (license_no, slot_time)
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS payment_log (
            log_id INT PRIMARY KEY AUTO_INCREMENT,
            owner_id INT NOT NULL,
            appt_id INT NULL,
            license_no INT NULL,
            slot_time DATETIME NULL,
            amount DECIMAL(10,2) NULL,
            status VARCHAR(40) NOT NULL,
            client_message VARCHAR(500) NOT NULL,
            detail VARCHAR(500) NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (owner_id) REFERENCES pet_owner(owner_id) ON DELETE CASCADE
        )
        """,
    ]
    for sql in stmts:
        try:
            cur.execute(sql)
            conn.commit()
            print("OK:", sql.strip()[:60], "...")
        except Exception as e:
            print("Skip or error:", e)
            conn.rollback()

    try:
        cur.execute("ALTER TABLE pet ADD COLUMN row_version INT NOT NULL DEFAULT 0")
        conn.commit()
        print("OK: Added pet.row_version")
    except Exception as e:
        print("pet.row_version:", e)
        conn.rollback()

    cur.close()
    conn.close()
    print("Done.")


if __name__ == "__main__":
    main()
