import sys
import os

# Fix import path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import mysql.connector
from config import Config

def get_db_connection():
    return mysql.connector.connect(
        host=Config.DB_HOST,
        user=Config.DB_USER,
        password=Config.DB_PASSWORD,
        database=Config.DB_NAME
    )

if __name__ == "__main__":
    try:
        conn = get_db_connection()
        print("Connected successfully!")
        
        # Don't close immediately for testing
        # Keep connection open
        
    except Exception as e:
        print("Connection failed:", e)