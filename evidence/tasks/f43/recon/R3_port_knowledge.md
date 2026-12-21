# R3 · 端口占用鲁棒性「早期知识考古」（只读）

- 角色：f43 只读知识考古叶 R3
- 日期：2026-12-02
- 纪律：只读；未改代码 / 配置 / 进程；未杀任何进程
- 召回：`G0-zero-mask-meta-discipline-ritual` + `popper-sword-coding`（已显式加载）
- 目的：先找本仓**早已形成**的端口占用方案，判断是否还需新造；不做新方案设计

---

## 〇、一句话结论

**本仓早已自然形成方案**：`api` 外部占用**不 fatal**——由 Cherry 主进程 `server.ts` 在 `EADDRINUSE` 时 +1..+20 顺延，实际口写 `runtime_ports`，消费方按实际口寻址；`kernel` 则有更成熟的「占用方身份分类 + 4096..4115 回退」；`bridge` 为「健康则 attach、非健康则 fail-loud，不杀」。本次失败**不是缺设计**，而是 `start_dev.py` 的 2026-11-20/21「默认不清场」预检把**任何 LISTENING**（含外部 Cherry 的 23333）都当本实例冲突，**没有接上既有设计**。当前事件（外部 Cherry 占 23333）可直接落地，无需新架构。

---

## 一、本仓既有端口模型（谁定义 / 谁顺延 / 谁清场 / 谁只读）

### 1.1 端口谱与偏移（单一真相源）

- 唯一真相源 = `cherry-studio-v1.9/src/main/apiServer/port_spectrum.json`
  - `offset_env = EUREKA_SPECTRUM_OFFSET`、`default_offset=0`、`self_iteration.offset=20000`：`port_spectrum.json:4-10`
  - services：`vite base 5173` / `cdp 9333` / `api 23333` / `kernel canonical 4096` / `bridge 8770`：`:33-60`
  - `api.fallback_limit = 20`（注释明确「api 允许顺延，实际口以 server.ts 落盘 + 渲染层 apiServerActualPort 消费」）：`:36-39`
  - `kernel` = canonical-first + lease 唯一权威 + 确定性回退（4096..4115，owner=kernel_guardian）：`:40-56`
  - `bridge` = external（实际口权威在 sidecar；谱只给期望口/回退）：`:57-60`
  - 共享边界：`kernel:4096 / bridge:8770 / opencode_config / data / ledgers / anchors` 共享；`userData / vite / cdp / api` per-instance：`:14-24`
- TS 解析器 `portSpectrum.ts`
  - `getOffset()`：env 优先；SI = `20000 + suffix*100`；否则 `default_offset`：`:90-100`
  - `resolvePort(name)`：专用 env > `base + offset`：`:110-117`
  - `resolveInstanceKernelPort()`：lease 优先 → canonical 单次探测 → 显式错误；SI 保持 `base+offset` 独占：`:469-484`
  - `resolveBridgeBaseUrl()`：env → sidecar 实际口 → 仅 offset=0 允许谱期望口回退（WARN）→ 非基线 fail-loud：`:700-729`
  - `ensureSelfIterationEnv()`：SI 的 userData / 四 XDG 根 / 账本 / 桥日志 / anchors 全部 per-instance：`:542-597`
- Python 侧同源：`test_reports/lib/runtime_ports.py`
  - `base(name)` = env > `base+offset`：`:140-150`
  - `base_no_offset(name)`：shared 模式共享资源（桥）钉 base：`:153-170`
  - runtime_ports 单文件按 tag 精确读，不 glob 合并他实例（D4）：`:99-131`

### 1.2 各层职责（顺延 / 清场 / 只读）

| 端口/资源 | 绑定与顺延责任方 | 清场责任 | 只读消费方 |
|---|---|---|---|
| `api` 23333(+N) | **Cherry 主进程** `server.ts:42-60`（EADDRINUSE → +1..+20，实际口 `syncRuntimePort` + `writeRuntimePorts` `:53-58,108-116`） | start_dev 仅应清「本实例」；当前实现误把所有 owner 都当可清（见 §二） | renderer（`apiServerActualPort`）、探针、`start_dev.wait_api_ready` |
| `kernel` 4096（旧核）/23336（prokaryon） | **kernel_guardian**：canonical 被非核进程占用 → 4096..4115 升序回退并写 lease（`kernel_guardian.py:11-12,1980-1981`；`guardian_config.py:37-38`） | 仅 guardian / 人类；start_dev 明示「核口永不进清场名单」（`start_dev.py:4491-4493,4506-4515`） | 所有消费方**只读 lease**，不扫描（`portSpectrum.ts:202-214,438-445`） |
| `bridge` 8770 | Python 绑定者（sidecar 唯一权威）；shared = attach 健康桥，非健康 fail-loud（`port_spectrum.json:19-24,57-60`） | 不清场他实例共享桥（`start_dev.py:4490,4502-4505`） | TS `resolveBridgeActualBase()` / Python `discover_bridge()` 读 sidecar |
| `vite` 5173 / `cdp` 9333 | 无 +N 自愈；靠 offset 避开 | start_dev（仅应清自有） | 探针按 runtime_ports |
| SI 深隔离 | `base+20000` 全偏移（核/桥/XDG/账本/anchors 全 per-instance）：`port_spectrum.json:6-10`；`STARTUP.md:240,253`；E59 档 `:158` | 各实例自有 | 各实例自有 |

> "随 offset / 不随 offset"：浅隔离 offset 只作用于 per-instance（vite/cdp/api）与数据落点；共享桥钉 base（`start_dev.py:2510-2517`）；full/SI 桥走 base+offset（`:2537-2541`）。

---

## 二、是否已区分「外部进程 / 本实例 / 他实例」占用？

**分化明显：有的层已做得非常成熟，有的层完全没做。**

### 2.1 已区分（成熟先例）

- **Kernel（D15）**：显式 owner 分类 `OWNER_OURS / OWNER_FOREIGN_KERNEL / OWNER_NON_KERNEL / OWNER_UNDECIDABLE`（`kernel_guardian.py:185-188`）；canonical 被**非本工程进程**占用 → 回退 4096..4115（`:11-12,1980-1981`）；消费方不扫描、只读 lease（`portSpectrum.ts:438-445`）。
- **Bridge**：`shared` 模式「健康则 attach、非健康则 fail-loud，不各自起第二座桥、不杀他实例共享桥」（`port_spectrum.json:19-24`）；`resolveBridgeBaseUrl()` 非基线不回退硬编码（`portSpectrum.ts:700-729`）。
- **`--stop` / D6**：无 state 时核对「投影 pid == 端口 owner」，不一致 `stop_refused`（`STARTUP.md:141-144`）。
- **清洁纪律**：AGENTS §4.15 明确「清场/受控重载只许按自己启动的 PID 树或其端口 owner 定位；禁止按进程名全局匹配终止」（`AGENTS.md:465`）；STARTUP §三重写为「PID/offset 域精确清理」（`STARTUP.md:302-328`）。

### 2.2 未区分（本次失败的直接位置）

- `port_listening()` 是**纯 socket 连接探测，无 owner**：`start_dev.py:951-963`
- `port_owner()`（netstat）存在但在失败判定路径**未被调用**：`start_dev.py:966-982`
- 预检把 `api/api+1` 与 `vite/cdp` 一起放进 `owned_ports`，任一 LISTENING 即 fail：`start_dev.py:4489-4494,4521-4534`
- `cleanup()/kill_port_tree()` 按端口 owner 直接 `taskkill /PID <owner> /T /F`，**无归属核验**：`start_dev.py:985-990,1006-1016`（`--force/--replace` 时可误杀外部 Cherry）
- `evaluate_state_health` 的 api 健康 = `any(port_listening(api, api+1))` **无 owner 校验**（外部 23333 会制造「假健康」）：`start_dev.py:3047,3055`
- `_verify_child_port_owners` 已做 owner∈child 树校验（`:3172-3197`），但只认 `api/api+1`，未纳入 `runtime_ports` 的 `+N` 实际口（>+1 时会误判未就绪）。

### 2.3 本次为何仍 fail：结论

**是「实现没接上既有设计」，不是「设计缺口」。**
- 既有设计（2026-08-07 / E34 / STARTUP）明确：`api` 被外部占用时由 Cherry **自动 +1..+20 顺延**，实际口以 `runtime_ports`/日志为准（见 §三）。
- 但 2026-11-20/21 为「防误杀同端口现有 dev」引入「默认不清场 + 端口被占且无本实例健康状态即显式失败」（`STARTUP.md:111-121`），该预检**没有引入 owner 归属**，于是把「外部 Cherry 占 23333」误判为「本实例冲突」。
- 更糟：该判定排在核 + 桥拉起之后（`start_dev.py:4506-4534`），失败半径外溢（核 23336/桥 8770 已起）。f43 spec 已把此列为 J2（fail-fast 前置）缺陷。

---

## 三、早期是否已有「外部占用」的既定结论（逐条引用）

1. **2026-08-07 端口鲁棒性（最早、最直接）**：`20260807_Cherry_API服务器端口鲁棒性.md:11-13` 记录「正式版占 23333，dev 点启用 → `EADDRINUSE`」；`:19-22` 方案 =「从配置端口开始，遇 `EADDRINUSE` 自动 +1 重试（上限 +20）」；`:30-34` 行为表「配置端口被其他进程占用 → 自动顺延到相邻可用端口启动，Agents 页面可用」。
2. **E34（多开鲁棒性、端口内外视角）**：`20260930_模块0_E34端口分叉与多开鲁棒性.md:49`「端口选择无 TOCTOU…直接 `server.listen`，冲突即 EADDRINUSE」；`:75`「`wait_port(23334)` → 等待『23333 或 23334 任一 LISTENING』」；`:130` GREEN 矩阵「G2 B 落 23334（pid≠A）」；`:55`「同 userData 双开被 Electron 禁止；多开真实形态 = 独立 userData 的两实例」。
3. **E59 / E60 / E61（端口谱、多开浅隔离、深隔离）**：`20261002_模块0_端口谱集中化与可偏移E59.md:158`「`EUREKA_SELF_ITERATION=1`（+20000 → 核 24096 / 桥 28770 / CDP 29333 / Vite 25173 / API 43333，避正常实例）」；`:159`「编排收窄：按本实例端口清场」；`port_spectrum.json:14-24` 共享/独占边界。
4. **STARTUP（运行期口径）**：`STARTUP.md:9-10`「API Server 端口动态：默认 23333，被占自动顺延 +1」；`:384`「被占自动顺延 +1（上限 +20，顺延仅同步本实例运行时，不写穿持久配置）」；`:240` 端口谱/多开/SI 总述；`:253` SI「端口整偏移 +20000、独占核/桥」；`:302-307` 清场只按本实例 PID 树/端口 owner、禁按名、共享面须协同。
5. **Kernel D15（身份分类 + 回退先例）**：`port_spectrum.json:41`「4096 被非核进程占用时由 kernel_guardian 在 4096..4115 升序取首个空闲口回退」；`kernel_guardian.py:185-188` owner 四态；`:1980-1981` `canonical_occupied_by_non_kernel` → 回退。
6. **bridge「不杀外部」**：`port_spectrum.json:20`「被占非健康桥则 fail-loud（不各自起第二座桥、不杀他实例共享桥）」；`:23` shared 生命周期 `attach_if_healthy_else_spawn_first`。
7. **AGENTS §4.15**：`AGENTS.md:441` offset 端口谱与「核/桥全机共享，不随 offset」；`:465` 清场只按自身 PID 树/端口 owner，禁按名；`:436-437` 真阻塞口径与门禁禁令。
8. **运行期既有事实（最近同类场景已被接受）**：`current-note.md:304`「offset-0 GUI 恢复（vite 5173 / cdp 9333 / api **23334**；23333 被人类真实 Cherry Studio 占用未动）；核 23336 / 桥 8770」——这正是「外部 Cherry 占 23333、本实例落 23334」的活证据。
9. **多开登记表先例**：`test_reports/instances/OFFSET_REGISTRY.md:62`（及多行）「人类 Cherry 23333(owner …) 未触」；`:5` 基线行「vite 5173 / cdp 9333 / api 23334」——历史操作已把「外部 Cherry 23333」当常态背景，用 +1/offset 共存。

> 说明：第 8/9 条是**运行期事实**，不是新方案；它们证明「外部 23333 + 本实例 23334 + 不杀外部」在本仓是**已发生、已被接受**的形态。

---

## 四、多实例 / 深隔离 / 核端口：既有方案与覆盖度

| 场景 | 既有方案 | 覆盖度 |
|---|---|---|
| **浅隔离多开（offset N）** | `vite 5173+N / cdp 9333+N / api 23333+N`（`AGENTS.md:441`；`STARTUP.md:247`）；共享核/桥 attach；`runtime_ports_<tag>.json` 为事实面（`OFFSET_REGISTRY.md:3`） | **覆盖**；但需人工选 offset 避开保留段/已用槽；`start_dev` 对所选 offset 的**外部占用**仍会 fatal（`vite/cdp` 无自愈；`api` 本可 +N 但被预检挡） |
| **深隔离（self-iteration）** | +20000 全偏移（核 24096 / 桥 28770 / cdp 29333 / vite 25173 / api 43333）+ 四 XDG + 账本 + anchors per-instance（`port_spectrum.json:6-10`；`STARTUP.md:240,253`；E59 `:158`） | **覆盖**；独占核/桥，避开正常实例；`ensureSelfIterationEnv` 兜住 packaged 路径（`portSpectrum.ts:542-597`） |
| **opencode 核 4096** | canonical + lease 唯一权威 + guardian 4096..4115 回退 + 消费方只读 lease（`port_spectrum.json:40-56`；`kernel_guardian.py:11-12`） | **覆盖**（最成熟）；**外部占用 → 回退而非 fatal**，且不杀外进程 |
| **prokaryon 新核 23336（默认）** | 已健康且身份匹配 → 复用；占用但 `/healthz` 非 200 或身份不符 → **fail-loud（不劫持/不复用/不盲杀）**（`start_dev.py:2232-2279`；`STARTUP.md:177-180`） | **覆盖「不杀」，但外部占用时是 fail 而非回退**；属共享核，当前设计不提供第二口回退（与 4096 的 guardian 不同） |
| **bridge 8770** | shared 健康 attach / 非健康 fail-loud；SI/full 独占 base+offset；sidecar 唯一权威 | **覆盖**；外部未知进程占 8770 → fail-loud，不杀 |

---

## 五、裁决输入：本仓是否已有现成方案可直接落地？

### 5.1 结论

**有。** 针对「外部 Cherry 占 23333 + 绝不杀外部 + 人类双击要能启动」：
- 「绝不自愈」的部分（vite/cdp/kernel/bridge）已有明确 owner 纪律；
- 「可自愈」的部分（`api`）已有成熟实现（Cherry `server.ts` +20 顺延 + `runtime_ports` 实际口）；
- 唯一断点是 `start_dev` 预检没接上 `api` 的既有自愈能力。

因此**不需要新造端口方案**；所需改动是「让编排层停止把 API 外部占用当 fatal，并补 owner 归属闸门」。

### 5.2 应采纳的文件 / 函数

- `cherry-studio-v1.9/src/main/apiServer/server.ts:42-60`（既有 +N 顺延，**不改**，作为落地依据）
- `cherry-studio-v1.9/src/main/apiServer/server.ts:108-116`（`runtime_ports.ports.api` 实口落盘，**不改**）
- `start_dev.py:1055-1079` `wait_api_ready`（已支持从 runtime_ports 读实际口，**复用**）
- `start_dev.py:4521-4534`（移除 api fatal，**改**）
- `start_dev.py:985-1016` `kill_port_tree/cleanup`（加 owner 归属核验，**改**）
- `start_dev.py:3172-3197` `_verify_child_port_owners`（候选补 `runtime_ports` 的 +N 实口，**改**）
- `start_dev.py:3047,3055` `evaluate_state_health`（api 健康加 owner/actual 口径，**改**，可与 R1 一并）

### 5.3 最小改动（按「先能用」排序）

1. **（必修，1 处）** `start_dev.py:4489-4534`：把 `api/api+1` 从 **fatal 的 `owned_ports`** 中移除（保留诊断日志；仅 SELF 陈旧才纳入清场候选）。效果 = 外部 23333 不再阻断，交 Cherry 顺延到 23334，`wait_api_ready` 读 runtime_ports 实口。
2. **（必修，安全红线）** `start_dev.py:985-990,1006-1016`：`kill_port_tree` 前先 `port_owner(port)`，**仅当 owner ∈ 本实例已核验 PID 集**（state.pid / child pid / 本次自起 kernel/bridge pid）才 `taskkill`；否则 `WARN "external owner, refuse to kill"`。这是「绝不杀外部 Cherry」的硬保证（否则 `--force` 会杀 pid 22768）。
3. **（建议，且属 f43 J2）** 把 `vite/cdp` 的占用判定**前移到任意 spawn 之前**（`start_dev.py:4262-4265` 之后），失败信息带 owner PID/名 + 建议（换 offset / 关闭外部）。api 不在其中（非 fatal）。
4. **（建议）** `_verify_child_port_owners` 与 `evaluate_state_health` 统一为「`runtime_ports.ports.api` 实口 + owner∈child 树」单点口径（`start_dev.py:3047,3055,3172-3197`），消除「外部 23333 制造假健康」与「+N>1 误判未就绪」。
5. **（不改）** 核 23336 / 桥 8770 / SI：既有「复用/attach 或 fail-loud，不杀」语义保持。

### 5.4 仍需人类裁决的部分（真实分叉，不硬造）

- **V3（spec 已立的正式分叉）**：`api` 外部占用策略 = (a) 安全自动顺延 / (b) fail-fast 提示换 offset。人类需求「双击要能启动 + 绝不杀外部」在语义上已经选定 **(a)**，但 spec `spec.md:54` / `topology.md:258,268` / `note.md:82` 仍把它标为待裁决；建议主线程把「需求已隐式选 (a)」呈人类**确认**，不必再开放。
- **真正的第二分叉（非本次事件）**：若要求「任意外部占用都必须能启动」，`vite/cdp` 无 +N 自愈、`prokaryon 23336` 外部非核占用即 fail-loud。既有方案是 **fail-fast + 建议换 offset**，**没有自动换 offset 能力**。是否要做 `--auto-offset`（自动扫一个全空闲 offset 并换 tag）是真正的设计分叉；当前事件（外部只占 23333）不需要它，不应顺手制造。
- **不建议**把 `kernel 4096` 的回退模式硬套到 `api` 之外的 `vite/cdp`：既有设计明确 vite/cdp 无自愈、外部占用应 fail-fast（见 `AGENTS.md:436` 真阻塞口径；f43 spec `:79-80`）。

---

## 六、证据索引（files:lines）

- 端口谱/偏移/共享边界：`port_spectrum.json:4-10,14-24,33-60`
- TS 解析：`portSpectrum.ts:90-117,202-214,386-401,438-445,469-484,542-597,700-729`
- Python 解析：`test_reports/lib/runtime_ports.py:99-131,140-170`
- Cherry 顺延：`server.ts:25,42-60,108-116`；`config.ts:17,177`
- start_dev 失败点与相关函数：`start_dev.py:951-1016,1055-1079,2232-2279,2505-2555,3047-3055,3172-3197,4489-4534`
- Kernel 身份分类/回退：`kernel_guardian.py:11-12,185-188,1980-1981`；`guardian_config.py:37-38`
- 早期结论：`20260807_Cherry_API服务器端口鲁棒性.md:11-13,19-22,30-34`；`20260930_模块0_E34端口分叉与多开鲁棒性.md:49,53,55,75,130`；`20261002_模块0_端口谱集中化与可偏移E59.md:158-159`
- 运行口径：`STARTUP.md:9-10,111-121,123-128,240-254,302-328,384`
- 多开纪律：`AGENTS.md:436-441,465`
- 运行期活证据：`current-note.md:304`；`test_reports/instances/OFFSET_REGISTRY.md:5,62`

---

## 七、给主线程的 3 行摘要

1. 既有方案已自然形成：api 外占不 fatal（Cherry +1..+20 + runtime_ports 实口）；kernel 有 owner 分类 + 4096..4115 回退；bridge 健康 attach / 非健康 fail-loud 不杀。
2. 本次失败 = `start_dev.py:4521-4534` 预检把「外部 23333」当本实例冲突（实现未接上既有设计）+ 检查晚于核/桥；`--force` 还会按端口 owner 误杀外部（`start_dev.py:985-990`）。
3. 当前事件可直接落地，最小改动 = 移除 api fatal + cleanup 加 owner 归属闸门；仅需人类对 V3(a) 做形式确认；`vite/cdp` 自动换 offset 才是真正未覆盖分叉，当前事件不需要。
