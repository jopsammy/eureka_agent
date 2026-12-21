---
timestamp: "2026-12-02 21:00:00"
issue_id: "模块0-20261202-F34W"
status: "已闭合（program-level，2026-12-03）"
---

# f34-product-wiring · 结构面

> 上游设计源：`test_reports/f34_product_wiring/DESIGN_RECON.md`；定形面：`spec.md`。
> 本文只写结构：组件、点级矩阵、冲突图、独立集、委派树、调度、写面令牌、回退点。

## 1. 组件图

```
人类 Cherry 23333 ── 红线，不纳入自动 scope
        │
start_dev.py（orchestrator, 不持有守护进程）
  ├─ ensure_prokaryon_kernel ──► prokaryon 23336（或 23336+N）
  ├─ ensure_kernel_guardian ──► kernel_guardian（detached，写 lease）
  ├─ ensure_bridge_standalone ─► bridge_standalone（detached，8770/8770+N）
  └─ ensure_hang_guard (NEW) ──► f34_e standalone（detached）
        ├─ 读 kernel lease actualPort / bridge sidecar bridgePort
        ├─ prokaryon 适配（/session,/status,/message,/api/event, terminate V2）
        ├─ 读 time_wall_grant（hang 租约）→ 延长窗口
        └─ heartbeat/pidfile/events/log（shared 或 dev-N 路径）

prokaryon builtin bash ──► JobObject + taskkill /T 兜底
governance_submit(exemption) ──► U3/Madoka ──► grant ledger ──► bash/f34 消费
```

## 2. 点级矩阵

| 点 | 内容 | 写面 | 装置/窗口 | 依赖 | 独立闭合判据 |
|---|---|---|---|---|---|
| P-A1 | f34_e standalone launcher（--watch/status/stop） | 新文件 `f34_eureka_guard_standalone.py` | 进程 | — | 起停/状态/重启单测 + live |
| P-A2 | `start_dev.ensure_hang_guard`（ensure-only） | `start_dev.py` | 启动链 | P-A1 CLI 冻结 | ensure 单测 + live |
| P-A3 | 跨进程单例锁 | `f34_hang_guard.py`/launcher/`guardian_config.py` | 文件锁 | P-A1 | 双启仅一活 |
| P-A4 | full 隔离路径键 | `guardian_config.py` | 路径派生 | P-A1/A2 | 两实例互不串台 |
| P-B1 | inventory + 本地建树 | `f34_hang_guard.py`（或新 adapter） | fake/真核 | — | fake RED→GREEN |
| P-B2 | messages + pending 空集 | 同上 | fake/真核 | B1 | fake 形状断言 |
| P-B3 | terminate V2 + 轮询 idle | 同上 | fake/真核 | B1 | 202→idle；409 幂等 |
| P-B4 | SSE 活动映射 + aggregate_id | 同上 | fake SSE | B1 | 心跳不刷新 / delta 刷新 |
| P-C1 | JobObject 主 | `builtin_tools.py` | Windows API | — | 孙进程 PID 消失 |
| P-C2 | taskkill /T 兜底 | 同上 | 进程 | C1 | 非 JobObject 路径 |
| P-C3 | typed error 证据字段 | 同上 | — | C1/C2 | additive 不破消费 |
| P-D1 | exemption 契约（s0601） | `public/**` + 提案 | Geass/人类 | — | 契约校验 + CHANGELOG |
| P-D2 | governance consumer | `u0_governance_consumer.py`/U3 | 治理链 | D1 | approve/deny 状态机 |
| P-D3 | grant ledger | 新 `time_wall_grant.py` | 文件锁 | — | 单次/过期/续租 |
| P-D4 | bash 墙消费 grant | `builtin_tools.py` | 进程 | D3 | 有/无 grant 两臂 |
| P-D5 | f34 hang 租约消费 | `f34_hang_guard.py` | 进程 | D3/B1 | 租约延长/过期回默认 |
| P-D6 | U1/submission 审计 | 治理 consumer/ledger | 账本 | D2/D3 | 事件可检索 |
| P-E1 | 活动语义对齐 | 并入 P-B4 | — | B4 | 同 B4 |
| P-F1 | MDLT recipe/manifest | `.opencode/skills/mdlt-machinery/references/**` | 适配器 | A/B/C/D | manifest 结构 + P0–P3 |
| P-F2 | adapter 包装/probe | `test_reports/**` | 适配器 | F1 | run-scoped 证据 |
| P-F3 | 红队（挂起/持续输出/审批） | `test_reports/**` | 隔离栈 | A/B/D | 四值判定 |
| P-F4 | 10min + 进程树 | `test_reports/**` | 隔离栈 | A/B/C | PID 证据 |
| P-F5 | approve/deny 两臂 | `test_reports/**` | 隔离栈 | D | 两臂终态 |
| P-F6 | 守卫 kill→watch 重启 | `test_reports/**` | 隔离栈 | A | heartbeat 恢复 |
| P-G1 | G2 closeout | `current-note.md` | — | 全 | 七字段同步 |

## 3. 冲突图与独立集

### 3.1 冲突边（同文件/同窗口/同写面）

| 冲突 | 点 | 处置 |
|---|---|---|
| `f34_hang_guard.py` | B1/B2/B3/B4 + D5 | 单一 owner（G1）；D5 由 G1 在 B 完成后加 hook，G4 只提供接口 |
| `builtin_tools.py` | C1/C2/C3 + D4 | 单一 owner（G3）；D4 由 G3 在 C 完成后加 hook，G4 只提供接口 |
| `public/**` | D1 | 仅 Geass 写；G4 提交提案，不直接改 |
| `start_dev.py`/`guardian_config.py` | A2/A4 | 单一 owner（G2） |
| `u0_governance_consumer.py`/U3 | D2/D6 | 单一 owner（G4） |
| `.opencode/skills/mdlt-machinery/**` | F1 | 单一 owner（G5） |
| 隔离 dev 栈/offset | F3/F4/F5/F6 | 装置令牌；G5 统一领用，串行起栈 |

### 3.2 独立集（并行宽度）

- **Wave 1（并行）**：G1（B）、G2（A）、G3（C）、G4（D 契约+ledger+consumer）、G5（F 装置骨架）——五组各自写面不相交。
- **Wave 2（收敛）**：G1 加 D5 hook；G3 加 D4 hook；G2 完成 ensure；G4 完成 approve 链；G5 完成 recipe。**只允许各组 owner 改自己的文件**。
- **Wave 3（独立验证）**：G6（≠实现者）跑通道 A/B/红队/10min/进程树/审批/重启。
- **Wave 4（闭合）**：主线程 G2 + 证据索引。

## 4. 委派树

```
主线程（Lelouch/指挥档）
├─ G1 f34 core 组（中层）
│  ├─ L-B1 prokaryon adapter 叶
│  └─ L-B2 fake/单测/红先证 叶
├─ G2 startup 组（中层）
│  ├─ L-A1 launcher 叶
│  ├─ L-A2 start_dev ensure 叶
│  └─ L-A3 单例锁/隔离键 叶
├─ G3 command 组（中层）
│  ├─ L-C1 JobObject 叶
│  └─ L-C2 进程树测试 叶
├─ G4 governance 组（中层）
│  ├─ L-D1 public exemption 契约 叶（经 Geass）
│  ├─ L-D2 consumer/审批 叶
│  └─ L-D3 grant ledger/审计 叶
├─ G5 test/evidence 组（中层）
│  ├─ L-F1 recipe/manifest 叶
│  ├─ L-F2 adapter/probe 叶
│  └─ L-F3 红队/10min/重启 叶
└─ G6 独立验证组（中层，≠实现者）
   ├─ L-V1 通道 A 复跑 叶
   ├─ L-V2 通道 B MDLT 叶
   └─ L-V3 红队/进程树/审批 叶
```

- 每个中层必须在委派 prompt 逐字携带 lelouch 召回块，并继续向下传递。
- 叶不越级宣称闭合；中层不自闭合；G6 只观察/取证，不改实现。
- 每组 task_id 由拉起方捕获并登记 `tasks.md`；主线程统一回填。

## 5. 调度（波次/装置/令牌）

| 波次 | 内容 | 并行 | 装置 | 门 |
|---|---|---|---|---|
| W1 | A/B/C/D/F 骨架 | G1–G5 | 只读 + 单测；不启共享栈 | 接口冻结 + 快照 |
| W2 | hook 接线 + 单组 live | G1–G5（各自文件） | 隔离 dev-N | W1 单测绿 |
| W3 | 端到端 + 红队 | G6 | 隔离 dev-N（串行） | W2 集成绿 |
| W4 | 闭合 | 主线程 | — | W3 四值齐全 |

**装置令牌**：
- 隔离栈 offset 由 G5 统一领用，登记 `test_reports/instances/OFFSET_REGISTRY.md`；避开 1–10 与近期槽。
- 同一时刻只起一台 full 栈；`avail≥6144MB`；串行启动；只连本实例 `runtime_ports_dev-N.json`。
- 共享 23336/8770/8779 只在 shared 集成段使用，且需先协同通告；人类 Cherry 23333 永不触碰。

## 6. 写面令牌

| 写面 | owner | 令牌规则 |
|---|---|---|
| `modules/模块0_核适配层/f34_hang_guard.py` | G1 | G1 全权；G4 只提供接口，不写 |
| `modules/模块0_核适配层/f34_eureka_guard.py` | G1 | 同上 |
| `modules/模块0_核适配层/f34_eureka_guard_standalone.py`（新） | G2 | G2 全权 |
| `start_dev.py` / `guardian_config.py` | G2 | G2 全权 |
| `modules/模块i_EurekaProkaryon/session/builtin_tools.py` | G3 | G3 全权；G4 只提供接口 |
| `modules/模块0_核适配层/time_wall_grant.py`（新） | G4 | G4 全权 |
| `u0_governance_consumer.py` / U3 | G4 | G4 全权 |
| `public/**` | Geass | 仅 s0601 流程；G4 提案 |
| `.opencode/skills/mdlt-machinery/references/**` | G5 | G5 全权 |
| `test_reports/f34_product_wiring/**` | G5/G6 | 各自 run-scoped 子目录 |
| `.trae/specs/f34-product-wiring/**` | 主线程 | 仅主线程 append/更新 |

## 7. 回退点

| 波次 | 回退 |
|---|---|
| W1 单测失败 | 各组回退到组内上一绿点；不改共享面 |
| W2 集成失败 | 关闭该 hook（开关），保留 W1 单测绿 |
| W3 live 失败 | 按 WP 回退（A→0 引用；B→opencode 分支；C→proc.kill；D→hangWindow 现状） |
| W4 闭合失败 | 不宣称闭合；登记 `UNDECIDABLE`/残余 |

## 8. 拓扑复核点

- W1 开始/结束：复核五组写面是否仍不相交；D 契约是否已过 s0601。
- W2 开始：复核 A/B/C 接口是否冻结；若 B 的 client 形状变化，A/C hook 需重排。
- W3 开始：复核独立验证组是否真的 ≠ 实现者；装置是否串行。
- W4：复核 C1–C7 证据是否齐全；缺一不宣称闭合。
