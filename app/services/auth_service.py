"""
Authentication Service - Business logic for signup, signin, and token management
"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException, status
from datetime import datetime, timedelta
import uuid

from app.models import User, Session
from app.schemas.auth import SignupRequest, SigninRequest, TokenResponse
from app.utils.password import PasswordHandler
from app.utils.jwt import create_access_token, create_refresh_token, verify_token
from app.core.config import settings


class AuthService:
    """Authentication service for user signup, signin, and token management"""

    @staticmethod
    async def signup(db: AsyncSession, data: SignupRequest) -> TokenResponse:
        """
        Register a new user
        
        Args:
            db: Database session
            data: Signup request data
            
        Returns:
            TokenResponse with access and refresh tokens
            
        Raises:
            HTTPException: If email already exists
        """
        # Check if user already exists
        stmt = select(User).where(
            User.email == data.email,
            User.is_deleted == False
        )
        result = await db.execute(stmt)
        existing_user = result.scalar_one_or_none()
        
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )
        
        # Hash password
        hashed_password = PasswordHandler.hash_password(data.password)
        
        # Create new user
        new_user = User(
            id=uuid.uuid4(),
            email=data.email,
            name=data.name,
            password_hash=hashed_password,
            is_active=True,
            is_deleted=False,
        )
        
        db.add(new_user)
        await db.commit()
        await db.refresh(new_user)
        
        # Generate tokens
        access_token = create_access_token(
            data={"sub": str(new_user.id), "email": new_user.email}
        )
        refresh_token = create_refresh_token(
            data={"sub": str(new_user.id)}
        )
        
        # Store session
        session = Session(
            id=uuid.uuid4(),
            user_id=new_user.id,
            access_token=access_token,
            refresh_token=refresh_token,
            expires_at=datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
            is_deleted=False
        )
        db.add(session)
        await db.commit()
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        )

    @staticmethod
    async def signin(db: AsyncSession, data: SigninRequest) -> TokenResponse:
        """
        Sign in user with email and password
        
        Args:
            db: Database session
            data: Signin request data
            
        Returns:
            TokenResponse with access and refresh tokens
            
        Raises:
            HTTPException: If credentials are invalid or user is inactive
        """
        # Find user by email
        stmt = select(User).where(
            User.email == data.email,
            User.is_deleted == False
        )
        result = await db.execute(stmt)
        user = result.scalar_one_or_none()
        
        # Check if user exists
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )
        
        # Verify password
        if not user.password_hash or not PasswordHandler.verify_password(data.password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )
        
        # Check if user is active
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is inactive. Please contact support."
            )
        
        # Generate tokens
        access_token = create_access_token(
            data={"sub": str(user.id), "email": user.email}
        )
        refresh_token = create_refresh_token(
            data={"sub": str(user.id)}
        )
        
        # Store session
        session = Session(
            id=uuid.uuid4(),
            user_id=user.id,
            access_token=access_token,
            refresh_token=refresh_token,
            expires_at=datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
            is_deleted=False
        )
        db.add(session)
        await db.commit()
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        )

    @staticmethod
    async def refresh_access_token(db: AsyncSession, refresh_token: str) -> TokenResponse:
        """
        Refresh access token using refresh token
        
        Args:
            db: Database session
            refresh_token: Valid refresh token
            
        Returns:
            TokenResponse with new access token
            
        Raises:
            HTTPException: If refresh token is invalid
        """
        # Verify refresh token
        try:
            payload = verify_token(refresh_token, token_type="refresh")
            user_id = payload.get("sub")
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired refresh token"
            )
        
        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token"
            )
        
        # Verify session exists
        stmt = select(Session).where(
            Session.refresh_token == refresh_token,
            Session.is_deleted == False,
            Session.expires_at > datetime.utcnow()
        )
        result = await db.execute(stmt)
        session = result.scalar_one_or_none()
        
        if not session:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired refresh token"
            )
        
        # Get user
        user_stmt = select(User).where(User.id == uuid.UUID(user_id))
        user_result = await db.execute(user_stmt)
        user = user_result.scalar_one_or_none()
        
        if not user or not user.is_active or user.is_deleted:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found or inactive"
            )
        
        # Generate new access token
        new_access_token = create_access_token(
            data={"sub": str(user.id), "email": user.email}
        )
        
        # Update session
        session.access_token = new_access_token
        await db.commit()
        
        return TokenResponse(
            access_token=new_access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        )

    @staticmethod
    async def logout(db: AsyncSession, access_token: str) -> dict:
        """
        Logout user by invalidating session
        
        Args:
            db: Database session
            access_token: Current access token
            
        Returns:
            Success message
        """
        stmt = select(Session).where(
            Session.access_token == access_token,
            Session.is_deleted == False
        )
        result = await db.execute(stmt)
        session = result.scalar_one_or_none()
        
        if session:
            session.is_deleted = True
            session.deleted_at = datetime.utcnow()
            await db.commit()
        
        return {"message": "Successfully logged out"}