# GB-B1 · 通道 B 注册表（静态）· brief

> **状态**：**产出完成、未闭合**｜2026-11-07｜GB-B1 静态叶（不跑 live、不起 dev、不做 B2）。
> **写面**：`test_reports/f24gb/channelB/registry/**` + 本文件（`.trae/specs/f24-golden-baseline/ledger/b1_brief.md`）；未写四锚 / current-note / public / 产品码 / `.trae/rules` / `.opencode` / 根 `AGENTS.md`。
> **结论级别**：本文件与注册表是**静态注册与结构审计**，**不产生任何路径/覆盖点的 PASS verdict**；136 的 `executed` 仅为 f24 历史基线状态，**不是本轮执行**。

---

## 一、输入与四锚读取

- 四锚已读原文：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（`D:\eureka_agent\.trae\specs\f24-golden-baseline\`，2026-11-07）。
- 同族交接已读：`note.md`（全文，含 2026-11-07 人类进入执行授权）。
- 只读上游：
  - `.trae/specs/f24-dual-channel-suite/ledger/semantic_map.md`（153 条目；**SHA-256 = `5D26E63D794705D4FF2EA6A96BD0CB385AFBE473F02BDF4F926D829CACDC4B0A`**；mtime 2026-10-21 10:21:02）。
  - `test_reports/f24/channelB/selfcheck_audit.md` §4.2/§4.3/§4.4/§4.5（136 逐 id 映射、65 路径执行态、18 孤立路径来源）。
  - `test_reports/f24/channelB/runbook.md`（65 路径定义）、`test_reports/f24/runbook.md`（入口/护栏/环境）。
  - `test_reports/f24/channelB/**` 既有探针与案卷索引（只读）。
  - `AGENTS.md §4.13 v46 + F40`（代码级时间墙 / 唯一测试入口 / 六值 / 证据契约）。

---

## 二、计数（65 / 136 / 18）

### 2.1 触发路径 65 条

| 组 | 路径数 | 复用 | 新增 |
|---|---:|---:|---:|
| B-01 黄金路径 | 9 | 9 | 0 |
| B-02 治理链 | 14 | 14 | 0 |
| B-03 并发/委派 | 11 | 11 | 0 |
| B-04 故障/破坏 | 16 | 16 | 0 |
| B-05 边缘/组合 | 15 | 13 | 2 |
| **合计** | **65** | **63** | **2** |

**路径状态分布（本注册表的状态轴）**：`待重跑 = 7`（f24 有 `executed/equivalent/partial` 历史证据的 7 条；**复用前置门未验证，故不标复用，标待重跑**）；`未执行 = 58`；`复用 = 0`。

> 7 条历史证据路径：`B01-G01`(equivalent)、`B01-G02`/`B01-G03`/`B01-G05`(partial)、`B02-V01`/`B03-D01`/`B04-F14`(executed)。
> 每条路径含：`script` / `script_paths` / `entry`、`preflight`（实例归属 + 端口三源 + agent API + madoka UI 状态 + 路由 + provider + 输入口 + 资源 + P-N2 适配）、8 环机判（注入→agent 行为→事件流→会话状态→账本/治理→UI→导出/持久化→治理信号，每环带 `form` ∈ 等值/计数/结构/哈希/集合/波形）、证据落点、陷阱清单、`time_wall`（step 30s / case 120s / whole 300s / stall 30s / RSS 1024MB / avail 6144MB / 审批门）。
> **端口纪律**：`entry`/`script` 不含硬编码 9333/5173/23333；端口统一经 `test_reports/lib/runtime_ports.py` 解析；CDP 只连本实例口。

### 2.2 覆盖点 136 个

| 维度 | 计数 |
|---|---:|
| 总覆盖点 | **136** |
| 通道 B | 87 |
| 通道 A+B | 49 |
| 类型·语义 | 21 |
| 类型·坑 | 44 |
| 类型·动作 | 71 |
| 状态·`executed`（**f24 历史基线**） | 15 |
| 状态·`partial`（**f24 历史基线**） | 13 |
| 状态·`unexecuted` | 108 |

> `15 / 13 / 108` 与 f24 `selfcheck_audit.md` 的 `28 = 15 execution_covered + 13 execution_covered_partial` 及 `108 缺口` 一致；**不得写成 136/136 已执行或 28 条已执行**。
> 每个覆盖点均含五段链骨架：`point → path → evidence → selfcheck → red_first`；状态仅取 `unexecuted / partial / executed`，且 `this_round_status = unexecuted`、`status_basis = 历史基线，非本轮 PASS`。

### 2.3 孤立路径 18 条

`B01-G09`、`B02-V10..V14`（5）、`B03-D08/D09/D11`（3）、`B04-F01/F03/F12/F13/F15/F16`（6）、`B05-E08/E10/E14`（3）= **18**。

**处置**：全部登记为 `exemption`（豁免登记），每条记录 `candidate_points`（候选扩展点）、`reason`、`why_not_auto_extend`、`review = pending R-05 / GN-004`。**无未映射路径**；扩展映射待 R-05/GN-004 复核后另行修订，不在本轮静默改 136↔65。

---

## 三、映射来源与复核状态

| 字段 | 值 |
|---|---|
| `mapping_source` | **`f24-audit-constructed`** |
| 来源依据 | `selfcheck_audit.md §4.2` 五条构造规则 + `§4.5` 136 行逐 id 表；B-00 无 id 级映射（仅组级） |
| `mapping_verified` | **`false`** |
| 复核入口 | R-05 / GN-004（未执行） |
| 约束 | 未复核前**不得宣称 136/136 或映射已定稿** |

---

## 四、65 ↔ 136 ↔ 18 对账结果

| 检查 | 结果 |
|---|---|
| 65 路径全量注册 | ✅ 9/14/11/16/15 = 65 |
| 136 覆盖点全量登记 | ✅ 136 |
| 每点五段链齐 | ✅ 136/136 |
| 136 引用的路径全部存在于 65 | ✅ unknown = 0 |
| 47 条非孤立路径全部被 ≥1 覆盖点引用 | ✅ 47/47 |
| 18 条孤立路径无覆盖点引用 | ✅ 与审计侧构造一致（referenced ∩ isolated = ∅） |
| 65 = 47 已引用 + 18 孤立豁免 | ✅ 无未映射、无重复 |
| 路径/点状态枚举合法 | ✅ |
| `mapping_source` / `mapping_verified` 在案 | ✅（verified=false） |
| 静态审计脚本 | ✅ `audit_points.py` 25 项检查全过（exit 0） |

---

## 五、未闭合 / 未执行项（显式）

1. **`mapping_verified = false`**：136↔65 映射为审计侧构造，待 R-05/GN-004 复核；复核前不得称 136/136。
2. **18 孤立路径**：均为 `exemption` 且 `review = pending`，未获 R-05/GN-004 批准；若复核要求扩展映射，须另批修订。
3. **复用前置门未执行**：7 条历史证据路径未做 env fingerprint + 契约 `@version`/SHA-256 对账，故状态为「待重跑」，**未标「复用」**。
4. **58 条路径未执行**；**7 条待重跑**；**136 点中 108 点 unexecuted**（15 executed / 13 partial 仅为历史基线）。
5. **探针缺口**：`B05-E12`（P-N3 大文件）/ `B05-E13`（P-N4 账本高频）的探针尚未产出。
6. **安全边界待核**：`B04-F13` 需读头确认是否操作共享桥；`B04-F09` 需读头确认自起双实例；`B04-F10/F11` 受限（共享核/桥禁单方杀，仅 SI 或协调授权）。
7. **B05-E15** 为形式化登记项（无可执行脚本），保留为路径级登记。
8. **未启动 GB-B2**：未起 dev、未跑 MDLT、未产生任何 live 证据；本 brief 不宣称 B2 执行或 136/136 已执行。

---

## 六、产物与复算

### 6.1 产物

| 产物 | 路径 |
|---|---|
| 路径注册表（65） | `test_reports/f24gb/channelB/registry/path_registry.json` |
| 覆盖点注册表（136） | `test_reports/f24gb/channelB/registry/point_registry.json` |
| 孤立路径（18） | `test_reports/f24gb/channelB/registry/isolated_paths.json` |
| 静态审计脚本 | `test_reports/f24gb/channelB/registry/audit_points.py` |
| 静态审计结果 | `test_reports/f24gb/channelB/registry/audit_points.result.json` |
| 本 brief | `.trae/specs/f24-golden-baseline/ledger/b1_brief.md` |

### 6.2 复算命令

```powershell
# 1) 静态审计（开发自检；非正式证据）
python -X utf8 test_reports/f24gb/channelB/registry/audit_points.py

# 2) 正式静态证据：经 F40 唯一入口（case=120 / whole=300，>120 用 --approved-overrun）
python -X utf8 test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f24gb/channelB/registry/audit_points.py `
  --case-id gb-b1-static-audit `
  --evidence-dir test_reports/f24gb/channelB/registry/adapter_run_<UTC> `
  --case-timeout-s 120 --whole-timeout-s 300 `
  --approved-overrun --approval-ref gb-b1-static-audit-<date>

# 3) 计数速查
python -X utf8 -c "import json; p=json.load(open(r'test_reports/f24gb/channelB/registry/path_registry.json',encoding='utf-8')); q=json.load(open(r'test_reports/f24gb/channelB/registry/point_registry.json',encoding='utf-8')); i=json.load(open(r'test_reports/f24gb/channelB/registry/isolated_paths.json',encoding='utf-8')); print(len(p['paths']), p['counts']['by_group'], q['counts'], i['count'])"

# 4) f24 主表哈希（只读断言）
Get-FileHash ".trae/specs/f24-dual-channel-suite/ledger/semantic_map.md" -Algorithm SHA256
```

**适配器证据（本轮）**：

- `adapter_run_20261107/`：首次尝试 `BLOCKED(approval_required)`（whole=300s > 120s 未带审批；未 spawn）；保留作为诚实的 preflight 记录。
- `adapter_run_20261107b/`：带 `--approved-overrun --approval-ref gb-b1-static-audit-20261107` 复跑，**`PASS`（exit 0，wall_actual≈0.542s）**；落 run 级 `summary.json` + case 级 9 件（`result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans`）。该 PASS 仅指**静态审计脚本通过**，不是任何 MDLT 路径/覆盖点的产品 PASS。

### 6.3 时间墙

- 单步 ≤30s；MDLT 单案 ≤120s（本轮未跑 MDLT）；整轮 ≤5min（本轮静态审计 ≈0.6s）；stall 30s；RSS ≤1024MB；avail ≥6144MB；`finally` 按适配器记录 PID 树清理。
- >120s ≤300s 须 `--approved-overrun --approval-ref`；>300s 须 `--human-approved --approval-ref`；>5min 仍须人类跑前显式授权。

---

## 七、三段交接

- **(1) 工程过程**：读四锚 + note → 读 f24 semantic_map（136 id / 153 条目）+ selfcheck_audit §4.2/§4.4/§4.5 + f24 channelB runbook（65 路径）+ AGENTS v46/F40 → 构造 `path_registry.json`（65）、`point_registry.json`（136 五段链）、`isolated_paths.json`（18 豁免）→ 写 `audit_points.py` 静态审计 → 开发自检 exit 0 → 经 F40 适配器正式复跑 PASS。
- **(2) 交接状态**：**GB-B1 产出完成、未闭合**。`mapping_verified=false`；18 孤立路径豁免待 R-05/GN-004；复用前置门未执行；**未进入 GB-B2**。
- **(3) 最终结果**：65 路径 / 136 点 / 18 孤立全部登记并双向对账；136 状态 = 15 executed（历史基线）+ 13 partial + 108 unexecuted；7 路径待重跑 + 58 未执行；静态审计 25 项全过（adapter PASS，静态 only）。**不宣称 B2 执行、不宣称 136/136 已执行、不宣称任何产品 PASS。**
