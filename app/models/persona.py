"""
Persona Model
AI personas (system + user-created). NULL user_id = system persona.
"""

from sqlalchemy import Column, String, Boolean, DateTime, Text, ForeignKey, Numeric, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from app.database.db_config import Base


class Persona(Base):
    """Persona model - AI personas (system + user-created)"""
    __tablename__ = "personas"
    
    # Primary Key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    
    # Foreign Keys (NULL for system personas)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    
    # Core Fields
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    prompt_template = Column(Text, nullable=False)
    
    # Voice & Behavior
    tts_voice_id = Column(String(100), nullable=True)
    temperature = Column(Numeric(3, 2), default=0.7, nullable=True)
    
    # Type Flags
    is_default = Column(Boolean, default=False, nullable=False)
    is_system = Column(Boolean, default=False, nullable=False)
    
    # Status
    is_deleted = Column(Boolean, default=False, nullable=False)
    deleted_at = Column(DateTime(timezone=True), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="personas")
    chats = relationship("Chat", back_populates="persona")
    messages = relationship("Message", back_populates="persona")
    
    # Constraints
    __table_args__ = (
        CheckConstraint('temperature >= 0 AND temperature <= 2', name='check_temperature_range'),
    )

    def __repr__(self):
        return f"<Persona(id={self.id}, name={self.name}, is_system={self.is_system})>"
