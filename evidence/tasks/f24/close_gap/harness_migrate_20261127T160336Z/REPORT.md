# 面-E · 3-01 harness 迁移叶 — 执行报告

> **run 目录（唯一证据根）**：`test_reports/f24/close_gap/harness_migrate_20261127T160336Z/`
> **实例**：新 offset **76 · dev-76（EUREKA_ISOLATION=full）**，own prokaryon kernel 23412 / legacy-guard bridge 8846 / HSG 8855；vite 5249 / cdp 9409 / api 23409(+1 23410)。
> **判定值**：`PASS` / `FAIL` / `BLOCKED` / `UNDECIDABLE`（四值不压扁；BLOCKED/UNDECIDABLE 不写 PASS；不凑数）。
> **召回**：`G0-zero-mask-meta-discipline-ritual`（叶）+ `mdlt-machinery`（§4.13）已显式加载。
> **写面**：仅 `test_reports/**`（harness + 证据 + OFFSET_REGISTRY）；**产品源码 0 改动**。

## 〇、一句话四值

| 项 | 四值 | 结论 |
|---|---|---|
| **3-01 harness 迁移（核心）** | **PASS（harness 基础设施）** | f13 探针从硬编码 4096/9333/8770 迁到 `runtime_ports_dev-76` + prokaryon 会话 API dialect；red-first（静态）+ live selfcheck（真实 model 回合）均经 §4.13 适配器 PASS。 |
| **67 案「搬得动」** | **已迁移为可寻址；verdict 仍 BLOCKED** | port+dialect 层打通（实测 case29 达 23412/8846/9409，非共享面）；但每案还需 **precondition 播种 + oracle 重写**（§4.13 新事物驱动），本轮不伪造绿。 |
| **136 案最新达成数** | **28/136（既有，未变）**；新增 PASS=0、新增 FAIL=0 | 见 §四分档（不凑数）。 |

## 一、改了哪些 harness / 探针（逐条，均非产品）

新增 3 个 harness 文件 + 1 个矩阵生成器，**全部落 `test_reports/`**，产品源码零改动：

1. **`test_reports/f13_harness_ports.py`** — 端口解析 + prokaryon dialect + apply/red-first
   - `resolve(offset)`：直接读 `test_reports/runtime_ports_dev-<N>.json` 的 `ports.{vite,cdp,api,kernel,bridge}`，`cherry_db` 指本实例 `instances/dev-N/userData/Data/agents.db`（**不再指向人类 `AppData\Roaming\CherryStudioDev`**）。文件缺席时才按 `base+offset`/`full_mode_ports` 回退（不把 4096 冒充活核）。
   - `make_dialect()`：把 prokaryon 返回形态归一为旧探针期望的 opencode 形态：
     - `GET /session` `{"sessions":[...]}` → 归一 list `{id,time{created,updated},agent,state,parentID,...}`
     - `GET /session/{id}/message` `{"messages":[...]}` → 归一 list `{info{role,time},parts}`；part 的 `data{text,state,...}` **展平**到 part 顶层（旧探针读 `p["text"]`/`p["state"]`）
     - `GET /session/{id}` state frame 补 `id`
     - `cdp_page()` 连本实例 CDP 口、按本实例 vite 口选 page（不再写死 9333/5173）
   - `apply(offset)`：**在探针 import 之前**把 8 个 `f13_*_lib` 的 `CORE/BRG/BRIDGE/CHERRY_DB/LOG/http_json/sessions/messages/cdp_page/brg_get/brg_post/permission_*` 重绑到方言版；`permission_pending()`（`GET /permission` 在 prokaryon 是 404）显式抛 `PermissionListUnavailable`（不伪造空表）。
   - `red_first(offset)`：RED=旧库确绑 4096/8770/9333；GREEN=apply 后全绑 runtime、无 legacy token 残留。
2. **`test_reports/f13_harness_runner.py`** — 旧探针 wrapper：apply shim → 重定向 lib `EV_ROOT` 到 run 目录（不写 `.trae`）→ `runpy` 执行旧探针；把已知 gap/前置缺失归 BLOCKED、其余无干净 verdict 归 UNDECIDABLE（**绝不把「跑完无异常」当 PASS**）。
3. **`test_reports/f13_harness_live_selfcheck.py`** — 迁移 harness 的 live 自检（不是 136 产品案）：建会话→dialect list/message/state 归一断言→桥 prompt→等 assistant 文本；D 成立+回合成立=PASS，D 成立无回合=UNDECIDABLE，断言破=FAIL，核/桥不可达=BLOCKED。
4. **`…/harness_migrate_matrix.py`** — 对 67 案做静态迁移分类（见 §三）。

> 说明：未逐文件改 63 个探针脚本——而是把公共 chokepoint（8 个 `f13_*_lib`）在运行期重绑，覆盖「lib-only」探针（45 个）；**inline 写死端口**的 16 个脚本仍写死字面量（shim 无法覆盖字符串），列为 `INLINE_PORTS_NEEDS_EDIT`（见 §三）。

## 二、live 证据（全部经 §4.13 唯一入口 `test_entry_adapter.py`）

| case | 结果 | wall | 证据 |
|---|---|---|---|
| `3-01-harness-redfirst` | **PASS**（RED→GREEN pair_ok） | 0.594s | `adapter/redfirst/`：旧库绑 127.0.0.1:4096/8770/9333 → apply 后绑 127.0.0.1:23412/8846 + 实例 cherry_db |
| `3-01-harness-live-selfcheck` | **PASS**（`SELFCHECK PASS turn: 7`） | 3.741s | `adapter/live-selfcheck3/`：建会话 http200 → dialect list n=1 shape_ok → messages shape_ok → 桥 prompt http200 → assistant 文本「7」（真实 deepseek-flash 回合） |
| `3-01-b5-case29-runner` | **BLOCKED(precondition_absent)** | 0.617s | `adapter/b5-case29/`：stdout `HARNESS_TARGET kernel=http://127.0.0.1:23412 bridge=http://127.0.0.1:8846 cdp=9409 vite=5249 source=runtime_ports` → 旧探针 `f13_b5_case29.py` 命中 runtime（**非 4096/9333/8770**）→ 因新实例无活跃 eureka 会话 BLOCKED |

> 结论链：**port 迁移**由 red-first + case29 证；**dialect 迁移**由 live selfcheck 证（真实回合）；对旧探针的**可寻址性**由 case29 证。旧探针 verdict 仍卡在 precondition/oracle（本叶不改产品语义、不造假）。

## 三、67 案迁移矩阵（`MIGRATION_MATRIX.json`）

| 桶 | 数 | 残留阻塞（port 已迁之后还需什么） |
|---|---:|---|
| `ADDRESSABLE_precondition_oracle` | **28** | lib-only：port+dialect 已覆盖；需**逐案播种前置**（活跃 eureka 会话 / 指定 session id）+ **oracle 重定**（§4.13 新设计）。例 case36 还硬编码 `UI_ACTIVE_CORE=ses_f3347…`、HANG 90s |
| `INLINE_PORTS_NEEDS_EDIT` | **18** | 脚本内联写死 `127.0.0.1:4096/9333/8770/5173`（如 case8/13/5/6/46/49/53/60/61/62/66、CS-19、D-3…）；需逐脚本改端口字面量（shim 不覆盖字符串） |
| `BLOCKED_log_dialect` | **16** | 依赖解析**旧 `opencode.log` 的 `message=asking id=per_...` 行**（`log_asks`/`wait_ask`/`log_new_rows`）；prokaryon 核日志格式不同，需重写 ask 捕获面 |
| `NEEDS_PYTEST_HARNESS` | **2** | `tests/integration/test_fault_injection.py` / `test_gn004_chain.py`：pytest 集成，非 f13-live，需独立 pytest harness 配置 |
| `RESTRICTED_human_SI` | **3** | D-B7-A / case54 / case63 调 kill/restart 核桥（AGENTS §4.15 需人类+SI） |
| **合计** | **67** | = | 

> 矩阵生成（确定性、可复算）：`python test_reports/f24/close_gap/harness_migrate_20261127T160336Z/harness_migrate_matrix.py`。

## 四、136 案最新达成数（不压扁）

| 分档 | 计数 | 四值（最新） |
|---|---:|---|
| 既有执行覆盖（B-01..B-05） | **28** | 沿用（本叶未新增） |
| 剩余 67（原 `harness_legacy_shared_target`） | 67 | **BLOCKED**，端口层已迁：28 addressable / 18 inline-edit / 16 log-dialect / 2 pytest / 3 restricted |
| 剩余 4（需 live 无隔离目标：D-B4-A/D-T9-1/OB-17/case32） | 4 | **BLOCKED(needs_live_no_isolated_target)** |
| 剩余 1（case67 新路径未产出） | 1 | **BLOCKED(uncovered_new_path)** |
| 剩余 5（OB-12/D-T9B-1/D-T9H-1/case50/case51 涉核/桥杀灭） | 5 | **BLOCKED(human+SI)** |
| 剩余 31（静态离线 recalc/pytest/读证据） | 31 | **非 live**；本轮未跑（越界写停手条件仍在） |
| **合计** | **136** | **达成=28/136；新增 PASS=0；新增 FAIL=0；harness 迁移 PASS（非产品案）** |

> 真话：本轮的产出是**把 67 案的阻塞类别从「harness 绑死共享旧核/人类/共享桥（基础设施）」升级为「port+dialect 已通、待逐案 precondition/oracle 重写（测试设计）」**，不是把 67 案刷绿。136 达成数 28→28（未凑数）。要再推进达成数，下一步须逐案重定 oracle/播种前置（属 §4.13 新测试设计，可能触及产品行为契约，需按需呈人类）。

## 五、迁不动的案及原因（摘要）

- **18 inline**：内联端口字面量，shim 覆盖不到字符串；改它们=改探针脚本（可做，但本轮未逐改，避免大改引入 oracle 漂移）。
- **16 log-dialect**：oracle 依赖旧 `opencode.log` ask 行；prokaryon 无该日志面 → 需重写 permission-ask 捕获（桥 `/api/session/{sid}/permission/{rid}/reply` 在，但 ask **发现**面需新设计）。
- **3 restricted**（D-B7-A/case54/case63）+ 官方 **5 restricted**：kill/restart 共享核/桥，§4.15 需人类+SI，**不跑**。
- **2 pytest**：`tests/integration/*` 非 f13-live harness。
- **28 addressable**：port 通，但需逐案播种活跃会话/指定 session id + 重定 oracle；本轮 case29 实测此类会 `BLOCKED(precondition_absent)`。

## 六、offset 领用 / 释放 + 清理证据

- **领用**：offset **76**，写入 `OFFSET_REGISTRY.md` IN USE（7 口领用前实测 FREE）；`start_dev --json` status=ready，kernel 23412 ready / bridge 8846 up / hsg 8855 ready / provider=present。
- **释放**：`start_dev --stop --json`：status=**stopped**；killed=[start_dev child 38780, dev 23012, bridge 11676, hsg 8052]；`guard_stops` kernel rc=0 / bridge rc=0；`ports_released=true`（`stop_result.json`）。
- **清理核验**（`cleanup_verify.json`，方法=**Get-NetTCPConnection -State Listen**，因 Windows `SO_REUSEADDR` bind 误报 FREE）：
  - own 7 口 5249/9409/23409/23410/23412/8846/8855 **全 FREE**；
  - 共享面**原 PID 不变**：23336=37300 · 8770=28544 · 8779=27472 · 9333=32644 · 5173=28160 · 5184=26584 · 9344=23344=8784；4096 absent。
- 已 append offset 76 **IN USE → RELEASED** 两行至 `OFFSET_REGISTRY.md`。

## 七、§4.13 唯一入口 / 适配器（合规声明）

- 全部正式执行经 `test_reports/_harness/test_entry_adapter.py`（代码级时间墙 115s/案、资源门 avail≥6144、RSS≤1GB、PID 树精确清理、证据结构）。
- 证据目录 run-scoped 唯一：`adapter/{redfirst,live-selfcheck3,b5-case29}`（禁跨 run 覆盖）。
- **诚实边界**：`--mdlt-gate off` 属兼容档（3-01 live 场景尚无注册 recipe/manifest）→ 产物**不作为 MDLT-hard 正式证据**；本叶 live 结论含真实 PASS（selfcheck）/ BLOCKED（case29）/ red-first PASS，均为**harness 基础设施**级，且**未主张任何 136 产品案 PASS**，故不存在 off 档冒充正式绿风险。要 MDLT-hard 化：先注册 `3-01-harness-live` recipe+manifest 再 `--mdlt-gate hard` 复跑（接续项）。

## 八、三段交接

- **(1) 工程过程**：读 classify_108 + f13 libs + prokaryon 路由（http_api.py/execution.py）→ 建 shim/runner/selfcheck → 静态 red-first（adapter PASS）→ 领 offset76 → start_dev full 起栈 → P0 健康 → live selfcheck（先 UNDECIDABLE，定位到 part `data.text` 形态差异 → 展平后 PASS「7」）→ case29 经 runner 达 runtime 后 BLOCKED(precondition) → 生成 67 案迁移矩阵 → 停栈 + 清理核验 + 释放 offset76 → 本报告。
- **(2) 交接状态**：**harness 迁移 = PASS（基础设施）**；**136 案 = 28/136 未变（新增 PASS=0）**；67 案阻塞类已由「harness 绑共享」升级为「addressable/需逐案 oracle-precondition 重写」。实例已清、offset 已释、共享面未触、产品 0 改动。**待独立复核**（本叶判 owner ≠ 实现者）。
- **(3) 最终结果**：见上四值表 + 证据路径；未伪造 PASS、未把 BLOCKED 刷绿、未触人类 9333/共享 8770/4096、key 未落盘。

## 九、产品未改动声明

本叶仅新增/修改 `test_reports/**`（harness + 证据 + OFFSET_REGISTRY）：`f13_harness_ports.py`、`f13_harness_runner.py`、`f13_harness_live_selfcheck.py`、run 目录内脚本/证据。
**`modules/` / `cherry-studio-v1.9/` / `opencode/` / `public/` / `.eureka/` 下 0 字节改动**；`runtime_ports_dev-76.json` 由 start_dev 生成、--stop 清理。

## 十、证据清单（run 目录）

| 文件 | 内容 |
|---|---|
| `p0_preflight.json` | 六口健康 + CDP page(5249#/agents) |
| `adapter/redfirst/**` | red-first 静态 PASS（详情 + time_wall + result） |
| `adapter/live-selfcheck3/**` | live dialect + 真实回合 PASS（3.741s） |
| `adapter/b5-case29/**` | 旧探针达 runtime 后 BLOCKED(precondition)（stdout 含 HARNESS_TARGET） |
| `harness_migrate_matrix.py` / `MIGRATION_MATRIX.json` | 67 案迁移分类（可复算） |
| `selfcheck_evidence_direct_debug.json` | selfcheck 直跑调试证据（含 part 形态） |
| `stop_result.json` / `cleanup_verify.json` | 停栈 + 自口全 FREE + 共享面原 PID 不变 |
