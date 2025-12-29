"""
Topic Item Model
Universal junction table linking ANY content type to topics
"""

from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Numeric, CheckConstraint, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from app.database.db_config import Base


class TopicItem(Base):
    """Topic Item model - Universal junction table"""
    __tablename__ = "topic_items"
    
    # Primary Key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    
    # Foreign Keys
    topic_id = Column(UUID(as_uuid=True), ForeignKey("topics.id", ondelete="CASCADE"), nullable=False, index=True)
    added_by = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    
    # Polymorphic Reference
    item_id = Column(UUID(as_uuid=True), nullable=False)
    item_type = Column(String(20), nullable=False)
    
    # AI Tagging Metadata
    confidence_score = Column(Numeric(3, 2), nullable=True)
    source = Column(String(10), default='user', nullable=False)
    
    # Organization
    sort_order = Column(Integer, default=0, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    
    # Relationships
    topic = relationship("Topic", back_populates="topic_items")
    added_by_user = relationship("User", foreign_keys=[added_by])
    
    # Constraints
    __table_args__ = (
        CheckConstraint("item_type IN ('reflection', 'action', 'file', 'message', 'summary', 'decision', 'dilemma')", name='check_item_type'),
        CheckConstraint("source IN ('user', 'ai')", name='check_source'),
        CheckConstraint('confidence_score >= 0 AND confidence_score <= 1 OR confidence_score IS NULL', name='check_confidence_score'),
        UniqueConstraint('topic_id', 'item_id', 'item_type', name='uq_topic_item'),
    )

    def __repr__(self):
        return f"<TopicItem(id={self.id}, topic_id={self.topic_id}, item_type={self.item_type})>"
