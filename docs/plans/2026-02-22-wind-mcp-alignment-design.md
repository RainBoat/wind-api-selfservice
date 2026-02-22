# 设计文档: wind-api-service 完整对齐 + 超越 wind-mcp

> 日期: 2026-02-22
> 版本: 0.1.0 → 0.2.0
> 参考: https://github.com/abuttoncc/wind-mcp

## 背景

参考 `abuttoncc/wind-mcp` 项目（MCP 协议封装 WindPy），对现有 `wind-api-service` 进行功能补充，实现 REST + MCP 双协议服务，全面超越参考项目。

### 对比总结

| 特性 | wind-mcp | 我们（现状） | 我们（目标） |
|------|----------|-------------|-------------|
| 协议 | MCP only | REST only | REST + MCP |
| Wind 数据函数 | 3 (wsd/wss/wses) | 9 | 12 (+tdays/tdaysoffset/tdayscount) |
| 交易日历 | 3 工具 | 无 | 3 端点 + 3 MCP 工具 |
| 连接保活 | 60s 守护线程 | 无 | 60s asyncio 任务 |
| 数据序列化 | 原始透传 | 完善 (datetime/NaN/Inf) | 不变（已优于参考） |
| 文档搜索 | 关键词匹配 | 无 | 多关键词 + 排序 |
| 中文指标 | 16 个（死代码） | 无 | ~50 个（实际生效） |
| 错误码映射 | 无 | 7 个 | 12 个 |
| 部署 | launchd | 无 | launchd + 管理脚本 |

## 方案: 统一进程双协议

单进程同时提供 REST (`/api/v1/*`) 和 MCP (`/mcp/`)，共享同一个 WindClient 实例。

理由：Wind 终端通常只支持一个连接，共享最优。

## 设计详情

### 1. 新增 Wind 函数

**交易日历 3 个端点：**
- `POST /api/v1/tdays` — 交易日列表 (beginTime, endTime, options)
- `POST /api/v1/tdaysoffset` — 交易日偏移 (offset, beginTime, options)
- `POST /api/v1/tdayscount` — 交易日计数 (beginTime, endTime, options)

返回结构不同于 wsd/wss（非 DataFrame），在 WindClient 中单独处理：
- tdays → 日期列表
- tdaysoffset → 单个日期
- tdayscount → 整数

统一包装为 WindResponse 格式。

### 2. 连接保活

- 在 `app.py` lifespan 中启动 asyncio 后台任务
- 每 60 秒检查 `w.isconnected()`
- 断连时尝试一次自动重连，设 `_auto_reconnect_attempted` 标志防止循环
- 重连成功重置标志；失败仅 log warning
- 间隔可通过 `WIND_API_KEEPALIVE_INTERVAL` 环境变量配置

### 3. MCP 协议支持

**新增 `mcp_server.py`：**
- 使用 FastMCP 注册 13 个工具（12 数据函数 + 1 文档搜索）
- 工厂函数 `create_mcp_server(wind_client: WindClient)` 接收共享客户端
- MCP 资源: `resource://windpy-doc`
- MCP 提示: `prompt://windpy-usage`

**挂载方式：**
- `app.py` 中 lifespan 创建 WindClient 后传入 MCP server
- MCP server 作为 ASGI sub-app 挂载到 FastAPI `/mcp/` 路径

**MCP 工具列表（13 个，超越 wind-mcp 的 8 个）：**
wind_wsd, wind_wss, wind_wsi, wind_wst, wind_wsq, wind_wset, wind_wses, wind_wsee, wind_edb, wind_tdays, wind_tdaysoffset, wind_tdayscount, search_windpy_doc

### 4. 文档搜索

- 新增 `docs/windpy_reference.md`（WindPy API 参考）
- 搜索逻辑：按关键词匹配段落，返回相关片段
- REST: `GET /api/v1/doc/search?q=xxx`
- MCP: `search_windpy_doc` 工具
- 改进：支持多关键词、匹配度排序

### 5. 中文指标翻译

- 新增 `indicators.py`，~50 个高频中文→英文映射
- 覆盖：行情、估值、财务、现金流
- wsd/wss 等端点自动翻译 fields 中的中文
- 不认识的中文名原样保留

### 6. 错误处理增强

新增 4 个错误码：
- -40522006 → 400 数据集查询失败
- -40522007 → 400 字段不适用
- -40521001 → 429 请求频率过高
- -40520005 → 413 数据量超限

### 7. Health 端点增强

```json
{
  "status": "connected",
  "uptime_seconds": 3600.5,
  "version": "0.2.0",
  "wind_functions": ["wsd","wss",...,"tdayscount"],
  "mcp_endpoint": "/mcp/"
}
```

### 8. macOS 部署

- `config/com.wind-api-service.plist` — launchd 配置
- `scripts/manage_service.sh` — install/uninstall/start/stop/restart/status/logs
- 日志: `~/Library/Logs/wind-api-service/`

## 文件变更清单

```
修改:
  src/wind_api_service/__main__.py    — 版本号
  src/wind_api_service/app.py         — 挂载 MCP, 启动保活
  src/wind_api_service/config.py      — keepalive_interval
  src/wind_api_service/errors.py      — +4 错误码
  src/wind_api_service/models.py      — +3 请求模型
  src/wind_api_service/routes.py      — +3 交易日历端点 + 文档搜索
  src/wind_api_service/wind_client.py — +3 函数 + 保活逻辑
  pyproject.toml                      — +fastmcp, 版本 0.2.0
  README.md                           — MCP/部署/API 列表

新增:
  src/wind_api_service/mcp_server.py  — FastMCP 工具注册
  src/wind_api_service/indicators.py  — 中文指标翻译
  docs/windpy_reference.md            — WindPy API 参考文档
  config/com.wind-api-service.plist   — launchd 配置
  scripts/manage_service.sh           — 服务管理脚本
```

## 依赖变更

```toml
"fastmcp>=2.0.0",
```
