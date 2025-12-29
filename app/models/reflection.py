"""
Reflection Model
User reflections auto-saved from conversations
"""

from sqlalchemy import Column, String, Boolean, DateTime, Text, ForeignKey, Numeric, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from app.database.db_config import Base


class Reflection(Base):
    """Reflection model - User reflections"""
    __tablename__ = "reflections"
    
    # Primary Key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    
    # Foreign Keys
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    chat_id = Column(UUID(as_uuid=True), ForeignKey("chats.id", ondelete="SET NULL"), nullable=True, index=True)
    message_id = Column(UUID(as_uuid=True), ForeignKey("messages.id", ondelete="SET NULL"), nullable=True)
    
    # Core Content
    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)
    
    # Classification
    type = Column(String(20), nullable=False)
    confidence_score = Column(Numeric(3, 2), nullable=True)
    
    # Organization
    is_pinned = Column(Boolean, default=False, nullable=False)
    
    # Status
    is_deleted = Column(Boolean, default=False, nullable=False)
    deleted_at = Column(DateTime(timezone=True), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="reflections")
    chat = relationship("Chat", back_populates="reflections")
    message = relationship("Message", back_populates="reflections")
    embeddings = relationship("Embedding", foreign_keys="[Embedding.entity_id]",
                            primaryjoin="and_(Reflection.id==Embedding.entity_id, Embedding.entity_type=='reflection')",
                            viewonly=True)
    
    # Constraints
    __table_args__ = (
        CheckConstraint("type IN ('insight', 'decision', 'note', 'open_question')", name='check_reflection_type'),
        CheckConstraint('confidence_score >= 0 AND confidence_score <= 1 OR confidence_score IS NULL', name='check_confidence_score'),
    )

    def __repr__(self):
        return f"<Reflection(id={self.id}, title={self.title}, type={self.type})>"
