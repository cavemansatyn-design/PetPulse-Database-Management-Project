"""
Run this once to create triggers in the petpulse database.
Execute: python setup_triggers.py
"""

from db import get_connection

TRIGGERS = [
    # Trigger 1: Prevent duplicate vet+timeslot on insert
    """
    DROP TRIGGER IF EXISTS prevent_duplicate_vet_timeslot;
    """,
    """
    CREATE TRIGGER prevent_duplicate_vet_timeslot
    BEFORE INSERT ON appointment
    FOR EACH ROW
    BEGIN
        IF EXISTS (
            SELECT 1 FROM appointment
            WHERE license_no = NEW.license_no AND time_slot = NEW.time_slot
        ) THEN
            SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Vet already has an appointment at this time slot';
        END IF;
    END
    """,
    # Trigger 2: Auto-set status to Completed when time_slot is in past on update
    """
    DROP TRIGGER IF EXISTS auto_complete_past_appointment;
    """,
    """
    CREATE TRIGGER auto_complete_past_appointment
    BEFORE UPDATE ON appointment
    FOR EACH ROW
    BEGIN
        IF NEW.time_slot < NOW() THEN
            SET NEW.status = 'Completed';
        END IF;
    END
    """,
    # Trigger 3: Prevent booking appointment in the past
"""
DROP TRIGGER IF EXISTS prevent_past_appointment;
""",
"""
CREATE TRIGGER prevent_past_appointment
BEFORE INSERT ON appointment
FOR EACH ROW
BEGIN
    IF NEW.time_slot < NOW() THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Cannot book appointment in the past';
    END IF;
END;
""",
]

def main():
    conn = get_connection()
    cursor = conn.cursor()
    for i, sql in enumerate(TRIGGERS):
        try:
            cursor.execute(sql)
            conn.commit()
            print(f"OK: Trigger statement {i+1}")
        except Exception as e:
            print(f"Error on statement {i+1}: {e}")
    cursor.close()
    conn.close()
    print("Done. Triggers are now active.")

if __name__ == "__main__":
    main()
