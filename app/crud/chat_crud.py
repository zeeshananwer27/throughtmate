"""
Chat CRUD Operations
"""
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.models import Chat, Message
from app.schemas.chat import ChatCreate, ChatUpdate
from .base import CRUDBase


class CRUDChat(CRUDBase[Chat, ChatCreate, ChatUpdate]):
    """CRUD operations for Chat"""
    
    async def get_user_chats(
        self,
        db: AsyncSession,
        user_id: str,
        skip: int = 0,
        limit: int = 50,
        include_archived: bool = False
    ) -> List[Chat]:
        """Get all chats for a user"""
        stmt = (
            select(Chat)
            .where(Chat.user_id == user_id, Chat.is_deleted == False)
            .order_by(Chat.updated_at.desc())
            .offset(skip)
            .limit(limit)
        )
        
        if not include_archived:
            stmt = stmt.where(Chat.is_archived == False)
        
        result = await db.execute(stmt)
        return result.scalars().all()
    
    async def get_with_message_count(
        self,
        db: AsyncSession,
        chat_id: str,
        user_id: str
    ):
        """Get chat with message count"""
        stmt = (
            select(
                Chat,
                func.count(Message.id).label("message_count")
            )
            .outerjoin(Message, Chat.id == Message.chat_id)
            .where(Chat.id == chat_id, Chat.user_id == user_id, Chat.is_deleted == False)
            .group_by(Chat.id)
        )
        
        result = await db.execute(stmt)
        row = result.first()
        
        if not row:
            return None
        
        chat, message_count = row
        chat.message_count = message_count
        return chat
    
    async def archive_chat(
        self,
        db: AsyncSession,
        chat_id: str,
        user_id: str
    ) -> Chat:
        """Archive a chat"""
        chat = await self.get(db, chat_id, user_id=user_id)
        chat.is_archived = True
        await db.commit()
        await db.refresh(chat)
        return chat


chat_crud = CRUDChat(Chat)
