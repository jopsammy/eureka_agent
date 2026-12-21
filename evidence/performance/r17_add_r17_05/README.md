# r17_add_r17_05 · 桥/核四层状态对照作业卡（r17add_bridge_kernel_state）

> 归属：F701-a 叶 L2（执行叶）。共享库 `test_reports/r17_add_r17/_harness/r17add_lib.py` 冻结 v1，只读。
> 状态：**not_run**（本叶只做 `py_compile` / `--dry-run` / 纯函数自检；dev-77 活测由中层串行执行）。

## 1. 目的与边界

- recipe_id：`r17add_bridge_kernel_state`
- version：`1.0.0`
- 场景：选一个已知会话，对同一会话做四层 state 对照并逐层给 verdict——
  - **L0 核进程 state**：`GET http://127.0.0.1:23349/session/<kernel>/state`（`F.kernel_state`）
  - **L1 桥 state**：`GET http://127.0.0.1:8788/api/session/<kernel>/state`（`F.bridge_state`）
  - **L2 cherry 登记簿**：`agents.db` → `sessions` 行（`F.cherry_row`）
  - **L3 渲染层 DOM**：`F.snap` 的会话选中态 / 节点字段 / detail 读面。
- 双路径契约：目标选择走 `L.dual_click`；只有 `real_pointer` 计入用户路径，**四层全一致时 PASS 仍必须 `basis=real_pointer`**；`--pointer-mode dom` 只能 `OBSERVED_ONLY`。
- 只读纪律：GET 只读端点 + sqlite `mode=ro`；不写产品 / 核 / 桥 / `public/`；不重启栈；不 spawn 子进程。

## 2. 输入与调用

CLI（共享 parser + 本 case 追加 `--dry-run`）：

```text
--case-id <id> --out-dir <run-scoped dir> \
--pointer-mode {real|dom|both} --target <cherry id|auto> --n <samples> \
--case-wall <sec> --stall-s <sec> [--dry-run]
```

干跑（不连 CDP，打印计划 JSON 后 exit 0）：

```powershell
python test_reports/r17_add_r17/_harness/r17add_case_state_compare.py `
  --case-id dry-state-compare `
  --out-dir test_reports/r17_add_r17_05/runs/<utc> `
  --target <cherry id> --n 2 --dry-run
```

正式执行（唯一证据入口 = F40 适配器）：

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/r17_add_r17/_harness/r17add_case_state_compare.py `
  --script-arg --out-dir --script-arg <evidence-dir>/<case-id> `
  --script-arg --target --script-arg <cherry id> `
  --case-id r17add-bridge-kernel-state-01 `
  --evidence-dir <evidence-dir> `
  --mdlt-gate hard `
  --manifest .opencode/skills/mdlt-machinery/references/manifests/r17add_bridge_kernel_state.md
```

- `--target auto` → 取侧栏当前选中会话；两者都取不到 → `BLOCKED(no_target_session)`。
- `--n` = 采样次数（clamp 1..6）；每个样本独立判，最终以末样本为主并列出各样本 verdict。
- `--pointer-mode both` 仅因「选中会话」幂等 / 非破坏而允许同目标；与停止类 destructive 控件不同。

## 3. 执行链（P0–P3）

| 阶段 | 动作 | 关键产物 |
|---|---|---|
| P0 | `run_preflight`（页面 / 核 / 桥 / provider / 输入口 / 资源） | `preflight.json` |
| P1 | 解析 target cherry → 侧栏可见则 `L.dual_click` 选中 → 采样 n 次四层读取 | `progress.txt` / `phases.jsonl` |
| P2 | `judge_layers` 纯函数判存在 / 标识 / 状态 + 红先证 | `result.json` / `selfcheck.json` / `red_first.json` |
| P3 | 墙实际值 / run-scoped 唯一 / 无孤儿 | `time_wall.json` / `phases.jsonl` |

### 判据（无容差）

- **存在**：四层各自 `observable`；缺失层记 `layer_missing[{layer,why,code}]`，逐条归因，**不得容差掩盖**。
- **标识**：`kernel state.session_id`、`bridge state.session_id`、`agents.db.kernel`、DOM 节点 `data-r9-session-id` 均须与映射 kernel 一致；DOM 节点 id 须等于目标 cherry。
- **状态**：kernel `state` vs bridge `state` 小写归一后逐字相等；`terminal_event_id` / `run_start_seq` **精确相等**（不设时间容差）；DOM 节点 `terminated` 与核 terminal 存在性互证（仅节点渲染时可比）。

### 四值映射

| 情况 | 结论 |
|---|---|
| 无目标会话 / 目标在四层均不存在 / 前置门失败 | `BLOCKED` |
| 全部读取均未发生（器械不可观测） | `UNDECIDABLE(instrument_no_observation)` |
| 有核映射但 `agents.db.agent_session_id` 为空（可能未发送会话或登记缺口） | `UNDECIDABLE(layer_missing:no_kernel_mapping)` + 归因 |
| 某层缺失（agents.db 行缺失 / 桥或核 404 / DOM 无 item&node）或任一层存在/标识/状态不一致 | `FAIL`（带 `layer_missing` / `diffs`） |
| 四层全存在且一致，且选择为真实指针 | `PASS`（basis=`real_pointer`） |
| `--pointer-mode dom` 且四层一致 | `OBSERVED_ONLY`（永不 PASS） |

> 注意：四层一致但无真实指针证据（侧栏项不可见导致无法选中）时，PASS 降级为 `UNDECIDABLE(user_path_basis_unavailable)`——PASS 不得无路径。

## 4. 选择器 / API 假设

| 用途 | 假设 |
|---|---|
| L0 核 state | `F.KERNEL` = `http://127.0.0.1:<runtime_ports.kernel or 23349>`；`GET /session/<kid>/state`；字段 `state/seq/terminal_reason/terminal_event_id/run_start_seq` |
| L1 桥 state | `F.BRIDGE` = `http://127.0.0.1:<runtime_ports.bridge or 8788>`；`GET /api/session/<kid>/state`；字段 `state/terminal/run_start_seq` |
| L2 登记簿 | `test_reports/r17/arms/clean/userData-77/Data/agents.db` → `sessions(id,agent_session_id,parent_session_id,created_at,updated_at,model)` |
| L3 会话项 | `[data-testid="session-item-<cherry>"]`（存在 / `aria-current|aria-selected|active` 选中态） |
| L3 集群节点 | `[data-cluster-node="<cherry>"]`；属性 `data-cluster-state` / `data-cluster-terminated` / `data-r9-session-id`（kernel id） |
| 读失败面 | `snap().bodyHasReadFail` 或 body 含「读取失败」 |

## 5. 产物与命名

- 证据目录：`<evidence-dir>/<case-id>/`（run-scoped 唯一）。
- 文件：`preflight.json`、`result.json`、`time_wall.json`、`selfcheck.json`、`red_first.json`、`phases.jsonl`（+ 适配器日志）。
- `result.json` 关键字段：`layers`（L0–L3）、`judge`、`layer_missing`、`diffs`、`layer_verdict`、`basis`、`samples`、`selection_evidence`。
- manifest：`.opencode/skills/mdlt-machinery/references/manifests/r17add_bridge_kernel_state.md`。

## 6. 已知缺口 / 未做项

- **未活测**：本叶被禁止对共享 dev-77 真实运行/点击；`result.json` 不存在，状态 `not_run`。
- **未注册 recipes.yaml**：`recipes.yaml` 属组级冻结面，本叶不得修改；需组级 lead 追加两条 recipe 注册。**注册前 `--mdlt-gate hard` 会以 `recipe_unknown` 拒绝（BLOCKED），不得用 `--allow-gate-override` 冒充正式证据。**
- **状态词汇表未硬编码映射**：kernel `state` 与渲染节点 `state` 的取值域若不同，本 case 不做跨词汇强制等值，只做 `terminated ↔ 核 terminal 存在性` 互证与 kernel↔bridge 同词汇比较；避免假失配。
- **agents.db 映射为空的双解释**：未发送新会话与登记缺口在四层内不可区分；本 case 记 `UNDECIDABLE(no_kernel_mapping)` 并提示跨查核 `session.created`，不直接判红。
- **桥 JSON 包装形**：按 `r17f_lib` 现有 `bridge_state` 返回形态读取（`state/terminal/run_start_seq` 顶层）；若桥实际包在 `data.*`，需按 F21 双层回退补丁（本叶不改共享库）。
