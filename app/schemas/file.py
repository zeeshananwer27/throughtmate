"""
File Schemas - Request/Response models for file operations
"""
from pydantic import BaseModel, Field, UUID4
from typing import Optional
from datetime import datetime


class FileUploadRequest(BaseModel):
    """Schema for file upload metadata"""
    file_name: str = Field(..., max_length=255)
    file_type: Optional[str] = Field(None, max_length=100)
    chat_id: Optional[UUID4] = None
    message_id: Optional[UUID4] = None


class FileOut(BaseModel):
    """Schema for file response"""
    id: UUID4
    user_id: UUID4
    chat_id: Optional[UUID4]
    message_id: Optional[UUID4]
    file_name: str
    file_url: str
    file_size: Optional[int]
    file_type: Optional[str]
    processing_status: str
    error_message: Optional[str]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class FileChunkOut(BaseModel):
    """Schema for file chunk response"""
    id: UUID4
    file_id: UUID4
    chunk_index: int
    chunk_text: str
    chunk_tokens: Optional[int]
    created_at: datetime
    
    class Config:
        from_attributes = True
