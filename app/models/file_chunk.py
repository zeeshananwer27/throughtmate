"""
File Chunk Model
Text chunks from files (embeddings stored in embeddings table)
"""

from sqlalchemy import Column, Integer, DateTime, Text, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from app.database.db_config import Base


class FileChunk(Base):
    """File Chunk model - Text chunks from uploaded files"""
    __tablename__ = "file_chunks"
    
    # Primary Key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    
    # Foreign Keys
    file_id = Column(UUID(as_uuid=True), ForeignKey("uploaded_files.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Chunk Details
    chunk_index = Column(Integer, nullable=False)
    chunk_text = Column(Text, nullable=False)
    chunk_tokens = Column(Integer, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    
    # Relationships
    file = relationship("UploadedFile", back_populates="file_chunks")
    embeddings = relationship("Embedding", foreign_keys="[Embedding.entity_id]",
                            primaryjoin="and_(FileChunk.id==Embedding.entity_id, Embedding.entity_type=='file_chunk')",
                            viewonly=True)
    
    # Constraints
    __table_args__ = (
        UniqueConstraint('file_id', 'chunk_index', name='uq_file_chunk_index'),
    )

    def __repr__(self):
        return f"<FileChunk(id={self.id}, file_id={self.file_id}, chunk_index={self.chunk_index})>"
