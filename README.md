# Wind API Service

REST + MCP 双协议服务，将 WindPy（万得金融终端 Python API）的 12 个数据查询函数暴露为标准 JSON 接口和 MCP 工具。支持 LLM 客户端（Cherry Studio / Cursor / Claude Code）通过 MCP 协议原生调用，也支持传统 HTTP REST 调用。

## 特性

- **双协议**：REST API (`/api/v1/*`) + MCP (`/mcp/`) 同进程共享 Wind 连接
- **12 个 Wind 函数**：wsd / wss / wsi / wst / wsq / wset / wses / wsee / edb / tdays / tdaysoffset / tdayscount
- **可靠输出**：所有数据查询使用 `usedf=True`，返回结构化 DataFrame
- **中文指标名**：自动翻译 ~50 个高频中文字段名（如 `收盘价` → `close`）
- **连接保活**：后台 60s 心跳检测 + 一次性自动重连
- **文档搜索**：内置 WindPy API 参考文档，支持关键词搜索
- **macOS 部署**：launchd 服务管理脚本

## 前置条件

- macOS 宿主机已安装 Wind 金融终端，且已启动并登录
- Python 3.12+（推荐通过 Homebrew 安装）
- WindPy 已安装（随 Wind 终端安装，路径通常为 `~/Library/Python/3.9/lib/python/site-packages/`）

## 安装与启动

```bash
cd /path/to/wind-api-service

# 创建虚拟环境并安装依赖
uv venv --python 3.12
uv sync

# 如果 WindPy 在系统 Python 中，需要添加 .pth 文件
echo "~/Library/Python/3.9/lib/python/site-packages" > .venv/lib/python3.12/site-packages/windpy.pth

# 启动服务
PYTHONPATH=src .venv/bin/python3 -m wind_api_service
# REST API: http://localhost:18888/api/v1/
# MCP 端点: http://localhost:18888/mcp/
# API 文档: http://localhost:18888/docs
```

## 配置

通过环境变量覆盖，前缀 `WIND_API_`：

| 环境变量 | 默认值 | 说明 |
|---|---|---|
| `WIND_API_HOST` | `0.0.0.0` | 绑定地址 |
| `WIND_API_PORT` | `18888` | 监听端口 |
| `WIND_API_LOG_LEVEL` | `info` | 日志级别 |
| `WIND_API_KEEPALIVE_INTERVAL` | `60` | 心跳间隔（秒），0 禁用 |

---

## REST API 参考

**Base URL**: `http://localhost:18888`

所有数据端点均为 `POST`，请求体为 JSON。

### 统一响应格式

**wsd 时间序列**（index 为日期）：

```json
{
  "error_code": 0,
  "error_message": null,
  "data": [
    {"date": "2023-12-29", "TOT_OPER_REV": 409218000000.0},
    {"date": "2024-12-31", "TOT_OPER_REV": 362012554000.0}
  ],
  "columns": ["date", "TOT_OPER_REV"],
  "row_count": 2
}
```

**wss 截面**（index 为证券代码）：

```json
{
  "error_code": 0,
  "error_message": null,
  "data": [
    {"index": "300750.SZ", "TOT_OPER_REV": 362012554000.0},
    {"index": "600519.SH", "TOT_OPER_REV": 174144069958.25}
  ],
  "columns": ["index", "TOT_OPER_REV"],
  "row_count": 2
}
```

### 标准查询框架

#### 财务报表（wsd 时间序列）

```json
{
  "codes": "300750.SZ",
  "fields": "tot_oper_rev,opprofit,np_belongto_parcomsh",
  "begin_time": "2023-12-30",
  "end_time": "2024-12-31",
  "options": "unit=1;rptType=1;Period=Y"
}
```

options 说明：
- `unit=1` — 单位：元
- `rptType=1` — 合并报表（`rptType=2` 母公司报表）
- `Period=Y` — 年报（`Period=Q` 季报，`Period=S` 半年报）

#### 财务报表（wss 截面）

```json
{
  "codes": "300750.SZ,600519.SH",
  "fields": "tot_oper_rev,opprofit,np_belongto_parcomsh",
  "options": "unit=1;rptDate=20241231;rptType=1;"
}
```

#### 行情数据

```json
{
  "codes": "300750.SZ",
  "fields": "close,open,high,low,volume,amt",
  "begin_time": "2025-01-01",
  "end_time": "2025-01-31",
  "options": "PriceAdj=F"
}
```

options 说明：
- `PriceAdj=F` — 前复权，`PriceAdj=B` 后复权，`PriceAdj=U` 不复权

#### 估值指标（wss）

```json
{
  "codes": "300750.SZ",
  "fields": "pe_ttm,pb_lf,ps_ttm,val_mv",
  "options": "tradeDate=20250221"
}
```

### 数据端点

| 端点 | 说明 | 关键参数 |
|------|------|----------|
| `POST /api/v1/wsd` | 日频时间序列 | codes, fields, begin_time, end_time, options |
| `POST /api/v1/wss` | 截面快照 | codes, fields, options |
| `POST /api/v1/wsi` | 分钟 K 线 | codes, fields, begin_time, end_time, options |
| `POST /api/v1/wst` | Tick 数据 | codes, fields, begin_time, end_time, options |
| `POST /api/v1/wsq` | 实时行情 | codes, fields |
| `POST /api/v1/wset` | 数据集 | table_name, options |
| `POST /api/v1/wses` | 板块时间序列 | sector_id, fields, begin_time, end_time, options |
| `POST /api/v1/wsee` | 板块截面 | sector_id, fields, options |
| `POST /api/v1/edb` | 宏观经济 | codes, begin_time, end_time, options |
| `POST /api/v1/query` | 通用表达式 | expr |

### 交易日历端点

| 端点 | 说明 | 关键参数 |
|------|------|----------|
| `POST /api/v1/tdays` | 交易日列表 | begin_time, end_time, options |
| `POST /api/v1/tdaysoffset` | 交易日偏移 | offset, begin_time, options |
| `POST /api/v1/tdayscount` | 交易日计数 | begin_time, end_time, options |

### 管理端点

| 端点 | 说明 |
|------|------|
| `GET /health` | 健康检查（含版本、可用函数列表、MCP 端点） |
| `POST /api/v1/reconnect` | 强制重连 Wind 终端 |
| `GET /api/v1/doc/search?q=关键词` | 搜索 WindPy API 文档 |

### 错误码映射

| Wind ErrorCode | HTTP | 含义 |
|---|---|---|
| `0` | `200` | 成功 |
| `-40520005` | `413` | 数据量超限 |
| `-40520007` | `400` | 无效的 Wind 代码 |
| `-40520008` | `400` | 无效的指标名 |
| `-40520009` | `400` | 无效的日期参数 |
| `-40520010` | `400` | 无效的参数 |
| `-40521001` | `429` | 请求频率过高 |
| `-40522000` | `403` | 无数据权限 |
| `-40522006` | `400` | 数据集查询失败 |
| `-40522007` | `400` | 字段不适用 |
| `-40520000` | `503` | Wind 终端未登录 |
| `-40521000` | `502` | Wind 网络故障 |
| `-40520004` | `504` | 查询超时 |

---

## MCP 客户端配置

### Cherry Studio / Cursor

```json
{
  "mcpServers": {
    "wind": {
      "url": "http://localhost:18888/mcp/"
    }
  }
}
```

### Claude Code

在 `.claude/settings.json` 中添加：
```json
{
  "mcpServers": {
    "wind": {
      "type": "url",
      "url": "http://localhost:18888/mcp/"
    }
  }
}
```

### MCP 工具列表（13 个）

| 工具 | 说明 |
|------|------|
| `wind_wsd` | 历史时间序列（日频） |
| `wind_wss` | 多证券截面快照 |
| `wind_wsi` | 分钟 K 线 |
| `wind_wst` | 逐笔 Tick 数据 |
| `wind_wsq` | 实时行情（交易时间） |
| `wind_wset` | 数据集（成分股、IPO 等） |
| `wind_wses` | 板块时间序列 |
| `wind_wsee` | 板块截面数据 |
| `wind_edb` | 宏观经济数据库 |
| `wind_tdays` | 交易日列表 |
| `wind_tdaysoffset` | 交易日偏移 |
| `wind_tdayscount` | 交易日计数 |
| `search_windpy_doc` | 搜索 WindPy API 文档 |

---

## 财务报表查询

详见 [FINANCIAL_STATEMENTS.md](./FINANCIAL_STATEMENTS.md)，包含：

- **利润表**：34 个可用字段（含 `opprofit`、`taxes_surcharges_ops`、`np_belongto_parcomsh`）
- **资产负债表**：~180 个可用字段（含金融/保险行业专用）
- **现金流量表**：21 个可用字段

---

## macOS 服务管理

```bash
# 安装为 launchd 服务（开机自启）
./scripts/manage_service.sh install

# 管理命令
./scripts/manage_service.sh status    # 查看状态
./scripts/manage_service.sh logs      # 查看日志
./scripts/manage_service.sh restart   # 重启
./scripts/manage_service.sh stop      # 停止
./scripts/manage_service.sh uninstall # 卸载
```

日志位置：`~/Library/Logs/wind-api-service/`

---

## 架构说明

```
HTTP 请求 → FastAPI 路由 → asyncio.Lock → 主线程同步 WindPy 调用 → JSON 响应
MCP 请求 → FastMCP /mcp/ → 共享 WindClient → 同上
```

- **主线程约束**：WindPy 要求所有调用必须在主线程执行
- **串行保护**：`asyncio.Lock` 保证同一时刻只有一个 Wind 调用
- **DataFrame 输出**：所有数据查询使用 `usedf=True`，返回 `(ErrorCode, DataFrame)` 元组
- **连接保活**：后台 asyncio 任务每 60s 检测连接，断连时尝试一次自动重连
- **数据序列化**：`datetime.date`/`Timestamp` → ISO 格式，`NaN`/`Inf` → `null`

## 项目结构

```
wind-api-service/
├── pyproject.toml
├── README.md
├── FINANCIAL_STATEMENTS.md          # 三张财务报表查询模板
├── docs/
│   ├── windpy_reference.md          # WindPy API 参考（供文档搜索）
│   └── plans/                       # 设计文档
├── config/
│   └── com.wind-api-service.plist   # macOS launchd 配置
├── scripts/
│   └── manage_service.sh            # 服务管理脚本
└── src/wind_api_service/
    ├── __init__.py
    ├── __main__.py                  # uvicorn 启动入口
    ├── app.py                       # FastAPI factory + lifespan + MCP 挂载
    ├── config.py                    # 配置（环境变量）
    ├── models.py                    # Pydantic 请求/响应模型
    ├── errors.py                    # Wind 错误码映射（12 个）
    ├── indicators.py                # 中文指标名翻译（~50 个）
    ├── mcp_server.py                # FastMCP 工具注册（13 个）
    ├── wind_client.py               # WindPy 封装 + 保活
    └── routes.py                    # REST 路由（16 个端点）
```

## 远程访问

可通过内网穿透工具（如 cpolar、frp）将本地服务暴露给外网，或将服务部署在已安装 Wind 终端的机器上供远程调用。
