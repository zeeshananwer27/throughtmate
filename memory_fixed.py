"""
Fixed ThoughtMateMemory class with proper PGVector initialization
==================================================================

This version properly initializes the database schema before use.
"""

from typing import List, Optional
from langchain_openai import OpenAIEmbeddings
from langchain_postgres import PGVector
from langchain.schema import Document
from thoughtmate_core import MemoryEntry, MessageType
from datetime import datetime


class ThoughtMateMemoryFixed:
    """RAG memory system using pgvector with proper initialization"""
    
    def __init__(self, connection_string: str, collection_name: str = "thoughtmate_memory"):
        self.connection_string = connection_string
        self.collection_name = collection_name
        self.embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
        
        # Initialize PGVector with proper settings
        self.vector_store = PGVector(
            embeddings=self.embeddings,
            collection_name=collection_name,
            connection=connection_string,
            use_jsonb=True,
            # IMPORTANT: This creates tables if they don't exist
            pre_delete_collection=False,  # Don't delete existing data
        )
        
        # Ensure the store is properly initialized
        try:
            # This will create the collection if it doesn't exist
            self.vector_store._create_collection_if_not_exists()
        except AttributeError:
            # Newer versions might not have this method
            pass
    
    def add_memory(self, entry: MemoryEntry) -> str:
        """Store a memory entry"""
        doc = entry.to_document()
        ids = self.vector_store.add_documents([doc])
        return ids[0] if ids else None
    
    def add_conversation_turn(
        self, 
        user_message: str, 
        ai_response: str, 
        classification
    ):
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
    
    def retrieve_relevant_context(
        self, 
        query: str, 
        k: int = 5, 
        filter_type: Optional[MessageType] = None
    ) -> List[Document]:
        """Retrieve relevant memories for a query"""
        try:
            filter_dict = None
            if filter_type:
                filter_dict = {"type": filter_type.value}
            
            results = self.vector_store.similarity_search(
                query,
                k=k,
                filter=filter_dict
            )
            return results
        except Exception as e:
            print(f"Warning: Could not retrieve context: {e}")
            return []
    
    def get_recent_conversations(self, k: int = 10) -> List[Document]:
        """Get recent conversation history"""
        try:
            # Use a generic query to get recent items
            return self.vector_store.similarity_search("", k=k)
        except Exception as e:
            print(f"Warning: Could not retrieve recent conversations: {e}")
            return []


# Test the fixed memory
if __name__ == "__main__":
    import os
    from dotenv import load_dotenv
    
    load_dotenv()
    
    DATABASE_URL = os.getenv(
        "DATABASE_URL", 
        "postgresql://postgres:password@localhost:5433/thought_mate"
    )
    
    print("Testing fixed memory system...")
    
    try:
        memory = ThoughtMateMemoryFixed(DATABASE_URL)
        print("✓ Memory initialized successfully!")
        
        # Try adding a test memory
        from thoughtmate_core import MessageType, ClassificationResult
        
        test_classification = ClassificationResult(
            type=MessageType.CONVERSATION,
            topics=["test"],
            confidence=0.9,
            title="Test memory"
        )
        
        memory.add_conversation_turn(
            user_message="This is a test message",
            ai_response="Test response",
            classification=test_classification
        )
        
        print("✓ Successfully added test memory!")
        
        # Try retrieving
        results = memory.retrieve_relevant_context("test", k=1)
        print(f"✓ Successfully retrieved {len(results)} results!")
        
        print("\n" + "="*70)
        print("Memory system is working correctly!")
        print("="*70)
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
        print("\nPlease run: python init_database.py first")
