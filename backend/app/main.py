import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.responses import register_exception_handlers
from app.api.routes import auth, users
from app.core.config import get_settings

API_PREFIX = "/api/v1"


def create_app() -> FastAPI:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    settings = get_settings()

    app = FastAPI(
        title="Auth System API",
        version="1.0.0",
        description="JWT authentication with rotating refresh tokens, roles, "
        "email verification and password reset.",
        docs_url="/docs",
        openapi_url="/openapi.json",
    )
    # The browser talks to the Next.js server, not to this API, so CORS is only a
    # safety net for tools like Swagger UI served from another origin.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_url],
        allow_methods=["*"],
        allow_headers=["Authorization", "Content-Type"],
    )
    register_exception_handlers(app)

    app.include_router(auth.router, prefix=API_PREFIX)
    app.include_router(users.router, prefix=API_PREFIX)

    @app.get("/health", tags=["health"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
