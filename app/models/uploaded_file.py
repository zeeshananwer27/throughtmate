"""
Uploaded File Model
User-uploaded files with processing pipeline tracking
"""

from sqlalchemy import Column, String, Boolean, DateTime, Text, BigInteger, ForeignKey, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from app.database.db_config import Base


class UploadedFile(Base):
    """Uploaded File model - File uploads with processing tracking"""
    __tablename__ = "uploaded_files"
    
    # Primary Key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    
    # Foreign Keys
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    chat_id = Column(UUID(as_uuid=True), ForeignKey("chats.id", ondelete="SET NULL"), nullable=True, index=True)
    message_id = Column(UUID(as_uuid=True), ForeignKey("messages.id", ondelete="SET NULL"), nullable=True)
    
    # File Details
    file_name = Column(String(255), nullable=False)
    file_url = Column(Text, nullable=False)
    file_size = Column(BigInteger, nullable=True)
    file_type = Column(String(100), nullable=True)
    
    # Processing Status
    processing_status = Column(String(20), default='pending', nullable=False)
    error_message = Column(Text, nullable=True)
    
    # Status
    is_deleted = Column(Boolean, default=False, nullable=False)
    deleted_at = Column(DateTime(timezone=True), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="uploaded_files")
    chat = relationship("Chat", back_populates="uploaded_files")
    message = relationship("Message", back_populates="uploaded_files")
    file_chunks = relationship("FileChunk", back_populates="file", cascade="all, delete-orphan")
    
    # Constraints
    __table_args__ = (
        CheckConstraint("processing_status IN ('pending', 'processing', 'completed', 'failed')", name='check_processing_status'),
    )

    def __repr__(self):
        return f"<UploadedFile(id={self.id}, file_name={self.file_name}, status={self.processing_status})>"
