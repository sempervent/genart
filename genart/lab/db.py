"""Lab database operations."""

import sqlite3
import json
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime
from genart.lab.models import Artifact, ArtifactMetrics, ArtifactFeatures


def get_lab_db_path() -> Path:
    """Get lab database path.
    
    Checks for project-local .genart/lab.sqlite first, then falls back to user cache.
    """
    import os
    
    # Check for project-local
    project_local = Path.cwd() / ".genart" / "lab.sqlite"
    if project_local.parent.exists():
        return project_local
    
    # Fall back to user cache
    from platformdirs import user_cache_dir
    cache_dir = Path(user_cache_dir("genart", "genart"))
    return cache_dir / "lab.sqlite"


class LabDB:
    """Lab database interface."""
    
    def __init__(self, db_path: Optional[Path] = None):
        """Initialize database.
        
        Args:
            db_path: Path to database file (default: auto-detect)
        """
        self.db_path = db_path or get_lab_db_path()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_schema()
    
    def _ensure_schema(self) -> None:
        """Ensure database schema exists."""
        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()
        
        # Main artifacts table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS artifacts (
                artifact_id TEXT PRIMARY KEY,
                sketch_name TEXT NOT NULL,
                seed INTEGER NOT NULL,
                param_hash TEXT NOT NULL,
                provenance_hash TEXT NOT NULL,
                
                output_path TEXT NOT NULL,
                thumb_path TEXT,
                
                resolved_config TEXT NOT NULL,
                meta_controls TEXT NOT NULL,
                
                tags TEXT,
                notes TEXT,
                
                metrics TEXT,
                features TEXT,
                
                width INTEGER,
                height INTEGER,
                frames INTEGER,
                
                created_at TEXT NOT NULL
            )
        """)
        
        # Tags table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS artifact_tags (
                artifact_id TEXT NOT NULL,
                tag TEXT NOT NULL,
                PRIMARY KEY (artifact_id, tag),
                FOREIGN KEY (artifact_id) REFERENCES artifacts(artifact_id) ON DELETE CASCADE
            )
        """)
        
        # Create indexes
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_sketch ON artifacts(sketch_name)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_param_hash ON artifacts(param_hash)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_created_at ON artifacts(created_at)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_tag ON artifact_tags(tag)")
        
        conn.commit()
        conn.close()
    
    def add_artifact(self, artifact: Artifact) -> None:
        """Add an artifact.
        
        Args:
            artifact: Artifact to add
        """
        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()
        
        data = artifact.to_dict()
        
        cursor.execute("""
            INSERT OR REPLACE INTO artifacts (
                artifact_id, sketch_name, seed, param_hash, provenance_hash,
                output_path, thumb_path,
                resolved_config, meta_controls,
                tags, notes,
                metrics, features,
                width, height, frames,
                created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            artifact.artifact_id,
            artifact.sketch_name,
            artifact.seed,
            artifact.param_hash,
            artifact.provenance_hash,
            artifact.output_path,
            artifact.thumb_path,
            json.dumps(artifact.resolved_config),
            json.dumps(artifact.meta_controls),
            json.dumps(artifact.tags),
            artifact.notes,
            json.dumps(artifact.metrics.to_dict()) if artifact.metrics else None,
            json.dumps(artifact.features.to_dict()) if artifact.features else None,
            artifact.width,
            artifact.height,
            artifact.frames,
            data['created_at'],
        ))
        
        # Update tags
        cursor.execute("DELETE FROM artifact_tags WHERE artifact_id = ?", (artifact.artifact_id,))
        for tag in artifact.tags:
            cursor.execute("INSERT INTO artifact_tags (artifact_id, tag) VALUES (?, ?)", (artifact.artifact_id, tag))
        
        conn.commit()
        conn.close()
    
    def get_artifact(self, artifact_id: str) -> Optional[Artifact]:
        """Get an artifact.
        
        Args:
            artifact_id: Artifact identifier
            
        Returns:
            Artifact or None
        """
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM artifacts WHERE artifact_id = ?", (artifact_id,))
        row = cursor.fetchone()
        
        if not row:
            conn.close()
            return None
        
        # Fetch tags
        cursor.execute("SELECT tag FROM artifact_tags WHERE artifact_id = ?", (artifact_id,))
        tags = [r[0] for r in cursor.fetchall()]
        
        conn.close()
        
        # Convert row to dict
        data = dict(row)
        data['tags'] = tags
        
        # Parse JSON fields
        data['resolved_config'] = json.loads(data['resolved_config'])
        data['meta_controls'] = json.loads(data['meta_controls'])
        if data['metrics']:
            data['metrics'] = ArtifactMetrics.from_dict(json.loads(data['metrics']))
        if data['features']:
            data['features'] = ArtifactFeatures.from_dict(json.loads(data['features']))
        if data['tags']:
            data['tags'] = json.loads(data['tags']) if isinstance(data['tags'], str) else data['tags']
        
        return Artifact.from_dict(data)
    
    def list_artifacts(
        self,
        sketch_name: Optional[str] = None,
        tags: Optional[List[str]] = None,
        since: Optional[datetime] = None,
        limit: Optional[int] = None,
    ) -> List[Artifact]:
        """List artifacts with filters.
        
        Args:
            sketch_name: Filter by sketch
            tags: Filter by tags
            since: Filter by creation date
            limit: Maximum results
            
        Returns:
            List of artifacts
        """
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        query = "SELECT DISTINCT a.* FROM artifacts a"
        params = []
        conditions = []
        
        if tags:
            query += " JOIN artifact_tags at ON a.artifact_id = at.artifact_id"
            placeholders = ",".join("?" * len(tags))
            conditions.append(f"at.tag IN ({placeholders})")
            params.extend(tags)
        
        if sketch_name:
            conditions.append("a.sketch_name = ?")
            params.append(sketch_name)
        
        if since:
            conditions.append("a.created_at >= ?")
            params.append(since.isoformat())
        
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        
        query += " ORDER BY a.created_at DESC"
        
        if limit:
            query += f" LIMIT {limit}"
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        
        # Fetch tags
        artifact_ids = [row['artifact_id'] for row in rows]
        tags_map = {}
        if artifact_ids:
            placeholders = ",".join("?" * len(artifact_ids))
            cursor.execute(f"SELECT artifact_id, tag FROM artifact_tags WHERE artifact_id IN ({placeholders})", artifact_ids)
            for row in cursor.fetchall():
                if row[0] not in tags_map:
                    tags_map[row[0]] = []
                tags_map[row[0]].append(row[1])
        
        conn.close()
        
        # Convert to artifacts
        artifacts = []
        for row in rows:
            data = dict(row)
            data['tags'] = tags_map.get(data['artifact_id'], [])
            
            # Parse JSON
            data['resolved_config'] = json.loads(data['resolved_config'])
            data['meta_controls'] = json.loads(data['meta_controls'])
            if data['metrics']:
                data['metrics'] = ArtifactMetrics.from_dict(json.loads(data['metrics']))
            if data['features']:
                data['features'] = ArtifactFeatures.from_dict(json.loads(data['features']))
            
            artifacts.append(Artifact.from_dict(data))
        
        return artifacts
    
    def search_artifacts(
        self,
        where_clause: str,
        params: List[Any],
        order_by: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> List[Artifact]:
        """Search artifacts with custom WHERE clause.
        
        Args:
            where_clause: SQL WHERE clause
            params: Query parameters
            order_by: ORDER BY clause (e.g., "-symmetry,+entropy")
            limit: Maximum results
            
        Returns:
            List of artifacts
        """
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        query = f"SELECT * FROM artifacts WHERE {where_clause}"
        
        # Parse order_by
        if order_by:
            order_parts = []
            for part in order_by.split(','):
                part = part.strip()
                if part.startswith('-'):
                    order_parts.append(f"JSON_EXTRACT(metrics, '$.{part[1:]}') DESC")
                elif part.startswith('+'):
                    order_parts.append(f"JSON_EXTRACT(metrics, '$.{part[1:]}') ASC")
                else:
                    order_parts.append(f"JSON_EXTRACT(metrics, '$.{part}') DESC")
            query += " ORDER BY " + ", ".join(order_parts)
        else:
            query += " ORDER BY created_at DESC"
        
        if limit:
            query += f" LIMIT {limit}"
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        
        # Fetch tags
        artifact_ids = [row['artifact_id'] for row in rows]
        tags_map = {}
        if artifact_ids:
            placeholders = ",".join("?" * len(artifact_ids))
            cursor.execute(f"SELECT artifact_id, tag FROM artifact_tags WHERE artifact_id IN ({placeholders})", artifact_ids)
            for row in cursor.fetchall():
                if row[0] not in tags_map:
                    tags_map[row[0]] = []
                tags_map[row[0]].append(row[1])
        
        conn.close()
        
        # Convert to artifacts
        artifacts = []
        for row in rows:
            data = dict(row)
            data['tags'] = tags_map.get(data['artifact_id'], [])
            
            # Parse JSON
            data['resolved_config'] = json.loads(data['resolved_config'])
            data['meta_controls'] = json.loads(data['meta_controls'])
            if data['metrics']:
                data['metrics'] = ArtifactMetrics.from_dict(json.loads(data['metrics']))
            if data['features']:
                data['features'] = ArtifactFeatures.from_dict(json.loads(data['features']))
            
            artifacts.append(Artifact.from_dict(data))
        
        return artifacts
    
    def get_all_feature_vectors(self) -> Dict[str, List[float]]:
        """Get all feature vectors for similarity search.
        
        Returns:
            Dictionary mapping artifact_id to feature vector
        """
        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()
        
        cursor.execute("SELECT artifact_id, features FROM artifacts WHERE features IS NOT NULL")
        vectors = {}
        
        for row in cursor.fetchall():
            artifact_id, features_json = row
            if features_json:
                features = ArtifactFeatures.from_dict(json.loads(features_json))
                vectors[artifact_id] = features.to_vector()
        
        conn.close()
        return vectors
    
    def prune(self) -> int:
        """Remove artifacts with missing files.
        
        Returns:
            Number of artifacts pruned
        """
        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()
        
        cursor.execute("SELECT artifact_id, output_path FROM artifacts")
        to_delete = []
        
        for row in cursor.fetchall():
            artifact_id, output_path = row
            if not Path(output_path).exists():
                to_delete.append(artifact_id)
        
        for artifact_id in to_delete:
            cursor.execute("DELETE FROM artifacts WHERE artifact_id = ?", (artifact_id,))
            cursor.execute("DELETE FROM artifact_tags WHERE artifact_id = ?", (artifact_id,))
        
        conn.commit()
        conn.close()
        
        return len(to_delete)


# Global instance
_lab_db_instance = None


def get_lab_db() -> LabDB:
    """Get global lab database instance.
    
    Returns:
        LabDB instance
    """
    global _lab_db_instance
    if _lab_db_instance is None:
        _lab_db_instance = LabDB()
    return _lab_db_instance

