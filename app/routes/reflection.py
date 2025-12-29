"""
Reflection Routes
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from app.database.db_config import get_db
from app.schemas.reflection import ReflectionCreate, ReflectionUpdate, ReflectionOut
from app.services.reflection_service import ReflectionService
from app.utils.jwt import get_current_active_user


router = APIRouter(prefix="/reflections", tags=["Reflections"])


@router.post("/", response_model=ReflectionOut)
async def create_reflection(
    data: ReflectionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Create a new reflection"""
    return await ReflectionService.create_reflection(
        db=db,
        data=data,
        user_id=current_user["id"]
    )


@router.get("/", response_model=List[ReflectionOut])
async def get_reflections(
    reflection_type: str | None = None,
    pinned_only: bool = False,
    skip: int = 0,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Get user's reflections"""
    return await ReflectionService.get_user_reflections(
        db=db,
        user_id=current_user["id"],
        reflection_type=reflection_type,
        pinned_only=pinned_only,
        skip=skip,
        limit=limit
    )


@router.patch("/{reflection_id}", response_model=ReflectionOut)
async def update_reflection(
    reflection_id: str,
    data: ReflectionUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Update reflection"""
    return await ReflectionService.update_reflection(
        db=db,
        reflection_id=reflection_id,
        data=data,
        user_id=current_user["id"]
    )


@router.get("/chat/{chat_id}", response_model=List[ReflectionOut])
async def get_chat_reflections(
    chat_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Get reflections from a specific chat"""
    return await ReflectionService.get_chat_reflections(
        db=db,
        chat_id=chat_id,
        user_id=current_user["id"]
    )


@router.post("/{reflection_id}/pin", response_model=ReflectionOut)
async def pin_reflection(
    reflection_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Pin/unpin reflection"""
    return await ReflectionService.pin_reflection(
        db=db,
        reflection_id=reflection_id,
        user_id=current_user["id"]
    )
