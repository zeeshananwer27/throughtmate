"""
Topic Service - Business logic for topic operations
"""
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.models.topic import Topic
from app.schemas.topic import TopicCreate, TopicUpdate, TopicOut, TopicItemCreate
from app.crud.topic_crud import topic_crud, topic_item_crud


class TopicService:
    """Service for topic operations"""
    
    @staticmethod
    async def create_topic(
        db: AsyncSession,
        data: TopicCreate,
        user_id: str
    ) -> TopicOut:
        """Create a new topic"""
        topic = await topic_crud.create(db=db, obj_in=data, user_id=user_id)
        return TopicOut.model_validate(topic)
    
    @staticmethod
    async def get_user_topics(
        db: AsyncSession,
        user_id: str,
        parent_id: str | None = None
    ) -> List[TopicOut]:
        """Get user's topics"""
        topics = await topic_crud.get_user_topics(
            db=db,
            user_id=user_id,
            parent_id=parent_id
        )
        return [TopicOut.model_validate(topic) for topic in topics]
    
    @staticmethod
    async def update_topic(
        db: AsyncSession,
        topic_id: str,
        data: TopicUpdate,
        user_id: str
    ) -> TopicOut:
        """Update topic"""
        topic = await topic_crud.get(db, topic_id, user_id=user_id)
        
        if not topic:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Topic not found"
            )
        
        updated_topic = await topic_crud.update(db=db, db_obj=topic, obj_in=data)
        return TopicOut.model_validate(updated_topic)
    
    @staticmethod
    async def delete_topic(
        db: AsyncSession,
        topic_id: str,
        user_id: str
    ):
        """Delete topic"""
        await topic_crud.delete(db=db, id=topic_id, user_id=user_id)
        return {"message": "Topic deleted successfully"}
    
    @staticmethod
    async def link_item_to_topic(
        db: AsyncSession,
        data: TopicItemCreate,
        user_id: str
    ):
        """Link an item to a topic"""
        topic = await topic_crud.get(db, str(data.topic_id), user_id=user_id)
        
        if not topic:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Topic not found"
            )
        
        topic_item = await topic_item_crud.create(db=db, obj_in=data)
        return {"message": "Item linked to topic", "id": str(topic_item.id)}
    
    @staticmethod
    async def get_topic_tree(
        db: AsyncSession,
        user_id: str
    ) -> List[TopicOut]:
        """Get hierarchical topic tree"""
        topics = await topic_crud.get_topic_tree(
            db=db,
            user_id=user_id
        )
        return [TopicOut.model_validate(t) for t in topics]
    
    @staticmethod
    async def get_topic_items(
        db: AsyncSession,
        topic_id: str,
        user_id: str,
        item_type: str | None = None
    ):
        """Get items in a topic"""
        topic = await topic_crud.get(db, topic_id, user_id=user_id)
        
        if not topic:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Topic not found"
            )
        
        if item_type:
            items = await topic_item_crud.get_items_by_type(
                db=db,
                topic_id=topic_id,
                item_type=item_type
            )
        else:
            items = await topic_item_crud.get_topic_items(
                db=db,
                topic_id=topic_id
            )
        
        return items
