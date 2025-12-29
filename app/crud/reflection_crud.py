"""
Reflection CRUD Operations
"""
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models import Reflection
from app.schemas.reflection import ReflectionCreate, ReflectionUpdate
from .base import CRUDBase


class CRUDReflection(CRUDBase[Reflection, ReflectionCreate, ReflectionUpdate]):
    """CRUD operations for Reflection"""
    
    async def get_user_reflections(
        self,
        db: AsyncSession,
        user_id: str,
        reflection_type: str | None = None,
        pinned_only: bool = False,
        skip: int = 0,
        limit: int = 50
    ) -> List[Reflection]:
        """Get user's reflections with filters"""
        stmt = (
            select(Reflection)
            .where(Reflection.user_id == user_id, Reflection.is_deleted == False)
            .order_by(Reflection.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        
        if reflection_type:
            stmt = stmt.where(Reflection.type == reflection_type)
        
        if pinned_only:
            stmt = stmt.where(Reflection.is_pinned == True)
        
        result = await db.execute(stmt)
        return result.scalars().all()
    
    async def get_chat_reflections(
        self,
        db: AsyncSession,
        chat_id: str
    ) -> List[Reflection]:
        """Get all reflections from a chat"""
        stmt = (
            select(Reflection)
            .where(Reflection.chat_id == chat_id, Reflection.is_deleted == False)
            .order_by(Reflection.created_at.desc())
        )
        
        result = await db.execute(stmt)
        return result.scalars().all()
    
    async def pin_reflection(
        self,
        db: AsyncSession,
        reflection_id: str,
        user_id: str
    ) -> Reflection:
        """Pin/unpin a reflection"""
        reflection = await self.get(db, reflection_id, user_id=user_id)
        reflection.is_pinned = not reflection.is_pinned
        await db.commit()
        await db.refresh(reflection)
        return reflection


reflection_crud = CRUDReflection(Reflection)
