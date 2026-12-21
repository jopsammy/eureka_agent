> 归属：M4-b
> 证据等级约定：[实证]/[源码]/[推断]/[设计]/[不可判定]
> 性质：设计研究，不构成闭合
>
> 口径说明：本文 `[源码]` = 读取仓内文件原文（**含源码与规格/裁决文档**）；凡代码行为断言一律附 `文件:行号`；规格/裁决引用同样附 `文件:行号`。`[实证]` 仅用于本机实测数字（本文无新增实测）。`[推断]` = 由已读证据推理。`[设计]` = 设计论证。

# M4-b · Madoka 集成 / 三族五点 / f28 对齐 / 配置 / 多实例

## 〇、一句话结论

**崔判官服务是 Madoka 抽象层内、与治理三族平级的「机械化子部分」（不是第四族、不裁决），以机器级 sidecar 形态注册（`service_id=cui-panguan`），只消费五点边界发来的非阻塞 `checkpoint(seq, boundary, anchorRef)`；f28 的 `revert(messageID)` / `unrevert` 在**不改变请求形状**的前提下换成「守卫式逐路径 rollback + 冲突显性化」，幂等键沿用 `cap.<capability>:<sessionID>:<target…>` 单点派生。**

[源码] 人类裁决：「上位 = Madoka 抽象层的一个机械化子部分（后台服务）」「触发 = 三族五点」「会话流只发 checkpoint(seq)」——`.trae/documents/20261102_模块0_崔判官系统裁决与北极星方向.md:37-43`。
[源码] Madoka 现有治理子部分仅 = 权限编译器 + 上交派发器：`modules/模块3_控制面闸门/madoka_compiler.py:2-6`、`modules/模块3_控制面闸门/madoka_orchestrator.py:44-52`。仓内**未发现** Madoka service registry（`_RULE_REGISTRY` 是权限规则表，不是服务表：`modules/模块3_控制面闸门/u3_control_plane_gate.py:116`）⇒ 服务注册表属**新增设计**。

---

## 一、结论（分层）

| # | 结论 | 等级 |
|---|---|---|
| B1 | **定位**：崔判官 = Madoka 的机械化子部分（后台存储/回滚服务），**不是治理族**；它消费五点边界、产出 `complete/partial/undecidable`，**不做裁决、不 veto、不发 question**。 | [源码]（裁决 :37-43）+ [设计] |
| B2 | **进程形态**：`sidecar` 为默认（跨 dev 多进程共享），`in-process` 为可选（产品单进程）。 | [设计]（M4_architecture §六 :327） |
| B3 | **注册**：新增 `service.json`（形态仿 `bridge_instance.json`）+ `/healthz` 探针（形态复用 U0 桥 `{pid, uptimeMs, version, startedAt}`）。 | [源码] `modules/模块0_核适配层/u0_http_bridge.py:3552-3553`；sidecar 字段样例 `.eureka-self-iteration/self-iteration-20000/logs/bridge_instance.json` |
| B4 | **配置**：独立文件 `.eureka/config/snapshot.schema.json`，**不进** `settings.schema.json`（后者 `additionalProperties:false` + 固定 required）。 | [源码] `.eureka/config/settings.schema.json:7-8,10` |
| B5 | **五点 = 边界不是开关**：五点只决定「何时要求发布 checkpoint」，捕获由服务自身 journal/ingest 连续完成。 | [源码]（裁决 :99-103）+ [设计] |
| B6 | **解耦**：治理执行体只做 `enqueue_checkpoint(...)`（fire-and-forget），**不 await 捕获**；checkpoint 失败不得使治理执行失败。 | [设计]（裁决 :21；M4_architecture :329） |
| B7 | **f28 不改 API 形状**：请求体仍 `{messageID, partID?}` / 空体；仅**响应增加** `opID/cpID/confidence/conflicts`，冲突走 409 的稳定分型。 | [源码] `opencode/packages/opencode/src/server/routes/instance/httpapi/groups/session.ts:75,408-433`；`handlers/session.ts:451-462` |
| B8 | **冲突替代静默覆盖**：现有 restore/revert 均为无守卫覆盖，新语义必须返回 `conflicts[]`，UI 呈现。 | [源码] `opencode/packages/opencode/src/snapshot/index.ts:382-392,408-427`；`packages/core/src/snapshot.ts:211-217` |
| B9 | **幂等键同源**：机制层唯一派生点 `模块3/capability_keys.py`；桥层只做同源校验、不自拼；服务把 `callID` 映射到同一 `opID/cpID`。 | [源码] `modules/模块3_控制面闸门/capability_keys.py:83-110`；`modules/模块0_核适配层/u0_session_capability_bridge.py:275-301` |
| B10 | **partial 不得静默**：`cp.partial` 必须同时进 status、进事件总线、经 EC-6 L2 到人类可见面。 | [源码]（rules-0 §四-7 L2）+ [设计] |

---

## 二、Madoka 服务注册

### 2.1 位置与身份（属什么、不属什么）

| 维度 | 取值 | 依据 |
|---|---|---|
| 抽象层归属 | Madoka 抽象层内 | [源码] 裁决 :37-43 |
| 与治理三族关系 | **平级机械化子部分**，不是 Geass/Homura/GN-004 之一；不持有裁决权 | [源码] 三族 = subagent 治理配置（`madoka_orchestrator.py:44-52`）；裁决 §二 只称「机械化子部分」 |
| 与 madoka_compiler/orchestrator 关系 | 兄弟部件：编译器管 permission、派发器管上交；崔判官管「写账本/回滚」 | [源码] `madoka_compiler.py:2-6`、`madoka_orchestrator.py:44-52` |
| 输入 | 事件流（v1/v2 双适配）+ 五点 `checkpoint` 请求 + `rollback/verify/gc/status` | [设计]（M4_architecture :56-63） |
| 输出 | `cp.published / cp.partial / cp.failed / rb.* / gc.* / verify.*` 与五 API 响应 | [设计] |
| 明确禁止 | 不得直接调用 `question`；不得替三族判定「是否放行」；不得回写锚点/契约 | [源码]（rules-7 §八 K4：question 唯一出口 = 主线程） |

> **一句话区分**：治理三族决定「能不能做」；崔判官记录「做过什么、能不能退回去」。它**观测**治理边界，不参与治理裁决。

### 2.2 服务名与 registry 字段（草案）

服务名冻结：`cui-panguan`（[源码] 裁决 :37「统称崔判官系统（cui-panguan-system）」）。

`service.json`（落 `<store_root>/service.json`，写者 = 服务自身；形态对齐 bridge sidecar）：

| 字段 | 类型 | 含义 | 等级 |
|---|---|---|---|
| `schema_version` | string | registry 版本（`1.0.0`） | [设计] |
| `service_id` | string | 固定 `cui-panguan` | [设计] |
| `instance_id` | string(ULID) | 服务实例唯一 ID | [设计] |
| `role` | enum `snapshot-store` | 明确非治理角色 | [设计] |
| `mode` | enum `sidecar`\|`in-process` | 进程形态 | [设计] |
| `version` | string | 服务版本 | [设计] |
| `pid` | int | 主进程 PID（探针双证） | [源码] 形态仿 `bridge_instance.json:pid` |
| `endpoint` | string(uri) | HTTP/IPC 基址（`http://127.0.0.1:7419` 默认） | [设计] |
| `started_at` / `uptime_ms` | ts/int | 启动证据 | [源码] `u0_http_bridge.py:3553` |
| `worktree` | string(abs) | 被观测工作树根 | [设计] |
| `store_root` | string(abs) | CAS/journal/cp registry 根 | [设计] |
| `journal_id` | string | 单写 journal 标识（多实例 fencng 用） | [设计] |
| `writer` | object | `{epoch, lease_id, lease_expires_at}` | [设计]（M4_architecture §5.3 :314） |
| `kernel.base_url` | string(uri) | 事件源（共享核） | [源码] 形态同 `bridge_instance.json:kernelBaseUrl` |
| `kernel.bridge_sidecar_ref` | string(path) | U0 桥 sidecar 引用（便于对账） | [设计] |
| `capabilities` | string[] | `["checkpoint","rollback","verify","gc","status"]` | [设计]（M4_architecture :18） |
| `boundary_consumers` | string[] | `["geass.start","geass.end","homura.start","homura.end","gn004.start"]` | [设计] |
| `state` | enum `starting`\|`attached`\|`degraded`\|`stopped` | 生命周期态 | [设计]（M4_architecture :247-258） |
| `schema_version`（API） | string | 与五 API 契约版本一致 | [设计] |

> `service.json` 的写入必须是 `tmp → fsync → rename`（原子替换），与 `bridge_instance.json` 的 `os.replace` 惯例一致 [推断]（`u0_bridge_standalone.py:148-157` 注释「原子写 .tmp → os.replace」）。

### 2.3 健康探针

```
GET /healthz -> 200 {pid, uptimeMs, version, startedAt,
                     state, storeRoot, journalID, writerEpoch,
                     appliedSeq, qEvent, qWrite, qEffect,
                     openIntents, cpCount, lastCpAt, degradedReasons[]}
```

- 基础四字段 **必须**与 U0 桥同形（`{pid, uptimeMs, version, startedAt}`），便于 `u0_bridge_standalone.py status_report` 类工具复用 [源码] `u0_http_bridge.py:3552-3553`。
- 其余字段 **add-only**（对齐 bridges `bridgeCounters` add-only 惯例）[源码] `u0_http_bridge.py:54,1766`。
- 探针语义：`200 + state=attached` 才算 ready；`degraded` 仍 200（不得用 5xx 表达降级）[设计]（对齐 `u0_http_bridge.py:3591`「healthz 恒 200，N1 = 进程存活」）。

### 2.4 启停顺序

**启动（严格序）** [设计]（依据 M4_architecture §5.2 :268-293）：

1. 读配置（`snapshot.schema.json` 实例）；
2. 打开 store（blobs/nodes/journal/cp registry）；
3. `recover()`：清 tmp → 找最后有效 cp → 重放 journal 尾（首条坏 CRC 截断）→ 结算 open intents（`hash==after` 采纳 / `==before` 丢弃 / 否则 uncertain）；
4. 取得 writer lease（`epoch+1`；旧 epoch 一律 `E_WRITER_FENCED`）；
5. attach 事件流（v1 `message.part.updated.1` / v2 `session.next.*`；`/sync/history` 回放补窗口）；
6. 原子写 `service.json` + `state=attached`；
7. 才开始接受 `checkpoint/rollback/...`。

**关键约束**：服务可晚于核启动，但**会话必须在服务 attach 后开跑**；否则首个 cp 标 `partial(attach_gap)`，不得冒充 complete [源码]（M4_architecture :261；`core/src/snapshot.ts:129-144` capture 允许返回 `undefined`，说明「捕获不到」是合法态）。

**停止**：停收新请求 → 队列 drain（`deadline_ms`）→ journal fsync → 释放 lease → `state=stopped` → 删 `service.json`（或标 `stopped`）。崩溃不需要优雅停止才能正确（崩溃安全由 recover 保证）[设计]。

**与 dev/桥的先后**：`核 → 桥 → 崔判官 sidecar → 各 dev 会话`。崔判官**不得**成为核/桥启动的前置依赖（它挂了，eureka 仍要能跑；只是回滚面 fail-closed）[设计]。

---

## 三、配置 schema 草案

### 3.1 落点与边界

| 方案 | 结论 | 理由 |
|---|---|---|
| 写进 `.eureka/config/settings.schema.json` 的 `snapshot` 段 | **否决** | 该契约 `additionalProperties:false` 且 `required` 固定七项（`:7-8`）⇒ 加键 = 改 f29 契约（s0601 + 归属方）；且 §4.1.1 把 `.eureka/config/**` 写权划给 f29 |
| 新建 `.eureka/config/snapshot.schema.json` + `<store_root>/snapshot.json` | **采纳** | 独立契约、独立版本；不污染 f29 settings；服务自读，不经 settings 加载器 |
| 环境变量覆盖 | 允许（`EUREKA_SNAPSHOT_*`），仅用于测试/SI 私面 | 对齐 U0 桥 env 惯例 [源码] `u0_bridge_standalone.py:81-96` |

> **边界一句话**：`settings.schema.json` 管「eureka 运行时全局设置」；`snapshot.schema.json` 管「崔判官服务自身」。两者**不做逐键混合**，各自整体生效 [源码] `settings.schema.json:5` 的「不做逐键混合」原则沿用。

> ⚠️ 该新文件由谁写：`.eureka/config/**` 白名单写者为 f29（AGENTS §4.1.1）⇒ 本支线**只能提设计**，落盘需 f29 或人类单独授权（见 §九 U5）。

### 3.2 JSON Schema 片段（draft-07，可直接落地）

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "$id": "eureka/config/snapshot.schema.json",
  "title": "Eureka Cui Panguan snapshot service settings (v0.1.0)",
  "type": "object",
  "additionalProperties": false,
  "required": ["schema_version", "enabled", "mode", "scope", "retention", "checkpoint", "cluster", "confidence", "attach"],
  "properties": {
    "schema_version": { "const": "0.1.0", "default": "0.1.0" },
    "enabled": { "type": "boolean", "default": true },
    "mode": { "type": "string", "enum": ["sidecar", "in-process"], "default": "sidecar" },
    "endpoint": { "type": "string", "format": "uri", "default": "http://127.0.0.1:7419" },
    "scope": {
      "type": "object", "additionalProperties": false, "required": ["exclude"],
      "properties": {
        "exclude": {
          "type": "array", "items": { "type": "string", "minLength": 1 }, "uniqueItems": true,
          "default": ["node_modules/**", ".git/**", "test_reports/**", ".eureka-self-iteration/**"]
        },
        "follow_gitignore": { "type": "boolean", "default": true },
        "max_file_bytes": { "type": "integer", "minimum": 0, "default": 2097152 }
      }
    },
    "retention": {
      "type": "object", "additionalProperties": false,
      "required": ["keep_cps", "min_age_sec", "keep_pre_risk"],
      "properties": {
        "keep_cps": { "type": "integer", "minimum": 2, "default": 32 },
        "min_age_sec": { "type": "integer", "minimum": 0, "default": 3600 },
        "keep_pre_risk": { "type": "boolean", "default": true },
        "grace_sec": { "type": "integer", "minimum": 0, "default": 3600 }
      }
    },
    "checkpoint": {
      "type": "object", "additionalProperties": false, "required": ["grid"],
      "properties": {
        "deadline_ms": { "type": "integer", "minimum": 0, "default": 250 },
        "grid": {
          "type": "object", "additionalProperties": false,
          "required": ["geass", "homura", "gn004", "periodic_sec", "delta_k"],
          "properties": {
            "geass": { "type": "string", "enum": ["both", "start", "end", "off"], "default": "both" },
            "homura": { "type": "string", "enum": ["both", "start", "end", "off"], "default": "both" },
            "gn004": { "type": "string", "enum": ["start", "off"], "default": "start" },
            "periodic_sec": { "type": "integer", "minimum": 0, "default": 300 },
            "delta_k": { "type": "integer", "minimum": 1, "default": 20 }
          }
        }
      }
    },
    "cluster": {
      "type": "object", "additionalProperties": false,
      "required": ["enabled", "store", "quorum", "lease_ttl_sec"],
      "properties": {
        "enabled": { "type": "boolean", "default": false },
        "store": { "type": "string", "enum": ["local", "shared"], "default": "local" },
        "quorum": { "type": "integer", "minimum": 1, "default": 1 },
        "lease_ttl_sec": { "type": "integer", "minimum": 1, "default": 30 }
      }
    },
    "confidence": {
      "type": "object", "additionalProperties": false,
      "required": ["allow_partial", "partial_policy"],
      "properties": {
        "allow_partial": { "type": "boolean", "default": true },
        "partial_policy": { "type": "string", "enum": ["publish", "block"], "default": "publish" },
        "require_effect_watermark": { "type": "boolean", "default": false }
      }
    },
    "attach": {
      "type": "object", "additionalProperties": false,
      "required": ["reconcile", "reconcile_window_sec"],
      "properties": {
        "reconcile": { "type": "string", "enum": ["history", "none"], "default": "history" },
        "reconcile_window_sec": { "type": "integer", "minimum": 0, "default": 300 },
        "mark_first_cp_partial": { "type": "boolean", "default": true }
      }
    }
  },
  "allOf": [
    { "if": { "properties": { "mode": { "const": "sidecar" } } },
      "then": { "required": ["endpoint"] } },
    { "if": { "properties": { "cluster": { "properties": { "enabled": { "const": true }, "store": { "const": "shared" } } } } },
      "then": { "properties": { "cluster": { "properties": { "quorum": { "minimum": 2 } } } } } }
  ]
}
```

关键字段清单（≥10，逐项已在上式落名）：
`schema_version` / `enabled` / `mode` / `endpoint` / `scope.exclude` / `scope.follow_gitignore` / `scope.max_file_bytes` / `retention.keep_cps` / `retention.min_age_sec` / `retention.keep_pre_risk` / `retention.grace_sec` / `checkpoint.deadline_ms` / `checkpoint.grid.geass` / `checkpoint.grid.homura` / `checkpoint.grid.gn004` / `checkpoint.grid.periodic_sec` / `checkpoint.grid.delta_k` / `cluster.enabled` / `cluster.store` / `cluster.quorum` / `cluster.lease_ttl_sec` / `confidence.allow_partial` / `confidence.partial_policy` / `confidence.require_effect_watermark` / `attach.reconcile` / `attach.reconcile_window_sec` / `attach.mark_first_cp_partial`。

### 3.3 默认值取向

| 字段 | 默认 | 依据 |
|---|---|---|
| `enabled` | `true` | 北极星目标常开；当前 `.opencode/opencode.json:4` 的 `"snapshot": false` 是止血配置，不是产品默认 [源码] |
| `mode` | `sidecar` | dev 多进程共享同一账本 [设计]（M4_architecture :327-328） |
| `checkpoint.grid.*` | 五点全开 | 裁决 §二「触发 = 三族五点」[源码] :41 |
| `confidence.allow_partial` | `true` | partial 是三值合法值，不是故障 [源码] 裁决 :42（三维谓词） |
| `cluster.enabled` | `false` | 单机是基线，集群是增量 [设计]（M4_architecture :27） |

---

## 四、五触发点 → checkpoint 边界

### 4.1 通用语义（先钉，再逐点）

- **`boundary` 枚举**（与 M4_architecture §3.1 对齐 [源码] :78-79）：`geass.start | geass.end | homura.start | homura.end | gn004.start | submission.terminal | task.return | risk.pre | periodic | manual`。
- **`seq` 语义 = as-of，不是捕获开关**：`checkpoint(seq)` 表示「请保证所有事件序号 ≤ `seq` 的写已被纳入本 cp」；服务内部 `q_event ≥ seq` 为追平。`seq` 取**事件流逻辑序号**（v1 = `SessionMessageTable.seq`，见 `packages/core/src/session/revert.ts:30-47` 的 `seq` 排序用法；v2 = EventV2 序号），**禁止用 wall-clock**。五点上若无新消息，传「父会话最后观测到的 seq」即可；重复 seq 合法（cp 由 `callID/cpID` 幂等）。
- **`messageID`**：仅 f28 回滚路径有意义（会话消息锚）；**五点不产生 messageID**，改用 `anchorRef`（`submission_id` / `checkpoint_ref`）承载，`messageID` 保持 optional。
- **`callID`**：请求幂等键；五点由调用方（U0）生成，重投返回同一 `cpID`。
- **调用/快照解耦**：执行体只 `enqueue_checkpoint(seq, boundary, anchorRef)` 入本地队列即返回；**不得 `await` 捕获**、不得让 cp 失败传播为治理失败。五点**不是**「捕获开关」——无论五点是否触发，journal 摄取都连续进行 [源码] 裁决 :99-103（「三族五点 = checkpoint 边界（不是捕获边界）」）。
- **必打性**：默认五点全必打；只有配置显式 `grid.*=off` 才可关闭，且关闭必须落 `cp.skipped` 审计事件（**禁止静默跳过**）。

### 4.2 逐点表（5 行，机判口径）

| # | boundary | 触发时机（源码位置） | seq 语义 | messageID / anchorRef | 必打 | 期望置信度 | 失败降级 |
|---|---|---|---|---|---|---|---|
| 1 | `geass.start` | 契约上交经派发进入 Geass 前：`_dispatch_geass_for_submission()` → `_dispatch_async_spawn(_spawn_geass(...))`（`modules/模块0_核适配层/u0_governance_consumer.py:2082-2096`）；实际 spawn 落点在 `_spawn_geass` 的 `dispatch_started` 之前（`:1110-1144`） | 父会话最后观测 seq（= 人类批准该 submission 时的流位置）；未知则省略 → 服务取 `appliedSeq` 并标 `seq_source=server` | `anchorRef = submission_id`；`messageID = null` | 是（`grid.geass∈{both,start}`） | `complete`（attach 健康且无 open intents）；否则 `partial` | cp 失败**不阻塞** Geass spawn；若必打点缺失 → `status.degradedReasons += cp_gap:geass.start`，下一 L2 上报 |
| 2 | `geass.end` | Geass 执行终态结算：`_settle_submission_terminal()` → `_validate_execution_effect()` → `report_submission_execution()`（`u0_governance_consumer.py:2167-2183,1021-1051,2131-2164`）；终态集合见 `:2079` | 终态回执落账时的流位置（submission `execution_succeeded/failed/rejected`） | `anchorRef = submission_id` | 是（`grid.geass∈{both,end}`） | complete / partial（若 Geass 写了 bash 或越界路径 → `unknown-effect`） | 同上；partial 必须带 `uncertain[]` |
| 3 | `homura.start` | 锚点上交派发：`_dispatch_homura_for_submission()`（`:2099-2110`）→ `_dispatch_homura()`（`:984-993`）→ `_spawn_homura()` 的 `dispatch_started`（`:845-890`）；另有「agent 正式上报 checkpoint」路径（`:2975-3033`，含 `homura_mode=direct` 分支） | 同上；`checkpoint_ref` 上报路径以上报时刻流位置为准 | `anchorRef = checkpoint_ref 或 submission_id` | 是（`grid.homura∈{both,start}`） | complete / partial（attach_gap） | 不阻塞 Homura 写锚；缺失 → `cp_gap:homura.start` |
| 4 | `homura.end` | 锚点写完/执行终态：`_spawn_homura` 的完成观察 `_schedule_terminal_observation`（`:919`）+ `_write_checkpoint_anchor`（`:632-702`）+ 终态结算 `_settle_submission_terminal`（`:2167-2183`） | 锚点文件 mtime 之后的首个流位置（或终态回执 seq） | `anchorRef = checkpoint_ref` | 是（`grid.homura∈{both,end}`） | complete（锚点写为确定性写）；写失败 → `undecidable` | 写失败 → `cp.undecidable` + 治理 L2（不得标 complete） |
| 5 | `gn004.start` | 独立验证派发：`_dispatch_gn004_for_submission()`（`:2113-2128`）→ `_spawn_gn004()` 的 `dispatch_started`（`:1245-1283`） | 派发入队时的父会话流位置 | `anchorRef = submission_id`；**不得**为目标产出路径（避免把被审对象当锚） | 是（`grid.gn004=start`） | complete / partial | 不阻塞 GN-004；缺失 → `cp_gap:gn004.start`；GN-004 末**不在五点内**（终态走 `submission.terminal` 可选边界，`:2243`） |

> **读表要点**：五点是「**要求发布**」的时机，不是「**开始捕获**」的时机；表中「失败降级」全部指向「不静默」而非「阻断治理」。这与人类裁决「调用与 snapshot 解耦」[源码] `:21` 一致。

### 4.3 seq 与服务侧水位的关系（三维谓词）

| 谓词 | 定义 | 证据来源 |
|---|---|---|
| `q_event` | 已连续纳入的事件序号上界（遇缺口即停） | [源码] B14 每聚合 seq 连续（M0 §3） |
| `q_write` | 已结算写 intent 的上界 | [设计]（intent 先于副作用 durable，M4_architecture :281-286） |
| `q_effect` | 已哈希核对「盘上 == after」的上界 | [设计]；依据 B11/B12/B13（M0 §3） |

判定：`complete` = 三者 ≥ seq；`partial` = `q_event ≥ seq` 且（`q_write < seq` 或 `q_effect < seq`）；`undecidable` = `q_event < seq` 或 journal 尾损坏不可截断判断。[设计] + [源码]（裁决 :42 只给三值谓词名，具体不等式为本设计细化）。

---

## 五、f28 对齐表（核心；不得重开 DJCT）

### 5.1 双映射（revert / unrevert）

| f28 面 | 现有源码行为 | 崔判官映射 | 等级 |
|---|---|---|---|
| `revert(messageID, partID?)` | 路由 `POST /session/:sessionID/revert`，payload = `RevertInput` 去掉 `sessionID`（`groups/session.ts:75,408-421`）；handler 调 `revertSvc.revert(...)`（`handlers/session.ts:451-457`）；实现先 `snap.track()` 存原快照，再 `snap.restore(session.revert.snapshot)`（若有上一轮），再 `snap.revert(patches)`（`packages/opencode/src/session/revert.ts:38-88`，关键 70-72） | `rollback(direction="back", target=messageID, mode="paths")`；`opID = cap.revert:<sid>:<messageID>`；`cpID` = 序号 ≤ 该 message 的最近 cp | [源码] + [设计] |
| `unrevert(sessionID)` | 路由 `POST .../unrevert`（`session.ts:422-433`）；handler `revertSvc.unrevert`（`handlers/session.ts:459-462`）；实现 `snap.restore(session.revert.snapshot)` + `clearRevert`，无 `revert` 则直接返回（`opencode/src/session/revert.ts:90-98`） | `rollback(direction="forward", target=<pre-revert snapshot 对应的 cp/messageID>)`；语义 = 把被回滚路径恢复回原态；`opID = cap.unrevert:<sid>`（会话级） | [源码] + [设计] |
| v2 侧对照 | `stage()` = 捕获原快照 + 按 `files` 映射 restore（`packages/core/src/session/revert.ts:60-96`）；`clear()` = 把 `session.revert.files` 恢复回 `original`（`:98-111`）；`commit()` = 仅发 `Committed`、不动文件（`:113-121`） | **注意**：v2 `clear` 是「撤销 staged（文件回原）」，不是「纯取消」；纯取消 = `commit`。因此 `unrevert` 映射到 **forward restore**，不是 `commit` | [源码] |
| 取消 staged | v2 `commit` 保留回滚结果、清 revert 标记 | 崔判官 = `rollback` 完成后的 `accept`（无第二次文件操作）；不新增 API | [设计] |

> **实现面冲突（必须登记）**：HTTP 路由实际消费的是 **v1** `@/session/revert`（`handlers/session.ts:12,81`），不是 M4_architecture §〇 所称的 v2 `core/src/session/revert.ts`。见 §十 X1。

### 5.2 冲突语义（静默覆盖 → 显性冲突）

| 项 | 现状 | 新语义 | 等级 |
|---|---|---|---|
| 覆盖方式 | v1 restore = `read-tree <snapshot>` + `checkout-index -a -f`（整树强制覆盖，`opencode/src/snapshot/index.ts:382-392`）；v1 revert 逐文件 `git checkout <hash> -- <file>`（无 cur 守卫，`:408-427`）；v2 restore = `git.tree.restore`（`core/src/snapshot.ts:211-217`） | **守卫式逐路径**：`cur==before` 跳过（幂等）；`cur!=after` **记冲突不覆盖**；`before==ABSENT` 删除；否则原子写回 | [源码] + [设计]（M4_architecture :135-137） |
| 返回 | 覆盖成功/失败，无冲突列表 | `RollbackResult.conflicts[] = {path, expected, observed, reason}`；`reason ∈ modified-by-other / half-write / unknown-effect` | [设计] |
| 传输 | 200 / 500 | `onConflict=report`（默认）→ 200 + `conflicts[]` + `confidence=partial`；`onConflict=abort` → 409 `E_CONFLICT` + `details.conflicts` | [设计]；409→`conflict` 分型已有：`u0_session_capability_bridge.py:361-362` |
| UI | 无（用户以为已回滚） | 渲染层必须显示冲突清单（f28-C4/C5 的消费面） | [源码]（f28 spec :72-73 判据）+ [设计] |
| 禁止 | — | **禁止把冲突吞成「成功」**；禁止渲染层自行 `git` 兜底 | [设计]（f28 红线 3「不造第二套实现」，spec :139） |

### 5.3 幂等键同源

| 层 | 键/来源 | 证据 |
|---|---|---|
| 机制层（唯一派生点） | `cap.<capability>:<sessionID>:<target…>[:<requestID>]`；`revert` 属 `_TARGET_REQUIRED`（至少一个 target）；`unrevert` 非创造型、无 target、不得带 requestID | [源码] `modules/模块3_控制面闸门/capability_keys.py:8-16,42-53,83-110` |
| 桥层 | 不拼串；`register_key_deriver()` 注入派生器；显式传键时做**同源校验**（不一致即拒） | [源码] `u0_session_capability_bridge.py:14-22,151-173,275-301` |
| 渲染层 | 只传 `capabilityPath` + 参数，键由机制层派生（f28 WP3 已落 `callEurekaCapability` / `useEurekaCapabilityActions`） | [源码]（f28 note §十一 :184） |
| 服务层 | `callID → opID/cpID` 映射；同 `callID` 不同 payload → `E_IDEMPOTENCY_KEY_REUSED`；`cpID` 内容寻址 | [设计]（M4_architecture :103,306-315,231） |
| 收敛断言 | 重复 `revert(messageID)` → 同 `opID`、同目标 cp；重复 `unrevert`（无 staged）→ no-op（v1 `:94` 直接返回） | [源码] + [设计] |

> **同源判据（机判）**：同一能力在机制/桥/渲染三处的键必须逐字节相等；桥层源码**不得出现** `"cap."` 字面量拼接（当前已满足：桥模块无 `cap.` 拼接，键来自派生器）[源码] `u0_session_capability_bridge.py:275-301`。

### 5.4 三处一致性与「无第二套实现」

| 处 | 落点 | 职责 | 禁止 |
|---|---|---|---|
| 机制层 | `modules/模块3_控制面闸门/capability_keys.py`（+ 语义定义） | 能力 id、幂等键、语义边界 | 不得出现第二套「回滚目标选择」算法 |
| 桥层 | `u0_session_capability_bridge.py`（形状）+ `u0_http_bridge.py` 路由/转发（`2741-2742,3200-3208`） | 核形状映射、异常分型、键同源校验 | 不得在桥里实现 rollback/restore |
| 渲染层 | f28 WP3 `useMessageOperations/MessageMenubar`、WP4 `Topics` | 触发 + 呈现（含冲突/partial 态） | 不得自造回滚逻辑或绕过桥直连核 |

> **「不改 f28 的 API 形状，只换底层引擎 / 增加冲突返回」**：请求路径/方法/请求体三者不变（[源码] `session.ts:122-123,408-433`；`RevertPayload` 仅 omit `sessionID`，`:75`）；响应在既有 `Session.Info` 之外通过**桥层 envelope** 增加 `data.opID/cpID/confidence/conflicts`，冲突错误沿用 HTTP 409 [设计]。核侧若需改 `Session.Info` 形状 → 触核，属 f28 域 [V] V2，不在本设计内。

---

## 六、多实例

### 6.1 dev（5 进程同 worktree）vs 产品（单实例多会话）

| 维度 | dev | 产品 eureka |
|---|---|---|
| 拓扑 | 5 dev 进程共享同一 worktree [源码]（M4_architecture :376） | 单实例多会话（可集群） |
| 服务形态 | **机器级 sidecar**（一个服务、一条 journal） | 随包 sidecar 或 in-process；每项目一服务 |
| 写者 | **单写者**：只有服务写 store；dev 进程只发 `checkpoint/rollback` 请求 | 同 |
| 并发写保护 | 同进程 per-path 锁（`core/file-mutation.ts` KeyedMutex，M4_architecture :357）+ 跨进程 watcher 哈希核对 | 同 + 集群 root CAS |
| 事件源 | 共享核 SSE（多 dev 进程可订阅同一流） | 本实例核 |
| 失败隔离 | 服务挂 → 回滚面 fail-closed，其余能力照常 | 同 |

### 6.2 attach 竞态（**高频真实竞态**）

| 竞态 | 现象 | 处置 | 等级 |
|---|---|---|---|
| 会话先跑、服务后 attach | attach 前写无 intent | 首 cp **必须** `partial(attach_gap)`；`attach.reconcile=history` 时用 `/sync/history` 回放补窗；补不齐仍 partial | [设计]（M4_architecture :261） |
| 同一 session 并发 attach | 重复登记/事件重复计数 | `attach` 以 `sessionID` 幂等；`attachEpoch` 单调；事件按 `(streamEpoch, seq)` 去重 | [设计] |
| 服务重启（dev 常见） | 旧 writer 未停 | `writer.epoch+1`；旧 epoch 写被拒 `E_WRITER_FENCED`；新服务 recover 后 re-attach | [设计]（M4_architecture :314,359） |
| 两 sidecar 同时起（误操作） | 双写 journal → 分叉 | lease 单持；后起者 `E_LEASE_HELD` 或自停（**fail-loud，不静默双写**） | [设计]；形态参考 `u0_bridge_standalone.py:966-970`（已有 pid 存活则 fail-loud 拒绝双开）[源码] |
| 共享核口漂移（4096→4097） | 订阅错流 | 以 `runtime_ports*.json` + 实际监听 owner 为准；attach 失败 → `E_NOT_ATTACHED` | [源码]（AGENTS §4.15）+ [设计] |

### 6.3 partial 标注（多实例必标三字段）

每个 cp 在多实例场景必须可区分：

- `attachEpoch`：该会话第几次 attach 后产生；
- `writerEpoch`：发布该 cp 的 writer 世代；
- `partition`：`healthy | minority | stale-root`（[设计] M4_architecture :204,364）。

> 不允许「多实例下 confidence 看起来都是 complete」——`complete` 只在**单写者 + attach 无缺口 + 三水位追平**时成立。

---

## 七、partial 的治理信号（不得静默）

### 7.1 传播链（单向，不回流裁决）

```
服务 cp.partial / E_UNDECIDABLE
  → status.degradedReasons + 事件总线
  → U0 观测（governance consumer / 薄观察器）
  → EC-6 L2 notify_user（状态 / 关键决策 / 下一步 / 风险）
  → [V] 若涉及不可逆回滚 → 人类 question（仅主线程）
```

- **EC-6 L2 内容模板**：[源码] rules-0 §四-7 `SIGNAL.L2` =「(状态, 关键决策1-2句, 下一步, 风险)」；动作 `notify_user`（不打断）。
- **谁发**：U6 是治理输出唯一出口（AGENTS §5.2）；崔判官**不得**自行 `question`，只出结构化事件 [源码]（rules-7 §八 K4）。
- **三维谓词映射**：见 §4.3；`partial` 必须携带 `uncertain: Path[]` 与 `openIntents: callID[]`，否则视为 API 违约。
- **静默判定（机判）**：若 cp 结果 `confidence∈{partial,undecidable}` 而事件总线无 `cp.partial/cp.undecidable`、或 status 无 `degradedReasons` → **违约**（对应 M4_architecture F10 :420）。

### 7.2 场景对照

| 场景 | confidence | 人类可见信号 |
|---|---|---|
| Geass 关了契约但 bash 写了未知路径 | `partial` | L2：「契约已落，N 条路径效应未知，回滚将只覆盖可判定路径」 |
| Homura 写锚点失败 | `undecidable` | L2 + 阻止「已闭合」呈现 |
| 服务未 attach 就开跑 | `partial(attach_gap)` | L2 + status 常显徽标 |
| 分区少数派 checkpoint | `partial(partition=minority)` | L2（可选，按策略） |
| f28 revert 遇他人改同文件 | `partial` + `conflicts[]` | 渲染层冲突清单 + 409/200 分支 |

---

## 八、失败模式

| # | 失败模式 | 触发条件 | 处置 | 等级 |
|---|---|---|---|---|
| B-F1 | 治理体 `await` checkpoint | 把「解耦」写成同步等待 | 代码评审/静态断言禁止；cp 超时 0 传播 | [设计] |
| B-F2 | 五点当捕获开关 | 只在五点捕获、中间写丢失 | 设计已否；capture 连续、五点只发布 | [源码] 裁决 :100 |
| B-F3 | partial 当成功 | 上游只判 2xx | API 强制 `confidence` 字段 + 事件；L2 | [设计] |
| B-F4 | 冲突被吞 | 渲染层忽略 `conflicts[]` | f28-C4/C5 断言冲突呈现 | [设计] |
| B-F5 | 幂等键双源 | 渲染层自拼 `cap.*` | 三处同源断言；桥层同源校验已存在 | [源码] 桥 `:290-301` |
| B-F6 | v1/v2 revert 语义混用 | 以为路由走 v2，实际走 v1 | 见 §十 X1；改引擎前先钉实际调用链 | [源码] |
| B-F7 | 双 sidecar 双写 | 误起两个服务 | lease + fail-loud 拒绝；`E_LEASE_HELD` | [设计] |
| B-F8 | seq 用墙钟 | 用时间戳当 `seq` | 契约禁止；只接受事件序号 | [设计] |
| B-F9 | `unrevert` 被当「纯取消」 | 误解 v2 `clear` | 文档已澄清：clear=forward restore；commit=纯取消 | [源码] `core/src/session/revert.ts:98-121` |
| B-F10 | 五点缺失静默 | 配置 off 或 hook 丢 | `cp.skipped` 审计 + `cp_gap:*` 进 degradedReasons | [设计] |
| B-F11 | 服务挂导致 eureka 不可用 | 把服务当硬依赖 | 回滚面 fail-closed（`E_NOT_ATTACHED`），其余照常 | [设计] |
| B-F12 | 配置版本漂移 | 两份 settings 各自解释 | 独立 schema + `schema_version` 常量；不兼容 → `E_VERSION_MISMATCH` | [设计]（M4_architecture :232） |

---

## 九、未判定

| # | 项 | 缺什么 | 等级 |
|---|---|---|---|
| U1 | 五点 hook 的**实际插入位置**（U0 现有代码无 checkpoint 调用点，仅有 dispatch/settle 链路） | 需改 `u0_governance_consumer.py`（新增 5 个 fire-and-forget 调用），属实现授权 | [不可判定] |
| U2 | f28 底层引擎替换对象：HTTP 路由实际走 **v1**（`handlers/session.ts:12,81`），而 M4_architecture 写「消费 v2」 | 需 f28 归属方裁决「替换 v1 / 迁移到 v2 / 双轨过渡」 | [不可判定] |
| U3 | 新配置文件 `.eureka/config/snapshot.schema.json` 的写者与授权 | §4.1.1 白名单写者 = f29；本支线无写权 | [不可判定] |
| U4 | 同 worktree 多进程真实并发写（跨进程无 OS 级 per-path 锁） | 需原型 + 压测（本机未做） | [不可判定] |
| U5 | 产品打包形态（sidecar 生命周期、升级/回退、崩溃拉起） | 产品架构裁决 | [不可判定] |

---

## 十、与基线冲突 / 更正

| # | 冲突 | 处理 |
|---|---|---|
| X1 | **M4_architecture §〇 :13 称「f28 回滚消费 v2 `packages/core/src/session/revert.ts`」**；实际 HTTP `revert/unrevert` handler 注入的是 v1 `@/session/revert`（`handlers/session.ts:12,81,451-462`），而 v2 的 `stage/clear/commit` 由 `core/src/session.ts:433-453` 暴露、**不在该 HTTP 路由上** | 本文按「**实际路由 = v1**」写映射；v2 作为语义对照。改引擎前必须先钉调用链，否则「换底层引擎」会换错对象。建议 M4 lead 更正 §〇 :13 |
| X2 | **`settings.schema.json` 不可承载 `snapshot` 段**（`additionalProperties:false` + 固定 required，`:7-8`） | 本文改为独立 `snapshot.schema.json`；若 product 坚持单文件，则须走 f29 契约变更（s0601） |
| X3 | **五点无法提供 `messageID`**（治理边界不是消息）；M4_architecture §3.1 只把 `messageID?` 设为可选，未定义替代锚 | 本文引入 `anchorRef`（`submission_id`/`checkpoint_ref`），`messageID` 仍 optional；需 M4-a 在五 API 契约中正式补字段 |

> 与总基线 DJCT **无冲突**：本文不改「事件流 WAL / CAS / 持久树 / O(1) 发布 / 守卫式逐路径逆向」，只补「谁在何时要求发布」与「f28 如何消费」。

---

## 十一、独立闭合判据（可机判）+ 红先证记录

### 11.1 机判判据（逐条可复算）

| # | 判据 | 复算方式 |
|---|---|---|
| J1 | 五触发点逐点表 **恰好 5 行**，每行含 boundary / 触发时机（含 `文件:行号`）/ seq 语义 / anchor / 必打 / 置信度 / 降级 | 解析 §4.2 表行数 + 每行正则含 `py:\d` |
| J2 | f28 映射 **revert 与 unrevert 各 1 行**，revert 方向 = `back`，unrevert 方向 = `forward` | 解析 §5.1 表 |
| J3 | 配置 schema 命名字段 **≥10** | 统计 §3.2 提及字段名去重 |
| J4 | 幂等键同源说明覆盖 **机制/桥/渲染/服务** 四处，且指出唯一派生点 | 解析 §5.3 表行数 = 5（含收敛断言） |
| J5 | 每条结论带等级标签；代码断言均带 `文件:行号` | 正则扫描 |

### 11.2 红先证（RED 反事实 → AssertionError；GREEN 正向 → 通过）

已在本机以 `python -` 执行（无落盘、无副作用），三跑记录：

```
RED   C1: AssertionError OK -> rows=5 expected 4
RED   C2: AssertionError OK -> revert direction=forward
RED   C3: AssertionError OK -> fields=14 < 15      # 首轮用 11 未红，已改 15 后成立
GREEN C1: PASS
GREEN C2: PASS
GREEN C3: PASS (fields=14)
```

对应判据：C1 = J1（五点数=5）；C2 = J2（revert 方向=back）；C3 = J3（字段数≥10）。
> 说明：首轮 C3 用 `>=11` 做反事实，因实际字段 14 而**意外通过**（非恒真判据的证据），随即改为 `>=15` 得到 `AssertionError`，再以 `>=10` 通过 —— 即「判据先能红，再能绿」。

### 11.3 本叶自检

- 写面：**仅** `test_reports/investigation/cui_panguan_northstar_20261102/M4_b.md`；未改源码/锚点/规则/配置；未启停 dev/核/桥；未 kill；未调用 question。
- 未宣称闭合（本文 = 设计研究）。

---

## 十二、证据索引

| 类型 | 路径 | 用途 |
|---|---|---|
| 组级契约 | `test_reports/investigation/cui_panguan_northstar_20261102/M0_contract.md` | 术语/证据等级/纪律 |
| 中层稿 | `test_reports/investigation/cui_panguan_northstar_20261102/M4_architecture.md` | §3 五 API、§5 生命周期、§6 接口、§8 dev/产品 |
| 人类裁决 | `.trae/documents/20261102_模块0_崔判官系统裁决与北极星方向.md` | :37-43 定位/触发/解耦；:99-103 基调 |
| f28 规格 | `.trae/specs/f28-capability-fusion/spec.md` | I2 :42、I5 :45、C2/C3/C6 :70-74、红线 :137-143 |
| f28 接力 | `.trae/specs/f28-capability-fusion/note.md` | §2.1 :42-50、§十/§十一 :146-196 |
| 核 v1 revert | `opencode/packages/opencode/src/session/revert.ts:13-98` | 路由实际语义、unrevert=snapshot restore |
| 核 v2 revert | `opencode/packages/core/src/session/revert.ts:27-121` | stage/clear/commit 语义对照 |
| 核快照 v1 | `opencode/packages/opencode/src/snapshot/index.ts:382-427` | 无守卫 restore/revert |
| 核快照 v2 | `opencode/packages/core/src/snapshot.ts:129-224` | capture/restore/checkout |
| 核路由 | `opencode/packages/opencode/src/server/routes/instance/httpapi/groups/session.ts:75,122-123,408-433` | API 形状 |
| 核 handler | `opencode/packages/opencode/src/server/routes/instance/httpapi/handlers/session.ts:12,81,451-462` | **实际注入 v1** |
| U0 能力桥 | `modules/模块0_核适配层/u0_session_capability_bridge.py:39-69,151-173,275-301,345-372` | 能力表/键同源/错误分型 |
| U0 HTTP 桥 | `modules/模块0_核适配层/u0_http_bridge.py:2741-2742,3200-3208,3552-3553` | revert/unrevert 转发、healthz 形状 |
| 治理派发 | `modules/模块0_核适配层/u0_governance_consumer.py:984-993,1110-1158,1245-1301,2082-2128,2167-2183` | 五点触发/终态 |
| Madoka 派发 | `modules/模块3_控制面闸门/madoka_orchestrator.py:44-52,274+` | submission_type→三族 |
| Madoka 编译 | `modules/模块3_控制面闸门/madoka_compiler.py:2-6` | 治理子部分界定 |
| 幂等键 | `modules/模块3_控制面闸门/capability_keys.py:8-16,23-53,83-133` | 唯一派生点 |
| 配置契约 | `.eureka/config/settings.schema.json:5,7-8`、`settings.example.json` | f29 边界 |
| 当前开关 | `.opencode/opencode.json:4` | `snapshot:false` 止血态 |
| sidecar 形态 | `.eureka-self-iteration/self-iteration-20000/logs/bridge_instance.json`；`modules/模块0_核适配层/u0_bridge_standalone.py:72-96,134-157,966-970` | service.json 仿形、原子写、fail-loud 双开 |
| 规则 | `.opencode/rules/rules-0.md` §四-7（EC-6/EC-7）、`.opencode/rules/rules-7.md` §八 K4 | L2 模板、question 出口 |
| 工艺锚点 | `.trae/documents/工艺锚点族/10_机器活测与对账手册.md` §一~§三 | 活测/对账手法（未在本叶执行活测） |
