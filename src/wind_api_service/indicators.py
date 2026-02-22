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
