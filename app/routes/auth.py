"""
Authentication Routes - Signup, Signin, Refresh, Logout
"""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import uuid

from app.database.db_config import get_db
from app.schemas.auth import (
    SignupRequest,
    SigninRequest,
    TokenResponse,
    RefreshTokenRequest,
)
from app.services import AuthService
from app.models import User

router = APIRouter(prefix="/auth", tags=["Authentication"])
bearer_scheme = HTTPBearer()


@router.post("/signup", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def signup(
    data: SignupRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Register a new user account
    
    **Requirements:**
    - Email must be unique and valid
    - Name: 2-100 characters
    - Password: Minimum 8 characters with:
        - At least one uppercase letter
        - At least one lowercase letter
        - At least one digit
    - Confirm password must match
    
    **Returns:**
    - Access token (30 minutes validity)
    - Refresh token (7 days validity)
    
    **Example:**
    ```json
    {
        "email": "user@example.com",
        "name": "John Doe",
        "password": "SecurePass123",
        "confirm_password": "SecurePass123"
    }
    ```
    """
    return await AuthService.signup(db, data)


@router.post("/signin", response_model=TokenResponse)
async def signin(
    data: SigninRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Sign in with email and password
    
    **Returns:**
    - Access token (30 minutes validity)
    - Refresh token (7 days validity)
    
    **Errors:**
    - 401: Invalid credentials
    - 403: Account inactive
    
    **Example:**
    ```json
    {
        "email": "user@example.com",
        "password": "SecurePass123"
    }
    ```
    """
    return await AuthService.signin(db, data)


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    data: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Refresh access token using refresh token
    
    **Note:** Use this when your access token expires (after 30 minutes)
    
    **Returns:**
    - New access token
    - Same refresh token
    
    **Example:**
    ```json
    {
        "refresh_token": "your_refresh_token_here"
    }
    ```
    """
    return await AuthService.refresh_access_token(db, data.refresh_token)


@router.get("/me")
async def get_current_user_info(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db)
):
    """
    Get current authenticated user information
    
    **Requires:** Valid access token in Authorization header
    
    **Returns:** User profile information
    
    **Example Header:**
    ```
    Authorization: Bearer your_access_token_here
    ```
    """
    from app.utils.jwt import verify_token
    
    # Verify token and get user_id
    token = credentials.credentials
    payload = verify_token(token, token_type="access")
    user_id = payload.get("sub")
    
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials"
        )
    
    # Fetch user from database
    stmt = select(User).where(
        User.id == uuid.UUID(user_id),
        User.is_deleted == False
    )
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive"
        )
    
    return {
        "id": str(user.id),
        "email": user.email,
        "name": user.name,
        "is_active": user.is_active,
        "created_at": user.created_at.isoformat()
    }


@router.post("/logout")
async def logout(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db)
):
    """
    Logout user by invalidating current session
    
    **Requires:** Valid access token in Authorization header
    
    **Example Header:**
    ```
    Authorization: Bearer your_access_token_here
    ```
    """
    access_token = credentials.credentials
    return await AuthService.logout(db, access_token)