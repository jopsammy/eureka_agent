# f24 GB-A1 · 最终整合重跑 · brief（修复后六值账本）

> **角色**：f24 A1 最终整合重跑叶（受影响项重跑 + 未受影响项复用门复核 + L1-g/typecheck 收口）。
> **日期**：2026-11-07｜**授权**：人类已授权 A 类就地修、B 类逐条二分、C 类先 triage；Wave 1 A/B/C/D 已完成。
> **唯一入口**：一切正式执行经 `test_reports/_harness/test_entry_adapter.py`（F40）。未直跑 vitest/tsgo 作证据。
> **写面（已守）**：`test_reports/f24gb/channelA/static/final/**` + 本文件；**未写** f24 原证据 / `current-note` / `public/` / 产品码 / 规则；**未覆盖** `numbers_a1.json`。
> **规划三问**：Q1=否｜Q2=是｜Q3=是｜定档=L2（多片编排 + 共享资源/写面；方案已由委派固定，本叶按既定 brief 执行）。
> **不宣称 A1 / GB1 / C-GB-1 闭合**（见 §5）。

---

## (1) 工程过程

1. 读齐前置：`a_fix_brief` / `r9_classification` / `l1e1_triage` / `resource_opt_brief` / `a1_brief` / `a1_retry_brief` / `numbers_a1.json` / `retry/results.json`。
2. 采集本轮环境指纹 + 契约 hash：`final/gate_probe.py` → `final/env_fingerprint_final.{json,txt}`、`final/contract_hashes.json`（`public/schema/**` 44 files，digest `0F18FF24…35EB`，max mtime 2026-11-06 21:17）。
3. **受影响项重跑（全部 F40，证据落 `final/evidence/`）**：
   - R7 `L0-e-node`：原生 `tsgo.exe --noEmit -p tsconfig.node.json --composite false --singleThreaded`（1024 门）→ **PASS**，peak child 766.8MB。
   - R8 `L0-e-web`：`node tsgo.js --noEmit -p tsconfig.web.json --composite false --singleThreaded`（暖增量 cache；1536 门）→ **PASS**，peak child 1068.8MB。
   - `L0-a` / `L2-c-1`：`pytest tests/contract -q` → **PASS 114/114**（A 类 fixture 修复后）。
   - `L1-a-1`：`run_l1_a1_final.py`（OUTDIR 重定向 final/）→ **PASS 282 + 14 subtests**。
   - `R9 4 files / 6 tests`：`run_rb_batch --list-file r9_4files.txt` → **FAIL（known/intentional）** 30P + 2F。
   - `L1-e-1`：`run_f27_cluster_actions.py` → **PASS 43/43**。
   - `L1-g R4/R5`：`run_rb_opt.py --node-options "--max-old-space-size=256 --max-semi-space-size=4"`（1536 renderer 例外）→ **PASS 6/6、11/11**，peak total 1428.4 / 1434.8MB。
4. **未受影响项复用门**：`final/build_final.py` 对 26 个 PASS shard 做 env + 契约 hash + 时间戳 + **修复写面不交叠** 四项门判；`final/gate_selftest.py` 做门判红先证（4 RED 命中 / 3 GREEN 不命中，`all_ok=true`）。→ `final/reuse_gate.json`（26/26 = REUSE）。
5. 产物：`final/numbers_a1_final.json`、`final/known_diffs_final.md`、本文件。

---

## (2) 交接状态

| 值 | 计数（34 片/腿） |
|---|---:|
| PASS | **32** |
| FAIL | **2** |
| BLOCKED | **0** |
| UNDECIDABLE | **0** |
| STALL | **0** |
| TIMEOUT | **0** |
| **复用门** | **26/26 REUSE（全过）** |

- **2 个 FAIL 均为 known/intentional**：`R0/Fva-6tests`（Fva2B3 `FV-2a`/`FV-2b`）与 `L1-g`（同一 Fva2B3 文件；135 文件中 134 PASS / 1 FAIL / 0 BLOCKED）。**无未归因新产品红**。
- **附加腿**：`typecheck:web` 暖增量 = **PASS**（peak total 1096.3MB）；**冷构建 = BLOCKED 保留**（活集下限 ~1510.5MB / total 1537.9MB > 1536，未改用 2G，不写 PASS）。
- **状态**：受影响 8 项已重跑取证；未受影响 26 项经门复用；L1-g 无 BLOCKED 残余。**A1 静态部分可进入下一步，但 A1 整体未闭合**（见 §5）。

---

## (3) 最终结果

### A1 是否可闭合？

**A1 = 未闭合（但静态部分可交付/可进入下一步）。**

- 已消解：Wave 1 的 4 FAIL（R7/R8/L0-a/L2-c-1/L1-a-1）与 L1-e-1 的 6 测试全部转 PASS；原 14 BLOCKED 已全部降为非 BLOCKED（R4/R5 用 heap256 转 PASS）；复用门 26/26 全过。
- 未消解：
  1. **intentional-red 2**（Fva2B3 `FV-2a`/`FV-2b`）——须 s0601 补 `unknown→running` 契约边，非本轮可修。
  2. **typecheck web 冷构建 BLOCKED**——1536 近物理边界；暖增量已 PASS。
  3. **A2 live（L3–L5）未执行**——本叶范围外（不跑 live）。

### 未覆盖项（显式，不静默）

- **L1-g 未全量重跑 135**：采用 129 复用（门通过）+ 2 重跑（R4/R5）+ 4 经 R9 重跑（3 stale 转绿 + 1 intentional 红）= 135 全覆盖。覆盖声明见 `numbers_a1_final.json.extra_legs[L1-g:detail]`。
- **A2 live / SI / 红队 RT**：未执行（非本叶范围）。
- **typecheck web 冷构建**：本轮未重跑（沿用 resource_opt 证据，时间戳稳定），仅记录残余。

### 与 C-GB-1 的差距

- C-GB-1 要求「L0–L2 全部入口可复跑 + 无未归因新产品红」：
  - 「可复跑」✅（每片均有 F40 入口 + 证据）。
  - 「无未归因新产品红」✅（2 FAIL 均归因 intentional，owner = 模块4/模块0 s0601）。
- 差距：
  1. **intentional-red 2 未消解** → 静态"全绿"不成立（设计上须待 s0601）。
  2. **typecheck web 冷构建 BLOCKED** 残余（资源口径依赖 f39 是否接受暖 cache / 是否批 2G）。
  3. **A2 live（L3–L5）未执行** → C-GB-1 的 live 部分缺口完全未覆盖。
- 结论：**静态 A1 可交付并进入下一步；C-GB-1 = 未达成**（差 s0601 + A2 live + 冷构建裁决）。

### 关键校正（相对任务预期）

- 任务预期"L1-g 4 known-red 不变"。**实际：4 条 known-red 中 3 条是 stale-red，已被 B 类修绿**（R0RedF4ParentSurface / R0M13TerminateRecord / R0RedH2Terminate），只剩 **1 个 known-red 文件（Fva2B3，2 intentional 用例）**。这是 B 类修复的预期结果，非回归；已写入 `known_diffs_final.md §二`。

### 证据索引

- 六值账本：`test_reports/f24gb/channelA/static/final/numbers_a1_final.json`
- 复用门：`.../final/reuse_gate.json`｜门判红先证：`.../final/gate_selftest.json`
- 差异：`.../final/known_diffs_final.md`
- 环境/契约：`.../final/env_fingerprint_final.{json,txt}`、`.../final/contract_hashes.json`
- F40 逐案证据：`.../final/evidence/{pytest,R7,R8,L1-a-1,L1-e-1,R9,L1-g}/<case>/`（run 级 `summary.json` + case 级 9 件）
- 原始日志：`.../final/logs/`

### 时间墙

- 每案经 F40：case ≤120s / whole ≤300s；>120 用 `--approved-overrun --approval-ref A1-FINAL-20261107`；无 >300s、无 >5min、无无界循环；未跑 live。所有 case 均自然退出（最长 18.3s），无 STALL/TIMEOUT/超墙。
