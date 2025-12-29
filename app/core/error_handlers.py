from fastapi import Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
import logging

from app.core.config import settings

logger = logging.getLogger(__name__)


def init_exception_handlers(app):
    """Register all exception handlers"""

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": exc.detail or "HTTP error occurred",
                "status_code": exc.status_code
            },
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        errors = []
        for error in exc.errors():
            errors.append({
                "field": " -> ".join(str(x) for x in error["loc"]),
                "message": error["msg"],
                "type": error["type"]
            })
        
        return JSONResponse(
            status_code=422,
            content={
                "error": "Validation error",
                "details": errors,
                "status_code": 422
            },
        )

    @app.exception_handler(IntegrityError)
    async def db_integrity_error_handler(request: Request, exc: IntegrityError):
        logger.error(f"Database integrity error: {str(exc)}")
        
        # Parse common integrity errors
        error_msg = str(exc.orig)
        if "unique constraint" in error_msg.lower():
            detail = "A record with this data already exists"
        elif "foreign key constraint" in error_msg.lower():
            detail = "Referenced record does not exist"
        elif "not null constraint" in error_msg.lower():
            detail = "Required field is missing"
        else:
            detail = "Database integrity error"
        
        return JSONResponse(
            status_code=400,
            content={
                "error": detail,
                "status_code": 400
            },
        )

    @app.exception_handler(SQLAlchemyError)
    async def sqlalchemy_error_handler(request: Request, exc: SQLAlchemyError):
        logger.error(f"Database error: {str(exc)}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={
                "error": "Database error occurred",
                "status_code": 500
            },
        )

    @app.exception_handler(Exception)
    async def generic_exception_handler(request: Request, exc: Exception):
        logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)

        # Include real error message in dev mode
        detail = str(exc) if settings.ENV == "development" else "Internal server error"
        
        return JSONResponse(
            status_code=500,
            content={
                "error": detail,
                "status_code": 500
            },
        )