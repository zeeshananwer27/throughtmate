"""
User Service - User-related business logic
"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException, status
import uuid

from app.models import User
from app.schemas.auth import UserResponse


class UserService:
    """User service for user profile operations"""

    @staticmethod
    async def get_user_by_id(db: AsyncSession, user_id: str) -> UserResponse:
        """
        Get user by ID
        
        Args:
            db: Database session
            user_id: User UUID as string
            
        Returns:
            UserResponse with user data
            
        Raises:
            HTTPException: If user not found
        """
        try:
            user_uuid = uuid.UUID(user_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid user ID format"
            )
        
        stmt = select(User).where(
            User.id == user_uuid,
            User.is_deleted == False
        )
        result = await db.execute(stmt)
        user = result.scalar_one_or_none()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        return UserResponse(
            id=str(user.id),
            email=user.email,
            name=user.name,
            is_active=user.is_active,
            created_at=user.created_at.isoformat()
        )

    @staticmethod
    async def get_current_user_profile(db: AsyncSession, current_user: dict) -> UserResponse:
        """
        Get current authenticated user's profile
        
        Args:
            db: Database session
            current_user: Current user from JWT (contains id and email)
            
        Returns:
            UserResponse with user data
        """
        return await UserService.get_user_by_id(db, current_user["id"])
    