# WindPy API 参考文档

> 本文档供文档搜索工具和 MCP 资源使用。覆盖 wind-api-service 支持的全部 12 个 Wind 函数。

---

## 函数概览

| 函数 | 端点 | 说明 |
|------|------|------|
| wsd | `/api/v1/wsd` | 历史时间序列（日频） |
| wss | `/api/v1/wss` | 多证券截面快照 |
| wsi | `/api/v1/wsi` | 分钟 K 线 |
| wst | `/api/v1/wst` | 逐笔 Tick 数据 |
| wsq | `/api/v1/wsq` | 实时行情 |
| wset | `/api/v1/wset` | 数据集查询 |
| wses | `/api/v1/wses` | 板块时间序列 |
| wsee | `/api/v1/wsee` | 板块截面数据 |
| edb | `/api/v1/edb` | 宏观经济数据库 |
| tdays | `/api/v1/tdays` | 交易日列表 |
| tdaysoffset | `/api/v1/tdaysoffset` | 交易日偏移 |
| tdayscount | `/api/v1/tdayscount` | 交易日计数 |

---

## wsd 历史时间序列

获取证券在时间区间内的日频数据。

**签名**: `w.wsd(codes, fields, beginTime, endTime, options)`

**参数**:
- `codes`: Wind 代码，逗号分隔（如 `"600519.SH,000858.SZ"`）
- `fields`: 指标名，逗号分隔（如 `"close,volume,pct_chg"`）
- `begin_time`: 起始日期 `"YYYY-MM-DD"` 或相对日期 `"-30D"`
- `end_time`: 结束日期，默认当天
- `options`: 选项参数 `"key=value;key=value"`

**常用 options**:
- `PriceAdj=F` — 前复权，`B` 后复权，`U` 不复权
- `Period=D` — 日频（默认），`W` 周频，`M` 月频，`Y` 年频
- `Days=Alldays` — 包含非交易日，`Weekdays` 仅工作日，`Trading` 仅交易日
- `Fill=Previous` — 非交易日用前值填充，`Blank` 留空
- `rptType=1` — 合并报表，`2` 母公司报表

**示例**:
```json
{
  "codes": "600519.SH",
  "fields": "close,volume",
  "begin_time": "-30D",
  "options": "PriceAdj=F"
}
```

**财务数据示例**:
```json
{
  "codes": "300750.SZ",
  "fields": "tot_oper_rev,net_profit_is,roe_ttm2",
  "begin_time": "2019-12-31",
  "end_time": "2024-12-31",
  "options": "Period=Y;Days=Alldays;rptType=1"
}
```

---

## wss 截面数据

获取多只证券在同一时点的截面数据。

**签名**: `w.wss(codes, fields, options)`

**参数**:
- `codes`: Wind 代码
- `fields`: 指标名
- `options`: 如 `"tradeDate=20240315;rptDate=20231231"`

**常用 options**:
- `tradeDate=YYYYMMDD` — 指定交易日
- `rptDate=YYYYMMDD` — 指定报告期

**示例**:
```json
{
  "codes": "600519.SH,000858.SZ,000568.SZ",
  "fields": "sec_name,pe_ttm,pb_lf,roe_ttm2",
  "options": "tradeDate=20240315"
}
```

---

## wsi 分钟K线

获取日内分钟级行情数据。

**签名**: `w.wsi(codes, fields, beginTime, endTime, options)`

**常用 options**:
- `BarSize=1` — 1 分钟（默认），`5` 五分钟，`15`，`30`，`60`

**示例**:
```json
{
  "codes": "000001.SZ",
  "fields": "open,high,low,close,volume",
  "begin_time": "2024-03-15 09:30:00",
  "end_time": "2024-03-15 15:00:00",
  "options": "BarSize=5"
}
```

---

## wst 逐笔数据

获取 Tick 级逐笔成交数据。

**签名**: `w.wst(codes, fields, beginTime, endTime, options)`

**示例**:
```json
{
  "codes": "600519.SH",
  "fields": "last,volume,amt,bid1,ask1",
  "begin_time": "2024-03-15 09:30:00",
  "end_time": "2024-03-15 10:00:00"
}
```

---

## wsq 实时行情

获取证券当前实时行情。仅交易时间有效，非交易时间返回收盘数据。

**签名**: `w.wsq(codes, fields)`

**常用字段**: `rt_last`（最新价）、`rt_pct_chg`（涨跌幅）、`rt_vol`（成交量）、`rt_amt`（成交额）、`rt_bid1`/`rt_ask1`

**示例**:
```json
{
  "codes": "600519.SH,000001.SZ",
  "fields": "rt_last,rt_pct_chg,rt_vol"
}
```

---

## wset 数据集查询

获取 Wind 预定义数据集。

**签名**: `w.wset(tableName, options)`

**常用数据集**:
- `indexconstituent` — 指数成分股
- `sectorconstituent` — 板块成分股
- `top10shareholders` — 十大股东
- `top10floatholders` — 十大流通股东

**示例**:
```json
{
  "table_name": "indexconstituent",
  "options": "date=2024-03-15;windcode=000300.SH"
}
```

---

## wses 板块时间序列

获取板块在时间区间内的日频数据。

**签名**: `w.wses(sectorId, fields, beginTime, endTime, options)`

**示例**:
```json
{
  "sector_id": "a001010100000000",
  "fields": "close,pe_ttm",
  "begin_time": "2024-01-01",
  "end_time": "2024-03-31"
}
```

---

## wsee 板块截面数据

获取板块内所有成分股的截面数据。

**签名**: `w.wsee(sectorId, fields, options)`

**示例**:
```json
{
  "sector_id": "a001010100000000",
  "fields": "sec_name,close,pe_ttm,pb_lf"
}
```

---

## edb 宏观经济数据库

获取 Wind EDB 宏观经济指标。

**签名**: `w.edb(codes, beginTime, endTime, options)`

**常用 EDB 指标代码**:
- `M0001383` — GDP 当季同比
- `M0001227` — CPI 当月同比
- `M0001394` — CPI 累计同比
- `M0001385` — PPI 当月同比
- `M0017126` — PMI 制造业
- `M0001385` — PPI
- `M0009808` — M2 同比
- `M0009809` — M1 同比
- `M0041653` — 社融存量同比

**示例**:
```json
{
  "codes": "M0001383,M0001227",
  "begin_time": "2023-01-01",
  "end_time": "2024-12-31"
}
```

---

## tdays 交易日列表

获取指定日期范围内的交易日列表。

**签名**: `w.tdays(beginTime, endTime, options)`

**options**: `TradingCalendar=SSE`（上交所，默认）、`SZSE`（深交所）

**示例**:
```json
{
  "begin_time": "2024-01-01",
  "end_time": "2024-01-31"
}
```

**返回**: `{"trading_days": ["2024-01-02", "2024-01-03", ...]}`

---

## tdaysoffset 交易日偏移

从指定日期偏移 N 个交易日。

**签名**: `w.tdaysoffset(offset, beginTime, options)`

- `offset > 0` — 向后偏移
- `offset < 0` — 向前偏移

**示例**:
```json
{
  "offset": -5,
  "begin_time": "2024-03-15"
}
```

**返回**: `{"offset_date": "2024-03-08"}`

---

## tdayscount 交易日计数

计算两个日期之间的交易日数量。

**签名**: `w.tdayscount(beginTime, endTime, options)`

**示例**:
```json
{
  "begin_time": "2024-01-01",
  "end_time": "2024-03-31"
}
```

**返回**: `{"count": 59}`

---

## 常用字段速查

### 行情字段

| 字段 | 中文 | 说明 |
|------|------|------|
| `close` | 收盘价 | |
| `open` | 开盘价 | |
| `high` | 最高价 | |
| `low` | 最低价 | |
| `volume` | 成交量 | 股 |
| `amt` | 成交额 | 元 |
| `pct_chg` | 涨跌幅 | % |
| `turn` | 换手率 | % |

### 估值字段

| 字段 | 中文 |
|------|------|
| `pe_ttm` | 市盈率 TTM |
| `pb_lf` | 市净率 LF |
| `ps_ttm` | 市销率 TTM |
| `val_mv` | 总市值 |
| `dq_mv` | 流通市值 |
| `dividendyield2` | 股息率 |

### 利润表字段

| 字段 | 中文 | 备注 |
|------|------|------|
| `tot_oper_rev` | 营业总收入 | |
| `oper_cost` | 营业成本 | |
| `selling_dist_exp` | 销售费用 | |
| `gerl_admin_exp` | 管理费用 | |
| `rd_exp` | 研发费用 | |
| `fin_exp_is` | 财务费用 | 负数=利息收入>支出 |
| `tot_profit` | 利润总额 | |
| `net_profit_is` | 净利润 | |
| `np_belongto_parcomsh` | 归母净利润 | |
| `deductedprofit` | 扣非净利润 | |
| `tax` | 所得税费用 | 注意：不是税金及附加 |
| `ebit` | EBIT | |
| `ebitda` | EBITDA | |

### 资产负债表字段

| 字段 | 中文 |
|------|------|
| `tot_assets` | 总资产 |
| `tot_cur_assets` | 流动资产合计 |
| `monetary_cap` | 货币资金 |
| `acct_rcv` | 应收账款 |
| `inventories` | 存货 |
| `fix_assets` | 固定资产 |
| `tot_liab` | 总负债 |
| `tot_cur_liab` | 流动负债合计 |
| `st_borrow` | 短期借款 |
| `acct_payable` | 应付账款 |
| `tot_equity` | 所有者权益 |
| `cap_stk` | 股本 |
| `undistributed_profit` | 未分配利润 |

### 现金流量表字段

| 字段 | 中文 |
|------|------|
| `net_cash_flows_oper_act` | 经营活动净现金流 |
| `net_cash_flows_inv_act` | 投资活动净现金流 |
| `net_cash_flows_fnc_act` | 筹资活动净现金流 |
| `cash_cash_equ_end_period` | 期末现金余额 |
| `fcff` | 企业自由现金流 |
| `fcfe` | 股权自由现金流 |

### 财务指标字段

| 字段 | 中文 |
|------|------|
| `roe_ttm2` | ROE (TTM) |
| `roa_ttm2` | ROA (TTM) |
| `grossprofitmargin_ttm2` | 毛利率 (TTM) |
| `netprofitmargin_ttm2` | 净利率 (TTM) |
| `debttoassets` | 资产负债率 |

---

## Options 参数速查

### 复权方式 (PriceAdj)
- `F` — 前复权
- `B` — 后复权
- `U` — 不复权（默认）

### 数据频率 (Period)
- `D` — 日频（默认）
- `W` — 周频
- `M` — 月频
- `Q` — 季频
- `Y` — 年频

### 日期填充 (Days)
- `Trading` — 仅交易日（默认）
- `Weekdays` — 工作日
- `Alldays` — 所有日历日

### 空值填充 (Fill)
- `Previous` — 用前值填充
- `Blank` — 留空（默认）

### 报表类型 (rptType)
- `1` — 合并报表
- `2` — 母公司报表

### 日期宏
- `-ND` — N 天前（如 `-30D`）
- `-NTD` — N 个交易日前
- `-NM` — N 个月前
- `-NY` — N 年前
- `LYE` — 去年年末
- `MRQ` — 最近报告期

---

## 错误码速查

| ErrorCode | HTTP | 含义 | 解决方案 |
|-----------|------|------|----------|
| `0` | 200 | 成功 | — |
| `-40520000` | 503 | 未登录/超时 | 检查 Wind 终端是否启动并登录 |
| `-40520004` | 504 | 查询超时 | 减少数据量或拆分请求 |
| `-40520005` | 413 | 数据量超限 | 拆分为多次查询 |
| `-40520007` | 400 | 无效 Wind 代码 | 检查代码格式（需含交易所后缀） |
| `-40520008` | 400 | 无效指标名 | 检查字段拼写 |
| `-40520009` | 400 | 无效日期 | 格式 YYYY-MM-DD |
| `-40520010` | 400 | 无效参数 | 检查 options 格式 |
| `-40521000` | 502 | 网络连接失败 | 检查网络 |
| `-40521001` | 429 | 请求频率过高 | 降低请求频率 |
| `-40522000` | 403 | 无数据权限 | 确认账户权限 |
| `-40522006` | 400 | 数据集查询失败 | 检查数据集名称和参数 |
| `-40522007` | 400 | 字段不适用 | 换用替代字段或改用 wss |

---

## 注意事项

### 主线程约束
WindPy 所有调用必须在主线程执行，包括 `w.start()` 和数据查询。不能使用 ThreadPoolExecutor。

### 字段可用性因股票而异
Wind wsd 函数对不同股票的字段支持不一致。一个不可用字段会导致整个查询返回 `-40522007` 错误。建议：
1. 首次查询新股票时，先用少量核心字段测试
2. 逐步增加字段，定位不可用字段

### 批量查询建议
- 单次 wsd 查询字段不超过 15 个，超过可能数据错位
- 单次不超过 50 只证券 × 3 年
- 超出时分批查询

### NaN 处理
Wind 某些字段返回 NaN，API 已自动转为 `null`。

### 中文指标名
所有含 fields 参数的端点支持中文指标名自动翻译，如 `"收盘价,涨跌幅"` → `"close,pct_chg"`。
