"""
ThoughtMate Database Models
Complete SQLAlchemy models for ThoughtMate schema v2.0

Based on schema_final_v2.sql with all Tara's requirements:
- Topics as full containers with nesting
- Topic Items with AI tagging
- Enhanced Actions with priority/source
- Unified Embeddings table
- Usage tracking
- Soft deletes everywhere
- RLS-ready structure

Total: 17 Models
"""

from .user import User
from .oauth_account import OAuthAccount
from .session import Session
from .persona import Persona
from .chat import Chat
from .message import Message
from .topic import Topic
from .topic_item import TopicItem
from .reflection import Reflection
from .action import Action
from .embedding import Embedding
from .uploaded_file import UploadedFile
from .file_chunk import FileChunk
from .event import Event
from .job import Job
from .search_history import SearchHistory
from .topic_collaborator import TopicCollaborator

__all__ = [
    # Core & Auth
    "User",
    "OAuthAccount",
    "Session",
    
    # AI & Content
    "Persona",
    "Chat",
    "Message",
    
    # Organization
    "Topic",
    "TopicItem",
    
    # User Content
    "Reflection",
    "Action",
    
    # Vector & Files
    "Embedding",
    "UploadedFile",
    "FileChunk",
    
    # Analytics
    "Event",
    "Job",
    "SearchHistory",
    
    # Future
    "TopicCollaborator",
]

# Group imports for convenience
CORE_MODELS = [User, OAuthAccount, Session]
CONTENT_MODELS = [Persona, Chat, Message]
ORGANIZATION_MODELS = [Topic, TopicItem]
USER_CONTENT_MODELS = [Reflection, Action]
VECTOR_MODELS = [Embedding, UploadedFile, FileChunk]
ANALYTICS_MODELS = [Event, Job, SearchHistory]
FUTURE_MODELS = [TopicCollaborator]

ALL_MODELS = (
    CORE_MODELS +
    CONTENT_MODELS +
    ORGANIZATION_MODELS +
    USER_CONTENT_MODELS +
    VECTOR_MODELS +
    ANALYTICS_MODELS +
    FUTURE_MODELS
)
