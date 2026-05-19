-- PetPulse Database Schema
-- Run this to create a fresh database (CREATE DATABASE petpulse first)

USE petpulse;

-- Pet owners
CREATE TABLE IF NOT EXISTS pet_owner (
    owner_id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    contact VARCHAR(20) NOT NULL UNIQUE,
    address VARCHAR(255),
    password_hash VARCHAR(255)
);

-- Veterinarians
CREATE TABLE IF NOT EXISTS veterinarian (
    license_no INT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    specialization VARCHAR(100),
    clinic_location VARCHAR(255),
    consultation_fee DECIMAL(10,2) DEFAULT 700.00,
    password_hash VARCHAR(255)
);

-- Pets
CREATE TABLE IF NOT EXISTS pet (
    pet_id INT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    breed VARCHAR(100),
    dob DATE,
    weight DECIMAL(6,2),
    allergies VARCHAR(255),
    owner_id INT NOT NULL,
    FOREIGN KEY (owner_id) REFERENCES pet_owner(owner_id) ON DELETE CASCADE
);

-- Appointments
CREATE TABLE IF NOT EXISTS appointment (
    appt_id INT PRIMARY KEY,
    time_slot DATETIME NOT NULL,
    status VARCHAR(20) DEFAULT 'Scheduled',
    category VARCHAR(50),
    pet_id INT NOT NULL,
    license_no INT NOT NULL,
    FOREIGN KEY (pet_id) REFERENCES pet(pet_id) ON DELETE CASCADE,
    FOREIGN KEY (license_no) REFERENCES veterinarian(license_no) ON DELETE CASCADE
);

-- Vaccinations
CREATE TABLE IF NOT EXISTS vaccination (
    vac_id INT,
    pet_id INT,
    type VARCHAR(100),
    date_administered DATE,
    next_due_date DATE,
    PRIMARY KEY (vac_id, pet_id),
    FOREIGN KEY (pet_id) REFERENCES pet(pet_id) ON DELETE CASCADE
);
