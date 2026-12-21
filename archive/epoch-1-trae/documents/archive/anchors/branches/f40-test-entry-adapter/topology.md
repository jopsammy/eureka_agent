# F40 测试入口适配器 —— 结构面（topology.md）

> **锚点**：任务四锚之结构面。结构 = 工作图 / 冲突图 / 独立集 / 委派 / 调度 / 回退；判据 = `spec.md`，执行 = `tasks.md`，证据 = `checklist.md`。
> **层级**：group lead（中层语义层 owner）= 本文件维护者；**不自行宣称闭合**。
> **状态**：未闭合。

---

## 一、工作图（节点 / 依赖 / 独立集）

```text
W0 [group lead]  冻结组级契约：四锚 + note + 变更文档 + 写前闸门
      │
      ▼
W1 [general/writer 叶]  实现 adapter + README + self-test，落自测证据
      │
      ▼
W2 [GN-004 R1 独立审查]  四锚原文 + 代码 + 自测证据 → HARD/SOFT_BLOCK 判定
      │
      ├── 有 HARD/SOFT_BLOCK → W1b [writer 叶，续接/重派] 修复 → W2b [GN-004] 重审
      │
      ▼ R1 无硬阻断（警示放行；soft findings 转 R1b）
W2c [writer 叶 + GN-004 R1b]  关闭 R1 soft findings + O5 → 复验
      │
      ▼ R1b 无硬阻断
W3 [general/trial 叶]  用适配器真实试用（python -c + 现有短脚本），落试用证据
      │
      ▼
W4 [GN-004 终审]  纳入试用证据，确认无硬阻断
      │
      ▼
W5 [group lead]  验收整合、残差登记、台账、汇报（不宣称闭合）
```

### 1.1 节点职责与边界

| 节点 | 角色 | 负责 | 不负责 | 可写面 |
|---|---|---|---|---|
| **W0** | group lead（本会话） | 冻结组级契约、四锚、note、变更文档、写前闸门 | 不写 adapter 代码、不代叶实现 | `.trae/specs/f40-test-entry-adapter/**`、`.trae/documents/20261107_...md` |
| **W1** | writer 叶（`general`） | `test_entry_adapter.py` + `README.md` + `--self-test` + 自测证据 | 不写四锚 / 不改现有测试脚本 / 不写产品代码 | `test_reports/_harness/**`、`test_reports/f40_test_adapter/self_test/**` |
| **W2/W2b/W4** | GN-004 独立审查 | 独立读四锚原文 + 代码 + 证据，出 HARD/SOFT_BLOCK | 不改代码、不代修 | `test_reports/f40_test_adapter/gn004/**`（仅落审查记录） |
| **W3** | trial 叶（`general`） | 真实试用 adapter（短脚本 + `python -c`），落试用证据 | 不改 adapter、不改现有脚本、不跑 f39 live | `test_reports/f40_test_adapter/trial/**` |
| **W5** | group lead | 验收、交叉校验、残差、台账、汇报 | 不自行宣称闭合 | `.trae/specs/f40-test-entry-adapter/**`、`test_reports/f40_test_adapter/**`（汇总） |

### 1.2 独立集

- **独立集 I1**：{W0}（必须最先，无依赖）。
- **独立集 I2**：{W1}（依赖 W0；单写 artifact）。
- **独立集 I3**：{W2}（依赖 W1；只读审查）。
- **独立集 I4**：{W1b → W2b}（条件触发；有阻断才进入）。
- **独立集 I5**：{W3}（依赖 W2 无硬阻断；只读消费 adapter）。
- **独立集 I6**：{W4}（依赖 W3；只读终审）。
- **独立集 I7**：{W5}（依赖 W4；整合汇报）。

> **为什么本批串行**：核心 artifact 单一（adapter + 证据），GN-004 与 trial 都消费同一 artifact 且 GN-004 的修复回路会改变 artifact；并行 trial 会在待修版本上产生无效证据。故按依赖串行，不为了并行而并行。

---

## 二、冲突图（写面冲突）

| 冲突边 | 冲突面 | 处置 |
|---|---|---|
| W0 ↔ W1 | `.trae/specs/f40-test-entry-adapter/**`（W0）vs `test_reports/_harness/**`（W1） | 写面不相交；W0 冻结后 W1 只读四锚 |
| W1 ↔ W2 | `test_reports/_harness/**`（W1 写）vs 同目录（W2 只读） | GN-004 **只读**代码；审查记录写 `gn004/**` |
| W1 ↔ W3 | adapter 代码 vs 运行证据 | W3 不改代码；只写 `trial/**` |
| W2 ↔ W3 | 审查记录 vs 试用证据 | 目录分离（`gn004/**` vs `trial/**`） |
| W1 ↔ W1b | 同一 adapter 文件 | **同一 writer 叶续接（task_id）**，不并行双写；若重派则记录 `previous_task_id` |
| 任何节点 ↔ 禁写面 | `AGENTS.md` / `current-note.md` / `public/**` / `opencode/**` / `.eureka/**` / f39/f24 产品代码 / 共享核桥 / Cherry | **硬禁止**；不产生授权 |

---

## 三、委派契约（rules-7-a §八）

### 3.1 W1 writer 叶

```yaml
委派契约:
  角色: 叶（writer）
  边界: 负责 test_entry_adapter.py + README.md + --self-test + 自测证据；不负责四锚、GN-004、trial、产品代码、现有脚本改动
  交付物:
    - test_reports/_harness/test_entry_adapter.py
    - test_reports/_harness/README.md
    - test_reports/f40_test_adapter/self_test/<run_id>/**（summary.json / time_wall.json / 每场景证据）
  消费者: group lead（验收）、GN-004（审查）、trial 叶（使用）
  验收: spec.md H1–H12 + C1–C9；自测 S1–S9 全绿；无 PIPE；无 orphan；六值字段完整
  失败回退: 回到 W0 冻结契约；由 group lead 重派（记录 previous_task_id）或接管（留痕）
  拓扑依赖: 依赖 W0 四锚；串行；无并行写面
  成本窗口: 单次自测 <60s；代码级墙；禁长轮询
  独立复核: group lead 验收 + GN-004 独立审查（自审不算）
```

### 3.2 W2 / W2b / W4 GN-004

```yaml
委派契约:
  角色: 独立审查（GN-004）
  边界: 独立读四锚原文（spec/topology/tasks/checklist）+ note + 代码 + 自测/试用证据；出 HARD / SOFT_BLOCK / 通过
  交付物: 审查结论 + 阻断项清单 + 证据引用（落 test_reports/f40_test_adapter/gn004/**）
  消费者: group lead（修复派发）、W1b（修复输入）
  验收: 结论明确；HARD/SOFT_BLOCK 必附证据与定位；不得只看摘要
  失败回退: GN-004 不可用 → 按 rules-0 §8 降级流程（人类知悉 + 人工 checklist），不得伪装已执行
  拓扑依赖: 依赖 W1（及 W3 的 trial 证据，终审时）
  成本窗口: 只读审查；不跑长测试
  独立复核: 审查者与实现者隔离
```

### 3.3 W3 trial 叶

```yaml
委派契约:
  角色: 叶（trial）
  边界: 用 adapter 跑真实短测试；不改 adapter、不改现有脚本、不跑 f39 live、不接 dev/核/桥/Cherry
  交付物:
    - test_reports/f40_test_adapter/trial/**（每 case result.json / stdout / stderr / summary.json / time_wall.json）
  消费者: group lead（验收）、GN-004（终审）
  验收: T1 python -c print('ok') = PASS；T2 现有短脚本 check_independent_set.py --check-order = PASS；无 orphan；写面合规
  失败回退: 回到 W1 修复 → W2 重审 → 重跑 trial
  拓扑依赖: 依赖 W2 无硬阻断
  成本窗口: 单次 ≤300s；实际应在数秒内完成
  独立复核: group lead 交叉校验 + GN-004 终审
```

---

## 四、调度（串并行 / 宽度 / 深度）

- **串行主链**：W0 → W1 → W2 →（修复回路）→ W3 → W4 → W5。
- **并行宽度**：本批 **1**（单 artifact + 审查/试用消费同一版本）。
- **嵌套深度**：group lead（本会话）→ 叶（writer / trial / GN-004）；默认可用，本批不再向下建中层（叶规模未到需要）。
- **装置窗口**：无 dev / 核 / 桥 / Cherry；仅本地 Python 进程；并发 ≤ `--parallel`，默认低。
- **资源门**：每次 spawn 前 `avail >= 6144MB`；运行中 RSS ≤1024MB；不满足 → 降并发 / 串行 / `BLOCKED`，不删墙。

---

## 五、竞态与共享口径

| 共享口径 | 冻结值 | 消费者 |
|---|---|---|
| 六值状态 | `PASS/FAIL/BLOCKED/UNDECIDABLE/STALL/TIMEOUT` | writer / trial / GN-004 / group lead |
| 墙字段 | `wall_actual/wall_limit/wall_violation` | 同上 |
| 审批门 | `>120s` → `--approved-overrun`+ref；`>300s` → `--human-approved`+ref | writer 实现 / trial 使用 / GN-004 审查 |
| 证据目录 | `<evidence-dir>/<case-id>/` | writer / trial / GN-004 |
| 退出码 | 0 全 PASS / 1 有非 PASS / 2 参数审批 preflight / 3 内部错误 | writer / trial / GN-004 |
| 脚本解析 | `.py` → `sys.executable`；否则 `shutil.which` | writer 实现 / trial 使用 |

---

## 六、回退点

| 回退点 | 触发 | 回到 | 接管 |
|---|---|---|---|
| R0 | W0 契约争议 | 人类裁决 | group lead |
| R1 | W1 实现失败 / 自测红 | W0 冻结契约 | group lead 重派 / 接管 |
| R2 | W2 HARD/SOFT_BLOCK | W1 修复（同 task_id 续接或重派） | writer 叶 |
| R3 | W3 trial 失败 | W1 修复 → W2 重审 | writer 叶 |
| R4 | 资源门不满足 / 超墙 / 卡死 | 立即停手、保留 partial 证据、返回闸门包 | group lead → 上级 |
| R5 | GN-004 不可用 | rules-0 §8 降级（人类知悉 + 人工 checklist） | group lead |

---

## 七、三值状态

| 节点 | 状态（三值） | 说明 |
|---|---|---|
| W0 | 已完成 | 四锚 + note + 变更文档冻结；s0401 = ALLOWED |
| W1 | 已完成 | writer 交付；group lead 验收通过（self-test 7.312s，无 orphan） |
| W2 | 已完成（R1 警示放行） | GN-004 R1：无 HARD/SOFT_BLOCK；8 soft findings + O5 转 R1b |
| W2b | 已完成（FIX-1~5） | group lead 验收发现项已由 writer 同 task_id 修复 |
| W2c | 已完成（R1b 复核通过；R1c 补 S12） | R1 soft + O5 关闭；self-test 9.567s / 15 场景 |
| W3 | 已完成（待 R2 终审） | trial 3 runs / 4 cases 全 PASS；无 orphan / 无 wall_violation |
| W4 | 进行中 | R2 终审（含 trial）待拉起 |
| W5 | 未开始 | 待 W4 |

> 状态更新只用于过程可见；**任何节点完成都不等于整体闭合**。

---

## 八、假设清单（已验证 vs 推断）与重开条件

### 8.1 已验证（有实体证据）

| # | 假设 | 证据 |
|---|---|---|
| A1 | Python 3.13.5 + psutil 7.2.2 可用 | group lead 命令输出 |
| A2 | 代码级墙 = `Popen` + watchdog + `time.monotonic`；无 PIPE / 无 `subprocess.run(`；taskkill 仅 `/PID` | 源码检索 + GN-004 R1 独立复核 |
| A3 | 自测 S1–S9 全 pass、总墙 <60s、无 orphan | `self_test/20261106T170439Z_28936/summary.json` |
| A4 | case 墙不含 preflight（FIX-1） | S5 `wall_actual=0.0`；`_spawn` 设 `_start_mono` |
| A5 | 审批门拒绝/放行成立 | S5 / S6a / S6b / S6c |
| A6 | 并行 3 case 全 PASS + 独立证据目录 | S4 |
| A7 | 资源合成判定 + 并发 cap 成立 | S8（纯函数） |
| A8 | 写面合规（无禁写面写入） | 变更文件清单；`.eureka` 例外见 O8 |

### 8.2 推断 / 未验证（不得当绿）

| # | 假设 | 状态 |
|---|---|---|
| B1 | 现有脚本可经 `--script` 兼容运行 | 仅 README 配方；**待 W3 trial** |
| B2 | `check_independent_set.py --check-order` 经适配器 PASS | **待 W3 trial** |
| B3 | `conhost.exe` 排除不会掩盖真实 orphan | 仅推理 + S7 空；**未做对抗** |
| B4 | `EST_CASE_MB=2048` 并发启发式足够保守 | **无真实压力验证** |
| B5 | detached 孙进程逃逸风险可接受 | 文档化残余；**未测试** |
| B6 | `BLOCKED(resource)` 端到端成立 | **S11（preflight）+ S12（runtime RSS）均通过** |

### 8.3 重开条件（任一命中 → 重读拓扑并重排）

1. GN-004 R1b 报 HARD/SOFT_BLOCK。
2. W3 trial 失败或暴露脚本不兼容。
3. 发现写面越界，或 `.eureka/skills/**` mtime 归因被证实为 F40 写入。
4. 真实负载下资源门 / 并发降级行为与证据不符。
5. CLI / 六值 / 证据契约被再次修改（冻结后）。
6. 非 Windows 或无 `psutil` 环境。
7. O5（whole 墙耗尽后仍排队 spawn）未修复或未验证。
8. 证据 artifact 被删除 / 不可复算。

---

## 九、2026-11-08 H 裁决对齐后的状态 / 排期（append-only）

> **性质**：结构面登记。**不执行**测试、不跑 live、不改根 AGENTS/current-note。口径见 `spec.md §十四`；逐项见 `ledger/w3h_f40_brief.md`。

### 9.1 节点状态（H 裁决后）

| 节点 | 三值 | 说明 |
|---|---|---|
| G1–G6 | **接受** | 技术判据满足；证据沿用既有，未新增运行期证据 |
| G7 | **待人类（当前不可判定为已签）** | 签收记录未落 f40 证据面；本叶不代签 |
| H-1 | **G1–G6 接受 / G7 待** | 人类裁决原文「接受签收」；记录待人类/主线程落盘 |
| H-2 | **全局强制（文本已上提）** | 本叶只登记效力，不改根 AGENTS |
| H-3..H-7 | **口径已定** | A / C / A / N0 / R2 非 F40 |
| H-8 | **待主线程 closeout** | 只改文档引用；不改判据；非 current-note |

### 9.2 W7-5 残余排期（H 裁决后）

| 残余 | 口径 | 排期 |
|---|---|---|
| 脚本迁移 | H-5：不设全局批次，各 owner 就地适配 | W7-5（按支线使用） |
| CI 强制拦截 | 未裁决，本批不做 | W7-5 / 后续 |
| 非 Windows（N1–N3） | H-6：N0 立即；N1–N3 后置 | 后续按需 |
| O4（后代清理） | H-3=A：只保一级事故；不自动清扫 | W7-5 按需 |
| O6（avail 未知） | H-4=C：默认 BLOCKED；`--allow-unknown-avail`→degraded=true | 随 N3 |
| O8（`.eureka/skills/**` mtime） | H-7：非 F40；写者不可判定 | 另立取证（如需） |

### 9.3 写面

- 本批只写 `.trae/specs/f40-test-entry-adapter/**`；**未写**根 `AGENTS.md` / `current-note.md` / `public/**` / 产品码 / rules。
- 拓扑串并行不变；H-5 明确**不新增全局迁移批次**（不改变本文 §四/§八的调度判据）。
