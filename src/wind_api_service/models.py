"""Pydantic request/response models for all Wind API endpoints."""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Unified response
# ---------------------------------------------------------------------------

class WindResponse(BaseModel):
    error_code: int = 0
    error_message: Optional[str] = None
    data: list[dict[str, Any]] = Field(default_factory=list)
    columns: list[str] = Field(default_factory=list)
    row_count: int = 0


# ---------------------------------------------------------------------------
# Request models
# ---------------------------------------------------------------------------

class WsdRequest(BaseModel):
    codes: str
    fields: str
    begin_time: str
    end_time: Optional[str] = None
    options: Optional[str] = None


class WssRequest(BaseModel):
    codes: str
    fields: str
    options: Optional[str] = None


class WsiRequest(BaseModel):
    codes: str
    fields: str
    begin_time: str
    end_time: str
    options: Optional[str] = None


class WstRequest(BaseModel):
    codes: str
    fields: str
    begin_time: str
    end_time: str
    options: Optional[str] = None


class WsqRequest(BaseModel):
    codes: str
    fields: str


class WsetRequest(BaseModel):
    table_name: str
    options: Optional[str] = None


class WsesRequest(BaseModel):
    sector_id: str
    fields: str
    begin_time: str
    end_time: str
    options: Optional[str] = None


class WseeRequest(BaseModel):
    sector_id: str
    fields: str
    options: Optional[str] = None


class EdbRequest(BaseModel):
    codes: str
    begin_time: str
    end_time: Optional[str] = None
    options: Optional[str] = None


class QueryRequest(BaseModel):
    expr: str


class TdaysRequest(BaseModel):
    begin_time: str
    end_time: str
    options: Optional[str] = None


class TdaysOffsetRequest(BaseModel):
    offset: int
    begin_time: str
    options: Optional[str] = None


class TdaysCountRequest(BaseModel):
    begin_time: str
    end_time: str
    options: Optional[str] = None
