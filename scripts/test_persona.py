"""
Quick test to verify Furious persona exists and can be retrieved
"""
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import select
from app.models import Persona
from app.core.config import settings


async def test_persona():
    """Test persona retrieval"""
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with async_session() as db:
        try:
            print("\n" + "="*60)
            print("TESTING PERSONA RETRIEVAL")
            print("="*60)
            
            # Get all personas
            stmt = select(Persona).where(Persona.is_deleted == False)
            result = await db.execute(stmt)
            personas = result.scalars().all()
            
            print(f"\nFound {len(personas)} personas:")
            for p in personas:
                print(f"\n  📌 {p.name}")
                print(f"     ID: {p.id}")
                print(f"     System: {p.is_system}")
                print(f"     Default: {p.is_default}")
                print(f"     Prompt length: {len(p.prompt_template)} chars")
                print(f"     Prompt preview: {p.prompt_template[:100]}...")
            
            # Find Furious specifically
            print("\n" + "="*60)
            print("LOOKING FOR FURIOUS PERSONA")
            print("="*60)
            
            furious_stmt = select(Persona).where(
                Persona.name == "Furious",
                Persona.is_deleted == False
            )
            furious_result = await db.execute(furious_stmt)
            furious = furious_result.scalar_one_or_none()
            
            if furious:
                print(f"\n✅ FOUND FURIOUS!")
                print(f"   ID: {furious.id}")
                print(f"   System: {furious.is_system}")
                print(f"   Prompt Template:")
                print(f"   {furious.prompt_template}")
            else:
                print("\n❌ FURIOUS NOT FOUND!")
            
            print("\n" + "="*60)
            
        except Exception as e:
            print(f"\n❌ Error: {e}")
            import traceback
            traceback.print_exc()
        finally:
            await engine.dispose()


if __name__ == "__main__":
    asyncio.run(test_persona())
