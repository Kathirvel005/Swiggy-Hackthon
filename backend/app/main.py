"""GroupBite AI FastAPI Application Entrypoint."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import (
    admin,
    ai,
    auth,
    cart,
    checkout,
    dashboard,
    groups,
    notifications,
    payments,
    restaurants,
    users,
)
from app.core.config import get_settings
from app.core.logging import logger
from app.database.base import Base
from app.database.seed import seed_database
from app.database.session import SessionLocal, engine
from app.models import *  # noqa: F401, F403
from app.websocket import routes as ws_routes


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        res = seed_database(db)
        logger.info("Startup seed check: %s", res)
    finally:
        db.close()
    logger.info("GroupBite AI backend started in %s mode", settings.ENVIRONMENT)
    yield
    logger.info("GroupBite AI backend shutting down")


settings = get_settings()

app = FastAPI(
    title="GroupBite AI API",
    description="AI-Powered Collaborative Group Food Ordering Platform Backend",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(dashboard.router)
app.include_router(restaurants.router)
app.include_router(groups.router)
app.include_router(cart.router)
app.include_router(ai.router)
app.include_router(checkout.router)
app.include_router(payments.router)
app.include_router(notifications.router)
app.include_router(admin.router)
app.include_router(ws_routes.router)


@app.get("/", tags=["Health"])
def root():
    return {
        "name": settings.APP_NAME,
        "tagline": "Eat Together. Pay Separately. Order Smarter.",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok", "service": "groupbite-backend"}
