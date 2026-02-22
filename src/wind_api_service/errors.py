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
