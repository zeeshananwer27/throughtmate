"""
Chat Routes - Chat and message endpoints with AI processing
"""
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
import uuid
from app.database.db_config import get_db
from app.schemas.chat import ChatCreate, ChatUpdate, ChatOut
from app.schemas.message import ProcessMessageRequest, ProcessMessageResponse
from app.services.chat_service import ChatService
from app.utils.jwt import get_current_active_user
from app.core.config import settings


router = APIRouter(prefix="/chats", tags=["Chats"])


@router.post("/", response_model=ChatOut)
async def create_chat(
    data: ChatCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Create a new chat"""
    return await ChatService.create_chat(
        db=db,
        data=data,
        user_id=current_user["id"]
    )


@router.get("/", response_model=List[ChatOut])
async def get_chats(
    skip: int = 0,
    limit: int = 50,
    include_archived: bool = False,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Get all chats for current user"""
    return await ChatService.get_user_chats(
        db=db,
        user_id=current_user["id"],
        skip=skip,
        limit=limit,
        include_archived=include_archived
    )


@router.get("/{chat_id}", response_model=ChatOut)
async def get_chat(
    chat_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Get specific chat"""
    return await ChatService.get_chat(
        db=db,
        chat_id=chat_id,
        user_id=current_user["id"]
    )


@router.patch("/{chat_id}", response_model=ChatOut)
async def update_chat(
    chat_id: str,
    data: ChatUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Update chat"""
    return await ChatService.update_chat(
        db=db,
        chat_id=chat_id,
        data=data,
        user_id=current_user["id"]
    )


@router.delete("/{chat_id}")
async def delete_chat(
    chat_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Delete chat"""
    return await ChatService.delete_chat(
        db=db,
        chat_id=chat_id,
        user_id=current_user["id"]
    )


@router.post("/{chat_id}/messages", response_model=ProcessMessageResponse)
async def send_message(
    chat_id: str,
    data: ProcessMessageRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """
    Send a message and get AI response
    
    This processes the message through the full ThoughtMate AI pipeline:
    1. Classification
    2. Memory retrieval  
    3. Reasoning
    4. Persona styling (using chat's selected persona)
    """
    # Get the chat to fetch its persona_id
    from app.models import Chat, Persona
    from sqlalchemy import select
    
    stmt = select(Chat).where(
        Chat.id == uuid.UUID(chat_id),
        Chat.user_id == uuid.UUID(current_user["id"]),
        Chat.is_deleted == False
    )
    result = await db.execute(stmt)
    chat = result.scalar_one_or_none()
    
    if not chat:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat not found"
        )
    
    # Get persona prompt template
    persona_prompt = "coach"  # Default fallback
    
    print(f"\n{'='*60}")
    print(f"[CHAT ROUTE] Processing message for chat: {chat_id}")
    print(f"[CHAT ROUTE] Chat persona_id: {chat.persona_id}")
    print(f"{'='*60}")
    
    if chat.persona_id:
        # Fetch persona from database
        persona_stmt = select(Persona).where(
            Persona.id == chat.persona_id,
            Persona.is_deleted == False
        )
        persona_result = await db.execute(persona_stmt)
        persona = persona_result.scalar_one_or_none()
        
        if persona:
            # Use the persona's prompt template
            persona_prompt = persona.prompt_template
            print(f"\n[PERSONA FETCH] ✅ Found persona: {persona.name}")
            print(f"[PERSONA FETCH] System: {persona.is_system}")
            print(f"[PERSONA FETCH] Prompt length: {len(persona.prompt_template)} chars")
            print(f"[PERSONA FETCH] Prompt preview: {persona.prompt_template[:150]}...")
            print(f"[PERSONA FETCH] Temperature: {persona.temperature}")
        else:
            print(f"\n[PERSONA FETCH] ❌ Persona ID {chat.persona_id} not found, using default")
    else:
        # No persona set, get default
        print(f"\n[PERSONA FETCH] No persona_id set, looking for default...")
        default_stmt = select(Persona).where(
            Persona.is_default == True,
            Persona.is_deleted == False
        ).limit(1)
        default_result = await db.execute(default_stmt)
        default_persona = default_result.scalar_one_or_none()
        
        if default_persona:
            persona_prompt = default_persona.prompt_template
            print(f"[PERSONA FETCH] ✅ Using default persona: {default_persona.name}")
        else:
            print(f"[PERSONA FETCH] ❌ No default persona found, using hardcoded 'coach'")
    
    print(f"\n[PERSONA FETCH] Final persona_prompt length: {len(persona_prompt)} chars")
    print(f"[PERSONA FETCH] Passing to ChatService.process_message()")
    print(f"{'='*60}\n")
    
    return await ChatService.process_message(
        db=db,
        chat_id=chat_id,
        data=data,
        user_id=current_user["id"],
        sync_database_url=settings.SYNC_DATABASE_URL,
        openai_api_key=settings.OPENAI_API_KEY,
        persona=persona_prompt
    )


@router.get("/{chat_id}/messages")
async def get_chat_messages(
    chat_id: str,
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Get all messages in a chat"""
    return await ChatService.get_chat_messages(
        db=db,
        chat_id=chat_id,
        user_id=current_user["id"],
        skip=skip,
        limit=limit
    )


@router.get("/messages/search")
async def search_messages(
    query: str,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Search messages by content"""
    return await ChatService.search_messages(
        db=db,
        user_id=current_user["id"],
        query=query,
        limit=limit
    )


@router.get("/messages/type/{message_type}")
async def get_messages_by_type(
    message_type: str,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Get messages by classification type (reflection, action, conversation)"""
    return await ChatService.get_messages_by_type(
        db=db,
        user_id=current_user["id"],
        message_type=message_type,
        limit=limit
    )
