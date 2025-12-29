"""
Topic Schemas - Request/Response models for topic operations
"""
from pydantic import BaseModel, Field, UUID4, field_validator
from typing import Optional, List
from datetime import datetime
import re


class TopicBase(BaseModel):
    """Base topic schema"""
    name: str = Field(..., min_length=1, max_length=100, description="Topic name")
    description: Optional[str] = Field(None, description="Topic description")
    icon: Optional[str] = Field(None, max_length=50, description="Emoji or icon")
    color: Optional[str] = Field("#3B82F6", pattern=r"^#[0-9A-Fa-f]{6}$", description="Hex color")


class TopicCreate(TopicBase):
    """Schema for creating a topic"""
    parent_topic_id: Optional[UUID4] = None
    sort_order: int = 0


class TopicUpdate(BaseModel):
    """Schema for updating a topic"""
    name: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = None
    icon: Optional[str] = Field(None, max_length=50)
    color: Optional[str] = None
    parent_topic_id: Optional[UUID4] = None
    sort_order: Optional[int] = None
    
    @field_validator('color')
    @classmethod
    def validate_color(cls, v):
        if v and not re.match(r'^#[0-9A-Fa-f]{6}$', v):
            raise ValueError('Color must be in hex format (#RRGGBB)')
        return v


class TopicOut(TopicBase):
    """Schema for topic response"""
    id: UUID4
    user_id: UUID4
    parent_topic_id: Optional[UUID4]
    sort_order: int
    created_at: datetime
    updated_at: datetime
    
    # Item counts
    message_count: int = 0
    reflection_count: int = 0
    action_count: int = 0
    file_count: int = 0
    total_items: int = 0
    
    class Config:
        from_attributes = True


class TopicWithChildren(TopicOut):
    """Topic with child topics"""
    children: List["TopicOut"] = []
    item_count: Optional[int] = Field(None, description="Number of items in topic")


# Topic Item Schemas
class TopicItemCreate(BaseModel):
    """Schema for linking an item to a topic"""
    topic_id: UUID4
    item_id: UUID4
    item_type: str = Field(..., pattern="^(reflection|action|file|message|summary|decision|dilemma)$")
    confidence_score: Optional[float] = Field(None, ge=0, le=1)
    source: str = Field("user", pattern="^(user|ai)$")


class TopicItemOut(BaseModel):
    """Schema for topic item response"""
    id: UUID4
    topic_id: UUID4
    item_id: UUID4
    item_type: str
    confidence_score: Optional[float]
    source: str
    sort_order: int
    created_at: datetime
    
    class Config:
        from_attributes = True
