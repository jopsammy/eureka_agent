# R17-RERUN REPORT — 修复后重跑（R17-RERUN 新中层，独立）

> 执行线程：**R17-RERUN 新中层（独立，不复用旧 R17 lead）**。人类裁决（2026-11-20）：修复后再重跑 R17，目标 `D_total < 300ms`；产品改动允许。
> 纪律：G0（Zero/lelouch，middle-layer）→ popper-sword（六步，先布探针后判定）→ popper-sword-coding（Action Flow / 红归因锚 / 先红后绿）；所有正式测试经 `test_reports/_harness/test_entry_adapter.py`（F40）。
> 结论（一句话）：**FIX 已独立复核成立（单测 129/129 + HB-1 守卫 PASS，源码 file:line 已确认）；但本次 LIVE 重跑 `BLOCKED(dev_bringup)`——隔离 dev 实例在 240s 窗口内无法就绪（三次尝试），因此 `D_total` / `n≥21` / `<300ms` 均 `UNDECIDABLE`，未获得任何 live 样本。不伪造、不把 BLOCKED 写成 PASS。**

---

## 1. FIX 复核（先复核 fix，独立、不采信 FIX 报告）

### 1.1 源码 file:line（R-PANEL / R-ROOT-NOOP 真实在源码中）

| # | File:line | 复核结果 |
|---|---|---|
| R-PANEL-1 | `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:9679` | `mapKernelSessionRecord`：`const kernelSessionId = asString(r.id ?? r.session_id)` ✓；`created_at_ms` 兜底 `timeCreated`（:9699-9700）✓；parent 兜底 `metadata.parent_session_id`（:9683-9685）✓ |
| R-PANEL-2 | 同文件 `:9708-9726` | `parseKernelSessionListPayload`：新增 `{sessions:[...], next_cursor}` 信封（:9720-9723，legacy 终页），保留 `Array`/`{data}` ✓ |
| R-PANEL-3 | 同文件 `:9748-9766` | `listKernelSessionsLegacy`：复用同一形状解析（:9756）；非法形状仍 `throw 'kernel session list payload shape invalid'`（:9757，fail-closed 未放宽）✓ |
| R-ROOT-NOOP-1 | 同文件 `:7849-7886` | no-op 前一次 `getKernelBusySessionIdsCoalesced({ fresh: true })` 复核（:7856）；root/已登记后代/kernel-only 任一 busy → 重算 activity 并继续（:7864-7885）；否则保持 `R-ALL-SILENT-NOOP`（:7866-7871）✓ |
| R-ROOT-NOOP-2 | 同文件 `:7926-7933` | root record 发射条件追加 `affect.targetRunId !== null`（:7931）；三空才返回 null ✓ |

判定：**两处修复均在源码中真实生效**（非仅报告声称）。

### 1.2 单测 + 守卫（经 F40 adapter，本线程独立复跑）

| 阶段 | 命令要点 | 结果 | 证据 |
|---|---|---|---|
| 单测（合并 8 文件） | `pnpm vitest run --project main`（r17Fix + kernelMirrorR17 + kernelMirror + delegationBackfill + rootTerminal + f39W2Pure + m13AbortTerminal + f27ClusterActions） | **PASS：8 files / 129 tests**（含 r17Fix 11 tests、kernelMirrorR17 16 tests） | `test_reports/r17_rerun/fix_verify/vitest_green/**`（result.json status=PASS，wall≈4.16s，rss≈1.59GB→`--rss-limit-mb 2048`） |
| HB-1 时间墙守卫 | `hb1_guard_check.py` | **PASS**（默认 285/112/30；拒绝 `--whole-s 301`/`--per-case-s 118`/`--stall-s 31` 于 spawn 前 exit 2；消融红对照承重） | `test_reports/r17_rerun/fix_verify/hb1_guard/**` |

判定：**R-PANEL / R-ROOT-NOOP 在单元/静态层独立复核通过**；HB-1 墙 285/112/30 可拒绝 301/118/31。

> 重要读法（诚实）：单测证明「解析器接受真实 legacy `{sessions,next_cursor}`+`session_id`」与「root-stop 在 stale 快照下仍产 root record」。这**不等价于 live 产品路径已验证**（见 §3）。

---

## 2. LIVE 重跑尝试（真实产品树前必须先就绪隔离栈）

### 2.1 隔离栈（offset 70：kernel 23342 / bridge 8781 / dev 5243·9403·23403）

三次 dev 启动尝试（每次 `start-dev` 等待窗 240s）：

| 尝试 | 动作 | 结果 |
|---|---|---|
| #1 | `run_r17.py --arm clean --start` | kernel 23342 **READY**（pid 29356）；bridge 8781 未起；dev 未 spawn；外层 290s 超时 |
| #2 | `--start-bridge` 显式 | bridge 8781 **READY**（pid 28760，guard 23652，指向 23342） |
| #3 | `--start-dev` | `BLOCKED api_config_cache_port_mismatch:23404!=23403 (run --provision first)` → 已把 arm 证据域 `api-server-config-cache.json` 的 `port` 由 23404（旧 offset-71 残留）改为 23403（数据面，非产品/核/桥） |
| #4 | `--start-dev`（修 cache 后） | `dev_not_ready:NOT_READY`——`post_ports={5243:false,9403:false,23403:false}`，窗口 240s 内 0/3 就绪；未产生任何 offset-70 `electron-vite` 进程；`start_dev_latest.log` 无本次写入（最后写 17:57:50＝offset-59 实例） |

### 2.2 归因（真实证据，不作产品红/绿）

- **存在他路 dev 实例**：offset-59（vite 5232 / cdp 9392 / api 23392，进程 5160/22648，起于 **2026-11-19 17:58**）仍在运行——**非本线程所有，未触碰**。
- `start_dev.py` 于 **2026-11-20** 改为「默认 detached + 实例状态 + 幂等 + HSG 托管」（`start_dev.py:121-135`、`state_path(tag)`/`HSG`）；本次 offset-70 的第 2 个 start_dev 在既有实例在场时未拉出 electron-vite（幂等/托管下的二阶实例行为）。
- **磁盘压力**：D: 仅 ≈3.17GB 空闲；clean arm ≈1,029MB（含 userData 291MB 的 `ide_panel/baselines/*.snap` 累积）＋ `dev70_stdout.log` 724MB（历史）。
- 这些属**器械就绪失败（HG-1）**，不是产品行为红/绿。

### 2.3 额外事实（影响 live 可测性）

隔离 launcher 设 `EUREKA_KERNEL_MIRROR_RECONCILE_DELAY_MS=3600000` / `RECONCILE_MAX_ATTEMPTS=0` / `HEAL_INTERVAL=3600000`（`launch_dev70_r17.py:256-258`）——**即便 dev 就绪，R-PANEL 的 reconcile/backfill 解析路径在该配方下也不被 live 触发**（面板主要靠事件路径登记）。⇒ R-PANEL 的 live 效果无法在本配方下测量；其正确性仅在 §1 单测层成立。

---

## 3. 四值判定

| 项 | 判定 | 依据 |
|---|---|---|
| FIX 复核（R-PANEL/R-ROOT-NOOP 单元/静态） | **PASS** | §1（129/129 + HB-1 + 源码 file:line） |
| 真实代表树 valid ≥1 | **BLOCKED(dev_bringup)** | §2：隔离 dev 3 次未就绪；无 live 会话，无树 |
| C0 基线 / C2 paired（n≥21） | **UNDECIDABLE** | n=0（无实例） |
| `D_total`（首屏） | **UNDECIDABLE** | 无 live 样本；不报点值 |
| `<300ms` | **UNDECIDABLE（未评估）** | 无样本可判；非产品 FAIL |
| 物理剩余（A_main/B_render） | **UNDECIDABLE** | 无 live 分解 |
| 写面 | **PASS（未越界）** | 未写 public/核/桥/主进程；仅写 arm 证据数据 + `test_reports/r17_rerun/**` |
| 清理 | **PASS** | 自起 kernel 23342、bridge 8781 已停；offset-59 与 shared 23336/8770 未触碰；orphans=[] |
| 不伪造 | **PASS（K32）** | 未把 BLOCKED 写 PASS；未用 fixture/micro 冒充 |

---

## 4. 交付物 / 证据

- 本报告：`test_reports/r17_rerun/REPORT.md`
- 判定：`test_reports/r17_rerun/GATE-rerun.json`
- FIX 复核证据：`test_reports/r17_rerun/fix_verify/{vitest_green,hb1_guard}/**`（F40 九件套）
- 隔离栈尝试证据：`test_reports/r17/arms/clean/gate/{kernel_launch.json,launch_dev70.json}`、`.../logs/dev70_stdout.log`（含 `BLOCKED api_config_cache_port_mismatch` 与 `START_TIMEOUT`）

## 5. 写面核对（本线程）

- 写：`test_reports/r17_rerun/**`（证据）；`test_reports/r17/arms/clean/userData/api-server-config-cache.json`（**数据面**：仅 `port` 23404→23403，证据域；非产品/核/桥/public）；`test_reports/r17/GATE.json` + `test_reports/r17/REPORT.md`（追加 RERUN 段）；`.trae/specs/r17-dtotal-under-300/{note.md,tasks.md}`（执行面追加）。
- 未写：`public/**`、核源码、桥、主进程、`current-note.md`（G2 归主线程）、产品 renderer。

## 6. 残差 / 接续入口（供人类 [V] 与主线程 G2）

1. **LIVE 未跑**：需先解决隔离 dev 就绪（他路 offset-59 实例在场 + 2026-11-20 start_dev 幂等/detached 行为 + D: ≈3.17GB）。建议：由人类/主线程在**无他路实例占用**的窗口启动，或清理 D: 空间（`dev70_stdout.log` 724MB、旧 baselines），或显式允许停 offset-59（非本线程权限）。
2. **R-PANEL live 可测性**：若要在 live 验证解析修复，需在隔离 launcher 中**开启 reconcile**（当前 1h/0 次禁用）；这属测量配方变更，需人类/lead 决定（不改产品）。
3. **R-ROOT-NOOP live**：随真实 root-stop「停止→root 终态 DOM 可见」一并验证（需 §1 树就绪）。
4. **n≥21 / `<300ms` / 物理剩余**：全部待 dev 就绪后重跑；本报告置 `UNDECIDABLE`。

## 7. 台账（本线程未向下委派）

- 本线程＝R17-RERUN 中层；live 测量为**单装置串行闭包**（唯一重实例窗口，不可并行拆分），故未向下委派叶，由本线程直接执行（角色压缩，已留痕：单一装置窗口 + 无法并行 + 资源受限）。
- `task_id`：**本线程无下级 `task` 工具拉起 ⇒ 无 `task_id`**（如实登记，不虚构）。
