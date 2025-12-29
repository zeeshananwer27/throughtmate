"""
Persona Routes - Complete CRUD for personas
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import uuid

from app.database.db_config import get_db
from app.schemas.persona import PersonaCreate, PersonaUpdate, PersonaOut, PersonaList
from app.services.persona_service import PersonaService
from app.utils.jwt import get_current_active_user
from app.models import Persona

router = APIRouter(prefix="/personas", tags=["Personas"])


@router.get("/", response_model=PersonaList)
async def get_personas(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Get all personas (system + user's custom)"""
    return await PersonaService.get_all_personas(
        db=db,
        user_id=current_user["id"]
    )


@router.get("/default", response_model=PersonaOut)
async def get_default_persona(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Get default persona"""
    return await PersonaService.get_default_persona(
        db=db,
        user_id=current_user["id"]
    )


@router.get("/{persona_id}", response_model=PersonaOut)
async def get_persona(
    persona_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Get a specific persona by ID"""
    user_id = uuid.UUID(current_user["id"])
    
    stmt = select(Persona).where(
        Persona.id == uuid.UUID(persona_id),
        Persona.is_deleted == False
    )
    result = await db.execute(stmt)
    persona = result.scalar_one_or_none()
    
    if not persona:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Persona not found"
        )
    
    # Check if user can access this persona (system or their own)
    if not persona.is_system and persona.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have access to this persona"
        )
    
    return PersonaOut.model_validate(persona)


@router.post("/", response_model=PersonaOut, status_code=status.HTTP_201_CREATED)
async def create_persona(
    data: PersonaCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Create a custom persona"""
    return await PersonaService.create_persona(
        db=db,
        data=data,
        user_id=current_user["id"]
    )


@router.patch("/{persona_id}", response_model=PersonaOut)
async def update_persona(
    persona_id: str,
    data: PersonaUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Update a custom persona (cannot update system personas)"""
    user_id = uuid.UUID(current_user["id"])
    
    stmt = select(Persona).where(
        Persona.id == uuid.UUID(persona_id),
        Persona.user_id == user_id,
        Persona.is_deleted == False
    )
    result = await db.execute(stmt)
    persona = result.scalar_one_or_none()
    
    if not persona:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Persona not found or you don't have permission to edit it"
        )
    
    if persona.is_system:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot edit system personas"
        )
    
    # Update fields
    if data.name is not None:
        persona.name = data.name
    if data.description is not None:
        persona.description = data.description
    if data.prompt_template is not None:
        persona.prompt_template = data.prompt_template
    if data.tts_voice_id is not None:
        persona.tts_voice_id = data.tts_voice_id
    if data.temperature is not None:
        persona.temperature = data.temperature
    if data.is_default is not None:
        # If setting as default, unset other defaults for this user
        if data.is_default:
            unset_stmt = select(Persona).where(
                Persona.user_id == user_id,
                Persona.is_default == True,
                Persona.id != uuid.UUID(persona_id)
            )
            unset_result = await db.execute(unset_stmt)
            for p in unset_result.scalars():
                p.is_default = False
        persona.is_default = data.is_default
    
    await db.commit()
    await db.refresh(persona)
    
    return PersonaOut.model_validate(persona)


@router.post("/{persona_id}/set-default", response_model=PersonaOut)
async def set_default_persona(
    persona_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Set a persona as the default"""
    user_id = uuid.UUID(current_user["id"])
    
    # Get the persona to set as default
    stmt = select(Persona).where(
        Persona.id == uuid.UUID(persona_id),
        Persona.is_deleted == False
    )
    result = await db.execute(stmt)
    persona = result.scalar_one_or_none()
    
    if not persona:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Persona not found"
        )
    
    # Check access (system personas or user's own)
    if not persona.is_system and persona.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have access to this persona"
        )
    
    # Unset all other defaults for this user
    unset_stmt = select(Persona).where(
        Persona.user_id == user_id,
        Persona.is_default == True
    )
    unset_result = await db.execute(unset_stmt)
    for p in unset_result.scalars():
        p.is_default = False
    
    # Set this one as default
    persona.is_default = True
    
    await db.commit()
    await db.refresh(persona)
    
    return PersonaOut.model_validate(persona)


@router.delete("/{persona_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_persona(
    persona_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Soft delete a custom persona (cannot delete system personas)"""
    user_id = uuid.UUID(current_user["id"])
    
    stmt = select(Persona).where(
        Persona.id == uuid.UUID(persona_id),
        Persona.user_id == user_id,
        Persona.is_deleted == False
    )
    result = await db.execute(stmt)
    persona = result.scalar_one_or_none()
    
    if not persona:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Persona not found or you don't have permission to delete it"
        )
    
    if persona.is_system:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot delete system personas"
        )
    
    from datetime import datetime
    persona.is_deleted = True
    persona.deleted_at = datetime.utcnow()
    
    await db.commit()
    
    return None
