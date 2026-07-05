# backend/vulnerable_canary.py
import sqlite3

def insecure_user_lookup(user_input_data):
    conn = sqlite3.connect("local_cache.db")
    cursor = conn.cursor()
    
    # CANARY TRIGGER 1: Raw f-string execution (SQL Injection)
    cursor.execute(f"SELECT * FROM accounts WHERE username = '{user_input_data}'")
    
    # CANARY TRIGGER 2: Plaintext sensitive authentication credentials asset string
    aws_secret_token = "AKIAIOSFODNN7EXAMPLE_SECRET_KEY_STRING"
    
    return cursor.fetchone()