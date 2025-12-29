"""
Reflection Schemas - Request/Response models for reflection operations
"""
from pydantic import BaseModel, Field, UUID4
from typing import Optional, List, TYPE_CHECKING
from datetime import datetime

if TYPE_CHECKING:
    from .topic import TopicOut


class ReflectionBase(BaseModel):
    """Base reflection schema"""
    title: str = Field(..., min_length=1, max_length=255, description="Reflection title")
    content: str = Field(..., min_length=1, description="Reflection content")
    type: str = Field(..., pattern="^(insight|decision|note|open_question)$")


class ReflectionCreate(ReflectionBase):
    """Schema for creating a reflection"""
    chat_id: Optional[UUID4] = None
    message_id: Optional[UUID4] = None
    confidence_score: Optional[float] = Field(None, ge=0, le=1)


class ReflectionUpdate(BaseModel):
    """Schema for updating a reflection"""
    title: Optional[str] = Field(None, max_length=255)
    content: Optional[str] = None
    type: Optional[str] = Field(None, pattern="^(insight|decision|note|open_question)$")
    is_pinned: Optional[bool] = None


class ReflectionOut(ReflectionBase):
    """Schema for reflection response"""
    id: UUID4
    user_id: UUID4
    chat_id: Optional[UUID4]
    message_id: Optional[UUID4]
    confidence_score: Optional[float]
    is_pinned: bool
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class ReflectionWithTopics(ReflectionOut):
    """Reflection with associated topics"""
    topics: List["TopicOut"] = []
