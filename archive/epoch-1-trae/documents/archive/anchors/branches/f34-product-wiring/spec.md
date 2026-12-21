---
timestamp: "2026-12-02 21:00:00"
issue_id: "模块0-20261202-F34W"
status: "已闭合（program-level，2026-12-03）"
related_files:
  - "d:/eureka_agent/modules/模块0_核适配层/f34_hang_guard.py"
  - "d:/eureka_agent/modules/模块0_核适配层/f34_eureka_guard.py"
  - "d:/eureka_agent/modules/模块0_核适配层/f34_hang_guard_standalone.py"
  - "d:/eureka_agent/modules/模块0_核适配层/start_dev_guardian.py"
  - "d:/eureka_agent/start_dev.py"
  - "d:/eureka_agent/modules/模块0_核适配层/guardian_config.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/builtin_tools.py"
  - "d:/eureka_agent/modules/模块3_控制面闸门/"
  - "d:/eureka_agent/modules/模块0_核适配层/u0_governance_consumer.py"
affected_modules: ["模块0", "模块3", "模块i"]
---

# f34-product-wiring · 定形面

> 上游设计源：`.trae/specs/f34-subagent-hang-guard/`（program-level 闭合，accepted residual 原值保留）。
> 本任务不是在 F34 旧锚点上"补一行接线"，而是把 F34 的**会话级挂起仲裁**真正落到当前 prokaryon 生产核与产品启动链上，并补齐**命令进程树**与**Madoka 时间墙特批**两条缺口。
> 规划依据：`test_reports/f34_product_wiring/DESIGN_RECON.md`；审计依据：`test_reports/f34_audit_20261202/F34_ANTI_STALL_AUDIT.md`。

## 1. 目的与背景

2026-12-02 审计结论：F34 引擎存在且有真实红队/600s 静默命令实机样本，但：
1. 未接入默认启动/复活链，当前运行态无 f34 进程；
2. 与 prokaryon 存在 4 处硬契约不兼容（inventory / children / permission-question / terminate 载荷 + SSE 活动类型）；
3. 终止只 abort 会话，命令进程树收割未证（D-U3）；
4. 无 Madoka 审批式破墙，仍靠模型自填 `timeout` / `hangWindow`；
5. 桥 SSE 心跳豁免本身正确，缺的是 prokaryon 事件类型映射。

人类 2026-12-02 指令：**全面授权，全面接线，全面端到端落地，全面测试，直至可宣称全面产品接线落地。**

## 2. 范围

### 2.1 纳入

| WP | 内容 |
|---|---|
| WP-A | 守卫宿主与生命周期：独立 launcher + `start_dev` ensure-only + 跨进程单例锁 + full 隔离路径键 |
| WP-B | prokaryon 适配：inventory / 本地 parentID 建树 / messages / permission-question 缺失即空集 / V2 terminate + 轮询 idle / SSE 活动映射 |
| WP-C | 命令进程树：Windows JobObject 主 + `taskkill /T` 兜底；typed error 附树杀证据 |
| WP-D | Madoka 时间墙特批：`governance_submit(exemption)` + grant ledger + 单次+命令指纹 + 双墙（builtin bash / kernel shell）+ U1 审计 |
| WP-E | 活动语义对齐（并入 WP-B）；语义卡死按 E1 不判，登记残余 |
| WP-F | 端到端装置：MDLT recipe/manifest、适配器包装、红队、10min、进程树、审批、守卫重启 |

### 2.2 不纳入

- 不改 `opencode/` 基线仓；不改 prokaryon 核的 HTTP 契约（B3 禁止）。
- 不做 A4 统一 guardian；不做 E2/E3 语义卡死判定（人类选 E1）。
- 不监控人类 Cherry 23333 / baseline CDP 9333 / 共享 23336/8770 的自动 scope（红线）。
- 不把 f34 做成 `start_dev` 的普通子进程（A1 否决）。

## 3. 人类裁决（2026-12-02 [V]）

| # | 裁决 | 结果 |
|---|---|---|
| V1 | 破墙授权粒度 | **单次 + 命令指纹**；生效面 = 产品 builtin bash 300s + 核 shell timeout；无 grant 一律 clamp 默认；审批落 U1/submission ledger |
| V2 | 语义卡死 | **E1 不判**；只修活动映射；7200s 核墙兜底，作为 accepted residual 登记 |
| V3 | 宿主/适配/进程树 | A3 独立 launcher + ensure-only；B1 f34 内嵌适配；C1 JobObject + C2 兜底 |
| V4 | 共享/隔离 | shared 全局单例且不随 start_dev 退出；full 每实例一套；23333/9333 永不监控 |

> 上述 [V] 是设计分叉裁决；实现细节（文件级改法、测试装置）由本任务自行决定，不再逐点请示。

## 4. 不变量（Invariants）

1. **只 abort 会话，不 delete、不 kill 核**；进程树收割由命令执行侧负责。
2. **核不可达 → fail-closed**：f34 不做终止决策，标 `UNDECIDABLE`，不得假绿。
3. **shared 单例**：同一时刻仅一个全局 f34_e；跨进程锁消除 pidfile TOCTOU。
4. **full 隔离**：每实例只连本实例 `runtime_ports_dev-N.json` / lease / bridge sidecar。
5. **红线**：23333（人类 Cherry）与 baseline 9333 永不进入自动 scope；共享 23336/8770 只在 shared 模式显式纳入。
6. **审批分离**：申请值与裁决值分离；执行器只认 grant；`skip_human_review` 对 exemption 硬拒；env 只作默认值。
7. **单次消费**：bash/shell grant 消费即失效；hang 租约由命令执行侧续租，工具死亡即停租。
8. **证据唯一入口**：正式执行/复跑/取证一律经 `test_reports/_harness/test_entry_adapter.py`；直跑不构成证据。
9. **无证据不 PASS**：`BLOCKED` / `UNDECIDABLE` 不得写成产品红绿；超时不得写成空值/False/PASS。
10. **V=0**：工作区无 git commit；每 WP 动代码前必须快照 + SHA256SUMS。

## 5. 关键接口（冻结）

### 5.1 时间墙 grant ledger（WP-D owner）

落点：`modules/模块0_核适配层/time_wall_grant.py`（新）+ `modules/模块0_核适配层/data/logs/time_wall_grants.json{,l}`。
隔离键：`EUREKA_TIME_WALL_GRANT_PATH`（full 按实例派生；shared 全局单文件）。

```python
WALL_BASH = "bash"      # 产品 builtin bash 300s
WALL_SHELL = "shell"    # 核 shell timeout
WALL_HANG = "hang"      # f34 15min 窗口

def command_digest(command: str) -> str: ...
def issue_grant(*, session_id: str, wall: str, command_digest: str, timeout_s: float,
                request_id: str, ttl_ms: int, actor: str, reason: str) -> dict: ...
def consume_grant(*, session_id: str, wall: str, command_digest: str, now_ms: int | None = None) -> dict | None: ...
def active_grant(*, session_id: str, wall: str, now_ms: int | None = None) -> dict | None: ...
def renew_grant(*, session_id: str, wall: str, command_digest: str, ttl_ms: int) -> bool: ...
```

- `consume_grant`：单次消费；键 = session + wall + command_digest；未命中/过期/已用 → `None`。
- `active_grant`：f34 用；返回未过期的 hang 租约；f34 以 `expires_at_ms` 延长窗口，租约过期回默认窗口。
- `renew_grant`：命令执行侧在等待循环内续租；工具死亡/卡死即停租，f34 到点终止。

### 5.2 f34 launcher / start_dev ensure

```text
python modules/模块0_核适配层/f34_eureka_guard_standalone.py \
  --lease <kernel_instance.json> --canonical-port <port> \
  --bridge-sidecar <bridge_instance.json> --agents-db <path> \
  --scope <workspace_root> --window-ms 900000 --watch [--watch-max-restarts N] \
  --shared-lock <path> --pidfile <path> --heartbeat <path> --events <path> --log <path>
```

- `start_dev.ensure_hang_guard()`：ensure-only；已有活 guard 则复用，不重复拉起；shared 不登记 RUNTIME、不随栈清理；full 按实例路径并在 `--stop` 精确停。
- 单例：`f34_shared.lock` 跨进程锁；pidfile 仅作展示。
- 健康：heartbeat 新鲜度 + pid 活性；`--status --json` 返回 `pid/heartbeat/freshness/kernelBaseUrl/bridgePort`。

### 5.3 prokaryon 适配（WP-B）

- `GET /session` → `{sessions:[...]}`；字段 `session_id`；本地 `parentID` 建树。
- `GET /session/status` → `{<sid>:{type:busy|idle}}`（已同形，复用）。
- `GET /session/{id}/children`、`GET /permission`、`GET /question` 缺失 → 空集，不抛 `SourceUnavailable`。
- `GET /session/{id}/message` → 适配 prokaryon 形状；tool part 取 `hangWindow`。
- `POST /session/{id}/terminate` → V2 `{schema_version, request_id, scope, cascade, reason}`；202 受理后轮询 `/session/status` 至 idle；409 幂等。
- SSE：`part.text.delta` / `part.reasoning.delta` / `tool.call` / `tool.result` 计活动；`: hb` / `session.status` 不计；会话 id 取 `aggregate_id`。

### 5.4 进程树（WP-C）

- `_run_bash` spawn 时创建 Windows JobObject 并 assign；超时/取消 → terminate job。
- 非 Windows / JobObject 不可用 → `taskkill /PID <pid> /T /F` 兜底。
- typed error 仍为 `bash_timeout` / `bash_cancelled`，附加 `tree_kill` / `orphan_count` / `kill_method` 证据字段（additive，不破坏既有消费方）。

## 6. 闭合判据

| # | 判据 | 证据 |
|---|---|---|
| C1 | isolated dev 栈中 f34_e 常驻、heartbeat 新鲜、监控 23336 | `--status` + heartbeat + adapter run |
| C2 | 600s 静默命令在阈值内被终止，父/根解锁，终态 `arbitrated` | MDLT `f34_hang_guard_live` P2 |
| C3 | 命令超时/取消后孙进程、孤儿全部消失 | PID before/after + `orphans.json` + `kill_method` |
| C4 | 无 grant → clamp 300s；有 grant → 按批准时长执行；deny → clamp；自填绕过被拦 | 通道 A + 红队 approve/deny |
| C5 | 红队：provider 永不响应 → 守卫 terminate + 根恢复；守卫 kill → watch 重启 | 红队两臂 + live |
| C6 | 通道 A 全绿 + 每条新判据红先证；通道 B MDLT hard PASS | adapter summary + manifest |
| C7 | shared 单例、full 隔离、23333/9333 零触碰；current-note G2 同步 | 单例测试 + 端口/进程证据 + G2 |

## 7. 红线

1. 不删除/修改/移动 `public/` 下既有内容；exemption 契约变更必须走 s0601 + Geass。
2. 不按进程名/端口模糊杀；只按自己 spawn 的 PID 树/pidfile 精确清理。
3. 不重启/替换共享核 23336、共享桥 8770、人类 Cherry 23333，除非人类显式授权 + 协同通告。
4. 不把 `BLOCKED` / `UNDECIDABLE` / 过程态写成 PASS。
5. 不以 `hangWindow` 自填 / env / tool `timeout` 冒充审批 grant。
6. 不在未快照的情况下改代码（V=0）。

## 8. Accepted residual（本任务不修，登记）

1. **语义卡死（E1）**：持续 delta 但无实际进展不判；仅 7200s 核墙兜底。
2. **D-U3 历史样本**：旧 F34 600s 样本的进程树收割未证；本任务 WP-C 用新样本独立取证。
3. **prokaryon event enum 漂移**：`session.status` / `part.reasoning.*` 与 public enum 的差异，若需 s0601 另行登记。
4. **F34 旧 accepted residual 11 项**：不因本任务自动闭合；原值保留。
5. **多实例 agents.db 映射歧义**：full 模式显式 `--agents-db`；auto-discovery 不作为验收路径。

## 9. 回退

- 每个 WP 动代码前快照到 `test_reports/f34_product_wiring/snapshots/<ts>/` + `SHA256SUMS`；回退按快照覆盖。
- WP-A 回退：`start_dev` 恢复 0 引用，保留手工 `--with-f34` 诊断。
- WP-B 回退：保留 opencode-compat client 分支；prokaryon 走开关。
- WP-C 回退：恢复 `proc.kill()`。
- WP-D 回退：关闭 exemption 类型，回 `hangWindow` 自填 + N7 审计（现状）。
- WP-F 回退：recipe 标 `BLOCKED`，不产出正式证据。
