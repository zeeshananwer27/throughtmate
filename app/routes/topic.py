"""
Topic Routes - Endpoints for managing topics and topic items
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from typing import List
import uuid

from app.database.db_config import get_db
from app.schemas.topic import TopicCreate, TopicUpdate, TopicOut, TopicItemOut
from app.models import Topic, TopicItem, Message, Reflection, Action, UploadedFile
from app.utils.jwt import get_current_active_user

router = APIRouter(prefix="/topics", tags=["Topics"])


@router.post("/", response_model=TopicOut, status_code=status.HTTP_201_CREATED)
async def create_topic(
    data: TopicCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """
    Create a new topic
    
    Topics are containers for organizing conversations, reflections, actions, and files
    """
    topic = Topic(
        id=uuid.uuid4(),
        user_id=uuid.UUID(current_user["id"]),
        name=data.name,
        description=data.description,
        icon=data.icon,
        color=data.color or "#3B82F6",
        parent_topic_id=data.parent_topic_id,
        sort_order=data.sort_order,
        is_deleted=False
    )
    
    db.add(topic)
    await db.commit()
    await db.refresh(topic)
    
    # Add counts
    topic_out = TopicOut.model_validate(topic)
    topic_out.message_count = 0
    topic_out.reflection_count = 0
    topic_out.action_count = 0
    topic_out.file_count = 0
    topic_out.total_items = 0
    
    return topic_out


@router.get("/", response_model=List[TopicOut])
async def get_topics(
    skip: int = 0,
    limit: int = 100,
    parent_id: str = Query(None, description="Filter by parent topic ID"),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """
    Get all topics for current user with item counts
    """
    user_id = uuid.UUID(current_user["id"])
    
    # Build query
    query = select(Topic).where(
        Topic.user_id == user_id,
        Topic.is_deleted == False
    )
    
    if parent_id:
        query = query.where(Topic.parent_topic_id == uuid.UUID(parent_id))
    else:
        query = query.where(Topic.parent_topic_id.is_(None))
    
    query = query.order_by(Topic.sort_order, Topic.created_at.desc()).offset(skip).limit(limit)
    
    result = await db.execute(query)
    topics = result.scalars().all()
    
    # Get counts for each topic
    topics_out = []
    for topic in topics:
        # Count items in this topic
        count_query = select(func.count(TopicItem.id)).where(
            TopicItem.topic_id == topic.id
        )
        count_result = await db.execute(count_query)
        total_items = count_result.scalar() or 0
        
        # Count by type
        message_count_query = select(func.count(TopicItem.id)).where(
            and_(TopicItem.topic_id == topic.id, TopicItem.item_type == 'message')
        )
        message_result = await db.execute(message_count_query)
        message_count = message_result.scalar() or 0
        
        reflection_count_query = select(func.count(TopicItem.id)).where(
            and_(TopicItem.topic_id == topic.id, TopicItem.item_type == 'reflection')
        )
        reflection_result = await db.execute(reflection_count_query)
        reflection_count = reflection_result.scalar() or 0
        
        action_count_query = select(func.count(TopicItem.id)).where(
            and_(TopicItem.topic_id == topic.id, TopicItem.item_type == 'action')
        )
        action_result = await db.execute(action_count_query)
        action_count = action_result.scalar() or 0
        
        file_count_query = select(func.count(TopicItem.id)).where(
            and_(TopicItem.topic_id == topic.id, TopicItem.item_type == 'file')
        )
        file_result = await db.execute(file_count_query)
        file_count = file_result.scalar() or 0
        
        topic_out = TopicOut.model_validate(topic)
        topic_out.message_count = message_count
        topic_out.reflection_count = reflection_count
        topic_out.action_count = action_count
        topic_out.file_count = file_count
        topic_out.total_items = total_items
        
        topics_out.append(topic_out)
    
    return topics_out


@router.get("/{topic_id}", response_model=TopicOut)
async def get_topic(
    topic_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Get a specific topic by ID"""
    user_id = uuid.UUID(current_user["id"])
    
    stmt = select(Topic).where(
        Topic.id == uuid.UUID(topic_id),
        Topic.user_id == user_id,
        Topic.is_deleted == False
    )
    result = await db.execute(stmt)
    topic = result.scalar_one_or_none()
    
    if not topic:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Topic not found"
        )
    
    # Get counts
    count_query = select(func.count(TopicItem.id)).where(TopicItem.topic_id == topic.id)
    count_result = await db.execute(count_query)
    total_items = count_result.scalar() or 0
    
    topic_out = TopicOut.model_validate(topic)
    topic_out.total_items = total_items
    topic_out.message_count = 0
    topic_out.reflection_count = 0
    topic_out.action_count = 0
    topic_out.file_count = 0
    
    return topic_out


@router.get("/{topic_id}/items")
async def get_topic_items(
    topic_id: str,
    item_type: str = Query(None, description="Filter by item type: message, reflection, action, file"),
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """
    Get all items linked to a topic
    
    Returns messages, reflections, actions, and files associated with this topic
    """
    user_id = uuid.UUID(current_user["id"])
    
    # Verify topic belongs to user
    topic_stmt = select(Topic).where(
        Topic.id == uuid.UUID(topic_id),
        Topic.user_id == user_id,
        Topic.is_deleted == False
    )
    topic_result = await db.execute(topic_stmt)
    topic = topic_result.scalar_one_or_none()
    
    if not topic:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Topic not found"
        )
    
    # Get topic items
    query = select(TopicItem).where(TopicItem.topic_id == uuid.UUID(topic_id))
    
    if item_type:
        query = query.where(TopicItem.item_type == item_type)
    
    query = query.order_by(TopicItem.created_at.desc()).offset(skip).limit(limit)
    
    result = await db.execute(query)
    topic_items = result.scalars().all()
    
    # Fetch actual items with details
    items_with_details = []
    for topic_item in topic_items:
        item_detail = {
            "id": str(topic_item.id),
            "item_type": topic_item.item_type,
            "item_id": str(topic_item.item_id),
            "confidence_score": topic_item.confidence_score,
            "source": topic_item.source,
            "created_at": topic_item.created_at,
            "title": None,
            "content": None,
            "chat_id": None  # Add chat_id for navigation
        }
        
        # Fetch the actual item based on type
        if topic_item.item_type == "message":
            msg_stmt = select(Message).where(Message.id == topic_item.item_id)
            msg_result = await db.execute(msg_stmt)
            msg = msg_result.scalar_one_or_none()
            if msg:
                item_detail["content"] = msg.content
                item_detail["title"] = msg.content[:50] + "..." if len(msg.content) > 50 else msg.content
                item_detail["chat_id"] = str(msg.chat_id)
        
        elif topic_item.item_type == "reflection":
            refl_stmt = select(Reflection).where(Reflection.id == topic_item.item_id)
            refl_result = await db.execute(refl_stmt)
            refl = refl_result.scalar_one_or_none()
            if refl:
                item_detail["title"] = refl.title
                item_detail["content"] = refl.content
                item_detail["chat_id"] = str(refl.chat_id)
        
        elif topic_item.item_type == "action":
            action_stmt = select(Action).where(Action.id == topic_item.item_id)
            action_result = await db.execute(action_stmt)
            action = action_result.scalar_one_or_none()
            if action:
                item_detail["title"] = action.title
                item_detail["content"] = action.description
                item_detail["chat_id"] = str(action.chat_id)
        
        elif topic_item.item_type == "file":
            file_stmt = select(UploadedFile).where(UploadedFile.id == topic_item.item_id)
            file_result = await db.execute(file_stmt)
            file = file_result.scalar_one_or_none()
            if file:
                item_detail["title"] = file.filename
                item_detail["content"] = f"File: {file.file_type}"
                item_detail["chat_id"] = str(file.chat_id) if file.chat_id else None
        
        items_with_details.append(item_detail)
    
    return items_with_details


@router.patch("/{topic_id}", response_model=TopicOut)
async def update_topic(
    topic_id: str,
    data: TopicUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Update a topic"""
    user_id = uuid.UUID(current_user["id"])
    
    stmt = select(Topic).where(
        Topic.id == uuid.UUID(topic_id),
        Topic.user_id == user_id,
        Topic.is_deleted == False
    )
    result = await db.execute(stmt)
    topic = result.scalar_one_or_none()
    
    if not topic:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Topic not found"
        )
    
    # Update fields
    if data.name is not None:
        topic.name = data.name
    if data.description is not None:
        topic.description = data.description
    if data.icon is not None:
        topic.icon = data.icon
    if data.color is not None:
        topic.color = data.color
    if data.sort_order is not None:
        topic.sort_order = data.sort_order
    
    await db.commit()
    await db.refresh(topic)
    
    topic_out = TopicOut.model_validate(topic)
    topic_out.total_items = 0
    topic_out.message_count = 0
    topic_out.reflection_count = 0
    topic_out.action_count = 0
    topic_out.file_count = 0
    
    return topic_out


@router.delete("/{topic_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_topic(
    topic_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Soft delete a topic"""
    user_id = uuid.UUID(current_user["id"])
    
    stmt = select(Topic).where(
        Topic.id == uuid.UUID(topic_id),
        Topic.user_id == user_id,
        Topic.is_deleted == False
    )
    result = await db.execute(stmt)
    topic = result.scalar_one_or_none()
    
    if not topic:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Topic not found"
        )
    
    topic.is_deleted = True
    topic.deleted_at = func.now()
    
    await db.commit()
    
    return None
