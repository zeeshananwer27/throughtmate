"""
ThoughtMate Orchestrator - Main AI pipeline coordinator
✅ FIXED: Improved conversational continuity with context passing
"""
from typing import Dict, Any, Optional, List
import uuid
from datetime import datetime

from .message_classifier import MessageClassifier, ClassificationResult, MessageType
from .memory_system import ThoughtMateMemory, MemoryEntry
from .reasoner import ThoughtMateReasoner
from .persona_styler import PersonaStyler


class ThoughtMateOrchestrator:
    """
    Main orchestrator for ThoughtMate AI pipeline
    Coordinates: Classification -> Memory Retrieval -> Reasoning -> Styling

    ✅ FIXED: Now maintains proper conversation context across all pipeline stages
    """

    def __init__(
        self,
        database_url: str,
        user_id: str,
        persona: str = "coach",
        openai_api_key: Optional[str] = None
    ):
        """
        Initialize orchestrator

        Args:
            database_url: PostgreSQL connection string
            user_id: Current user ID
            persona: Persona to use (coach, challenger, strategist, mentor)
            openai_api_key: OpenAI API key
        """
        self.user_id = user_id
        self.persona_name = persona

        # Debug: Log what persona we received
        print(f"\n[ORCHESTRATOR] Initializing with persona (length: {len(persona)} chars)")
        print(f"[ORCHESTRATOR] Persona preview: {persona[:200]}...")

        # Initialize components
        self.classifier = MessageClassifier(openai_api_key)
        self.memory = ThoughtMateMemory(
            connection_string=database_url,
            collection_name=f"user_{user_id}_memories",
            openai_api_key=openai_api_key
        )
        self.reasoner = ThoughtMateReasoner(openai_api_key)
        self.styler = PersonaStyler(persona, openai_api_key)

        # Conversation history (in-memory for session) - increased to 20 turns
        self.conversation_history: List[Dict[str, str]] = []

        # Active topics tracker with more context
        self.active_topics: Dict[str, Dict[str, Any]] = {}

        # Conversation summary (updated periodically)
        self.conversation_summary: str = ""

        # Track the main theme of conversation
        self.conversation_theme: str = ""
    
    def process_message(
        self,
        user_message: str,
        chat_id: str
    ) -> Dict[str, Any]:
        """
        Process a user message through the full pipeline

        Args:
            user_message: User's message
            chat_id: Chat ID

        Returns:
            Complete response with metadata
        """
        # Generate message ID
        message_id = str(uuid.uuid4())

        print(f"\n{'='*60}")
        print(f"USER: {user_message}")
        print(f"Message ID: {message_id}")
        print(f"Conversation history size: {len(self.conversation_history)} messages")
        print(f"{'='*60}\n")

        # STEP 1: Classify message
        print("[1] Classifying message...")
        classification = self.classifier.classify(user_message)
        print(f"    Type: {classification.type.value}")
        print(f"    Topics: {', '.join(classification.topics)}")
        print(f"    Confidence: {classification.confidence:.2f}")

        # Update active topics tracker
        self._update_active_topics(classification)

        # STEP 2: Retrieve relevant context from memory (with chat awareness)
        print("\n[2] Retrieving relevant context from memory...")
        print(f"    Current chat ID: {chat_id}")

        # Use chat-aware retrieval to prioritize context from current conversation
        retrieved_docs = self.memory.retrieve_relevant_context(
            query=user_message,
            k=5,
            current_chat_id=chat_id,
            boost_current_chat=True
        )
        print(f"    Found {len(retrieved_docs)} relevant memories (prioritizing current chat)")

        # STEP 3: Generate response with full conversation context
        print("\n[3] Generating response with conversation context...")
        print(f"    Passing {len(self.conversation_history)} history messages to reasoner")

        response = self.reasoner.reason(
            user_message=user_message,
            retrieved_context=retrieved_docs,
            conversation_history=self.conversation_history,
            classification=classification
        )

        # STEP 4: Apply persona styling WITH conversation context
        print("\n[4] Applying persona styling with context...")

        # Generate conversation context for styling
        conversation_context = self._generate_styling_context()

        styled_response = self.styler.style_response(
            response=response,
            conversation_context=conversation_context,
            user_message=user_message
        )

        # STEP 5: Store in memory with chat_id for session tracking
        print("\n[5] Storing in memory...")
        self.memory.add_conversation_turn(
            user_message=user_message,
            ai_response=styled_response["answer"],
            classification=classification,
            message_id=message_id,
            chat_id=chat_id  # Track which chat this belongs to
        )

        # STEP 6: Link to topics (if reflection)
        if classification.type == MessageType.REFLECTION:
            linked_topics = self._link_to_topics(
                classification=classification,
                entity_id=message_id,
                entity_type="message"
            )
            print(f"    ✓ Reflection linked to {len(linked_topics)} topics")

        # STEP 7: Update conversation history
        self.conversation_history.append({
            "role": "user",
            "content": user_message,
            "message_id": message_id,
            "timestamp": datetime.now().isoformat()
        })
        self.conversation_history.append({
            "role": "assistant",
            "content": styled_response["answer"],
            "timestamp": datetime.now().isoformat()
        })

        # Keep last 20 turns (10 full exchanges)
        if len(self.conversation_history) > 20:
            self.conversation_history = self.conversation_history[-20:]

        # Update conversation summary periodically (every 6 messages)
        if len(self.conversation_history) % 6 == 0:
            self._update_conversation_summary()

        print(f"\n{'='*60}")
        print(f"THOUGHTMATE: {styled_response['answer'][:200]}...")
        print(f"History now has {len(self.conversation_history)} messages")
        print(f"{'='*60}\n")

        # Return complete result
        return {
            "message_id": message_id,
            "classification": classification.to_dict(),
            "response": styled_response,
            "retrieved_context_count": len(retrieved_docs),
            "metadata": styled_response.get("metadata", {}),
            "chat_id": chat_id,
            "timestamp": datetime.now().isoformat(),
            "conversation_context": {
                "history_size": len(self.conversation_history),
                "active_topics": list(self.active_topics.keys())[:5]
            }
        }

    def _generate_styling_context(self) -> str:
        """Generate context summary for persona styling"""
        if not self.conversation_history:
            return "This is the beginning of the conversation."

        # Get recent user messages for context
        user_messages = [h["content"] for h in self.conversation_history if h.get("role") == "user"]

        if not user_messages:
            return "Conversation in progress."

        context_parts = []

        # Mention conversation length
        context_parts.append(f"This conversation has {len(self.conversation_history)} messages so far.")

        # Mention first topic if available
        if user_messages:
            first_msg = user_messages[0][:100]
            context_parts.append(f"Started discussing: \"{first_msg}...\"")

        # Mention active topics
        if self.active_topics:
            topics = list(self.active_topics.keys())[:3]
            context_parts.append(f"Key topics: {', '.join(topics)}")

        return " ".join(context_parts)

    def _update_active_topics(self, classification: ClassificationResult):
        """Update active topics from classification"""
        for topic in classification.topics:
            if topic in self.active_topics:
                self.active_topics[topic]["count"] = self.active_topics[topic].get("count", 0) + 1
                self.active_topics[topic]["last_mentioned"] = datetime.now().isoformat()
            else:
                self.active_topics[topic] = {
                    "first_mentioned": datetime.now().isoformat(),
                    "last_mentioned": datetime.now().isoformat(),
                    "count": 1
                }

    def _update_conversation_summary(self):
        """Update the rolling conversation summary"""
        if len(self.conversation_history) < 4:
            return

        user_messages = [h["content"] for h in self.conversation_history if h.get("role") == "user"]

        if user_messages:
            # Simple summary based on first and recent messages
            first = user_messages[0][:80] if user_messages else ""
            recent = user_messages[-1][:80] if user_messages else ""

            self.conversation_summary = f"Started with: \"{first}...\". Most recently discussing: \"{recent}...\""
    
    def _link_to_topics(
        self,
        classification: ClassificationResult,
        entity_id: str,
        entity_type: str
    ) -> List[str]:
        """
        Link content to topics (placeholder for database integration)
        
        Args:
            classification: Classification result
            entity_id: Entity ID
            entity_type: Entity type
            
        Returns:
            List of topic IDs
        """
        linked_topics = []
        for topic_name in classification.topics:
            topic_id = self._find_or_create_topic(topic_name)
            linked_topics.append(topic_id)
        return linked_topics
    
    def _find_or_create_topic(self, topic_name: str) -> str:
        """
        Find or create topic (placeholder)
        
        Args:
            topic_name: Topic name
            
        Returns:
            Topic ID
        """
        if topic_name in self.active_topics:
            return self.active_topics[topic_name]
        
        # Create new topic
        topic_id = str(uuid.uuid4())
        self.active_topics[topic_name] = topic_id
        return topic_id
    
    def get_conversation_history(self) -> List[Dict[str, str]]:
        """Get current conversation history"""
        return self.conversation_history
    
    def clear_conversation_history(self):
        """Clear conversation history"""
        self.conversation_history = []


