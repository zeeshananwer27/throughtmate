# main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.error_handlers import init_exception_handlers
from app.core.config import settings
from app.routes import router as api_router
from app.middlewares import init_middlewares
from app.database import create_database
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        debug=settings.DEBUG,
        version="1.0.0",
    )
    app.mount("/static", StaticFiles(directory="app/static"), name="static")


    @app.on_event("startup")
    async def on_startup():
        await create_database()    # Global exception handlers
    init_exception_handlers(app)

    # Middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    init_middlewares(app)

    # Routers
    app.include_router(api_router)


    # Health check
    @app.get("/", tags=["Health Check"])
    def root():
        return {"status": "ok", "message": "API is running successfully"}

    @app.get("/health", tags=["Health Check"])
    def health_check():
        return {"status": "healthy"}

    @app.get("/favicon.ico", include_in_schema=False)
    async def favicon():
        return RedirectResponse(url="/static/favicon.png")

    return app


app = create_app()
