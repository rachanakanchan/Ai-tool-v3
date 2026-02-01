#!/usr/bin/env python3
"""
Migration script to add is_on_retry column to users table.

Run this script once to update the database schema:
    python migrate_add_is_on_retry.py

This adds the is_on_retry column needed for the new progression flow:
- When a user fails and is demoted, is_on_retry = True
- If they fail again while is_on_retry = True, they get locked for 7 days
- On pass, is_on_retry is reset to False
"""

import sqlite3
import os
from pathlib import Path

# Get the database path
DB_PATH = Path(__file__).parent / "instance" / "skillforge.db"

def migrate():
    print(f"Migrating database: {DB_PATH}")
    
    if not DB_PATH.exists():
        print("Database file not found. It will be created when the app starts.")
        return
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Check if column already exists
    cursor.execute("PRAGMA table_info(users)")
    columns = [col[1] for col in cursor.fetchall()]
    
    if "is_on_retry" in columns:
        print("Column 'is_on_retry' already exists. No migration needed.")
        conn.close()
        return
    
    # Add the column
    print("Adding 'is_on_retry' column to users table...")
    cursor.execute("ALTER TABLE users ADD COLUMN is_on_retry BOOLEAN DEFAULT 0")
    
    # Update all existing users to have is_on_retry = False
    cursor.execute("UPDATE users SET is_on_retry = 0 WHERE is_on_retry IS NULL")
    
    conn.commit()
    print("Migration completed successfully!")
    
    # Verify
    cursor.execute("PRAGMA table_info(users)")
    columns = [col[1] for col in cursor.fetchall()]
    print(f"Users table columns: {columns}")
    
    conn.close()

if __name__ == "__main__":
    migrate()

