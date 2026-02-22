"""All API route handlers."""

from __future__ import annotations

import re
from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from .errors import resolve_wind_error
from .indicators import translate_fields
from .models import (
    EdbRequest,
    QueryRequest,
    TdaysCountRequest,
    TdaysOffsetRequest,
    TdaysRequest,
    WindResponse,
    WsdRequest,
    WseeRequest,
    WsesRequest,
    WsetRequest,
    WsiRequest,
    WsqRequest,
    WssRequest,
    WstRequest,
)
from .wind_client import WindClient

router = APIRouter()


def _client(request: Request) -> WindClient:
    return request.app.state.wind


def _json(resp: WindResponse) -> JSONResponse:
    """Return JSONResponse with appropriate HTTP status."""
    if resp.error_code != 0:
        http_status, _ = resolve_wind_error(resp.error_code)
    else:
        http_status = 200
    return JSONResponse(content=resp.model_dump(), status_code=http_status)


# ---------------------------------------------------------------------------
# Health / reconnect
# ---------------------------------------------------------------------------

WIND_FUNCTIONS = [
    "wsd", "wss", "wsi", "wst", "wsq", "wset", "wses", "wsee", "edb",
    "tdays", "tdaysoffset", "tdayscount",
]


@router.get("/health")
async def health(request: Request) -> dict:
    client = _client(request)
    return {
        "status": "connected" if client.is_connected() else "disconnected",
        "uptime_seconds": round(client.uptime, 1),
        "version": "0.2.0",
        "wind_functions": WIND_FUNCTIONS,
        "mcp_endpoint": "/mcp/",
    }


@router.post("/api/v1/reconnect")
async def reconnect(request: Request) -> dict:
    client = _client(request)
    await client.reconnect()
    return {"status": "reconnected"}


# ---------------------------------------------------------------------------
# Data endpoints
# ---------------------------------------------------------------------------

@router.post("/api/v1/wsd", response_model=WindResponse)
async def wsd(body: WsdRequest, request: Request) -> JSONResponse:
    resp = await _client(request).wsd(
        body.codes, translate_fields(body.fields),
        body.begin_time, body.end_time, body.options,
    )
    return _json(resp)


@router.post("/api/v1/wss", response_model=WindResponse)
async def wss(body: WssRequest, request: Request) -> JSONResponse:
    resp = await _client(request).wss(
        body.codes, translate_fields(body.fields), body.options,
    )
    return _json(resp)


@router.post("/api/v1/wsi", response_model=WindResponse)
async def wsi(body: WsiRequest, request: Request) -> JSONResponse:
    resp = await _client(request).wsi(
        body.codes, translate_fields(body.fields),
        body.begin_time, body.end_time, body.options,
    )
    return _json(resp)


@router.post("/api/v1/wst", response_model=WindResponse)
async def wst(body: WstRequest, request: Request) -> JSONResponse:
    resp = await _client(request).wst(
        body.codes, translate_fields(body.fields),
        body.begin_time, body.end_time, body.options,
    )
    return _json(resp)


@router.post("/api/v1/wsq", response_model=WindResponse)
async def wsq(body: WsqRequest, request: Request) -> JSONResponse:
    resp = await _client(request).wsq(
        body.codes, translate_fields(body.fields),
    )
    return _json(resp)


@router.post("/api/v1/wset", response_model=WindResponse)
async def wset(body: WsetRequest, request: Request) -> JSONResponse:
    resp = await _client(request).wset(body.table_name, body.options)
    return _json(resp)


@router.post("/api/v1/wses", response_model=WindResponse)
async def wses(body: WsesRequest, request: Request) -> JSONResponse:
    resp = await _client(request).wses(
        body.sector_id, translate_fields(body.fields),
        body.begin_time, body.end_time, body.options,
    )
    return _json(resp)


@router.post("/api/v1/wsee", response_model=WindResponse)
async def wsee(body: WseeRequest, request: Request) -> JSONResponse:
    resp = await _client(request).wsee(
        body.sector_id, translate_fields(body.fields), body.options,
    )
    return _json(resp)


@router.post("/api/v1/edb", response_model=WindResponse)
async def edb(body: EdbRequest, request: Request) -> JSONResponse:
    resp = await _client(request).edb(
        body.codes, body.begin_time, body.end_time, body.options,
    )
    return _json(resp)


@router.post("/api/v1/query", response_model=WindResponse)
async def query(body: QueryRequest, request: Request) -> JSONResponse:
    resp = await _client(request).query(body.expr)
    return _json(resp)


# ---------------------------------------------------------------------------
# Trading calendar
# ---------------------------------------------------------------------------

@router.post("/api/v1/tdays", response_model=WindResponse)
async def tdays(body: TdaysRequest, request: Request) -> JSONResponse:
    resp = await _client(request).tdays(body.begin_time, body.end_time, body.options)
    return _json(resp)


@router.post("/api/v1/tdaysoffset", response_model=WindResponse)
async def tdaysoffset(body: TdaysOffsetRequest, request: Request) -> JSONResponse:
    resp = await _client(request).tdaysoffset(
        body.offset, body.begin_time, body.options,
    )
    return _json(resp)


@router.post("/api/v1/tdayscount", response_model=WindResponse)
async def tdayscount(body: TdaysCountRequest, request: Request) -> JSONResponse:
    resp = await _client(request).tdayscount(
        body.begin_time, body.end_time, body.options,
    )
    return _json(resp)


# ---------------------------------------------------------------------------
# Doc search
# ---------------------------------------------------------------------------

@router.get("/api/v1/doc/search")
async def doc_search(q: str) -> dict:
    """Search WindPy reference doc by keywords."""
    doc_path = Path(__file__).resolve().parent.parent.parent / "docs" / "windpy_reference.md"
    if not doc_path.exists():
        return {"query": q, "results": [], "count": 0}

    text = doc_path.read_text(encoding="utf-8")
    sections = re.split(r"\n(?=#{2,3}\s)", text)

    keywords = q.lower().split()
    results = []
    for section in sections:
        lower = section.lower()
        score = sum(1 for kw in keywords if kw in lower)
        if score > 0:
            results.append({"score": score, "content": section.strip()[:500]})

    results.sort(key=lambda x: x["score"], reverse=True)
    return {"query": q, "results": results[:10], "count": len(results)}
