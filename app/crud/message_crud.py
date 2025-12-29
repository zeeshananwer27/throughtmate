"""
Message CRUD Operations
"""
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models import Message
from app.schemas.message import MessageCreate
from .base import CRUDBase


class CRUDMessage(CRUDBase[Message, MessageCreate, dict]):
    """CRUD operations for Message"""
    
    async def get_chat_messages(
        self,
        db: AsyncSession,
        chat_id: str,
        skip: int = 0,
        limit: int = 100
    ) -> List[Message]:
        """Get all messages in a chat"""
        stmt = (
            select(Message)
            .where(Message.chat_id == chat_id)
            .order_by(Message.created_at.asc())
            .offset(skip)
            .limit(limit)
        )
        
        result = await db.execute(stmt)
        return result.scalars().all()
    
    async def get_messages_by_type(
        self,
        db: AsyncSession,
        user_id: str,
        message_type: str,
        limit: int = 50
    ) -> List[Message]:
        """Get messages by classification type"""
        stmt = (
            select(Message)
            .join(Message.chat)
            .where(
                Message.chat.has(user_id=user_id),
                Message.message_type == message_type
            )
            .order_by(Message.created_at.desc())
            .limit(limit)
        )
        
        result = await db.execute(stmt)
        return result.scalars().all()
    
    async def search_messages(
        self,
        db: AsyncSession,
        user_id: str,
        query: str,
        limit: int = 20
    ) -> List[Message]:
        """Search messages by content"""
        stmt = (
            select(Message)
            .join(Message.chat)
            .where(
                Message.chat.has(user_id=user_id),
                Message.content.ilike(f"%{query}%")
            )
            .order_by(Message.created_at.desc())
            .limit(limit)
        )
        
        result = await db.execute(stmt)
        return result.scalars().all()


message_crud = CRUDMessage(Message)
