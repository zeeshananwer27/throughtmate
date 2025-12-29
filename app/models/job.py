"""
Job Model
Background job queue for async processing (embeddings, summaries, etc.)
"""

from sqlalchemy import Column, String, Integer, DateTime, Text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from datetime import datetime
import uuid

from app.database.db_config import Base


class Job(Base):
    """Job model - Background job queue"""
    __tablename__ = "jobs"
    
    # Primary Key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    
    # Job Details
    type = Column(String(50), nullable=False, index=True)
    status = Column(String(20), default='pending', nullable=False, index=True)
    
    # Data
    payload = Column(JSONB, default={}, nullable=False)
    result = Column(JSONB, nullable=True)
    error = Column(Text, nullable=True)
    
    # Retry Logic
    attempts = Column(Integer, default=0, nullable=False)
    max_attempts = Column(Integer, default=3, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    def __repr__(self):
        return f"<Job(id={self.id}, type={self.type}, status={self.status})>"
