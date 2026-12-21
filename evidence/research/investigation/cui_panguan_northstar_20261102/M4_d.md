> 归属：M4-d
> 证据等级约定：[实证]/[源码]/[推断]/[设计]/[不可判定]
> 性质：设计研究，不构成闭合

# M4-d · dev vs 产品双路线 / 施工顺序 / 每步可机判验收判据

> 起点 = `M4_architecture.md` §八/§九；接口以 `M4_a.md` 五 API 与 24 错误码为准；Madoka/f28/多实例以 `M4_b.md` 为准（**含其关键更正「实际 HTTP 路由走 v1」**）；存储/保留以 `M2_storage.md` §3 接口草案为准。
> 本文只写本文件。源码只读；不启停 dev/核/桥；不 kill；不调用 question；不宣称闭合。

---

## 〇、结论

**一句话：dev 与产品不是「同一系统的两档功能」，而是「同一套 DJCT 语义的两种部署约束」——dev = 一个机器级 sidecar + 单 journal + 5 个共享 worktree 的进程 + v1 事件 + watcher 默认关闭 + `snapshot:false` 止血态；产品 = 随包 sidecar 或 in-process + git seed bootstrap + v2 事件 + 单实例多会话（可集群）。施工按 S1→S8 依赖序推进，每步以「具体阈值 + 崩溃注入 + 红先证 + 双通道」收口；「治理五点接入」「集群共享 CAS」「分布式 GC」「红队回归」分别落在 S2 / S4 / S5 / S6。**

关键数字（全部带来源与等级，不混级）：

| # | 数字 | 含义 | 等级/来源 |
|---|---|---|---|
| K1 | 6.39 / 18.56 / 21.63 / 37.86 / 253.74 ms | 70k checkpoint Δ=0/1/3/10/100 | [实证] M0 B1（`REPORT.md` §9.2 :613） |
| K2 | ≤2.8 ms | 2k vs 70k（Δ≤10）差 ⇒ 不随 F | [实证] M0 B2 |
| K3 | 3.58 ms | 单文件 restore 200KB | [实证] M0 B4 |
| K4 | 0.064（N=50）/ 0.016（N=200） | 磁盘放大（100 版×200KB，Δ=3） | [实证] M0 B5 |
| K5 | 191.4 s / 1,855,505 节点 / 313 MB | cold build 全树 70k（Python） | [实证] M0 B6 |
| K6 | 42,847 / 8,224 / 2.28 GB | dev 真实 F / D / 体积 | [实证] M0 B20 |
| K7 | 13,016 / 8,542 / ~1.1–1.7k | dev scope 三档收窄 | [实证] M0 B21 |
| K8 | 1,733,026 事件中 `session.next.*` = 0 | dev 当前走 v1 事件 | [实证] C-8（`REPORT.md` §9.3 :638） |
| K9 | 5 个进程同 worktree | dev 实例拓扑 | [实证] `REPORT.md` §8.1 :564 |
| K10 | DB 16.5 GB / 单连接 | dev 事件回放成本 | [实证] `REPORT.md` §8.1 :569 |
| K11 | patch part 1,097 条，末条 2026-10-26 | `snapshot:false` 后无 durable 文件集证据 | [实证] C-9（`:639`） |
| K12 | 99.97%（3,747/3,748） | 工具写 intent durable 保真 | [实证] M0 B11 |
| K13 | 0.75–0.86 s（full-tree 70k）；0.115–0.216 s（常驻侧车增量） | git 路线 bootstrap/增量 | [实证] M0 B8/B10 |
| K14 | p50 56–60 ms / p95 61–65 ms / max 74 ms；静默窗 150 ms | watcher 延迟 | [实证] M0 B15/B17 |
| K15 | ≤10 ms / ≤40 ms / ≤300 ms | 北极星施工验收门（Δ=0 / Δ≤10 / Δ=100） | [设计] 采用 K1 实测值留 5–25% 余量；北极星 ≤5/≤20/≤100 ms 仅作目标 |

---

## 一、证据基线（只引用，不自造）

| # | 事实 | 来源 |
|---|---|---|
| E1 | v1 快照：`track/add+write-tree` 整 worktree；`restore` = `read-tree` + `checkout-index -a -f`（整树覆盖）；`revert` 逐文件 `git checkout` 无 cur 守卫 | [源码] `opencode/packages/opencode/src/snapshot/index.ts:318-347,382-406,408-524` |
| E2 | v2 快照：`capture` 为 Location-scoped git tree，`maximumUntrackedFileBytes = 2 MiB`，失败返回 `undefined`（best-effort）；`restore` 选择性 | [源码] `opencode/packages/core/src/snapshot.ts:129-144,211-217` |
| E3 | v1 开关读 `config.get().snapshot !== false`；v2 读 `Config.latest(..., "snapshots") !== false`；core schema 键为 `snapshots`；v1→v2 迁移器做 `snapshots: info.snapshot` 映射 | [源码] `snapshot/index.ts:167-170`；`snapshot.ts:124-127`；`core/src/config.ts:66`；`core/src/v1/config/migrate.ts:47` |
| E4 | 当前 dev 配置仅写 `"snapshot": false` | [源码] `.opencode/opencode.json:4` |
| E5 | dev 仓无 commit，`seed()` 恒失效（v1 `seed()`；v2 `git.repo.create({seed})` 失败则 capture `undefined`） | [实证] `REPORT.md` §8.1 :561；[源码] `snapshot/index.ts:337`、`snapshot.ts:107-121,141-143` |
| E6 | f28 的 HTTP `revert/unrevert` handler 实际注入 **v1** `@/session/revert`；v2 的 `stage/clear/commit` 不在该路由上 | [源码] `handlers/session.ts:12,81,451-462`（M4-b §5.1/§十 X1） |
| E7 | watcher 仅发布 `add/change/unlink` 事件到 EventV2；worktree 订阅受 `OPENCODE_EXPERIMENTAL_FILEWATCHER` 控制；无溢出告警通道 | [源码] `core/src/filesystem/watcher.ts:86-92,109-113,128-132` |
| E8 | sqlite 单连接（semaphore permits=1）+ WAL | [源码] `core/src/database/sqlite.node.ts:116,159` |
| E9 | 跨进程无 OS 级 per-path 锁；`FileMutation` 的 `KeyedMutex` 是进程内 | [源码] `core/src/file-mutation.ts:78-83,144-157`（M4-a §10.2 U2） |
| E10 | dev 可并行仅限于只读/独立 cwd/独立 offset/SI；共享核 4096、桥 8770 不得单方重启 | [源码] `AGENTS.md` §4.15；`STARTUP.md` §二「协调窗口」 |
| E11 | 产品 F 量级 10²–10⁵（视用户仓） | [推断] `REPORT.md` §8.1 :562（无产品实测样本） |
| E12 | 两档交付表述（MVP / North Star）存在于基线 | [源码] `.trae/documents/20261102_模块0_调研总基线_快照与回滚.md:411-419` |

---

## 二、dev 部署形态（本工程）

### 2.1 拓扑：5 进程同 worktree + 1 个机器级 sidecar

```
cherry 主进程/渲染层 ─┐
API server ───────────┤  同一 worktree（D:\eureka_agent）
其它 dev 进程（实测 5）├─► 都只发 checkpoint/rollback/verify/gc/status
U0 桥（8770）─────────┤
治理三族 subagent ────┘
                         │
                         ▼
              ┌────────────────────────────┐
              │ 崔判官 sidecar（机器级，1 个）│
              │ 1 条 journal / 1 套 CAS/tree │
              │ 1 个 writer lease            │
              └────────────────────────────┘
```

- 依据：dev 实测 5 个进程共享同一 worktree [实证] E/K9；Route B（off-kernel sidecar）正是为该形态设计 [设计]（基线 §14.8 :390-402）。
- **单写者纪律**：只有 sidecar 写 store；dev 进程只发请求，不各自写 journal。否则 5 进程 = 5 条分叉 journal。
- sidecar **不得**成为核/桥启动的前置依赖：服务挂 → 回滚面 fail-closed（`E_NOT_ATTACHED`），其余 eureka 能力照常 [设计]（M4-b §2.4）。
- 启动序：`核 → 桥 → sidecar → 各 dev 会话`；会话必须在 attach 后开跑，否则首 cp 标 `partial(attach_gap)` [设计]（M4-b §2.4/§6.2）。

### 2.2 git 与 bootstrap：无 commit ⇒ overlay 0 起步

- dev 仓 **无 commit**，`seed()` 恒失效 [实证]/[源码] E5。因此不能从 git HEAD 一次建基线。
- bootstrap = **0（overlay 起步）**：首写只能从「工具 intent / edit durable diff / 链上状态 / watcher 读盘」拼 before；拼不出即 `UNKNOWN` → 首 cp `partial` [设计]（基线 §14.10 :418）。
- 影响施工：S1 **不得**把「冷建全树」当 dev 启动路径（70k Python 191.4 s [实证] K5，且超单次 ≤5 min 纪律边缘）；dev 只允许合成仓 bench 做冷建，真实工作区走 overlay。

### 2.3 F 与 scope：42,847 → 三档收窄

| 档 | F | 用途 | 等级 |
|---|---:|---|---|
| 全工作区（含三参考仓/产物） | 42,847 | **不作为回滚目标**（参考仓是 §4.2 零改动基线） | [实证] K6/K7 |
| 排 `node_modules/dist/.git/test_reports/.eureka-self-iteration/sandbox` | ≈13,016 | 含三参考仓源码 | [实证] K7 |
| 再排 `opencode/`、`cherry-studio-v1.9/`、`vscode/`（及 `.trae/` 文档面可选） | **≈8,542** | 推荐 dev 默认上限 | [实证] K7 |
| 仅代码/治理写面（`modules/`+`public/`+`.opencode/`+`.eureka/`+`tests/`） | ≈1,100–1,700 | 最省；失去文档/证据回滚 | [实证] K7 |

- dev 验收口径统一：**所有 bench 同时报「全量 42,847」与「scope 8,542」两列**；性能门只按全量 70k 合成仓判（可比），scope 档只报成本不判门 [设计]。
- `scope.exclude` 必须含 `node_modules/**`、`.git/**`、`test_reports/**`、`.eureka-self-iteration/**`（M4-b §3.2 默认值）。

### 2.4 事件通道：v1 为主，必须双适配

- 当前运行核 **走 v1**：1,733,026 条 durable 事件里 `session.next.*` = 0 [实证] K8；工具 input 在 `part`/`message.part.updated.1`（running 态）[实证] C-8。
- 因此 S1 的 Adapter **v1 为必测主路**，v2 为兼容路（仅 109 条历史样本 [实证] C-8）[设计]。
- `snapshot:false` 自 2026-10-26 起无新 patch part（1,097 条，末条 2026-10-26）[实证] K11 ⇒ **dev 无「改了哪些文件」的 durable 文件集**，S1 只能靠 intent + watcher 脏集 + 读盘核对，不得依赖历史 patch part。

### 2.5 watcher：flag 默认关闭，只作触发器

- worktree 订阅需 `OPENCODE_EXPERIMENTAL_FILEWATCHER` [源码] E7；dev **默认关闭** [实证] `REPORT.md` §8.1 :570。
- 即使开启：延迟 p50 56–60 ms、p95 61–65 ms、max 74 ms，静默窗 150 ms [实证] K14/B17；>2.2k 事件/s 未测且**无溢出告警** [实证] B16 + [不可判定] U-4。
- 纪律：watcher **只产脏集提示，不作正确性依据**；`checkpoint` 必须自行 `hash(disk)` 核对，不得直接采信 `dirtyHint` [设计]（M4-a §2.1）。

### 2.6 服务形态：机器级 sidecar

- 1 个 sidecar 跨 5 进程；`store_root` 放机器级目录（建议 `%LOCALAPPDATA%/eureka/cui-panguan/<worktreeHash>/`），**不放** worktree 内（否则被自身 scope/回滚面污染）。
- 探针：`GET /healthz`（形态同 U0 桥 `{pid, uptimeMs, version, startedAt}` + `state/appliedSeq/qEvent/...`）[源码] M4-b §2.3。
- 注册：`service.json` 原子写 + `service_id=cui-panguan`；**新增**服务注册表（`madoka` 现无服务表，`_RULE_REGISTRY` 是权限规则表）[源码] M4-b §〇。

### 2.7 配置与过渡态：`snapshot:false` + 双 key 分叉

| 事实 | 值 | 等级 |
|---|---|---|
| 当前配置 | `.opencode/opencode.json:4` = `"snapshot": false` | [源码] E4 |
| v1 消费点 | `config.get().snapshot !== false` | [源码] E3 |
| v2 消费点 | `Config.latest(..., "snapshots") !== false` | [源码] E3 |
| 迁移映射 | v1 `snapshot` → v2 `snapshots` | [源码] E3 |

- **结论**：`snapshot:false` 只保证 v1 路关闭；v2 路是否仍捕获**不可判定**（取决于运行期实际加载哪条路径与迁移器是否生效）[不可判定]。
- 施工要求：S1 第一步就把开关**单点化**为 `snapshot.enabled`（服务自读 `snapshot.schema.json`），并保留「v1 旧键兼容读」一个过渡版本；禁止两 key 长期并存 [设计]。
- `.opencode/opencode.json` 是**共享配置**（覆盖本 worktree 全部支线）——任何改动必须走跨支线协同窗口，不得热改后不回滚 [源码] AGENTS §4.15 + 基线 §九 :237。

---

## 三、产品部署形态（eureka 产品）

### 3.1 拓扑：单实例多会话，集群可选

- 基线 = **单实例**：一个 eureka 实例（一个用户项目）内多会话并发；崔判官服务每项目一个（`per-project sidecar`）或进程内嵌 [设计]。
- 集群 = **增量部署形态**（非默认）：共享 CAS + GC 租约/多数派 + 多写者 fencing（S4/S5）[设计]（M4_architecture §七）。
- 与 dev 的关键差别：产品**不是** 5 个进程同 worktree；因此 dev 的「跨进程 watcher 兜底」不能作为产品正确性依赖 [推断]。

### 3.2 git seed：bootstrap O(F) 一次

- 产品仓通常**有 HEAD/index** [推断] ⇒ 可从 git tree/index 一次 seed 出 baseline root，之后只走增量 [设计]（基线 §14.9 :408）。
- 成本上界：full-tree git 70k = 0.75–0.86 s [实证] K13；若走 self-built CAS cold build 则 70k = 191.4 s [实证] K5 ⇒ **产品禁止用 cold build 作首启路径**，只允许 git seed 或惰性 overlay [设计]。
- 若用户仓无 commit（新目录）：退化为 dev 形态（overlay 0 + 首 cp `partial`），并显式提示 [设计]。

### 3.3 F 范围：用户仓 10²–10⁵（推断）+ `.gitignore`

- 产品 F 由用户仓决定，量级 10²–10⁵ [推断] E11；scope 默认排除构建产物/依赖（`node_modules/**`、`dist/**`、`.git/**`）[设计]。
- `max_file_bytes` 默认 2 MiB（与 v2 capture 的 `maximumUntrackedFileBytes` 对齐）[源码] E2 + [设计]。
- 10⁵ 量级下：manifest 常驻内存数十 MB（550k 路径量级估计）[推断]；cold build 不可行 ⇒ 依赖 git seed + O(Δ) 增量。

### 3.4 事件：可 v2，但必须双适配

- 产品可升级到 v2 `session.next.tool.*`，但**同一二进制必须同时兼容 v1**（用户可能运行旧核 / 混合版本）[设计]。
- 适配层判据：同一 `callID` 在两个 adapter 各报一次时必须幂等合并，不得重复计数 [设计]（M4-a §4.3-C）。

### 3.5 服务形态：随包 sidecar 或 in-process

| 形态 | 优点 | 代价 | 适用 |
|---|---|---|---|
| 随包 sidecar（独立进程） | 崩溃隔离；核崩溃仍能落账；升级独立 | 多一个进程生命周期/安装器/端口 | **默认推荐**（dev 已是 sidecar 形态，复用资产） |
| in-process（嵌入主进程/核） | 无额外进程；延迟低 | 与宿主同生共死；跨平台打包耦合；违反「能力与治理物理分离」倾向 | 仅当产品禁止多进程时 |

- 选型**未定**（M4-b U5）⇒ 本文施工 S8 以 sidecar 为默认路径，in-process 作为可替换实现（接口相同，五 API 不变）[设计]。

### 3.6 配置：随包默认 + 项目配置

- 默认值：`enabled=true`（北极星常开；`snapshot:false` 是止血态不是产品默认）[源码] M4-b §3.3 + E4。
- 项目配置：`<project>/.eureka/config/snapshot.json`（或产品等价位置）；与 `settings.json` **不做逐键混合**，独立 schema + `schema_version` [源码] M4-b §3.1（`settings.schema.json` `additionalProperties:false`）。
- 环境变量覆盖仅用于测试/SI 私面（`EUREKA_SNAPSHOT_*`）[设计]。

### 3.7 升级 / 打包 / 回退（三层版本）

| 层 | 版本载体 | 兼容策略 | 回退 |
|---|---|---|---|
| 协议 | `protocolVersion`（五 API 信封） | MINOR 加字段可兼容；MAJOR → `E_VERSION_MISMATCH` | 客户端降级到旧协议 |
| 存储 | store `schema_version`（journal/registry 行头） | 升级前备份 + 双读窗口（新旧二进制都能读） | 还原备份 + 旧二进制 |
| 服务 | `version`（service.json） | 独立升级（sidecar 与 eureka 主程序解耦） | 装回旧 sidecar |
- 产品回退底线：**崔判官不可用时，f28 的 revert/unrevert 必须回落到原生 v1 能力（或显式报错），不得静默失效** [设计]（M4_architecture F10 / M4-b B-F11）。
- 打包验收：sidecar 不得弹窗（`windowsHide`/`creationflags=0x08000000`）[源码] AGENTS §4.15 红线；安装/卸载必须清 `service.json` 与 lease。

### 3.8 集群（可选形态）

- 共享 CAS：`<shared>/blobs/<oid[0:2]>/<oid>`，write-once，条件 PUT [设计]。
- 分布式 GC：租约 + 多数派；少数派**禁止 GC**（宁停不误删）[设计]（M4_architecture §7.2）。
- 多写者：`epoch` fencing；旧 writer 收到 `E_WRITER_FENCED` **必须自停** [设计]。

---

## 四、dev vs 产品差异表（16 行，≥12）

| # | 维度 | dev（本工程） | 产品 eureka | 证据 | 对施工的影响 |
|---|---|---|---|---|---|
| D1 | 拓扑 | 5 进程同 worktree | 单实例多会话（可集群） | [实证] K9 / [设计] §3.1 | dev 必须机器级 sidecar + 单 journal；产品可每项目一服务 |
| D2 | git 历史 | 无 commit，`seed()` 恒失效 | 真实仓，有 HEAD/index | [实证]/[源码] E5 | dev bootstrap=0 overlay；产品 O(F) 一次 git seed |
| D3 | F | 42,847（scope 13,016/8,542/~1.7k） | 10²–10⁵（用户仓） | [实证] K6/K7 / [推断] E11 | dev bench 双列报数；产品必须防 10⁵ 冷建 |
| D4 | bootstrap | 0（overlay；首写可能 UNKNOWN→partial） | O(F) 一次（git seed） | [设计] §2.2/§3.2 | S1 不得以冷建为 dev 启动路径 |
| D5 | 事件通道 | v1 为主（`message.part.updated.1`；`session.next.*`=0） | 可 v2，但须双适配 | [实证] K8 | Adapter 以 v1 为必测主路；v2 兼容测 |
| D6 | 服务形态 | 机器级 sidecar 跨 5 进程 | 随包 sidecar 或 in-process（每项目） | [设计] §2.6/§3.5 | 接口不变，生命周期/打包不同（S8） |
| D7 | 配置开关 | `.opencode/opencode.json` 现 `snapshot:false`；v1/v2 双 key | 随包默认 `enabled=true` + 项目配置 | [源码] E3/E4 | S1 先单点化开关，禁双 key 长存 |
| D8 | 回滚消费者 | f28 未接线完成；HTTP 路由实际走 **v1** | f28 在建，同样走 v1 | [源码] E6 | S2 以 v1 为替换对象，不得按 v2 写映射 |
| D9 | watcher | flag 默认 **false**；无溢出告警 | 可随包开启 | [源码] E7 / [实证] K14 | watcher 只作触发器；dev 必须可无 watcher 跑 |
| D10 | DB | 16.5 GB / 单连接 | 小 | [实证] K10 / [源码] E8 | dev attach/回放需有界窗口；产品可全量 |
| D11 | 多实例 | 天然 5 进程同 worktree | 单实例（集群为增量） | [实证] K9 / [设计] §3.8 | S4 的多实例演练在 dev 是「同 worktree 多写者」，产品是「集群」 |
| D12 | 失败恢复 | 服务挂 → 回滚 fail-closed；dev 进程频繁重启 | 随包守护/升级重启；核崩溃仍可落账 | [设计] M4-b §2.4 / §3.7 | 恢复验收须含 epoch 递增与 recover 报告 |
| D13 | 升级/回退 | 无打包，手工进程 | 三层版本（协议/存储/服务） | [设计] §3.7 | S8 专测 |
| D14 | 资源纪律 | 共享核 4096/桥 8770，禁止单方重启 | 单机单实例，无跨支线共享 | [源码] AGENTS §4.15 / E10 | dev 测试必须 offset/SI 或纯合成仓 |
| D15 | 路径/安全边界 | 多支线共用 worktree，写面受 §4.1/§4.2.1 约束 | 用户项目根；路径逃逸必须拒 | [源码] AGENTS §4.1 / [设计] M4-a §3.2 | rollback/verify 必须 `E_PATH_ESCAPE` |
| D16 | 保留/GC | 手工触发，无运营窗口 | 周期 GC + 租约/多数派（集群） | [设计] §3.8 / M2 §3.4 | S3 本地 GC → S5 分布式 GC |

> **差异表的用法**：S1–S3 以 dev 列为主验收；S4–S5 必须同时给「dev 模拟」与「产品集群形态」两套判据；S8 只按产品列验收。

---

## 五、可搬 / 不可搬结论表

### 5.1 可搬（6 条）

| # | 结论 | 为什么可搬 | 证据 |
|---|---|---|---|
| M1 | O(Δ) 复杂度模型（checkpoint 不随 F 增长） | 2k vs 70k 差 ≤2.8 ms；Δ 主导 | [实证] K2/B2 |
| M2 | 三 watermark（`q_event/q_write/q_effect`）+ 三值置信度 | 与部署形态无关，只依赖事件/写语义 | [设计] 基线 §14.3；M4-b §4.3 |
| M3 | 守卫式逐路径回滚（`cur==before` 跳过 / `cur!=after` 冲突） | 与 git 历史、进程数无关 | [设计] 基线 §14.5；M4-a §2.2 |
| M4 | CAS + 持久树 + O(1) 发布（root 为唯一提交点） | 存储形态自持，不依赖宿主 git | [实证] K1/K4；[设计] I1/I2 |
| M5 | edit durable diff 可逆推（p50 987 B、3,000/3,000 非空） | 事件语义跨形态一致（v1/v2 都有 input 或 diff） | [实证] M0 B12 |
| M6 | 「git full-tree 不可作每断面」的否定结论 | dev 与产品都不该每断面 full-tree | [实证] K13（0.75–0.86 s vs ≤40 ms 目标） |

### 5.2 不可搬（6 条）

| # | 结论 | 为什么不可搬 | 证据 |
|---|---|---|---|
| N1 | dev 绝对毫秒数（28.9 ms/文件、DB 16.5 GB） | 受本机 AV/NTFS/DB 体量影响；换机/换仓剧变 | [实证] M0 B22/K10；基线 U-12 |
| N2 | dev 的 F=42,847 与 191.4 s cold build | 产品 F 量级与仓结构不同 | [实证] K5/K6；[推断] E11 |
| N3 | 「产品默认关快照」 | 与 f28 在建回滚方向冲突 | [源码] 基线 §八 :229；M4_architecture X1 |
| N4 | 「5 点频率 = 7–18.5 次/天」 | 该数字来自 dev 污染库 + 开发期直派 | [实证] 基线 §八 :221；U-6 |
| N5 | 「无 git 前提」（overlay 0 起步） | 产品通常有 HEAD，可 seed；反之会把产品降级为 dev 最差路径 | [实证] E5 / [设计] §3.2 |
| N6 | 「5 进程同 worktree 的 watcher 兜底」 | 产品单实例，跨进程兜底不构成产品正确性 | [推断] §3.1 + [源码] E7 |

---

## 六、施工顺序总表（8 步）

> **不是 MVP 降级**：北极星目标一次确定；S1–S8 是依赖排序，每步都必须可机判、可回退、留证。禁止把 `partial` 简化实现包装成「MVP 档」。

| 步 | 内容 | 前置 | 可机判验收（摘要） | 回退点 |
|---|---|---|---|---|
| **S1** | 单实例 sidecar 核心：journal/CAS/tree + 五 API + 开关单点化 + v1/v2 Adapter | — | 契约测试全绿；70k Δ≤10 ≤40 ms、Δ=100 ≤300 ms、Δ=0 ≤10 ms；6 类崩溃注入 recover 后 `missing=0`；rollback 冲突不覆盖（红先证） | 关 `snapshot.enabled=false`，回退到 `snapshot:false` 止血态 |
| **S2** | 接入治理五点 + f28 revert/unrevert 对齐（**v1 引擎为替换对象**） | S1 | 单次 submission 恰好 5 个 boundary 且 5 条 `cp.published`；cp 失败不阻塞治理（执行成功）；revert 幂等同 `opID`；冲突 200+`conflicts[]` 或 409；`unrevert` = forward | 停止发 checkpoint 调用点；f28 回落原生 v1 |
| **S3** | 稀疏保留（N=7/30/90）+ 本地 GC（mark/sweep/retention） | S1 | N 轮 GC 后所有保留 cp 可达（`missing=[]` 不变量）；`dry_run` 预测集 == 实扫集；SA ≤0.10（N=50）/≤0.03（N=200）；安全点不被稀释 | 关 GC 调度，只保留手工 `dry_run` |
| **S4** | 集群共享 CAS + 多实例（同 worktree 单 journal / writer fencing） | S1,S3 | 同内容两实例只存 1 份（oid 唯一）；第二 writer 得 `E_LEASE_HELD`/`E_WRITER_FENCED`；5 写者模拟 journal CRC 全绿、无重复 cp；并发同路径 → 冲突不覆盖 | 回退 local store（`cluster.enabled=false`）；保留单实例 |
| **S5** | 分布式 GC + 分区语义 | S4 | 少数派 GC 返回 `E_QUORUM_UNAVAILABLE` 且删除数=0；quorum GC 后可达集不变；mid-sweep 崩溃同代恢复幂等；`stale-root` 可见、`E_STALE_ROOT` 不盲回滚 | 关 cluster GC，回退本地 GC |
| **S6** | 红队回归（R1 全场景） | S1–S5 | 投机投毒/预测错误/半写/并发/恶意 bash 全 fail-safe；无「静默 complete」；每案 RED+GREEN 留档 | 冻结发布；回退到 S5 末版本 |
| **S7** | 周期校验 + 冷压缩/纠删码 + 550k 外推 | S3,S6 | 全量 verify 期间 checkpoint p95 不劣化 >10%；压缩后 restore 哈希一致；EC 缺 m 片可重建；550k 只标 `[不可判定]` 并附显式假设 | 关压缩/EC（raw 模式），保留周期校验 |
| **S8** | 产品打包 + 升级/回退演练 | S2,S6,S7 | 随包 sidecar 启停 + `/healthz` 200 + `service.json` 原子；升级双读窗口 + 备份还原；崔判官停机后 f28 回落原生可用；协议 MAJOR 拒绝 | 卸载新 sidecar，回退旧二进制 + 恢复备份 |

**四项必含能力映射**：

| 能力 | 落步 | 机判锚点 |
|---|---|---|
| 接入治理五点 | **S2** | 5 个 boundary 各 1 条 `cp.published`；`cp_gap:*` 不出现 |
| 集群共享 CAS | **S4** | oid 去重断言 + 单 journal + fencing |
| 分布式 GC | **S5** | quorum/少数派判据 + 可达集不变量 |
| 红队回归 | **S6** | fail-safe 断言矩阵 + 无静默 complete |

---

## 七、每步详细设计

> 通用约定：每步的验收脚本统一入口 `python test_reports/cui_panguan/_lib/run_accept.py --step SN --deadline-s 300 --min-free-gb 6 --json <out>`；`verdict ∈ {pass, fail, undecidable}`；`undecidable` 不得写成 pass（三值纪律）。

### S1 · 单实例 sidecar 核心

**目标与依赖**：把 M4-a 五 API + 24 错误码 + I1/I2 提交序落成可跑服务；开关单点化（`snapshot.enabled`）+ v1/v2 Adapter；无前置步。

**交付物**
- 服务进程 `cui-panguan`（sidecar）+ `service.json` + `/healthz`。
- store：`blobs/<oid[0:2]>/<oid>`、`journal.jsonl`（len+crc32）、`nodes`、`checkpoints`、`ROOT`、`audit.log`。
- 五 API（HTTP/IPC）：`checkpoint` / `rollback` / `verify` / `gc` / `status`（M4-a §2）。
- Adapter：v1 `message.part.updated.1`（主）+ v2 `session.next.tool.*`（兼容）。
- 配置：`snapshot.schema.json` 草案落地（`enabled/mode/endpoint/scope/retention/checkpoint/cluster/confidence/attach`）；旧键 `snapshot` 兼容读 1 版本。

**可机判验收（通道 A）**
1. **契约测试**：`pytest test_contract_*.py` 全绿；24 错误码每条至少 1 例（`E_INVALID_ARG` … `E_INTERNAL`）；`protocolVersion` 不兼容 → `E_VERSION_MISMATCH`。
2. **性能门（70k 合成仓）**：Δ=0 中位 ≤10 ms（实测支撑 6.39 ms）；Δ=1/3/10 ≤40 ms（实测 18.56/21.63/37.86 ms）；Δ=100 ≤300 ms（实测 253.74 ms）；2k vs 70k Δ≤10 差 ≤5 ms（实测 ≤2.8 ms）。
3. **不随 F**：instrumented FS wrapper 统计 checkpoint 调用期间 `stat/open` 次数 ≤ `C + k·Δ`（k=8，C=200），且 2k/70k 计数差 ≤2×；超标即 fail。
4. **崩溃注入**（M4-a §5.3 C1–C10，至少 6 类）：`tmp` 半写 / blob rename 后未 append / journal 半写 / `prepared` 未换 ROOT / ROOT 已换未标 committed / intent 未结算。每类 kill -9 → 重启后：`verify(store).missing == []`、`verify(store).orphans` 只增不减可达、journal 尾部按 CRC 截断、`prepared` 前滚/丢弃符合预期。
5. **回滚守卫**：冲突路径**必须不覆盖**（RED：构造 `cur != after`，反事实断言「覆盖」→ `AssertionError`；GREEN：断言返回 `conflicts[]` 且磁盘字节不变）；`cur==before` 幂等跳过；`before==ABSENT` 删除。
6. **幂等**：同 `callID` 重投 `checkpoint` → 同 `cpID`、`deduped=true`、journal 无第二条；同 `callID` 不同 payload → `E_IDEMPOTENCY_KEY_REUSED`。
7. **partial 不静默**：`confidence=partial` ⇒ 必须存在 `cp.partial` 事件且 `status.degradedReasons` 非空；否则 fail（M4_architecture F10）。

**可机判验收（通道 B / MDLT）**
- 触发路径：CDP `9333+N` 注入提示词（原生 setter + `input` + `Enter`），让 agent 执行 2 次 `write` + 1 次 `edit`（真实 dev 实例；N 按 offset 领用，禁 9333 基线）。
- 机判：`/healthz.appliedSeq` 前进；`status.session.headCp` 非空；工具调用数 = 事件中 `tool.called` 数（±0）；`verify(paths=<3 文件>)` 的 `mismatches=[]`。
- 已知陷阱规避：主进程 bundle 不热加载（改 collector **必须**重启 dev）；DOM 锚点命中数须 >0 才判（器械自检）；reload 类须验 `timeOrigin` 变化；单次 ≤5 min。

**回退点**：`snapshot.enabled=false` → 回到 `snapshot:false` 止血态（v1 路关闭、五 API 不启动）；已写 store 留盘不动（可后续 recover）。

**风险**：跨进程无 OS 级锁（E9）→ 单写者纪律 + 冲突不覆盖；Windows 目录 fsync/rename 持久性未验证（U5）→ 崩溃验收只到进程级，掉电级标 `[不可判定]`。

**证据落点**：`test_reports/cui_panguan/s1_sidecar/`（`channelA/pytest.xml`、`channelA/bench_70k.json`、`channelA/crash/*.json`、`channelA/instrument_fs.json`、`channelB/mdlt.json`、`redgreen.json`）。

---

### S2 · 接入治理五点 + f28 对齐

**目标与依赖**：把「五点 = checkpoint 边界（非捕获边界）」接进治理派发链；f28 的 `revert/unrevert` 改为消费崔判官引擎（**实际替换对象 = v1**，E6），请求形状不变。前置 = S1。

**交付物**
- U0 治理消费者 5 个 fire-and-forget 调用点：`geass.start` / `geass.end` / `homura.start` / `homura.end` / `gn004.start`（带 `anchorRef=submission_id|checkpoint_ref`，不带 `messageID`）。
- f28 映射层：`revert(messageID)` → `rollback(back, target=messageID, mode=paths)`；`unrevert` → `rollback(forward, target=<pre-revert cp>)`；响应增 `opID/cpID/confidence/conflicts[]`（不改请求形状）。
- `cp.skipped`（配置 off 时）与 `cp_gap:*` 上报通道。

**可机判验收（通道 A）**
1. **五点数=5**：跑一次合成 submission（走真实派发或 harness），统计 `boundary` 去重集合 = `{geass.start, geass.end, homura.start, homura.end, gn004.start}`，且每类 `cp.published` 计数 ≥1、总数**恰好 5**（RED：期望 4 → `AssertionError`；GREEN：5）。
2. **解耦**：静态断言 `u0_governance_consumer.py` 内所有 `checkpoint(` 调用位于 `enqueue_*` 且无 `await`/同步等待（正则 + AST 检查）；注入「service down」→ submission 终态仍可达（`execution_succeeded/failed/rejected` 之一），不得因 cp 失败变 `blocked`。
3. **f28 幂等**：同 `messageID` revert 两次 → 同 `opID`、第二次 `deduped=true`、文件 mtime 不变；同 `callID` 不同 payload → `E_IDEMPOTENCY_KEY_REUSED`。
4. **冲突显性**：构造 `cur != after` → 响应 `conflicts[]` 非空且磁盘字节不变；`onConflict=abort` → 409 `E_CONFLICT`；渲染层不得吞冲突（静态检查无二次 git 兜底）。
5. **unrevert 方向**：断言 `direction="forward"`、`reverted` 路径集 = 原 revert 路径集；无 staged 时 no-op（同 v1 `:94` 行为）。
6. **partial → L2**：`cp.undecidable` / `partial` 必须产生 U6 `notify_user` 记录（EC-6 L2 四要素：状态/决策/下一步/风险）；缺失即 fail。

**可机判验收（通道 B）**
- 路径：CDP 发一条提示词触发 agent 修改 1 文件 → 治理链完成一次 submission（或直接经桥调用 f28 revert）→ 机判：`cp.published` 5 条、`opID` 与 `status.opID` 一致、UI 出现冲突/partial 徽标（DOM 锚点命中 >0）。
- 陷阱：渲染层 bundle 热加载不生效（改 UI 必须重启）；注入内容须在核侧可检索；`data-eureka-*` 锚点命中数 >0 才判。

**回退点**：移除 5 个调用点（治理链回到无 cp）；f28 路由回退到原生 v1 `revert/unrevert`（保留旧实现直到 S2 验收通过）。

**风险**：五点 hook 的实际插入位置未在现码中（M4-b U1）→ 本步必须先做「插入点勘定 + 单点封装」，否则会散落 `await`；`geass.end` 是否等于「接受」未定（M4_architecture U2）→ 若不确定，`geass.end` 只标 `periodic` 语义并留待裁决。

**证据落点**：`test_reports/cui_panguan/s2_governance/`（`five_points.jsonl`、`static_no_await.txt`、`f28_idem.json`、`conflict_case/`、`l2_notify.jsonl`、`channelB/mdlt.json`）。

---

### S3 · 稀疏保留 + 本地 GC

**目标与依赖**：实现 retention（N=7/30/90 近密远疏）+ mark/sweep + grace + 两阶段 generation。前置 = S1。

**交付物**
- `retention.plan(cps, now) -> KeepSet`（安全点永不稀释：最近/灾前 `risk.pre`/已接受）。
- `gc(scope=local, mode=mark_sweep|dry_run)`：根集 = 保留 cp roots ∪ open intents ∪ journal 尾部已 fsync 记录引用 ∪ 进行中 rollback 的 before/after ∪ 活跃租约。
- `gc.generation` 持久化 + mark digest。

**可机判验收（通道 A）**
1. **不变量（核心）**：每代 GC 后，对**所有保留 cp** 执行 `verify(checkpoint)`，断言 `missing=[]` 且 root 可达；连续 N=10 代不破。RED：在副本上手工删 1 个可达 blob，`verify` **必须**报 `missing=[oid]`（证明检测器非恒真）。
2. **dry_run 精确性**：`gc(dry_run)` 预测 swept 集 == 随后 `gc(mark_sweep)` 实扫集（集合相等，差集为空）。
3. **SA 门**：按 B5 数据集（100 版×200KB，Δ=3）实测放大：N=50 ≤0.10（实测 0.064）、N=200 ≤0.03（实测 0.016）。
4. **安全点**：`risk.pre` 与「已接受」cp 在 N=7 档下 100% 保留（计数相等）。
5. **journal 尾部保护**：存在 open intent 时执行 GC，其引用 blob 的 `skippedLeases/skippedYoung` 计数 ≥1 且对象仍存在。
6. **崩溃**：mark 已持久、sweep 中 kill -9 → 重启同代重算 digest 一致 → 续扫幂等；不一致 → `E_GC_GENERATION_STALE` 且**零删除**。

**可机判验收（通道 B）**
- 路径：真实 dev 实例连续产生 20+ cp（提示词驱动 3–5 轮写）→ 手工触发 `gc(dry_run)` + `gc` → 机判：保留 cp 的 rollback 抽测 3 个成功；磁盘占用下降；`status.store.gcGeneration` 单调 +1。
- 陷阱：`overflow:hidden` 与数据缺失区别（不得把「UI 不显示」判成「数据删除」）；GC 期间不得重启主进程 bundle。

**回退点**：`retention` 关（只保留全部 cp，不删任何对象）→ 空间涨但零风险；GC 调度器停用。

**风险**：根集遗漏 journal 尾部会造悬空引用（M4-a U4）→ 本步必须把「尾部 blob」写成显式单测；系统时间跳变影响 `minAgeSec` → 用服务单调时钟 + 落盘 ts 双证。

**证据落点**：`test_reports/cui_panguan/s3_retention_gc/`（`invariant_10gen.json`、`dryrun_diff.json`、`sa_n50_n200.json`、`crash_gc.json`、`channelB/mdlt.json`）。

---

### S4 · 集群共享 CAS + 多实例

**目标与依赖**：共享 CAS（跨实例 oid 去重）+ 单 journal 多写者 fencing + 并发同路径保护。前置 = S1、S3。

**交付物**
- 共享 store 布局 `<shared>/blobs/<oid[0:2]>/<oid>`；`tmp → fsync → rename`；条件 PUT（If-None-Match）。
- `lease.json`（`epoch/holder/expiry`）+ `E_WRITER_FENCED` / `E_LEASE_HELD` / `E_LEASE_EXPIRED`。
- 多实例注册（`service.json` 每实例一行/或 registry 目录）。
- 并发写：per-path 锁 + 版本 CAS（root `UPDATE ... WHERE version=?`）。

**可机判验收（通道 A）**
1. **去重**：两实例并发 `put` 同内容 → blob 文件数 +1（不是 +2），`has(oid)=true`，内容哈希校验通过。
2. **单 journal**：两实例同 worktree → 只有 lease holder 能 append；第二实例 `checkpoint` 返回 `E_LEASE_HELD`（未接管）或经转发成功；journal 中 `writer` 字段无交错分叉（按 epoch 单调）。
3. **fencing**：kill -9 holder → 新实例 `epoch+1` 接管；旧实例残留请求（模拟延迟）→ `E_WRITER_FENCED` 且**不落盘**。
4. **5 写者并发**：5 进程各写 100 次（合成目录，非共享核），断言：journal 每行 CRC 全通过、`jseq` 连续无洞、cp 计数 = 预期、无 `E_INTERNAL`。
5. **同路径冲突**：两写者对同文件并发 → 至少一方得到 `conflicts[]`/`E_STALE_ROOT`；**不得双写成功且内容静默丢失**（RED：断言「双成功」→ `AssertionError`）。
6. **CAS 原子性**：并发 put 同 oid 100 次 → 恰好 1 个最终文件、0 个残留 `tmp/*`。

**可机判验收（通道 B）**
- 路径：SI 私面（`--self-iteration`，自管核 24096 / 桥 28770）起 2 个实例 → 同提示词触发同一文件写 → 机判：`cp` 归属 epoch 正确、无重复 oid 计数、UI 均可见（两实例各读 status）。
- 纪律：**绝不触碰共享 4096/8770**；若只能共享面验证则标「替代覆盖，非共享面执行」（AGENTS §4.13 R-04-3）。

**回退点**：`cluster.enabled=false` + 回退 local store；保留单实例 S1 路径（数据可继续用，只需重指向）。

**风险**：Windows 网络盘/SMB 的 rename/fsync 语义未验证（U5）→ 本步只在本地共享目录验收，网络盘标 `[不可判定]`；跨进程锁仍是「条件写 + 版本 CAS」，非 OS 级互斥，需压力测试暴露窗口。

**证据落点**：`test_reports/cui_panguan/s4_shared_cas/`（`dedup.json`、`single_journal.jsonl`、`fencing.json`、`5writers.csv`、`cas_atomic.json`、`channelB/`）。

---

### S5 · 分布式 GC + 分区语义

**目标与依赖**：GC 租约 + 多数派 + 分区降级。前置 = S4。

**交付物**
- `gc(scope=cluster)`：`quorum` + `leaseID` 必填；`E_QUORUM_UNAVAILABLE` / `E_LEASE_HELD`。
- 根集联邦：所有实例保留 cp roots ∪ open intents ∪ 活跃租约 ∪ journal 尾部。
- 分区标记：`partition=healthy|minority|stale`；`stale-root` 上报。

**可机判验收（通道 A）**
1. **少数派禁止 GC**：模拟 minority（配置 quorum 不可达）→ `gc` 返回 `E_QUORUM_UNAVAILABLE`，删除计数 **=0**，磁盘对象数不变。
2. **quorum GC 安全**：2/3 实例在线执行 → 所有保留 cp 的 `verify(checkpoint).missing=[]`；可达集前后差集为空。
3. **代幂等**：sweep 中途 kill -9 → 重启同 generation：digest 一致 → 续扫、最终状态一致；digest 不一致 → `E_GC_GENERATION_STALE` + 零删除。
4. **分区可见性**：minority 发布的 cp 带 `partition=minority`；`status.cluster.partition` 如实；恢复后该 cp 可读但 `stale-root` 标记存在。
5. **不盲回滚**：`rollback(expectedRoot=<old>)` 在 root 已推进时 → `E_STALE_ROOT`，磁盘不变（RED：断言「已回滚」→ `AssertionError`）。

**可机判验收（通道 B）**
- 路径：SI 私面 2 实例 + 人工断连（停一个 sidecar，非 kill 共享面）→ 机判：GC 被拒、恢复后对账（两实例 status 的 `gcGeneration` 与对象数一致）；不触碰共享核/桥。

**回退点**：`cluster.gc.enabled=false` → 只保留本地 GC；分区时停 GC（宁可空间涨）。

**风险**：多数派判定的网络分区无法在单机真实构造 → 本步以「配置化 quorum 不可达」模拟并标 `[推断]`；真实网络分区 `[不可判定]`。

**证据落点**：`test_reports/cui_panguan/s5_dist_gc/`（`minority.json`、`quorum_gc.json`、`gen_idem.json`、`partition.json`、`stale_root.json`、`channelB/`）。

---

### S6 · 红队回归（R1 全场景）

**目标与依赖**：把 R1 的攻击面固化为可复跑回归集：投机投毒、预测错误、半写、并发、恶意 bash。前置 = S1–S5。

**交付物**
- `redteam/` 用例集（每案：攻击输入、期望 fail-safe、证据格式）。
- 「无静默 complete」不变量检查器。
- 每案 RED（故意错误期望 → `AssertionError`）+ GREEN（正向通过）记录。

**可机判验收（通道 A）**
1. **fail-safe 矩阵**：每类攻击至少 1 案，断言结果落在 `{partial, undecidable, E_CONFLICT, E_READ_ONLY, E_UNDECIDABLE}`，**不得** `complete`。
2. **无静默 complete**：全量扫描所有结果：`confidence=complete ⇒ uncertain=[] ∧ openIntents=[] ∧ mismatches=[]`；违反即 fail。
3. **恶意 bash**：构造 `bash` 写未知路径 + 删除文件 + 大文件 → `partial` + `uncertain[]` 非空；rollback 对该路径返回 `Conflict{reason:"unknown-effect"}`。
4. **投机投毒**（与 M3 协同）：伪造「预取/缓存提示」使 checkpoint 提前发布 → 发布内容必须与真实 `hash(disk)` 一致，否则 `E_BLOB_MISSING`/`partial`；投机不得改正确性。
5. **半写**：`write` 中途截断 → `hash(disk)!=after` → `partial`/`E_CONFLICT`，不得 `complete`。
6. **红先证覆盖**：新判据 100% 有 RED 记录（`assert <wrong>` 抛 `AssertionError`）。

**可机判验收（通道 B）**
- 路径：提示词诱导 agent 执行 `bash` 写非受保护路径 + 并发两会话 → 机判：`status.uncertain` 非空、回滚冲突在 UI 可见（锚点命中 >0）、无 5xx 静默吞。
- 陷阱：恶意 bash 的「成功」不能作为证据（事件流 0% 可知，M0 B19/U-5）；必须读盘哈希。

**回退点**：冻结发布（不进入 S7/S8）；回退到 S5 末构建；红队失败项登记为阻断而非「已知问题」。

**风险**：真实恶意行为不可穷举 → 本步只保证「已知攻击面 + fail-safe 不变量」，覆盖率标 `[推断]`；`E_INTERNAL` 出现即视为未分类缺口。

**证据落点**：`test_reports/cui_panguan/s6_redteam/`（`matrix.json`、`no_silent_complete.json`、`malicious_bash/`、`halfwrite/`、`redgreen/*.json`、`channelB/`）。

---

### S7 · 周期校验 + 冷压缩/纠删码 + 550k 外推

**目标与依赖**：全量 verify 后台化、压缩/EC 正确性与成本、550k 显式外推。前置 = S3、S6。

**交付物**
- `verify(scope=store, mode=async)` + 周期调度（O(F) 摊销，不占关键路径）。
- 压缩档位（raw/zstd）与 EC（k+m）开关；`codec` 落 blob 头。
- 550k 外推报告（只写假设，不写实测数字）。

**可机判验收（通道 A）**
1. **不阻塞**：全量 verify（70k）运行期间，checkpoint Δ≤10 的 p95 ≤ 基线 p95 × 1.10（基线取 S1 同机同负载）；verify 进度单调、可取消。
2. **压缩正确性**：zstd 全量回读 → `restore` 内容哈希 100% 等于原 blob；SA 相对 raw **单调下降**（不预设倍率，报实测比值）。
3. **EC 正确性**：k=10,m=4 缺 4 片 → 重建内容哈希一致；缺 5 片 → 必须显式失败（不得返回坏数据）。
4. **verify 检测力**：副本上篡改 1 字节 → `mismatches` 含该 oid（`kind="bad-node"` 或 `disk!=after`）；删 1 blob → `missing` 含该 oid。
5. **550k**：只允许「外推表 + 假设清单 + 预期 O(Δ) 平坦」；任何具体数字必须标 `[推断]/[不可判定]`，禁止写成实测。

**可机判验收（通道 B）**
- 路径：真实 dev 实例运行中触发 `verify(store)`（异步）→ 机判：`/healthz` 响应不超时（p95 ≤ 200 ms，仅状态面）、会话写不受阻；verify 完成事件 `verify.completed` 出现。
- 陷阱：不得以「UI 无感」代替「无阻塞」；用 status 轮询 + 会话工具耗时双证。

**回退点**：关压缩/EC（`codec=raw`），只保留周期校验；550k 外推不进入产品默认配置。

**风险**：压缩/EC 的 CPU 与修复带宽未在本机实测（M2 §5）→ 只以正确性 + 单调性判，不设虚假倍率；550k 未实测（U4）。

**证据落点**：`test_reports/cui_panguan/s7_verify_ec/`（`async_verify.json`、`compression_hash.json`、`sa_ratio.json`、`ec_rebuild.json`、`extrap_550k.md`、`channelB/`）。

---

### S8 · 产品打包 + 升级/回退演练

**目标与依赖**：把 sidecar 纳入产品包；三层版本兼容；f28 回落原生。前置 = S2、S6、S7。

**交付物**
- 安装器/打包产物：sidecar 二进制 + 默认配置 + 启停脚本（无窗）。
- 版本矩阵：`protocolVersion` / store `schema_version` / service `version` + 兼容表。
- 升级流程（备份 → 双读窗口 → 切换）+ 回退流程（旧二进制 + 备份还原）。
- f28 回落开关（崔判官不可用 → 原生 v1 revert/unrevert 或显式错误）。

**可机判验收（通道 A）**
1. **打包启停**：安装 → 启动 → `/healthz` 200 + `state=attached`；停止 → `state=stopped`；进程无可见窗口（`creationflags=0x08000000` / `windowsHide` 断言）。
2. **升级双读**：旧 store（schema v1）→ 新二进制可读 + 写；旧二进制回读新 store 在双读窗口内成功；窗口外 → `E_VERSION_MISMATCH`（明确拒绝，不静默）。
3. **回退**：卸载新 sidecar → 旧二进制 + 备份恢复 → 全部保留 cp `verify` 通过（`missing=[]`）。
4. **f28 回落**：kill 崔判官 → `revert/unrevert` 仍可用（原生 v1）或返回结构化错误；不得 500/静默无操作；渲染层无第二套实现（grep 断言）。
5. **协议兼容**：MINOR 加字段 → 旧客户端仍工作（契约测试）；MAJOR → `E_VERSION_MISMATCH`。
6. **卸载清理**：卸载后无残留 `service.json`/lease/tmp；store 位置与文档一致。

**可机判验收（通道 B）**
- 路径：打包产物在临时目录 + SI offset 起一次真实会话（提示词写入 2 文件）→ f28 revert → 再 kill sidecar → 重复 revert → 机判：第一次成功、第二次结构化降级、UI 状态一致；单轮 ≤5 min。
- 陷阱：打包态路径/端口与 dev 不同（不得复用 dev 绝对路径断言）；端口须从 `runtime_ports*.json` 读取，不写死。

**回退点**：不发布；回退到 S7 末构建；若仅 sidecar 出问题 → 产品保留原生快照路径（功能降级但不失效）。

**风险**：产品架构（sidecar vs in-process）未定（U3）→ S8 先按 sidecar 实现，in-process 需另立适配层；升级迁移的不可逆窗口（schema MAJOR）需人类裁决。

**证据落点**：`test_reports/cui_panguan/s8_packaging/`（`install_start_stop.json`、`upgrade_matrix.json`、`rollback_restore.json`、`f28_fallback.json`、`protocol_compat.json`、`channelB/`）。

---

## 八、双通道测试设计总则（AGENTS §4.10 / §4.13）

### 8.1 通道 A：过饱和机械化测试

| 层 | 内容 | 本设计的落点 |
|---|---|---|
| L0 静态契约 | 五 API schema、24 错误码、配置 schema、`protocolVersion` | S1 契约测试；S2/S8 兼容测试 |
| L1 进程内逻辑 | retention plan、mark/sweep 集合运算、cpID 确定性、幂等表 | S3/S1 单测 |
| L2 跨进程契约 | journal CRC/seq、`service.json`、`/healthz`、事件 JSONL | S1/S4 |
| L3 真实进程集成 | kill -9、lease 接管、5 写者、打包启停 | S1/S4/S5/S8 |
| L4 全栈黄金路径 | 提示词 → 写 → cp → revert → 恢复 | 每步通道 B |
| L5 故障注入 | C1–C10、GC 代中断、分区、半写、恶意 bash | S1/S3/S5/S6 |
| L6（不做） | 模型行为层 | 留人类活测 |

**饱和定义**（沿用 AGENTS §4.10）：每边界契约最低层钉一次 + 每用户可见流程一条黄金路径 + 每类故障一个注入用例；禁止再加码凑数。

### 8.2 通道 B：MDLT（机器活测）

| 要素 | 本设计要求 |
|---|---|
| 触发 | CDP `9333+offset`；原生 textarea setter + `input` + `Enter`；**绝不**用合成 `change` 或直接调 API 冒充 |
| 端到端 | 提示词 → agent 行为 → 事件流 → 账本/治理事件 → UI/DOM → 导出产物，逐环机判 |
| 机判 | 等值/计数/集合/波形；禁止开放描述（「看起来正常」不算） |
| 器械自检 | DOM 锚点命中 >0；注入内容核侧可检索；PID/端口 owner 与预期一致（IPv4/IPv6 全 owner 去重，不用 `-First 1`）；reload 类 `timeOrigin` 变化 |
| 陷阱 | 主进程 bundle 不热加载；DOM 文本无分隔（正则不可靠）；渲染层失焦 rAF ~1Hz；`overflow:hidden` ≠ 数据缺失 |
| 时限 | 单案 ≤5 min（硬门）；超时标 `不可判定`，不得重跑放行 |

### 8.3 红先证两跑制（每步强制）

```
RED   : 断言错误期望 → 必须 AssertionError（留 stdout + 退出码）
GREEN : 正向断言 → 必须通过
```

本文件 §十三 给出自身判据的 RED/GREEN 实测记录；各施工步的红先证记录落各自 `redgreen.json`。

### 8.4 证据文件最小格式

```
{
  "step": "S1",
  "channel": "A|B",
  "case_id": "S1-A3-C4",
  "verdict": "pass|fail|undecidable",
  "expected": <值/集合>,
  "observed": <值/集合>,
  "grade": "实证|源码|推断|设计|不可判定",
  "deadline_s": 300,
  "free_gb_at_start": 12.4,
  "artifacts": ["..."],
  "red_green": {"red": "AssertionError", "green": "pass"}
}
```

---

## 九、资源 / 时限纪律在验收脚本中的体现

| 纪律（AGENTS §4.15/§4.16） | 脚本落法 | 机判 |
|---|---|---|
| 单次测试 ≤5 min | 所有入口 `--deadline-s` 默认 300；每循环检查 `time.monotonic()` | 超时 → `verdict=undecidable` + 进程自退（非 kill 全局） |
| spawn 前 FreePhysicalMemory ≥6 GB | `_lib/guard.py` 用 ctypes `GlobalMemoryStatusEx` 读 `ullAvailPhys`，`< 6 GiB` 拒绝 spawn | 记录 `free_gb_at_start`；不足 → 直接 `undecidable`，不硬跑 |
| 并发叶 ≤2 | **由 lead 调度保证**；脚本侧只报 `leaf_slot_note` | 脚本不得自起多实例压测 >2（S4 的 5 写者 = 单进程内线程/协程模拟，非 5 个 subagent） |
| 禁无界循环 | 所有循环 `while t < deadline and i < MAX_ITER`；静态扫描 `while True` = 0 | grep 断言：`test_reports/cui_panguan/**` 无 `while True` |
| 子进程无窗 | `subprocess` 一律 `creationflags=0x08000000`；node `windowsHide=True` | 打包/bench 截图或窗口枚举计数 = 0 |
| 不 kill 他路 | 清场只按**自起 PID**；禁按进程名 | 脚本记录 PID 白名单；kill 前校验 owner |
| 共享核/桥不动 | S4/S5 只在 SI 私面或纯合成仓；共享面测试标「替代覆盖」 | 端口 owner 断言 ≠ 4096/8770 或显式记录 |

`_lib/guard.py` 外部接口（约定）：

```python
check_free_gb(min_gb=6.0) -> dict{free_gb, ok}
Deadline(seconds=300)     -> ctx 管理器（超时抛 DeadlineExceeded）
spawn(cmd, **kw)          -> subprocess.Popen（强制无窗 + 记录 PID）
emit(step, channel, case_id, verdict, **fields) -> 写证据 JSONL
```

---

## 十、失败模式

| # | 形态 | 触发 | 处置 | 影响步 |
|---|---|---|---|---|
| F1 | 5 进程并发写同路径撕裂 | dev 无 OS 级跨进程锁（E9） | 条件写 + 版本 CAS + 冲突不覆盖；无锁窗口 → partial | S1/S4 |
| F2 | watcher 关闭导致 bash 写不可见 | flag 默认 false | 读盘哈希核对；标 partial；周期 verify 兜底 | S1/S2 |
| F3 | dev 无 git seed → 首写 UNKNOWN | 无 commit | 首 cp `partial`，不冒充 complete | S1 |
| F4 | 配置双 key 分叉 | `snapshot`（v1）vs `snapshots`（v2） | S1 单点化 `snapshot.enabled`；旧键兼容读 1 版 | S1 |
| F5 | 共享配置热改波及全部支线 | `.opencode/opencode.json` 覆盖本 worktree | 改配置走协同窗口；测试不依赖持久配置 | S1–S8 |
| F6 | dev DB 16.5 GB 回放慢 | 单连接 + WAL（E8） | attach 窗口有界（`reconcile_window_sec`）；超窗 partial | S1/S2 |
| F7 | dev 频繁重启 → epoch 抖动 | 进程生命周期短 | `attachEpoch/leaseEpoch` 单调；旧请求 `E_STALE_ATTACH` | S1/S4 |
| F8 | 产品 sidecar 崩溃/升级中断 | 打包进程生命周期 | 回滚面 fail-closed；主程序继续；守护重启 | S8 |
| F9 | 产品 10⁵ 文件 cold build | 误用自建全树 | 禁止；改 git seed / 惰性 overlay | S8 |
| F10 | Windows 掉电 ROOT/目录项未持久 | 未做 power-cut | 标 `[不可判定]`；靠 verify + 备份 | S1/S5 |
| F11 | 网络盘 rename/fsync 语义不明 | 共享卷 | 只本地共享目录验收；网络盘标 `[不可判定]` | S4/S5 |
| F12 | 路径逃逸 | rollback/verify 入参 | `E_PATH_ESCAPE`；`..`/绝对路径一律拒 | S1/S2 |
| F13 | 治理把 partial 当成功 | 消费方只判 2xx | API 强制 `confidence` + 事件 + L2 | S2/S6 |
| F14 | 冲突被渲染层吞 | UI 只显示「已回滚」 | 冲突清单必须呈现；f28-C4/C5 断言 | S2/S6 |

---

## 十一、未判定（≤5）

| # | 项 | 缺什么 | 影响 |
|---|---|---|---|
| U1 | dev 5 进程真实并发写（跨进程无 OS 级 per-path 锁） | 原型 + 压测（本机未做） | S1/S4 的「冲突不覆盖」在真实并发下的窗口 |
| U2 | f28 替换对象：v1 引擎 vs 迁移 v2 vs 双轨过渡 | f28 归属方裁决 | S2 的替换面与回归范围 |
| U3 | 产品打包形态（sidecar vs in-process；守护/升级） | 产品架构裁决 | S8 的默认路径与验收口径 |
| U4 | 550k 规模 CAS/树/GC/verify 实测 | 单次 ≤5 min 纪律 + cold build 已 191 s | S7 的 550k 目标只能外推 |
| U5 | 真实掉电 / 网络盘下 ROOT rename + 目录 fsync 持久性 | power-cut 实验未做；Windows 语义未验证 | S1 崩溃点 C4/C5 与 S5 的「宁停不误删」上界 |

---

## 十二、与基线冲突（≤3）

| # | 冲突 | 处理 |
|---|---|---|
| X1 | 基线 §14.10 用「MVP / North Star 两档交付」表述；人类裁决「不做 MVP，一步到位北极星（内部可有施工顺序）」 | 本文**只给施工顺序 S1–S8**，不设 MVP 档；`partial`/过渡开关不等于降级档位（与 M4-a §10.3-C1 同口径） |
| X2 | `M4_architecture.md` §〇 称 f28 回滚消费 v2 `core/src/session/revert.ts`；实际 HTTP 路由注入 **v1**（`handlers/session.ts:12,81`） | 本文按「实际路由 = v1」写 S2 替换对象（采纳 M4-b §十 X1）；施工前先钉调用链，否则会替换错对象 |
| X3 | 当前 `.opencode/opencode.json` 仅 `"snapshot": false`（v1 键），v2 读 `snapshots`（E3） | 登记为**现存分叉**：开关单点化前，「关快照」是否覆盖 v2 路 `[不可判定]`；S1 必须先单点化再谈产品默认常开 |

---

## 十三、独立闭合判据（可机判）+ 红先证记录

### 13.1 判据

| # | 判据 | 机判方法 |
|---|---|---|
| J1 | dev/产品差异表 **≥12 行** | §四 表数据行计数（`^\| D\d+ \|`）≥12 |
| J2 | 施工步骤 **≥6**（实为 8） | `^### S[1-8] ` 计数 = 8 |
| J3 | 每步有「可机判验收 / 回退点 / 证据落点」 | 每 `### S` 块内三段各出现 ≥1 |
| J4 | 四项必含能力各映射到 ≥1 步 | `接入治理五点`→S2；`集群共享 CAS`→S4；`分布式 GC`→S5；`红队`→S6 |
| J5 | 每步含双通道 | 每步块内 `通道 A` 与 `通道 B` 各 ≥1 |
| J6 | 资源纪律落地 | 全文含 `≤5 min`、`6 GB`/`6 GiB`、`≤2`、`无界循环` |
| J7 | 数字带来源/等级 | 抽查 K 表每行含 `[实证]`/`[源码]`/`[推断]`/`[设计]`/`[不可判定]` 之一 |
| J8 | 不宣称闭合 | 全文无「已闭合/正式闭合/交付完成」断言 |

### 13.2 红先证（本文件写后实跑）

见 §13.3 的实测输出；RED = 故意把差异表阈值写成 `>=17`（反事实）→ 必须 `AssertionError`；GREEN = `>=12` → 通过。同理对步骤数、四项能力映射、每步双通道。

### 13.3 实测记录（本文件写后实跑）

执行方式：`python -c`（base64 传递源码，规避 PowerShell→python 的编码歧义；只读本文件，无落盘副作用）。

```
RED   : assert diff_rows >= 17  -> AssertionError  (OK，判据非恒真)
GREEN : all assertions passed
diff_rows = 16
steps = S1..S8 (8)
per_step = 8/8 均满足 accept>=2, rollback>=1, evid>=1, 通道A>=1, 通道B>=1
caps = {gov5:true, cas:true, dgc:true, red:true}
res = {5min:true, 6gb:true, le2:true, loop:true}
K_rows = 15 (15/15 带等级标签)
claim_lines = []  (除 J8 自身引用行外，无「已闭合/正式闭合/交付完成」断言)
```

- **器械自检**：检查对象 = 本文件路径存在且读取字节 >0；`D\d+` 行、`### S[1-8]` 块、`通道 A/B` 锚点计数均 >0（防「selector 永不匹配」型假绿）。
- 首轮曾出现一次**器械假红**：`claim` 判据把 J8 行里作为「禁止词示例」引用的四个字误判为宣称闭合；已把判据改为「排除 J8 自引用行」后重跑 —— 保留此记录以证明判据经过校正而非静默放宽。

---

## 十四、证据索引

| 类型 | 路径 | 用途 |
|---|---|---|
| 组级契约 | `test_reports/investigation/cui_panguan_northstar_20261102/M0_contract.md` | 术语/等级/纪律/事实基线 B1–B24 |
| 中层架构 | `.../M4_architecture.md` §八/§九 | dev-产品初稿、施工初稿 |
| 接口叶 | `.../M4_a.md` §2/§3/§4/§5 | 五 API、24 错误码、状态机、崩溃点 C1–C10 |
| Madoka/f28 叶 | `.../M4_b.md` §4/§5/§6/§十 | 五点、f28 映射、**实际路由 v1 更正**、配置 schema |
| 存储叶 | `.../M2_storage.md` §3/§4 | blob/tree/journal/retention/tiering/recovery 接口 |
| 算法报告 | `test_reports/investigation/snapshot_algo_20261102/REPORT.md` §8（:555-588）、§9（:592-650） | dev/product 参数、性能目标、更正 C-6~C-10 |
| 总基线 | `.trae/documents/20261102_模块0_调研总基线_快照与回滚.md` §八（:215-231）、§十（:247-260）、§14.8–14.10（:390-419） | 候选方案、更正、dev/product、两档交付（X1） |
| 单次算法方案 | `.trae/documents/20261102_模块0_快照单次算法方案.md` §七/§八（:171-195） | Route A/B、dev vs 产品 |
| v2 快照 | `opencode/packages/core/src/snapshot.ts:100-144,211-224` | capture 作用域、2 MiB 上限、selective restore |
| v1 快照 | `opencode/packages/opencode/src/snapshot/index.ts:167-170,318-347,382-406,408-524` | 开关、track、整树 restore、无守卫 revert |
| 配置键 | `opencode/packages/core/src/config.ts:66`、`core/src/v1/config/migrate.ts:47` | `snapshots` 与迁移 |
| 当前配置 | `.opencode/opencode.json:4` | `snapshot:false` 止血态 |
| f28 路由 | `opencode/packages/opencode/src/server/routes/instance/httpapi/handlers/session.ts:12,81,451-462` | 实际走 v1 |
| watcher | `opencode/packages/core/src/filesystem/watcher.ts:86-92,109-113,128-132` | 只作触发器、flag、无溢出告警 |
| sqlite | `opencode/packages/core/src/database/sqlite.node.ts:116,159` | 单连接、WAL |
| 条件写 | `opencode/packages/core/src/file-mutation.ts:32-34,78-83,144-157` | 进程内锁、条件写原语 |
| 启动/多开 | `STARTUP.md` §二（共享核/桥、offset、SI） | dev 启停与隔离事实 |
| 纪律 | `AGENTS.md` §4.10/§4.13/§4.15/§4.16；`.opencode/rules/rules-0.md` §四 | 双通道、MDLT、资源护栏、EC-6/EC-7 |
| f28 验收形态 | `.trae/specs/f28-capability-fusion/tasks.md` §三（:57-85）、`checklist.md` §二/§四 | 双通道与证据落点样板 |
