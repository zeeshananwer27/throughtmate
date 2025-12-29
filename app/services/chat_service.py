"""
Chat Service - Business logic for chat and message operations
✅ FIXED: Actions and reflections now save correctly to database
✅ FIXED: Automatically creates topics and links them
"""
from typing import List, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException, status
import uuid
from datetime import datetime
from difflib import SequenceMatcher

from app.models import Chat, Message
from app.models.topic import Topic
from app.models.topic_item import TopicItem
from app.schemas.chat import ChatCreate, ChatUpdate, ChatOut
from app.schemas.message import MessageCreate, ProcessMessageRequest, ProcessMessageResponse
from app.crud import chat_crud, message_crud
from app.utils.ai import ThoughtMateOrchestrator


class ChatService:
    """Service for chat operations"""
    
    @staticmethod
    async def create_chat(
        db: AsyncSession,
        data: ChatCreate,
        user_id: str
    ) -> ChatOut:
        """Create a new chat"""
        chat = await chat_crud.create(
            db=db,
            obj_in=data,
            user_id=user_id
        )
        return ChatOut.model_validate(chat)
    
    @staticmethod
    async def get_user_chats(
        db: AsyncSession,
        user_id: str,
        skip: int = 0,
        limit: int = 50,
        include_archived: bool = False
    ) -> List[ChatOut]:
        """Get all chats for user"""
        chats = await chat_crud.get_user_chats(
            db=db,
            user_id=user_id,
            skip=skip,
            limit=limit,
            include_archived=include_archived
        )
        return [ChatOut.model_validate(chat) for chat in chats]
    
    @staticmethod
    async def get_chat(
        db: AsyncSession,
        chat_id: str,
        user_id: str
    ) -> ChatOut:
        """Get specific chat with message count"""
        chat = await chat_crud.get_with_message_count(
            db=db,
            chat_id=chat_id,
            user_id=user_id
        )
        
        if not chat:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Chat not found"
            )
        
        return ChatOut.model_validate(chat)
    
    @staticmethod
    async def update_chat(
        db: AsyncSession,
        chat_id: str,
        data: ChatUpdate,
        user_id: str
    ) -> ChatOut:
        """Update chat"""
        chat = await chat_crud.get(db, chat_id, user_id=user_id)
        
        if not chat:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Chat not found"
            )
        
        # If archiving, use the archive method
        if data.is_archived is not None and data.is_archived:
            chat = await chat_crud.archive_chat(
                db=db,
                chat_id=chat_id,
                user_id=user_id
            )
        else:
            chat = await chat_crud.update(
                db=db,
                db_obj=chat,
                obj_in=data
            )
        
        return ChatOut.model_validate(chat)
    
    @staticmethod
    async def delete_chat(
        db: AsyncSession,
        chat_id: str,
        user_id: str
    ) -> Dict[str, str]:
        """
        Delete chat and cleanup related topic items
        
        When a chat is deleted:
        1. Messages are auto-deleted via CASCADE
        2. We need to manually delete TopicItems referencing those messages
           (polymorphic references don't CASCADE automatically)
        3. We also delete TopicItems for reflections and actions linked to this chat
        """
        chat = await chat_crud.get(db, chat_id, user_id=user_id)
        
        if not chat:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Chat not found"
            )
        
        # Get all message IDs from this chat before deletion
        message_stmt = select(Message.id).where(Message.chat_id == chat_id)
        message_result = await db.execute(message_stmt)
        message_ids = [row[0] for row in message_result.all()]
        
        # Delete TopicItems that reference these messages
        if message_ids:
            from sqlalchemy import delete as sql_delete
            delete_topic_items_stmt = sql_delete(TopicItem).where(
                TopicItem.item_id.in_(message_ids),
                TopicItem.item_type == 'message'
            )
            await db.execute(delete_topic_items_stmt)
        
        # Get reflection IDs from this chat
        from app.models.reflection import Reflection
        reflection_stmt = select(Reflection.id).where(Reflection.chat_id == chat_id)
        reflection_result = await db.execute(reflection_stmt)
        reflection_ids = [row[0] for row in reflection_result.all()]
        
        # Delete TopicItems that reference these reflections
        if reflection_ids:
            from sqlalchemy import delete as sql_delete
            delete_reflection_items_stmt = sql_delete(TopicItem).where(
                TopicItem.item_id.in_(reflection_ids),
                TopicItem.item_type == 'reflection'
            )
            await db.execute(delete_reflection_items_stmt)
        
        # Get action IDs from this chat
        from app.models.action import Action
        action_stmt = select(Action.id).where(Action.chat_id == chat_id)
        action_result = await db.execute(action_stmt)
        action_ids = [row[0] for row in action_result.all()]
        
        # Delete TopicItems that reference these actions
        if action_ids:
            from sqlalchemy import delete as sql_delete
            delete_action_items_stmt = sql_delete(TopicItem).where(
                TopicItem.item_id.in_(action_ids),
                TopicItem.item_type == 'action'
            )
            await db.execute(delete_action_items_stmt)
        
        # Now delete the chat (messages, reflections, actions will CASCADE)
        await chat_crud.delete(db=db, id=chat_id, user_id=user_id)
        
        return {"message": "Chat deleted successfully"}
    
    # ==========================================
    # 🔥 FIXED: AUTO-CREATE AND LINK TOPICS
    # ==========================================
    @staticmethod
    async def _auto_link_to_topics(
        db: AsyncSession,
        user_id: str,
        item_id: str,
        item_type: str,
        detected_topics: List[str],
        confidence: float
    ) -> Dict[str, int]:
        """
        Automatically create topics (if needed) and link content to them
        
        Args:
            user_id: User who owns the content
            item_id: ID of the action/reflection/message
            item_type: 'action', 'reflection', or 'message'
            detected_topics: List of topic keywords from classifier (e.g., ['coffee', 'reminder', 'task'])
            confidence: Classification confidence (0-1)
        
        Returns:
            Dict with counts: {"topics_created": 2, "links_created": 2}
        """
        if not detected_topics or len(detected_topics) == 0:
            return {"topics_created": 0, "links_created": 0}
        
        print(f"\n[TOPIC LINKING] Detected topics: {detected_topics}")
        
        topics_created = 0
        links_created = 0
        
        # Process each detected topic
        for detected_topic_raw in detected_topics:
            # Clean up topic name (capitalize, strip whitespace)
            detected_topic = detected_topic_raw.strip().capitalize()
            
            if not detected_topic:
                continue
            
            print(f"\n  [TOPIC] Processing: '{detected_topic}'")
            
            # 1. Check if topic already exists for this user (case-insensitive)
            stmt = select(Topic).where(
                Topic.user_id == uuid.UUID(user_id),
                Topic.is_deleted == False
            )
            result = await db.execute(stmt)
            user_topics = result.scalars().all()
            
            # Look for exact match (case-insensitive)
            existing_topic = None
            for topic in user_topics:
                if topic.name.lower() == detected_topic.lower():
                    existing_topic = topic
                    print(f"    ℹ️ Topic '{detected_topic}' already exists")
                    break
            
            # 2. If topic doesn't exist, create it
            if not existing_topic:
                print(f"    ✅ Creating new topic: '{detected_topic}'")
                new_topic = Topic(
                    user_id=uuid.UUID(user_id),
                    name=detected_topic,
                    description=f"Auto-created from conversation",
                    color="#3B82F6",  # Default blue
                    icon="📌",  # Default icon
                    sort_order=0
                )
                db.add(new_topic)
                await db.flush()  # Get ID
                existing_topic = new_topic
                topics_created += 1
            
            # 3. Check if link already exists
            check_stmt = select(TopicItem).where(
                TopicItem.topic_id == existing_topic.id,
                TopicItem.item_id == uuid.UUID(item_id),
                TopicItem.item_type == item_type
            )
            check_result = await db.execute(check_stmt)
            existing_link = check_result.scalar_one_or_none()
            
            if existing_link:
                print(f"    ℹ️ Link already exists - skipping")
                continue
            
            # 4. Create topic_item link
            print(f"    ✅ Linking {item_type} to topic '{detected_topic}'")
            topic_item = TopicItem(
                topic_id=existing_topic.id,
                item_id=uuid.UUID(item_id),
                item_type=item_type,
                confidence_score=confidence,
                source="ai",
                added_by=None  # NULL = AI-tagged
            )
            db.add(topic_item)
            links_created += 1
        
        print(f"\n[TOPIC LINKING] Summary:")
        print(f"  - Topics created: {topics_created}")
        print(f"  - Links created: {links_created}")
        
        return {"topics_created": topics_created, "links_created": links_created}
    
    # ==========================================
    # MAIN MESSAGE PROCESSING
    # ==========================================
    @staticmethod
    async def process_message(
        db: AsyncSession,
        chat_id: str,
        data: ProcessMessageRequest,
        user_id: str,
        sync_database_url: str,
        openai_api_key: str,
        persona: str = "coach"
    ) -> ProcessMessageResponse:
        """
        Process message through AI pipeline
        ✅ FIXED: Actions and reflections now save correctly
        ✅ FIXED: Automatically creates topics and links them
        """
        # Verify chat exists
        chat = await chat_crud.get(db, chat_id, user_id=user_id)
        
        if not chat:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Chat not found"
            )
        
        # Initialize orchestrator
        orchestrator = ThoughtMateOrchestrator(
            database_url=sync_database_url,
            user_id=user_id,
            persona=persona,
            openai_api_key=openai_api_key
        )
        
        # ✅ Load conversation history from database (FIXED: Correct order)
        recent_messages = await message_crud.get_chat_messages(
            db=db,
            chat_id=chat_id,
            skip=0,
            limit=20  # Last 20 messages
        )
        
        # Populate orchestrator's conversation history (oldest first)
        for msg in reversed(recent_messages):  # ✅ FIXED: Reverse to get chronological order
            orchestrator.conversation_history.append({
                "role": "user" if msg.sender_type == "user" else "assistant",
                "content": msg.content,
                "message_id": str(msg.id)
            })
        
        # Process message through AI pipeline
        result = orchestrator.process_message(
            user_message=data.content,
            chat_id=chat_id
        )
        
        print(f"\n{'='*60}")
        print("[CHAT SERVICE] AI Pipeline Result:")
        print(f"  - Message ID: {result['message_id']}")
        print(f"  - Classification: {result['classification']['type']}")
        print(f"  - Detected Topics: {result['classification'].get('topics', [])}")
        print(f"  - Actions found: {len(result['response'].get('actions', []))}")
        print(f"  - Insights found: {len(result['response'].get('insights', []))}")
        print(f"{'='*60}\n")
        
        # Store user message in database
        user_message = Message(
            id=uuid.UUID(result["message_id"]),
            chat_id=uuid.UUID(chat_id),
            sender_type="user",
            content=data.content,
            message_type=result["classification"]["type"],
            classification_confidence=result["classification"]["confidence"],
            topics=result["classification"]["topics"],
            metadata_json=result["metadata"]
        )
        db.add(user_message)
        
        # Store AI response in database
        ai_message = Message(
            chat_id=uuid.UUID(chat_id),
            sender_type="assistant",
            content=result["response"]["answer"],
            message_type="conversation",
            metadata_json={
                "source_message_id": result["message_id"],
                "persona": persona,
                "actions_count": len(result["response"].get("actions", [])),
                "insights_count": len(result["response"].get("insights", []))
            }
        )
        db.add(ai_message)
        
        # ✅ CREATE EMBEDDING for semantic search
        from app.models.embedding import Embedding
        from langchain_openai import OpenAIEmbeddings
        
        embeddings_model = OpenAIEmbeddings(
            model="text-embedding-3-small",
            api_key=openai_api_key
        )
        
        # Generate embedding vector
        user_embedding_vector = await embeddings_model.aembed_query(data.content)
        
        user_embedding = Embedding(
            entity_type="message",
            entity_id=uuid.UUID(result["message_id"]),
            embedding=user_embedding_vector,
            embedding_model="text-embedding-3-small",
            content_text=data.content,
            content_length=len(data.content)
        )
        db.add(user_embedding)
        
        # ✅ SAVE ACTIONS AND REFLECTIONS
        from app.models.action import Action
        from app.models.reflection import Reflection
        
        actions_saved = 0
        reflections_saved = 0
        action_ids = []  # Track IDs for topic linking
        reflection_ids = []  # Track IDs for topic linking
        
        # Get classification
        classification = result.get("classification", {})
        message_type = classification.get("type")
        detected_topics = classification.get("topics", [])  # Extract topics
        confidence = classification.get("confidence", 0.8)
        
        print(f"\n[CLASSIFICATION] Message type: {message_type}")
        
        # ==========================================
        # ACTIONS: Save if type is "action"
        # ==========================================
        if message_type == "action":
            print("[ACTION SAVE] Creating action...")
            
            # Try reasoner actions first
            reasoner_actions = result.get("response", {}).get("actions", [])
            
            if reasoner_actions and len(reasoner_actions) > 0:
                print(f"  Using {len(reasoner_actions)} actions from reasoner")
                
                for action_data in reasoner_actions:
                    # Handle dict or Pydantic model
                    if isinstance(action_data, dict):
                        action_dict = action_data
                    elif hasattr(action_data, 'model_dump'):
                        action_dict = action_data.model_dump()
                    elif hasattr(action_data, 'dict'):
                        action_dict = action_data.dict()
                    else:
                        print(f"    ⚠️ Unknown action data type: {type(action_data)}")
                        continue
                    
                    # Parse due_at
                    due_at = None
                    if action_dict.get('due_at'):
                        try:
                            from dateutil import parser as date_parser
                            due_at = date_parser.parse(action_dict['due_at']) if isinstance(action_dict['due_at'], str) else action_dict['due_at']
                        except Exception as e:
                            print(f"    ⚠️ Could not parse due_at: {e}")
                    
                    action = Action(
                        user_id=uuid.UUID(user_id),
                        chat_id=uuid.UUID(chat_id),
                        message_id=uuid.UUID(result["message_id"]),
                        title=action_dict.get("title") or "Unnamed action",
                        description=action_dict.get("description"),
                        priority=action_dict.get("priority", "medium"),
                        source=action_dict.get("source", "ai"),
                        due_at=due_at
                    )
                    db.add(action)
                    await db.flush()  # Get ID before commit
                    action_ids.append(str(action.id))
                    actions_saved += 1
                    print(f"    ✅ Action: {action_dict.get('title')}")
            else:
                # Fallback: Create from classification
                print("  Reasoner didn't extract actions, using classification")
                
                action = Action(
                    user_id=uuid.UUID(user_id),
                    chat_id=uuid.UUID(chat_id),
                    message_id=uuid.UUID(result["message_id"]),
                    title=classification.get("title") or data.content[:100],
                    description=classification.get("summary") or data.content,
                    priority="medium",
                    source="ai",
                    due_at=None
                )
                db.add(action)
                await db.flush()  # Get ID before commit
                action_ids.append(str(action.id))
                actions_saved = 1
                print(f"    ✅ Action from classification: {classification.get('title')}")
        
        # ==========================================
        # REFLECTIONS: Save if type is "reflection"
        # ==========================================
        elif message_type == "reflection":
            print("[REFLECTION SAVE] Creating reflection...")
            
            reflection_title = classification.get("title") or data.content[:100]
            reflection_mode = classification.get("mode") or "note"
            
            # Validate mode
            if reflection_mode not in ["insight", "decision", "note", "open_question"]:
                reflection_mode = "note"
            
            reflection = Reflection(
                user_id=uuid.UUID(user_id),
                chat_id=uuid.UUID(chat_id),
                message_id=uuid.UUID(result["message_id"]),
                title=reflection_title,
                content=data.content,
                type=reflection_mode,
                confidence_score=classification.get("confidence", 0.8)
            )
            db.add(reflection)
            await db.flush()  # Get ID before commit
            reflection_ids.append(str(reflection.id))
            reflections_saved = 1
            print(f"    ✅ Reflection: {reflection_title} (type: {reflection_mode})")
        
        # ==========================================
        # CONVERSATION: Just chat, no saving
        # ==========================================
        else:
            print(f"[NO SAVE] Type '{message_type}' - no action/reflection needed")
        
        print(f"\n[SAVE SUMMARY] Actions: {actions_saved}, Reflections: {reflections_saved}\n")
        
        # 🔥🔥🔥 AUTO-CREATE TOPICS AND LINK 🔥🔥🔥
        total_topics_created = 0
        total_links_created = 0
        
        # Link actions to topics
        for action_id in action_ids:
            result_dict = await ChatService._auto_link_to_topics(
                db=db,
                user_id=user_id,
                item_id=action_id,
                item_type="action",
                detected_topics=detected_topics,
                confidence=confidence
            )
            total_topics_created += result_dict["topics_created"]
            total_links_created += result_dict["links_created"]
        
        # Link reflections to topics
        for reflection_id in reflection_ids:
            result_dict = await ChatService._auto_link_to_topics(
                db=db,
                user_id=user_id,
                item_id=reflection_id,
                item_type="reflection",
                detected_topics=detected_topics,
                confidence=confidence
            )
            total_topics_created += result_dict["topics_created"]
            total_links_created += result_dict["links_created"]
        
        # Also link the message itself to topics
        if detected_topics and len(detected_topics) > 0:
            result_dict = await ChatService._auto_link_to_topics(
                db=db,
                user_id=user_id,
                item_id=result["message_id"],
                item_type="message",
                detected_topics=detected_topics,
                confidence=confidence
            )
            total_topics_created += result_dict["topics_created"]
            total_links_created += result_dict["links_created"]
        
        # ✅ COMMIT ALL CHANGES TO DATABASE
        try:
            await db.commit()
            print(f"\n{'='*60}")
            print(f"[DATABASE] ✅ Committed successfully:")
            print(f"  - 2 messages (user + AI)")
            print(f"  - 1 embedding")
            print(f"  - {actions_saved} actions")
            print(f"  - {reflections_saved} reflections")
            print(f"  - {total_topics_created} topics created")  # 🔥 NEW
            print(f"  - {total_links_created} topic links")  # 🔥 NEW
            print(f"{'='*60}\n")
        except Exception as e:
            await db.rollback()
            print(f"[DATABASE] ❌ Commit failed: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to save to database: {str(e)}"
            )
        
        return ProcessMessageResponse(**result)
    
    @staticmethod
    async def get_chat_messages(
        db: AsyncSession,
        chat_id: str,
        user_id: str,
        skip: int = 0,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Get messages for a chat"""
        # Verify chat exists
        chat = await chat_crud.get(db, chat_id, user_id=user_id)
        
        if not chat:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Chat not found"
            )
        
        # Get messages
        messages = await message_crud.get_chat_messages(
            db=db,
            chat_id=chat_id,
            skip=skip,
            limit=limit
        )
        
        return [
            {
                "id": str(msg.id),
                "chat_id": str(msg.chat_id),
                "sender_type": msg.sender_type,
                "content": msg.content,
                "message_type": msg.message_type,
                "topics": msg.topics,
                "classification_confidence": msg.classification_confidence,
                "created_at": msg.created_at.isoformat(),
                "metadata": msg.metadata_json
            }
            for msg in messages
        ]
    
    @staticmethod
    async def search_messages(
        db: AsyncSession,
        user_id: str,
        query: str,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """Search messages by content"""
        messages = await message_crud.search_messages(
            db=db,
            user_id=user_id,
            query=query,
            limit=limit
        )
        
        return [
            {
                "id": str(msg.id),
                "chat_id": str(msg.chat_id),
                "sender_type": msg.sender_type,
                "content": msg.content,
                "message_type": msg.message_type,
                "topics": msg.topics,
                "created_at": msg.created_at.isoformat(),
                "metadata": msg.metadata_json
            }
            for msg in messages
        ]
    
    @staticmethod
    async def get_messages_by_type(
        db: AsyncSession,
        user_id: str,
        message_type: str,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Get messages by classification type"""
        messages = await message_crud.get_messages_by_type(
            db=db,
            user_id=user_id,
            message_type=message_type,
            limit=limit
        )
        
        return [
            {
                "id": str(msg.id),
                "chat_id": str(msg.chat_id),
                "sender_type": msg.sender_type,
                "content": msg.content,
                "message_type": msg.message_type,
                "topics": msg.topics,
                "created_at": msg.created_at.isoformat(),
                "metadata": msg.metadata_json
            }
            for msg in messages
        ]