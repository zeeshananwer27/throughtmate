"""
Topic Collaborator Model
FUTURE: Shared topics for families, teams, coaching (not yet implemented)
"""

from sqlalchemy import Column, String, DateTime, ForeignKey, CheckConstraint, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from app.database.db_config import Base


class TopicCollaborator(Base):
    """Topic Collaborator model - Shared topic access (FUTURE)"""
    __tablename__ = "topic_collaborators"
    
    # Primary Key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    
    # Foreign Keys
    topic_id = Column(UUID(as_uuid=True), ForeignKey("topics.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Permission Level
    role = Column(String(20), nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    
    # Relationships
    topic = relationship("Topic", back_populates="collaborators")
    user = relationship("User", back_populates="topic_collaborators")
    
    # Constraints
    __table_args__ = (
        CheckConstraint("role IN ('owner', 'editor', 'viewer')", name='check_role'),
        UniqueConstraint('topic_id', 'user_id', name='uq_topic_user'),
    )

    def __repr__(self):
        return f"<TopicCollaborator(id={self.id}, topic_id={self.topic_id}, role={self.role})>"
