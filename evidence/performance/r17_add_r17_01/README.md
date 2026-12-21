# F701-a · r17add_p0_four_step_dual v1.0.0 — 作业卡

> 叶 L1 交付物（只写测试/取证工具；未对 dev-77 活栈执行真实运行/点击）。
> `live_run = not_run` — 活测由中层串行执行，本卡只冻结 recipe、命令、证据集与缺口。

## 1. recipe

| 项 | 值 |
|---|---|
| `recipe_id` | `r17add_p0_four_step_dual` |
| `version` | `1.0.0` |
| manifest | `.opencode/skills/mdlt-machinery/references/manifests/r17add_p0_four_step_dual.md` |
| case 脚本 | `test_reports/r17_add_r17/_harness/r17add_case_p0.py` |
| 共享库（冻结 v1，只读） | `test_reports/r17_add_r17/_harness/r17add_lib.py` |
| 通道 | `MDLT`（通道 B） |

场景：真实 dev 栈上「新建 3-child 集群树 → gate → 集群面板 → 非 root busy child → 四步 terminate（节点点击 / terminate / modal / confirm）」的双路径验收。`real_pointer`（CDP `Input.dispatchMouseEvent`）是唯一用户路径；`dom_click` 是独立对照臂，只能 `OBSERVED_ONLY`。

## 2. F40 执行命令（中层串行持有者执行）

前置：dev-77 栈就绪；同一时刻只跑一个 case（共享单页 CDP 9410）。

```powershell
$UTC = (Get-Date).ToUniversalTime().ToString("yyyyMMddTHHmmssZ")
$EV  = "test_reports/r17_add_r17_01/runs/$UTC"
$CASE = "r17add-p0-real"

python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/r17_add_r17/_harness/r17add_case_p0.py `
  --script-arg --out-dir --script-arg "$EV/$CASE" `
  --script-arg --pointer-mode --script-arg real `
  --script-arg --target --script-arg auto `
  --script-arg --n --script-arg 1 `
  --case-id $CASE `
  --evidence-dir $EV `
  --mdlt-gate hard `
  --manifest .opencode/skills/mdlt-machinery/references/manifests/r17add_p0_four_step_dual.md
```

DOM 独立对照（**另一个 case id，不得与 real 同事双激活同一控件**）：

```powershell
# 同上，仅替换：
#   --script-arg --pointer-mode --script-arg dom
#   --case-id r17add-p0-dom
```

`--pointer-mode both` 对四步破坏性流程**拒绝执行**（`BLOCKED/same_target_double_action_refused`）：real 与 dom 同控件双激活会使运行作废；必须拆成两个 case id。

静态自检（不连 CDP、不写证据）：

```powershell
python test_reports/r17_add_r17/_harness/r17add_case_p0.py --dry-run --case-id r17add-p0-dry
```

## 3. 证据集（run-scoped 唯一目录 `<evidence-dir>/<case-id>/`）

| 文件 | 阶段 | 用途 |
|---|---|---|
| `preflight.json` | P0 | 页面/核/桥/provider/输入口/资源机判 |
| `phases.jsonl` | P0–P3 | 阶段账本（append-only） |
| `selfcheck.json` | P2 | 器械自检：trusted 事件 / 锚点命中 / 终态观测 |
| `red_first.json` | P2 | 静态契约红先证（RED / GREEN） |
| `result.json` | P2 | 四值 + 四步 + 双路径字段 + 终态双证据 |
| `time_wall.json` | P3 | 代码级时间墙实际值 |
| `case_result.json` | P2 | 适配器 `TEST_WALL_CASE_RESULT_FILE` 回写（与 result 同源） |

## 4. 字段与判据

- 三独立字段：`pointer_mode` / `real_pointer` / `dom_click`，各有自己的 `verdict`；只有 `real_pointer.counts_for_user_path == true`。
- `t_decide` = confirm 点击的**页面时刻**（`performance.timeOrigin + performance.now()`，取 confirm 的 `t_page_action` / `t_action`），禁止墙钟。
- `step1` 必须记录 `ownRect` 与 `hit.inAnchor`（`[data-cluster-node]` 自身 rect 可能 0x0，真实指针点击点由 `node_rect_js` 命中子树解析）。
- 终态双证据（target 作用域，**root 不得替代 child**）：
  - DOM：目标节点 `data-cluster-terminated=true`（或 detail `termination`）；
  - 核 truth DB：`kernel_terminal(kid).terminal.appended_at_ms >= t_decide-1500`，且记录 `reason` / `interrupt_id`。
- `kid` 由 `r17f_lib.cherry_row(target)` 的 `agent_session_id` 取得；缺映射 → `UNDECIDABLE(kernel_mapping_missing)`。

四值映射：

| 值 | 条件 |
|---|---|
| `BLOCKED` | P0 不过 / 面板不可用 / 无 busy child / target 缺失 / 选择器不可得 |
| `UNDECIDABLE` | 无 trusted 事件 / 观测未发生 / 窗口内终态未观测 / kernel 映射缺失 |
| `FAIL` | 自检成立但某环不满足（指针 off-target / modal 未开 / DOM 终态缺失 / 核终态早于 decide） |
| `PASS` | 四步 live + DOM terminated + kernel terminal after decide，`basis=real_pointer` |
| `OBSERVED_ONLY` | `--pointer-mode dom` 的 DOM 臂成功（**不是**用户路径 PASS） |

## 5. 选择器与假设

选择器（与产品 DOM 一致）：

| 控件 | 选择器 |
|---|---|
| 面板触发器 | `[data-cluster-tree-trigger]` |
| 节点 | `[data-cluster-node="<id>"]` |
| terminate 动作 | `[data-cluster-action="terminate"][data-cluster-action-target="<id>"]` |
| modal | `[data-terminate-modal="true"]` |
| confirm | `[data-terminate-confirm="true"], [data-terminate-entry="true"]` |

假设：

1. 子会话在 `agents.db.sessions` 有 cherry→kernel 映射（`r17add_lib` 冻结契约依赖 `cherry_row`）。
2. 真实指针 = CDP `Input.dispatchMouseEvent`（moved/pressed/released）；`isTrusted` 由点击前安装的页内监听器采集。
3. `build_tree_prompt` 复用 `r17f_case`（不可导入时使用脚本内逐字副本）。
4. 只读 dev-77：不写产品/核/桥/start_dev，不重启栈。

## 6. 已知缺口（必须由中层/后续补齐）

1. **recipe 未注册**：`recipes.yaml` 属禁改面（组级冻结）。在 lead 追加下列条目之前，`--mdlt-gate hard` 会返回 `recipe_unknown` 并 BLOCK：
   ```yaml
   - recipe_id: "r17add_p0_four_step_dual"
     version: "1.0.0"
     scenario: "集群面板四步 terminate 的双路径 MDLT（real 用户路径 + DOM 独立对照）；target child 终态以 DOM + 核 truth DB 双证据收口"
     phases: ["P0", "P1", "P2", "P3"]
     verdict_fields: ["PASS", "FAIL", "BLOCKED", "UNDECIDABLE"]
     evidence_set: ["preflight.json", "selfcheck.json", "red_first.json", "result.json", "phases.jsonl", "time_wall.json"]
     judge_face: "t_decide=confirm 页面时钟；target child DOM terminated + kernel_terminal.appended_at_ms>=t_decide-1500；real_pointer 为唯一用户路径"
     provenance:
       - "test_reports/r17_add_r17/_harness/r17add_case_p0.py"
       - ".opencode/skills/mdlt-machinery/references/manifests/r17add_p0_four_step_dual.md"
     manual_refs: ["B-85", "B-86", "B-89", "B-105", "B-106"]
     last_verified: "not_yet_executed"
     status: "documented"
   ```
2. **单样本**：本 case 一次运行只终止一个 target。`--n` 仅记录；多采样需多次独立 run + 新树（破坏性 terminate 会消耗目标）。
3. **`both` 模式拒绝**：四步破坏性流程必须 real / dom 拆成两个 case id。
4. **终态 reason 语义**：脚本记录 `reason` / `interrupt_id`，硬判据是 `appended_at_ms >= t_decide-1500`；未额外要求 `interrupt_id` 非空（child terminate 的 reason 形态需真实样本回填后再决定是否收紧）。
5. **未跑活测**：`live_run = not_run`。本叶只完成 `py_compile` + `--dry-run` 静态自检；真实点击/终态观测待中层串行执行。
6. **`--mdlt-gate`**：注册完成前若需临时执行，须由 lead 显式 `--allow-gate-override` 并留痕；裸 `off` 产物不得充当正式证据。
