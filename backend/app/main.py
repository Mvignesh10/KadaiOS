"""FastAPI application entrypoint for KadaiOS."""

from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import PUBLIC_DEMO
from app.database import get_db, init_db
from app.routers import auth, business, health, intelligence, inventory, operations, preferences, products, shops, voice
from app.security import TRUSTED_ORIGINS
from app.seed import seed_database


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Initialize SQLite schema and seed demo data on startup."""
    init_db(public_demo=app.state.public_demo)
    with get_db() as conn:
        seed_database(conn)
    yield


async def avoid_caching_api(request: Request, call_next):
    response = await call_next(request)
    if request.url.path == "/health" or request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


async def validation_error(request: Request, exc: RequestValidationError):
    if request.url.path.startswith(("/api/auth/", "/api/business/")):
        return JSONResponse(status_code=422, content={"detail": "invalid_input"})
    return await request_validation_exception_handler(request, exc)


def create_app(*, public_demo: bool = PUBLIC_DEMO) -> FastAPI:
    app = FastAPI(
        title="KadaiOS API",
        description="Multilingual business assistant and inventory API.",
        version="0.4.0",
        openapi_url=None if public_demo else "/openapi.json",
        lifespan=lifespan,
    )
    app.state.public_demo = public_demo
    app.add_middleware(
        CORSMiddleware,
        allow_origins=TRUSTED_ORIGINS,
        allow_credentials=not public_demo,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.middleware("http")(avoid_caching_api)
    app.add_exception_handler(RequestValidationError, validation_error)
    if not public_demo:
        app.include_router(auth.router)
        app.include_router(business.router)
    for router in (health, shops, products, inventory, operations, intelligence, voice, preferences):
        app.include_router(router.router)
    return app


app = create_app()
