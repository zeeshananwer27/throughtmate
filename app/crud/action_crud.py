"""
Action CRUD Operations
"""
from typing import List
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models import Action
from app.schemas.action import ActionCreate, ActionUpdate
from .base import CRUDBase


class CRUDAction(CRUDBase[Action, ActionCreate, ActionUpdate]):
    """CRUD operations for Action"""
    
    async def get_user_actions(
        self,
        db: AsyncSession,
        user_id: str,
        priority: str | None = None,
        completed: bool | None = None,
        skip: int = 0,
        limit: int = 50
    ) -> List[Action]:
        """Get user's actions with filters"""
        stmt = (
            select(Action)
            .where(Action.user_id == user_id, Action.is_deleted == False)
            .order_by(Action.due_at.asc().nullslast(), Action.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        
        if priority:
            stmt = stmt.where(Action.priority == priority)
        
        if completed is not None:
            stmt = stmt.where(Action.is_completed == completed)
        
        result = await db.execute(stmt)
        return result.scalars().all()
    
    async def get_overdue_actions(
        self,
        db: AsyncSession,
        user_id: str
    ) -> List[Action]:
        """Get overdue actions"""
        stmt = (
            select(Action)
            .where(
                Action.user_id == user_id,
                Action.is_deleted == False,
                Action.is_completed == False,
                Action.due_at < datetime.utcnow()
            )
            .order_by(Action.due_at.asc())
        )
        
        result = await db.execute(stmt)
        return result.scalars().all()
    
    async def complete_action(
        self,
        db: AsyncSession,
        action_id: str,
        user_id: str
    ) -> Action:
        """Mark action as completed"""
        action = await self.get(db, action_id, user_id=user_id)
        action.is_completed = True
        action.completed_at = datetime.utcnow()
        await db.commit()
        await db.refresh(action)
        return action


action_crud = CRUDAction(Action)
