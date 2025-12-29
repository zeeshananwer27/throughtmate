"""
Message Schemas - Request/Response models for message operations
"""
from pydantic import BaseModel, Field, UUID4
from typing import Optional, List, Dict, Any
from datetime import datetime


class MessageBase(BaseModel):
    """Base message schema"""
    content: str = Field(..., min_length=1, description="Message content")


class MessageCreate(MessageBase):
    """Schema for creating a message"""
    pass


class MessageOut(MessageBase):
    """Schema for message response"""
    id: UUID4
    chat_id: UUID4
    persona_id: Optional[UUID4]
    sender_type: str
    message_type: Optional[str]
    classification_confidence: Optional[float]
    topics: Optional[List[str]]
    metadata_json: Dict[str, Any] = {}
    tokens_input: Optional[int]
    tokens_output: Optional[int]
    model_used: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True


class MessageWithClassification(MessageOut):
    """Message with full classification details"""
    classification: Optional[Dict[str, Any]] = None
    response: Optional[Dict[str, Any]] = None


class ProcessMessageRequest(MessageBase):
    """Request to process a message through AI pipeline"""
    pass


class ProcessMessageResponse(BaseModel):
    """Response from processing a message"""
    message_id: UUID4
    classification: Dict[str, Any]
    response: Dict[str, Any]
    retrieved_context_count: int
    metadata: Dict[str, Any]
    chat_id: UUID4
    timestamp: datetime
