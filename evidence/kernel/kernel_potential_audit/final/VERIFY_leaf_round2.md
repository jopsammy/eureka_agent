# VERIFY_leaf_round2 — 修正复核（只看修正是否到位）

- 角色：同一独立复核叶（第二轮，只读 / 离线 / 无 live / 无 spawn / 未改产品）
- 输入：`final/gaps.json`、`final/metrics.json`、`final/REPORT.md`、`final/REPORT.html`，并回溯其引用原始证据
- 对账基线：`final/VERIFY_leaf.md`（首轮 FAIL 6 / PASS 1）
- 时间墙：整轮 ≤4min；全部为一次性读取 + 本地统计

> 结论：**E1–E10 全部 PASS（10/10）**。未发现新引入的无法溯源数字；未发现把 UNDECIDABLE 写绿的新句子。有 3 条非阻断性表述建议（见 §2）。**可签「修正到位」**（附 2 条措辞级备注）。

---

## 1) E1–E10 逐条 PASS/FAIL

### E1 · G02 口径 —— **PASS**

- `gaps.json#gaps[G02].impact.quantified` 原文：
  > 「新核默认臂 **live 2/3 直接观测截断、1/3 为 SSE stall 但同会话账本判 TOOL_ROUND_LIMIT（账本口径 3/3 截断，达成 0%）**；注入 8/9 后 5/5 达成 100%（live 3/3…）」
- `metrics.json#t3.items[T3-G2].current` 原文：
  > 「**live 2/3 直接观测截断 + 1/3 仅账本可判（SSE stall，UNDECIDABLE 观测）；账本口径 3/3 截断**」
  `formula`：「默认臂 s0/s1=TOOL_ROUND_LIMIT，s2=UNDECIDABLE/stall **但同会话账本 3 tool+TOOL_ROUND_LIMIT**」
- 独立验证该新增断言的证据（关键，不能只信自述）：
  `capability_read/leaf_b1/evidence/livecheck_new_default.json#sessions[2]` =
  `{"session_id":"ses_gfgg3ded67riimdlmmvfqogo","counts":{...,"tool.call":3,"tool.result":3,"session.terminal":1},"terminal_reason":"failed","terminal_error":"TOOL_ROUND_LIMIT"}` → **s2 的「仅账本可判」成立**。
- `REPORT.md` §3.2 G02 行：「5 步任务**账本口径** 0% 达成；8/9 后 100%（3/3）；账本 19/53 截断」，可信度列「高（账本）/ **中（live 2/3 直接观测）**」。
- 残留（不构成 FAIL）：`REPORT.md` T3 汇总行 G2 只写「默认臂账本 3/3 截断；hi 臂 3/3 达成」，已带「账本」前缀；live 2/3 仅出现在可信度列。未再出现「默认 3/3 截断」当作 live 事实的句子。

### E2 · R15 写面 —— **PASS**

- `gaps.json.r15_coordination_summary.conclusion` 原文：
  > 「**除 G05 外**，本审计的落地项全部与 R15 的 W1/W2 写面重叠（session/**、aep/**、contracts/**、u0_*.py）」
  `exceptions: ["G05（u0_capacity_params.py）不在 R15 W1 写面清单内…"]`
  新增 `write_surface_basis`：「以 R15 tasks.md 的 W1 任务表（叶级实际写面）为准，而非 §零.1 的受保护文件令牌登记」——正是首轮指出的口径歧义，已被显式解决。
- 逐条 `r15.conflict`：
  - G02：「同目录写面（**session/\*\***）…按同文件单写纪律串行」
  - G08：「builtin_tools.py 属 modules/模块i/**session/\*\***，**在 R15 W1-E7 的操作写面内**」
  - G11 / G17：同一表述
  → **「builtin_tools.py 未列 R15 写面」已全部消失**；`REPORT.md` §5 亦同步为「除 **G05**（u0_capacity_params.py）外…全部重叠」。

### E3 · G01 时间 —— **PASS**

`gaps.json#gaps[G01].impact.quantified` 原文：
> 「单流 16.22 连接/s（**t=0→7.58s 内累计 123 个去重源端口**）；…M*≈6.33 条流（**清空假设下界，环境相关，见 U13**）」
与 `run_baseline2/result.json#samples`（`tw_to_gw_first=3 @t=0`、`tw_to_gw_last=123 @t=7.58`）一致；0.58s 笔误已消除，且补了 U13 环境限定。

### E4 · B7 —— **PASS**

`metrics.json#t1.rows[B7]`：
- `old = {p50:118.617, p95:213.649}`、`new = {p50:58.663, p95:139.782}`、`delta = {p50:-59.95, p95:-73.87}`
- `by_op.create = {old 119.342/214.246, new 73.155/182.137, delta -46.19/-32.11}`
- `by_op.prompt = {old 117.892/202.302, new 32.723/49.34, delta -85.17/-152.96}`
- `note` 明确「聚合 p50/p95 来自 summary#cells.B7.latency_ms（42 观测）」——聚合与子集并存且标签清晰。

### E5 · G18 —— **PASS**

- `gaps.gaps` 长度 = **18**，IDs 不含 G18；`gaps.undecidable_gaps = [G18]`（含 `not_counted_reason` 与 3 条 `evidence_refs`）。
- `meta.counts = {product_gaps_total:18, by_priority:{P0:3,P1:8,P2:7}, by_type:{…UNDECIDABLE:0}, undecidable_gaps:1}`；数组实测 P0=3 / P1=8 / P2=7，合计 18。
- `REPORT.md`：「**18 条产品缺口（P0 3 / P1 8 / P2 7）**；另有 3 条器械假象、**1 条 UNDECIDABLE**、5 条判定而非缺陷」。
- 备注：G18 仍与 `undecidable_items.U02` 同源重复登记，但 `not_counted_reason` 已显式声明，属可接受的双索引（不是双计数）。

### E6 · 374B —— **PASS**

- `metrics.json#t3.items[T3-B02].after = "定向 /state: 1.739ms / 374B（N=103）"`；`formula = "4842/34（busy 过滤体）或 /374（定向体，N=103）"`。
- `REPORT.md`：「N=103：8.429ms/4842B vs 1.739ms/**374B**（4.85×）」；`REPORT.html` 同为 `374B`。
- 原始 `b2.jsonl#summary.per_n["100"].targeted.p50_bytes = 374` 一致。

### E7 · G14 —— **PASS**

- `metrics.json#t3.items[T3-G14]`：`after = "读模型 0.098–0.809ms / 15,264B（5 样本：冷 0.809、热中位 0.144）"`；`formula = "29.9/0.144≈208；176000/15264≈11.5"`；`precondition` 含「rebuild_all **241.5/304.6ms 两次**」。
- `REPORT.md`：G14 行「0.098–0.809ms / 15.3KB（热中位 0.144）」「catch_up 3617.6→**241.5/304.6ms**」；G14 适配路线「对齐 rebuild_all **两跑** 241.5/304.6ms」。
- 与 `b3_offline.json`（0.809/0.157/0.115/0.098/0.144）与 `b3b_rebuild.json`（241.514 / 304.648）一致；冷/热已显式区分。

### E8 · near_zero —— **PASS**

`metrics.json#corrections.first_token`：
- old `{near_zero:0, near_zero_threshold_ms:1.0}`
- new `{near_zero:20, near_zero_threshold_ms:1.0, min:0.02, max:12.02}`
阈值已声明，值 20 与首轮复算（≤1ms 共 20 个，1 个 12.02ms）一致。`REPORT.md` 同步写「near_zero=20」。

### E9 · B3 Δ —— **PASS**

- `metrics.json#t1.rows[B3]` 新增 `"delta_suppressed": true`，`note`：「跨核字段语义不同，**Δ 仅存档不进入结论**」。
- `REPORT.md` T1 表 B3 行：数值以括号 `（−595.2 / −688.3）` 呈现，比较性列写「**不可比（口径更正）**，**Δ 仅存档**」；§2.1 明确「读作 TTFT 改善」会误判。
- 符合要求（数据保留供审计、结论不采用）。

### E10 · 命名空间 —— **PASS**

`gaps.json.meta.naming_note` 原文：
> 「wave2 两个 findings.json 共用 A-01..A-11 编号；本表用 **ES-（events_stream）** 与 **CR-（capability_read）** 前缀消歧。」
成员实测：ES-A-01..11 + CR-A-01..11 + CR-B-01..10 = 32，去重 32，`coverage.missing=[] / duplicates=[]`。

### 附加核对项

| 检查 | 结果 |
|---|---|
| REPORT.md vs REPORT.html：18 条 | 一致（两处均「18 条」，HTML 首页计数块亦然） |
| P0 3 / P1 8 / P2 7 | 一致（HTML 文本块「P0 3 / P1 8 / P2 7」；MD §3.1 同） |
| 7 项可量化 + 2 未定量 + 1 UNDECIDABLE | 一致（MD/HTML 均为「7 项可量化…另有 2 项能力/容量未定量、1 项 UNDECIDABLE」） |
| G18 单列 | 一致（HTML 有独立 `UNDECIDABLE G18` 行/徽标；MD §3.1 UNDECIDABLE 行） |
| 仅 G05 例外 | 一致（MD §5、HTML §5 与 R15 图一致） |
| `meta.counts` vs 数组长度 | 一致（18；P0 3/P1 8/P2 7；by_type 7/3/6/2） |
| coverage 32 卡 | 一致（32/32，missing/duplicates 空） |
| 新数字可溯源 | **全部可溯源**：597 = `c1b.jsonl#terminal_bridge` 四样本中位（565.865/584.204/610.407/628.473 → 597.31）；374 = `b2.jsonl`；0.098–0.809 = `b3_offline.json`；241.5/304.6 = `b3b_rebuild.json`；7.58s = `run_baseline2#samples`；2/3+1/3 = `livecheck_new_default.json` |

---

## 2) 仍存在的问题（均为表述级，不影响可签）

| # | 严重度 | 问题 | 证据 | 建议 |
|---|---|---|---|---|
| R1 | 低 | `REPORT.md` §1「已兑现…只算口径可比的格（B1/B4/B6/B7/B9）」把 **B9（部分可比，21/30，9 例投递丢失）** 并入主结论；B4 又是 B3 派生 | `REPORT.md` §1 摘要行；`metrics.t1` B9 `comparability=部分可比` | 改为「B1/B4/B6/B7 + B9（部分口径，仅列不并入）」 |
| R2 | 低 | `metrics.json#t3[T3-G3].formula` 写「**597 − 2 ≈ 595**」，其中 597 未标来源为中位（直接读会以为是一个时间点） | `c1b.jsonl` 四样本中位 = 597.31；直连中位 = 2.50 | 补「597=桥4样本中位、2=直连中位」一句 |
| R3 | 低 | `REPORT.md` §5 P0-1 写 G02「依赖已解除」，但同报告 §7.3 仍列 U06「env 注入唯一落点」为 UNDECIDABLE | `REPORT.md` §5/§7.3；`metrics.t3[T3-G2].precondition` 已写「env 落点 U06 未定」 | 改为「不依赖 env 落点（改 config 默认值即可）」 |
| R4 | 低 | G09 表述：`gaps.json` 写「两库 4/3 active」，`REPORT.md` 写「两库 4/4、3/3」 | `sql_lease_new.json` 4 active/4 total；`sql_lease_newhi.json` 3 active/3 total | 统一为「active/total：4/4、3/3」（两处数据均正确，仅口径未统一） |

**自查更正（对首轮结论）**：首轮 F2 称「`ledger_report.json` 只有 schema、无 active 计数」——**这是我的复算假阴性**（打印被 2500 字符截断）。本轮完整读取：`ledger_report.json#aep_lease_state_hist={"active":231}`、`aep_lease_total=231`，故 G09 的「231 行全 active」**可溯源**，首轮该条应撤回。

---

## 3) 新引入的问题

| # | 严重度 | 问题 | 结论 |
|---|---|---|---|
| N1 | — | 新增断言「s2=UNDECIDABLE 但账本判 TOOL_ROUND_LIMIT」是否编造？ | **不成立**：`livecheck_new_default.json#sessions[2]` 实测 `tool.call=3 / tool.result=3 / terminal_error=TOOL_ROUND_LIMIT`，断言可复现 |
| N2 | — | 新增 597 / 374 / 0.098–0.809 / 241.5-304.6 / 7.58 / 2/3+1/3 是否不可溯源？ | **均可溯源**（见 §1 附加核对表） |
| N3 | — | 是否新增「把 UNDECIDABLE 写绿」的句子？ | **未发现**；UNDECIDABLE 仍单列（G18、T3-G18、U01–U14），G02 只把「账本口径」标为确定、live 显式标 2/3 |
| N4 | — | 是否新增「把估算写成实测」？ | 未发现；G14「≈200×（热中位）」、G18「上限≈46ms」、M*「清空假设下界」均保留限定词 |

---

## 4) 一句话签核

**可签「修正到位」**：E1–E10 十条全部 PASS，18/P0 3/P1 8/P2 7/G18 单列/仅 G05 例外在 MD 与 HTML 双向一致，32 卡覆盖自洽，未见新的不可溯源数字或把 UNDECIDABLE 写绿的句子；仅余 4 条表述级建议（R1–R4）与 1 条对首轮自身假阴性的更正，均不阻断签核。

---

## 附：本轮复算命令（只读，无 live）

```python
import json
b="test_reports/kernel_potential_audit/final/"
g=json.load(open(b+"gaps.json",encoding="utf-8"))
print(len(g["gaps"]), g["meta"]["counts"]["by_priority"], g["meta"]["counts"]["product_gaps_total"])
print([x["id"] for x in g["undecidable_gaps"]])
ids=[m for x in g["gaps"]+g["undecidable_gaps"]+g["artifacts"]+g["non_defect_findings"] for m in x.get("members",[])]
print(len(ids), len(set(ids)))          # 32 32

m=json.load(open(b+"metrics.json",encoding="utf-8"))
r={x["cell"]:x for x in m["t1"]["rows"]}
print(r["B7"]["old"], r["B7"]["new"], r["B7"]["delta"], "by_op" in r["B7"])
print(r["B3"].get("delta_suppressed"))
print(m["corrections"]["first_token"]["new"])

# 597 中位复算
import statistics
s=[565.865,584.204,610.407,628.473]; print(statistics.median(s))   # 597.31
# s2 账本
d=json.load(open("test_reports/kernel_potential_audit/wave2_deepdive/capability_read/leaf_b1/evidence/livecheck_new_default.json",encoding="utf-8"))
print([ (x["session_id"][-6:], x["tool_calls"], x["terminal_error"]) for x in d["sessions"]])
# lease active
print(json.load(open("test_reports/kernel_potential_audit/wave2_deepdive/capability_read/leaf_b1/evidence/ledger/ledger_report.json",encoding="utf-8"))["aep_lease_state_hist"])
```
