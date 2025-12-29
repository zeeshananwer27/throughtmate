"""
Message Model
Individual messages with classification and cost tracking
"""

from sqlalchemy import Column, String, Integer, DateTime, Text, ForeignKey, Numeric, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID, ARRAY, JSONB
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from app.database.db_config import Base


class Message(Base):
    """Message model - Individual messages with classification"""
    __tablename__ = "messages"
    
    # Primary Key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    
    # Foreign Keys
    chat_id = Column(UUID(as_uuid=True), ForeignKey("chats.id", ondelete="CASCADE"), nullable=False, index=True)
    persona_id = Column(UUID(as_uuid=True), ForeignKey("personas.id", ondelete="SET NULL"), nullable=True)
    
    # Core Content
    sender_type = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    
    # Classification Metadata (from ThoughtMate classifier)
    message_type = Column(String(20), nullable=True)
    classification_confidence = Column(Numeric(3, 2), nullable=True)
    topics = Column(ARRAY(Text), nullable=True)
    
    # Structured Metadata (standardized format)
    metadata_json = Column(JSONB, default={}, nullable=False)
    
    # Cost Tracking
    tokens_input = Column(Integer, nullable=True)
    tokens_output = Column(Integer, nullable=True)
    model_used = Column(String(50), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    
    # Relationships
    chat = relationship("Chat", back_populates="messages")
    persona = relationship("Persona", back_populates="messages")
    reflections = relationship("Reflection", back_populates="message")
    actions = relationship("Action", back_populates="message")
    uploaded_files = relationship("UploadedFile", back_populates="message")
    embeddings = relationship("Embedding", foreign_keys="[Embedding.entity_id]", 
                            primaryjoin="and_(Message.id==Embedding.entity_id, Embedding.entity_type=='message')",
                            viewonly=True)
    
    # Constraints
    __table_args__ = (
        CheckConstraint("sender_type IN ('user', 'assistant', 'system')", name='check_sender_type'),
        CheckConstraint("message_type IN ('reflection', 'action', 'conversation') OR message_type IS NULL", name='check_message_type'),
        CheckConstraint('classification_confidence >= 0 AND classification_confidence <= 1 OR classification_confidence IS NULL', name='check_classification_confidence'),
    )

    def __repr__(self):
        return f"<Message(id={self.id}, sender_type={self.sender_type}, message_type={self.message_type})>"
