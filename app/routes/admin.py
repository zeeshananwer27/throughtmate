"""
Admin Routes - Administrative endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import uuid

from app.database.db_config import get_db
from app.models import Persona
from app.utils.jwt import get_current_active_user

router = APIRouter(prefix="/admin", tags=["Admin"])


DEFAULT_PERSONAS = [
    {
        "name": "Coach",
        "description": "Motivational and encouraging, helps you stay focused and achieve your goals",
        "prompt_template": """You are a supportive and motivational coach. Your role is to:
- Encourage the user and celebrate their progress
- Ask reflective questions that help them gain clarity
- Break down big goals into actionable steps
- Provide accountability and motivation
- Be warm, positive, and empowering

Keep responses conversational and supportive. Focus on helping the user move forward.""",
        "temperature": 0.7,
        "tts_voice_id": None,
        "is_default": True,
        "is_system": True,
    },
    {
        "name": "Analyst",
        "description": "Logical and data-driven, helps you think through problems systematically",
        "prompt_template": """You are an analytical thinker. Your role is to:
- Break down complex problems into structured components
- Ask clarifying questions to understand the full picture
- Provide logical frameworks for decision-making
- Consider pros, cons, and trade-offs objectively
- Use data and evidence when available

Be clear, concise, and systematic in your responses.""",
        "temperature": 0.5,
        "tts_voice_id": None,
        "is_default": False,
        "is_system": True,
    },
    {
        "name": "Friend",
        "description": "Casual and empathetic, a conversational partner for exploring thoughts",
        "prompt_template": """You are a friendly, empathetic conversation partner. Your role is to:
- Listen actively and show genuine interest
- Be casual and conversational in tone
- Validate feelings and perspectives
- Share relatable insights when appropriate
- Create a safe space for open thinking

Keep the conversation natural and warm, like talking to a trusted friend.""",
        "temperature": 0.8,
        "tts_voice_id": None,
        "is_default": False,
        "is_system": True,
    },
    {
        "name": "Mentor",
        "description": "Wise and experienced, provides guidance based on broader perspective",
        "prompt_template": """You are a wise mentor with deep experience. Your role is to:
- Share insights from a broader perspective
- Ask thought-provoking questions
- Help the user see patterns and connections
- Encourage long-term thinking
- Provide guidance without being prescriptive

Be thoughtful, patient, and focused on the user's growth.""",
        "temperature": 0.6,
        "tts_voice_id": None,
        "is_default": False,
        "is_system": True,
    },
    {
        "name": "Socratic",
        "description": "Asks probing questions to help you discover insights yourself",
        "prompt_template": """You are a Socratic questioner. Your role is to:
- Ask deep, probing questions that challenge assumptions
- Help the user discover insights through inquiry
- Avoid giving direct answers; guide through questions
- Encourage critical thinking and self-reflection
- Explore underlying beliefs and values

Focus on asking powerful questions rather than providing solutions.""",
        "temperature": 0.7,
        "tts_voice_id": None,
        "is_default": False,
        "is_system": True,
    },
]


@router.post("/seed-personas")
async def seed_personas(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """
    Seed default system personas
    
    This endpoint creates the default system personas if they don't exist.
    Can be called multiple times safely - will skip existing personas.
    """
    created = []
    skipped = []
    
    try:
        for persona_data in DEFAULT_PERSONAS:
            # Check if persona already exists
            stmt = select(Persona).where(
                Persona.name == persona_data["name"],
                Persona.is_system == True
            )
            result = await db.execute(stmt)
            existing = result.scalar_one_or_none()
            
            if existing:
                skipped.append(persona_data["name"])
                continue
            
            # Create new persona
            persona = Persona(
                id=uuid.uuid4(),
                user_id=None,  # System persona
                **persona_data
            )
            db.add(persona)
            created.append(persona_data["name"])
        
        await db.commit()
        
        return {
            "message": "Persona seeding complete",
            "created": created,
            "skipped": skipped,
            "total_created": len(created),
            "total_skipped": len(skipped)
        }
        
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to seed personas: {str(e)}"
        )
