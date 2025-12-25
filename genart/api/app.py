"""FastAPI application factory."""

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from genart.api.settings import APISettings
from genart.api import __version__
from genart.api.routes import health, sketches, render, compose, meta, jobs, artifacts, intent, lab
from genart.api.errors import APIError, ErrorCode


def create_app(settings: APISettings = None) -> FastAPI:
    """Create FastAPI application.
    
    Args:
        settings: API settings (optional)
        
    Returns:
        FastAPI application
    """
    if settings is None:
        settings = APISettings()
    
    app = FastAPI(
        title="genart API",
        version=__version__,
        description="HTTP API for generative art framework",
    )
    
    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Error handlers
    @app.exception_handler(APIError)
    async def api_error_handler(request: Request, exc: APIError):
        """Handle API errors."""
        return JSONResponse(
            status_code=exc.status_code,
            content=exc.to_dict(),
        )
    
    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(request: Request, exc: RequestValidationError):
        """Handle validation errors."""
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "error_code": ErrorCode.INVALID_REQUEST.value,
                "message": "Request validation failed",
                "details": {"errors": exc.errors()},
            },
        )
    
    @app.exception_handler(Exception)
    async def general_error_handler(request: Request, exc: Exception):
        """Handle general errors."""
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error_code": ErrorCode.RENDER_FAILED.value,
                "message": str(exc),
                "details": {},
            },
        )
    
    # Include routers
    app.include_router(health.router, tags=["health"])
    app.include_router(sketches.router, prefix="/sketches", tags=["sketches"])
    app.include_router(render.router, tags=["render"])
    app.include_router(compose.router, prefix="/compose", tags=["compose"])
    app.include_router(meta.router, prefix="/meta", tags=["meta"])
    app.include_router(jobs.router, prefix="/jobs", tags=["jobs"])
    app.include_router(artifacts.router, prefix="/artifacts", tags=["artifacts"])
    app.include_router(intent.router, tags=["interpret"])
    app.include_router(lab.router, tags=["lab"])
    
    return app

