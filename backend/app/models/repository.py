"""
Database models for repository management.
"""

from sqlalchemy import Column, String, Integer, DateTime, Boolean, JSON
from sqlalchemy.dialects.postgresql import UUID
import uuid
from datetime import datetime

from app.db.base_class import Base


class Repository(Base):
    """Repository model for tracking Git repositories."""
    
    __tablename__ = "repositories"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    repo_hash = Column(String(16), unique=True, nullable=False, index=True)
    repo_url = Column(String(500), nullable=False)
    branch = Column(String(100), default="main")
    target_paths = Column(JSON, default=list)  # List of paths to process
    
    # Authentication
    github_token = Column(String(500), nullable=True)  # Encrypted in production
    
    # Status
    last_commit_sha = Column(String(40), nullable=True)
    last_commit_date = Column(DateTime, nullable=True)
    files_count = Column(Integer, default=0)
    last_indexed_at = Column(DateTime, nullable=True)
    
    # Metadata
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f"<Repository {self.repo_url}>"


class IngestionJob(Base):
    """Ingestion job tracking."""
    
    __tablename__ = "ingestion_jobs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id = Column(String(100), unique=True, nullable=False, index=True)
    repository_id = Column(UUID(as_uuid=True), nullable=True)
    
    # Job details
    repo_url = Column(String(500), nullable=False)
    branch = Column(String(100))
    target_paths = Column(JSON)
    
    # Status
    status = Column(String(50), default="pending")  # pending, running, completed, failed
    progress = Column(Integer, default=0)
    total_files = Column(Integer, default=0)
    processed_files = Column(Integer, default=0)
    failed_files = Column(Integer, default=0)
    
    # Results
    result = Column(JSON, nullable=True)
    error_message = Column(String(1000), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    
    def __repr__(self):
        return f"<IngestionJob {self.task_id} - {self.status}>"
