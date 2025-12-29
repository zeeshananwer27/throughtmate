"""
Persona Service - Business logic for persona operations
"""
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.models.persona import Persona
from app.schemas.persona import PersonaCreate, PersonaUpdate, PersonaOut, PersonaList
from app.crud.persona_crud import persona_crud


class PersonaService:
    """Service for persona operations"""
    
    @staticmethod
    async def get_all_personas(
        db: AsyncSession,
        user_id: str
    ) -> PersonaList:
        """Get all personas (system + user's custom)"""
        system_personas = await persona_crud.get_system_personas(db)
        user_personas = await persona_crud.get_user_personas(db, user_id)
        
        return PersonaList(
            system_personas=[PersonaOut.model_validate(p) for p in system_personas],
            user_personas=[PersonaOut.model_validate(p) for p in user_personas]
        )
    
    @staticmethod
    async def create_persona(
        db: AsyncSession,
        data: PersonaCreate,
        user_id: str
    ) -> PersonaOut:
        """Create a custom persona"""
        persona = await persona_crud.create(db=db, obj_in=data, user_id=user_id)
        return PersonaOut.model_validate(persona)
    
    @staticmethod
    async def get_default_persona(
        db: AsyncSession,
        user_id: str | None = None
    ) -> PersonaOut:
        """Get default persona (user's or system)"""
        persona = await persona_crud.get_default_persona(
            db=db,
            user_id=user_id
        )
        
        if not persona:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No default persona found"
            )
        
        return PersonaOut.model_validate(persona)
