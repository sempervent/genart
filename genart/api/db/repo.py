"""Database repository layer."""

import sqlite3
import uuid
import json
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any
from genart.api.db.schema import get_db_connection


class Repository:
    """Database repository for jobs, artifacts, and provenance."""
    
    def __init__(self, db_path: Path):
        """Initialize repository.
        
        Args:
            db_path: Path to SQLite database
        """
        self.db_path = db_path
        self.conn = get_db_connection(db_path)
        self.conn.row_factory = sqlite3.Row
    
    def create_job(
        self,
        kind: str,
        request_json: Dict[str, Any],
        param_hash: Optional[str] = None,
        idempotency_key: Optional[str] = None,
    ) -> str:
        """Create a new job.
        
        Args:
            kind: Job kind (render, compose_check, compose_render)
            request_json: Request data as dict
            param_hash: Parameter hash (optional)
            idempotency_key: Idempotency key (optional)
            
        Returns:
            Job ID (UUID)
        """
        # Check for existing job with same idempotency key
        if idempotency_key:
            existing = self.find_job_by_idempotency_key(idempotency_key)
            if existing:
                return existing["id"]
        
        job_id = str(uuid.uuid4())
        now = datetime.utcnow().isoformat()
        
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT INTO jobs (id, kind, status, created_at, request_json, param_hash)
            VALUES (?, ?, 'queued', ?, ?, ?)
        """, (job_id, kind, now, json.dumps(request_json), param_hash))
        
        # Store idempotency key in kv table
        if idempotency_key:
            cursor.execute("""
                INSERT OR REPLACE INTO kv (key, value, updated_at)
                VALUES (?, ?, ?)
            """, (f"idempotency:{idempotency_key}", job_id, now))
        
        self.conn.commit()
        return job_id
    
    def find_job_by_idempotency_key(self, idempotency_key: str) -> Optional[Dict[str, Any]]:
        """Find job by idempotency key.
        
        Args:
            idempotency_key: Idempotency key
            
        Returns:
            Job data or None
        """
        cursor = self.conn.cursor()
        cursor.execute("SELECT value FROM kv WHERE key = ?", (f"idempotency:{idempotency_key}",))
        row = cursor.fetchone()
        
        if row is None:
            return None
        
        job_id = row[0]
        return self.get_job(job_id)
    
    def update_job(
        self,
        job_id: str,
        status: str,
        result_json: Optional[Dict[str, Any]] = None,
        error: Optional[str] = None,
        artifact_id: Optional[str] = None,
    ) -> None:
        """Update job status and result.
        
        Args:
            job_id: Job ID
            status: New status (running, succeeded, failed)
            result_json: Result data (optional)
            error: Error message (optional)
            artifact_id: Artifact ID (optional)
        """
        cursor = self.conn.cursor()
        now = datetime.utcnow().isoformat()
        
        updates = ["status = ?"]
        params = [status]
        
        if status == "running":
            updates.append("started_at = ?")
            params.append(now)
        elif status in ("succeeded", "failed"):
            updates.append("finished_at = ?")
            params.append(now)
        
        if result_json is not None:
            updates.append("result_json = ?")
            params.append(json.dumps(result_json))
        
        if error is not None:
            updates.append("error = ?")
            params.append(error)
        
        if artifact_id is not None:
            updates.append("artifact_id = ?")
            params.append(artifact_id)
        
        params.append(job_id)
        
        cursor.execute(
            f"UPDATE jobs SET {', '.join(updates)} WHERE id = ?",
            params
        )
        
        self.conn.commit()
    
    def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get job by ID.
        
        Args:
            job_id: Job ID
            
        Returns:
            Job data or None
        """
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM jobs WHERE id = ?", (job_id,))
        row = cursor.fetchone()
        
        if row is None:
            return None
        
        return dict(row)
    
    def create_artifact(
        self,
        sha256: str,
        path: Path,
        width: Optional[int] = None,
        height: Optional[int] = None,
    ) -> str:
        """Create artifact record.
        
        Args:
            sha256: SHA256 hash
            path: File path
            width: Image width (optional)
            height: Image height (optional)
            
        Returns:
            Artifact ID (UUID)
        """
        artifact_id = str(uuid.uuid4())
        now = datetime.utcnow().isoformat()
        
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT INTO artifacts (id, type, path, sha256, width, height, created_at)
            VALUES (?, 'image/png', ?, ?, ?, ?, ?)
        """, (artifact_id, str(path), sha256, width, height, now))
        
        self.conn.commit()
        return artifact_id
    
    def get_artifact(self, artifact_id: str) -> Optional[Dict[str, Any]]:
        """Get artifact by ID.
        
        Args:
            artifact_id: Artifact ID
            
        Returns:
            Artifact data or None
        """
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM artifacts WHERE id = ?", (artifact_id,))
        row = cursor.fetchone()
        
        if row is None:
            return None
        
        return dict(row)
    
    def find_artifact_by_hash(self, sha256: str) -> Optional[Dict[str, Any]]:
        """Find artifact by SHA256 hash.
        
        Args:
            sha256: SHA256 hash
            
        Returns:
            Artifact data or None
        """
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM artifacts WHERE sha256 = ?", (sha256,))
        row = cursor.fetchone()
        
        if row is None:
            return None
        
        return dict(row)
    
    def create_provenance(
        self,
        job_id: str,
        provenance_json: Dict[str, Any],
    ) -> str:
        """Create provenance record.
        
        Args:
            job_id: Job ID
            provenance_json: Provenance data
            
        Returns:
            Provenance ID (UUID)
        """
        provenance_id = str(uuid.uuid4())
        now = datetime.utcnow().isoformat()
        
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT INTO provenance (id, job_id, provenance_json, created_at)
            VALUES (?, ?, ?, ?)
        """, (provenance_id, job_id, json.dumps(provenance_json), now))
        
        self.conn.commit()
        return provenance_id
    
    def get_provenance(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get provenance by job ID.
        
        Args:
            job_id: Job ID
            
        Returns:
            Provenance data or None
        """
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM provenance WHERE job_id = ?", (job_id,))
        row = cursor.fetchone()
        
        if row is None:
            return None
        
        return dict(row)
    
    def list_artifacts(
        self,
        sketch: Optional[str] = None,
        param_hash: Optional[str] = None,
        since: Optional[str] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """List artifacts with filters.
        
        Args:
            sketch: Filter by sketch name (optional)
            param_hash: Filter by param hash (optional)
            since: Filter by created_at >= since (ISO format, optional)
            limit: Maximum results
            
        Returns:
            List of artifact records
        """
        cursor = self.conn.cursor()
        
        query = "SELECT * FROM artifacts WHERE 1=1"
        params = []
        
        if sketch or param_hash:
            # Join with jobs table for filtering
            query = """
                SELECT a.* FROM artifacts a
                INNER JOIN jobs j ON a.id = j.artifact_id
                WHERE 1=1
            """
            if sketch:
                query += " AND j.request_json LIKE ?"
                params.append(f'%"sketch":"{sketch}"%')
            if param_hash:
                query += " AND j.param_hash = ?"
                params.append(param_hash)
        else:
            query = "SELECT * FROM artifacts WHERE 1=1"
        
        if since:
            query += " AND created_at >= ?"
            params.append(since)
        
        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        
        return [dict(row) for row in rows]

