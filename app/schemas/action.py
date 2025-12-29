"""
Action Schemas - Request/Response models for action operations
"""
from pydantic import BaseModel, Field, UUID4
from typing import Optional, List, TYPE_CHECKING
from datetime import datetime

if TYPE_CHECKING:
    from .topic import TopicOut


class ActionBase(BaseModel):
    """Base action schema"""
    title: str = Field(..., min_length=1, max_length=255, description="Action title")
    description: Optional[str] = Field(None, description="Action description")
    priority: str = Field("medium", pattern="^(low|medium|high)$", description="Priority level")


class ActionCreate(ActionBase):
    """Schema for creating an action"""
    due_at: Optional[datetime] = None
    source: str = Field("user", pattern="^(user|ai|extracted)$")
    chat_id: Optional[UUID4] = None
    message_id: Optional[UUID4] = None
    reminder_at: Optional[datetime] = None


class ActionUpdate(BaseModel):
    """Schema for updating an action"""
    title: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = None
    due_at: Optional[datetime] = None
    priority: Optional[str] = Field(None, pattern="^(low|medium|high)$")
    is_completed: Optional[bool] = None
    reminder_at: Optional[datetime] = None


class ActionOut(ActionBase):
    """Schema for action response"""
    id: UUID4
    user_id: UUID4
    chat_id: Optional[UUID4]
    message_id: Optional[UUID4]
    due_at: Optional[datetime]
    source: str
    is_completed: bool
    completed_at: Optional[datetime]
    reminder_at: Optional[datetime]
    reminder_sent: bool
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class ActionWithTopics(ActionOut):
    """Action with associated topics"""
    topics: List["TopicOut"] = []
