# MDLT —— 机器活测（Machine-Driven Live Test）

> 本目录是 MDLT 的**公开仓正本**：义务层规则 + 作业卡（操作细则）+ 可执行预制件 / 注册表。
> 迁入说明：原为开发机本地脚手架（未入公开仓，`.gitignore` 排除）；为让外部读者也能拿到，整树原文保真迁到仓根 `mdlt/`，仅把机器路径引用改到 `mdlt/...`。

## 这是什么

- MDLT = Machine-Driven Live Test（机械活测 / 「通道 B」）：**机器模拟真实操作**——在真实 dev 实例上经真实 UI 注入提示词或用 CDP 驱动界面 → 驱动真实系统行为 → **逐环机判**，回答「真实运行路径上到底发生什么」。
- 与通道 A（过饱和机械化测试：单测 / 集成测试，回答「受控条件下代码对不对」）互补；两通道全绿才进人类活测。
- **四值结论（冻结，不得压扁成二值）**：`PASS` / `FAIL` / `BLOCKED`（前置 / 资源 / 实例不满足，未进入被测路径）/ `UNDECIDABLE`（观测未发生 / 器械自检不成立 / 判据冲突）。
- `STALL` / `TIMEOUT` 是**过程态**，最终必须归入四值之一，不得新增第五种结论。

## 目录一览

| 路径 | 一句话 |
|---|---|
| `mdlt/rules-MDLT.md` | 义务层（常驻，76 行）：适用范围与判定值、唯一入口与适配器边界、四阶段 P0–P3、manifest 字段契约、判据与证据落点、时间墙与停手条件 |
| `mdlt/SKILL.md` | 路由页（原 skill 名 `mdlt-machinery`）：何时用 / 何时不用 / 四阶段一跳指路 / 必须声明项 / 落点 / 五条禁令 |
| `mdlt/references/runbook.md` | 操作细则唯一正本（v1.4.1）：P0 preflight → P1 drive → P2 judge → P3 closeout 的步骤、判据与产物 |
| `mdlt/references/recipes.yaml` | recipe 注册表（当前 98 条）：`recipe_id` / `version` / `scenario` / `phases` / `evidence_set` / `judge_face` / `provenance` / `last_verified` |
| `mdlt/references/manifests/*.md` | 每个 recipe 一份净 manifest 块（89 份），供 `--mdlt-gate hard` 做结构闸门 |
| `mdlt/scripts/mdlt_runner.py` | 正式执行器 CLI：缺省 `--mdlt-gate hard` + 按 `--recipe` 自动解析 manifest |
| `mdlt/scripts/mdlt_lib.py` | 预制件库：`resolve_target_identity` / `bootstrap_provider` / `run_preflight` / `ensure_provider_binding` 等（导入期零副作用、离线可测） |
| `mdlt/scripts/gate_default.json` | 闸门默认值冻结声明（`hard`、manifest 解析路径、降档规则） |
| `mdlt/scripts/test_mdlt_lib.py` | `mdlt_lib` 契约测试 + 红先证两跑（无需 pytest） |
| `mdlt/README.md` | 本文件 |

**不含**：`evals/`（评测样本，含本机绝对路径与运行期证据引用，不适合公开仓）、`__pycache__`、开发侧其余 skill。

## 怎么用

1. **唯一入口**：`tests/_harness/test_entry_adapter.py`（本仓已跟踪）。一切正式执行 / 复跑 / 取证经它；直跑探针、直跑 vitest / playwright、直接 `python probe.py` **不构成证据**。
2. **正式执行器**：`mdlt/scripts/mdlt_runner.py`——默认 `--mdlt-gate hard`，按 `--recipe <id>` 自动解析 `mdlt/references/manifests/<id>.md`；显式降档须 `--allow-gate-override <reason>`。例：

   ```text
   python mdlt/scripts/mdlt_runner.py --recipe eureka_toggle_live \
       --script <probe.py> --case-id <ID> --evidence-dir <run-scoped-dir> \
       --case-timeout-s 120 --whole-timeout-s 120
   ```

   `--dry-run` 只打印将执行的 argv，不执行。
3. **阅读顺序**：`rules-MDLT.md`（义务层，≤120 行）→ `references/runbook.md`（操作细则）→ `references/recipes.yaml`（注册表）→ `references/manifests/<recipe>.md`（该 recipe 的 manifest）。
4. **硬约束速记**：单案 ≤120s / 整轮 ≤300s / 单步 ≤30s / stall 30s（**代码级**时间墙）；资源门 avail ≥6144MB、本进程 RSS ≤1GB；证据 run-scoped 唯一目录；收尾按自身 PID 树精确清理（禁按名 / 端口模糊杀）。
5. `mdlt/scripts/test_mdlt_lib.py`：设计为仓库根直跑（`python mdlt/scripts/test_mdlt_lib.py`），默认把证据写到 `evidence/runs/f41/lib/`（可用 `EUREKA_MDLT_REPO_ROOT` 改仓根）。**当前未验证**——本次迁移未执行该测试；它依赖本地 evidence 目录 / 本机配置，**当前不可判定**，不要写成「已验证」。

## 要适配 macOS / Linux 的人

- 现有 recipe 多为 **Windows / 本机 dev 栈场景**（端口谱 vite 5173+N / CDP 9333+N / api 23333+N、共享核 + 桥、`runtime_ports_*.json` 等本机约定）。`recipes.yaml` 98 条中 68 条标 `last_verified: not_yet_executed`（或 draft 类），其余为本机历史实测结果——**跨平台可用性当前不可判定：未在 Linux / macOS 验证**。
- `mdlt_lib._avail_mb()` 先试 `psutil`，否则只走 Windows `ctypes`；非 Windows 且无 `psutil` 时资源项拿不到值（应表现为 `UNDECIDABLE` / `BLOCKED`，而非放行）——适配时请装 `psutil` 或补平台分支。
- **新增 / 复用**：
  1. 在 `mdlt/references/recipes.yaml` 追加一条（`recipe_id` 小写 + 下划线、3–64 字符；`version` 语义化；`scenario` / `phases` / `verdict_fields` / `evidence_set` / `judge_face` / `provenance` / `last_verified`），并在 `mdlt/references/manifests/<recipe_id>.md` 写净 manifest 块（`recipe_id` / `version` / `applies_to` / `phases{P0..P3}` / `evidence`，结构见 `rules-MDLT.md` §四）。
  2. 可先照抄最接近的现有 recipe / manifest 结构（如 `eureka_toggle_live`、`render_correctness_three_layer`、`gov_skill_visibility`——`manifests/` 内有完整示例），再把 P0 前置门（实例归属 / 端口对账 / agent API / provider-model / 资源）换成本平台形态。
  3. 判据要过**红先证**（RED 反事实 + GREEN 正向，两跑同时成立）。
  4. 未验证项如实记 `last_verified: not_yet_executed` 或注明「未在 Linux/macOS 验证」——不要把本机历史结论外推到其他平台。

## 边界与诚实说明

- 机器活测 ≠ 单测；写 / 跑单测、typecheck、静态检查请走通道 A，不要用 MDLT。
- **不构成 PASS 证据的东西**：直跑脚本 / 脚本 `rc` / 某个 `needle>0` 命中 / 固定长等待后的观察 / 未过器械自检（reload 的 `timeOrigin` 未变、DOM 锚点未命中、核侧检索不到注入等）。
- 适配器只执行时间墙 / 资源门 / 证据结构，**不是 oracle**（不判语义、不判产品红绿）。
- 本目录不含 `evals/`，也不含开发侧其余 skill，只含 MDLT 可执行最小集。

## 来源

- 原为开发机本地脚手架的一部分（不在公开仓）；2026-12 迁至仓根 `mdlt/` 作为公开正本，正文原文保真，仅把机器路径引用改到 `mdlt/...`。历史留痕可从 `archive/` 与 `ANCHORSHISTORY.md` 追溯。
- 许可：**AGPL-3.0**（方法论层，见仓根 [`LICENSES.md`](../LICENSES.md)；`mdlt/LICENSE` 为根 `LICENSE` 的同文副本）。
