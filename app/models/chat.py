"""
Chat Model
Conversation threads with persona tracking
"""

from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from app.database.db_config import Base


class Chat(Base):
    """Chat model - Conversation threads"""
    __tablename__ = "chats"
    
    # Primary Key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    
    # Foreign Keys
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    persona_id = Column(UUID(as_uuid=True), ForeignKey("personas.id", ondelete="SET NULL"), nullable=True, index=True)
    
    # Core Fields
    title = Column(String(255), nullable=True)
    
    # Organization
    is_archived = Column(Boolean, default=False, nullable=False)
    
    # Status
    is_deleted = Column(Boolean, default=False, nullable=False)
    deleted_at = Column(DateTime(timezone=True), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="chats")
    persona = relationship("Persona", back_populates="chats")
    messages = relationship("Message", back_populates="chat", cascade="all, delete-orphan")
    uploaded_files = relationship("UploadedFile", back_populates="chat")
    reflections = relationship("Reflection", back_populates="chat")
    actions = relationship("Action", back_populates="chat")

    def __repr__(self):
        return f"<Chat(id={self.id}, title={self.title}, user_id={self.user_id})>"
