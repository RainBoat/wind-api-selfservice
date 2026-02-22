# wind-api-service v0.2.0 Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Upgrade wind-api-service to a dual-protocol (REST + MCP) Wind data service, adding trading calendar functions, connection keepalive, Chinese indicator translation, doc search, enhanced error handling, and macOS deployment scripts.

**Architecture:** Single-process FastAPI server with FastMCP mounted at `/mcp/`. All Wind calls share one WindClient instance on the main thread. Asyncio background task monitors connection health.

**Tech Stack:** Python 3.9+, FastAPI, FastMCP 2.0+, WindPy, Pydantic, uvicorn

**Design doc:** `docs/plans/2026-02-22-wind-mcp-alignment-design.md`

---

### Task 1: Update dependencies and config

**Files:**
- Modify: `pyproject.toml`
- Modify: `src/wind_api_service/config.py`

**Step 1: Update pyproject.toml**

```toml
[project]
name = "wind-api-service"
version = "0.2.0"
description = "REST + MCP dual-protocol service exposing WindPy data queries"
requires-python = ">=3.9"
dependencies = [
    "fastapi>=0.100.0",
    "uvicorn[standard]>=0.23.0",
    "pydantic>=2.0",
    "pydantic-settings>=2.0",
    "pandas>=1.3",
    "fastmcp>=2.0.0",
]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/wind_api_service"]
```

**Step 2: Update config.py**

```python
"""Application configuration via environment variables."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    model_config = {"env_prefix": "WIND_API_"}

    host: str = "0.0.0.0"
    port: int = 18888
    log_level: str = "info"
    keepalive_interval: int = 60  # seconds, 0 to disable


settings = Settings()
```

**Step 3: Install new dependency**

Run: `pip3 install fastmcp>=2.0.0`

**Step 4: Verify**

Run: `python3 -c "from fastmcp import FastMCP; print('OK')"`
Expected: `OK`

---

### Task 2: Enhance error codes

**Files:**
- Modify: `src/wind_api_service/errors.py`

**Step 1: Update errors.py**

```python
"""Wind error code → HTTP status code mapping."""

# Wind ErrorCode → (HTTP status, description)
WIND_ERROR_MAP: dict[int, tuple[int, str]] = {
    -40520007: (400, "无效的Wind代码"),
    -40520008: (400, "无效的指标名"),
    -40520009: (400, "无效的日期参数"),
    -40520010: (400, "无效的参数"),
    -40520005: (413, "数据量超限"),
    -40522000: (403, "无数据权限"),
    -40522006: (400, "数据集查询失败"),
    -40522007: (400, "字段不适用于当前函数/标的"),
    -40520000: (503, "未登录或登录超时，请检查 Wind 终端是否已启动"),
    -40521000: (502, "Wind 网络连接失败"),
    -40521001: (429, "请求频率过高，请稍后重试"),
    -40520004: (504, "数据获取超时"),
}


def resolve_wind_error(error_code: int) -> tuple[int, str]:
    """Return (http_status, message) for a Wind error code."""
    if error_code == 0:
        return 200, ""
    entry = WIND_ERROR_MAP.get(error_code)
    if entry:
        return entry
    return 500, f"未知 Wind 错误 (ErrorCode={error_code})"
```

---

### Task 3: Create Chinese indicator translator

**Files:**
- Create: `src/wind_api_service/indicators.py`

**Step 1: Create indicators.py**

```python
"""Chinese indicator name → Wind field code translation."""

# ~50 high-frequency mappings covering: quotes, valuation, financials, cash flow
CN_TO_WIND: dict[str, str] = {
    # 行情
    "收盘价": "close", "开盘价": "open", "最高价": "high", "最低价": "low",
    "成交量": "volume", "成交额": "amt", "涨跌幅": "pct_chg", "涨跌额": "chg",
    "换手率": "turn", "振幅": "swing",
    # 估值
    "市盈率": "pe_ttm", "市净率": "pb_lf", "市销率": "ps_ttm",
    "市盈率TTM": "pe_ttm", "市净率LF": "pb_lf", "市销率TTM": "ps_ttm",
    "总市值": "val_mv", "流通市值": "dq_mv",
    "股息率": "dividendyield2", "EV": "ev",
    # 财务 — 利润表
    "营业总收入": "tot_oper_rev", "营业收入": "oper_rev",
    "营业总成本": "tot_oper_cost", "营业成本": "oper_cost",
    "销售费用": "selling_dist_exp", "管理费用": "gerl_admin_exp",
    "研发费用": "rd_exp", "财务费用": "fin_exp_is",
    "利润总额": "tot_profit", "净利润": "net_profit_is",
    "归母净利润": "np_belongto_parcomsh", "扣非净利润": "deductedprofit",
    "所得税费用": "tax", "少数股东损益": "minority_int_inc",
    "EBIT": "ebit", "EBITDA": "ebitda",
    # 财务 — 资产负债表
    "总资产": "tot_assets", "总负债": "tot_liab",
    "所有者权益": "tot_equity", "股本": "cap_stk",
    "货币资金": "monetary_cap", "应收账款": "acct_rcv",
    "存货": "inventories", "固定资产": "fix_assets",
    "应付账款": "acct_payable", "短期借款": "st_borrow",
    # 财务 — 现金流量表
    "经营活动净现金流": "net_cash_flows_oper_act",
    "投资活动净现金流": "net_cash_flows_inv_act",
    "筹资活动净现金流": "net_cash_flows_fnc_act",
    "企业自由现金流": "fcff", "股权自由现金流": "fcfe",
    # 财务 — 指标
    "ROE": "roe_ttm2", "ROA": "roa_ttm2",
    "毛利率": "grossprofitmargin_ttm2", "净利率": "netprofitmargin_ttm2",
    "资产负债率": "debttoassets",
}


def translate_fields(fields: str) -> str:
    """Translate Chinese indicator names in a comma-separated fields string.

    Unknown names are passed through unchanged.
    """
    parts = [f.strip() for f in fields.split(",")]
    translated = [CN_TO_WIND.get(p, p) for p in parts]
    return ",".join(translated)
```

---

### Task 4: Add trading calendar to WindClient + models

**Files:**
- Modify: `src/wind_api_service/models.py`
- Modify: `src/wind_api_service/wind_client.py`

**Step 1: Add request models to models.py**

Append after `QueryRequest`:

```python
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
```

**Step 2: Add trading calendar methods to WindClient**

Add to `wind_client.py` after the `query()` method:

```python
    async def tdays(
        self, begin_time: str, end_time: str, options: Optional[str] = None,
    ) -> WindResponse:
        async with self._lock:
            args: list[Any] = [begin_time, end_time]
            if options:
                args.append(options)
            raw = self._w.tdays(*args)
        return self._parse_tdays(raw)

    async def tdaysoffset(
        self, offset: int, begin_time: str, options: Optional[str] = None,
    ) -> WindResponse:
        async with self._lock:
            args: list[Any] = [offset, begin_time]
            if options:
                args.append(options)
            raw = self._w.tdaysoffset(*args)
        return self._parse_tdaysoffset(raw)

    async def tdayscount(
        self, begin_time: str, end_time: str, options: Optional[str] = None,
    ) -> WindResponse:
        async with self._lock:
            args: list[Any] = [begin_time, end_time]
            if options:
                args.append(options)
            raw = self._w.tdayscount(*args)
        return self._parse_tdayscount(raw)

    # -- tdays result parsers --

    @staticmethod
    def _fmt_date(d: Any) -> str:
        if hasattr(d, "strftime"):
            return d.strftime("%Y-%m-%d")
        return str(d)

    def _parse_tdays(self, raw: Any) -> WindResponse:
        if hasattr(raw, "ErrorCode") and raw.ErrorCode != 0:
            _, msg = resolve_wind_error(raw.ErrorCode)
            return WindResponse(error_code=raw.ErrorCode, error_message=msg)
        days = [self._fmt_date(d) for d in (raw.Data[0] if raw.Data else [])]
        return WindResponse(
            data=[{"trading_days": days}],
            columns=["trading_days"],
            row_count=len(days),
        )

    def _parse_tdaysoffset(self, raw: Any) -> WindResponse:
        if hasattr(raw, "ErrorCode") and raw.ErrorCode != 0:
            _, msg = resolve_wind_error(raw.ErrorCode)
            return WindResponse(error_code=raw.ErrorCode, error_message=msg)
        date = self._fmt_date(raw.Data[0][0]) if raw.Data and raw.Data[0] else None
        return WindResponse(
            data=[{"offset_date": date}],
            columns=["offset_date"],
            row_count=1,
        )

    def _parse_tdayscount(self, raw: Any) -> WindResponse:
        if hasattr(raw, "ErrorCode") and raw.ErrorCode != 0:
            _, msg = resolve_wind_error(raw.ErrorCode)
            return WindResponse(error_code=raw.ErrorCode, error_message=msg)
        count = int(raw.Data[0][0]) if raw.Data and raw.Data[0] else 0
        return WindResponse(
            data=[{"count": count}],
            columns=["count"],
            row_count=1,
        )
```

---

### Task 5: Add trading calendar + doc search REST endpoints

**Files:**
- Modify: `src/wind_api_service/routes.py`

**Step 1: Add imports to routes.py**

Add to the imports from `.models`:
```python
    TdaysCountRequest,
    TdaysOffsetRequest,
    TdaysRequest,
```

**Step 2: Add trading calendar endpoints**

Append after the `query` endpoint:

```python
@router.post("/api/v1/tdays", response_model=WindResponse)
async def tdays(body: TdaysRequest, request: Request) -> JSONResponse:
    resp = await _client(request).tdays(body.begin_time, body.end_time, body.options)
    return _json(resp)


@router.post("/api/v1/tdaysoffset", response_model=WindResponse)
async def tdaysoffset(body: TdaysOffsetRequest, request: Request) -> JSONResponse:
    resp = await _client(request).tdaysoffset(body.offset, body.begin_time, body.options)
    return _json(resp)


@router.post("/api/v1/tdayscount", response_model=WindResponse)
async def tdayscount(body: TdaysCountRequest, request: Request) -> JSONResponse:
    resp = await _client(request).tdayscount(body.begin_time, body.end_time, body.options)
    return _json(resp)
```

**Step 3: Add doc search endpoint**

```python
@router.get("/api/v1/doc/search")
async def doc_search(q: str) -> dict:
    """Search WindPy reference doc by keywords."""
    import re
    from pathlib import Path

    doc_path = Path(__file__).resolve().parent.parent.parent / "docs" / "windpy_reference.md"
    if not doc_path.exists():
        return {"query": q, "results": [], "count": 0}

    text = doc_path.read_text(encoding="utf-8")
    # Split into sections by ## or ### headers
    sections = re.split(r"\n(?=#{2,3}\s)", text)

    keywords = q.lower().split()
    results = []
    for section in sections:
        lower = section.lower()
        score = sum(1 for kw in keywords if kw in lower)
        if score > 0:
            # Trim to first 500 chars
            snippet = section.strip()[:500]
            results.append({"score": score, "content": snippet})

    results.sort(key=lambda x: x["score"], reverse=True)
    return {"query": q, "results": results[:10], "count": len(results)}
```

**Step 4: Verify**

Run: `python3 -c "from wind_api_service.routes import router; print('routes OK')"`
Expected: `routes OK`

---

### Task 6: Add connection keepalive

**Files:**
- Modify: `src/wind_api_service/wind_client.py`
- Modify: `src/wind_api_service/app.py`

**Step 1: Add keepalive method to WindClient**

Add to `WindClient` class after `uptime` property:

```python
    async def keepalive(self, interval: int = 60) -> None:
        """Background task: check connection every `interval` seconds.

        Attempts one automatic reconnect on disconnect. If that fails,
        waits for manual /api/v1/reconnect.
        """
        auto_reconnect_attempted = False
        while True:
            await asyncio.sleep(interval)
            if not self.is_connected():
                if not auto_reconnect_attempted:
                    logger.warning("Wind disconnected, attempting auto-reconnect...")
                    try:
                        await self.connect()
                        auto_reconnect_attempted = False
                        logger.info("Auto-reconnect succeeded")
                    except Exception:
                        auto_reconnect_attempted = True
                        logger.warning(
                            "Auto-reconnect failed. Use POST /api/v1/reconnect to retry."
                        )
                else:
                    logger.debug("Wind still disconnected, waiting for manual reconnect")
            else:
                auto_reconnect_attempted = False
```

**Step 2: Update app.py lifespan to start keepalive**

Replace the entire `app.py`:

```python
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

    # MCP server (mounted after Task 10)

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
```

---

### Task 7: Enhance health endpoint

**Files:**
- Modify: `src/wind_api_service/routes.py`

**Step 1: Update health endpoint**

Replace the existing `health` function:

```python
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
```

---

### Task 8: Create WindPy reference doc

**Files:**
- Create: `docs/windpy_reference.md`

**Step 1: Create the reference document**

This is a comprehensive WindPy API reference used by the doc search tool and exposed as MCP resource. Content covers all 12 Wind functions with signatures, parameters, and examples. See separate file creation step during implementation — content derived from the project's existing `FINANCIAL_STATEMENTS.md`, `QUICK_START.md`, and the windpy skill's reference docs.

Key sections:
- Function signatures (wsd/wss/wsi/wst/wsq/wset/wses/wsee/edb/tdays/tdaysoffset/tdayscount)
- Common field codes (行情/估值/财务)
- Options parameter reference (Period, PriceAdj, rptType, etc.)
- Error codes and troubleshooting
- Query examples

---

### Task 9: Integrate Chinese indicator translation into routes

**Files:**
- Modify: `src/wind_api_service/routes.py`

**Step 1: Add translation to data endpoints**

Add import at top of routes.py:
```python
from .indicators import translate_fields
```

Update endpoints that accept `fields` parameter. For each of wsd, wss, wsi, wst, wsq, wses, wsee, translate fields before calling WindClient:

```python
@router.post("/api/v1/wsd", response_model=WindResponse)
async def wsd(body: WsdRequest, request: Request) -> JSONResponse:
    resp = await _client(request).wsd(
        body.codes, translate_fields(body.fields),
        body.begin_time, body.end_time, body.options,
    )
    return _json(resp)
```

Apply same pattern to wss, wsi, wst, wsq, wses, wsee (all endpoints that have a `fields` parameter).

---

### Task 10: Create MCP server and mount on FastAPI

**Files:**
- Create: `src/wind_api_service/mcp_server.py`
- Modify: `src/wind_api_service/app.py`

**Step 1: Create mcp_server.py**

```python
"""FastMCP server — exposes WindPy as MCP tools for LLM clients."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

from fastmcp import FastMCP

from .indicators import translate_fields
from .wind_client import WindClient

logger = logging.getLogger(__name__)

# Will be set by create_mcp_server()
_wind: WindClient | None = None


def _resp_to_dict(resp) -> dict:
    """Convert WindResponse to plain dict for MCP tool return."""
    return resp.model_dump()


def create_mcp_server(wind_client: WindClient) -> FastMCP:
    """Create FastMCP server with all Wind tools, sharing the given WindClient."""
    global _wind
    _wind = wind_client

    mcp = FastMCP(
        "Wind API Service",
        instructions="Wind financial data query tools. Supports A-share stocks, bonds, funds, futures, indices, and macro-economic data.",
    )

    # -- Data tools --

    @mcp.tool()
    async def wind_wsd(
        codes: str, fields: str, begin_time: str,
        end_time: str = "", options: str = "",
    ) -> dict:
        """Query historical time series data (daily). Use for price history, daily financials, etc.

        Args:
            codes: Wind security codes, comma-separated (e.g. "600519.SH,000858.SZ")
            fields: Data fields, comma-separated. Supports Chinese names (e.g. "收盘价,涨跌幅")
            begin_time: Start date "YYYY-MM-DD" or relative "-30D"
            end_time: End date "YYYY-MM-DD" or "" for today
            options: Wind options "key=value;key=value" (e.g. "PriceAdj=F;Period=W")
        """
        return _resp_to_dict(await _wind.wsd(
            codes, translate_fields(fields), begin_time,
            end_time or None, options or None,
        ))

    @mcp.tool()
    async def wind_wss(
        codes: str, fields: str, options: str = "",
    ) -> dict:
        """Query cross-sectional snapshot data for multiple securities at a point in time.

        Args:
            codes: Wind security codes, comma-separated
            fields: Data fields, comma-separated. Supports Chinese names.
            options: Wind options (e.g. "tradeDate=20240315")
        """
        return _resp_to_dict(await _wind.wss(
            codes, translate_fields(fields), options or None,
        ))

    @mcp.tool()
    async def wind_wsi(
        codes: str, fields: str, begin_time: str, end_time: str,
        options: str = "",
    ) -> dict:
        """Query intraday minute-bar data.

        Args:
            codes: Single Wind security code
            fields: Fields like "open,high,low,close,volume"
            begin_time: "YYYY-MM-DD HH:MM:SS"
            end_time: "YYYY-MM-DD HH:MM:SS"
            options: e.g. "BarSize=5" for 5-minute bars
        """
        return _resp_to_dict(await _wind.wsi(
            codes, translate_fields(fields), begin_time, end_time, options or None,
        ))

    @mcp.tool()
    async def wind_wst(
        codes: str, fields: str, begin_time: str, end_time: str,
        options: str = "",
    ) -> dict:
        """Query tick-level data.

        Args:
            codes: Single Wind security code
            fields: Tick fields
            begin_time: "YYYY-MM-DD HH:MM:SS"
            end_time: "YYYY-MM-DD HH:MM:SS"
            options: Wind options
        """
        return _resp_to_dict(await _wind.wst(
            codes, translate_fields(fields), begin_time, end_time, options or None,
        ))

    @mcp.tool()
    async def wind_wsq(codes: str, fields: str) -> dict:
        """Query real-time quotes (only works during trading hours).

        Args:
            codes: Wind security codes, comma-separated
            fields: Real-time fields (e.g. "rt_last,rt_pct_chg,rt_vol")
        """
        return _resp_to_dict(await _wind.wsq(codes, translate_fields(fields)))

    @mcp.tool()
    async def wind_wset(table_name: str, options: str = "") -> dict:
        """Query Wind dataset (index constituents, IPO data, top shareholders, etc.).

        Args:
            table_name: Dataset name (e.g. "indexconstituent", "sectorconstituent")
            options: e.g. "date=2024-03-15;windcode=000300.SH"
        """
        return _resp_to_dict(await _wind.wset(table_name, options or None))

    @mcp.tool()
    async def wind_wses(
        sector_id: str, fields: str, begin_time: str, end_time: str,
        options: str = "",
    ) -> dict:
        """Query sector constituent time series data.

        Args:
            sector_id: Wind sector ID
            fields: Data fields
            begin_time: Start date
            end_time: End date
            options: Wind options
        """
        return _resp_to_dict(await _wind.wses(
            sector_id, translate_fields(fields), begin_time, end_time, options or None,
        ))

    @mcp.tool()
    async def wind_wsee(
        sector_id: str, fields: str, options: str = "",
    ) -> dict:
        """Query sector constituent cross-sectional data.

        Args:
            sector_id: Wind sector ID
            fields: Data fields
            options: Wind options
        """
        return _resp_to_dict(await _wind.wsee(
            sector_id, translate_fields(fields), options or None,
        ))

    @mcp.tool()
    async def wind_edb(
        codes: str, begin_time: str, end_time: str = "", options: str = "",
    ) -> dict:
        """Query macro-economic data from Wind EDB (Economic Database).

        Args:
            codes: EDB indicator codes, comma-separated (e.g. "M0001383,M0001227")
            begin_time: Start date
            end_time: End date or "" for latest
            options: Wind options
        """
        return _resp_to_dict(await _wind.edb(
            codes, begin_time, end_time or None, options or None,
        ))

    @mcp.tool()
    async def wind_tdays(
        begin_time: str, end_time: str, options: str = "",
    ) -> dict:
        """Get list of trading days in a date range.

        Args:
            begin_time: Start date "YYYY-MM-DD"
            end_time: End date "YYYY-MM-DD"
            options: e.g. "TradingCalendar=SZSE" for specific exchange
        """
        return _resp_to_dict(await _wind.tdays(begin_time, end_time, options or None))

    @mcp.tool()
    async def wind_tdaysoffset(
        offset: int, begin_time: str, options: str = "",
    ) -> dict:
        """Calculate a trading date offset from a given date.

        Args:
            offset: Number of trading days to offset (negative for past)
            begin_time: Reference date "YYYY-MM-DD"
            options: Wind options
        """
        return _resp_to_dict(await _wind.tdaysoffset(offset, begin_time, options or None))

    @mcp.tool()
    async def wind_tdayscount(
        begin_time: str, end_time: str, options: str = "",
    ) -> dict:
        """Count trading days between two dates.

        Args:
            begin_time: Start date "YYYY-MM-DD"
            end_time: End date "YYYY-MM-DD"
            options: Wind options
        """
        return _resp_to_dict(await _wind.tdayscount(begin_time, end_time, options or None))

    @mcp.tool()
    async def search_windpy_doc(query: str) -> dict:
        """Search WindPy API reference documentation by keywords.

        Args:
            query: Search keywords (space-separated for multiple)
        """
        import re
        doc_path = Path(__file__).resolve().parent.parent.parent / "docs" / "windpy_reference.md"
        if not doc_path.exists():
            return {"query": query, "results": [], "count": 0}

        text = doc_path.read_text(encoding="utf-8")
        sections = re.split(r"\n(?=#{2,3}\s)", text)
        keywords = query.lower().split()
        results = []
        for section in sections:
            lower = section.lower()
            score = sum(1 for kw in keywords if kw in lower)
            if score > 0:
                results.append({"score": score, "content": section.strip()[:500]})
        results.sort(key=lambda x: x["score"], reverse=True)
        return {"query": query, "results": results[:10], "count": len(results)}

    # -- MCP Resource --

    @mcp.resource("windpy://reference")
    async def windpy_doc_resource() -> str:
        """Full WindPy API reference documentation."""
        doc_path = Path(__file__).resolve().parent.parent.parent / "docs" / "windpy_reference.md"
        if doc_path.exists():
            return doc_path.read_text(encoding="utf-8")
        return "WindPy reference doc not found."

    return mcp
```

**Step 2: Mount MCP in app.py**

Update the lifespan in `app.py` — add MCP mounting after the `# MCP server` comment:

```python
    # MCP server
    from .mcp_server import create_mcp_server
    mcp = create_mcp_server(client)
    mcp_app = mcp.streamable_http_app()
    app.mount("/mcp", mcp_app)
    logger.info("MCP server mounted at /mcp/")
```

**Step 3: Verify**

Run: `PYTHONPATH=src python3 -c "from wind_api_service.mcp_server import create_mcp_server; print('mcp OK')"`
Expected: `mcp OK`

---

### Task 11: macOS deployment scripts

**Files:**
- Create: `config/com.wind-api-service.plist`
- Create: `scripts/manage_service.sh`

**Step 1: Create launchd plist**

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.wind-api-service</string>
    <key>ProgramArguments</key>
    <array>
        <string>/usr/bin/python3</string>
        <string>-m</string>
        <string>wind_api_service</string>
    </array>
    <key>WorkingDirectory</key>
    <string>__PROJECT_DIR__</string>
    <key>EnvironmentVariables</key>
    <dict>
        <key>PYTHONPATH</key>
        <string>__PROJECT_DIR__/src</string>
    </dict>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>StandardOutPath</key>
    <string>__HOME__/Library/Logs/wind-api-service/output.log</string>
    <key>StandardErrorPath</key>
    <string>__HOME__/Library/Logs/wind-api-service/error.log</string>
</dict>
</plist>
```

**Step 2: Create management script**

```bash
#!/usr/bin/env bash
set -euo pipefail

LABEL="com.wind-api-service"
PLIST_SRC="$(cd "$(dirname "$0")/.." && pwd)/config/${LABEL}.plist"
PLIST_DST="$HOME/Library/LaunchAgents/${LABEL}.plist"
LOG_DIR="$HOME/Library/Logs/wind-api-service"
PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"

usage() {
    echo "Usage: $0 {install|uninstall|start|stop|restart|status|logs}"
    exit 1
}

cmd_install() {
    mkdir -p "$LOG_DIR"
    sed -e "s|__PROJECT_DIR__|${PROJECT_DIR}|g" \
        -e "s|__HOME__|${HOME}|g" \
        "$PLIST_SRC" > "$PLIST_DST"
    launchctl load "$PLIST_DST"
    echo "Installed and loaded $LABEL"
}

cmd_uninstall() {
    launchctl unload "$PLIST_DST" 2>/dev/null || true
    rm -f "$PLIST_DST"
    echo "Uninstalled $LABEL"
}

cmd_start()   { launchctl start "$LABEL"; echo "Started $LABEL"; }
cmd_stop()    { launchctl stop "$LABEL"; echo "Stopped $LABEL"; }
cmd_restart() { cmd_stop; sleep 1; cmd_start; }
cmd_status()  { launchctl list | grep "$LABEL" || echo "$LABEL not loaded"; }
cmd_logs()    { tail -f "$LOG_DIR/output.log" "$LOG_DIR/error.log"; }

case "${1:-}" in
    install)   cmd_install ;;
    uninstall) cmd_uninstall ;;
    start)     cmd_start ;;
    stop)      cmd_stop ;;
    restart)   cmd_restart ;;
    status)    cmd_status ;;
    logs)      cmd_logs ;;
    *)         usage ;;
esac
```

---

### Task 12: Update README

**Files:**
- Modify: `README.md`

**Step 1: Update README**

Key sections to add/update:
- Project description: "REST + MCP 双协议 Wind 数据服务"
- Version: 0.2.0
- Features list: add MCP, trading calendar, keepalive, Chinese indicators, doc search
- API reference: add tdays/tdaysoffset/tdayscount + doc search endpoints
- MCP section: client configuration for Cherry Studio / Cursor / Claude Code
- Deployment section: launchd service management
- Chinese indicator support with examples

---

## Execution Order

Tasks 1-3 are independent (deps, errors, indicators).
Task 4 depends on Task 2 (error codes used in tdays parsers).
Task 5 depends on Tasks 3-4 (routes use indicators + tdays models).
Task 6 is independent.
Task 7 is independent.
Task 8 is independent.
Task 9 depends on Task 3 (uses translate_fields).
Task 10 depends on Tasks 3-4 (MCP tools use indicators + tdays).
Task 11 is independent.
Task 12 depends on all others (documents everything).

Recommended parallel groups:
1. Tasks 1, 2, 3, 6, 7, 8, 11 (all independent)
2. Task 4 (after 2)
3. Tasks 5, 9, 10 (after 3, 4)
4. Task 12 (last)
