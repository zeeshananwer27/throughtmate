"""
Memory System - pgvector-based memory with hybrid search
✅ FIXED: Added current chat session awareness for better context retrieval
"""
from dataclasses import dataclass
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from langchain_postgres import PGVector
from langchain_postgres.vectorstores import PGVector
from langchain_openai import OpenAIEmbeddings
from langchain_core.documents import Document
import os


@dataclass
class MemoryEntry:
    """Memory entry structure"""
    content: str
    type: str  # message_type
    topics: List[str]
    timestamp: str
    metadata: Dict[str, Any]
    chat_id: Optional[str] = None  # Track which chat this belongs to

    def to_document(self) -> Document:
        """Convert to LangChain document"""
        standardized_metadata = {
            "type": self.type,
            "topics": ",".join(self.topics),
            "timestamp": self.timestamp,
            "intent": self.metadata.get("intent", self.type),
            "detected_topics": self.topics,
            "confidence": self.metadata.get("confidence", 0.8),
            "chat_id": self.chat_id,
            **self.metadata
        }
        return Document(
            page_content=self.content,
            metadata=standardized_metadata
        )


class ThoughtMateMemory:
    """
    Memory system using pgvector for semantic search
    Implements hybrid search with semantic + keyword matching
    """
    
    def __init__(
        self,
        connection_string: str,
        collection_name: str = "thoughtmate_memories",
        openai_api_key: Optional[str] = None
    ):
        """
        Initialize memory system
        
        Args:
            connection_string: PostgreSQL connection string
            collection_name: Name for the vector collection
            openai_api_key: OpenAI API key for embeddings
        """
        api_key = openai_api_key or os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OpenAI API key is required")
        
        # Initialize embeddings
        self.embeddings = OpenAIEmbeddings(
            model="text-embedding-3-small",
            api_key=api_key
        )
        
        # Initialize vector store
        self.vector_store = PGVector(
            embeddings=self.embeddings,
            collection_name=collection_name,
            connection=connection_string,
            use_jsonb=True,
        )
    
    def add_memory(
        self,
        entry: MemoryEntry,
        entity_id: Optional[str] = None
    ) -> str:
        """
        Add a memory entry
        
        Args:
            entry: MemoryEntry to store
            entity_id: Optional entity ID for tracking
            
        Returns:
            Document ID
        """
        doc = entry.to_document()
        
        # Add entity tracking metadata
        if entity_id:
            doc.metadata["entity_id"] = entity_id
            doc.metadata["entity_type"] = entry.type
        
        doc.metadata["content_text"] = entry.content
        doc.metadata["content_length"] = len(entry.content)
        
        # Store in vector DB
        ids = self.vector_store.add_documents([doc])
        return ids[0] if ids else None
    
    def add_conversation_turn(
        self,
        user_message: str,
        ai_response: str,
        classification: Any,  # ClassificationResult
        message_id: str,
        chat_id: Optional[str] = None
    ):
        """
        Add a complete conversation turn (user + AI)

        Args:
            user_message: User's message
            ai_response: AI's response
            classification: Classification result
            message_id: UUID of the message
            chat_id: Optional chat ID for session tracking
        """
        # Store user message with chat_id for session awareness
        user_entry = MemoryEntry(
            content=user_message,
            type=classification.type.value,
            topics=classification.topics,
            timestamp=datetime.now().isoformat(),
            metadata={
                "role": "user",
                "title": classification.title,
                "mode": classification.mode.value if classification.mode else None,
                "chat_id": chat_id,  # Track which chat this belongs to
                **classification.to_metadata()
            },
            chat_id=chat_id
        )
        self.add_memory(user_entry, entity_id=message_id)

        # Store AI response with chat_id
        ai_entry = MemoryEntry(
            content=ai_response,
            type="conversation",
            topics=classification.topics,
            timestamp=datetime.now().isoformat(),
            metadata={
                "role": "assistant",
                "source_message_id": message_id,
                "chat_id": chat_id
            },
            chat_id=chat_id
        )
        self.add_memory(ai_entry)
    
    def retrieve_relevant_context(
        self,
        query: str,
        k: int = 5,
        filter_dict: Optional[Dict] = None,
        use_hybrid: bool = True,
        current_chat_id: Optional[str] = None,
        boost_current_chat: bool = True
    ) -> List[Document]:
        """
        Retrieve relevant memories using hybrid search with current chat awareness

        Combines:
        1. Semantic search (vector similarity) - 40% weight
        2. Keyword search (exact matches) - 15% weight
        3. Time-aware boosting (recent memories) - 20% weight
        4. Type boosting (prioritize reflections) - 10% weight
        5. Current chat boosting (same conversation) - 15% weight (NEW!)

        Args:
            query: Search query
            k: Number of results to return
            filter_dict: Optional metadata filters
            use_hybrid: Use hybrid search (True) or pure vector search (False)
            current_chat_id: Optional current chat ID for prioritization
            boost_current_chat: Whether to boost results from current chat

        Returns:
            List of relevant documents
        """
        if not use_hybrid:
            # Fall back to simple vector search
            results = self.vector_store.similarity_search(
                query,
                k=k,
                filter=filter_dict
            )
            return results

        # HYBRID SEARCH IMPLEMENTATION WITH CHAT AWARENESS

        # Step 1: Over-retrieve candidates for better ranking
        candidate_k = k * 4  # Get 4x more candidates for better diversity

        # Get semantic search results with scores
        try:
            semantic_results = self.vector_store.similarity_search_with_score(
                query,
                k=candidate_k,
                filter=filter_dict
            )
        except Exception as e:
            print(f"[MEMORY] Semantic search error: {e}")
            return []

        if not semantic_results:
            return []

        # Step 2: Calculate hybrid scores with chat awareness
        scored_results = []
        now = datetime.now()
        query_terms = set(query.lower().split())

        for doc, similarity_score in semantic_results:
            # a) Semantic score (0-1, where 1 is most similar)
            # PGVector returns distance (lower is better), convert to similarity
            semantic_score = 1 - min(similarity_score, 1.0)

            # b) Keyword score (exact term matches)
            doc_terms = set(doc.page_content.lower().split())
            keyword_matches = len(query_terms.intersection(doc_terms))
            keyword_score = keyword_matches / len(query_terms) if query_terms else 0

            # c) Time decay score (boost recent memories) - MORE AGGRESSIVE FOR CURRENT SESSION
            try:
                timestamp = datetime.fromisoformat(doc.metadata.get('timestamp', now.isoformat()))
                age_minutes = (now - timestamp).total_seconds() / 60

                # Very recent (within current session - last hour): highest boost
                if age_minutes <= 60:
                    time_score = 1.0
                elif age_minutes <= 360:  # Last 6 hours
                    time_score = 0.95
                elif age_minutes <= 1440:  # Last 24 hours
                    time_score = 0.9
                else:
                    age_days = (now - timestamp).days
                    if age_days <= 7:
                        time_score = 0.8
                    elif age_days <= 30:
                        time_score = 0.7
                    else:
                        time_score = 0.5
            except:
                time_score = 0.7  # Default if timestamp is missing

            # d) Type boosting (prioritize reflections for deeper context)
            type_score = 1.0
            doc_type = doc.metadata.get('type', '')
            if doc_type == 'reflection':
                type_score = 1.15  # 15% boost for reflections
            elif doc_type == 'action':
                type_score = 1.1  # 10% boost for actions

            # e) Current chat boosting (NEW!) - prioritize context from same conversation
            chat_score = 0.5  # Base score for other chats
            if boost_current_chat and current_chat_id:
                doc_chat_id = doc.metadata.get('chat_id')
                if doc_chat_id and doc_chat_id == current_chat_id:
                    chat_score = 1.0  # Full score for current chat

            # Step 3: Weighted combination with chat awareness
            # Semantic: 40%, Keyword: 15%, Time: 20%, Type: 10%, Chat: 15%
            final_score = (
                0.40 * semantic_score +
                0.15 * keyword_score +
                0.20 * time_score +
                0.10 * type_score +
                0.15 * chat_score
            )

            scored_results.append((doc, final_score))

        # Step 4: Sort by final score and return top k
        scored_results.sort(key=lambda x: x[1], reverse=True)

        return [doc for doc, score in scored_results[:k]]

    def retrieve_from_current_chat(
        self,
        chat_id: str,
        k: int = 5
    ) -> List[Document]:
        """
        Retrieve recent memories specifically from the current chat session

        Args:
            chat_id: Current chat ID
            k: Number of results

        Returns:
            Recent documents from this chat
        """
        try:
            filter_dict = {"chat_id": chat_id}
            results = self.vector_store.similarity_search(
                "",  # Empty query to get all from this chat
                k=k,
                filter=filter_dict
            )
            return results
        except Exception as e:
            print(f"[MEMORY] Error retrieving from current chat: {e}")
            return []

    def retrieve_with_chat_priority(
        self,
        query: str,
        current_chat_id: str,
        k: int = 5,
        current_chat_weight: float = 0.6
    ) -> List[Document]:
        """
        Retrieve memories with explicit priority for current chat context

        Args:
            query: Search query
            current_chat_id: Current chat ID
            k: Total number of results
            current_chat_weight: Proportion of results from current chat (0-1)

        Returns:
            Mixed list of documents prioritizing current chat
        """
        # Calculate how many to get from current chat vs other sources
        current_chat_k = max(1, int(k * current_chat_weight))
        other_k = k - current_chat_k

        results = []

        # Get from current chat first
        try:
            current_chat_results = self.retrieve_relevant_context(
                query=query,
                k=current_chat_k,
                current_chat_id=current_chat_id,
                boost_current_chat=True
            )
            results.extend(current_chat_results)
        except Exception as e:
            print(f"[MEMORY] Error getting current chat context: {e}")

        # Get from other chats/sessions
        if other_k > 0:
            try:
                other_results = self.retrieve_relevant_context(
                    query=query,
                    k=other_k,
                    boost_current_chat=False
                )
                # Avoid duplicates
                existing_ids = {doc.metadata.get('entity_id') for doc in results}
                for doc in other_results:
                    if doc.metadata.get('entity_id') not in existing_ids:
                        results.append(doc)
            except Exception as e:
                print(f"[MEMORY] Error getting other context: {e}")

        return results[:k]
    
    def retrieve_by_topic(
        self,
        topic: str,
        k: int = 10
    ) -> List[Document]:
        """
        Retrieve memories by topic
        
        Args:
            topic: Topic to filter by
            k: Number of results
            
        Returns:
            Relevant documents
        """
        # This uses metadata filtering
        filter_dict = {"topics": {"$contains": topic}}
        return self.vector_store.similarity_search(
            topic,
            k=k,
            filter=filter_dict
        )
    
    def retrieve_by_type(
        self,
        message_type: str,
        k: int = 10
    ) -> List[Document]:
        """
        Retrieve memories by type
        
        Args:
            message_type: Type to filter (reflection, action, conversation)
            k: Number of results
            
        Returns:
            Relevant documents
        """
        filter_dict = {"type": message_type}
        return self.vector_store.similarity_search(
            "",
            k=k,
            filter=filter_dict
        )
    
    def get_recent_memories(
        self,
        k: int = 10
    ) -> List[Document]:
        """
        Get most recent memories
        
        Args:
            k: Number of results
            
        Returns:
            Recent documents
        """
        # Note: This requires timestamp-based sorting in the query
        # For now, we'll do a general search
        return self.vector_store.similarity_search("", k=k)
