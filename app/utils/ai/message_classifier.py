"""
Message Classifier - Classifies messages into types using GPT-4o-mini
"""
from dataclasses import dataclass
from enum import Enum
from typing import List, Optional
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from pydantic import BaseModel, Field
import os


class MessageType(str, Enum):
    """Message classification types"""
    REFLECTION = "reflection"
    ACTION = "action"
    CONVERSATION = "conversation"


class ReflectionMode(str, Enum):
    """Reflection sub-types"""
    INSIGHT = "insight"
    DECISION = "decision"
    NOTE = "note"
    OPEN_QUESTION = "open_question"


class ClassificationOutput(BaseModel):
    """Pydantic model for structured output"""
    type: str = Field(description="Message type: reflection, action, or conversation")
    topics: List[str] = Field(description="List of relevant topics (2-5 keywords)")
    confidence: float = Field(description="Confidence score between 0 and 1")
    title: Optional[str] = Field(None, description="Brief title if reflection or action")
    mode: Optional[str] = Field(None, description="Reflection mode if type is reflection")
    intent: Optional[str] = Field(None, description="User's primary intent")
    summary: Optional[str] = Field(None, description="Brief summary of the message")


@dataclass
class ClassificationResult:
    """Classification result with metadata"""
    type: MessageType
    topics: List[str]
    confidence: float
    title: Optional[str] = None
    mode: Optional[ReflectionMode] = None
    intent: Optional[str] = None
    summary: Optional[str] = None
    
    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return {
            "type": self.type.value,
            "topics": self.topics,
            "confidence": self.confidence,
            "title": self.title,
            "mode": self.mode.value if self.mode else None,
            "intent": self.intent,
            "summary": self.summary
        }
    
    def to_metadata(self) -> dict:
        """Convert to standardized metadata format"""
        return {
            "intent": self.intent or self.type.value,
            "detected_topics": self.topics,
            "confidence": self.confidence,
            "classification_version": "v1",
            "mode": self.mode.value if self.mode else None,
            "summary": self.summary,
            "title": self.title
        }


class MessageClassifier:
    """
    Classifies user messages into types using GPT-4o-mini
    """
    
    def __init__(self, openai_api_key: Optional[str] = None):
        """Initialize classifier with LLM"""
        api_key = openai_api_key or os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OpenAI API key is required")
        
        self.llm = ChatOpenAI(
            model="gpt-4o-mini",
            temperature=0.3,
            api_key=api_key
        )
        
        # Setup output parser
        self.parser = PydanticOutputParser(pydantic_object=ClassificationOutput)
        
        # Create prompt template
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a message classifier for ThoughtMate, an AI thought partner.

Your job is to classify each user message into ONE of these types:
1. **reflection**: User is capturing a thought, insight, decision, or note for future reference
   - Indicators: "Note to self", "I realize", "I've decided", "I think", "My insight is"
   - Modes: insight, decision, note, open_question

2. **action**: User is requesting or proposing a task, reminder, or next step
   - Indicators: "Remind me", "I need to", "Let's schedule", "Add a task", "Next step"

3. **conversation**: General dialogue, questions, exploration, or seeking advice
   - Default category for everything else

Extract:
- type (reflection|action|conversation)
- topics (list of 1-3 key themes)
- confidence (0.0-1.0)
- title (short, <60 chars, only for reflections/actions)
- mode (only for reflections: insight|decision|note|open_question)

{format_instructions}"""),
            ("user", "{message}")
        ])
        
        # Create chain
        self.chain = self.prompt | self.llm | self.parser
    
    def classify(self, message: str) -> ClassificationResult:
        """
        Classify a message
        
        Args:
            message: User message to classify
            
        Returns:
            ClassificationResult with type, topics, confidence, etc.
        """
        try:
            # Invoke chain
            result = self.chain.invoke({
                "message": message,
                "format_instructions": self.parser.get_format_instructions()
            })
            
            # Convert to ClassificationResult
            return ClassificationResult(
                type=MessageType(result.type),
                topics=result.topics,
                confidence=result.confidence,
                title=result.title,
                mode=ReflectionMode(result.mode) if result.mode else None,
                intent=result.intent,
                summary=result.summary
            )
            
        except Exception as e:
            # Fallback to conversation if classification fails
            return ClassificationResult(
                type=MessageType.CONVERSATION,
                topics=["general"],
                confidence=0.5,
                intent="conversation",
                summary=message[:100]
            )
