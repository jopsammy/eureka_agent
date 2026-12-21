# WP-D · exemption（时间墙特批）契约变更提案 —— s0601 + Geass 待办

- 提出：f34-product-wiring / W1-G4 叶（Madoka 时间墙特批 + grant ledger）
- 状态：**未合入**。`public/**` 本叶未写；本文件交主线程 / Geass 走 s0601。
- 关联实现：`modules/模块0_核适配层/time_wall_grant.py`（新）、
  `modules/模块0_核适配层/u0_governance_consumer.py`（exemption 受理/裁决/发 grant）、
  `modules/模块3_控制面闸门/madoka_orchestrator.py`（grant 分流）、
  `modules/模块3_控制面闸门/submission_store.py`（grant_issued 终态事件）。
- 依据：`.trae/specs/f34-product-wiring/spec.md` §5.1 / §7 红线 1；
  `test_reports/f34_product_wiring/DESIGN_RECON.md` §1.4 / §3 WP-D。

---

## 1. 变更对象与版本

| 项 | 值 |
|---|---|
| 文件 | `public/config_template/governance_submission.schema.json` |
| 版本 | `2.1.0` → `2.2.0`（MINOR，纯新增可选值/可选字段，向后兼容） |
| 类型 | 数据/配置契约（新增 `submission_type=exemption` + `exemption` payload） |
| 变更原因 | F34 WP-D：审批式时间墙破墙；申请值与裁决值分离，执行器只认 grant |
| 影响面 | 治理上交 tool（产品侧 `builtin_tools.py`，G3 写面）、consumer、f34 守卫、builtin bash/shell 墙 |

---

## 2. 精确 diff（unified，供 Geass 应用）

```diff
--- a/public/config_template/governance_submission.schema.json
+++ b/public/config_template/governance_submission.schema.json
@@ -2,7 +2,7 @@
   "$schema": "http://json-schema.org/draft-07/schema#",
   "$id": "https://eureka.agent/public/config_template/governance_submission.schema.json",
   "title": "治理上交信封 DSL",
-  "description": "治理上交（governance submission）的统一信封 schema——... @version 2.1.0（MINOR，2026-09-29 D12 裁决 E22 落地：submission_type 枚举新增 advisory 咨询型 + advisory.bind_agent 可选单值绑定 + skip_human_review 免裁决通路标志；经 s0601 适配，人类 D12 卡面 + T9 预授权）。@version 2.0.0（MAJOR，2026-08-27：submission_type 枚举 gn004→GN-004，三族标准名统一）。信封字段统一承载两类上交通用信息；核心三字段（what/why/excluded_alternatives）为 agent 必须思考表达的最小集，其余由 Madoka 系统推导（timestamp/status 等）。",
+  "description": "治理上交（governance submission）的统一信封 schema——... @version 2.2.0（MINOR，2026-12-02 F34 WP-D：submission_type 枚举新增 exemption 时间墙特批 + exemption payload；批准后由 Madoka 发放 grant，执行器只认 grant；经 s0601 适配）。@version 2.1.0（MINOR，2026-09-29 D12 裁决 E22 落地：advisory 咨询型 + advisory.bind_agent 可选绑值 + skip_human_review 免裁决通路）。@version 2.0.0（MAJOR，2026-08-27：submission_type 枚举 gn004→GN-004）。信封字段统一承载两类上交通用信息；核心三字段（what/why/excluded_alternatives）为 agent 必须思考表达的最小集，其余由 Madoka 系统推导（timestamp/status 等）。",
@@ properties
-      "enum": ["contract", "anchor", "GN-004", "advisory"],
-      "description": "上交类型：contract（契约变更，批准后 Geass 执行）/ anchor（状态锚点，批准后 Homura 执行）/ GN-004（独立验证，批准后拉起 GN-004 子代理独立验证）/ advisory（咨询型：...）。@version 2.1.0 MINOR（2026-09-29 D12 裁决，经 s0601）：新增第四值 advisory；@version 2.0.0 MAJOR（2026-08-27 三族标准名统一，人类批准 s0601）：枚举值 gn004 → GN-004，下游派发/工具层/账本消费方同步。"
+      "enum": ["contract", "anchor", "GN-004", "advisory", "exemption"],
+      "description": "上交类型：contract（契约变更，批准后 Geass 执行）/ anchor（状态锚点，批准后 Homura 执行）/ GN-004（独立观察，无授权语义）/ advisory（咨询型：悬空仅留痕 / 绑定直拉）/ exemption（时间墙特批：批准后由 Madoka 发放 grant，执行器凭 grant 放行；grant 单次 + 命令指纹 + TTL）。@version 2.2.0 MINOR（2026-12-02 F34 WP-D，经 s0601）：新增第五值 exemption 与 exemption payload；@version 2.1.0 MINOR：新增 advisory；@version 2.0.0 MAJOR：gn004 → GN-004。"
@@ target
     "target": {
       "type": "string",
-      "description": "目标资源：contract 型为契约文件路径（如 public/schema/xxx.json）；anchor 型为 checkpoint_ref（如 S2:步1）。"
+      "description": "目标资源：contract 型为契约文件路径（如 public/schema/xxx.json）；anchor 型为 checkpoint_ref（如 S2:步1）；GN-004 型为待核验产出物路径；advisory 型为咨询主题；exemption 型为时间墙标识（bash / shell / hang，须与 exemption.wall 一致）。"
     },
@@ properties / after advisory block
     "advisory": {
       "$ref": "#/definitions/advisory_payload",
       "description": "咨询型 payload（仅 submission_type=advisory 时使用，可选——悬空形态可整体缺省）。@version 2.1.0 MINOR（2026-09-29 D12 裁决）。"
     },
+    "exemption": {
+      "$ref": "#/definitions/exemption_payload",
+      "description": "时间墙特批 payload（仅 submission_type=exemption 时必填）。@version 2.2.0 MINOR（2026-12-02 F34 WP-D）。"
+    },
@@ skip_human_review description
     "skip_human_review": {
       "type": "boolean",
-      "description": "免裁决通路标志（可选，缺省 false）：true = 本上交统一经 Madoka 编排（校验/留痕/路由）但跳过人类裁决环节，由 Madoka 自动批准并按类型结算（留痕收口或直拉）。硬约束（D12⑤）：submission_type=contract 时携带 true 将被信封校验直接拒绝——契约（Geass）必经人类裁决才能拉起并变更。@version 2.1.0 MINOR（2026-09-29 D12 裁决）。"
+      "description": "免裁决通路标志（可选，缺省 false）：true = 本上交统一经 Madoka 编排（校验/留痕/路由）但跳过人类裁决环节，由 Madoka 自动批准并按类型结算（留痕收口或直拉）。硬约束：submission_type=contract 时携带 true 直接被拒（Geass 必经人类裁决）；submission_type=exemption 时携带 true 也直接被拒（时间墙特批必经人类裁决或由狂奔档档位机制免裁决，不靠信封字段）。@version 2.2.0 MINOR（2026-12-02 F34 WP-D 增 exemption 硬拒）。"
     }
@@ allOf
     {
       "if": {
         "properties": { "submission_type": { "const": "anchor" } },
         "required": ["submission_type"]
       },
       "then": { "required": ["anchor"] }
     },
+    {
+      "if": {
+        "properties": { "submission_type": { "const": "exemption" } },
+        "required": ["submission_type"]
+      },
+      "then": { "required": ["exemption"] }
+    },
     {
       "if": {
         "properties": {
           "submission_type": { "const": "contract" },
           "skip_human_review": { "const": true }
         },
         "required": ["submission_type", "skip_human_review"]
       },
       "then": false
+    },
+    {
+      "if": {
+        "properties": {
+          "submission_type": { "const": "exemption" },
+          "skip_human_review": { "const": true }
+        },
+        "required": ["submission_type", "skip_human_review"]
+      },
+      "then": false
     }
@@ definitions / after advisory_payload
     "advisory_payload": { ... },
+    "exemption_payload": {
+      "type": "object",
+      "additionalProperties": false,
+      "required": ["wall", "timeout_s"],
+      "properties": {
+        "wall": {
+          "type": "string",
+          "enum": ["bash", "shell", "hang"],
+          "description": "时间墙：bash=产品 builtin bash 300s；shell=核 shell timeout；hang=f34 15min 挂起窗口租约。"
+        },
+        "command": {
+          "type": "string",
+          "description": "bash/shell 必填：被批准的命令原文（执行侧用同一字符串重算 sha256 指纹去消费）。hang 可缺省。"
+        },
+        "command_digest": {
+          "type": "string",
+          "pattern": "^[a-f0-9]{64}$",
+          "description": "可选：command 的 sha256 指纹。提供时必须等于 consumer 对 command 的重算值（consumer 业务校验；JSON Schema 无法表达 sha256 一致性）。hang 缺省空串。"
+        },
+        "timeout_s": {
+          "type": "number",
+          "exclusiveMinimum": 0,
+          "description": "批准的执行时长（秒）。执行器持 grant 时采用该值，否则 clamp 默认墙。"
+        },
+        "ttl_ms": {
+          "type": "integer",
+          "minimum": 1,
+          "description": "可选：grant 从发放到被消费/续租的有效期（毫秒），缺省 300000（5 分钟）。"
+        },
+        "note": {
+          "type": "string",
+          "description": "可选：审批备注。"
+        }
+      },
+      "allOf": [
+        {
+          "if": {
+            "properties": { "wall": { "enum": ["bash", "shell"] } },
+            "required": ["wall"]
+          },
+          "then": {
+            "required": ["command"],
+            "properties": { "command": { "minLength": 1 } }
+          }
+        }
+      ]
+    }
```

> 说明：上面以省略号压缩未变区段；Geass 合入时以本提案的**新增块**为准，未变区段不动。
> `command_digest` 与 `command` 的 sha256 一致性、`exemption` 与 `target` 一致等
> 属业务级不变量，落 consumer `_validate_exemption_payload`（与规则 3 §五 业务校验
> 同口径），JSON Schema 不重复表达。

---

## 3. CHANGELOG 登记（`public/schema/CHANGELOG.md`）

```
## governance_submission.schema.json 2.2.0 (2026-12-02, MINOR)
- 新增 submission_type 枚举值 exemption（时间墙特批）。
- 新增 exemption payload（wall/command/command_digest/timeout_s/ttl_ms/note）。
- 新增 allOf：exemption 必须携带 exemption；exemption + skip_human_review=true 硬拒。
- 影响：治理上交 tool 枚举、u0_governance_consumer、madoka_orchestrator、
  time_wall_grant、f34 hang 租约、builtin bash/shell 时间墙消费方。
- 变更原因：F34 WP-D 审批式破墙（申请值与裁决值分离，执行器只认 grant）。
- 依据：.trae/specs/f34-product-wiring/spec.md §5.1；DESIGN_RECON §1.4/§3 WP-D。
```

---

## 4. 工具侧变更（G3 写面，本叶不直接改 `builtin_tools.py`）

拓扑 `topology.md §6` 规定 `builtin_tools.py` 单一 owner = G3；本叶只提供精确 patch。

```diff
--- a/modules/模块i_EurekaProkaryon/session/builtin_tools.py
+++ b/modules/模块i_EurekaProkaryon/session/builtin_tools.py
@@ governance_submit description
-                "GN-004（独立观察）/ advisory（咨询裁决）。直接写受保护资源被拒后必须上交，"
+                "GN-004（独立观察）/ advisory（咨询裁决）/ exemption（时间墙特批）。"
+                "直接写受保护资源被拒后必须上交，"
@@ submission_type enum
-                                        "enum": ["contract", "anchor", "GN-004", "advisory"],
+                                        "enum": ["contract", "anchor", "GN-004", "advisory", "exemption"],
@@ target description
-                               "advisory=咨询主题。")},
+                               "advisory=咨询主题；exemption=时间墙标识 bash/shell/hang。")},
@@ after advisory schema
                     "advisory": { ... },
+                    "exemption": {
+                        "type": "object",
+                        "properties": {
+                            "wall": {"type": "string", "enum": ["bash", "shell", "hang"]},
+                            "command": {"type": "string"},
+                            "command_digest": {"type": "string"},
+                            "timeout_s": {"type": "number"},
+                            "ttl_ms": {"type": "integer"},
+                            "note": {"type": "string"},
+                        },
+                        "required": ["wall", "timeout_s"],
+                        "additionalProperties": False,
+                    },
@@ skip_human_review description
-                    "skip_human_review": {"type": "boolean",
-                                          "description": "免裁决通路（anchor/advisory 可用）。"},
+                    "skip_human_review": {"type": "boolean",
+                                          "description": "免裁决通路（anchor/advisory 可用；exemption/contract 禁用）。"},
@@ constant
-GOVERNANCE_SUBMISSION_TYPES = ("contract", "anchor", "GN-004", "advisory")
+GOVERNANCE_SUBMISSION_TYPES = ("contract", "anchor", "GN-004", "advisory", "exemption")
```

> `_run_governance_submit` 为透传，无需改；`GOVERNANCE_KNOWN_STATUSES` 不变
> （exemption 终态仍为 execution_succeeded / rejected，新增的 grant_issued 是**事件**
> 不是事务状态）。

### 4.1 开发侧工具（`.opencode/tool/governance_submit.ts`，非 G4 写面）

开发侧 tool 的 zod schema 同样需补 exemption（否则 dev 会话模型看不到该类型）。
此项不在本叶写面，交主线程 / 对应 owner 处理：

```diff
-      .enum(["contract", "anchor", "GN-004", "advisory"])
+      .enum(["contract", "anchor", "GN-004", "advisory", "exemption"])
@@ description / target / skip_human_review 文案
// target 增：exemption 填时间墙标识 bash/shell/hang
// skip_human_review：exemption 禁用（与 contract 同）
@@ args
+    exemption: EXEMPTION_PAYLOAD.optional().describe("仅 submission_type=exemption 使用"),
```

`EXEMPTION_PAYLOAD` 与 §4 的产品侧对象一致。

---

## 5. 执行侧消费接口（G1/G3 hook，本叶提供接口，不写其文件）

统一 import：`from 模块0_核适配层 import time_wall_grant as twg`。

- **bash 墙（G3，P-D4）**：
  ```python
  dg = twg.command_digest(actual_command)
  grant = twg.consume_grant(session_id=sid, wall=twg.WALL_BASH, command_digest=dg)
  timeout_s = float(grant["timeout_s"]) if grant else 300.0   # 无 grant → clamp
  ```
  消费即失效（单次）；命令不同 → digest 不同 → 命中不到 → clamp。
- **核 shell 墙（G3）**：同上，`wall=twg.WALL_SHELL`（命令为核侧实际 shell 原文；
  指纹口径须与审批时提交的 command 逐字一致）。
- **f34 hang 租约（G1，P-D5）**：
  ```python
  lease = twg.active_grant(session_id=sid, wall=twg.WALL_HANG)
  if lease:
      window_ms = max(default_window_ms, lease["expires_at_ms"] - now_ms())
  # 命令执行侧等待循环内续租；工具死亡/卡死即停租，f34 到点终止：
  twg.renew_grant(session_id=sid, wall=twg.WALL_HANG, command_digest="", ttl_ms=...)
  ```
  注意：hang 的 `command_digest` 约定为空串（key=session+wall+""）；租约不消费。
- **路径键（G2，P-A4）**：`EUREKA_TIME_WALL_GRANT_PATH` 须进
  `guardian_config.instance_guard_env`（full 按实例派生；shared 全局单文件），否则
  full 模式串台。

---

## 6. 测试

- 本叶已产出的单测（开发期直跑；正式复跑由 G6 经唯一入口适配器）：
  - `modules/模块0_核适配层/test_time_wall_grant.py`（10 案）：状态机/单次/过期/
    续租/防伪造/幂等/跨进程锁/重启持久/审计。
  - `modules/模块0_核适配层/test_u0_governance_exemption.py`（9 案）：常规裁决/
    approve→grant/deny→clamp/skip 硬拒/指纹不符拒/狂奔档预授权/幂等/U1 镜像/持久。
  - 红先证：`test_reports/f34_product_wiring/red_first/G4_red_first.py`
    （RED-clamp + RED(旧 schema 拒) + GREEN）。
- 回归（已跑）：`test_e22_consumer_advisory` / `test_submission_store*` /
  `test_madoka_orchestrator` 44 passed；`test_u0_governance_submission` 57 passed。
- s0601 合入后应补：schema 正/反样例双通过（合法 exemption 过、缺 exemption/
  skip=true/非法 wall 拒），与 consumer 业务校验对齐；契约测试按 rules-3 §五。

---

## 7. 回退

- 关闭 exemption：consumer 仅需回退 `submit_governance` 的 exemption 分支与
  `resolve_submission_decision` 的 `_resolve_exemption_decision` 分支（或加
  `EUREKA_TIME_WALL_EXEMPTION_ENABLED=0` 开关），执行侧回 `hangWindow` 自填 + N7。
- 公共 schema 未合入前：exemption 在 consumer 内由 `_validate_exemption_payload`
  承接；schema 合入后二者语义须一致（本提案即对齐源）。
- grant ledger 可独立回退：执行侧不再调用 `consume_grant/active_grant` 即回到
  「一律 clamp 默认墙」现状；`time_wall_grant.py` 无副作用残留。
```
