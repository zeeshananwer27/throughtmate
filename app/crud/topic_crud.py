"""
Topic CRUD Operations
"""
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models import Topic, TopicItem
from app.schemas.topic import TopicCreate, TopicUpdate, TopicItemCreate
from .base import CRUDBase


class CRUDTopic(CRUDBase[Topic, TopicCreate, TopicUpdate]):
    """CRUD operations for Topic"""
    
    async def get_user_topics(
        self,
        db: AsyncSession,
        user_id: str,
        parent_id: str | None = None
    ) -> List[Topic]:
        """Get user's topics (optionally filtered by parent)"""
        stmt = (
            select(Topic)
            .where(Topic.user_id == user_id, Topic.is_deleted == False)
            .order_by(Topic.sort_order, Topic.name)
        )
        
        if parent_id:
            stmt = stmt.where(Topic.parent_topic_id == parent_id)
        else:
            stmt = stmt.where(Topic.parent_topic_id.is_(None))
        
        result = await db.execute(stmt)
        return result.scalars().all()
    
    async def get_topic_tree(
        self,
        db: AsyncSession,
        user_id: str
    ) -> List[Topic]:
        """Get hierarchical topic tree"""
        # Get all topics
        stmt = (
            select(Topic)
            .where(Topic.user_id == user_id, Topic.is_deleted == False)
            .order_by(Topic.sort_order, Topic.name)
        )
        
        result = await db.execute(stmt)
        return result.scalars().all()


class CRUDTopicItem(CRUDBase[TopicItem, TopicItemCreate, dict]):
    """CRUD operations for TopicItem"""
    
    async def get_topic_items(
        self,
        db: AsyncSession,
        topic_id: str
    ) -> List[TopicItem]:
        """Get all items in a topic"""
        stmt = (
            select(TopicItem)
            .where(TopicItem.topic_id == topic_id)
            .order_by(TopicItem.sort_order, TopicItem.created_at.desc())
        )
        
        result = await db.execute(stmt)
        return result.scalars().all()
    
    async def get_items_by_type(
        self,
        db: AsyncSession,
        topic_id: str,
        item_type: str
    ) -> List[TopicItem]:
        """Get items of specific type in a topic"""
        stmt = (
            select(TopicItem)
            .where(
                TopicItem.topic_id == topic_id,
                TopicItem.item_type == item_type
            )
            .order_by(TopicItem.sort_order, TopicItem.created_at.desc())
        )
        
        result = await db.execute(stmt)
        return result.scalars().all()


topic_crud = CRUDTopic(Topic)
topic_item_crud = CRUDTopicItem(TopicItem)
