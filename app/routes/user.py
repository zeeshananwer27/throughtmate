"""
User Routes - User profile endpoints
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.db_config import get_db
from app.schemas.auth import UserResponse
from app.services import UserService
from app.utils.jwt import get_current_active_user

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserResponse)
async def get_me(
    current_user: dict = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get current authenticated user's profile
    
    **Requires:** Valid access token in Authorization header
    
    **Returns:**
    - User ID (UUID)
    - Email
    - Name
    - Account status (is_active)
    - Registration date (created_at)
    
    **Example Header:**
    ```
    Authorization: Bearer your_access_token_here
    ```
    
    **Example Response:**
    ```json
    {
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "email": "user@example.com",
        "name": "John Doe",
        "is_active": true,
        "created_at": "2024-01-15T10:30:00"
    }
    ```
    """
    return await UserService.get_current_user_profile(db, current_user)