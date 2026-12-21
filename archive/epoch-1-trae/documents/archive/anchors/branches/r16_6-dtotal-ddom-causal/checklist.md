---
task: r16_6-dtotal-ddom-causal
type: checklist（证据面：判据→证据映射/双通道/硬闸门/盲审/停手条件）
created: "2026-11-19"
---

# R16.6 · checklist

## C0–C7 闭合判据 → 证据映射

| # | 判据 | 证据（路径） | 硬闸门 |
|---|---|---|---|
| C0 | 四锚存在且记录 H-2/H-5/H-T/H-8/H-O/H-6/H-C2 | `.trae/specs/r16_6-dtotal-ddom-causal/{spec,topology,tasks,checklist,note}.md` | 缺一 → 未进入执行 |
| C1 | C0-OFF 代表树 n≥21 valid；C0-ON 同实例/同 ramp n≥21 | `r16_6/arms/C0-OFF/aggregate.json` + `C0-ON/aggregate.json` + `BASELINE.csv` | valid <21 → `UNDECIDABLE` |
| C2 | `D_total` 是首屏产品 KPI，D_DOM 只作机制 | `R16_6_REPORT.md` 首屏 + `R16_6_GATE.json` | 任何倒置 → FAIL |
| C3 | observer ON/OFF paired `D_total` 差 ≤15ms | `BASELINE.md` paired 表 + `analysis/paired.json` | >15ms → OFF 为基线（口径改写留痕） |
| C4 | invalid 按 reason 分层 + 与快慢相关性披露 | `BASELINE.md` §invalid + `analysis/invalid_strata.json` | 未分层 → FAIL |
| C5 | 代表树 `label_count>1 / node_count≥10`；与 2-node 差 ≤10% 或声明外推边界 | `fixture/README.md` + `BASELINE.md` §repr | 未达 → B1b `BLOCKED`/外推边界（不得合成） |
| C6 | 逐样本 `|D_total − (A_main+B_render)| ≤2ms` | `analysis/identity.json`（每样本） | 超差 → `FAIL(identity)` |
| C7 | C2 pilot 7 对：`D_total ≥90ms`、`D_DOM_MO ≥45ms`、paint 不劣化 >15ms、不变量 | `arms/C2/paired_pilot.json` | 语义不变量失败 → `FAIL(semantic)` |
| C8 | C2 clean 21 对（pilot 通过后） | `arms/C2/paired_clean.json` | 同上 |
| C9 | 独立 paint observer ≤15ms 或 ≤5%，≥90%；H-A/H-B/UNDECIDABLE | `arms/PAINT-IND/selfcheck.json` + `CAUSAL.md §B` | 失败 → paint `UNDECIDABLE` |
| C10 | root/subtree commit、notify 源、runId/terminalId、commit seq 有值或 `null+reason` | `INSTR/**` + `DECOMP.md` §instr | 静默 0/False → FAIL |
| C11 | 每个新指标红先证（RED=AssertionError / GREEN 通过） | `_harness/redfirst.json` | 缺 → `UNDECIDABLE`（器械） |
| C12 | 器械自检（MO 命中>0 / commit 观测 / terminal ingress>0 / owner 前后一致） | 各 case `selfcheck` + `shared/owners_before_after.json` | 不成立 → 该案 `UNDECIDABLE` |
| C13 | F40 九件套齐全；cleanup PASS；共享面未触 | `arms/*/**`（result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans）+ `cleanup_final.json` | 缺 → 不 PASS |
| C14 | 未写 `current-note.md` / `public/` / 主进程 / 桥 / 核；产品默认值未变 | `git status` 快照 + 写面登记 | 越界 → 停手 + 闸门包 |
| **G2** | N/A | 执行线程不写 `current-note.md`；由主线程 closeout | — |

## 双通道设计（§4.13）

- **通道 A（机械化）**：harness 的 identity / selfcheck / redfirst / selftest + 聚合与统计（配对、分层、恒等式）。判据可复算。
- **通道 B（机械活测 MDLT）**：真实 dev 实例 + 提示词注入 `deepseek-flash` → 真实停止 → DOM 终态。每案断言链：终端事实 ingress>0 → commit 观测 → MO flip=1 → `t_ui` 命中 → identity。
- **通道 B 触发路径**：复用 R16.5 `probe_r165.py`（copy-modify）；不新增不可复跑的手工路径。
- **通道 B 机判判据**：`t_ui` 非空、flip=1、layout/label/node 指纹、`D_total`/`D_DOM_MO`/`D_DOM_paint` 数值与恒等式；禁开放描述。
- **陷阱规避**：无 DOM needle 单判据；无固定长轮询；无仅 UI 点选代替行为链；face 早退必须归类 invalid；不 retry 同号。

## 硬闸门（顺序）

1. G-C0 四锚齐 → 才可 A1/A2/A3。
2. G-A1 redfirst（RED 成立）+ selftest PASS → 才可 B0。
3. G-B0 preflight PASS + owner 一致 + avail ≥6144MB → 才可 B1a-p。
4. G-B1a micro pilot 有效且 identity 成立 → 才可代表树采样。
5. G-B1a paired ≤15ms（或口径改写留痕）→ 才可 B1d。
6. G-B1d paint 门 → 才可 B1e。
7. G-B1e pilot 7 对门 → 才可 21 对。
8. G-A4 交付齐 + cleanup PASS → 才可 A5 / 闭合。

## 盲审（GN-004）

- 按需拉起（A5）；反馈仅输入，不发放 PASS。
- 关注：`D_total` 是否首屏；`BLOCKED`/`UNDECIDABLE` 是否被写成 PASS；invalid 是否被静默剔除；代表树是否真实（非合成）；paint 自检是否独立。
- SOFT_BLOCK / HARD_BLOCK 原文附证据送人类，不自行判「无效」。

## 停手条件

| 条件 | 动作 |
|---|---|
| 器械自检不成立 | 该案 `UNDECIDABLE`；不得报产品红/绿 |
| 红先证不成立（判据恒真） | 停，修判据，不得继续判绿 |
| 共享 owner 漂移 | `BLOCKED(shared_owner_drift)` + 清场 + 上报 |
| avail <6144MB / RSS >1024MB | `BLOCKED(resource)` + 清场 |
| 单案 >120s / 整轮 >300s / stall >30s | 适配器终止 + `TIMEOUT`/`STALL`；不得重试同号 |
| 任何 >5min 单轮 | 先取人类显式授权，否则禁跑 |
| 越界写（public/主进程/桥/核/current-note/产品默认值） | 立即停手 + 闸门包 |
| 代表树不可得 | B1b `BLOCKED(no_representative_tree)`；不合成 |
