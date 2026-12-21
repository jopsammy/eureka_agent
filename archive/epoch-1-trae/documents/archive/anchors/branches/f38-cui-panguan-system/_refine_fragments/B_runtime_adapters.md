# B_runtime_adapters · append-ready fragments

> **来源**：`12_统一底座_运行时与适配器.md`（叶 B，GL-REFINE）。
> **用法**：按下方「目标文件 / 插入点」逐段追加；不覆写既有条文。所有命名逐字使用 `_contract §11.3` + 本文；不另立别名。
> **状态**：设计片段；**未闭合**；GN-004 未执行 ⇒ 独立审查当前不可判定。

---

## 片段 1 → `_contract.md` §14（append-only：统一底座命名与 FC/WP 骨架）

### §14 统一底座 + 双适配（2026-11-04 细化轮，append-only）

> **性质**：本节的追加约束；**不重开** §2 R1–R10、§4 术语、§5 既有 FC1–FC14/WP0–WP5、§12/§13。冲突时既有冻结条款优先；本节只在其内深化。

#### §14.1 规范命名（逐字，不得另立别名）

| 命名空间 | 职能 | 版本 |
|---|---|---|
| `cui.core` | journal/checkpoint/root/rollback/coverage/retention/policy/runtime | `cui.core/1.0.0` |
| `cui.ports` | Storage/Hash/Compression/Clock/Fs/EventSource/Host/Settings/Telemetry/Governance/Tree/Diff/Cas | `cui.core/1.0.0` |
| `cui.adapters.opencode` | opencode 工程仓宿主适配 | `cui.adapters.opencode/1.0.0` |
| `cui.adapters.eurekaagent` | eurekaagent 产物宿主适配 | `cui.adapters.eurekaagent/1.0.0` |
| `cui.adapters.fs` / `sqlite` / `git` / `memory` / `test` | 存储/回放/可选 git/内存/测试替身 | 随 core MINOR |
| `cui.native` | 可选 Rust 热路径 | `cui.native/1.0.0` |
| `cui.cli` / `cui.api` | 人类/LLM 入口 | 随 core MINOR |
| `cui.root` | 分层 root/tree 对象格式 | `cui.root/1.0.0` |
| `cui.signals` | 五类宿主信号 | `cui.signals/1.0.0` |
| `cui.timeline` | action/round/session 时间线 | `cui.timeline/1.0.0` |
| `cui.control` | 跨宿主薄控制面 | `cui.control/1.0.0` |
| `cui.trackA` / `cui.djct` | **historical/absorbed**（只读兼容） | `1.0.0` |

#### §14.2 `cui.control` 六方法（逐字，无别名）

`checkpoint_ref()` / `issue_capability(req)` / `verify_capability(cap)` / `healthz()` / `get_settings()` / `put_settings(req)`。

`checkpoint_ref()` 载荷 = `{root, seq, manifest_oid, coverage}`；f28/f37 只消费 `{root, seq}` 投影。

#### §14.3 错误码分段（不变）

`CUI-E-1xx` 输入/路径；`CUI-E-2xx` 存储/CAS/tree/OID；`CUI-E-3xx` journal/恢复；`CUI-E-4xx` 权限/安全；`CUI-E-5xx` 预算/资源；`CUI-E-9xx` 未判定/不可判定。编号/名称/返回/可重试/动作唯一权威 = `06 §1.4`；不新增第二套。

#### §14.4 FC/WP 骨架（新增，不替代既有）

| FC | 内容 | WP |
|---|---|---|
| **FC19** | root/storage：分层 root 格式、双键 CAS、统一 registry、WAL/ROOT 恢复、Storage/Cas/Tree 端口 | **WP8** |
| **FC20** | core + ports：运行时状态机、13 端口签名、幂等/watermark/锁/背压/G8；core 不含宿主 | **WP7** |
| **FC21** | 双适配器：opencode/eurekaagent 事件源、scope、生命周期、设置、五时点、治理、G8、共存、零基线 | **WP9** |
| **FC22** | Python/Rust：热路径、PyO3、fallback、双后端逐字节、fuzz、跨平台 CI、打包 | **WP10** |
| **FC23** | IDE：`cui.timeline/1.0.0` + `DiffPort` + Monaco 保留 + `sessionBaseline` 回退 | **WP11** |
| **FC24** | 开源：协议/semver、可选依赖、安全默认、可观测、文档、集群独立、`GovernancePort` | **WP12** |
| **FC25** | 验证/红队：故障注入、静态断言、双通道、红先证、器械自检 | **WP13** |
| **FC26** | 迁移：旧 WP1/WP2/WP3 全文件 KEEP/REFACTOR/RETIRE、旧测试绿、证据有效性、冲突 | **WP12** |

#### §14.5 旧 FC 吸收（不删除，只追加状态）

| 旧 FC | 状态 | 新承载 |
|---|---|---|
| FC5 | **已被新 FC 吸收** | FC20 + FC21 |
| FC6 | **已被新 FC 吸收** | FC21 |
| FC7 | **已被新 FC 吸收** | FC19 |
| FC8 | **已被新 FC 吸收** | FC19 + FC20 |
| FC9 | **已被新 FC 吸收** | FC19 |
| FC10 | **已被新 FC 吸收** | FC20 + FC21 |

> 旧 FC1–FC4、FC11–FC18 原语义保留；旧 FC 文本不得删除。

---

## 片段 2 → `06_工程规格.md` §U（append-only：统一底座运行时/端口/双适配）

### §U 统一底座运行时、端口与双适配（2026-11-04）

> **来源**：细化轮叶 B `12_统一底座_运行时与适配器.md`。本节只给可施工摘要；详细签名/迁移表见该文件。与 §1/§A/§B 冲突时：术语/命名以 `_contract §4/§11.3` 为准，机制以本节为准。

#### §U.1 运行时分解与生命周期

```
machine → cui-sidecar（每机 1）
  ├─ Supervisor / ControlServer（cui.control 六方法）
  └─ WorkspaceRuntime × N
      ├─ Ingestor（EventSourcePort → 队列 8192）
      ├─ JournalWriter（5ms/64KiB group commit）
      ├─ CheckpointPublisher（dirty → Tree/Cas → registry → ROOT 32B）
      ├─ RollbackExecutor（capability → 逐路径守卫 → verify → 审计）
      ├─ RetentionScheduler（single-flight GC）
      └─ HealthReporter（healthz）
```

状态机：`init → attaching → ready → draining → stopped`；`attaching/ready` 失败 → `degraded`；连续 3 次健康通过 → `attaching/ready`。`ready` 四门：journal 尾 CRC 全过；`ROOT`/`checkpoints.jsonl` 末条可解析；事件源连接成功；workspace lock 持有。

阈值：`attach_timeout_ms=10000`；`lease_ttl_ms=30000`（每 10000ms 续租）；`group_commit_ms=5`；`group_commit_bytes=65536`；`settle_timeout_ms=30000`；`health_fail_threshold=3`；`five_tp_miss_threshold=3`；`max_frame_bytes=1048576`；队列 8192（80% = 6553）；`disk_budget_bytes=2GiB`（软 2%）；RSS 预算 256MiB、硬护栏 1GiB；`deadline_ms=300000`。

#### §U.2 端口清单（13；签名见 `12 §3`）

| 端口 | 必需 | 实现者 |
|---|---|---|
| `StoragePort` | 是 | `adapters/fs`、`adapters/sqlite`、`adapters/memory`、`adapters/test` |
| `HashPort` | 是 | `core/oid`、`native` |
| `CompressionPort` | 是 | `adapters/fs`（zstd 可选）、`adapters/test` |
| `ClockPort` | 是 | `core/clock`、`adapters/test` |
| `FsPort` | 是 | `adapters/fs`、`adapters/test` |
| `EventSourcePort` | 是 | `adapters/opencode`、`adapters/eurekaagent`、`adapters/test` |
| `HostPort` | 是 | `adapters/opencode`、`adapters/eurekaagent`、`adapters/test` |
| `SettingsPort` | 是（eurekaagent）/可选（opencode） | `adapters/eurekaagent`、`adapters/opencode` |
| `TelemetryPort` | 否 | `adapters/test`、产品 no-op |
| `GovernancePort` | 否 | `adapters/eurekaagent`；opencode 默认 `NullGovernancePort` |
| `TreePort` | 是 | `core/root` + `native` |
| `DiffPort` | 否 | `core/timeline` + `native`；IDE |
| `CasPort` | 是 | `adapters/fs`、`adapters/memory`、`adapters/git`（只读）、`adapters/test` |

纪律：core 不 import adapters；适配器不互相 import；可选端口缺省 = 安全空实现（Telemetry 丢弃、Governance 允许但留审计、Diff `CUI-E-901`）。

#### §U.3 双适配器差异（判据级）

| 维度 | 共享 core | opencode | eurekaagent |
|---|---|---|---|
| 事件源 | `cui.signals/1.0.0` | SSE `/api/event` + sqlite `part` 回放 | U1 事件日志 + 核事件流 |
| OOB | `in_band/out_of_band/unknown` | 直连核注入无渲染映射 = `out_of_band` | 核外直写 = `out_of_band` |
| scope | `FsPort` + `ScopePolicy` | 工程仓；排除 `node_modules/`、`opencode/`、`cherry-studio-v1.9/`、`vscode/`、构建产物 | 产品 workspace；构建/缓存排除；保护面同左 |
| 生命周期 | 同状态机 | off-kernel sidecar；手动/看护；不 kill 宿主 | 随客户端/工作区自启；后台 |
| 设置/UI | `SettingsPort` | 配置/CLI | 设置页三档 1h/4h/1d + 手动 + 钳位 `[0.25h,168h]` + 只写 θ + I-G7 |
| 治理 | `GovernancePort` | 只读事件流；无内置治理 | U6 EC-6/EC-7；capability；人类 [V] |
| 部署 | sidecar | 开发机 offset | app-data；多 workspace |
| 五时点 | `HostPort` | `session.agent` Geass/Homura/GN-004 | U1 事件/agent 字段 |
| G8 | 停 rollback；五时点仍运行 | `down/degraded`；不重启核 | 停 revert；U6 通知 |
| 冲突 | expected post-image | 多分支/OOB → `conflict/partial` | 人类 vs agent → capability + U6 |

#### §U.4 Python/Rust 边界

- 热路径：HAMT/Merkle、批量哈希、tree diff、CAS 批量写/去重、550k 外部归并。
- 形态：`pip install cui` = 纯 Python；`cui[native]` = Rust wheel；`cui[git]`/`cui[zstd]` 可选；`CUI_NATIVE=auto|off|require`。
- 强制：fallback 必须存在；`root/OID/proof` 逐字节相等；hypothesis ≥1000 例 + fuzz + Windows/Linux/macOS CI。
- 可靠：Rust `#![forbid(unsafe_code)]`（FFI 薄层例外）；确定性序列化/哈希版本化；`Cargo.lock`/`requirements.lock`/SBOM。

#### §U.5 开源解耦

- 协议/semver：`cui.core`/`cui.root`/`cui.signals`/`cui.timeline`/`cui.control`/两个适配器各自 1.x；删方法/改语义 = MAJOR；新增可选 = MINOR；未知版本 `CUI-E-108`。
- 安全默认：不执行 hooks/filters；路径校验；capability 单次；审计；不默认联网；不默认删除；不默认提权。
- 可观测：JSONL 日志、metrics、healthz、trace_id；不记录内容/绝对路径。
- 集群 = 独立可选适配器；core 不内置 GN-004/人类 [V]，经 `GovernancePort` 注入。
- 反模式：monolith/全局状态/隐藏配置/domain 直接 IO/硬编码 Windows 路径/同步阻塞/无界内存/把 git 当核心必需。

#### §U.6 迁移入口

旧 `modules/模块14_崔判官系统/**` 的全文件 KEEP/REFACTOR/RETIRE 映射、旧测试保持绿方式、旧证据有效性、冲突 M1–M10 → `12 §7`。本节只声明：**旧模块保留 1 个 MINOR 兼容 shim；新代码不得 import 旧模块；`legacy-tests` 车道 18 个测试文件必须 100% 通过。**

---

## 片段 3 → `spec.md` §三（追加 FC19–FC26 表）与 §六（追加相邻接口）

### §三 追加：FC19–FC26（**不替代 FC1–FC18**）

| # | 闭合判据（可机判/可复算） | 承载 WP | 证据形态 |
|---|---|---|---|
| **FC19** | root/storage：`cui.root/1.0.0` 节点格式 + 双键 CAS（`content_oid`/`object_oid`，64 hex）+ 统一 registry（`checkpoints.jsonl` + `ROOT` 32B + `latest.json` 缓存）+ WAL 截断/恢复；`StoragePort`/`CasPort`/`TreePort` 契约测试全绿 | **WP8** | `evidence/cui/core/root_storage.json` + `journal_recovery.json` |
| **FC20** | core+ports：`cui.core/1.0.0` 状态机（init/attaching/ready/degraded/draining/stopped）+ 13 端口签名 + 幂等键 + `q_event≥q_write≥q_effect` + 锁/背压/G8；core 静态 import 无 adapters | **WP7** | `evidence/cui/core/ports_contract.json` + `runtime_lifecycle.json` + `import_boundary.json` |
| **FC21** | 双适配器：opencode（SSE+db 回放/OOB/工程仓 scope/五时点/`snapshot:false`/零基线/共存/G8）与 eurekaagent（U1/产品运行时/设置页三档+手动+钳位+只写 θ+I-G7/U6/G8）；差异表行齐；共享判据（§4.5）两适配器同结果 | **WP9** | `evidence/cui/adapters/opencode/*.json` + `eurekaagent/*.json` + `diff_matrix.json` |
| **FC22** | Python/Rust：热路径 6 项 + PyO3 10 函数 + fallback 同名 10 函数 + `root/OID/proof` 逐字节相等 + hypothesis ≥1000 + fuzz + 三平台 CI + `pip install cui` 纯 Python / `cui[native]` wheel | **WP10** | `evidence/cui/native/equivalence.json` + `fuzz.json` + `packaging.json` |
| **FC23** | IDE：`cui.timeline/1.0.0` 的 `diff_action/diff_round/diff_session/blame_hunk` + `DiffPort` + Monaco 保留 + 无 CUI 时 `sessionBaseline` 回退；**不写 IDE 文件** | **WP11** | `evidence/cui/ide/timeline.json` |
| **FC24** | 开源：协议/semver 表 + 可选依赖矩阵（native/git/zstd/cluster）+ 安全默认 7 条 + JSONL/metrics/healthz/trace + 文档 10 件 + 集群独立 + `GovernancePort` 注入；静态断言 SA-B-01..12 | **WP12** | `evidence/cui/opensource/*.json` |
| **FC25** | 验证/红队：故障注入 R-1..R-10 + A-1..A-6 全有 oracle；每判据红先证两跑（RED=`AssertionError`）+ 器械自检；双通道入口可跑 | **WP13** | `evidence/cui/verify/*.json` |
| **FC26** | 迁移：旧 `modules/模块14_崔判官系统/**` 全文件 KEEP/REFACTOR/RETIRE 映射齐；`legacy-tests` 18 文件 100% 绿；旧证据有效性表；冲突 M1–M10 逐条消解 | **WP12** | `evidence/cui/migration/mapping.json` + `legacy_tests.json` |

> **双向覆盖**：FC19–FC26 均挂 WP7–WP13；WP7–WP13 至少承载一条 FC。旧 FC1–FC18 原映射不变；旧 FC5–FC10 追加「已被新 FC 吸收」状态（`_refine_fragments/B_runtime_adapters.md` 片段 1 §14.5）。

### §六 追加：相邻接口（统一底座）

| 相邻单元 | 我依赖 | 我产出 | 共享面 | 边型 |
|---|---|---|---|---|
| **f28（能力融汇 UI）** | 渲染层状态选择器 | `checkpoint_ref()` 的 `{root,seq}` 投影 + 单次 capability | 只读；写权归 f28 | 弱边 |
| **f37（B7/对账）** | 锚点/证据协议 | `healthz()` 四元 + 只读 `last_seq/last_root/coverage` | `.anchors` 只读 | 接口边 |
| **模块8（IDE）** | 面板挂点 | `cui.timeline/1.0.0` + `DiffPort` | ide-panel IPC（消费方） | 弱边 |
| **U1（治理事件日志）** | 事件流只读 | eurekaagent 适配器事件映射 | 事件账本只读 | 接口边 |
| **U6（人机信号网关）** | EC-6/EC-7 | `GovernancePort` 实现（ASK/DENY） | 人机信号协议 | 接口边 |
| **共享核/桥** | 只 attach | 不重启 4096/8770；不 kill 他路 | 事件流/控制口 | 弱边/红线 |
| **开源宿主** | `cui.ports` | `GovernancePort`/`TelemetryPort` 注入点 | 协议/semver | 接口边 |

---

## 片段 4 → `checklist.md` §一（追加 FC19–FC26 证据映射）

| 判据 | 承载工作包 | 独立证据（可复算） | 复算命令 / 方式 |
|---|---|---|---|
| **FC19** | WP8 | root/CAS/registry/恢复：`root_storage.json` + `journal_recovery.json`；OID 64 hex 断言；ROOT 32B；同 seq 异 root `diverged`；截断 `valid_offset` | 跑 WP8 契约测试 + `Get-FileHash`/字节长度 + JSON 字段断言 |
| **FC20** | WP7 | 状态机六态 + 13 端口签名 + 幂等/watermark/锁/背压/G8；core import 边界 0 命中 | `evidence/cui/core/ports_contract.json` + `runtime_lifecycle.json` + `import_boundary.json` |
| **FC21** | WP9 | 双适配器差异表行齐；共享判据 §4.5 两适配器同结果；opencode OOB/零基线/共存；eurekaagent 设置/I-G7/U6 | `evidence/cui/adapters/**` + `diff_matrix.json` |
| **FC22** | WP10 | 10 函数 × (native/fallback)；`root/OID/proof` 字节相等；hypothesis ≥1000；fuzz；三平台 CI；打包矩阵 | `evidence/cui/native/*.json` + `pytest -q tests/native` + `cargo test/fuzz` |
| **FC23** | WP11 | `cui.timeline` 四方法 + Monaco 保留 + `sessionBaseline` 回退；不写 IDE 文件 | `evidence/cui/ide/timeline.json` |
| **FC24** | WP12 | 协议/semver + 可选依赖矩阵 + 安全默认 + 可观测 + 文档 + 集群独立 + GovernancePort；SA-B-01..12 | `evidence/cui/opensource/*.json` + 静态断言输出 |
| **FC25** | WP13 | R-1..R-10 + A-1..A-6 oracle；红先证两跑；器械自检；双通道 | `evidence/cui/verify/*.json` |
| **FC26** | WP12 | 全文件映射 + `legacy-tests` 18 文件绿 + 旧证据有效性 + M1–M10 | `evidence/cui/migration/*.json` |

> **双向覆盖（追加）**：WP7→FC20；WP8→FC19；WP9→FC21；WP10→FC22；WP11→FC23；WP12→FC24/FC26；WP13→FC25。旧 FC1–FC18 映射不变；旧 FC5–FC10 状态列追加「已被新 FC 吸收」。

---

## 片段 5 → `tasks.md` 追加批（T7.1–T7.13 / WP7–WP13）

### T7（WP7–WP13）：统一底座 + 双适配 + Python/Rust + 开源 + 迁移 + 验证

- [ ] **T7.1 WP7 core+ports 契约**（13 端口签名、状态机、幂等/watermark/锁/背压/G8、import 边界）　依赖 `_contract §14` + `12 §2/§3`　`[P]` P7-CORE　判据 FC20　回退：`_contract §11.3` 命名
- [ ] **T7.2 WP7 运行时骨架**（Supervisor/ControlServer/WorkspaceRuntime；`cui.control` 六方法）　依赖 T7.1　`[P]` P7-CORE　判据 FC20　回退：§2.2 状态机
- [ ] **T7.3 WP8 root/storage**（`cui.root/1.0.0`、双键 CAS、统一 registry、ROOT 32B、恢复截断）　依赖 T7.1　`[P]` P7-ROOT　判据 FC19　回退：§7.7 M3–M6
- [ ] **T7.4 WP8 存储适配器**（fs/sqlite/memory/test；WAL/fsync/原子写/GC）　依赖 T7.3　`[P]` P7-ROOT　判据 FC19　回退：`06 §1.3`
- [ ] **T7.5 WP9 opencode 适配器**（SSE+db 回放/OOB/工程仓 scope/五时点/`snapshot:false`/零基线/共存/G8）　依赖 T7.1/T7.3　`[P]` P7-ADP　判据 FC21　回退：§4.2
- [ ] **T7.6 WP9 eurekaagent 适配器**（U1/产品运行时/设置页三档+手动+钳位+只写 θ+I-G7/U6/G8）　依赖 T7.1/T7.3　`[P]` P7-ADP　判据 FC21　回退：§4.4
- [ ] **T7.7 WP10 fallback**（纯 Python 10 函数；先绿）　依赖 T7.3　`[P]` P7-NATIVE　判据 FC22　回退：无 native 也可运行
- [ ] **T7.8 WP10 native**（PyO3 10 函数 + GIL/零拷贝 + 双后端逐字节 + fuzz + CI + 打包）　依赖 T7.7　`[P]` P7-NATIVE　判据 FC22　回退：`CUI_NATIVE=off`
- [ ] **T7.9 WP11 IDE 时间线**（`cui.timeline/1.0.0` + `DiffPort` + Monaco 保留 + `sessionBaseline` 回退；不写 IDE 文件）　依赖 T7.1　`[P]` P7-IDE　判据 FC23　回退：旧 baseline 只读
- [ ] **T7.10 WP12 开源解耦**（协议/semver、可选依赖、安全默认、可观测、文档、集群独立、GovernancePort）　依赖 T7.1/T7.3　`[P]` P7-OSS　判据 FC24　回退：§6
- [ ] **T7.11 WP12 迁移**（全文件 KEEP/REFACTOR/RETIRE + 兼容 shim + `legacy-tests` 18 文件 + 证据有效性 + M1–M10）　依赖 T7.3/T7.5/T7.6　`[P]` P7-MIG　判据 FC26　回退：旧模块只读保留
- [ ] **T7.12 WP13 验证/红队**（R-1..R-10 + A-1..A-6 + 红先证 + 器械自检 + 双通道）　依赖 T7.1–T7.11　`[S]` P7-VERIFY　判据 FC25　回退：该案 `UNDECIDABLE`
- [ ] **T7.13 WP13 收口自检**（静态断言 SA-B-01..12 + 证据包 + 未判定清单；**不代 GN-004**）　依赖 T7.12　`[S]` P7-VERIFY　判据 FC19–FC26（就绪）　回退：保留未闭合项

> **P7 组可复算依据**：`P7-CORE`（core/ports，写 `cui/core/**`+`cui/ports/**`）与 `P7-ROOT`（存储/root，写 `cui/adapters/{fs,sqlite,memory}/**`）与 `P7-ADP`（两个适配器目录，两两隔离）与 `P7-NATIVE`（`cui/native/**`）与 `P7-IDE`（`cui/timeline/**`）与 `P7-OSS`/`P7-MIG`（文档/迁移）写面按目录不相交；无共享装置。`P7-VERIFY` 严格后置（消费全部产物）。**不设固定级数；资源紧张减宽/串行，不删语义层。**
>
> **台账字段**：每行追加 `subagent_type` / `actual agent id`（由拉起方从 `task` 工具结果逐字回填）/ 第二落点（`tasks.md §四` + `evidence/cui/**`）/ 失败回退点（见各行）。**禁止编造 `ses_...`。**
