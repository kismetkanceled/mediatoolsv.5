import sqlite3
import os
from config.config_loader import config

def get_db_connection(db_type='files'):
    """
    Creates a database connection.
    db_type: 'files' or 'tasks'
    """
    if db_type == 'tasks':
        db_path = config.get('database.tasks_db', 'tasks.db')
    else:
        db_path = config.get('database.files_db', 'files.db')

    # Self-Healing: Ensure directory exists (Fixes Docker mount issues)
    db_dir = os.path.dirname(db_path)
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initializes the database tables if they don't exist."""
    
    # 1. Initialize Files DB
    try:
        conn = get_db_connection('files')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS files (
                uuid TEXT PRIMARY KEY,
                original_filename TEXT,
                file_type TEXT,
                size_bytes INTEGER,
                storage_path TEXT,
                status TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Error initializing Files DB: {e}")

    # 2. Initialize Tasks DB
    try:
        conn = get_db_connection('tasks')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS tasks (
                id TEXT PRIMARY KEY,
                type TEXT,
                status TEXT,
                result TEXT,
                error TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Error initializing Tasks DB: {e}")