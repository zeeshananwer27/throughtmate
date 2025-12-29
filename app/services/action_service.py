"""
Action Service - Business logic for action operations
"""
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.models.action import Action
from app.schemas.action import ActionCreate, ActionUpdate, ActionOut
from app.crud.action_crud import action_crud


class ActionService:
    """Service for action operations"""
    
    @staticmethod
    async def create_action(
        db: AsyncSession,
        data: ActionCreate,
        user_id: str
    ) -> ActionOut:
        """Create a new action"""
        action = await action_crud.create(db=db, obj_in=data, user_id=user_id)
        return ActionOut.model_validate(action)
    
    @staticmethod
    async def get_user_actions(
        db: AsyncSession,
        user_id: str,
        priority: str | None = None,
        completed: bool | None = None,
        skip: int = 0,
        limit: int = 50
    ) -> List[ActionOut]:
        """Get user's actions"""
        actions = await action_crud.get_user_actions(
            db=db,
            user_id=user_id,
            priority=priority,
            completed=completed,
            skip=skip,
            limit=limit
        )
        return [ActionOut.model_validate(a) for a in actions]
    
    @staticmethod
    async def complete_action(
        db: AsyncSession,
        action_id: str,
        user_id: str
    ) -> ActionOut:
        """Mark action as completed"""
        action = await action_crud.complete_action(
            db=db,
            action_id=action_id,
            user_id=user_id
        )
        return ActionOut.model_validate(action)
    
    @staticmethod
    async def get_overdue_actions(
        db: AsyncSession,
        user_id: str
    ) -> List[ActionOut]:
        """Get overdue actions"""
        actions = await action_crud.get_overdue_actions(
            db=db,
            user_id=user_id
        )
        return [ActionOut.model_validate(a) for a in actions]
