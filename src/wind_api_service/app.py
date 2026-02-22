"""FastAPI application factory, lifespan, and CORS."""

from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .routes import router
from .wind_client import WindClient

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Manage WindPy connection lifecycle and background tasks."""
    client = WindClient()
    app.state.wind = client
    logger.info("Connecting to Wind terminal …")
    await client.connect()
    logger.info("Wind connection ready")

    # Start keepalive background task
    keepalive_task = None
    if settings.keepalive_interval > 0:
        keepalive_task = asyncio.create_task(
            client.keepalive(settings.keepalive_interval)
        )
        logger.info("Keepalive started (interval=%ds)", settings.keepalive_interval)

    # Mount MCP server
    from .mcp_server import create_mcp_server
    mcp = create_mcp_server(client)
    mcp_app = mcp.http_app(transport="streamable-http")
    app.mount("/mcp", mcp_app)
    logger.info("MCP server mounted at /mcp/")

    yield

    if keepalive_task:
        keepalive_task.cancel()
        try:
            await keepalive_task
        except asyncio.CancelledError:
            pass
    logger.info("Shutting down Wind connection …")
    await client.disconnect()


def create_app() -> FastAPI:
    app = FastAPI(
        title="Wind API Service",
        description="REST + MCP dual-protocol service for WindPy data queries",
        version="0.2.0",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(router)
    return app
