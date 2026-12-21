# r17_add_r17_02 · 普通 UI 停止作业卡（r17add_ui_normal_stop）

> 归属：F701-a 叶 L2（执行叶）。共享库 `test_reports/r17_add_r17/_harness/r17add_lib.py` 冻结 v1，只读。
> 状态：**not_run**（本叶只做 `py_compile` / `--dry-run` / 纯函数自检；dev-77 活测由中层串行执行）。

## 1. 目的与边界

- recipe_id：`r17add_ui_normal_stop`
- version：`1.0.0`
- 场景：普通 UI（非集群树操作）的停止——新建会话 → 注入一条会长时间运行的 bash 提示词 → composer 出现 pause 控件 → **真实指针**点击 pause → 读回停止证据。
- 双路径契约：`pointer_mode` / `real_pointer` / `dom_click` 三字段独立判定；只有 `real_pointer` 计入用户路径，**PASS 必须 `basis=real_pointer`**。DOM `.click()` 是独立对照 case，只能得 `OBSERVED_ONLY`。
- 只读纪律：不写产品 / 核 / 桥 / `public/`；不重启栈；不 spawn 子进程；不连 baseline / offset-59。

## 2. 输入与调用

CLI（共享 parser + 本 case 追加 `--dry-run`）：

```text
--case-id <id> --out-dir <run-scoped dir> \
--pointer-mode {real|dom|both} --target <auto> --n <int> \
--case-wall <sec> --stall-s <sec> [--dry-run]
```

干跑（不连 CDP，打印计划 JSON 后 exit 0）：

```powershell
python test_reports/r17_add_r17/_harness/r17add_case_normal_stop.py `
  --case-id dry-normal-stop `
  --out-dir test_reports/r17_add_r17_02/runs/<utc> --dry-run
```

正式执行（唯一证据入口 = F40 适配器）：

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/r17_add_r17/_harness/r17add_case_normal_stop.py `
  --script-arg --out-dir --script-arg <evidence-dir>/<case-id> `
  --case-id r17add-ui-normal-stop-01 `
  --evidence-dir <evidence-dir> `
  --mdlt-gate hard `
  --manifest .opencode/skills/mdlt-machinery/references/manifests/r17add_ui_normal_stop.md
```

- 真 / DOM 必须拆成两个 case id：`--pointer-mode real` 与 `--pointer-mode dom`。
- `--pointer-mode both` 在本单一停止控件上属同目标双触发（destructive），脚本直接 `BLOCKED(same_target_double_action_refused)`，不注入。

## 3. 执行链（P0–P3）

| 阶段 | 动作 | 关键产物 |
|---|---|---|
| P0 | `r17add_lib.main_envelope` → `run_preflight`（页面 / 核 health / 桥 healthz / provider deepseek-flash / textarea / eureka 态 / 资源门） | `preflight.json` |
| P1 | `F.new_session` → 注入 `ping -n 30 127.0.0.1`（唯一 nonce）→ 核会话解析 → 注入验证 → 进度门 → 等 pause → `L.dual_click` | `progress.txt` / `phases.jsonl` |
| P2 | 停止证据 + 纯函数 `decide_stop` + 红先证 | `result.json` / `selfcheck.json` / `red_first.json` |
| P3 | 墙实际值 / run-scoped 唯一 / 无孤儿 | `time_wall.json` / `phases.jsonl` |

### 停止证据（逐项分开，不合并）

1. **主证据**：核 DB `session.terminal` 在点击后追加，且 `interrupt_id` 非空或 `reason ∉ {"", "completed"}`。
2. **辅助**：pause 消失；
3. **辅助**：渲染 `bodyLen` 尾部稳定。

> `pause 消失` 单独**不构成**停止证据：自然完成也会移除 pause。`reason=completed` 的自然完成不判停止（红先证覆盖）。

### 四值映射

| 情况 | 结论 |
|---|---|
| 前置门不满足 / `--pointer-mode both` 同目标双触发 / 控件不可命中 | `BLOCKED` |
| 注入未验证 / trusted 事件为 0 / pre-token 中止窗口（assistant 与 tool 均未启动且无 abort） | `UNDECIDABLE` |
| 自检成立（pause + 注入 + trusted）且核 abort 证据成立 | `PASS`（basis=`real_pointer`） |
| 自检成立但点击后停止未生效 | `FAIL` |
| `--pointer-mode dom` 且 DOM 臂执行成功 | `OBSERVED_ONLY`（永不 PASS） |

## 4. 选择器 / API 假设

| 用途 | 假设 |
|---|---|
| pause 控件（真实指针） | `svg.lucide-circle-pause`；`snap().pause.present/enabled/rect`（`r17f_lib` SNAP_JS） |
| pause 控件（DOM 对照） | `button:has(svg.lucide-circle-pause)`（Chromium `:has`；若不可用则 DOM 臂 BLOCKED，不静默回退） |
| 新建会话 | `F.new_session`（文本「添加会话」/「新建会话」，真实指针） |
| 输入注入 | `F.type_and_enter`（原生 setter + Enter，readback composer state） |
| 核会话真值 | `F.kernel_latest_session(t_send-1500)` / `F.kernel_terminal(kid)`（只读 sqlite `truth_eureka.db`） |
| 端口 | `test_reports/runtime_ports_dev-77.json`（cdp / vite / kernel / bridge） |

## 5. 产物与命名

- 证据目录：`<evidence-dir>/<case-id>/`（run-scoped 唯一；`require_clean_out_dir` 拒绝已含 `result.json` 的目录）。
- 文件：`preflight.json`、`result.json`、`time_wall.json`、`selfcheck.json`、`red_first.json`、`phases.jsonl`（+ 适配器 `stdout.log` / `stderr.log` / `progress.txt`）。
- manifest：`.opencode/skills/mdlt-machinery/references/manifests/r17add_ui_normal_stop.md`。

## 6. 已知缺口 / 未做项

- **未活测**：本叶被禁止对共享 dev-77 真实运行/点击；`result.json` 不存在，状态 `not_run`。
- **未注册 recipes.yaml**：`recipes.yaml` 属组级冻结面，本叶不得修改；需组级 lead 追加两条 recipe 注册（`r17add_ui_normal_stop` / `r17add_bridge_kernel_state`）。**注册前 `--mdlt-gate hard` 会以 `recipe_unknown` 拒绝（BLOCKED），不得用 `--allow-gate-override` 冒充正式证据。**
- **pre-token 中止语义**：dev-77 观察到 pre-token 阶段 abort 被忽略（r17f_case 注释）；本 case 将其归 `UNDECIDABLE` 而非产品红。
- **DOM 对照选择器**：`button:has(...)` 依赖 Chromium `:has` 支持；不成立时 DOM 臂只能 `BLOCKED`，需独立登记而非放宽。
- **`--n` 语义**：本 recipe 解释为停止循环次数（默认 1）；任一 cycle 非 PASS 即停。
