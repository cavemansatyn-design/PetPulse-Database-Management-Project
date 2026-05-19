"""
Database connection module for PetPulse.
Uses mysql-connector-python to connect to MySQL.
Set DB_PASSWORD env var to override default (or edit below).
"""

import os
import mysql.connector


def get_connection():
    """
    Creates and returns a MySQL database connection.
    Connects to petpulse database on localhost.
    """
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", "Satyinian@36"),
        database=os.getenv("DB_NAME", "petpulse")
    )
