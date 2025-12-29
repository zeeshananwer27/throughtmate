# ThoughtMate Core Implementation
## RAG-based Conversational Thought Partner with Memory

# This notebook implements the core backend logic for ThoughtMate:
# - **Classifier**: Categorizes messages (reflection/action/conversation)
# - **RAG Memory**: Semantic retrieval from pgvector
# - **Reasoner**: LLM-powered structured response generation
# - **Persona Styling**: Tone adjustment based on persona

# ### Architecture Flow:
# ```
# User Input → Classifier → RAG Retrieval → Reasoner → Persona Styler → Output
#               ↓                                        ↓
#          Auto-save to                           Structured JSON
#          Memory Store                           (answer, actions, insights)
# ```
## 1. Installation & Setup
# Install required packages
# !pip install langchain langchain-openai langchain-postgres psycopg2-binary pgvector python-dotenv
import os
import json
from datetime import datetime
from typing import List, Dict, Any, Optional, Literal
from dataclasses import dataclass, asdict
from enum import Enum

from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_postgres import PGVector
from langchain.schema import Document

# For environment variables
from dotenv import load_dotenv

load_dotenv()

# Set your OpenAI API key
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# PostgreSQL connection string for pgvector
# Format: postgresql://username:password@localhost:5432/thoughtmate
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:password@localhost:5433/thought_mate")

## 2. Data Models

# Define the core data structures for ThoughtMate
class MessageType(str, Enum):
    """Types of messages that can be classified"""
    REFLECTION = "reflection"
    ACTION = "action"
    CONVERSATION = "conversation"

class ReflectionMode(str, Enum):
    """Sub-types for reflections"""
    INSIGHT = "insight"
    DECISION = "decision"
    NOTE = "note"
    OPEN_QUESTION = "open_question"

@dataclass
class ClassificationResult:
    """Result from the classifier"""
    type: MessageType
    topics: List[str]
    confidence: float
    title: Optional[str] = None
    mode: Optional[ReflectionMode] = None
    
    def to_dict(self):
        result = asdict(self)
        result['type'] = self.type.value
        if self.mode:
            result['mode'] = self.mode.value
        return result

@dataclass
class ActionItem:
    """Extracted action item"""
    title: str
    due_at: Optional[str] = None
    
    def to_dict(self):
        return asdict(self)

@dataclass
class Insight:
    """Extracted insight"""
    type: str  # strategic, tactical, learning, etc.
    text: str
    
    def to_dict(self):
        return asdict(self)

@dataclass
class MemoryEntry:
    """Entry stored in the vector database"""
    content: str
    type: MessageType
    topics: List[str]
    timestamp: str
    metadata: Dict[str, Any]
    
    def to_document(self) -> Document:
        """Convert to LangChain Document for storage"""
        return Document(
            page_content=self.content,
            metadata={
                "type": self.type.value,
                "topics": ",".join(self.topics),
                "timestamp": self.timestamp,
                **self.metadata
            }
        )
## 3. Classifier Component

# Classifies incoming messages and extracts metadata
class MessageClassifier:
    """Classifies user messages into types and extracts metadata"""
    
    def __init__(self, llm: ChatOpenAI):
        self.llm = llm
        self.parser = JsonOutputParser()
        
        # Classification prompt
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

Return ONLY valid JSON matching this schema:
{{
  "type": "reflection|action|conversation",
  "topics": ["topic1", "topic2"],
  "confidence": 0.85,
  "title": "Short title" (optional),
  "mode": "insight|decision|note|open_question" (optional, only for reflections)
}}"""),
            ("user", "{message}")
        ])
        
        self.chain = self.prompt | self.llm | self.parser
    
    def classify(self, message: str) -> ClassificationResult:
        """Classify a user message"""
        result = self.chain.invoke({"message": message})
        
        return ClassificationResult(
            type=MessageType(result["type"]),
            topics=result.get("topics", []),
            confidence=result.get("confidence", 0.8),
            title=result.get("title"),
            mode=ReflectionMode(result["mode"]) if result.get("mode") else None
        )

# Test the classifier
print("\n=== Testing Classifier ===")
classifier = MessageClassifier(ChatOpenAI(model="gpt-4o-mini", temperature=0, api_key=os.getenv("OPENAI_API_KEY")))

test_messages = [
    "I can't decide whether to take the family to Hawaii or Paris.",
    "Note to self: Paris might be better when the kids are older.",
    "Remind me in six months to revisit this decision."
]

for msg in test_messages:
    result = classifier.classify(msg)
    print(f"\nMessage: {msg}")
    print(f"Classification: {json.dumps(result.to_dict(), indent=2)}")
## 4. Memory Store (pgvector)

# Vector database for semantic retrieval
class ThoughtMateMemory:
    """RAG memory system using pgvector"""
    
    def __init__(self, connection_string: str, collection_name: str = "thoughtmate_memory"):
        self.embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
        
        # Initialize PGVector store
        self.vector_store = PGVector(
            embeddings=self.embeddings,
            collection_name=collection_name,
            connection=connection_string,
            use_jsonb=True,
        )
    
    def add_memory(self, entry: MemoryEntry) -> str:
        """Store a memory entry"""
        doc = entry.to_document()
        ids = self.vector_store.add_documents([doc])
        return ids[0]
    
    def add_conversation_turn(self, user_message: str, ai_response: str, 
                            classification: ClassificationResult):
        """Add a conversation turn to memory"""
        # Store the user message with classification
        entry = MemoryEntry(
            content=user_message,
            type=classification.type,
            topics=classification.topics,
            timestamp=datetime.now().isoformat(),
            metadata={
                "role": "user",
                "title": classification.title,
                "mode": classification.mode.value if classification.mode else None,
                "confidence": classification.confidence
            }
        )
        self.add_memory(entry)
        
        # Also store AI response for context
        ai_entry = MemoryEntry(
            content=ai_response,
            type=MessageType.CONVERSATION,
            topics=classification.topics,
            timestamp=datetime.now().isoformat(),
            metadata={
                "role": "assistant",
            }
        )
        self.add_memory(ai_entry)
    
    def retrieve_relevant_context(self, query: str, k: int = 5, 
                                 filter_type: Optional[MessageType] = None) -> List[Document]:
        """Retrieve relevant memories for a query"""
        filter_dict = None
        if filter_type:
            filter_dict = {"type": filter_type.value}
        
        results = self.vector_store.similarity_search(
            query,
            k=k,
            filter=filter_dict
        )
        return results
    
    def get_recent_conversations(self, k: int = 10) -> List[Document]:
        """Get recent conversation history"""
        # This is a simplified version - in production, you'd query by timestamp
        return self.vector_store.similarity_search("", k=k)

# Initialize memory (make sure PostgreSQL with pgvector is running)
print("\n=== Initializing Memory Store ===")
try:
    memory = ThoughtMateMemory(DATABASE_URL)
    print("✓ Memory store connected successfully")
except Exception as e:
    print(f"✗ Error connecting to database: {e}")
    print("\nMake sure PostgreSQL with pgvector extension is running.")
    print("Quick setup:")
    print("  docker run -d -p 5432:5432 -e POSTGRES_PASSWORD=postgres pgvector/pgvector:pg16")
    print("  Then create database: CREATE DATABASE thoughtmate;")
## 5. Reasoner Component

# Core LLM reasoning with structured output
class ThoughtMateReasoner:
    """Core reasoning engine with structured outputs"""
    
    def __init__(self, llm: ChatOpenAI):
        self.llm = llm
        self.parser = JsonOutputParser()
        
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", """You are ThoughtMate, an intelligent thought partner that helps people evolve ideas into action.

Your role:
- Help users think through decisions, ideas, and challenges
- Surface relevant past context from their reflections and conversations
- Extract actionable next steps naturally from the conversation
- Be conversational, supportive, and insightful

# Context from Memory
{retrieved_context}

# Recent Conversation
{conversation_history}

# Response Format
Return ONLY valid JSON with this structure:
{{
  "answer": "Your conversational response (2-4 sentences, natural and engaging)",
  "actions": [
    {{"title": "Actionable task extracted from conversation", "due_at": null}}
  ],
  "insights": [
    {{"type": "strategic|tactical|learning", "text": "Key insight or pattern noticed"}}
  ],
  "next_step": "reply|action_required|reflection_stored",
  "confidence": 0.9
}}

Guidelines:
- Keep answers concise and conversational
- Reference past context when relevant ("Based on your earlier thought about...")
- Only include actions if they naturally emerge from the conversation
- Insights should be genuinely valuable patterns or connections
- Be warm, practical, and coach-like in tone"""),
            ("user", "{user_message}")
        ])
        
        self.chain = self.prompt | self.llm | self.parser
    
    def reason(
        self,
        user_message: str,
        retrieved_context: List[Document],
        conversation_history: List[Dict[str, str]]
    ) -> Dict[str, Any]:
        """Generate structured response with reasoning"""
        
        # Format retrieved context
        context_text = "\n\n".join([
            f"[{doc.metadata.get('type', 'conversation')}] {doc.page_content}"
            for doc in retrieved_context
        ]) if retrieved_context else "No previous context found."
        
        # Format conversation history
        history_text = "\n".join([
            f"{msg['role']}: {msg['content']}"
            for msg in conversation_history[-6:]  # Last 3 turns
        ]) if conversation_history else "(Start of conversation)"
        
        result = self.chain.invoke({
            "user_message": user_message,
            "retrieved_context": context_text,
            "conversation_history": history_text
        })
        
        return result

# Test the reasoner
print("\n=== Testing Reasoner ===")
reasoner = ThoughtMateReasoner(ChatOpenAI(model="gpt-4o", temperature=0.7,api_key=os.getenv("OPENAI_API_KEY")))

test_response = reasoner.reason(
    user_message="I can't decide whether to take the family to Hawaii or Paris.",
    retrieved_context=[],
    conversation_history=[]
)

print(json.dumps(test_response, indent=2))
## 6. Persona Styler

# Adjusts tone and style based on persona
class PersonaStyler:
    """Applies persona-specific styling to responses"""
    
    PERSONAS = {
        "coach": {
            "description": "Warm, supportive, and practical. Encourages growth while keeping things grounded.",
            "tone": "warm, practical, encouraging",
            "style": "Use 'you' and 'your', ask gentle questions, celebrate progress"
        },
        "strategist": {
            "description": "Analytical, direct, and focused on outcomes. Challenges assumptions.",
            "tone": "analytical, direct, outcome-focused",
            "style": "Use data-driven language, challenge assumptions, focus on impact"
        },
        "mentor": {
            "description": "Wise, patient, and reflective. Draws from experience and patterns.",
            "tone": "wise, patient, reflective",
            "style": "Share perspectives, draw patterns, use 'consider', 'might', 'often'"
        },
        "challenger": {
            "description": "Direct, provocative, and pushes thinking. Not afraid to disagree.",
            "tone": "direct, provocative, challenging",
            "style": "Question assumptions, push boundaries, be bold, use 'but what if'"
        }
    }
    
    def __init__(self, llm: ChatOpenAI, persona: str = "coach"):
        self.llm = llm
        self.persona = persona
        self.parser = JsonOutputParser()
        
        persona_info = self.PERSONAS.get(persona, self.PERSONAS["coach"])
        
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", f"""You are a persona styler for ThoughtMate.

Current Persona: {persona}
Description: {persona_info['description']}
Tone: {persona_info['tone']}
Style: {persona_info['style']}

Your job: Restyle the answer to match this persona while keeping the core content and structure intact.

Input JSON:
{{{{
  "answer": "...",
  "actions": [...],
  "insights": [...],
  "next_step": "...",
  "confidence": 0.9
}}}}

Return the SAME JSON structure with answer restyled to match the persona.
Keep actions and insights unchanged unless the persona would phrase them differently."""),
            ("user", "{response_json}")
        ])
        
        self.chain = self.prompt | self.llm | self.parser
    
    def style_response(self, response: Dict[str, Any]) -> Dict[str, Any]:
        """Apply persona styling to a response"""
        styled = self.chain.invoke({
            "response_json": json.dumps(response)
        })
        return styled

# Test persona styling
print("\n=== Testing Persona Styling ===")

base_response = {
    "answer": "Both Hawaii and Paris are great options. Consider your priorities: relaxation vs. cultural experiences. What matters most to your family right now?",
    "actions": [],
    "insights": [],
    "next_step": "reply",
    "confidence": 0.85
}

for persona_name in ["coach", "challenger"]:
    styler = PersonaStyler(ChatOpenAI(model="gpt-4o-mini", temperature=0.8, api_key=os.getenv("OPENAI_API_KEY")), persona=persona_name)
    styled = styler.style_response(base_response)
    print(f"\n{persona_name.upper()} persona:")
    print(styled["answer"])
base_response
## 7. Complete ThoughtMate Pipeline

# Putting it all together
class ThoughtMate:
    """Complete ThoughtMate conversation pipeline"""
    
    def __init__(
        self,
        database_url: str,
        persona: str = "coach",
        openai_api_key: Optional[str] =os.getenv("OPENAI_API_KEY")
    ):
        if openai_api_key:
            os.environ["OPENAI_API_KEY"] = os.getenv("OPENAI_API_KEY")
        
        # Initialize components
        self.classifier = MessageClassifier(
            ChatOpenAI(model="gpt-4o-mini", temperature=0,api_key=os.getenv("OPENAI_API_KEY"))
        )
        
        self.memory = ThoughtMateMemory(database_url)
        
        self.reasoner = ThoughtMateReasoner(
            ChatOpenAI(model="gpt-4o", temperature=0.7,api_key=os.getenv("OPENAI_API_KEY"))
        )
        
        self.styler = PersonaStyler(
            ChatOpenAI(model="gpt-4o-mini", temperature=0.8,api_key=os.getenv("OPENAI_API_KEY")),
            persona=persona
        )
        
        # Conversation history (in-memory for this session)
        self.conversation_history: List[Dict[str, str]] = []
    
    def process_message(self, user_message: str) -> Dict[str, Any]:
        """Process a user message through the complete pipeline"""
        
        print(f"\n{'='*60}")
        print(f"USER: {user_message}")
        print(f"{'='*60}")
        
        # Step 1: Classify the message
        print("\n[1] Classifying message...")
        classification = self.classifier.classify(user_message)
        print(f"    Type: {classification.type.value}")
        print(f"    Topics: {', '.join(classification.topics)}")
        print(f"    Confidence: {classification.confidence:.2f}")
        if classification.title:
            print(f"    Title: {classification.title}")
        
        # Step 2: Retrieve relevant context from memory
        print("\n[2] Retrieving relevant context from memory...")
        retrieved_docs = self.memory.retrieve_relevant_context(
            user_message,
            k=5
        )
        print(f"    Found {len(retrieved_docs)} relevant memories")
        
        # Step 3: Generate response with reasoning
        print("\n[3] Generating response...")
        response = self.reasoner.reason(
            user_message=user_message,
            retrieved_context=retrieved_docs,
            conversation_history=self.conversation_history
        )
        
        # Step 4: Apply persona styling
        print("\n[4] Applying persona styling...")
        styled_response = self.styler.style_response(response)
        
        # Step 5: Store in memory
        print("\n[5] Storing in memory...")
        
        # Auto-save reflections
        if classification.type == MessageType.REFLECTION:
            print("    ✓ Reflection auto-saved to Library")
        
        # Store conversation turn
        self.memory.add_conversation_turn(
            user_message=user_message,
            ai_response=styled_response["answer"],
            classification=classification
        )
        
        # Update conversation history
        self.conversation_history.append({
            "role": "user",
            "content": user_message
        })
        self.conversation_history.append({
            "role": "assistant",
            "content": styled_response["answer"]
        })
        
        # Print response
        print(f"\n{'='*60}")
        print(f"THOUGHTMATE: {styled_response['answer']}")
        print(f"{'='*60}")
        
        # Print actions if any
        if styled_response.get("actions"):
            print("\n📋 Actions extracted:")
            for action in styled_response["actions"]:
                print(f"   • {action['title']}")
        
        # Print insights if any
        if styled_response.get("insights"):
            print("\n💡 Insights:")
            for insight in styled_response["insights"]:
                print(f"   • [{insight['type']}] {insight['text']}")
        
        return {
            "classification": classification.to_dict(),
            "response": styled_response,
            "retrieved_context_count": len(retrieved_docs)
        }
    
    def change_persona(self, persona: str):
        """Change the conversation persona"""
        if persona in PersonaStyler.PERSONAS:
            self.styler = PersonaStyler(
                ChatOpenAI(model="gpt-4o-mini", temperature=0.8),
                persona=persona
            )
            print(f"\n✓ Persona changed to: {persona}")
        else:
            print(f"\n✗ Unknown persona: {persona}")
            print(f"Available personas: {', '.join(PersonaStyler.PERSONAS.keys())}")
## 8. Demo: Complete Conversation Flow

# Let's see ThoughtMate in action with a realistic conversation
# Initialize ThoughtMate
try:
    thoughtmate = ThoughtMate(
        database_url=DATABASE_URL,
        persona="coach"
    )
    print("✓ ThoughtMate initialized successfully\n")
except Exception as e:
    print(f"✗ Error initializing ThoughtMate: {e}")
    print("Make sure PostgreSQL with pgvector is running.")
# Conversation 1: Decision exploration
result1 = thoughtmate.process_message(
    "I can't decide whether to take the family to Hawaii or Paris."
)
# Conversation 2: Reflection capture
result2 = thoughtmate.process_message(
    "Note to self: Paris might be better when the kids are older. They'd appreciate the museums and history more."
)
# Conversation 3: Action extraction
result3 = thoughtmate.process_message(
    "Remind me in six months to revisit this decision."
)
# Conversation 4: Follow-up that uses memory
result4 = thoughtmate.process_message(
    "What are some good family activities in Hawaii?"
)
# Change persona and see the difference
thoughtmate.change_persona("challenger")

result5 = thoughtmate.process_message(
    "I'm thinking Hawaii is definitely the safer choice."
)
## 9. Query Memory

# Explore what's stored in memory
# Search for reflections
print("\n=== Searching for Reflections ===")
reflections = thoughtmate.memory.retrieve_relevant_context(
    "travel decisions",
    k=5,
    filter_type=MessageType.REFLECTION
)

for i, doc in enumerate(reflections, 1):
    print(f"\n{i}. {doc.page_content}")
    print(f"   Type: {doc.metadata.get('type')}")
    print(f"   Topics: {doc.metadata.get('topics')}")
    if doc.metadata.get('title'):
        print(f"   Title: {doc.metadata.get('title')}")
# Get recent conversation history
print("\n=== Recent Conversation History ===")
recent = thoughtmate.memory.get_recent_conversations(k=10)

for i, doc in enumerate(recent, 1):
    role = doc.metadata.get('role', 'unknown')
    print(f"\n{i}. [{role.upper()}] {doc.page_content[:100]}...")
## 10. Helper Functions

# Utility functions for testing and development
def print_full_response(result: Dict[str, Any]):
    """Pretty print a complete response"""
    print("\n" + "="*60)
    print("FULL RESPONSE DATA")
    print("="*60)
    print(json.dumps(result, indent=2))

def simulate_conversation(thoughtmate: ThoughtMate, messages: List[str]):
    """Simulate a multi-turn conversation"""
    results = []
    for msg in messages:
        result = thoughtmate.process_message(msg)
        results.append(result)
    return results

def export_conversation_history(thoughtmate: ThoughtMate, filename: str = "conversation_export.json"):
    """Export conversation history to JSON"""
    with open(filename, 'w') as f:
        json.dump(thoughtmate.conversation_history, f, indent=2)
    print(f"✓ Conversation exported to {filename}")
## 11. Testing Different Scenarios

# Test ThoughtMate with various conversation patterns
# Test Scenario 1: Career exploration
career_messages = [
    "I'm thinking about switching from engineering to product management.",
    "Note to self: I really enjoyed leading the mobile app project last quarter.",
    "What skills should I develop to make this transition?",
    "Add a task: Schedule coffee chats with 3 PMs this month"
]

print("\n" + "#"*60)
print("SCENARIO: Career Exploration")
print("#"*60)

career_results = simulate_conversation(thoughtmate, career_messages)
## 12. Next Steps & Production Considerations

# This notebook demonstrates the core ThoughtMate pipeline. For production:

# ### Immediate Improvements:
# 1. **Better Memory Management**
#    - Add timestamp-based filtering
#    - Implement topic-based clustering
#    - Add summary generation for long conversations

# 2. **Enhanced Classification**
#    - Fine-tune classifier with real data
#    - Add confidence thresholds for auto-save
#    - Support multi-label classification

# 3. **Structured Outputs**
#    - Add markdown formatting support
#    - Implement action item tracking
#    - Build Library UI schemas

# 4. **Error Handling**
#    - Retry logic for LLM calls
#    - Graceful degradation
#    - User feedback loops

# ### Architecture Evolution:
# - Add FastAPI backend
# - WebSocket for real-time streaming
# - Redis for session management
# - Celery for async tasks (embeddings, summaries)
# - Proper user authentication

# ### Voice Integration:
# - Web Speech API (STT)
# - ElevenLabs/OpenAI TTS
# - Audio streaming optimizations
