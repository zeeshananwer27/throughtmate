"""
Embedding Model
Unified vector embeddings for all searchable content
"""

from sqlalchemy import Column, String, Integer, DateTime, Text, ForeignKey, CheckConstraint, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
from pgvector.sqlalchemy import Vector

from app.database.db_config import Base


class Embedding(Base):
    """Embedding model - Unified vector embeddings"""
    __tablename__ = "embeddings"
    
    # Primary Key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    
    # Polymorphic Reference
    entity_type = Column(String(20), nullable=False)
    entity_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    
    # Vector Data
    embedding = Column(Vector(1536), nullable=False)
    embedding_model = Column(String(50), default='text-embedding-3-small', nullable=False)
    
    # Metadata for Hybrid Search
    content_text = Column(Text, nullable=False)
    content_length = Column(Integer, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    
    # Constraints
    __table_args__ = (
        CheckConstraint("entity_type IN ('message', 'file_chunk', 'reflection')", name='check_entity_type'),
        UniqueConstraint('entity_type', 'entity_id', 'embedding_model', name='uq_entity_embedding'),
    )

    def __repr__(self):
        return f"<Embedding(id={self.id}, entity_type={self.entity_type}, model={self.embedding_model})>"
