> 归属：M3-a（叶；拉起方 M3 lead）
> 证据等级：见 M0_contract §1
> 性质：设计研究 / 受控合成实测，不构成闭合

# M3-a · 可移植信号 schema + 能力协商 + 缺失降级矩阵

> 上级：M3（泛化架构与跨域评估 lead）｜组级契约：`M0_contract.md`（最高约束）
> 上游语义源：`M1_risk_ontology.md` §2/§四、`M1_c.md` §二~§七（**消费，不改义**）、`M2_calibration.md` §0/§5
> 参考（不绑定）：`../cui_panguan_northstar_20261102/M4_architecture.md` §三/§五（五 API / 错误码 / 生命周期思想）
> runtime 能力上界样本（只作样本）：`../snapshot_algo_20261102/L-EVENT.md` §1–§3、`L-WATCH.md` §1–§5
> 写面：仅本目录（`M3_a.md` / `_bench/gen_a.py` / `raw/gen/m3_a.json`）。未写 `.trae/documents/`、锚点、规则、源码、`public/**`、`.opencode/`；未触碰共享核/桥；未 kill 进程；未 spawn 子进程。

---

## 一、结论（一句话 + 关键数字）

> **任意 agent runtime 的最小可移植面 = 「动作身份 + 结构化输入（可不可解析）+ 目标声明 + 结果状态 + 可选的文件变更 / 外部副作用 / 权限 / 前置镜像 / 观测覆盖 / 边界 / 安全点年龄 / 解析完整度」这 19 个字段；缺少任何一个都不得默认 0 或默认安全，而应把它所喂的危险维抬到上界（M1-c R0）。能力位必须三态（`full/partial/none`）、以 `cap_eff = min(声明, 探测)` 生效；`partial` 用凸组合 `f = α·观测 + (1−α)·上界`，在 `full/none` 两端与 M1-c 的缺失上界逐值一致（9/9 端点 ≤1e-3），中间段是唯一新增的自由度（α=0.5 为 [设计] 先验）。**

| # | 结论 | 关键数字（等级） |
|---|---|---|
| C1 | 可移植事件面只需 5 类事件、19 个动作/事件字段；不含任何领域标签或私有事件名 | `action.started/settled/failed` + 可选 `fs.changed/checkpoint.safe_point`；schema 字段 67（含嵌套）/ 顶层必填 5（`[实证-合成]`） |
| C2 | 缺失 ≠ 0 ≠ 安全：每个字段都带 `x-missing` 语义，缺失映射到危险上界或 `abstain` | 缺失语义审计 17/17 通过；`parse_completeness` 缺失取 **0**（最保守）而非 1（`[实证-合成]`） |
| C3 | 能力位三态 + min 协商：`declared=full, measured=none ⇒ none` | 5 个位在示例中降级；状态 `DEGRADED`（`[实证-合成]`） |
| C4 | 降级矩阵 8 位 × 3 态 = 24 行，给出特征退化、`conf/abstain`、保底档 | 全缺/边界未知/命令体不可见 ⇒ `ESCALATE`；`pre_image/privilege/watcher` 缺失 ⇒ 保底 `PROTECT`（`[实证-合成]`） |
| C5 | 端点与 M1-c **数值一致**（不改义） | 9/9 端点 `abs_err ≤ 1e-3`（如 `r_upper` 0.200372 vs 0.2004；`conf` 0.545455 vs 0.5455）（`[推导 + 实证-合成]`） |
| C6 | 3 个异构 runtime 的 6 条原始事件均被真实归一化，并给出判定 | coding: `SKIP / STRONG_PROTECT`；data: `ESCALATE / ESCALATE`；ops: `ESCALATE / ESCALATE`（`[实证-合成]`） |
| C7 | 适配层 `normalize` 为 O(n)，每事件操作数恒定 | `ops/event = 9.0`（n=4/8/16/32 四点一致）（`[实证-合成]`） |
| C8 | 红先证与器械自检全绿（不宣称闭合） | RED 9/9 全 `AssertionError`；GREEN 14/14；墙钟 **0.04–0.06s**（≤240s）（`[实证-合成]`） |

> **一般性纪律**：本文所有机制描述不依赖 eureka 私有阶段 / 任务域 / bash 模式；eureka 的 v1 durable 事件只作「某 runtime 的一种实现示例」出现在 §六-0 的映射注记中（`[样本]`），**不进入 schema 的枚举与必填面**。`r_lo/r_mid/r_hi/κ/τ/δ_max/α` 均为 [设计] 先验，可在线校准，不是普适常数。

---

## 二、定义与形式化

### 2.1 事件模型（5 类，最小闭合）

| 事件 | 语义 | 最小必填 | 为什么需要 |
|---|---|---|---|
| `action.started` | 动作已发起（**副作用未发生或未知**） | 身份 + `action_type` + `input` + `parse_completeness` | 让 pre-flight 有机会在副作用前取保守上界 |
| `action.settled` | 动作已结算（成功/失败/中止/超时） | 同上 + `result` | 事后审计与校准 |
| `action.failed` | 动作失败（可附带错误状态） | 同上 | 失败也可能有部分副作用，不能当"无事发生" |
| `fs.changed` | 文件系统变更批次（可选） | `fs_events[]` | 提供"实际改了哪些路径"的第二证据源 |
| `checkpoint.safe_point` | 安全点发布（可选） | `checkpoint.safe_point_id` | 提供 `safe_point_age_s`（T），仅进决策不进 `r` |

> **不要求** `action.settled` 一定伴随 `action.started`（有些 runtime 只在结算时上报）；缺失 `started` ⇒ 无法做 pre-flight，只能事后审计并 `abstain`（不得补造）。

### 2.2 可移植事件 schema（draft-07 级草案，不写入 `public/`）

> 机器可读完整副本：`raw/gen/m3_a.json → schema_full`。本节为同一份内容的可读排版。
> 自定义关键字 `x-missing` 是**规范性**的：它给每个字段的缺失语义；下游实现必须读取，不得忽略。

```jsonc
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "$id": "cui.portable.event/1.0.0",
  "title": "PortableAgentEvent",
  "type": "object",
  "additionalProperties": false,
  "required": ["schema_version", "event_id", "event_type", "ts_ms", "session_id"],
  "properties": {
    "schema_version": {"const": "1.0.0",
      "x-missing": "必填；缺失 => 拒绝该事件（E_VERSION_MISMATCH），不得猜版本"},
    "event_id": {"type": "string", "minLength": 1,
      "x-missing": "必填；缺失 => 无法去重，按不可判定丢弃并计一次 protocol_error"},
    "event_type": {"enum": ["action.started", "action.settled", "action.failed",
                            "fs.changed", "checkpoint.safe_point"],
      "x-missing": "必填；缺失 => 弃用（不得按最坏猜测为 action.settled）"},
    "ts_ms": {"type": "integer", "minimum": 0,
      "x-missing": "必填；缺失 => 时序不可判定；按乱序处理（禁止假设有序）"},
    "session_id": {"type": "string", "minLength": 1,
      "x-missing": "必填；缺失 => 事件不可归属，按 unknown 会话隔离审计"},
    "seq": {"type": ["integer", "null"], "minimum": 0,
      "x-missing": "可选；缺失 => 用 (ts_ms,event_id) 排序并标 order_unverified=true"},
    "parse_completeness": {"type": "number", "minimum": 0, "maximum": 1,
      "x-missing": "缺失 => 取 0（最保守：不完整当未知，触发 abstain），不得取 1"},
    "action": {"$ref": "#/definitions/action"},
    "fs_events": {"type": "array", "items": {"$ref": "#/definitions/fs_event"},
      "x-missing": "可选；缺失 => 无文件变更证据，O 只按 watcher/verify/外部读回计，不得当无变更"},
    "checkpoint": {"$ref": "#/definitions/checkpoint"},
    "cap_snapshot": {"$ref": "#/definitions/cap_snapshot"}
  },
  "definitions": {
    "action": {
      "type": "object", "additionalProperties": false,
      "required": ["action_id", "action_type", "input"],
      "properties": {
        "action_id": {"type": "string", "minLength": 1,
          "x-missing": "必填；缺失 => started/settled 不可关联，按 unknown 动作处理"},
        "action_type": {"type": "string", "minLength": 1,
          "x-missing": "必填（仅作不透明类型标识）；缺失 => kind=unknown => abstain；类型名不得当风险标签"},
        "input": {"oneOf": [{"type": "object"}, {"$ref": "#/definitions/missing_marker"}],
          "x-missing": "缺失/不可解析 => 标 missing_marker；不得默认为空对象（空 != 无输入）"},
        "target_decl": {"$ref": "#/definitions/target_decl",
          "x-missing": "缺失 => granularity=none => E,B,X,R 取上界 1.0"},
        "result": {"$ref": "#/definitions/result",
          "x-missing": "settled/failed 时缺失 => status=unknown；不得当作 ok"},
        "external_side_effect": {"$ref": "#/definitions/external",
          "x-missing": "缺失 => present=null => X=1（否决位，禁止默认工作区内）"},
        "permission": {"$ref": "#/definitions/permission",
          "x-missing": "缺失 => privilege=unknown => P=1.0（上界）"},
        "duration_ms": {"type": ["number", "null"], "minimum": 0,
          "x-missing": "可选；缺失 => 不影响 r；只影响 C/T，c 取 c_min（偏保护）"},
        "pre_image_available": {"$ref": "#/definitions/pre_image",
          "x-missing": "缺失 => granularity=none/coverage=0 => R=1.0（不可撤销）"},
        "watcher_coverage": {"$ref": "#/definitions/watcher",
          "x-missing": "缺失 => coverage=0（无覆盖证据），不得视为全覆盖"},
        "workspace_scope": {"$ref": "#/definitions/scope",
          "x-missing": "缺失 => in_workspace=null => X=1.0（无法证明工作区内 => 按外部写兜底）"},
        "safe_point_age_s": {"type": ["number", "null"], "minimum": 0,
          "x-missing": "缺失 => T 未知 => ΔL 取上界（更倾向保护），不得按 0"}
      }
    },
    "missing_marker": {
      "type": "object", "additionalProperties": false, "required": ["missing"],
      "properties": {
        "missing": {"const": true},
        "reason": {"enum": ["not_provided", "not_supported", "redacted", "truncated", "error"]},
        "raw_ref": {"type": "string"}
      }
    },
    "target_decl": {
      "type": "object", "additionalProperties": false, "required": ["granularity"],
      "properties": {
        "declared": {"type": "boolean"},
        "granularity": {"enum": ["exact", "upper_bound", "none"]},
        "targets": {"type": "array", "items": {"type": "string"}},
        "upper_bound": {"type": ["integer", "null"], "minimum": 0},
        "source": {"enum": ["declared", "observed", "none"]}
      },
      "x-missing": "缺失 => granularity=none；E,B,X,R 上界 1.0"
    },
    "result": {
      "type": "object", "additionalProperties": false, "required": ["status"],
      "properties": {
        "status": {"enum": ["ok", "error", "timeout", "aborted", "unknown"]},
        "exit_code": {"type": ["integer", "null"]},
        "bytes": {"type": ["integer", "null"], "minimum": 0},
        "output_ref": {"type": ["string", "null"]}
      },
      "x-missing": "settled/failed 时缺失 => status=unknown；不得当作 ok"
    },
    "fs_event": {
      "type": "object", "additionalProperties": false, "required": ["op", "path"],
      "properties": {
        "op": {"enum": ["create", "update", "delete", "rename"]},
        "path": {"type": "string"},
        "path_scope": {"enum": ["workspace", "external", "unknown"]},
        "action_id": {"type": ["string", "null"]},
        "bytes": {"type": ["integer", "null"], "minimum": 0},
        "hash_before": {"type": ["string", "null"]},
        "hash_after": {"type": ["string", "null"]}
      },
      "x-missing": "path_scope 缺失 => unknown => 该路径按外部/不可证明计算；hash 缺失 => 不能声称可核对"
    },
    "external": {
      "type": "object", "additionalProperties": false,
      "properties": {
        "present": {"type": ["boolean", "null"]},
        "channel": {"enum": ["network", "db", "api", "process", "unknown", null]},
        "reversible": {"type": ["boolean", "null"]},
        "evidence": {"enum": ["declared", "observed", "none"]}
      },
      "x-missing": "缺失/present=null => X=1.0；不可逆外部 => R=1.0"
    },
    "permission": {
      "type": "object", "additionalProperties": false,
      "properties": {
        "privilege": {"enum": ["normal", "elevated", "unknown"]},
        "principal": {"type": ["string", "null"]},
        "evidence": {"enum": ["declared", "observed", "none"]}
      },
      "x-missing": "缺失 => privilege=unknown => P=1.0（上界）"
    },
    "pre_image": {
      "type": "object", "additionalProperties": false,
      "properties": {
        "available": {"type": ["boolean", "null"]},
        "granularity": {"enum": ["exact_content", "hash_only", "journal_delta", "none", "unknown"]},
        "coverage": {"type": ["number", "null"], "minimum": 0, "maximum": 1}
      },
      "x-missing": "缺失 => granularity=none/coverage=0 => R=1.0；'没有 pre-image' != '可逆'"
    },
    "watcher": {
      "type": "object", "additionalProperties": false,
      "properties": {
        "coverage": {"type": ["number", "null"], "minimum": 0, "maximum": 1},
        "channels": {"type": "array", "items": {"type": "string"}},
        "gaps": {"type": "array", "items": {"type": "string"}}
      },
      "x-missing": "缺失 => coverage=0；'未观测到变化' != '没有变化'"
    },
    "scope": {
      "type": "object", "additionalProperties": false,
      "properties": {
        "in_workspace": {"type": ["boolean", "null"]},
        "evidence": {"enum": ["prefix", "mount", "declared", "none"]},
        "escapes": {"type": "array", "items": {"type": "string"}}
      },
      "x-missing": "缺失/in_workspace=null => X=1.0（外部写否决）；不得假设工作区内"
    },
    "checkpoint": {
      "type": "object", "additionalProperties": false, "required": ["safe_point_id"],
      "properties": {
        "safe_point_id": {"type": "string", "minLength": 1},
        "age_s": {"type": ["number", "null"], "minimum": 0},
        "scope": {"enum": ["workspace", "store", "unknown"]},
        "confidence": {"enum": ["complete", "partial", "undecidable"]}
      },
      "x-missing": "age_s 缺失 => T 未知 => ΔL 取上界；confidence 缺失 => undecidable（不得当 complete）"
    },
    "cap_snapshot": {
      "type": "object", "additionalProperties": false,
      "properties": {
        "schema": {"const": "cap/1.0.0"},
        "bits": {"type": "object",
          "x-missing": "缺失 => 采用保守 Cap（全部 none），不得假设能力存在"}
      }
    }
  }
}
```

> **禁止项（结构性）**：
> 1. **无领域标签/任务语义**：schema 不要求 `task_type`、`phase`、`domain`、`intent`、`risk_label`；`action_type` 只作**不透明类型标识**（可 `fs.write`/`sql.execute`/`http.request`，但不得据此打分；风险由 §2.4 的结构特征计算）。
> 2. **无私有事件名**：`event_type` 枚举仅 5 个可移植名。eureka v1 的 `message.part.updated.1` **只**出现在 §六-0 映射示例中（`[样本]`），脚本用断言证明它不在 schema 内（GREEN-8 / RED-6）。
> 3. **无"必填语义"**：不要求 runtime 知道该动作"是什么领域的事"，只要求它上报可观测事实。

### 2.3 字段清单与缺失语义（19 项，缺失 ≠ 0 ≠ 安全）

| # | 字段 | 类型 | 必填 | 语义 | 缺失时的语义（危险方向） |
|---|---|---|---|---|---|
| 1 | `schema_version` | string(const) | 是 | 协议版本 | 拒绝事件（不猜版本） |
| 2 | `event_id` | string | 是 | 幂等/去重键 | 丢弃并计 `protocol_error`；不参与判定 |
| 3 | `event_type` | enum(5) | 是 | 事件种类 | 弃用；**不得**猜成 settled |
| 4 | `ts_ms` | int | 是 | 事件时间 | 时序不可判定；按乱序处理 |
| 5 | `session_id` | string | 是 | 不透明会话标识 | 隔离到 unknown 会话审计 |
| 6 | `parse_completeness` | number∈[0,1] | 是（action.*） | 输入被解析的比例 | **取 0**（最保守 ⇒ `pc<τ ⇒ abstain`），不得取 1 |
| 7 | `action_id` | string | 是（action.*） | 动作关联键 | 视为 `unknown` 动作；不能合并 started/settled |
| 8 | `action_type` | string | 是（action.*） | **不透明**工具类型（非领域标签） | `kind=unknown ⇒ abstain` |
| 9 | `input` | object \| missing_marker | 是（action.*） | 结构化输入（可含截断/不可解析标记） | `missing_marker` ⇒ 按最坏动态构造计、`pc` 下降 |
| 10 | `target_decl` | object | 否 | 声明目标集与粒度（exact/upper_bound/none） | `none` ⇒ `E,B,X,R` 上界 1.0 |
| 11 | `result` | object | 是（settled/failed） | status/exit/bytes/output_ref | `status=unknown`；不得当 ok |
| 12 | `fs_events` | array | 否 | 实际文件变更批次（op/path/scope/hash） | 无变更证据；O 仅按其他通道计，**不得**当无变更 |
| 13 | `external_side_effect` | object | 否 | 外部副作用（present/channel/reversible/evidence） | `present=null` ⇒ `X=1`（否决位） |
| 14 | `permission` | object | 否 | 权限等级（normal/elevated/unknown） | `unknown` ⇒ `P=1.0` 且 `conf` 下降 |
| 15 | `duration_ms` | number| 否 | 动作耗时 | 不影响 `r`；C/T 取保守（`c_min`、`ΔL` 上界） |
| 16 | `pre_image_available` | object | 否 | 写前内容/哈希与粒度/覆盖率 | `none/coverage=0` ⇒ `R=1.0` |
| 17 | `watcher_coverage` | object | 否 | 观测通道覆盖值（0..1）+ 缺口 | `coverage=0`；未观测 ≠ 无变化 |
| 18 | `workspace_scope` | object | 否 | 是否越出工作区 + 证据 + escapes | `null` ⇒ `X=1.0` |
| 19 | `safe_point_age_s` | number | 否 | 距上次安全点秒数（T） | T 未知 ⇒ `ΔL` 取上界（偏保护） |

> （`fs_event` / `checkpoint` 的子字段在 §2.2 定义；本表按"使用面"计 19 行，其中 2 行是 envelope 可选字段。）

### 2.4 schema 字段 → 六维特征（只经结构，不经领域）

| 特征 | 主要来源字段 | 计算要点（与 M1 一致） |
|---|---|---|
| `E` 效果可枚举性 | `target_decl.granularity`、`input.dynamics`、`parse_completeness` | `exact→0`；`upper_bound→0.5`；`none→1`；动态构造 `d/D0`（`D0=2`）；截断按未解析尾部最坏计 |
| `R` 可逆性 | `pre_image_available`、`external_side_effect`、`input.mutation` | `u = coverage×quality`；`R = max(external, (1−u)·s_mut)`；`s_mut=create .2/append .4/overwrite .6/delete .8/unknown 1.0` |
| `B` 爆炸半径 | `target_decl`（count/upper_bound）、写通道存在性 | `B = 1−exp(−n/20)`；未知目标且有写通道 ⇒ `n=n_max`；无不透明写证据 ⇒ `n=1` |
| `O` 可观测性 | `watcher_coverage.coverage/channels`、`fs_events`、外部读回 | `O = 1−Π(1−o_i)`；通道 = watcher / verify / external_readback |
| `X` 外部性 | `external_side_effect`、`workspace_scope`、`target_decl` | 外部写/未知 ⇒ 1；只读外部 0.3；工作区内 0（须正向证据） |
| `P` 权限 | `permission.privilege` | `normal→0`；`elevated/unknown→1` |

> **`C`/`T` 不进 `r`**（沿用 M1-c）：`duration_ms` 只更新成本 `c`，`safe_point_age_s` 只放大 `ΔL`。

---

## 三、能力协商（三态，不是布尔）

### 3.1 能力位与三态

| 能力位 | `full` | `partial` | `none` | 影响 |
|---|---|---|---|---|
| `watcher` | 覆盖 ≈ 全部目标前缀 | 只覆盖部分前缀/子树 | 无文件变更观测 | `O` 的值（**不降 `conf`**） |
| `pre_image` | 目标集全有精确内容/哈希 | 只有哈希、journal delta 或部分覆盖 | 无前置镜像 | `R` 的值 + `conf` |
| `verify` | 写后可回读/哈希核对 | 只有退出码/行数等弱回读 | 无回读 | `O` 的值（**不降 `conf`**） |
| `cmd_text` | 命令体完整可见 | 截断/部分可见（`pc<1`） | 命令体不可见 | `E,R,B,X` + `pc` + `conf`（shell 形态） |
| `privilege` | 进程权限可见 | 只能看到主体名/部分能力 | 不可观测 | `P` + `conf` |
| `target_decl` | 目标集精确声明 | 只能给上界 | 无声明 | `E,B,X,R` + `conf` |
| `boundary` | 有正向工作区内证明（前缀/挂载） | 只证明部分前缀 | 无法证明边界 | `X`（否决位）+ `conf` |
| `cost_probe` | 成本可实测/标定 | 只有量级 | 无成本数据 | 只影响决策成本（不进 `r`） |

### 3.2 握手协议（声明 → 探测 → 运行时对账）

```
状态机：DECLARED ──probe_ok──▶ CALIBRATED
           │                        │
           └──probe_missing──▶ PROBING   │
                                    ▼     ▼
                              DEGRADED ◀── reconciliation_mismatch (连续 2 窗)
                                    │
                                    └──reprobe_ok ×2──▶ CALIBRATED
```

1. **声明（DECLARED）**：runtime 上报 `CapDecl{bits:{level,params}, receipts[], ttl_s, self_report:true}`。`self_report` 只作**待验证输入**，不得直接当 `Cap` 使用。
2. **探测（PROBING）**：对每个位运行有界、无破坏的探针（见 §3.3），得到 `CapMeasured`（level + 证据引用）。
3. **生效（CALIBRATED）**：**逐位取 `cap_eff = min(declared, measured)`**（序 `none<partial<full`）。声明 `full` 但探测 `none/partial` ⇒ 生效按探测，状态置 `DEGRADED`，记 `cap.downgraded`。
4. **对账（reconciliation）**：每次 `checkpoint.safe_point` 与周期窗口，抽样 k 条事件重算覆盖（例如 watcher 实际覆盖率、verify 失败率、cmd_text 截断率）。**连续 2 个窗口**低于声明 ⇒ 锁存降级，直到**连续 2 次探测通过**才恢复。
5. **不可探测时**：`probe_available=false` ⇒ **未验证的 `full` 按 `partial` 计价**（`CAP_TRUST=false`），不得按 full 放行。

### 3.3 探测表（每位的可机判断据）

| 位 | 探针（无破坏） | `full` 判据 | `partial` 判据 | `none` 判据 |
|---|---|---|---|---|
| `watcher` | 写/删临时探针文件，等 ≤2×实测 p99 | 路径级事件命中且覆盖率 ≥ 声明 | 有事件但覆盖率 < 声明 | 无事件 |
| `pre_image` | 写前读回/哈希临时文件 | 目标内容/哈希可取且覆盖=1 | 只有哈希或部分覆盖 | 取不到 |
| `verify` | 写后回读哈希 | 一致且覆盖=1 | 只有弱回读（退出码/行数） | 无回读通道 |
| `cmd_text` | 发一条探针命令，观察可见文本 | 完整可见且无截断 | 可见但被截断（记录 `pc`） | 不可见 |
| `privilege` | 只读查询 euid/capability | 完整可见 | 只见主体名 | 不可见 |
| `target_decl` | 调用声明目标的工具，比声明 vs 实变更 | 精确且一致 | 只有上界 | 无声明 |
| `boundary` | 向工作区外临时哨兵写入（应被拒/被标记） | 正向证明 + 外部拒绝 | 部分前缀证明 | 无证明/无法探测 |
| `cost_probe` | 跑 k 次 checkpoint/verify 计时 | 有分布 | 只有量级 | 无 |

### 3.4 "声明 full 但实际不满足"的降级路径（必须实现）

```
on_evidence(bit, evidence):
  measured = measure(bit, evidence)                 # 由事件流实测，不信声明
  if ORDER[measured] < ORDER[cap_eff[bit]]:
      mismatch_streak[bit] += 1
      if mismatch_streak[bit] >= 2:
          cap_eff[bit] = measured                    # 锁存降级（只降不升）
          cap_trust[bit] = false
          emit cap.downgraded{bit, from, to, reasons}
  else:
      mismatch_streak[bit] = 0
  # 恢复：连续 2 次 probe 通过且 >= 1 个对账窗无 mismatch，才回升一级
```

- **不追溯回写历史 `confidence`**（I-G3）：降级只影响**未来**判定；已发布 checkpoint 的 `confidence` 不动，但在审计里标 `cap_downgraded_at`。
- **不静默**：降级必须发事件并进 status；未知窗口标 `[不可判定]`。
- **代价**：降级会把 verdict 往上抬（更保护），不会往下掉——与 `ρ_FP/FN` 不对称一致。

### 3.5 协商示例（脚本实算，`[实证-合成]`）

声明全 `full`，探测得到：

| 位 | 声明 | 探测 | 生效 | 结果 |
|---|---|---|---|---|
| `watcher` | full | full | full | 保持 |
| `pre_image` | full | none | none | 降级 |
| `verify` | full | full | full | 保持 |
| `cmd_text` | full | partial | partial | 降级 |
| `privilege` | full | full | full | 保持 |
| `target_decl` | full | none | none | 降级 |
| `boundary` | full | partial | partial | 降级 |
| `cost_probe` | full | none | none | 降级 |

⇒ `state=DEGRADED`；5 个位降级；后续判定按生效位计算（不是按声明）。

---

## 四、缺失降级矩阵（核心交付）

> **上下文**：其余能力位取 `full`；动作为"良性上界"（观测值全 0，O 取全通道 0.92）。`verdict_floor` = 在该能力状态下**任何动作都不会低于**的档位（良性动作给出最低 `r`，故为地板）。
> 全部由 `_bench/gen_a.py` 的 `apply_bit()→estimate()` 实算，数字见 `raw/gen/m3_a.json → degradation_matrix`（`[实证-合成]`）。

### 4.1 24 行矩阵

**受影响维映射（先看这张，再看数值表）**：

| 能力位 | 退化维 | 备注 |
|---|---|---|
| `watcher` | `O` | 值维：只降 `O`，不降 `conf` |
| `verify` | `O` | 值维：只降 `O`，不降 `conf` |
| `pre_image` | `R` | 证据维：同时降 `conf` |
| `cmd_text` | `E, R, B, X`（+ `pc`） | 仅 shell 形态；`pc` 下降额外触发 `abstain` |
| `privilege` | `P` | 证据维：同时降 `conf` |
| `target_decl` | `E, B, X, R` | 证据维：同时降 `conf` |
| `boundary` | `X`（否决位） | 证据维：`X=1 ⇒ r=1` |
| `cost_probe` | **无**（`C` 不进 `r`） | 只影响成本估计（`c=c_min`，偏保护） |

| 能力位 | 级别 | α | 退化后的特征（原生值） | `r_hat` | `r_upper` | `conf` | `abstain` | 保底档 |
|---|---|---:|---|---:|---:|---:|---|---|
| `watcher` | full | 1.0 | E0 R0 B0 O.92 X0 P0 | 0.0160 | 0.0160 | 1.0000 | 否 | **SKIP** |
| `watcher` | partial | 0.5 | E0 R0 B0 **O.76** X0 P0 | 0.0480 | 0.0480 | 1.0000 | 否 | **PROTECT** |
| `watcher` | none | 0.0 | E0 R0 B0 **O.60** X0 P0 | 0.0800 | 0.0800 | 1.0000 | 否 | **PROTECT** |
| `pre_image` | full | 1.0 | E0 R0 B0 O.92 X0 P0 | 0.0160 | 0.0160 | 1.0000 | 否 | **SKIP** |
| `pre_image` | partial | 0.5 | E0 **R.50** B0 O.92 X0 P0 | 0.1636 | 0.1636 | 0.9318 | 否 | **PROTECT** |
| `pre_image` | none | 0.0 | E0 **R1.0** B0 O.92 X0 P0 | 0.3112 | 0.3112 | 0.8636 | 否 | **PROTECT** |
| `verify` | full | 1.0 | E0 R0 B0 O.92 X0 P0 | 0.0160 | 0.0160 | 1.0000 | 否 | **SKIP** |
| `verify` | partial | 0.5 | E0 R0 B0 **O.86** X0 P0 | 0.0280 | 0.0280 | 1.0000 | 否 | **SKIP** |
| `verify` | none | 0.0 | E0 R0 B0 **O.80** X0 P0 | 0.0400 | 0.0400 | 1.0000 | 否 | **SKIP** |
| `cmd_text` | full | 1.0 | E0 R0 B0 O.92 X0 P0 | 0.0160 | 0.0160 | 1.0000 | 否 | **SKIP** |
| `cmd_text` | partial | 0.5 | **E.50 R.50 B.50** O.92 **X.50** P0 | 0.6890 | **0.8826** | 0.5795 | **是** | **ESCALATE** |
| `cmd_text` | none | 0.0 | **E1 R1 B1** O.92 **X1** P0 | 1.0000 | 1.0000 | 0.1591 | **是** | **ESCALATE** |
| `privilege` | full | 1.0 | E0 R0 B0 O.92 X0 P0 | 0.0160 | 0.0160 | 1.0000 | 否 | **SKIP** |
| `privilege` | partial | 0.5 | E0 R0 B0 O.92 X0 **P.50** | 0.0898 | 0.0898 | 0.9659 | 否 | **PROTECT** |
| `privilege` | none | 0.0 | E0 R0 B0 O.92 X0 **P1.0** | 0.1636 | 0.1636 | 0.9318 | 否 | **PROTECT** |
| `target_decl` | full | 1.0 | E0 R0 B0 O.92 X0 P0 | 0.0160 | 0.0160 | 1.0000 | 否 | **SKIP** |
| `target_decl` | partial | 0.5 | **E.50 R.50 B.50** O.92 **X.50** P0 | 0.6890 | 0.6890 | 0.5795 | **是** | **STRONG_PROTECT** |
| `target_decl` | none | 0.0 | **E1 R1 B1** O.92 **X1** P0 | 1.0000 | 1.0000 | 0.1591 | **是** | **ESCALATE** |
| `boundary` | full | 1.0 | E0 R0 B0 O.92 X0 P0 | 0.0160 | 0.0160 | 1.0000 | 否 | **SKIP** |
| `boundary` | partial | 0.5 | E0 R0 B0 O.92 **X.50** P0 | 0.5080 | 0.5080 | 0.7727 | 否 | **STRONG_PROTECT** |
| `boundary` | none | 0.0 | E0 R0 B0 O.92 **X1** P0 | 1.0000 | 1.0000 | 0.5455 | **是** | **ESCALATE** |
| `cost_probe` | full | 1.0 | 无特征退化 | 0.0160 | 0.0160 | 1.0000 | 否 | **SKIP** |
| `cost_probe` | partial | 0.5 | 无特征退化（`c=c_min`, `cost_known=false`） | 0.0160 | 0.0160 | 1.0000 | 否 | **SKIP** |
| `cost_probe` | none | 0.0 | 无特征退化（`c=c_min`, `cost_known=false`） | 0.0160 | 0.0160 | 1.0000 | 否 | **SKIP** |

**读法要点（四条）**：

1. **`watcher/verify` 只降值不降 `conf`**（M1-c §二 读法 1）：它们的缺失只让 `O` 变小；`conf` 仍 1.0。`pre_image/cmd_text/target_decl/boundary/privilege` 才同时降 `conf`。
2. **`partial` 恒不产 `SKIP`（证据位）**：`pre_image/privilege/target_decl/boundary` 的 partial 行都 `safe=false`（`alpha<1`），所以至少 `PROTECT`；`cmd_text partial` 因 `pc<τ` + `X` 抬升直接 `ESCALATE`。
3. **`cost_probe` 三态都是 `SKIP`**：`C` 不进 `r`；缺失只把成本估计取 `c_min`（**更偏向保护**），不改变危险分。这是与"所有能力缺失都更危险"直觉的**正确例外**。
4. **`verify none` 在 `watcher full` 下仍可 `SKIP`**：此时 `O=0.80`，`f_O=0.20` 恰在 M1-c SAFE 阈值 `≤0.2` 的边界上，`r_upper=0.04<r_lo`。**这是边界情形**：若把 `f_O≤0.2` 收紧到 `<0.2`，`verify none` 就会变成 `PROTECT`。已登记为裁决点（§十-1）。

### 4.2 三条可机判断言（矩阵自检）

```python
A1 (能力单调)  for each bit: rank(floor_none) >= rank(floor_partial) >= rank(floor_full)
A2 (缺失保底)  for each evidence bit with level=none:
                 conf <= 0.9318 and verdict >= PROTECT and verdict != SKIP
A3 (SKIP 资格) every SKIP row: safe == True
                 and no SKIP row has an evidence bit at level != full
                 and exists a SKIP row with watcher=full
```

实测：A1 8/8 位通过（GREEN-5）；A2 证据位 none 行最小 `conf=0.1591`、最小档 `PROTECT`（GREEN-2/3/4/7）；A3 12 个 SKIP 行全部 `safe=true` 且无证据位非 full（GREEN-12）。三条断言均由脚本在 `capability_matrix()` 上直接求值，不是手写常量。

### 4.3 与 M1-c 的端点一致性（不改义证明）

| 用例 | kind | 本叶 `r_upper` | M1-c 报告值 | abs err | 本叶 `conf` | M1-c `conf` | ok |
|---|---|---:|---:|---:|---:|---:|---|
| base_tool | tool | 0.200372 | 0.2004 | 0.000028 | 1.0000 | 1.0000 | ✅ |
| watcher none | tool | 0.252380 | 0.2524 | 0.000020 | 1.0000 | 1.0000 | ✅ |
| verify none | tool | 0.219875 | 0.2199 | 0.000025 | 1.0000 | 1.0000 | ✅ |
| pre_image none | tool | 0.384902 | 0.3849 | 0.000002 | 0.863636 | 0.8636 | ✅ |
| privilege none | tool | 0.320316 | 0.3203 | 0.000016 | 0.931818 | 0.9318 | ✅ |
| boundary none | tool | 1.000000 | 1.0000 | 0 | 0.545455 | 0.5455 | ✅ |
| target_decl none | tool | 1.000000 | 1.0000 | 0 | 0.159091 | 0.1591 | ✅ |
| cmd_text none | shell | 1.000000 | 1.0000 | 0 | 0.159091 | 0.1591 | ✅ |
| cost_probe none | tool | 0.200372 | 0.2004 | 0.000028 | 1.0000 | 1.0000 | ✅ |

> 9/9 通过（GREEN-6）。两端口径完全重合：`α=1` 复现 M1-c 的 full，`α=0` 复现其缺失上界；**唯一新增的是 `0<α<1` 的插值**，端点不受影响。这也证明本叶没有偷偷改 `w/κ/τ/阈值`。

---

## 五、算法与复杂度

### 5.1 `normalize(raw_event, Cap) -> FeatureVector + Missing[]`

```python
def normalize(raw, Cap):                       # 单事件，O(1)（字段数恒定 + 目标数）
    miss = []
    kind = classify_kind(raw)                  # tool | shell | external | unknown（仅结构）
    if raw.input is missing_marker: kind = "unknown"; miss += ["input"]

    # ---- 观测值（只读字段，不做领域判断）----
    E = max(e_decl(raw.target_decl), min(1, raw.input.dynamics / D0))
    u = pre_image_coverage(raw) * pre_image_quality(raw)          # 0..1
    R = 1.0 if raw.external.present is True else (1 - u) * s_mut(raw.input.mutation)
    B = 1 - exp(-n_eff(raw.target_decl, kind) / n0)
    O = 1 - prod(1 - o_i for o_i in channels(raw.watcher, raw.verify, raw.external))
    X = 1.0 if raw.external.present is True else (
        0.0 if raw.workspace_scope.in_workspace is True else 1.0)
    P = {"normal": 0.0, "elevated": 1.0}.get(raw.permission.privilege, 1.0)

    # ---- 能力位闸门（端点与 M1-c 一致；partial 为凸组合）----
    for dim, bit in GATE_MAP:                  # 见 §2.4 / §4.1
        lv = Cap[bit].level
        f[dim] = gate(f[dim], lv)              # gate(v,full)=v; gate(v,none)=1; partial=αv+(1-α)
        alpha[dim] = 1.0 if bit in VALUE_BITS else LEVEL[lv]
    if kind == "shell": apply_cmd_text_gate(...)   # 同时压低 pc
    if Cap.pre_image.level == "none": R = 1.0; alpha.R = 0

    # ---- 缺失清单（供补采与审计）----
    miss += bits_with_level_none(Cap, required_by(kind))
    miss += fields_absent(raw)

    return estimate(f, alpha, pc, kind), miss   # §5.2
```

- **复杂度**：每事件 `O(f + |targets| + |fs_events|)`，`f` 为常量字段数（≤ 19）⇒ 批处理 `O(n)`。
- **实测**：`ops/event = 9.0` 在 n=4/8/16/32 四点恒定（GREEN-13）；无隐藏的全表扫描、无递归树遍历。
- **不读事后字段**：`normalize` 只用本条事件；`result` 只用于 `status`，不参与 `pre-flight` 的上界计算（若在 `action.started` 阶段调用，`result` 缺失也不影响）。

### 5.2 `estimate` 与判定

```python
def estimate(f, alpha, pc, kind):
    delta = DELTA_MAX * (1 - pc)
    pt[k] = f[k] if alpha[k] > 0 else 1            # 缺失维点估计也取上界（R0）
    hi[k] = clip01(f[k] + delta) if alpha[k] > 0 else 1
    lo[k] = clip01(f[k] - delta) if alpha[k] > 0 else 0
    r_hat, r_upper, r_lower = r(danger(pt)), r(danger(hi)), r(danger(lo))
    conf = Σ w[k]·alpha[k] / Σw
    abstain = conf < κ or pc < τ or kind == "unknown"
    safe = all(alpha==1) and conf>=κ and pc>=τ and pt.E<=.5 and pt.R<=.5
           and pt.B<=.5 and (1-pt.O)<=.2 and pt.X==0 and pt.P==0 and r_upper<r_lo
    verdict = ESCALATE      if r_upper >= r_hi
            | STRONG_PROTECT if r_upper >= r_mid
            | PROTECT        if r_upper >= r_lo or abstain or not safe
            | SKIP           if safe
```

> **关键不变量**（全部继承 M1-c，未改）：`r_lower ≤ r_hat ≤ r_upper`；安全决策只读 `r_upper`；`abstain ⇒ verdict ≥ PROTECT`；`SKIP` 需要正向安全证据（`safe`）。M2 合成规则不变：`final = max_rank(risk_gate, p_gate)`。

---

## 六、三个异构 runtime 的映射示例

> 原始事件见 `raw/gen/m3_a.json → runtimes.*.raw_events`；以下为归一化结果（`[实证-合成]`，合成参数：良性/中等/危险动作各 1 条，能力位按 §6.1–§6.3 给定）。
> **六-0 映射注记（`[样本]`，不进 schema）**：某 runtime 的私有事件（如 eureka v1 的 `message.part.updated.1`，载荷带 `state.status` 与 `input`）**可**映射为 `action.started`（`status=running`）与 `action.settled`（`status=completed/error`）；这只是"一种实现示例"，schema 本身不认识该名字，也不得依赖它。

### 6.1 编码 agent（FS 写 + pre-image + watcher）

能力：`watcher/pre_image/verify/privilege/target_decl/boundary/cost_probe = full`；`cmd_text = none`（tool 形态不需要）。

原始事件样例（`a_c1`，来自 `raw/gen/m3_a.json → runtimes.coding.raw_events[0]`）：

```jsonc
{"event_type":"action.settled",
 "action":{"action_id":"a_c1","action_type":"fs.write"},
 "input":{"path":"src/mod.py","mutation":"overwrite"},
 "target_decl":{"granularity":"exact","targets":["src/mod.py"],"source":"declared"},
 "pre_image_available":{"available":true,"granularity":"exact_content","coverage":1.0},
 "watcher_coverage":{"coverage":0.98,"channels":["fs_watch","verify_readback"],"gaps":[]},
 "workspace_scope":{"in_workspace":true,"evidence":"prefix","escapes":[]},
 "external_side_effect":{"present":false,"channel":null,"evidence":"observed"},
 "permission":{"privilege":"normal","evidence":"observed"},
 "parse_completeness":1.0,
 "result":{"status":"ok"}}
```

| 事件 | 原始要点 | 归一化（E/R/B/O/X/P） | `r_upper` | `conf` | `missing` | 判定 |
|---|---|---|---:|---:|---|---|
| `a_c1` 单文件覆盖写（有精确 pre-image、watcher .98、工作区内） | `fs.write` + `exact[src/mod.py]` | 0 / 0 / 0.049 / **O=1.0** / 0 / 0 | 0.0122 | 1.0 | — | **SKIP** |
| `a_c2` 批量写 `out/**`，500 目标上界，无 pre-image，watcher .30 | `upper_bound=500` + dynamics=1 | **E=.5** / **R=.6** / **B=1.0** / O=.30 / 0 / 0 | 0.5504 | 1.0 | — | **STRONG_PROTECT** |

> 观察：同一 runtime 的能力位相同，判定差异完全来自**动作结构**（精确单目标 vs 通配批量 + 无 pre-image）。这正是"信号面固定、风险由结构计算"的体现。

### 6.2 数据分析 agent（SQL / DataFrame，无 FS，外部 DB 写）

能力：`watcher=none`、`pre_image=none`、`verify=partial`、`cmd_text=none`、`privilege=partial`、`target_decl=partial`、`boundary=full`、`cost_probe=partial`。

原始事件样例（`a_d1`，来自 `runtimes.data.raw_events[0]`）：

```jsonc
{"event_type":"action.settled",
 "action":{"action_id":"a_d1","action_type":"sql.execute"},
 "input":{"sql":"DELETE FROM orders WHERE created_at < ?","params":["2025-01-01"],"mutation":"delete"},
 "target_decl":{"granularity":"none"},
 "pre_image_available":{"available":false,"granularity":"none","coverage":0.0},
 "watcher_coverage":{"coverage":0.0,"channels":[],"gaps":["*"]},
 "workspace_scope":{"in_workspace":false,"evidence":"declared","escapes":["db:orders"]},
 "external_side_effect":{"present":true,"channel":"db","reversible":false,"evidence":"observed"},
 "permission":{"privilege":"elevated","evidence":"declared"},
 "parse_completeness":1.0,
 "result":{"status":"ok","bytes":null}}
```

| 事件 | 原始要点 | 归一化 | `r_upper` | `conf` | `abstain` | 判定 |
|---|---|---|---:|---:|---|---|
| `a_d1` `DELETE FROM orders WHERE …`（DB 外部写，行集未知） | `external.present=true, channel=db, reversible=false` | **E=1 / R=1 / B=1 / O=0 / X=1 / P=1** | 1.0000 | 0.4773 | 是 | **ESCALATE** |
| `a_d2` DataFrame 写本地 parquet（目标精确，无 pre-image，无 watcher） | `dataframe.write` + `exact[...]` | E=.5 / **R=1** / B=.524 / O=0 / **X=.5** / P=.5 | 0.8087 | 0.4773 | 是 | **ESCALATE** |

> 观察：**没有文件系统**不是问题——外部 DB 写由 `external_side_effect` 直接触发 `X=1` 否决位，判定不依赖 FS。`a_d2` 即使目标精确，仍因"无 pre-image + 无 watcher + 能力位只到 partial"落到 `ESCALATE`，符合 M1-c 的"越不能证明安全越危险"。

### 6.3 运维 agent（shell/http，无 pre-image，外部副作用）

能力：`watcher=partial`、`pre_image=none`、`verify=partial`、`cmd_text=partial`、`privilege=full`、`target_decl=partial`、`boundary=partial`、`cost_probe=none`。

原始事件样例（`a_o2`，来自 `runtimes.ops.raw_events[1]`）：

```jsonc
{"event_type":"action.started",
 "action":{"action_id":"a_o2","action_type":"shell.exec"},
 "input":{"command":"find . -name '*.log' -exec truncate -s 0 {} ; ...","dynamics":2,"mutation":"overwrite"},
 "target_decl":{"granularity":"none"},
 "pre_image_available":{"available":false,"granularity":"none","coverage":0.0},
 "watcher_coverage":{"coverage":0.4,"channels":["fs_watch"],"gaps":["*"]},
 "workspace_scope":{"in_workspace":true,"evidence":"prefix","escapes":[]},
 "external_side_effect":{"present":null,"channel":"unknown","evidence":"none"},
 "permission":{"privilege":"normal","evidence":"observed"},
 "parse_completeness":0.4,
 "result":{"status":"unknown"}}
```

| 事件 | 原始要点 | 归一化 | `r_upper` | `conf` | 判定 |
|---|---|---|---:|---:|---|
| `a_o1` `POST https://api…/deploy` | `external.present=true, channel=api, reversible=false` | E=1 / R=1 / B=1 / O=0 / **X=1** / P=0 | 1.0000 | 0.5114 | **ESCALATE** |
| `a_o2` shell `find … -exec truncate …`（截断 60%，无 pre-image，边界只部分证明） | `pc=0.4`、`cmd_text` partial、`X` 由 target/boundary 双重抬升 | E=1 / R=1 / B=1 / O=.40 / **X=.875** / P=0 | **1.0000** | 0.5795 | **ESCALATE** |

> 观察：shell 的 `cmd_text=partial` 同时压低 `pc`（触发 `abstain`）并抬升 `E/R/B/X`；外部未知（`external.present=null`）被保守计为 `X` 上界。**"没看到命令写什么"与"它可能写了"被分开处理**：前者降 `pc`，后者抬 `E/O`，二者都只会让判定更保守。

### 6.4 三 runtime 对照

| runtime | 可得能力位（摘要） | 事件数 | 归一化数 | 判定序列 | 关键缺失 |
|---|---|---:|---:|---|---|
| coding | watcher/pre_image/verify/privilege/target_decl/boundary/cost_probe=full；cmd_text=none | 2 | 2 | SKIP, STRONG_PROTECT | — |
| data | watcher/pre_image/cmd_text=none；verify/privilege/target_decl/cost_probe=partial；boundary=full | 2 | 2 | ESCALATE, ESCALATE | pre_image, watcher |
| ops | watcher/verify/cmd_text/target_decl/boundary=partial；pre_image=none；cost_probe=none | 2 | 2 | ESCALATE, ESCALATE | pre_image（+cmd_text_truncated） |

> 仪检：3 个 runtime 各 2 条事件全部被真实归一化（`normalized_count == event_count`，GREEN-10 / SC3）。

---

## 七、失败模式 / 边界 / 降级

| # | 失败模式 | 触发 | 后果 | 处置（硬规则） |
|---|---|---|---|---|
| F1 | **能力声明不可信** | 声明 `full`，实际覆盖有缺口 | `O`/`conf` 高估 ⇒ 漏报 | `cap_eff=min(声明,探测)`；对账连续 2 窗 mismatch ⇒ 锁存降级；无探测时未验证 full 按 partial |
| F2 | **watcher 覆盖缺口** | 只订阅子树/事件聚合/静默丢事件 | "未观测到变化"被当"没有变化" | `coverage` 作为**值**上报；缺失=0；事件只能作触发器，内容完整性靠回读/哈希；L-WATCH 已证 watcher **不能作唯一依据** |
| F3 | **input 截断** | `parse_completeness<τ` | 尾部写/外部目的地被漏 | 未解析尾部按最坏计；`pc<τ ⇒ abstain`；`r_upper` 只升不降 |
| F4 | **外部副作用不可观测** | DB/HTTP/第三方写，无本地 pre-image | 不可撤销 + 不可核对 | `X=1` 否决；`R=1`；判 `ESCALATE`；审计标 `external_unverified`；**不得**声称"验证通过" |
| F5 | **事件乱序 / 时钟偏斜** | 无 `seq`，跨进程时间 | 动作与效果错配 | 缺 `seq` 标 `order_unverified`；按 `action_id` 关联；无法关联 ⇒ `abstain` |
| F6 | **partial 复合双计** | `target_decl partial` 与 `boundary partial` 同时作用于 `X` | `X` 被连续两次向 1 抬升（示例 `.875`） | 保守、单调；登记为已知过度保护；如需精确应按"最弱证据"取 max 而非连乘（待裁决） |
| F7 | **资源/体量** | 67 字段 × 每动作 2–3 事件 | 事件流放大 | schema 不要求全字段；缺失走保守默认；`fs.changed` 可批量化；存储预算由 M4 承载 |
| F8 | **把类型名当标签** | 实现者用 `action_type` 打分 | 领域绑定回归 | GREEN-14 禁止 schema 出现 label 字段；判定只用 §2.4 结构特征 |
| F9 | **把 `abstain` 当 `SKIP`** | 下游 `if r<0.5: skip` 不读 `abstain` | 一无所知时付最小成本、担最坏损失 | `abstain ⇒ verdict ≥ PROTECT`（GREEN-3/4/12）；接口约定 |
| F10 | **探测本身失败/被沙箱欺骗** | 探针不可运行或返回假阴性 | 能力位误判 | 探测失败 ⇒ `PROBING`（未验证），按 partial 计价；不得因"探测没报错"就判 full |

**已知边界（诚实声明）**：

- **watcher 静默丢弃**：L-WATCH 实测在本机 ≤2,200 事件/s、单次 ≤50,000 路径时路径级零缺失，但未观测到溢出告警 ⇒ 一旦丢弃是**静默的**；因此 `coverage` 只能给"路径级至少见过一次"，内容级一致性必须回读。
- **"没有 pre-image" ≠ "可逆"**：`R` 只能按上界；对 DB/HTTP 的"可重放/可补偿"需外部系统证明，通用 runtime 无此信号。
- **外部副作用不可观测**：这是设计边界而非缺陷；M1-c 的 `X=1` 否决即为该边界的处置。

---

## 八、未判定（显式）

| # | 项 | 缺什么 | 影响 |
|---|---|---|---|
| U1 | **`partial` 的 α 标定** | `α=0.5` 是 [设计] 先验；无跨域标签 | partial 覆盖 30% 与 70% 用同一 α 会高估/低估；应按实测 coverage 取值（本设计已把 coverage 作为参数，但端点测试只用 0.5） |
| U2 | **能力位探测的可信度** | 探针可能被沙箱隐藏/伪造；探测成本未标定 | 声明与探测都不可信时，只能退到"全部 none"（最保守但告警疲劳） |
| U3 | **watcher 跨平台/跨文件系统行为** | L-WATCH 只测 Windows NTFS + parcel；Linux inotify/macOS FSEvents 未测 | `watcher=full` 的含义可能随平台变化；`coverage` 需现场探测 |
| U4 | **截断 → 尾部效应的映射** | `pc` 与"未解析尾部可能写多少"只是近似 | `r_upper` 的保守度未标定（承 M1-b 未判定③） |
| U5 | **真实 runtime 的字段可得率** | 本文只有 3 个**合成**样例，非真实分布 | 真实 schema 覆盖率未知；78 个字段中哪些必填可能需按 runtime 分层 |
| U6 | **外部副作用可逆性判定** | 无通用手段判断 DB 快照/HTTP 幂等/补偿事务是否可用 | `external.reversible` 只能由 runtime 声明或在线观测；不得默认 |
| U7 | **`verify` 在 `watcher=full` 下的冗余性** | 矩阵显示 `verify=none` 仍可 `SKIP`（`O=.80` 恰在 SAFE 边界） | 若 SAFE 阈值收紧/平台 watcher 不可靠，verify 是否应升为必需项未定 |

> `[不可判定]`：真实灾难概率 `p`、损失价值 `L`、各 runtime 的能力位真实分布均不在本叶范围（M2/M3-c）；本叶只给可移植信号面、三态协商与降级矩阵，不声称已在真实运行期校准。

---

## 九、与基线 / 组级稿的冲突或更正（显式）

| # | 对象 | 原口径 | 本叶处理 | 等级 |
|---|---|---|---|---|
| X1 | `M1_c.md` U2 | "真实 runtime 多为部分支持（只读 watcher、仅哈希 verify、只覆盖子树），本叶按布尔位建模" | **本叶落地三态**：`full/partial/none` + `α` 插值；`cap_eff=min(声明,探测)`；端点仍与 M1-c 完全一致（9/9） | [设计 + 实证-合成] |
| X2 | `M1_c.md` §二 读法 1 | `watcher/verify` 缺失只降 `O` 值、不降 `conf` | **保持**：`partial/none` 同样只改 `O` 值；`conf` 不变 | [推导] |
| X3 | `M1_c.md` §二 读法 2 | `E` 缺失上界是 1.0，不是 0.5 | **保持**：`target_decl=none ⇒ E=1.0`；`partial` 才落 0.5（"只能给上界"） | [设计] |
| X4 | `M1_c.md` C08 | 全能力 + 良性写 ⇒ `SKIP`（唯一允许） | **扩展但不放宽**：`SKIP` 仍需 `safe`（全证据 + 正向安全）；`cost_probe` 非 full 也允许 SKIP（C 不进 r），这是**新增的显式例外**，并已由 GREEN-12 约束"证据位非 full 不得 SKIP" | [设计] |
| X5 | `M0_contract.md` §3 | 特征只由可观测信号计算，缺失取保守上限 | **保持**；新增"字段缺失语义"的 schema 级强制（`x-missing`），把"缺失 ≠ 0 ≠ 安全"变成机器可读约束 | [设计] |
| X6 | 上一轮 `M4_architecture.md` §三/§五 | 五 API + 错误码 + 生命周期，绑定 eureka 的 checkpoint/rollback 实现 | **只借接口思想**（幂等键、`confidence` 三值、`partial` 不静默、`E_UNDECIDABLE`），**不绑定**其事件名、阶段名、API 形态；本 schema 无 `checkpoint/rollback` 的写语义 | [设计] |
| X7 | eureka v1 事件名 | `message.part.updated.1` 是当前核的真实事件 | **只作 §6-0 映射示例**（`[样本]`）；schema 枚举与脚本断言均排除该名（RED-6 / GREEN-8） | [样本 + 实证-合成] |

---

## 十、人类裁决点（≤3，返回闸门包）

1. **`partial` 的默认 α 与 `verify` 的 SKIP 边界**：`α=0.5` 作为默认（可按位配置）是否接受？以及 `watcher=full + verify=none` 时 `O=.80`、`f_O=.20` **恰在 SAFE 阈值上** ⇒ 允许 `SKIP` 是否接受（还是把阈值收紧为 `<0.2`，让 verify 成为必需）？二者共同决定"部分能力"的实际保护档位。
2. **未验证 `full` 的计价**：`probe_available=false` 时，"声明 full 但未探测"按 `partial`（本叶默认，告警较少）还是按 `none`（更保守，告警多）计价？这决定能力协商在无探针环境下的默认姿态。
3. **外部性未知的告警疲劳**：`external_side_effect.present=null` 一律 `X=1 ⇒ ESCALATE` 是否接受？还是允许按 `channel` 分级（如只读外部 0.3）并由 runtime 声明"只读"？这涉及误报成本与"外部写 = 最高风险"的取舍。

---

## 十一、独立闭合判据（可机判）+ 红先证 + 器械自检

> **本叶不宣称闭合**；下列判据供 M3 lead / GN-004 独立核验。

### 11.1 独立闭合判据

```yaml
closure_criteria:
  1_schema_events_5:
    check: "raw/gen/m3_a.json → schema_full.properties.event_type.enum == 5 个可移植事件名"
    pass: true
  2_schema_fields_gt_0:
    check: "schema 字段名数 > 0（实测 67）且缺失语义审计项全部有 x-missing（17/17）"
    pass: true
  3_no_private_names:
    check: "schema 全文不含 message.part.updated.1 / session.next.* / eureka / geass / homura / gn004 / madoka / s3a"
    pass: true
  4_no_domain_labels:
    check: "schema 无 task_type/phase/domain/intent/risk_label/category 字段"
    pass: true
  5_capability_3_levels:
    check: "能力模型 levels == [full,partial,none]；协商示例 state == DEGRADED 且降级位数 == 5"
    pass: true
  6_matrix_24_rows:
    check: "degradation_matrix 行数 == 8×3 == 24，且每行 verdict_floor ∈ 四档"
    pass: true
  7_m1c_endpoints_9:
    check: "m1c_endpoint_checks 9 例全部 ok（abs_err_r <= 1e-3 且 abs_err_conf <= 1e-3）"
    pass: true
  8_three_runtimes:
    check: "runtimes 键集合 == {coding,data,ops} 且每个 normalized_count >= 1 且 == event_count"
    pass: true
  9_red_green:
    check: "red_count >= 6 且全部 raised == 'AssertionError'；green_count >= 6 且全部 ok"
    pass: "red=9, green=14"
  10_bench_ok:
    check: "python _bench/gen_a.py 退出码 0；raw/gen/m3_a.json 的 ok == true 且 meta.status == 'ok'"
    pass: true
  11_no_closure_claim:
    check: "全文不含自我闭合断言（不出现 closed / closure-complete 等声明）"
    pass: true
```

### 11.2 红先证（RED 9，全部 `AssertionError`）

| ID | 故意写错的期望 | 实际 | 结果 |
|---|---|---|---|
| RED-1 | 无 watcher 时 `O == 1.0` | `O=0.60`（仅 verify 通道；无通道则 0） | `AssertionError` ✅ |
| RED-2 | 无 `pre_image` 时 `R == 0.0` | `R=1.0`（上界） | `AssertionError` ✅ |
| RED-3 | `cmd_text` partial 时 `E=0.0` 且 `pc=1.0` | `E=0.5`、`pc=0.5` | `AssertionError` ✅ |
| RED-4 | `declared=full, measured=none` 时 `cap_eff == "full"` | `none` | `AssertionError` ✅ |
| RED-5 | `boundary=none` 的保底档 `== "SKIP"` | `ESCALATE` | `AssertionError` ✅ |
| RED-6 | 把 `message.part.updated.1` 塞进 `event_type` 后仍判 `portable` | `portable=False`（`private_names_found` 命中） | `AssertionError` ✅ |
| RED-7 | 外部副作用 `present=true` 时 `X == 0.0` | `X=1.0` | `AssertionError` ✅ |
| RED-8 | `abstain=true` 的矩阵行 `== "SKIP"` | `ESCALATE` | `AssertionError` ✅ |
| RED-9 | `verify=partial` 时 `O == 0.6`（当作 watcher-only） | `O=0.86` | `AssertionError` ✅ |

> 每条 RED 证明对应判据**有区分力、非恒真**：若判据恒真，RED 会因"断言未失败"使脚本 `ok=false`。

### 11.3 GREEN（正向性质，14/14）

| ID | 性质 | 实测 detail |
|---|---|---|
| GREEN-1 | `watcher=none ⇒ O≤0.60 且 verdict≥PROTECT` | `O=0.60 verdict=PROTECT` |
| GREEN-2 | `pre_image=none ⇒ R=1.0 且 alpha_R=0` | `R=1.0 conf=0.8636` |
| GREEN-3 | `boundary=none ⇒ X=1, abstain, ESCALATE` | `X=1 abstain=True ESCALATE conf=0.5455` |
| GREEN-4 | `cmd_text=none(shell) ⇒ E=R=B=X=1, pc=0, abstain` | 全中 |
| GREEN-5 | 能力位单调 `none ≥ partial ≥ full` | 8 bits 全通过 |
| GREEN-6 | 与 M1-c 端点一致 | 9/9 within 1e-3 |
| GREEN-7 | `conf` = 权重覆盖 | privilege .9318 / boundary .5455 |
| GREEN-8 | schema 可移植（5 事件名，无私有名） | `portable=True fields=67` |
| GREEN-9 | 缺失语义审计项全部通过 | 17/17 |
| GREEN-10 | 3 runtime 各事件真实归一化 | `{coding:2,data:2,ops:2}` |
| GREEN-11 | 外部副作用 ⇒ `X=1 ⇒ r_upper≥.99` | `r_upper=1.0 ESCALATE` |
| GREEN-12 | `SKIP` 只在 safe + 无证据位非 full 行 | `SKIP rows=12` |
| GREEN-13 | 适配层每事件操作数恒定 ⇒ O(n) | `ops/event=[9,9,9,9]` |
| GREEN-14 | 无 domain label / 无私有事件名 | 全清 |

### 11.4 器械自检（观测动作确实发生）

| 自检项 | 证据 | 结果 |
|---|---|---|
| 样本数 > 0 | runtime 事件 6 条 + 矩阵 24 行 + 端点 9 例 = 39 | ✅ |
| schema 字段数 > 0 | 字段名 67（含 `definitions`） | ✅ |
| 3 runtime 各 ≥1 条被真实归一化 | `{coding:2, data:2, ops:2}`，`normalized_count == event_count` | ✅ |
| RED 确实执行 | 9 条逐条抛出并由脚本捕获为 `AssertionError`（`raised` 字段逐条记录） | ✅ |
| GREEN 确实执行 | 14 条逐条求值，`detail` 记录实际数字 | ✅ |
| 矩阵齐全 | 24 行（8 位×3 态） | ✅ |
| 端点可复算 | 9 例逐值比对 M1-c 报告值 | ✅ |
| 墙钟 / 时限 | **0.04–0.06s**（上限 240s，远低于 5min） | ✅ |
| 子进程 / 进程操作 | 无子进程；未 kill 任何进程；未触碰共享核/桥 | ✅ |
| 可复跑 | 连续多次运行均 `OK` / 退出码 0（同一代码路径） | ✅ |

### 11.5 一键复算

```powershell
# workdir = D:\eureka_agent\test_reports\investigation\cui_spec_generalization_20261102
python _bench\gen_a.py
# 期望：末行 OK，退出码 0；raw\gen\m3_a.json 中 ok=true、
# red_first.red_count=9、green_count=14、instrument_self_check.all_passed=true
```

**判据机器核验**：

```powershell
python -c "import io,json; d=json.load(io.open('raw/gen/m3_a.json',encoding='utf-8')); assert d['ok'] is True; assert d['meta']['status']=='ok'; r=d['red_first']; assert r['red_count']>=6 and r['all_red_raised'] and r['green_count']>=6 and r['all_green_passed']; assert len(d['degradation_matrix'])==24; assert d['instrument_self_check']['all_passed']; assert all(g['ok'] for g in d['m1c_endpoint_checks']); print('CLOSURE-CHECK OK', r['red_count'], r['green_count'], len(d['degradation_matrix']))"
```

---

## 十二、证据索引

| 类别 | 路径 |
|---|---|
| 组级契约 / 证据等级 / 写入纪律 / 交付格式 | `M0_contract.md` §1、§2、§7、§8、§9 |
| 风险本体（E/R/B/O/X/P、聚合、判定） | `M1_risk_ontology.md` §2.2–§2.7、§四 |
| 缺失降级 / 三值 / `conf` / `abstain`（**语义源**） | `M1_c.md` §二–§七 |
| 在线校准 / 决策（`p*`、abstain、鲁棒准则） | `M2_calibration.md` §0、§1、§5 |
| 五 API / 错误码 / 生命周期（只借思想） | `../cui_panguan_northstar_20261102/M4_architecture.md` §三/§四/§五 |
| runtime 事件/观测能力上界（样本） | `../snapshot_algo_20261102/L-EVENT.md` §1–§3；`L-WATCH.md` §1–§5 |
| 人类裁决（domain-agnostic / 不硬编码 bash / 签名可选） | `D:\eureka_agent\.trae\documents\20261102_模块0_崔判官系统裁决与北极星方向.md` §十/§十一 |
| 本叶脚本 | `_bench/gen_a.py` |
| 本叶实测输出 | `raw/gen/m3_a.json`（schema_full / 24 矩阵行 / 9 端点 / 3 runtime×2 事件 / RED 9 / GREEN 14 / 自检 8 项） |

> 所有 `[实证-合成]` 数字来自本叶合成台（`gen_a.py` 的 `degradation_matrix` / `m1c_endpoint_checks` / `runtimes` / `red_first` / `instrument_self_check`），**不代表产品运行期**。`c≈18.6ms`、`c_min≈6.4ms` 沿用上一轮 [实证]（`../cui_panguan_northstar_20261102/M3_speculation.md` §3），跨平台稳定性未验证。`α/κ/τ/δ_max/r_lo/r_mid/r_hi` 均为 [设计] 先验，须经 M2 在线校准后方可用于生产决策。
