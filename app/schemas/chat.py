"""
Chat Schemas - Request/Response models for chat operations
"""
from pydantic import BaseModel, Field, UUID4
from typing import Optional, List, TYPE_CHECKING
from datetime import datetime

if TYPE_CHECKING:
    from .message import MessageOut


class ChatBase(BaseModel):
    """Base chat schema"""
    title: Optional[str] = Field(None, max_length=255, description="Chat title")


class ChatCreate(ChatBase):
    """Schema for creating a chat"""
    persona_id: Optional[UUID4] = Field(None, description="Persona to use for this chat")


class ChatUpdate(BaseModel):
    """Schema for updating a chat"""
    title: Optional[str] = Field(None, max_length=255)
    persona_id: Optional[UUID4] = Field(None, description="Change persona for this chat")
    is_archived: Optional[bool] = None


class ChatOut(ChatBase):
    """Schema for chat response"""
    id: UUID4
    user_id: UUID4
    persona_id: Optional[UUID4]
    is_archived: bool
    created_at: datetime
    updated_at: datetime
    message_count: Optional[int] = Field(None, description="Number of messages")
    
    class Config:
        from_attributes = True


class ChatWithMessages(ChatOut):
    """Chat with messages included"""
    messages: List["MessageOut"] = []
