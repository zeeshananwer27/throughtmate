"""
Routes module - API endpoints
"""
from fastapi import APIRouter
from app.routes import auth, user, chat, topic, reflection, action, persona, admin


# Combine all routers
router = APIRouter()

router.include_router(auth.router)
router.include_router(user.router)
router.include_router(chat.router)
router.include_router(topic.router)
router.include_router(reflection.router)
router.include_router(action.router)
router.include_router(persona.router)
router.include_router(admin.router)


__all__ = ["router"]