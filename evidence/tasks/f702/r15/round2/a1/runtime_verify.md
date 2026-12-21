# R15 round2 · A-1 机测 · 运行态核实 + 协同判定

> 角色：F702 面-A · 0-01 执行中层。只读核实（未启动/未重启任何核/桥）。时间：2026-11-25 断面。
> 任务规则（本轮）：「若需启动/重启：先落协同通告锚点；若协同无法确认或有他路在用 → **停手返闸门包**，不得单方重启」。

## 一、运行态核实（证据化）

### 1.1 目标端口监听（`Get-NetTCPConnection -State Listen`）

| 端口 | 用途 | 实测 | 归属 PID / 进程 |
|---|---|---|---|
| 4096 | 共享核默认 | **无监听** | — |
| 4097 | 核漂移 | **无监听** | — |
| 23336 | 共享测试核（E7 部署目标） | **无监听** | — |
| 8770 | 共享桥 | **无监听** | — |
| 8779 | 桥（备） | **无监听** | — |
| 23333 | Cherry API | **LISTEN** | PID 10524 `Cherry Studio`（10.4MB，非 eureka 核） |

> **结论**：**eureka 共享核 / 测试核 / 桥 均 DOWN**（仅 Cherry 应用在 23333）。A-1 属于 **START（非 restart）** 共享面。

### 1.2 活动进程

- `opencode.exe` ×2（PID 26176 493.5MB / PID 21636 417.7MB）—— 代理运行时进程（非 eureka serve 核；核端口无监听可证）。
- 无 electron-vite / vitest / 桥 / 核 进程。

### 1.3 runtime_ports 登记

- `test_reports/runtime_ports*.json`：**无当前活动登记**；仅 `test_reports/r17_clean3/p0/runtime_ports_dev-77.json`（历史/陈旧，非当前）。
- `OFFSET_REGISTRY.md`：现存（无当前 live 占用需避让的活跃条目；详见登记表）。

### 1.4 truth DB（246 terminal 基线）核实

- `~/.local/share/opencode/opencode-dev.db` 存在（363313 events），**但**其 `event.type` 全为版本化事件（`message.part.updated.1` / `session.created.1` / `session.updated.1` …），**无 `session.terminal` 类型**。
  - ⇒ 任务所述「truth DB 246 条 `session.terminal` 既有事实基线」**不在**此 opencode-dev.db，而在 **eureka 测试核的隔离 DB**（当前核未起 ⇒ 该 DB 不存在）。
- 证据：`a1/probe_truthdb.py`（只读 mode=ro）输出（本文 §1.4 数据即其运行结果）。

## 二、协同判定（§4.15）

| 判据 | 实测 | 含义 |
|---|---|---|
| 共享核/桥是否在跑 | **否（DOWN）** | 需 **启动** 共享面（非 restart；启动后即成他路可 attach 的共享面） |
| 是否有他路在用（活跃代理进程） | **是**（opencode.exe ×2 活跃） | 无法确认其**不会** attach eureka 共享核；自主无法获取其 ack |
| 是否能取得协同 ack | **否**（无人类/他路端点可即时 ack） | 按本轮规则「协同无法确认或有他路在用」命中 |

⇒ **判定：停手 + 返闸门包**（未启动/未重启任何共享面；未起任何实例；零半改状态）。

## 三、A-1 目标（未达成，登记给下一窗）

- 需产出：核发 `session.terminal` ↔ live SSE 送达的端到端证据（复现「durable 有 / live 未送达」是否已消除）。既有事实基线 = 某 eureka 核 DB 的 246 条 `session.terminal`（注：与 A-1 两回合复用实验同源；须在该核 DB 上复算）。
- 本轮**未产生任何 A-1 数据**（未起核 ⇒ 无被测路径）。

## 四、呈人类选项（闸门包 C，详见回传）

- **O-A（共享核）**：人类确认「本窗口无他路使用 eureka 共享面」并可即时 ack ⇒ 我启动 eureka 核+桥（记录 owner 前后一致、只按自起 PID 树清理），在共享 DB 上跑 A-1 两回合复用 + terminal live 送达核实。
- **O-B（隔离栈，无需协同）**：用 E14 同型隔离栈（测试核 2333x + 专用桥 877x，独立 DB）跑 A-1 端到端「durable 有 / live 送达」属性；**注意**：「246 baseline」在隔离栈上是**新基线**（非共享核旧基线），但「live 未送达是否消除」可独立验证。推荐此路以解除共享面依赖。
- **O-C**：A-1 与消融合并到「专用 live 窗口」统一排期（人类集中给窗）。
