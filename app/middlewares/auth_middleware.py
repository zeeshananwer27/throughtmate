from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
from jose import JWTError
import logging

from app.utils.jwt import verify_token

logger = logging.getLogger(__name__)


class AuthMiddleware(BaseHTTPMiddleware):
    """
    Authentication middleware that validates JWT tokens for protected routes.
    Public routes are excluded from authentication.
    """

    # Routes that don't require authentication
    PUBLIC_ROUTES = [
        "/",
        "/health",
        "/auth/signup",
        "/auth/signin",
        "/auth/refresh",
        "/docs",
        "/redoc",
        "/openapi.json",
        "/favicon.ico",
    ]

    async def dispatch(self, request: Request, call_next):
        """Process each request"""
        
        # Skip authentication for public routes
        if self._is_public_route(request.url.path):
            return await call_next(request)
        
        # Skip for OPTIONS requests (CORS preflight)
        if request.method == "OPTIONS":
            return await call_next(request)

        # Get authorization header
        auth_header = request.headers.get("Authorization")

        if not auth_header or not auth_header.startswith("Bearer "):
            return JSONResponse(
                status_code=401,
                content={
                    "error": "Missing or invalid Authorization header",
                    "detail": "Authorization header must be in format: Bearer <token>",
                    "status_code": 401
                },
            )

        # Extract token
        token = auth_header.split(" ")[1]

        try:
            # Verify token
            payload = verify_token(token, token_type="access")
            
            # Attach user info to request state
            request.state.user = {
                "id": payload.get("sub"),
                "email": payload.get("email")
            }
            
        except JWTError as e:
            logger.warning(f"JWT validation failed: {str(e)}")
            return JSONResponse(
                status_code=401,
                content={
                    "error": "Invalid or expired token",
                    "detail": str(e),
                    "status_code": 401
                },
            )
        except Exception as e:
            logger.error(f"Unexpected error in auth middleware: {str(e)}")
            return JSONResponse(
                status_code=401,
                content={
                    "error": "Authentication failed",
                    "detail": "An unexpected error occurred during authentication",
                    "status_code": 401
                },
            )

        # Continue to the route handler
        return await call_next(request)

    def _is_public_route(self, path: str) -> bool:
        """Check if route is public"""
        # Exact match
        if path in self.PUBLIC_ROUTES:
            return True
        
        # Prefix match for docs
        if path.startswith("/docs") or path.startswith("/redoc"):
            return True
        
        return False
