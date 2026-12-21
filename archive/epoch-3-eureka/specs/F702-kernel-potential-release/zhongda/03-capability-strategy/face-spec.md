# 面-C · 能力内建与子代理面 · face-spec（定形面，派生）

> **派生**：派生自 F702 v2.2 spec（§二 J2/J4、§三 FC2(B2/B4/B5/B6/B7)、§七红线、§2.1 V3/V4）。

## 一、契约 7 项（P4 派生）

| 项 | 内容 |
|---|---|
| **角色 / 边界** | 面-C leader 门后落地内建工具与子代理治理。**可写白名单**：`session/builtin_tools.py`（T-builtin）、`u0_subagent_batch.py`（T-batch）、`u0_task_subagent_synthesizer.py`/`u0_capability_ledger.py`（T-synth）、治理三族配置（T-govern，仅审计）、`public/schema` `subagent_limits`（B5 若改，经 Geass s0601）。**禁写**：`session/execution.py`/`config.py`/`tool_intent.py`/`aep/**`（面-B 全段）、`u0_http_bridge.py`/`u0_kernel_adapter.py`/cherry-main（面-B）、cherry-renderer（面-D）、module12（面-E）、public 直改。 |
| **交付物** | B2 任意命令可执行无审批门 + public 写 OS 拒绝；B4 孤儿=0；B5 深度=契约；B6 task 默认异步 + 同步开关（V4=B）；B7 parentID 结构化四类入账。 |
| **消费者** | 面-B（B8 tool_intent 消费 深度/异步 接口）、面-E（测量）、主线程（G2）、模块12（身份/集群树经 B7）。 |
| **验收（面闭合判据）** | 原子全闭合 AND 接口按版本交付（shell 策略 / 深度契约 / 异步开关 / 身份判据）。原子 = FC2 的 B2/B4/B5/B6/B7。 |
| **失败回退** | B2→事故暂停 shell（需人类确认），public 只读仍 OS 保证；B5→默认值；B6→默认臂异常切同步开关；B7→title 正则兜底。 |
| **拓扑依赖** | 上游：门 + 面-B 的 B1「安全阀基线」（接口，非写面）+ A3（builtin 与 A 组文件级隔离）。面内：T-builtin B2→B4→B5；T-synth B6→B7。跨面（接口）：面-B B8 消费深度/异步契约。下游：面-B（B8）、面-D、面-E。 |
| **成本窗口** | B2/B4/B5/B6/B7 聚合 ≈1.2 活日；单案 ≤120s、整轮 ≤300s、avail≥6144MB、RSS≤1GB。 |

## 二、面不变量

- **INV-C-1（D3/V3 冻结：完整开放 shell）**：任意命令可执行，不设审批门/沙箱/逃逸防护。**`public/` 保护（人类 2026-11-26 裁决细化）**：**不靠 OS 硬只读封死所有路**；而是**工具层写入无效 + 拒绝 + 可行动反馈「受保护契约目录，须经 Geass（s0601）」——指明正路**，非命令解析式拦截。`write` 工具对非 Geass 写 `public/**` 即返回 `path_not_allowed` + 引导（证据 `test_governance_file_tools.py::test_public_write_rejected_guides_to_geass`；`bash` 全开、不在此封堵——设计预期「明确指出正路，非彻底封死」）。
- **INV-C-2（V4=B：默认异步 + 同步开关）**：默认臂父 worker 释放、fan-out>1、无 ≤600s 同步阻塞；开关臂与现状一致；迁移/回滚证据齐。
- **INV-C-3（身份结构化）**：子会话以 parentID 结构化判据识别（title 正则降兜底）；fork/branch/compact/spawn 四类入账。
- **INV-C-4（深度契约一致）**：实际深度=契约 maxDepth（public 默认 0 vs 核默认 2 漂移消除）。

## 三、面闭合判据（FC(S_f) ∪ 面级）

- 原子：FC2 的 B2/B4/B5/B6/B7（开放 shell + public OS 只读；孤儿中断；深度一致；异步双路径；结构化身份）。
- 面级：**原子全闭合 AND 接口按版本交付（shell 策略 / 深度契约 / 异步开关）**。

## 四、面接口契约

| 接口 | 提供方 | 消费方 | 版本 / 冻结 |
|---|---|---|---|
| 安全阀基线（B1） | 面-B | 面-C（B2 前置） | 基线冻结（B2 接口，TBD@gate） |
| 深度契约 maxDepth（B5） | 面-C | 面-B（B8）/ 模块12 | 若改 public limits → s0601 |
| 异步开关（B6） | 面-C | 面-B（B8）/ 面-E | V4 已裁 B |
| 身份判据（B7） | 面-C | 模块12（集群树） | 结构化判据 |

## 五、面红线

- shell 不设审批门/沙箱；`public/` 保护 = 工具层写入拒绝 + 引导「经 Geass(s0601)」（**人类 2026-11-26 裁决：非 OS 硬只读封死，而是指明正路**；J4/V3 细化）。
- 安全阀不得表述为「轮次上限」；硬截断是旧假设（J2）。
- 不直改 public（B5 改 limits 走 s0601）。
- 同文件严格串行（T-builtin / T-batch / T-synth 固定序）；不碰 execution.py。
- `BLOCKED/UNDECIDABLE` 不得写成 PASS。

## 六、面人裁点（真 `[V]`）

- **V3（完整开放 shell）** 已裁（2026-11-19）——事故回退暂停 shell 须人类确认。
- **V4（默认异步 B）** 已裁——默认臂异常切开关不需人裁。
- **B5 若改 public limits** → 走 s0601 + Geass。
- **G08 命令类型 ≥2 独立闭包** → B2 叶可再拆（登记 task_id，不人裁）。

## 七、三段交接（强制）

- **(1) 工程过程**：派生自 spec §二/§三/§七/§2.1 + topology §一 L2-2/§六 + tasks + checklist FC2。
- **(2) 交接状态**：**门 OPEN（2026-11-25）**；2026-11-26 v3——B2/B4/B5/B6/B7 `已闭合（全栈 live PASS）`（残余登记）；public 保护按人类 2026-11-26 裁决=工具层拒绝+引导 Geass(s0601)（非 OS）。
- **(3) 最终结果**：契约 7 项+不变量+判据+接口+红线+人裁点在案；接续 = 门后 B2（依赖面-B B1）。

## 八、变更区（append-only）

> v0（2026-11-24）：派生首版。
> v1（2026-11-24）：5 面重构——本面缩为 builtin_tools+子代理（B2/B4/B5/B6/B7）；execution/config/tool_intent/aep 移出至面-B。
> v2（2026-11-26）：人类裁决细化 INV-C-1——public 保护 = 工具层拒绝 + 引导「经 Geass(s0601)」（非 OS 硬只读封死）；B2 public 保护改为工具层可单测判据（OS 前提缺口消解）。
