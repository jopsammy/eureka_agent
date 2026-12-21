---
timestamp: "2026-11-08"
issue_id: "模块0-20261108-8770deploy"
status: "进行中（待各 owner ack + 人类裁决窗口；当前未执行重启）"
related_files:
  - "D:/eureka_agent/modules/模块0_核适配层/u0_http_bridge.py"
  - "D:/eureka_agent/modules/模块0_核适配层/u0_capability_ledger.py"
  - "D:/eureka_agent/modules/模块0_核适配层/data/capability_ledger.jsonl"
  - "D:/eureka_agent/test_reports/f28/w5/8770_deploy_and_session_cleanup.json"
  - "D:/eureka_agent/test_reports/f28/coord_8770/evidence/preflight_readonly.json"
  - "D:/eureka_agent/.trae/specs/f28-capability-fusion/ledger/w4m2_impl_brief.md"
  - "D:/eureka_agent/.trae/specs/f28-capability-fusion/ledger/w5_live_brief.md"
  - "D:/eureka_agent/.trae/specs/f28-capability-fusion/ledger/s_c3_package.md"
affected_modules: ["模块0_核适配层"]
---

# 共享桥 8770 · 部署 W4-M2（Q3/Q6/madoka）协同锚点（异步沟通文档）

> **文档定位**：f28 F28-COORD 协同准备叶发起；供共享桥 8770 的所有 attach 支线（f26/f27/f29/f34/f36/f37/f39/f24-B2）+ 人类 Cherry 协同确认；作为「是否/何时/如何受控重启 8770 以加载 W4-M2 新码」的**单一落纸依据**。
> **纪律声明**：**零产品代码改动 / 零其他锚点改动 / 零进程操作**。本叶**未**重启/停止/替换共享桥 8770、**未**碰共享核 4096、**未**碰 23333、**未**起 dev、**未**跑 live。全部为只读核对。
> **读者**：上述涉事支线 owner、协调者（主线程/组级 lead）、人类（选择题）。
> **术语基线**：W4-M2 = f28 的 Q3/Q5/Q6/Q7 + madoka 令牌消费批（缓存/键/锁/错误语义，2026-11-08 落码）；TK-6 = `AGENTS §4.15` 共享核/桥协同窗口令牌；I4 = f28 的 `模块0→模块3` 契约化消费改版（11-06 已落，已加载进现桥）。

---

## 零、结论先行（TL;DR）

1. **源码 head ≠ 运行态**：共享桥 8770（PID **24132**，启动 **2026-11-08 06:27:21**）**早于**源码 `u0_http_bridge.py`（mtime **2026-11-08 06:55:30**）与 `u0_capability_ledger.py`（mtime **06:55:28**）→ **W4-M2 的 Q3/Q6/madoka 改动未被运行中的桥加载**。
2. **运行态已含的部分**：I4 capability_semantics consumer（`GET /api/capability/semantics` → 200/12、schemaVersion 1.0.0、semanticVersion 1.1.0）、F3-A mode token/audit、capability 路由表（mtime 均早于 06:27:21）→ 这些**已在现桥生效**。
3. **因此重启的增量 = 仅 W4-M2**（Q3 错误语义化 / Q6 compact 键 v2 + 跨进程锁 + 旧账本迁移 / madoka 门控），**不会**再"首次"连带 F3-A 或 I4（它们已在）。
4. **重启会一次性副作用**：Q6 启动迁移会把共享账本中 **4 条旧格式 compact 键** append-only tombstone（不可回滚，影响面有界=4 行；当前 v2 键=0）。
5. **回滚不是字节级**：`u0_http_bridge.py` / `u0_capability_ledger.py` 在 git 中为**未跟踪（??、无历史）**，且无 `pre/` 快照 → **无法逐字节恢复 pre-W4M2 桥**；回滚只能按变更档反向改码 + 重测（见 §六）。
6. **当前不建议立即重启**：本叶只读核对时（10:16–10:18）观测到 madoka 高频开关审计（rev7→rev10，UI 侧活动）——**存在在飞人类/活测活动**，需等安静窗口 + 各 owner ack。
7. **兼容性**：新码在契约层为**增量**（错误载荷新增 `code/category/retryable/internal`；路由表未变），非破坏性；**但有 3 项行为变更需他线显式接受**（见 §二.2）。**未发现"重启必然破坏他路未完成工作"的硬阻塞**；仅登记 **DF-1/DF-2 两个设计分叉/就绪缺口**（§七）。

---

## 一、事项与背景

### 1.1 问题

W4-M2（人类裁 Q3=B / Q5=B / Q6=B / Q7=投资补证）已在**工作区代码**落地并经 F40 静态通道全绿（`test_reports/f28/w4m2/{py_green,py_regress,c5_green2,c5_ops_green,...}`），但共享桥 8770 运行进程**早于**该改动启动，故新码**未在生产桥生效**。W5 live 叶已用私有桥 28778 完成 C3/C5/C6 live 取证（`ledger/w5_live_brief.md`），并只读确认 8770 仍为"W4-M2 之前"行为（`w5/8770_deploy_and_session_cleanup.json`：revert 404 返回旧通用形，无 `category/retryable`）。部署 = **BLOCKED / TK-6（协同窗口）**。

### 1.2 触发判据（cross-branch-coordination 强制清单命中）

- **② 变更面涉及自身权限外的共享资产**：8770 是全机共享桥，重启影响所有 attach 支线 → 须协同。
- **③ 并行支线在飞且存在资源/基线交叠**：f27 B7「0 客户端 8770 窗口 5/5」、f34 投影 live、f39 终止桥、f24 B2 等均依赖 8770。
- **④ 需冻结/请求跨支线动作**：需各 owner 配合安静窗口并 re-ack。
- ⇒ **必须**走 `cross-branch-coordination`（本锚点即步 1「备锚」产物；本叶不执行步 4 停手以外的任何重启）。

### 1.3 变更内容（W4-M2 · 逐项）

| 项 | 内容 | 影响层 | 对共享桥的行为变化 |
|---|---|---|---|
| **Q3 / C3** | `_capability_error_payload` 生产消费 `u0_session_capability_bridge.map_error`；`_forward_capability` 错误语义化 | 桥（模块0） | 转发异常的用户可见错误由 `{error:{name,message}}` → `{error:{code,category,retryable,message,internal:{name,message,status,code}}}`（语义文案；内部保留原始码/文本） |
| **Q6 / C6** | compact 键改 `content-v2-<count>-<sha1(id+parts)[:16]>-<provider>_<model\|nomodel>`；`interprocess_key_lock`（目录锁 + stale + 有界等待降级）；`migrate_legacy_compact_keys`（启动执行，旧键 tombstone） | 桥（模块0）+ 账本 | compact 幂等键**格式变更**；启动时对旧格式 compact 键做一次性 tombstone；多进程按键加锁 |
| **madoka 门控** | `_forward_capability` 前置 `_madoka_gate.is_madoka_enabled()`；chat 态 → `503 madoka_inactive`（带 capability） | 桥（模块0） | 能力转发**受 madoka 启闭门控**：madoka 关闭时能力调用被拒（503），eureka 态正常 |
| **Q5 / C5** | `useTopicState.ts` 缓存回收 + home 路径；`useMessageOperations.ts` 写 scope | cherry 渲染层（f28 H 组） | **不涉及桥进程**；随渲染层构建/实例生效，**不需要重启 8770** |
| **Q7** | C7 授权台账骨架 + C8 smoke/typecheck | 证据/治理 | 不涉及桥运行行为 |

> 部署范围（桥侧）：**仅 `u0_http_bridge.py` + `u0_capability_ledger.py` 两文件**。Q5 属渲染层，不在本次桥重启内。

### 1.4 为什么必须重启 8770（运行态 ≠ 源码 head）

- Python 桥在**进程启动时**导入并缓存模块；运行中改源码**不热加载**。
- 事实链：8770 进程 start = **06:27:21**；`u0_http_bridge.py` / `u0_capability_ledger.py` mtime = **06:55:28/06:55:30**（其 `__pycache__/*.pyc` 亦在 **06:55:52** 被 W4-M2 的测试跑重编译，但运行进程内存中仍是 06:27 版本）。
- 端到端反证：W4-M2 新码的特征端点/行为在现桥**不存在旧语义**——`GET /api/capability/semantics` 200/12 证明 I4 已加载；而 revert 错误仍为旧通用形（w5 证据）说明 Q3 未加载 → 二者不矛盾，恰好把"增量=W4-M2"钉死。

---

## 二、影响面

### 2.1 基线快照（本叶只读实测，2026-11-08 10:20）

| 对象 | 现值 | 证据 |
|---|---|---|
| 共享桥 8770 | PID **24132**，start **2026-11-08 06:27:21**，`python -m 模块0_核适配层.u0_http_bridge`；healthz 200，kernelChannel **up**，kernelBaseUrl `http://127.0.0.1:4096`，instanceTag `dev-default`，spectrumOffset `0` | healthz + `bridge_instance.json` |
| 共享核 4096 | PID **29888**，start **2026-11-08 08:48:40**；`/api/health` 200 | 只读（**非本叶重启**；属他线 ~08:48 重启） |
| 源码 head（桥） | `u0_http_bridge.py` mtime 06:55:30 / 289567 B / sha256 `69217D94…C84E8FA`；`u0_capability_ledger.py` mtime 06:55:28 / 15843 B / sha256 `15825DB8…58379692` | Get-FileHash |
| 账本 | `capability_ledger.jsonl` 50 行；旧格式 compact **4**、v2 compact **0**、fork 17、tombstone 0 | 只读统计 |
| madoka 状态 | `madoka_state.json`：enabled **true**、phase **eureka**、rev 10、updated 10:18:05 | 只读 |
| git | `u0_http_bridge.py` / `u0_capability_ledger.py` / `test_f28_cross_layer_idempotency.py` = **未跟踪 ??**、无提交历史；无 `pre/` 快照 | git status |

### 2.2 受影响支线清单（涉事方全集 · 请求补充）

| 涉事方 | 与 8770 的关系 | 重启/新码的具体影响 | 需 ack 的点 |
|---|---|---|---|
| **f26**（模式/启闭 madoso 桥消费） | 拥有 madoka 单一状态源（`模块3.madoka_state`）；桥消费其门控 | 重启后 `_forward_capability` 前置 madoka 门控：**chat 态能力调用 503 `madoka_inactive`** | 确认接受门控语义（eureka 态正常；chat 态 503）；确认 madoka 写面无冲突 |
| **f27**（B7 共享 5/5） | 其 B7 判据要求「**0 客户端 8770 窗口**」跑 shared 5/5 | 重启本身就是一次 8770 客户端清空；重启后需**重跑 shared 5/5** | 确认窗口安排；确认 5/5 复跑时机与判据 |
| **f29**（运行时配置） | U0 桥区段所有权隔离（TK-3）；配置面 | 改的是 U0 桥两文件；f29 有 U0 区段占位 | 确认无区段撞面；确认运行时配置不受影响 |
| **f34**（投影 live） | 消费桥事件/SSE | 重启瞬间 SSE 断连，投影 live 可能中断一次 | 确认无在飞 f34 live；确认断连可接受 |
| **f36**（共享面纪律） | U0 客户段后继 owner | 同 U0 区段 | 确认共享面纪律与顺序（TK-3：f28→f26→f29→f36） |
| **f37**（B7 对账） | 与 f27 共享 B7 对账 | 同 f27：重启后需对账/复跑 | 确认对账口径与复跑时机 |
| **f39**（终止桥 / run-state） | 依赖桥的 run-state/终止链路 | 重启断连，在飞终止态可能受影响 | 确认无在飞终止 live；确认断连可接受 |
| **f24 B2** | 活测依赖桥 | 重启断连，在飞活测失败 | 确认无在飞 B2 活测 |
| **人类 Cherry 23333** | 渲染层经 8770 连核 | 重启瞬间 Cherry 侧请求失败/SSE 断 | 确认不在关键操作中；确认可接受短暂断连（**本叶未触碰 23333**，窗口前须按 §4.15 复核 owner） |

> **涉事方补充权**：任何支线若判定自身受 8770 重启影响而未被列入，可在本锚点追加回应节补充；协调者须纳入。

### 2.3 共享资源 / 写面 / 串行点

- 共享面：**8770（全机唯一共享桥）** + 其账本 `data/capability_ledger.jsonl`（唯一共享写面，会被 Q6 迁移写 tombstone）。
- 串行点：重启为**单点串行**；核 4096 **不重启**；若需重启核则另走协同（本包不含）。
- 不在本包：cherry 源码/Q5（渲染层，另有实例构建生效）；`public/`（零改动）；`current-note`（主线程 G2）；`DECISION_SHEET`（用户）。

---

## 三、议案（部署/窗口/回滚建议）

### 3.1 建议窗口

1. **避开在飞 live**：f27 B7、f34、f39、f24 B2 均无在飞；madoka 开关活动已平息（本叶观测 10:16–10:18 有 UI 开关活动 → 不建议彼时重启）。
2. **资源门**：free ≥ 6144MB（目标 8192MB）；不叠加新负载。
3. **单实例串行**：一次受控重启，重启后立即 healthz/kernelChannel 校验；失败按 §六 回退。
4. **优先低峰**：非活测高峰、非人类关键操作期。

### 3.2 前置检查（执行者重启前逐项机判并落证据）

1. 复核 8770 owner PID/start（本叶：24132@06:27:21；**若已被他线重启则本包基线失效，须重测再判**）。
2. 核 4096 `/api/health` 200 + owner 与预期一致（本叶：29888@08:48:40；核不重启）。
3. 各 owner ack 落齐 + 确认无在飞 live（f27/f34/f39/f24 B2）；查询 `runtime_ports*.json` 与实际 owner。
4. **只读快照**（部署前）：复制当前 head 两文件 + `capability_ledger.jsonl` 到 `test_reports/f28/coord_8770/evidence/`（供事后取证；不可替代 pre-W4M2 基线）。
5. 记录旧格式 compact 键数（本叶=4）；重启后核对迁移 tombstone 行数=4（不伪造）。
6. 确认 madoka 状态（本叶 enabled=true/eureka）；知悉 chat 态将 503。
7. 资源门：free ≥ 6144MB、本进程 RSS < 1GB。
8. **不按名/端口模糊杀**；只按本实例自管 PID/端口定位（§4.15）。

### 3.3 重启后回归（部署验收，逐项机判）

- `GET :8770/healthz` 200 + `kernelChannel=up`。
- `GET :8770/api/capability/semantics` 200/12/1.0.0/1.1.0（I4 保持）。
- Q3：对不存在会话 `POST .../revert`（harmless）→ 错误载荷含 `code/category/retryable` 且 `internal` 保留原始核码（**新码特征**）。
- Q6：compact 同边界回放不新增键；编辑 part / 换 provider-model 改变键；同 key 同 child；启动迁移把 4 条旧键 tombstone（`reason=legacy_compact_key_migrated`）。
- madoka：chat 态能力调用 503 `madoka_inactive`；eureka 态正常。

---

## 四、己方约束与边界（本叶）

- **只读**：本叶声明「零重启/零停止/零替换/零 spawn/零 live/零产品码改动」。
- **已停手面**：本叶不持有任何 8770 操作权；不执行部署。
- **不代写他方锚点**：各 owner 在自己的回应节表态；本叶不代签。
- **不宣称闭合**：本锚点**不宣称** f28/C3/C5/C6/C7/C8 闭合，也不宣称部署完成。

---

## 五、验证与判据（联合验收）

- **部署达成** = §3.3 全部机判 PASS + Q6 迁移 tombstone 计数一致（4→0 活跃旧键）+ 共享 owner 除 8770 外不变（4096 不重启）。
- **回滚达成** = §六 触发后 healthz 恢复 200 + kernelChannel up + 旧行为复原（视回退层级）。
- **不可判定**（四值纪律）：若观察动作未发生（如端点不可达）→ 判 `UNDECIDABLE`，不得报红/绿；资源不过 → `BLOCKED(resource)`。

---

## 六、风险与回退

### 6.1 风险清单

| # | 风险 | 等级 | 缓解 |
|---|---|---|---|
| R-1 | 重启断开所有 attach 实例 SSE（含人类 Cherry、各 dev） | 中 | 安静窗口 + 各 owner ack + 重启后立即校验/通知 |
| R-2 | **Q6 启动迁移一次性 tombstone 4 条旧 compact 键**（不可逆） | 中（有界） | 显式告知各 owner/人类；迁移数量=4，可核 |
| R-3 | **错误载荷形状变更**（消费方按旧 `{name,message}` 解析者可能失配） | 中 | 各消费方 ack；确认消费方兼容 `code/category/retryable` 或忽略未知字段 |
| R-4 | **madoka 门控**：chat 态能力调用 503 | 中 | f26 ack；确认 UI 对 503 `madoka_inactive` 的呈现/回退 |
| R-5 | **无字节级回滚基线**（未跟踪、无 pre 快照） | 高（就绪缺口） | 见 6.2；建议先补 pre-W4M2 重构或明确接受"代码级回退" |
| R-6 | 重启与在飞 live/baseline 交叠 | 中 | 前置检查 3 + ack |
| R-7 | 核 4096 若恰在重启窗又被他线重启（观测到 08:48 已有他线重启） | 低-中 | 重启前复核核 owner；核不重启，仅观测 |

### 6.2 回滚方案（分层，诚实登记局限）

- **R0（首选，失败即重来）**：若重启后 healthz 非 200 / kernelChannel down / 启动异常 → **用同一份当前 head（W4-M2）再次受控重启**（确定性；W4-M2 已静态 GREEN，`py_green` 18P/4S、`py_regress` 58P/5S/35sub）。
- **R1（行为级回退，非即时）**：若 W4-M2 行为导致回归需退回 W4-M2 前语义 → 按变更档 `20261108_模块0_f28W4M2_Q3Q5Q6Q7实现.md` **反向改码**（撤 Q3 helper、Q6 键格式回退为 `content-<count>-<hash>`、移除锁/迁移、移除 madoka 门控）→ 重跑 py 测试 → 再重启。**这是代码级回退，不是字节恢复**。
- **R2（账本，不可逆）**：已被 tombstone 的旧 compact 键为 append-only，**不可恢复**；影响面有界（4 行）；如需"保留旧回放"须另批按会话内容重算新键（W4-M2 R5 已登记）。
- **健康校验**：每次重启后 `GET /healthz` 200 + `kernelChannel=up`；核 4096 仍 200。
- **就绪缺口 DF-2**：当前**无法逐字节恢复 pre-W4M2 桥**。建议人类在授权前决定：**(i)** 先重建 pre-W4M2 源基线（按变更档反向 + 测试锁定）再重启；或 **(ii)** 明确接受"仅代码级回退"。

---

## 七、未决问题 / 设计分叉（呈协调者/人类）

| # | 项 | 性质 | 说明 |
|---|---|---|---|
| **Q-WIN** | 窗口授权 | 人类裁决 | 是否授权在 §3.1 窗口受控重启 8770（见 §九 选择题） |
| **DF-1** | Q6 启动迁移的**不可逆账本副作用** | 设计分叉/价值取舍 | 重启即一次 tombstone 4 条旧 compact 键；是否接受该一次性代价（或延后 Q6 部署）需人类/受影响 owner 明确 |
| **DF-2** | **无 pre-W4M2 字节基线** | 就绪缺口 | 未跟踪 + 无 pre 快照；回退只能代码级。是否先补基线再部署 |
| Q-ACK | 各 owner ack | 协同 | f26/f27/f29/f34/f36/f37/f39/f24-B2/人类 Cherry 逐条 ack（见 §八.2） |
| Q-B7 | f27 B7 5/5 复跑时机 | 协同 | 重启=0 客户端窗口；5/5 复跑在重启后何时执行由 f27/f37 定 |

> **是否发现硬阻塞**：**未发现**「新码与当前共享桥契约不兼容」的破坏性阻塞（错误载荷为增量、路由表不变、I4 已加载）。**但登记两个需人类/owner 显式处置的项**（DF-1 不可逆账本副作用、DF-2 无字节回滚基线）。在 DF-1/DF-2 未被显式接受前，**不得单方重启**。

---

## 八、停手登记与等待项

### 8.1 停手登记

| 对象 | 范围 | 执行者 | 时刻 | 解冻条件 | 例外 |
|---|---|---|---|---|---|
| 共享桥 8770 重启/替换 | 本 episode 涉争面 | 本叶（发起方） | 2026-11-08 10:20（本锚点建立起） | 各 owner ack + 人类窗口授权 + 前置检查 PASS | 无（本叶本就不持有重启权） |
| 共享核 4096 重启/替换 | — | — | — | **不在本 episode**；如需另走协同 | 只读观测 |

### 8.2 等待项（等谁 / 等什么 / 期望回应）

| # | 等谁 | 等什么 | 期望回应 |
|---|---|---|---|
| W1 | f26 | ack：madoka 门控 503 语义 + madoka 写面无冲突 | 本锚点回应节 |
| W2 | f27 | ack：窗口 + B7 5/5 复跑安排 | 回应节 |
| W3 | f29 | ack：U0 区段无撞面 + 运行时配置无影响 | 回应节 |
| W4 | f34 | ack：无在飞投影 live + 断连可接受 | 回应节 |
| W5 | f36 | ack：共享面纪律/顺序（TK-3） | 回应节 |
| W6 | f37 | ack：B7 对账口径 + 复跑时机 | 回应节 |
| W7 | f39 | ack：无在飞终止 live + 断连可接受 | 回应节 |
| W8 | f24 B2 | ack：无在飞活测 | 回应节 |
| W9 | 人类 Cherry | ack：非关键操作期；确认可接受短暂断连 | 回应节/人类转达 |
| W10 | 人类 | 窗口授权 + DF-1/DF-2 处置（选择题 §九） | 裁定 |

> **监听义务（I-11）**：涉事各方在本锚点追加回应前，按节奏（默认每 2 分钟）主动重读本锚点；本 episode 为**阻塞性**（在 8770 部署窗解除前，涉争面停手）。**沉默 ≠ 同意**。

---

## 九、待人类裁决的选择题（EC-7：选择题，非填空）

> **问题**：是否、以及如何受控重启共享桥 8770 以加载 W4-M2 新码（Q3/Q6/madoka）？

| 选项 | 含义 | 代价 / 风险 |
|---|---|---|
| **A · 授权窗口重启** | 在安静窗口 + 全 owner ack + §3.2 前置 PASS 后受控重启 8770（接受 DF-1：4 条旧 compact 键一次性 tombstone） | 短暂断连所有 attach；Q6 迁移不可逆（4 行）；需各线配合 |
| **B · 暂缓** | 保持 8770 现码；W4-M2 代码 + 静态证据保留，部署面继续 `BLOCKED / TK-6` | f28 C3/C6/madoka 的生产面 live 不能升格；部署缺口延续 |
| **C · 分阶段（先补基线再部署）** | 先按变更档重建 pre-W4M2 源基线并锁定（消除 DF-2），再按 A 部署 | 多一轮准备；但回滚从"代码级"升级为"可验证基线" |
| **D · 仅部署 Q3+madoka，延后 Q6** | 只上错误语义化 + madoka 门控，Q6 键/锁/启动迁移另批（避免 DF-1 不可逆） | 需拆分部署（代码级），C6 仍部署未生效；工作量增加 |

> 请求人类：**选定一项**（可附条件）。未获裁决前，本叶**不执行任何重启**。

---

## 十、各支线回应（协同分析 · 只追加）

> 各 owner 在本节下方按模板追加：姿态声明（停手状态/资产可用性）+ 对 §一~§六 的确认/修正/建议/问 + 对自身切片的接受/修正/附条件。

### （待 f26 / f27 / f29 / f34 / f36 / f37 / f39 / f24-B2 / 人类 Cherry 追加）

---

## 十一、发起方共识回应（逐条答复 · 只追加）

（待各方回应后追加）

---

## 十二、裁定与共识（逐条共识表 + 人类裁定登记 + 解冻记录 · 只追加）

| 项 | 状态 | 记录 |
|---|---|---|
| Q-WIN | 待裁定（人类选择题 §九） | — |
| DF-1 | 待处置 | — |
| DF-2 | 待处置 | — |
| 各 owner ack | 待回应 | — |

---

## 附：文档元信息

- **版本 / 状态**：v0（2026-11-08）· 进行中（待 ack + 人类裁决；未执行重启）。
- **三段交接**：
  - (1) 工程过程：读 skill + f28 四锚/note + 两份 ledger brief + DECISION_ALIGNMENT/S5_REPLAN_v2 相关段 + `w5/8770_deploy_and_session_cleanup.json` → 只读实测 8770/4096/源码 mtime/账本/madoka/git → 建本锚点。
  - (2) 交接状态：**未闭合**（协同进行中；`未闭合`）。
  - (3) 最终结果：本锚点 + 只读证据 `test_reports/f28/coord_8770/evidence/preflight_readonly.json`；未执行部署。
- **未验证项（显式登记）**：人类 Cherry 23333 owner（本叶未触碰，窗口前复核）；各 owner 在飞状态（依赖各线 ack）；Q6 迁移 4 键 tombstone 的实际发生（部署后核对，当前尚未发生）。
- **非声明**：本锚点不宣称 f28 / C3 / C5 / C6 / C7 / C8 闭合，不宣称部署完成，不宣称任何产品 PASS。


---

## 十三、执行回执（F03-DEPLOY，2026-11-09）· 只追加

- **Q-WIN**：**人类裁决 F-03=A（授权窗口重启）**；本叶于 2026-11-09 00:51 执行。
- **前置实测修正**：8770 自 11-09 00:17 由他线「从 DOWN 拉起」后**已运行 W4-M2**（Q3 语义载荷可证）；**「8770 仍旧码」口径作废**。本窗真正增量 = **F05-D10（f24，人类 F-05=D）**。
- **DF-1**：**消解为 0**——活跃旧格式 compact 键 = 0（§二.1 的「4」为原始行数，含 2 条已 invalidated + 1 条 `:session` 旧形）；`migrate()` 两跑 `[]`、账本行数不变。**本次重启无不可逆账本副作用**。
- **DF-2**：**仍为残余**（无 git/无备份/无 pre 快照，已复核）；补救 = 部署目标 head 字节快照 + F05-D10/W4-M2 反向改码配方（`test_reports/f28/f03_deploy/rollback/ROLLBACK.md`）。
- **执行**：精确 PID 停止 8770 子树 [14904→(15424,12636)]，**排除** kernel 21340 / guardian 13600；新桥 **7544**；核 4096 与 23333 前后不变。
- **验收**：F40 PASS（healthz/kernelChannel up/semantics 200-12/Q3 语义载荷/Q6 迁移幂等/madoka eureka/多 UI SSE 3×200/lease 4096/单核/23333 absent/head markers）。**Q6 live compact = UNDECIDABLE**（常规档位 `compaction_not_exposed`，未切档）。
- **各自 owner ack**：f24 F05-D10 与 f34 F02-DEEP 在 `OFFSET_REGISTRY.md` 均标 **RELEASED**；本窗实测 **0 客户端、无 dev 实例、无 electron**，构成事实静默窗。**沉默不等于同意**——如任一方对「F05-D10 随 head 上桥」有异议，可用 `rollback/ROLLBACK.md` R1 回退；请在该节追加。
- **非声明**：本回执不宣称 f28/C3/C5/C6/C7/C8 或 f24 闭合；f28 仍未闭合、不可签收。
