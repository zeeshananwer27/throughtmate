"""
Persona CRUD Operations
"""
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models import Persona
from app.schemas.persona import PersonaCreate, PersonaUpdate
from .base import CRUDBase


class CRUDPersona(CRUDBase[Persona, PersonaCreate, PersonaUpdate]):
    """CRUD operations for Persona"""
    
    async def get_system_personas(
        self,
        db: AsyncSession
    ) -> List[Persona]:
        """Get all system personas"""
        stmt = (
            select(Persona)
            .where(Persona.is_system == True, Persona.is_deleted == False)
            .order_by(Persona.name)
        )
        
        result = await db.execute(stmt)
        return result.scalars().all()
    
    async def get_user_personas(
        self,
        db: AsyncSession,
        user_id: str
    ) -> List[Persona]:
        """Get user's custom personas"""
        stmt = (
            select(Persona)
            .where(
                Persona.user_id == user_id,
                Persona.is_system == False,
                Persona.is_deleted == False
            )
            .order_by(Persona.name)
        )
        
        result = await db.execute(stmt)
        return result.scalars().all()
    
    async def get_default_persona(
        self,
        db: AsyncSession,
        user_id: str | None = None
    ) -> Persona:
        """Get default persona for user or system"""
        stmt = (
            select(Persona)
            .where(Persona.is_default == True, Persona.is_deleted == False)
        )
        
        if user_id:
            stmt = stmt.where(Persona.user_id == user_id)
        else:
            stmt = stmt.where(Persona.is_system == True)
        
        result = await db.execute(stmt)
        return result.scalar_one_or_none()


persona_crud = CRUDPersona(Persona)
