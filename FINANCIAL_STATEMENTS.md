# 三张财务报表查询模板

> 通过 wind-api-service REST API 获取 A 股上市公司完整三张财务报表的字段配置和查询模板。
>
> 基于 300750.SZ（宁德时代）实测验证，2025-02-21。

## 重要说明

### 字段可用性

Wind wsd 函数对不同股票的字段支持不一致。以下字段经过实测验证可用，但**换股票后可能需要重新验证**。

一个不可用字段会导致整个查询返回 `-40522007` 错误，因此建议：
1. 首次查询新股票时，先用少量核心字段测试
2. 逐步增加字段，定位不可用字段
3. 或使用 `/api/v1/query` 端点逐字段测试

### 查询参数

所有报表查询使用统一参数：
```
options: "unit=1;rptType=1;Period=Y"
```
- `unit=1` — 单位：元
- `Period=Y` — 年报
- `rptType=1` — 合并报表

wss 截面查询参数略有不同：
```
options: "unit=1;rptDate=20241231;rptType=1;"
```
- `rptDate=YYYYMMDD` — 指定报告期（替代 begin_time/end_time）

### 时间范围

- `begin_time`: 起始年份的 12-31（如 `"2019-12-31"`）
- `end_time`: 结束年份的 12-31（如 `"2024-12-31"`）

---

## 一、利润表（Income Statement）

### 可用字段（34个）

| 字段代码 | 科目 | 备注 |
|---------|------|------|
| `tot_oper_rev` | 营业总收入 | |
| `oper_rev` | 营业收入 | 通常 = 营业总收入 |
| `tot_oper_cost` | 营业总成本 | |
| `oper_cost` | 营业成本 | |
| `int_exp` | 利息支出 | 金融类公司适用，非金融公司可能为 null |
| `oper_exp` | 营业支出 | 金融类公司适用，非金融公司可能为 null |
| `taxes_surcharges_ops` | 税金及附加 | |
| `selling_dist_exp` | 销售费用 | |
| `gerl_admin_exp` | 管理费用 | |
| `rd_exp` | 研发费用 | |
| `fin_exp_is` | 财务费用 | 负数 = 利息收入 > 利息支出 |
| `fin_int_exp` | 其中：利息费用 | |
| `fin_int_inc` | 其中：利息收入 | |
| `other_assets_impair_loss` | 其他资产减值损失 | 部分公司为 null |
| `impair_loss_assets` | 资产减值损失 | 负数 = 计提 |
| `credit_impair_loss` | 信用减值损失 | 负数 = 计提 |
| `net_gain_chg_fv` | 公允价值变动净收益 | |
| `net_invest_inc` | 投资收益 | |
| `inc_invest_assoc_jv_entp` | 其中：对联营/合营企业投资收益 | |
| `ter_fin_ass_income` | 以摊余成本计量的金融资产终止确认收益 | |
| `gain_asset_dispositions` | 资产处置收益 | |
| `net_gain_fx_trans` | 汇兑收益 | 无外币业务的公司为 null |
| `other_grants_inc` | 其他收益 | 含政府补助等 |
| `opprofit` | 营业利润 | |
| `non_oper_rev` | 营业外收入 | |
| `non_oper_exp` | 营业外支出 | |
| `tot_profit` | 利润总额 | |
| `tax` | 所得税费用 | **注意：不是税金及附加** |
| `net_profit_is` | 净利润 | |
| `minority_int_inc` | 少数股东损益 | |
| `np_belongto_parcomsh` | 归母净利润 | |
| `deductedprofit` | 扣非净利润 | |
| `ebit` | EBIT | |
| `ebitda` | EBITDA | |

### 不可用字段（300750.SZ 实测）

`oper_profit`（用 `opprofit` 代替）、`biz_tax_surchg`（用 `taxes_surcharges_ops` 代替）、`asset_impair_loss`（用 `impair_loss_assets` 代替）、`invest_income`（用 `net_invest_inc` 代替）、`other_income`（用 `other_grants_inc` 代替）、`incometax`（用 `tax` 代替）、`net_profit_excl_min_int_inc`（用 `np_belongto_parcomsh` 代替）、`net_profit_after_ded_nr_lp`（用 `deductedprofit` 代替）

### 查询示例

#### wsd 时间序列查询

```bash
curl -s http://localhost:18888/api/v1/wsd \
  -H "Content-Type: application/json" \
  -d '{
    "codes": "300750.SZ",
    "fields": "tot_oper_rev,oper_rev,tot_oper_cost,oper_cost,int_exp,oper_exp,taxes_surcharges_ops,selling_dist_exp,gerl_admin_exp,rd_exp,fin_exp_is,fin_int_exp,fin_int_inc,other_assets_impair_loss,impair_loss_assets,credit_impair_loss,net_invest_inc,inc_invest_assoc_jv_entp,gain_asset_dispositions,net_gain_fx_trans,other_grants_inc,opprofit,non_oper_rev,non_oper_exp,tot_profit,tax,net_profit_is,minority_int_inc,np_belongto_parcomsh",
    "begin_time": "2023-12-30",
    "end_time": "2024-12-31",
    "options": "unit=1;rptType=1;Period=Y"
  }'
```

#### wss 截面查询（单一报告期）

```bash
curl -s http://localhost:18888/api/v1/wss \
  -H "Content-Type: application/json" \
  -d '{
    "codes": "300750.SZ",
    "fields": "tot_oper_rev,oper_rev,tot_oper_cost,oper_cost,taxes_surcharges_ops,selling_dist_exp,gerl_admin_exp,rd_exp,fin_exp_is,fin_int_exp,fin_int_inc,impair_loss_assets,credit_impair_loss,net_gain_chg_fv,net_invest_inc,inc_invest_assoc_jv_entp,ter_fin_ass_income,net_gain_fx_trans,gain_asset_dispositions,other_grants_inc,opprofit,non_oper_rev,non_oper_exp,tot_profit,tax,net_profit_is,minority_int_inc,np_belongto_parcomsh",
    "options": "unit=1;rptDate=20241231;rptType=1;"
  }'
```

---

## 二、资产负债表（Balance Sheet）

### 可用字段（完整，约 180 个）

以下字段均通过 wsd/wss 可查。非金融公司大量金融行业专用字段会返回 null（不报错）。

#### 流动资产

| 字段代码 | 科目 |
|---------|------|
| `monetary_cap` | 货币资金 |
| `tradable_fin_assets` | 交易性金融资产 |
| `stm_ra` | 结算备付金 |
| `fund_restricted` | 存出保证金（受限资金） |
| `acctandnotes_rcv` | 应收票据及应收账款 |
| `notes_rcv` | 应收票据 |
| `acct_rcv` | 应收账款 |
| `financing_a/r` | 应收款项融资 |
| `prepay` | 预付款项 |
| `oth_rcv_tot` | 其他应收款合计 |
| `dvd_rcv` | 应收股利 |
| `int_rcv` | 应收利息 |
| `oth_rcv` | 其他应收款 |
| `inventories` | 存货 |
| `consumptive_bio_assets` | 消耗性生物资产 |
| `cont_assets` | 合同资产 |
| `deferred_exp` | 待摊费用 |
| `hfs_assets` | 持有待售资产 |
| `non_cur_assets_due_within_1y` | 一年内到期非流动资产 |
| `settle_rsrv` | 结算备付金（金融） |
| `loans_to_oth_banks` | 拆出资金 |
| `margin_acct` | 保证金账户 |
| `prem_rcv` | 应收保费 |
| `rcv_from_reinsurer` | 应收分保账款 |
| `rcv_from_ceded_insur_cont_rsrv` | 应收分保合同准备金 |
| `red_monetary_cap_for_sale` | 买入返售金融资产 |
| `tot_acct_rcv` | 应收账款合计 |
| `oth_cur_assets` | 其他流动资产 |
| `cur_assets_gap` | 流动资产差额 |
| `cur_assets_gap_detail` | 流动资产差额说明 |
| `cur_assets_netting` | 流动资产轧差 |
| `tot_cur_assets` | 流动资产合计 |

#### 非流动资产

| 字段代码 | 科目 |
|---------|------|
| `fin_invest` | 金融投资 |
| `fin_assets_chg_compreh_inc` | 以公允价值计量且变动计入其他综合收益的金融资产 |
| `fin_assets_amortizedcost` | 以摊余成本计量的金融资产 |
| `debt_invest` | 债权投资 |
| `oth_debt_invest` | 其他债权投资 |
| `fin_assets_avail_for_sale` | 可供出售金融资产 |
| `oth_eqy_instruments_invest` | 其他权益工具投资 |
| `held_to_mty_invest` | 持有至到期投资 |
| `oth_non_cur_fina_asset` | 其他非流动金融资产 |
| `invest_real_estate` | 投资性房地产 |
| `long_term_eqy_invest` | 长期股权投资 |
| `long_term_rec` | 长期应收款 |
| `fix_assets_tot` | 固定资产合计 |
| `fix_assets` | 固定资产 |
| `fix_assets_disp` | 固定资产清理 |
| `const_in_prog_tot` | 在建工程合计 |
| `const_in_prog` | 在建工程 |
| `proj_matl` | 工程物资 |
| `productive_bio_assets` | 生产性生物资产 |
| `oil_and_natural_gas_assets` | 油气资产 |
| `prop_right_use` | 使用权资产 |
| `intang_assets` | 无形资产 |
| `r_and_d_costs` | 开发支出 |
| `goodwill` | 商誉 |
| `long_term_deferred_exp` | 长期待摊费用 |
| `deferred_tax_assets` | 递延所得税资产 |
| `loans_and_adv_granted` | 发放贷款及垫款 |
| `oth_non_cur_assets` | 其他非流动资产 |
| `non_cur_assets_gap` | 非流动资产差额 |
| `non_cur_assets_gap_detail` | 非流动资产差额说明 |
| `non_cur_assets_netting` | 非流动资产轧差 |
| `tot_non_cur_assets` | 非流动资产合计 |

#### 金融/保险行业专用资产

| 字段代码 | 科目 |
|---------|------|
| `cash_deposits_central_bank` | 存放中央银行款项 |
| `agency_bus_assets` | 代理业务资产 |
| `rcv_invest` | 应收款项类投资 |
| `asset_dep_oth_banks_fin_inst` | 存放同业款项 |
| `precious_metals` | 贵金属 |
| `rcv_ceded_unearned_prem_rsrv` | 应收分保未到期责任准备金 |
| `rcv_ceded_claim_rsrv` | 应收分保未决赔款准备金 |
| `rcv_ceded_life_insur_rsrv` | 应收分保寿险责任准备金 |
| `rcv_ceded_lt_health_insur_rsrv` | 应收分保长期健康险责任准备金 |
| `insured_pledge_loan` | 保户质押贷款 |
| `cap_mrgn_paid` | 存出资本保证金 |
| `independent_acct_assets` | 独立账户资产 |
| `time_deposits` | 定期存款 |
| `subr_rec` | 代位追偿款 |
| `mrgn_paid` | 存出保证金 |
| `seat_fees_exchange` | 交易席位费 |
| `clients_cap_deposit` | 客户资金存款 |
| `clients_rsrv_settle` | 客户备付金 |

#### 其他资产

| 字段代码 | 科目 |
|---------|------|
| `oth_assets` | 其他资产 |
| `derivative_fin_assets` | 衍生金融资产 |
| `assets_gap` | 资产差额 |
| `assets_gap_detail` | 资产差额说明 |
| `assets_netting` | 资产轧差 |
| `tot_assets` | 总资产 |

#### 流动负债

| 字段代码 | 科目 |
|---------|------|
| `st_borrow` | 短期借款 |
| `tradable_fin_liab` | 交易性金融负债 |
| `acctandnotes_payable` | 应付票据及应付账款 |
| `notes_payable` | 应付票据 |
| `acct_payable` | 应付账款 |
| `adv_from_cust` | 预收款项 |
| `cont_liab` | 合同负债 |
| `empl_ben_payable` | 应付职工薪酬 |
| `taxes_surcharges_payable` | 应交税费 |
| `tot_acct_payable` | 应付账款合计 |
| `oth_payable_tot` | 其他应付款合计 |
| `int_payable` | 应付利息 |
| `dvd_payable` | 应付股利 |
| `oth_payable` | 其他应付款 |
| `acc_exp` | 预提费用 |
| `deferred_inc_cur_liab` | 递延收益（流动） |
| `hfs_liab` | 持有待售负债 |
| `non_cur_liab_due_within_1y` | 一年内到期非流动负债 |
| `st_bonds_payable` | 短期应付债券 |

#### 金融/保险行业专用流动负债

| 字段代码 | 科目 |
|---------|------|
| `borrow_central_bank` | 向中央银行借款 |
| `deposit_received_ib_deposits` | 吸收存款及同业存放 |
| `loans_oth_banks` | 拆入资金 |
| `fund_sales_fin_assets_rp` | 卖出回购金融资产款 |
| `handling_charges_comm_payable` | 应付手续费及佣金 |
| `payable_to_reinsurer` | 应付分保账款 |
| `rsrv_insur_cont` | 保险合同准备金 |
| `acting_trading_sec` | 代理买卖证券款 |
| `acting_uw_sec` | 代理承销证券款 |

#### 其他流动负债及汇总

| 字段代码 | 科目 |
|---------|------|
| `oth_cur_liab` | 其他流动负债 |
| `cur_liab_gap` | 流动负债差额 |
| `cur_liab_gap_detail` | 流动负债差额说明 |
| `cur_liab_netting` | 流动负债轧差 |
| `tot_cur_liab` | 流动负债合计 |

#### 非流动负债

| 字段代码 | 科目 |
|---------|------|
| `lt_borrow` | 长期借款 |
| `bonds_payable` | 应付债券 |
| `lease_obligation` | 租赁负债 |
| `lt_payable_tot` | 长期应付款合计 |
| `lt_payable` | 长期应付款 |
| `lt_empl_ben_payable` | 长期应付职工薪酬 |
| `specific_item_payable` | 专项应付款 |
| `provisions` | 预计负债 |
| `deferred_tax_liab` | 递延所得税负债 |
| `deferred_inc_non_cur_liab` | 递延收益（非流动） |
| `oth_non_cur_liab` | 其他非流动负债 |
| `non_cur_liab_gap` | 非流动负债差额 |
| `non_cur_liab_gap_detail` | 非流动负债差额说明 |
| `non_cur_liab_netting` | 非流动负债轧差 |
| `tot_non_cur_liab` | 非流动负债合计 |

#### 金融/保险行业专用负债

| 字段代码 | 科目 |
|---------|------|
| `liab_dep_oth_banks_fin_inst` | 同业及其他金融机构存放款项 |
| `agency_bus_liab` | 代理业务负债 |
| `cust_bank_dep` | 客户银行存款 |
| `claims_payable` | 应付赔付款 |
| `dvd_payable_insured` | 应付保单红利 |
| `deposit_received` | 保户储金及投资款 |
| `insured_deposit_invest` | 保险储金投资 |
| `unearned_prem_rsrv` | 未到期责任准备金 |
| `out_loss_rsrv` | 未决赔款准备金 |
| `life_insur_rsrv` | 寿险责任准备金 |
| `lt_health_insur_v` | 长期健康险责任准备金 |
| `independent_acct_liab` | 独立账户负债 |
| `prem_received_adv` | 预收保费 |
| `pledge_loan` | 质押借款 |
| `st_finl_inst_payable` | 短期金融工具应付款 |

#### 其他负债及汇总

| 字段代码 | 科目 |
|---------|------|
| `oth_liab` | 其他负债 |
| `derivative_fin_liab` | 衍生金融负债 |
| `liab_gap` | 负债差额 |
| `liab_gap_detail` | 负债差额说明 |
| `liab_netting` | 负债轧差 |
| `tot_liab` | 总负债 |

#### 所有者权益

| 字段代码 | 科目 |
|---------|------|
| `cap_stk` | 股本 |
| `other_equity_instruments` | 其他权益工具 |
| `other_equity_instruments_PRE` | 其中：优先股 |
| `perpetual_debt` | 其中：永续债 |
| `cap_rsrv` | 资本公积 |
| `surplus_rsrv` | 盈余公积 |
| `undistributed_profit` | 未分配利润 |
| `tsy_stk` | 库存股 |
| `other_compreh_inc_bs` | 其他综合收益 |
| `special_rsrv` | 专项储备 |
| `prov_nom_risks` | 一般风险准备 |
| `cnvd_diff_foreign_curr_stat` | 外币报表折算差额 |
| `unconfirmed_invest_loss_bs` | 未确认投资损失 |
| `shrhldr_eqy_gap` | 股东权益差额 |
| `shrhldr_eqy_gap_detail` | 股东权益差额说明 |
| `shrhldr_eqy_netting` | 股东权益轧差 |
| `eqy_belongto_parcomsh` | 归属于母公司所有者权益 |
| `minority_int` | 少数股东权益 |
| `tot_equity` | 所有者权益合计 |
| `liab_shrhldr_eqy_gap` | 负债和权益差额 |
| `liab_shrhldr_eqy_gap_detail` | 负债和权益差额说明 |
| `liab_shrhldr_eqy_netting` | 负债和权益轧差 |
| `tot_liab_shrhldr_eqy` | 负债和所有者权益总计 |

### 不可用字段

`tot_shrhldr_eqy_excl_min_int`（用 `eqy_belongto_parcomsh` 代替）、`cip`（用 `const_in_prog` 代替）、`long_term_borrow`（用 `lt_borrow` 代替）、`contract_liab`（用 `cont_liab` 代替）、`contract_assets`（用 `cont_assets` 代替）、`receivables_financing`（用 `financing_a/r` 代替）、`right_of_use_assets`（用 `prop_right_use` 代替）、`lease_liab`（用 `lease_obligation` 代替）、`treasury_share`（用 `tsy_stk` 代替）、`minority_int_bs`（用 `minority_int` 代替）

### 查询示例

字段非常多，实际查询时按需选取。以下为非金融公司常用字段的示例。

#### wsd 时间序列

```bash
curl -s http://localhost:18888/api/v1/wsd \
  -H "Content-Type: application/json" \
  -d '{
    "codes": "300750.SZ",
    "fields": "monetary_cap,tradable_fin_assets,acctandnotes_rcv,notes_rcv,acct_rcv,financing_a/r,prepay,oth_rcv_tot,inventories,cont_assets,non_cur_assets_due_within_1y,oth_cur_assets,tot_cur_assets,debt_invest,oth_debt_invest,long_term_eqy_invest,oth_eqy_instruments_invest,oth_non_cur_fina_asset,invest_real_estate,fix_assets_tot,fix_assets,const_in_prog_tot,const_in_prog,prop_right_use,intang_assets,r_and_d_costs,goodwill,long_term_deferred_exp,deferred_tax_assets,oth_non_cur_assets,tot_non_cur_assets,tot_assets,st_borrow,tradable_fin_liab,acctandnotes_payable,notes_payable,acct_payable,adv_from_cust,cont_liab,empl_ben_payable,taxes_surcharges_payable,oth_payable,non_cur_liab_due_within_1y,oth_cur_liab,tot_cur_liab,lt_borrow,bonds_payable,lease_obligation,lt_payable,provisions,deferred_tax_liab,deferred_inc_non_cur_liab,oth_non_cur_liab,tot_non_cur_liab,tot_liab,cap_stk,other_equity_instruments,perpetual_debt,cap_rsrv,surplus_rsrv,undistributed_profit,tsy_stk,other_compreh_inc_bs,special_rsrv,eqy_belongto_parcomsh,minority_int,tot_equity,tot_liab_shrhldr_eqy",
    "begin_time": "2023-12-30",
    "end_time": "2024-12-31",
    "options": "unit=1;rptType=1;Period=Y"
  }'
```

#### wss 截面查询

```bash
curl -s http://localhost:18888/api/v1/wss \
  -H "Content-Type: application/json" \
  -d '{
    "codes": "300750.SZ",
    "fields": "monetary_cap,tradable_fin_assets,acctandnotes_rcv,notes_rcv,acct_rcv,financing_a/r,prepay,oth_rcv_tot,inventories,cont_assets,tot_cur_assets,long_term_eqy_invest,fix_assets_tot,const_in_prog_tot,prop_right_use,intang_assets,goodwill,deferred_tax_assets,tot_non_cur_assets,tot_assets,st_borrow,acctandnotes_payable,cont_liab,empl_ben_payable,taxes_surcharges_payable,non_cur_liab_due_within_1y,tot_cur_liab,lt_borrow,bonds_payable,lease_obligation,deferred_tax_liab,tot_non_cur_liab,tot_liab,cap_stk,cap_rsrv,surplus_rsrv,undistributed_profit,tsy_stk,eqy_belongto_parcomsh,minority_int,tot_equity,tot_liab_shrhldr_eqy",
    "options": "unit=1;rptDate=20241231;rptType=1;"
  }'
```

---

## 三、现金流量表（Cash Flow Statement）

### 可用字段（21个）

| 字段代码 | 科目 | 分类 |
|---------|------|------|
| `stot_cash_inflows_oper_act` | 经营活动现金流入小计 | 经营 |
| `cash_recp_sg_and_rs` | 销售商品收到的现金 | 经营 |
| `recp_tax_rends` | 收到的税费返还 | 经营 |
| `stot_cash_outflows_oper_act` | 经营活动现金流出小计 | 经营 |
| `net_cash_flows_oper_act` | 经营活动净现金流 | 经营 |
| `stot_cash_inflows_inv_act` | 投资活动现金流入小计 | 投资 |
| `cash_recp_disp_withdrwl_invest` | 收回投资收到的现金 | 投资 |
| `stot_cash_outflows_inv_act` | 投资活动现金流出小计 | 投资 |
| `cash_pay_acq_const_fiolta` | 购建固定资产等支出 | 投资 |
| `net_cash_flows_inv_act` | 投资活动净现金流 | 投资 |
| `stot_cash_inflows_fnc_act` | 筹资活动现金流入小计 | 筹资 |
| `cash_recp_borrow` | 取得借款收到的现金 | 筹资 |
| `proc_issue_bonds` | 发行债券收到的现金 | 筹资 |
| `stot_cash_outflows_fnc_act` | 筹资活动现金流出小计 | 筹资 |
| `cash_prepay_amt_borr` | 偿还债务支付的现金 | 筹资 |
| `cash_pay_dist_dpcp_int_exp` | 分配股利/偿付利息 | 筹资 |
| `net_cash_flows_fnc_act` | 筹资活动净现金流 | 筹资 |
| `cash_cash_equ_beg_period` | 期初现金余额 | 汇总 |
| `cash_cash_equ_end_period` | 期末现金余额 | 汇总 |
| `fcff` | 企业自由现金流 | 衍生 |
| `fcfe` | 股权自由现金流 | 衍生 |

### 不可用字段（300750.SZ 实测）

`cash_pay_goods_const`（购买商品支付的现金）、`cash_pay_bep`（支付给职工的现金）、`net_incr_cash_cash_equ`（现金净增加额）、`free_cash_flow`

### 查询示例

```bash
curl -s http://localhost:18888/api/v1/wsd \
  -H "Content-Type: application/json" \
  -d '{
    "codes": "300750.SZ",
    "fields": "stot_cash_inflows_oper_act,stot_cash_outflows_oper_act,cash_recp_sg_and_rs,recp_tax_rends,net_cash_flows_oper_act,stot_cash_inflows_inv_act,stot_cash_outflows_inv_act,cash_recp_disp_withdrwl_invest,cash_pay_acq_const_fiolta,net_cash_flows_inv_act,stot_cash_inflows_fnc_act,stot_cash_outflows_fnc_act,cash_recp_borrow,proc_issue_bonds,cash_prepay_amt_borr,cash_pay_dist_dpcp_int_exp,net_cash_flows_fnc_act,cash_cash_equ_beg_period,cash_cash_equ_end_period,fcff,fcfe",
    "begin_time": "2019-12-31",
    "end_time": "2024-12-31",
    "options": "Period=Y;Days=Alldays;rptType=1"
  }'
```

---

## 四、行情与估值数据（Price & Valuation）

### 与财务报表的 options 差异

行情/估值字段使用 `Period=Y;Days=Alldays` 时，**部分字段不兼容**，需注意：
- 行情字段需加 `PriceAdj=F`（前复权）或 `PriceAdj=U`（不复权），**不需要 `rptType`**
- 财务比率字段不需要 `PriceAdj`

### 可用字段（300751.SZ 实测）

**行情字段**（options: `Period=Y;Days=Alldays;PriceAdj=F`）：

| 字段代码 | 科目 | 备注 |
|---------|------|------|
| `close` | 收盘价 | PriceAdj=F 前复权，PriceAdj=U 不复权 |
| `pe_ttm` | 市盈率 TTM | |
| `pb_lf` | 市净率 LF | |

**财务比率字段**（options: `Period=Y;Days=Alldays`，无需 PriceAdj）：

| 字段代码 | 科目 |
|---------|------|
| `roe_ttm2` | ROE (TTM) |
| `roa_ttm2` | ROA (TTM) |
| `grossprofitmargin_ttm2` | 毛利率 (TTM) |
| `netprofitmargin_ttm2` | 净利率 (TTM) |
| `debttoassets` | 资产负债率 |

### 不可用字段（Period=Y;Days=Alldays 下）

| 字段 | 现象 |
|------|------|
| `pct_chg` | `-40522007` 错误 |
| `ps_ttm` | `-40522007` 错误 |
| `dq_mv` | `-40522007` 错误 |
| `dividendyield2` | `-40522007` 错误 |
| `val_mv` | 返回 NaN（不报错但无数据） |

### 替代方案

- **涨跌幅**：用前复权 `close` 自行计算 `(close_t / close_t-1) - 1`
- **总市值/流通市值**：改用 `wss` 逐年查询，或用 `close × cap_stk` 估算
- **股息率**：改用 `wss` 指定 `tradeDate` 查询

### 查询示例

```bash
# 行情（前复权收盘价 + 估值）
curl -s http://localhost:18888/api/v1/wsd \
  -H "Content-Type: application/json" \
  -d '{
    "codes": "300751.SZ",
    "fields": "close,pe_ttm,pb_lf",
    "begin_time": "2019-12-31",
    "end_time": "2024-12-31",
    "options": "Period=Y;Days=Alldays;PriceAdj=F"
  }'

# 不复权收盘价（实际交易价格）
curl -s http://localhost:18888/api/v1/wsd \
  -H "Content-Type: application/json" \
  -d '{
    "codes": "300751.SZ",
    "fields": "close",
    "begin_time": "2019-12-31",
    "end_time": "2024-12-31",
    "options": "Period=Y;Days=Alldays;PriceAdj=U"
  }'

# 财务比率
curl -s http://localhost:18888/api/v1/wsd \
  -H "Content-Type: application/json" \
  -d '{
    "codes": "300751.SZ",
    "fields": "roe_ttm2,roa_ttm2,grossprofitmargin_ttm2,netprofitmargin_ttm2,debttoassets",
    "begin_time": "2019-12-31",
    "end_time": "2024-12-31",
    "options": "Period=Y;Days=Alldays"
  }'
```

---

## 五、常用衍生指标（可从上述数据推算）

可在查询结果基础上计算：

| 指标 | 公式 |
|------|------|
| 毛利率 | `(tot_oper_rev - oper_cost) / tot_oper_rev` |
| 净利率 | `net_profit_is / tot_oper_rev` |
| 有效税率 | `tax / tot_profit` |
| 归母净利润（验证） | `net_profit_is - minority_int_inc` ≈ `np_belongto_parcomsh` |
| 资产负债率 | `tot_liab / tot_assets` |
| 流动比率 | `tot_cur_assets / tot_cur_liab` |
| 收现比 | `cash_recp_sg_and_rs / tot_oper_rev` |
| 经营现金流/净利润 | `net_cash_flows_oper_act / net_profit_is` |
| EBITDA利润率 | `ebitda / tot_oper_rev` |

---

## 六、已知问题与注意事项

1. **NaN/Inf 值**: Wind 某些字段返回 NaN（如 `int_exp` 部分年份），API 已处理为 `null`
2. **字段数量**: 单次查询字段过多（>15）时可能出现数据错位，建议分批查询
3. **`tax` 字段**: 返回的是**所得税费用**，不是税金及附加
4. **`impair_loss_assets`**: 是资产减值损失（可用），而 `asset_impair_loss` 不可用
5. **`deductedprofit`**: 是扣非净利润（可用），而 `net_profit_after_ded_nr_lp` 不可用
6. **字段兼容性**: 不同股票的可用字段可能不同，首次查询新标的建议先验证
7. **行情字段与 Period=Y 不兼容**: `pct_chg`, `ps_ttm`, `dq_mv`, `dividendyield2` 在 `Period=Y;Days=Alldays` 下报错；`val_mv` 返回 NaN。行情和财务比率字段必须分开查询，且 options 不同（见第四节）
