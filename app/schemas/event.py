"""
Event Schemas - Request/Response models for analytics events
"""
from pydantic import BaseModel, Field, UUID4
from typing import Optional, Dict, Any
from datetime import datetime


class EventCreate(BaseModel):
    """Schema for creating an event"""
    event_type: str = Field(..., max_length=50, description="Event type")
    properties: Dict[str, Any] = Field(default_factory=dict)
    tokens_used: Optional[int] = None
    cost_estimate: Optional[float] = None


class EventOut(BaseModel):
    """Schema for event response"""
    id: UUID4
    user_id: UUID4
    event_type: str
    properties: Dict[str, Any]
    tokens_used: Optional[int]
    cost_estimate: Optional[float]
    created_at: datetime
    
    class Config:
        from_attributes = True


class UserStats(BaseModel):
    """Schema for user statistics"""
    total_chats: int
    total_messages: int
    total_reflections: int
    total_actions: int
    completed_actions: int
    total_topics: int
    total_events: int
    tokens_used_total: Optional[int]
    cost_total: Optional[float]
