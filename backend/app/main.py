"""FastAPI application entrypoint for KadaiOS."""

from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.database import get_db, init_db
from app.routers import auth, business, health, intelligence, inventory, operations, preferences, products, shops, voice
from app.security import TRUSTED_ORIGINS
from app.seed import seed_database


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Initialize SQLite schema and seed demo data on startup."""
    init_db()
    with get_db() as conn:
        seed_database(conn)
    yield


app = FastAPI(
    title="KadaiOS API",
    description="Phase 1 backend for KadaiOS — multilingual, voice-first business assistant for Indian small shopkeepers.",
    version="0.3.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=TRUSTED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def avoid_caching_api(request: Request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    if request.url.path.startswith(("/api/auth/", "/api/business/")):
        return JSONResponse(status_code=422, content={"detail": "invalid_input"})
    return await request_validation_exception_handler(request, exc)


app.include_router(auth.router)
app.include_router(business.router)
app.include_router(health.router)
app.include_router(shops.router)
app.include_router(products.router)
app.include_router(inventory.router)
app.include_router(operations.router)
app.include_router(intelligence.router)
app.include_router(voice.router)
app.include_router(preferences.router)
