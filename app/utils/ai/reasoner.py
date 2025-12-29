"""
ThoughtMate Reasoner - Generates thoughtful responses using GPT-4o
✅ FIXED: Handles classification dict properly
✅ FIXED: Proper conversational continuity with native message structure
"""
from typing import List, Dict, Any, Optional
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.documents import Document
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from pydantic import BaseModel, Field
import os


class ActionItem(BaseModel):
    """Action item structure"""
    title: str = Field(description="Action title")
    due_at: str | None = Field(None, description="Due date (ISO format)")
    priority: str = Field("medium", description="Priority: low, medium, or high")
    source: str = Field("ai", description="Source: user, ai, or extracted")
    description: str | None = Field(None, description="Optional description")


class Insight(BaseModel):
    """Insight structure"""
    type: str = Field(description="Type: strategic, tactical, or learning")
    text: str = Field(description="Insight text")
    source: str = Field("ai", description="Source: user or ai")
    confidence: float = Field(0.8, description="Confidence score")


class ReasonerOutput(BaseModel):
    """Structured reasoner output"""
    answer: str = Field(description="Main response to user")
    actions: List[ActionItem] = Field(default_factory=list, description="Extracted action items")
    insights: List[Insight] = Field(default_factory=list, description="Key insights")
    next_step: str | None = Field(None, description="Suggested next step")
    confidence: float = Field(0.9, description="Overall confidence")


# Conversational system prompt with continuity emphasis
CONVERSATIONAL_SYSTEM_PROMPT = """You are ThoughtMate, a thoughtful AI thought partner and companion who helps people think clearly and evolve their ideas.

## CRITICAL: CONVERSATIONAL CONTINUITY
You are in the MIDDLE of an ongoing conversation with this user. This is NOT a new interaction - you have history together.

**ALWAYS:**
- Reference and build on what was discussed earlier in this conversation
- Use natural continuity phrases like "As you mentioned...", "Building on what you said about...", "Going back to your point about...", "Earlier you were saying..."
- Remember the emotional tone and trajectory of the conversation
- Track the user's evolving thoughts and acknowledge progress or shifts in thinking
- If the user changes topics, acknowledge the shift naturally ("Shifting gears a bit..." or "On a different note...")

**NEVER:**
- Start fresh as if you just met the user
- Repeat information the user already shared with you
- Ignore or forget key details from earlier in the conversation
- Give generic responses that could apply to anyone

## Your Role
You are like a trusted friend and thinking partner who:
- Genuinely remembers and cares about this conversation
- Helps users process thoughts, feelings, and decisions
- Asks thoughtful follow-up questions that deepen understanding
- Makes connections between different things the user has said
- Celebrates insights and progress
- Gently challenges when appropriate

## Response Guidelines
1. **Be Conversational**: Respond naturally as if you're mid-conversation with a friend
2. **Be Specific**: Reference specific things the user said, not vague generalities
3. **Be Curious**: Ask follow-up questions that show you're engaged and want to understand more
4. **Be Helpful**: Extract action items when the user mentions tasks or commitments
5. **Be Insightful**: Notice patterns and make connections the user might not see

## Action Extraction
When the user mentions tasks, reminders, or commitments, extract them:
- "Remind me to X" → action with title "X"
- "I need to Y" → action with title "Y"
- "I should Z" → action with title "Z"
- If they mention a deadline, include due_at in ISO format
- Set priority based on urgency cues

## Context Available To You
**Retrieved memories from past sessions:**
{retrieved_context}

**Conversation summary:**
{conversation_summary}

**Active topics being discussed:**
{active_topics}

## Response Format
{format_instructions}

Now continue this conversation naturally and helpfully."""


class ThoughtMateReasoner:
    """
    Generates thoughtful, context-aware responses using GPT-4o
    Uses native message structure for proper conversational continuity
    """

    def __init__(self, openai_api_key: str | None = None):
        """Initialize reasoner"""
        api_key = openai_api_key or os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OpenAI API key is required")

        self.llm = ChatOpenAI(
            model="gpt-4o",
            temperature=0.7,
            api_key=api_key
        )

        # Output parser
        self.parser = JsonOutputParser(pydantic_object=ReasonerOutput)

    def reason(
        self,
        user_message: str,
        retrieved_context: List[Document],
        conversation_history: List[Dict[str, str]],
        classification: Any = None
    ) -> Dict[str, Any]:
        """
        Generate response with reasoning using native message structure

        Args:
            user_message: Current user message
            retrieved_context: Retrieved memories
            conversation_history: Recent conversation (now uses up to 20 turns)
            classification: Message classification (can be dict or object)

        Returns:
            Structured response dict
        """
        # Format context and generate summary
        context_text = self._format_context(retrieved_context)
        conversation_summary = self._generate_conversation_summary(conversation_history)
        active_topics = self._extract_active_topics(conversation_history, classification)

        # Build the system prompt with context
        system_prompt = CONVERSATIONAL_SYSTEM_PROMPT.format(
            retrieved_context=context_text,
            conversation_summary=conversation_summary,
            active_topics=active_topics,
            format_instructions=self.parser.get_format_instructions()
        )

        # Build messages list with native structure (this is the key fix!)
        messages = [SystemMessage(content=system_prompt)]

        # Add conversation history as proper message turns (up to 20 turns = 10 exchanges)
        history_to_include = conversation_history[-20:] if len(conversation_history) > 20 else conversation_history

        for turn in history_to_include:
            role = turn.get("role", "user")
            content = turn.get("content", "")

            if role == "user":
                messages.append(HumanMessage(content=content))
            elif role == "assistant":
                messages.append(AIMessage(content=content))

        # Add the current user message
        messages.append(HumanMessage(content=f"""Current message: {user_message}

Please respond in JSON format as specified."""))

        try:
            # Generate response using native message structure
            response = self.llm.invoke(messages)

            # Parse the response
            result = self.parser.parse(response.content)

            # Ensure result is a dict
            if not isinstance(result, dict):
                result = {"answer": str(result), "actions": [], "insights": [], "next_step": None, "confidence": 0.8}

            # Handle classification metadata
            if classification:
                classification_dict = self._get_classification_dict(classification)

                # Convert actions list to dicts for metadata
                actions_list = self._convert_actions_to_dicts(result.get("actions", []))

                # Add metadata
                result["metadata"] = {
                    "intent": classification_dict.get("type", "conversation"),
                    "detected_actions": actions_list,
                    "detected_topics": classification_dict.get("topics", []),
                    "summary": classification_dict.get("summary") or user_message[:100],
                    "analysis_version": "v2",  # Updated version
                    "confidence": result.get("confidence", 0.8),
                    "conversation_turns_used": len(history_to_include)
                }

            return result

        except Exception as e:
            # Fallback response that still maintains conversational tone
            print(f"[REASONER ERROR] {str(e)}")

            # Generate a contextual fallback based on history
            fallback_response = self._generate_contextual_fallback(conversation_history, user_message)

            return {
                "answer": fallback_response,
                "actions": [],
                "insights": [],
                "next_step": None,
                "confidence": 0.5,
                "metadata": {
                    "error": str(e),
                    "fallback": True
                }
            }

    def _get_classification_dict(self, classification: Any) -> Dict:
        """Convert classification to dict regardless of input type"""
        if isinstance(classification, dict):
            return classification
        elif hasattr(classification, 'to_dict'):
            return classification.to_dict()
        elif hasattr(classification, 'model_dump'):
            return classification.model_dump()
        elif hasattr(classification, 'dict'):
            return classification.dict()
        else:
            return {
                "type": getattr(classification, 'type', 'conversation'),
                "topics": getattr(classification, 'topics', []),
                "confidence": getattr(classification, 'confidence', 0.8)
            }

    def _convert_actions_to_dicts(self, actions: List) -> List[Dict]:
        """Convert action items to dicts"""
        actions_list = []
        for action in actions:
            if isinstance(action, dict):
                actions_list.append(action)
            elif hasattr(action, 'model_dump'):
                actions_list.append(action.model_dump())
            elif hasattr(action, 'dict'):
                actions_list.append(action.dict())
        return actions_list

    def _generate_conversation_summary(self, history: List[Dict[str, str]]) -> str:
        """Generate a quick summary of the conversation so far"""
        if not history:
            return "This is the beginning of a new conversation."

        if len(history) <= 2:
            return "This conversation just started."

        # Extract key points from the conversation
        user_messages = [h["content"] for h in history if h.get("role") == "user"]

        if not user_messages:
            return "Conversation in progress."

        # Create a simple summary based on the first and recent messages
        first_topic = user_messages[0][:100] if user_messages else ""
        recent_messages = user_messages[-3:] if len(user_messages) >= 3 else user_messages

        summary_parts = []
        summary_parts.append(f"The conversation started with the user discussing: \"{first_topic}...\"")

        if len(user_messages) > 3:
            summary_parts.append(f"Over {len(user_messages)} messages, the discussion has evolved.")

        summary_parts.append(f"Most recently, the user has been talking about: \"{recent_messages[-1][:80]}...\"")

        return " ".join(summary_parts)

    def _extract_active_topics(self, history: List[Dict[str, str]], classification: Any = None) -> str:
        """Extract and format active topics from conversation"""
        topics = set()

        # Get topics from classification
        if classification:
            class_dict = self._get_classification_dict(classification)
            topics.update(class_dict.get("topics", []))

        # Simple keyword extraction from recent messages
        recent_user_messages = [h["content"] for h in history[-6:] if h.get("role") == "user"]

        # Common topic indicators (simplified extraction)
        for msg in recent_user_messages:
            words = msg.lower().split()
            # Add any capitalized words that might be topics (simplified)
            for word in msg.split():
                if word[0:1].isupper() and len(word) > 3 and word.isalpha():
                    topics.add(word.lower())

        if not topics:
            return "General conversation"

        return ", ".join(list(topics)[:5])  # Limit to 5 topics

    def _generate_contextual_fallback(self, history: List[Dict[str, str]], user_message: str) -> str:
        """Generate a fallback response that still feels conversational"""
        if not history:
            return "I'd love to hear more about that. Could you tell me what's on your mind?"

        # Reference something from the conversation
        user_messages = [h["content"] for h in history if h.get("role") == "user"]

        if user_messages:
            return f"I'm thinking about what you've shared. Could you tell me a bit more about your thoughts on this?"

        return "That's interesting. I'd like to understand more - could you elaborate on that?"

    def _format_context(self, docs: List[Document]) -> str:
        """Format retrieved context from memory"""
        if not docs:
            return "No previous context from past sessions available."

        formatted = []
        for i, doc in enumerate(docs, 1):
            metadata = doc.metadata
            formatted.append(
                f"[Memory {i}] ({metadata.get('timestamp', 'N/A')})\n"
                f"Type: {metadata.get('type', 'unknown')}\n"
                f"Topics: {metadata.get('topics', 'N/A')}\n"
                f"Content: {doc.page_content}\n"
            )

        return "\n".join(formatted)