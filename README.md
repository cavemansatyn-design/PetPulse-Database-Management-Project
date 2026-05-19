# PetPulse

**PetPulse** is a Flask + MySQL web app for managing pet clinics: pet owners can register pets, browse veterinarians, book appointments, and run reports; veterinarians manage schedules and patient records. Built for a DBMS coursework project — it emphasizes SQL queries, triggers, sorting via `ORDER BY`, and role-based views.

[**Demo walkthrough on YouTube**](https://www.youtube.com/watch?v=bv4d8ecaqzE)

<p align="center">
  <img src="docs/screenshots/login-pet-owner.png" alt="PetPulse login — Pet Owner tab" width="720" />
</p>

---

## Table of contents

- [Features](#features)
- [Screenshots](#screenshots)
- [Quick start](#quick-start)
- [Demo credentials](#demo-credentials)
- [User flows](#user-flows)
- [Routes & features](#routes--features)
- [Sorting (query-based)](#sorting-query-based)
- [Reports (SQL queries)](#reports-sql-queries)
- [Database triggers](#database-triggers)
- [TA test checklist](#test-cases-for-ta)
- [Project structure](#project-structure)
- [Environment variables](#environment-variables)
- [Video demo](#video-demo)
- [License](#license)

---

## Features

- **Dual roles:** Pet Owner and Veterinarian logins with separate dashboards.
- **Registration** for owners (Owner ID assigned) and vets (License No).
- **Pets CRUD-lite:** Add pets with breed, DOB, weight, allergies (`/add-pet`); editable pet flows via templates where applicable.
- **Find a vet** directory with specialization and workload-style sorting (`/vets`).
- **Appointments:** Book visits; list and sort appointments (`/book`, `/appointments`).
- **Reports:** Role-specific parameterized SQL queries (`/queries`).
- **Transactions demo (Task 6):** Demonstrates isolation / uncommitted work (`/transaction-demo`).
- **Database triggers:** Double-booking guard and automatic completion for past appointments.
- **Modern UI:** Teal/orange themed interface (see screenshots below).

---

## Screenshots

### Login — Pet Owner

![Login screen — Pet Owner tab](docs/screenshots/login-pet-owner.png)

### Login — Veterinarian

![Login screen — Veterinarian tab](docs/screenshots/login-veterinarian.png)

### Dashboard — Pet Owner

![Pet owner dashboard](docs/screenshots/dashboard-pet-owner.png)

### Dashboard — Veterinarian

![Veterinarian dashboard](docs/screenshots/dashboard-veterinarian.png)

### Find a vet

![Find a vet — sortable directory](docs/screenshots/find-vet.png)

### My appointments

![My appointments — sortable table](docs/screenshots/my-appointments.png)

### My pets

![My pets — sortable records](docs/screenshots/my-pets.png)

### Reports

![Reports — select and run queries](docs/screenshots/reports.png)

---

## Quick start

### Prerequisites

- Python 3.8+
- MySQL Server

Install dependencies:

```bash
pip install -r requirements.txt
```

### Setup

1. **Create the database**

   ```sql
   CREATE DATABASE petpulse;
   ```

2. **Run schema** (fresh install)

   ```bash
   mysql -u root -p petpulse < schema.sql
   ```

   If tables already exist and you only need password columns:

   ```bash
   python migrate_add_password.py
   ```

3. **Seed demo data**

   ```bash
   python seed_data.py
   ```

   Loads sample owners, veterinarians, pets, appointments, and vaccinations. Default password for seeded users is **`demo123`**.

4. **Create triggers**

   ```bash
   python setup_triggers.py
   ```

5. **Run the app**

   ```bash
   python app.py
   ```

6. Open **http://127.0.0.1:5000**

---

## Demo credentials

Use these **after seeding** (see `seed_data.py` for exact rows).

| Role | Field | Example values | Password |
|------|--------|-----------------|----------|
| Pet Owner | Owner ID | `1`, `2`, `3`, `4`, `5` | `demo123` |
| Veterinarian | License No | `101`, `102`, `103`, `104`, `105` | `demo123` |

From the login UI you can switch tabs between **Pet Owner** and **Veterinarian**. New accounts can register from the login page (**Register** link).

---

## User flows

### Pet owner

1. Register or sign in with Owner ID + password  
2. **Add Pet** → register pets  
3. **Find a Vet** → browse by specialization / metrics  
4. **Book Appointment** → pet, vet, time slot, category  
5. **My Appointments** / **My Pets** → review records (sortable)  
6. **Reports** → owner-specific queries  
7. Optional: **Transaction Demo (Task 6)** from the dashboard  

### Veterinarian

1. Sign in with License No + password  
2. **My Schedule** (via vets flow for vets) → your appointments  
3. **Patient Records** (pets listing for vets)  
4. **Reports** → veterinarian queries  
5. Optional: **Transaction Demo (Task 6)**  

---

## Routes & features

| Route | Access | Description |
|-------|--------|--------------|
| `/` | Authenticated | Role-specific dashboard |
| `/login` | Public | Login (Owner ID or License + password) |
| `/register` | Public | New owner or vet |
| `/logout` | Authenticated | End session |
| `/change-password` | Authenticated | Update password |
| `/add-pet` | Owner | Add a pet |
| `/book` | Owner | Book an appointment |
| `/appointments` | Owner | My appointments (sortable) |
| `/pets` | Both | Owners: their pets; Vets: patient view (sortable) |
| `/vets` | Both | Owners: find vets; Vets: schedule-style view (sortable) |
| `/queries` | Both | Reports (role-specific queries) |
| `/transaction-demo` | Authenticated | DB transaction / isolation demonstration |

---

## Sorting (query-based)

Sorting is done in SQL with `ORDER BY` (passed safely as controlled options from the UI):

| Screen | Sort options |
|--------|----------------|
| Pets | ID, Name, Breed, Weight, DOB |
| Appointments | Newest/Oldest, Status, Category, Pet name |
| Find a Vet / Vet list | Appointment count, Name, Specialization |

---

## Reports (SQL queries)

Role-specific dropdown queries on **`/queries`**. Typical concepts covered: `WHERE`, `JOIN`, `GROUP BY`, `COUNT`, `DISTINCT`, subqueries, `CURDATE()`, and `LIMIT`.

### Owner queries

| # | Query | SQL concepts |
|---|-------|----------------|
| 1 | Pets with weight > 20 kg | `WHERE`, `ORDER BY` |
| 3 | Distinct veterinarian specializations | `DISTINCT` |
| 4 | Vaccinations due (`next_due_date` after today) | `CURDATE()`, `WHERE` |
| 6 | Owners with pet count | `GROUP BY`, `COUNT`, `LEFT JOIN` |
| 7 | Appointments by category | `GROUP BY`, `COUNT` |
| 9 | Pets with allergies | `WHERE` |
| 10 | Upcoming scheduled appointments | `JOIN`, `WHERE`, `LIMIT` |

### Veterinarian queries

| # | Query | SQL concepts |
|---|-------|----------------|
| 2 | All pet names (alphabetical) | `ORDER BY` |
| 3 | Distinct specializations | `DISTINCT` |
| 4 | Vaccinations due | `CURDATE()` |
| 5 | Pets that have appointments | Subquery / `IN` |
| 6 | Owners with pet count | `GROUP BY` |
| 7 | Appointments by category | `GROUP BY` |
| 8 | Vets with appointment count | `JOIN`, `GROUP BY` |
| 9 | Pets with allergies | `WHERE` |
| 10 | Upcoming appointments | `JOIN`, `WHERE`, `LIMIT` |

---

## Database triggers

### Trigger 1 — Prevent duplicate vet time slot

- **On:** `INSERT` into `appointment`
- **Effect:** Blocks if the veterinarian already has an appointment at that `time_slot`
- **Message:** `"Vet already has an appointment at this time slot"`

### Trigger 2 — Auto-complete past appointments

- **On:** `UPDATE` on `appointment`
- **Effect:** If `time_slot` is in the past, `status` is set to `Completed`

Quick manual check:

```sql
UPDATE appointment SET status='Scheduled' WHERE appt_id=303;
UPDATE appointment SET time_slot='2020-01-01 10:00:00' WHERE appt_id=303;
SELECT status FROM appointment WHERE appt_id=303;
-- Expect: Completed
```

---

## Test cases for TA

| # | Test case | Expected result |
|---|-----------|-----------------|
| 1 | Owner login | Dashboard: Add Pet, Find Vet, Book, My Appointments, My Pets, Reports, Transaction Demo |
| 2 | Add pet | Pet linked to logged-in owner; success feedback |
| 3 | Book appointment | Appointment visible under My Appointments |
| 4 | Same vet + same time | Trigger error (double booking) |
| 5 | My Appointments | Only that owner’s rows |
| 6 | Vet login | Schedule / workflow appropriate to vet role |
| 7 | Find a Vet | Sorted directory with specialization and counts |
| 8 | Booking form | Vet dropdown shows identifiable vet info |
| 9 | Back-date appointment slot | Status becomes Completed (trigger) |
| 10 | Reports | Different queries for owner vs vet |
| 11 | Sorting | Pets, appointments, vets respond to sort controls |
| 12 | Registration | New user can register and log in |
| 13 | Change password | Authenticated password update works |

---

## Project structure

```
petpulse/
├── app.py                 # Flask routes, auth, queries
├── db.py                  # MySQL connection helper
├── schema.sql             # Database schema
├── seed_data.py           # Demo dataset
├── setup_triggers.py      # Trigger installation
├── migrate_add_password.py
├── migrate_booking_features.py
├── requirements.txt
├── TA_DEMO_FLOW.txt
├── TA_TASK6_DEMO_FLOW.txt
├── docs/
│   └── screenshots/       # README assets (UI captures)
└── templates/
    ├── base.html
    ├── login.html
    ├── register.html
    ├── change_password.html
    ├── index.html
    ├── add_pet.html
    ├── book.html
    ├── appointments.html
    ├── pets.html
    ├── vets.html
    ├── queries.html
    ├── transaction.html
    ├── payment.html
    ├── payment_log.html
    ├── edit_pet.html
    └── edit_pets.html
```

---

## Environment variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DB_HOST` | `localhost` | MySQL host |
| `DB_USER` | `root` | MySQL user |
| `DB_PASSWORD` | *(set in your env)* | MySQL password |
| `DB_NAME` | `petpulse` | Database name |

Configure these in your shell or a local `.env` mechanism if you use one (do not commit secrets).

---

## Video demo

- **YouTube:** [PetPulse demo / walkthrough](https://www.youtube.com/watch?v=bv4d8ecaqzE)

---

## License

DBMS coursework — educational use.
