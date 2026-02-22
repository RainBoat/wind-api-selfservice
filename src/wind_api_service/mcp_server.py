"""FastMCP server — exposes WindPy as MCP tools for LLM clients."""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Optional

from fastmcp import FastMCP

from .indicators import translate_fields
from .wind_client import WindClient

logger = logging.getLogger(__name__)

_wind: WindClient | None = None


def _resp(resp) -> dict:
    return resp.model_dump()


def create_mcp_server(wind_client: WindClient) -> FastMCP:
    """Create FastMCP server with all Wind tools, sharing the given WindClient."""
    global _wind
    _wind = wind_client

    mcp = FastMCP(
        "Wind API Service",
        instructions=(
            "Wind financial data query tools for A-share stocks, bonds, funds, "
            "futures, indices, and macro-economic data. "
            "Field names support both English Wind codes and Chinese names."
        ),
    )

    # -- Data tools --

    @mcp.tool()
    async def wind_wsd(
        codes: str, fields: str, begin_time: str,
        end_time: str = "", options: str = "",
    ) -> dict:
        """Query historical time series data (daily frequency).

        Args:
            codes: Wind codes, comma-separated (e.g. "600519.SH,000858.SZ")
            fields: Data fields, supports Chinese (e.g. "收盘价,涨跌幅") or English ("close,pct_chg")
            begin_time: Start date "YYYY-MM-DD" or relative "-30D"
            end_time: End date "YYYY-MM-DD" or "" for today
            options: "key=value;key=value" (e.g. "PriceAdj=F;Period=W")
        """
        return _resp(await _wind.wsd(
            codes, translate_fields(fields), begin_time,
            end_time or None, options or None,
        ))

    @mcp.tool()
    async def wind_wss(
        codes: str, fields: str, options: str = "",
    ) -> dict:
        """Query cross-sectional snapshot for multiple securities at one point in time.

        Args:
            codes: Wind codes, comma-separated
            fields: Data fields (Chinese or English)
            options: e.g. "tradeDate=20240315;rptDate=20231231"
        """
        return _resp(await _wind.wss(
            codes, translate_fields(fields), options or None,
        ))

    @mcp.tool()
    async def wind_wsi(
        codes: str, fields: str, begin_time: str, end_time: str,
        options: str = "",
    ) -> dict:
        """Query intraday minute-bar data.

        Args:
            codes: Single Wind code
            fields: e.g. "open,high,low,close,volume"
            begin_time: "YYYY-MM-DD HH:MM:SS"
            end_time: "YYYY-MM-DD HH:MM:SS"
            options: e.g. "BarSize=5" for 5-min bars
        """
        return _resp(await _wind.wsi(
            codes, translate_fields(fields), begin_time, end_time, options or None,
        ))

    @mcp.tool()
    async def wind_wst(
        codes: str, fields: str, begin_time: str, end_time: str,
        options: str = "",
    ) -> dict:
        """Query tick-level transaction data.

        Args:
            codes: Single Wind code
            fields: Tick fields
            begin_time: "YYYY-MM-DD HH:MM:SS"
            end_time: "YYYY-MM-DD HH:MM:SS"
            options: Wind options
        """
        return _resp(await _wind.wst(
            codes, translate_fields(fields), begin_time, end_time, options or None,
        ))

    @mcp.tool()
    async def wind_wsq(codes: str, fields: str) -> dict:
        """Query real-time quotes (trading hours only).

        Args:
            codes: Wind codes, comma-separated
            fields: e.g. "rt_last,rt_pct_chg,rt_vol"
        """
        return _resp(await _wind.wsq(codes, translate_fields(fields)))

    @mcp.tool()
    async def wind_wset(table_name: str, options: str = "") -> dict:
        """Query Wind dataset (index constituents, IPO data, top shareholders, etc.).

        Args:
            table_name: e.g. "indexconstituent", "sectorconstituent"
            options: e.g. "date=2024-03-15;windcode=000300.SH"
        """
        return _resp(await _wind.wset(table_name, options or None))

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
        return _resp(await _wind.wses(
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
        return _resp(await _wind.wsee(
            sector_id, translate_fields(fields), options or None,
        ))

    @mcp.tool()
    async def wind_edb(
        codes: str, begin_time: str, end_time: str = "", options: str = "",
    ) -> dict:
        """Query macro-economic data from Wind EDB.

        Args:
            codes: EDB codes, comma-separated (e.g. "M0001383" for GDP YoY)
            begin_time: Start date
            end_time: End date or "" for latest
            options: Wind options
        """
        return _resp(await _wind.edb(
            codes, begin_time, end_time or None, options or None,
        ))

    @mcp.tool()
    async def wind_tdays(
        begin_time: str, end_time: str, options: str = "",
    ) -> dict:
        """Get list of trading days in a date range.

        Args:
            begin_time: "YYYY-MM-DD"
            end_time: "YYYY-MM-DD"
            options: e.g. "TradingCalendar=SZSE"
        """
        return _resp(await _wind.tdays(begin_time, end_time, options or None))

    @mcp.tool()
    async def wind_tdaysoffset(
        offset: int, begin_time: str, options: str = "",
    ) -> dict:
        """Calculate a trading date offset from a given date.

        Args:
            offset: Trading days to offset (negative for past)
            begin_time: Reference date "YYYY-MM-DD"
            options: Wind options
        """
        return _resp(await _wind.tdaysoffset(offset, begin_time, options or None))

    @mcp.tool()
    async def wind_tdayscount(
        begin_time: str, end_time: str, options: str = "",
    ) -> dict:
        """Count trading days between two dates.

        Args:
            begin_time: "YYYY-MM-DD"
            end_time: "YYYY-MM-DD"
            options: Wind options
        """
        return _resp(await _wind.tdayscount(begin_time, end_time, options or None))

    @mcp.tool()
    async def search_windpy_doc(query: str) -> dict:
        """Search WindPy API reference documentation by keywords.

        Args:
            query: Search keywords (space-separated for multiple)
        """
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
