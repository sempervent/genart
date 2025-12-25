"""SQLite database schema."""

import sqlite3
from pathlib import Path
from typing import Optional
from genart.api.settings import APISettings


def init_db(db_path: Path) -> None:
    """Initialize database schema.
    
    Args:
        db_path: Path to SQLite database file
    """
    db_path.parent.mkdir(parents=True, exist_ok=True)
    
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    
    # Create jobs table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS jobs (
            id TEXT PRIMARY KEY,
            kind TEXT NOT NULL,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL,
            started_at TEXT,
            finished_at TEXT,
            request_json TEXT NOT NULL,
            result_json TEXT,
            error TEXT,
            param_hash TEXT,
            artifact_id TEXT
        )
    """)
    
    # Create artifacts table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS artifacts (
            id TEXT PRIMARY KEY,
            type TEXT NOT NULL,
            path TEXT NOT NULL,
            sha256 TEXT NOT NULL,
            width INTEGER,
            height INTEGER,
            created_at TEXT NOT NULL
        )
    """)
    
    # Create provenance table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS provenance (
            id TEXT PRIMARY KEY,
            job_id TEXT NOT NULL,
            provenance_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    
    # Create recipes table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS recipes (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            recipe_yaml TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    
    # Create kv table for server config
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS kv (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)
    
    # Create taste_profiles table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS taste_profiles (
            name TEXT PRIMARY KEY,
            description TEXT,
            base_meta TEXT NOT NULL,
            parameter_biases TEXT,
            forbidden_zones TEXT,
            default_exploration_goals TEXT,
            created_at TEXT NOT NULL
        )
    """)
    
    # Create indexes
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_jobs_param_hash ON jobs(param_hash)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_artifacts_sha256 ON artifacts(sha256)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_provenance_job_id ON provenance(job_id)")
    
    conn.commit()
    conn.close()


def get_db_connection(db_path: Path) -> sqlite3.Connection:
    """Get database connection.
    
    Args:
        db_path: Path to SQLite database file
        
    Returns:
        SQLite connection
    """
    return sqlite3.connect(str(db_path), check_same_thread=False)

