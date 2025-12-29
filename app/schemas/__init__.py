"""
Schemas module - Pydantic models for request/response validation
"""

from .chat import ChatBase, ChatCreate, ChatUpdate, ChatOut, ChatWithMessages


from .auth import (
    SignupRequest,
    SigninRequest,
    TokenResponse,
    RefreshTokenRequest,
    UserResponse
)


from .message import (
    MessageBase,
    MessageCreate,
    MessageOut,
    MessageWithClassification,
    ProcessMessageRequest,
    ProcessMessageResponse
)
from .topic import (
    TopicBase,
    TopicCreate,
    TopicUpdate,
    TopicOut,
    TopicWithChildren,
    TopicItemCreate,
    TopicItemOut
)
from .reflection import (
    ReflectionBase,
    ReflectionCreate,
    ReflectionUpdate,
    ReflectionOut,
    ReflectionWithTopics
)
from .action import (
    ActionBase,
    ActionCreate,
    ActionUpdate,
    ActionOut,
    ActionWithTopics
)
from .persona import (
    PersonaBase,
    PersonaCreate,
    PersonaUpdate,
    PersonaOut,
    PersonaList
)
from .file import (
    FileUploadRequest,
    FileOut,
    FileChunkOut
)
from .event import (
    EventCreate,
    EventOut,
    UserStats
)



__all__ = [
    # Auth
    "SignupRequest",
    "SigninRequest",
    "TokenResponse",
    "RefreshTokenRequest",
    "UserResponse"
    # Chat
    "ChatBase", "ChatCreate", "ChatUpdate", "ChatOut", "ChatWithMessages",
    # Message
    "MessageBase", "MessageCreate", "MessageOut", "MessageWithClassification",
    "ProcessMessageRequest", "ProcessMessageResponse",
    # Topic
    "TopicBase", "TopicCreate", "TopicUpdate", "TopicOut", "TopicWithChildren",
    "TopicItemCreate", "TopicItemOut",
    # Reflection
    "ReflectionBase", "ReflectionCreate", "ReflectionUpdate", "ReflectionOut",
    "ReflectionWithTopics",
    # Action
    "ActionBase", "ActionCreate", "ActionUpdate", "ActionOut", "ActionWithTopics",
    # Persona
    "PersonaBase", "PersonaCreate", "PersonaUpdate", "PersonaOut", "PersonaList",
    # File
    "FileUploadRequest", "FileOut", "FileChunkOut",
    # Event
    "EventCreate", "EventOut", "UserStats",
]