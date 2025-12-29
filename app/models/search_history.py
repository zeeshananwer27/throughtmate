"""
Search History Model
User search patterns for improving recommendations
"""

from sqlalchemy import Column, String, Integer, DateTime, Text, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from app.database.db_config import Base


class SearchHistory(Base):
    """Search History model - User search patterns"""
    __tablename__ = "search_history"
    
    # Primary Key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    
    # Foreign Keys
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Search Details
    query_text = Column(Text, nullable=False)
    results_count = Column(Integer, nullable=True)
    clicked_result_id = Column(UUID(as_uuid=True), nullable=True)
    clicked_result_type = Column(String(20), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False, index=True)
    
    # Relationships
    user = relationship("User", back_populates="search_history")

    def __repr__(self):
        return f"<SearchHistory(id={self.id}, user_id={self.user_id}, query={self.query_text[:50]})>"
