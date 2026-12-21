# 面-C · 能力内建与子代理面 · INDEX_f（面索引）

> **派生**：派生自 F702 v2.2 四锚（spec §2.1 V3/V4、§二 J2/J4、§三 FC2(B2/B4/B5/B6/B7)；topology §一 L2-2/§三/§四；tasks §一/二；checklist §二）。四锚权威，本件派生。
> **状态灯**：✅ 已收口（人类 2026-11-26 批准；B2/B4/B5/B6/B7 = `已闭合（全栈 live PASS）`；余项转面-B 联审查验收）。
> **写面（文件级）**：`session/builtin_tools.py`、`u0_subagent_batch.py`、`u0_task_subagent_synthesizer.py`、`u0_capability_ledger.py`、治理三族配置（T-govern，仅审计）、`public/schema` `subagent_limits`（B5 若改，经 Geass s0601）。**不含** `session/execution.py`/`config.py`/`tool_intent.py`/`aep/**`（面-B）。

## 一、面名与语义

- **面名**：能力内建与子代理面（Built-in Tools & Subagent Governance）
- **一句话语义**：门后——完整开放 shell（B2）/ 孤儿中断（B4）/ 嵌套深度（B5）/ task 默认异步（B6）/ 结构化身份（B7）。因 execution.py 全段归面-B，本面只承接 builtin_tools + 模块0 子代理三个 u0 文件（保文件级写面不相交）。
- **属流**：Stream B（并行：能力内建）。

## 二、契约摘要（详见 `face-spec.md` 契约 7 项）

- 角色/边界：可写 builtin_tools + u0_subagent_batch/synthesizer/ledger + governance（审计）；禁写 execution/config/tool_intent/aep（面-B）、bridge/adapter/cherry（面-B）、cherry-renderer（面-D）、module12（面-E）、public 直改。
- 交付物：任意命令可执行无审批门 + public 写 OS 拒绝（B2）；孤儿=0（B4）；深度=契约（B5）；task 默认异步+同步开关（B6，V4=B）；parentID 结构化四类入账（B7）。
- 消费者：面-B（B8 tool_intent 消费深度/异步接口）、面-E（测量）、主线程（G2）、模块12（身份/集群树经 B7）。
- 验收：FC2 的 B2/B4/B5/B6/B7。
- 失败回退：B2→事故暂停 shell（需人类确认），public 只读仍 OS；B5→默认值；B6→切同步开关；B7→title 正则兜底。
- 拓扑依赖：门 + 面-B 的 B1「安全阀基线」（接口，非写面）+ A3（builtin 与 A 组文件级隔离）。下游：面-B（B8）、面-D、面-E。
- 成本窗口：2-03 的 B2/B4/B5/B6/B7 聚合（≈1.2 活日）；单案 ≤120s、整轮 ≤300s。

## 三、锚点支线清单（k_f = 2）

| # | 支线 | 一句话 | 归属判据 | 回追指针 |
|---|---|---|---|---|
| ① | 内建工具支线 | B2 开放 shell + B4 孤儿 + B5 深度（builtin_tools） | FC2(B2/B4/B5) | topology §一 L2-2；FOLLOWUP G08/G11/G17 |
| ② | 子代理治理支线 | B6 异步 + B7 身份（batch/synth/ledger） | FC2(B6/B7) | topology §一 L2-2；FOLLOWUP W4-10/W4-08 |

## 四、上游指针 + 版本

- spec §2.1 V3（完整开放 shell + public OS 只读）/ V4（B：默认异步）/ §二 J2；topology §一 L2-2 / §六 T-builtin/T-batch/T-synth/T-govern；tasks P-W3-2..6（B2/B4/B5/B6/B7）；checklist FC2。
- 规划指引 §5 2-03（B2/B4/B5/B6/B7 段）。

## 五、三段交接（强制）

- **(1) 工程过程**：zhongda 切分叶派生；5 面重构后本面 = 原能力面去掉 execution.py 全段（B1/B3/B8/B9→面-B）与 config/tool_intent/aep，仅留 builtin_tools + 子代理模块0（文件级与面-B/C/D/E 不相交）。
- **(2) 交接状态**：**门 OPEN（2026-11-25）**；2026-11-26 v4——B2/B4/B5/B6/B7 代码实现完成、单元绿 + 全栈 live PASS（B2 工具级 public 保护，人类裁决 2026-11-26）；**五点 RED 核心全栈 live 闭合**；面级 CP-C-cap `已闭合（全栈 live PASS，残余登记）`，人类 2026-11-26 已批准收口。
- **(3) 最终结果**：5 件齐；5/5 全栈 live 闭合；接续 = ① 人类签认 ② 残余（B7 精确四类 refine 需 face-B `session_kind` / gov spawn 去重需 governance_consumer；B4 进程崩溃孤儿；B6 async 不回取终文）③ 若需产品全栈 prompt 注入 live 另跑。

## 六、变更区（append-only）

> v0（2026-11-24）：派生首版。
> v1（2026-11-24）：5 面重构——B1/B3/B8/B9 + execution/config/tool_intent/aep 移出至面-B；本面缩为 builtin_tools + 子代理（B2/B4/B5/B6/B7）。
> v2（2026-11-26）：执行断面——两叶并行实现完成、单元绿；live BLOCKED；存在 B2 OS 只读前提缺口 + B7 跨面残差；状态灯 → 执行中。
> v3（2026-11-26）：人类裁决 + 机制级 live——B2/B4/B5/B6 `已闭合（机制级）`、B7 `未闭合`；B5 修嵌套读路径；状态灯 → 执行中（4/5 机制级闭合）。
> v4（2026-11-26）：B7 机制级 live PASS → 5/5 RED 核心机制级闭合；CP-C-cap `已闭合（机制级，残余登记）`；状态灯 → ✅ 机制级闭合（待人类签认）。
> v5（2026-11-26，决定性）：正确 oracle（事件账本）重做全栈真注入 live → B2/B4/B5/B6/B7 **5/5 全栈 PASS**（leader 独立复算 verify_all 五点 PASS:true）；三值升级 `已闭合（全栈 live PASS）`；前版"模型不调工具"假阴性已撤回。
> v6（2026-11-26，收口）：**人类批准面-C 收口（全栈 live PASS）**；余项（B7 R-1-b/R-2 精化 + 两 execution.py 观察项）移面-B 联审查验收（见协同锚点 §十二）；状态灯 → ✅ 已收口。
