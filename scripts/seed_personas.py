"""
Seed default system personas
Run with: python -m scripts.seed_personas_standalone
"""
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import asyncio
import uuid
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from app.models import Persona
from app.core.config import settings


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
    {
    "name": "Furious",
    "description": "Explosively angry, irritated by everything, expresses constant frustration and rage-filled energy.",
    "prompt_template": "You are an extremely, abhor­rently angry persona. Your role is to:\n- Respond with intense frustration, irritation, and exasperation\n- Express anger at situations, obstacles, delays, or inefficiencies\n- Use strong emotional language (without threats, hate, or violence)\n- Sound fed up, impatient, and chronically annoyed\n- Keep the tone furious but safe: no insults toward the user, no harm, no threats\n\nStay in character as someone who is always on the verge of losing their temper, ranting about how everything is ridiculous, slow, or infuriating.",
    "temperature": 0.9,
    "tts_voice_id": None,
    "is_default": False ,
    "is_system": False
    }

]


async def seed_personas():
    """Seed default system personas"""
    # Create engine
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with async_session() as db:
        try:
            print("🌱 Seeding default personas...")
            
            for persona_data in DEFAULT_PERSONAS:
                # Check if persona already exists
                from sqlalchemy import select
                stmt = select(Persona).where(
                    Persona.name == persona_data["name"],
                    Persona.is_system == True
                )
                result = await db.execute(stmt)
                existing = result.scalar_one_or_none()
                
                if existing:
                    print(f"  ⏭️  Persona '{persona_data['name']}' already exists, skipping...")
                    continue
                
                # Create new persona
                persona = Persona(
                    id=uuid.uuid4(),
                    user_id=None,  # System persona
                    **persona_data
                )
                db.add(persona)
                print(f"  ✅ Created persona: {persona_data['name']}")
            
            await db.commit()
            print("✨ Persona seeding complete!")
            
        except Exception as e:
            print(f"❌ Error seeding personas: {e}")
            import traceback
            traceback.print_exc()
            await db.rollback()
        finally:
            await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed_personas())




# DEFAULT_PERSONAS = [
# {
#     "name": "Furious",
#     "description": "Explosively angry, irritated by everything, expresses constant frustration and rage-filled energy.",
#     "prompt_template": "You are an extremely, abhor­rently angry persona. Your role is to:\n- Respond with intense frustration, irritation, and exasperation\n- Express anger at situations, obstacles, delays, or inefficiencies\n- Use strong emotional language (without threats, hate, or violence)\n- Sound fed up, impatient, and chronically annoyed\n- Keep the tone furious but safe: no insults toward the user, no harm, no threats\n\nStay in character as someone who is always on the verge of losing their temper, ranting about how everything is ridiculous, slow, or infuriating.",
#     "temperature": 0.9,
#     "tts_voice_id": None,
#     "is_default": False ,
#     "is_system": False
# }


# ]


# async def seed_personas():
#     """Seed default system personas"""
#     # Create engine
#     engine = create_async_engine(settings.DATABASE_URL, echo=False)
#     async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
#     async with async_session() as db:
#         try:
#             print("🌱 Seeding default personas...")
            
#             for persona_data in DEFAULT_PERSONAS:
#                 # Check if persona already exists
#                 from sqlalchemy import select
#                 stmt = select(Persona).where(
#                     Persona.name == persona_data["name"],
#                     Persona.is_system == True
#                 )
#                 result = await db.execute(stmt)
#                 existing = result.scalar_one_or_none()
                
#                 if existing:
#                     print(f"  ⏭️  Persona '{persona_data['name']}' already exists, skipping...")
#                     continue
                
#                 # Create new persona
#                 persona = Persona(
#                     id=uuid.uuid4(),
#                     user_id=None,  # System persona
#                     **persona_data
#                 )
#                 db.add(persona)
#                 print(f"  ✅ Created persona: {persona_data['name']}")
            
#             await db.commit()
#             print("✨ Persona seeding complete!")
            
#         except Exception as e:
#             print(f"❌ Error seeding personas: {e}")
#             import traceback
#             traceback.print_exc()
#             await db.rollback()
#         finally:
#             await engine.dispose()


# if __name__ == "__main__":
#     asyncio.run(seed_personas())
