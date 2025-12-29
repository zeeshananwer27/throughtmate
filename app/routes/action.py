"""
Action Routes
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from app.database.db_config import get_db
from app.schemas.action import ActionCreate, ActionUpdate, ActionOut
from app.services.action_service import ActionService
from app.utils.jwt import get_current_active_user


router = APIRouter(prefix="/actions", tags=["Actions"])


@router.post("/", response_model=ActionOut)
async def create_action(
    data: ActionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Create a new action"""
    return await ActionService.create_action(
        db=db,
        data=data,
        user_id=current_user["id"]
    )


@router.get("/", response_model=List[ActionOut])
async def get_actions(
    priority: str | None = None,
    completed: bool | None = None,
    skip: int = 0,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Get user's actions"""
    return await ActionService.get_user_actions(
        db=db,
        user_id=current_user["id"],
        priority=priority,
        completed=completed,
        skip=skip,
        limit=limit
    )


@router.get("/overdue", response_model=List[ActionOut])
async def get_overdue_actions(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Get overdue actions"""
    return await ActionService.get_overdue_actions(
        db=db,
        user_id=current_user["id"]
    )


@router.post("/{action_id}/complete", response_model=ActionOut)
async def complete_action(
    action_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Mark action as completed"""
    return await ActionService.complete_action(
        db=db,
        action_id=action_id,
        user_id=current_user["id"]
    )
