"""
Reflection Service - Business logic for reflection operations
"""
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.models.reflection import Reflection
from app.schemas.reflection import ReflectionCreate, ReflectionUpdate, ReflectionOut
from app.crud.reflection_crud import reflection_crud


class ReflectionService:
    """Service for reflection operations"""
    
    @staticmethod
    async def create_reflection(
        db: AsyncSession,
        data: ReflectionCreate,
        user_id: str
    ) -> ReflectionOut:
        """Create a new reflection"""
        reflection = await reflection_crud.create(db=db, obj_in=data, user_id=user_id)
        return ReflectionOut.model_validate(reflection)
    
    @staticmethod
    async def get_user_reflections(
        db: AsyncSession,
        user_id: str,
        reflection_type: str | None = None,
        pinned_only: bool = False,
        skip: int = 0,
        limit: int = 50
    ) -> List[ReflectionOut]:
        """Get user's reflections"""
        reflections = await reflection_crud.get_user_reflections(
            db=db,
            user_id=user_id,
            reflection_type=reflection_type,
            pinned_only=pinned_only,
            skip=skip,
            limit=limit
        )
        return [ReflectionOut.model_validate(r) for r in reflections]
    
    @staticmethod
    async def update_reflection(
        db: AsyncSession,
        reflection_id: str,
        data: ReflectionUpdate,
        user_id: str
    ) -> ReflectionOut:
        """Update reflection"""
        reflection = await reflection_crud.get(db, reflection_id, user_id=user_id)
        
        if not reflection:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Reflection not found"
            )
        
        updated = await reflection_crud.update(db=db, db_obj=reflection, obj_in=data)
        return ReflectionOut.model_validate(updated)
    
    @staticmethod
    async def pin_reflection(
        db: AsyncSession,
        reflection_id: str,
        user_id: str
    ) -> ReflectionOut:
        """Pin/unpin reflection"""
        reflection = await reflection_crud.pin_reflection(
            db=db,
            reflection_id=reflection_id,
            user_id=user_id
        )
        return ReflectionOut.model_validate(reflection)
    
    @staticmethod
    async def get_chat_reflections(
        db: AsyncSession,
        chat_id: str,
        user_id: str
    ) -> List[ReflectionOut]:
        """Get reflections from a specific chat"""
        from app.crud.chat_crud import chat_crud
        
        # Verify chat belongs to user
        chat = await chat_crud.get(db, chat_id, user_id=user_id)
        if not chat:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Chat not found"
            )
        
        reflections = await reflection_crud.get_chat_reflections(
            db=db,
            chat_id=chat_id
        )
        return [ReflectionOut.model_validate(r) for r in reflections]
