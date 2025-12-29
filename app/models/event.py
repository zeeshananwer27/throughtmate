"""
Event Model
User activity tracking for analytics, billing, and usage limits
"""

from sqlalchemy import Column, String, Integer, DateTime, Numeric, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from app.database.db_config import Base


class Event(Base):
    """Event model - User activity tracking"""
    __tablename__ = "events"
    
    # Primary Key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    
    # Foreign Keys
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Event Details
    event_type = Column(String(50), nullable=False, index=True)
    properties = Column(JSONB, default={}, nullable=False)
    
    # Cost Tracking
    tokens_used = Column(Integer, nullable=True)
    cost_estimate = Column(Numeric(10, 6), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False, index=True)
    
    # Relationships
    user = relationship("User", back_populates="events")

    def __repr__(self):
        return f"<Event(id={self.id}, event_type={self.event_type}, user_id={self.user_id})>"
