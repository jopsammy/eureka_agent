# GOVERNANCE_POLICY（Wave 5 冻结策略）

- 断面：2026-12-05（人类裁决「U3/U5p/U1 现在全面修」）
- 角色：中层语义层 / group lead
- 性质：**冻结策略**——语义 / 默认值 / 回退开关 / 失败模式。三叶实现须先读本文件。
- 硬边界：不改 `public/`、不写共享 DB、不重启共享栈、不按名杀；无窗；按 PID 精确清理。
- 状态观察（只读）：共享栈 owner 本回合测得 23336=23220 / 8770=15436 / 8779=5972（与主线程所述 17016/26520 不同，疑又一次重启；**本波不触碰，仅记录**）。

## 0. 闸门判定（先于实现）

任一情况出现 → **停手返回闸门包**（证据 + 2–4 选项 + 影响面 + 推荐），不得强改：
- 需要改 `public/` schema/契约（含对外 API 形状/字段/枚举）。
- 需要改变**不可逆治理语义**（如自动拒绝请示、自动闭合）。
- 需要删改 durable 账本/审计真相（只可读、只可派生淘汰）。

内部实现、外部可观测语义保持 → 写 rules-6 变更档后实现。

---

## 1. U1 共享账本多进程写

### 语义
- 在 `u1_governance_ledger._append` 与 manifest 更新外增加**跨进程互斥**，使多进程共享同一 `events.jsonl` 写入不丢行、不损坏。
- 机制：Windows `msvcrt.locking` / POSIX `fcntl.flock`；锁文件默认 `events.jsonl.lock`（与账本同目录），可 env `EUREKA_LEDGER_LOCK_PATH` 覆盖。**锁文件不得落 `public/`**。
- 临界区：`append(事件行) + manifest 更新` 在**同一锁**内完成。
- 获取锁：**有界等待（默认 10s）**；超时 → **显式错误**（不得静默丢事件）。
- 释放：`finally` 确保释放（异常/超时均释放）。

### 默认值
- `EUREKA_LEDGER_SHARED_WRITE`：默认 **1（开）**；`0` = **逐字节旧行为**（无锁）。
- `EUREKA_LEDGER_LOCK_WAIT_S`：默认 **10**。

### 回退开关
- `EUREKA_LEDGER_SHARED_WRITE=0` → 回退旧行为（单写者拓扑）。

### 失败模式
- 锁等待超时 → 抛显式错误（附锁路径/等待时长），调用方可见；**不得**降级为无锁写。
- 进程崩溃 → advisory 锁随进程退出释放；不产生死锁；残留 lock 文件无害。

### 拓扑
- 推荐仍是**每实例独立账本单写者**；共享写现为**安全支持**（非推荐默认拓扑）。

---

## 2. U3 submission 保留 / 超时 / 增量尾读

### 语义
- **终态保留（双上限）**：`_projection` 中终态记录按 **时间 + 数量** 双上限保留（先到即淘汰）。淘汰**只影响内存投影**；**durable 账本保留**。
- **淘汰后读取**：`find_by_session_id` / `get` 对已淘汰 id **回退 durable 尾部读取**；不得返回伪造终态。
- **awaiting_human TTL**：到期**不自动拒绝**（拒绝是治理裁决）；标记 `expired`/`stale` + 可观测告警（U6/日志/计数器）；该记录随后按终态保留策略淘汰；原裁决仍可由人类处理。
- **`_durable_tail` 增量尾读**：缓存 last offset/sequence，仅读新增；避免每次 append 全量扫；**保留全量重建路径**。

### 默认值
- `EUREKA_SUBMISSION_RETENTION`：默认 **1（开）**。
- `EUREKA_SUBMISSION_TERMINAL_MAX`：默认 **2000**（终态条数）。
- `EUREKA_SUBMISSION_TERMINAL_TTL_S`：默认 **604800（7 天）**。
- `EUREKA_AWAITING_HUMAN_TTL_S`：默认 **86400（24h）**。
- `EUREKA_DURABLE_TAIL_INCREMENTAL`：默认 **1（开）**。

### 回退开关
- `EUREKA_SUBMISSION_RETENTION=0`（不淘汰，旧行为）。
- `EUREKA_AWAITING_HUMAN_TTL_S=0`（不做 TTL 标记，旧行为）。
- `EUREKA_DURABLE_TAIL_INCREMENTAL=0`（回退全量扫）。

### 失败模式
- durable 读取失败 → 返回显式错误/unknown（不伪造终态）。
- TTL 到期 → 标 expired/stale + 告警；**不自动拒绝**、不改变原裁决可处理性。
- 淘汰与并发读写 → 淘汰原子；读侧在淘汰边界不返回半态（必要时回退 durable）。

### 闸门
- 若「expired/stale」新增字段/枚举属 `public/` 契约 → 闸门包（可改为内部派生标记 + 日志/计数器，不改公开 schema）。

---

## 3. U5p 子会话淘汰 / 周期清理

### 语义
- `SubagentStateRegistry` **终态记录**按 **LRU + 时间/数量上限**保留；**非终态不淘汰**。
- 周期清理：接入桥**既有周期看护**（如 `_sidecar_kernel_reconciler` 或等价）调用 `reconcile_stale()` + 终态淘汰；**不得新增无界定时器**。
- 淘汰后 `get()` 返回 `archived`/`unknown` **tombstone**；**不得**回退 `requested`（防“复活”）。
- 消费侧（集群树/委派区）对 tombstone 的显示更新；**不改 `public/` 契约**；若需 schema 变更 → 闸门包。

### 默认值
- `EUREKA_SUBAGENT_EVICTION`：默认 **1（开）**。
- `EUREKA_SUBAGENT_TERMINAL_MAX`：默认 **2000**（终态条数）。
- `EUREKA_SUBAGENT_TERMINAL_TTL_S`：默认 **86400（24h）**。

### 回退开关
- `EUREKA_SUBAGENT_EVICTION=0` → 不淘汰（旧行为）。

### 失败模式
- 淘汰后 `get()` 命中的是 tombstone（archived/unknown），集中显示为已归档；**绝不**复活为 requested。
- 周期清理异常 → 有界捕获 + 日志/计数器，不拖垮桥周期看护；不引入无界重试。

### 闸门
- 若 tombstone 状态需要 `public/` schema 新枚举 → 闸门包（可改为内部状态 + 显示层映射）。

---

## 4. 验证口径（三叶共用）

- **RED→GREEN**：反事实（旧行为下无界/丢行/全量扫/复活）断言失败 → 新行为断言通过；不得恒真。
- **合成 soak**：
  - U1：6 进程 × 150 写 → **0 丢行**、manifest 一致、无死锁；锁超时显式错误路径。
  - U3：300/3000 提交 + 2k/16k append 延迟（增量尾读不劣化）；awaiting TTL 标记不自动拒绝；淘汰后 durable 可读。
  - U5p：2000 终态有界、周期清理生效、tombstone 不复活。
- **回归**：各模块既有套件 + 桥/集群树消费侧。
- 每叶写面互不冲突（见下）。

## 5. 写面（三叶独占，防冲突）

| 叶 | 写面 |
|---|---|
| L-U1 | `modules/模块1_治理事件日志/u1_governance_ledger.py`、`u1_ledger_manifest.py` + 测试 |
| L-U3 | `modules/模块3_控制面闸门/submission_store.py` + 测试 |
| L-U5p | `modules/模块0_核适配层/u0_subagent_state.py` + `u0_http_bridge.py`（**本轮 U5p 独占该文件**）+ 测试 |

- 变更档：`.trae/documents/20261205_模块1_共享账本跨进程锁.md` / `20261205_模块3_提交保留与请示超时.md` / `20261205_模块0p_子会话淘汰与周期清理.md`。
- 证据：`test_reports/longrun_soak/wave5/L-U1|L-U3|L-U5p/`。

## 6. 部署（本波不执行重启）

- U1：写账本进程下次加载生效（核/桥/治理进程按实际导入）。
- U3：控制面闸门进程（核/治理）重启生效。
- U5p：桥重启生效（`u0_http_bridge.py` 周期看护 + `u0_subagent_state.py`）。
- 具体由 `DEPLOYMENT_PLAN.md` 合流；**本波不自行重启共享栈**。
