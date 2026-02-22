"""Uvicorn entry point: python -m wind_api_service"""

import logging

import uvicorn

from .app import create_app
from .config import settings

logging.basicConfig(
    level=settings.log_level.upper(),
    format="%(asctime)s %(levelname)-8s %(name)s — %(message)s",
)

app = create_app()

if __name__ == "__main__":
    # WindPy must be initialized on the main thread
    from WindPy import w
    if not w.isconnected():
        w.start()

    uvicorn.run(
        app,
        host=settings.host,
        port=settings.port,
        log_level=settings.log_level,
    )
