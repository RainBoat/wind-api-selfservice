"""WindPy wrapper — connection lifecycle, serial execution, DataFrame→JSON.

Key design:
- asyncio.Lock ensures one coroutine at a time enters Wind calls
- Wind calls run synchronously on the main thread (WindPy requirement)
- All public methods return WindResponse-compatible dicts
"""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any, Optional

import pandas as pd

from .errors import resolve_wind_error
from .models import WindResponse

logger = logging.getLogger(__name__)


def _wind_data_to_df(result: Any) -> pd.DataFrame | None:
    """Convert a WindData object to a DataFrame, if possible."""
    if hasattr(result, "Data") and hasattr(result, "Fields") and hasattr(result, "Times"):
        if result.Times and result.Fields and result.Data:
            df = pd.DataFrame(result.Data, index=result.Fields, columns=result.Times).T
            df.index.name = "date"
            return df
    return None


def _df_to_records(df: pd.DataFrame) -> tuple[list[dict], list[str]]:
    """Convert DataFrame to (records, columns)."""
    import datetime
    import math
    df = df.reset_index()
    df.columns = [str(c) for c in df.columns]
    records = df.to_dict(orient="records")
    for row in records:
        for k, v in row.items():
            if isinstance(v, (pd.Timestamp, datetime.date, datetime.datetime)):
                row[k] = v.isoformat()
            elif isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
                row[k] = None
            elif hasattr(v, "item"):  # numpy scalar
                val = v.item()
                if isinstance(val, float) and (math.isnan(val) or math.isinf(val)):
                    row[k] = None
                else:
                    row[k] = val
    return records, list(df.columns)


class WindClient:
    """Async wrapper around WindPy (all Wind calls on main thread)."""

    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self._w: Any = None  # WindPy module-level w object
        self._start_time: float = 0.0

    # ------------------------------------------------------------------
    # Connection lifecycle
    # ------------------------------------------------------------------

    async def connect(self) -> None:
        from WindPy import w
        self._w = w
        if not w.isconnected():
            result = w.start()
            if result.ErrorCode != 0:
                raise RuntimeError(
                    f"w.start() failed: ErrorCode={result.ErrorCode}"
                )
        self._start_time = time.time()
        logger.info("Wind connection established")

    async def disconnect(self) -> None:
        if self._w and self._w.isconnected():
            self._w.stop()
            logger.info("Wind connection closed")

    async def reconnect(self) -> None:
        await self.disconnect()
        await self.connect()

    def is_connected(self) -> bool:
        return bool(self._w and self._w.isconnected())

    @property
    def uptime(self) -> float:
        if self._start_time == 0:
            return 0.0
        return time.time() - self._start_time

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

    # ------------------------------------------------------------------
    # Generic serial executor
    # ------------------------------------------------------------------

    async def _call(self, fn_name: str, *args: Any, **kwargs: Any) -> WindResponse:
        """Acquire lock → run Wind call synchronously → parse result."""
        try:
            async with self._lock:
                fn = getattr(self._w, fn_name)
                raw = fn(*args, **kwargs)
            return self._parse_result(raw)
        except Exception:
            logger.exception("Wind call %s failed", fn_name)
            raise

    def _parse_result(self, raw: Any) -> WindResponse:
        """Parse WindData or (ErrorCode, DataFrame) into WindResponse."""
        # Handle (ErrorCode, DataFrame) tuple from usedf=True
        if isinstance(raw, tuple) and len(raw) == 2:
            err, data = raw
            if isinstance(err, (int, float)):
                if int(err) != 0:
                    http_status, msg = resolve_wind_error(int(err))
                    return WindResponse(error_code=int(err), error_message=msg)
                if isinstance(data, pd.DataFrame):
                    # Preserve meaningful index name: datetime→"date", else keep as-is
                    if data.index.name is None or data.index.name == "":
                        if len(data.index) > 0 and hasattr(data.index[0], "strftime"):
                            data.index.name = "date"
                    records, cols = _df_to_records(data)
                    return WindResponse(
                        data=records, columns=cols, row_count=len(records)
                    )

        # Handle WindData object
        if hasattr(raw, "ErrorCode"):
            if raw.ErrorCode != 0:
                _, msg = resolve_wind_error(raw.ErrorCode)
                return WindResponse(
                    error_code=raw.ErrorCode, error_message=msg
                )
            df = _wind_data_to_df(raw)
            if df is not None:
                records, cols = _df_to_records(df)
                return WindResponse(
                    data=records, columns=cols, row_count=len(records)
                )

        # Fallback — return empty success
        return WindResponse()

    # ------------------------------------------------------------------
    # Public API methods (one per Wind function)
    # ------------------------------------------------------------------

    async def wsd(
        self, codes: str, fields: str, begin_time: str,
        end_time: Optional[str] = None, options: Optional[str] = None,
    ) -> WindResponse:
        args: list[Any] = [codes, fields, begin_time]
        if end_time is not None:
            args.append(end_time)
        if options:
            args.append(options)
        return await self._call("wsd", *args, usedf=True)

    async def wss(
        self, codes: str, fields: str, options: Optional[str] = None,
    ) -> WindResponse:
        args: list[Any] = [codes, fields]
        if options:
            args.append(options)
        return await self._call("wss", *args, usedf=True)

    async def wsi(
        self, codes: str, fields: str, begin_time: str, end_time: str,
        options: Optional[str] = None,
    ) -> WindResponse:
        args: list[Any] = [codes, fields, begin_time, end_time]
        if options:
            args.append(options)
        return await self._call("wsi", *args, usedf=True)

    async def wst(
        self, codes: str, fields: str, begin_time: str, end_time: str,
        options: Optional[str] = None,
    ) -> WindResponse:
        args: list[Any] = [codes, fields, begin_time, end_time]
        if options:
            args.append(options)
        return await self._call("wst", *args, usedf=True)

    async def wsq(self, codes: str, fields: str) -> WindResponse:
        return await self._call("wsq", codes, fields, usedf=True)

    async def wset(
        self, table_name: str, options: Optional[str] = None,
    ) -> WindResponse:
        args: list[Any] = [table_name]
        if options:
            args.append(options)
        return await self._call("wset", *args, usedf=True)

    async def wses(
        self, sector_id: str, fields: str, begin_time: str, end_time: str,
        options: Optional[str] = None,
    ) -> WindResponse:
        args: list[Any] = [sector_id, fields, begin_time, end_time]
        if options:
            args.append(options)
        return await self._call("wses", *args, usedf=True)

    async def wsee(
        self, sector_id: str, fields: str, options: Optional[str] = None,
    ) -> WindResponse:
        args: list[Any] = [sector_id, fields]
        if options:
            args.append(options)
        return await self._call("wsee", *args, usedf=True)

    async def edb(
        self, codes: str, begin_time: str,
        end_time: Optional[str] = None, options: Optional[str] = None,
    ) -> WindResponse:
        args: list[Any] = [codes, begin_time]
        if end_time is not None:
            args.append(end_time)
        if options:
            args.append(options)
        return await self._call("edb", *args, usedf=True)

    async def query(self, expr: str) -> WindResponse:
        """Execute a raw WindPy expression (e.g. w.wsd(..., usedf=True))."""
        import numpy as np
        async with self._lock:
            ns: dict[str, Any] = {
                "w": self._w, "pd": pd, "np": np, "__builtins__": __builtins__,
            }
            raw = eval(expr, ns)  # noqa: S307
        return self._parse_result(raw)

    # ------------------------------------------------------------------
    # Trading calendar
    # ------------------------------------------------------------------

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
