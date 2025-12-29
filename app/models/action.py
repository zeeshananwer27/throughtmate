"""
Action Model
Action items with priority, source tracking, and reminders
"""

from sqlalchemy import Column, String, Boolean, DateTime, Text, ForeignKey, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from app.database.db_config import Base


class Action(Base):
    """Action model - Action items with priority and reminders"""
    __tablename__ = "actions"
    
    # Primary Key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    
    # Foreign Keys
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    chat_id = Column(UUID(as_uuid=True), ForeignKey("chats.id", ondelete="SET NULL"), nullable=True, index=True)
    message_id = Column(UUID(as_uuid=True), ForeignKey("messages.id", ondelete="SET NULL"), nullable=True)
    
    # Core Content
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    due_at = Column(DateTime(timezone=True), nullable=True)
    
    # Priority & Source
    priority = Column(String(10), default='medium', nullable=False)
    source = Column(String(20), default='user', nullable=False)
    
    # Status
    is_completed = Column(Boolean, default=False, nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Reminders
    reminder_at = Column(DateTime(timezone=True), nullable=True)
    reminder_sent = Column(Boolean, default=False, nullable=False)
    
    # Status
    is_deleted = Column(Boolean, default=False, nullable=False)
    deleted_at = Column(DateTime(timezone=True), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="actions")
    chat = relationship("Chat", back_populates="actions")
    message = relationship("Message", back_populates="actions")
    
    # Constraints
    __table_args__ = (
        CheckConstraint("priority IN ('low', 'medium', 'high')", name='check_priority'),
        CheckConstraint("source IN ('user', 'ai', 'extracted')", name='check_source'),
    )

    def __repr__(self):
        return f"<Action(id={self.id}, title={self.title}, priority={self.priority})>"
