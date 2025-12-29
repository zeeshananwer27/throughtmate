"""
Persona Schemas - Request/Response models for persona operations
"""
from pydantic import BaseModel, Field, UUID4
from typing import Optional
from datetime import datetime


class PersonaBase(BaseModel):
    """Base persona schema"""
    name: str = Field(..., min_length=1, max_length=100, description="Persona name")
    description: Optional[str] = Field(None, description="Persona description")
    prompt_template: str = Field(..., min_length=10, description="Prompt template")


class PersonaCreate(PersonaBase):
    """Schema for creating a persona"""
    tts_voice_id: Optional[str] = Field(None, max_length=100)
    temperature: Optional[float] = Field(0.7, ge=0, le=2)


class PersonaUpdate(BaseModel):
    """Schema for updating a persona"""
    name: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = None
    prompt_template: Optional[str] = None
    tts_voice_id: Optional[str] = Field(None, max_length=100)
    temperature: Optional[float] = Field(None, ge=0, le=2)
    is_default: Optional[bool] = None


class PersonaOut(PersonaBase):
    """Schema for persona response"""
    id: UUID4
    user_id: Optional[UUID4]
    tts_voice_id: Optional[str]
    temperature: Optional[float]
    is_default: bool
    is_system: bool
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class PersonaList(BaseModel):
    """Schema for listing personas"""
    system_personas: list["PersonaOut"]
    user_personas: list["PersonaOut"]
