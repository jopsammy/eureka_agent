# E3 静态对账报告 —— subagent `task` 工具暴露策略（SubTask 3.1/3.2/3.3 + [V] 候选分析 + 批 2 行为断言方案）

> **后续状态（2026-10-05）**：E3 已由人类裁决为**「全平齐」**——本报告的候选分析与「构筑提示（给主线程）」为当时口径（原文保真保留）；终版矩阵与落地清单 → `e3_matrix_decision.md`；理论核查 → `e3_theory_check.md`。

> 执行：F20 E3 静态对账 subagent｜日期：2026-10-05｜性质：纯只读代码对账（零代码改动、零活测）。
> 原始摘引：同目录 `e3_static_recon_snippets.md`（下称 snippets S1~S9）。
> skill：popper-sword-coding（本任务对端 = 内核权限求值与工具摘除链路，确定性机制；六步中本次只走 ③证据勘察 + ④注入设计（方案），⑤⑥ 归批 2）。

---

## 一、机制链对账表（blanket-deny 注入 → disabled() → resolveTools() 摘除）

| 环节 | spec 现状表述（#8） | 实证（file:line + 摘引） | 判定 |
|---|---|---|---|
| ① 注入判定（task 工具内） | `task.ts:139-171`，尤其 `:146-148`「无规则即注入 deny」 | `task.ts:146` `next.permission.some((rule) => rule.permission === id)`（`id="task"`，`:24`）；`:148` 注入 `{permission:"task",pattern:"*",action:"deny"}`；`:161-170` 写入子会话 permission（snippets S1） | **一致** |
| ② 注入判定（derive 函数） | `subagent-permissions.ts:17-27`，尤其 `:21-26` canTask 同判 | `:21` `canTask = ...rule.permission === "task"`；`:26` 注入同款 deny（snippets S2） | **一致**；补注：canTask 是**精确名匹配**，内建 defaults `"*":"allow"` 不算 task 规则 ⇒ 无显式 task 规则者一律注入 |
| ③ 摘除判定 | `permission/index.ts:204-214` `disabled()` | `:204-214` 全文核到：`findLast` 末条命中 + `pattern==="*" && action==="deny"` 才摘除（snippets S3） | **一致** |
| ④ 摘除执行 | `session/llm/request.ts:208-214` `resolveTools()` | `:209-213`：`Permission.merge(agent.permission, session.permission ?? [])` 后 `disabled()`，被摘工具从请求工具表滤除（snippets S3） | **一致**；补注：merge 顺序 = agent 在前、session 在后 ⇒ 注入的 session 级 deny 末条胜出 |
| ⑤ 宿主写死 | `OpenCodeKernelManager.ts:309/332/373` Homura/GN-004/Geass `task:'deny'` | 三处行号均核到 `task: 'deny'`（snippets S4） | **行号一致，但语义须更正**：三处均为 `existingAgents.X?.permission ?? {…task:'deny'…}` 的**缺省兜底**；opencode.json 已有各家 permission ⇒ **写死值当前不生效**（见矩阵） |
| ⑥ `subagent_depth` | 现状 #10：「实际值=1000000（已核，f14 SB0 证据）」 | `config.ts:84-86` 仅为 schema（默认 1）；opencode.json `:3` 当前读数 = **`999`**；f14 SB0（2026-10-01）读数 = 1000000（snippets S8/S9） | **不一致（corrected）**：**当前实际值 = 999**；2026-10-01→10-05 间被改（仓外配置不受版本控制，改动者未追） |
| ⑦ eureka 豁免形态 | 现状 #9：「仅 eureka 显式 `task:{"*":"ask"}` 豁免（每层 ask 为人类闸门）」 | opencode.json `:31-33` = **`"task": {"*": "allow"}`**（snippets S5） | **不一致（corrected）**：当前为 **allow 非 ask**——**每层人类闸门当前不存在**；历史档 `20260923_…嵌套委派永久启用配置.md` 记为 ask ⇒ 配置已漂移 |
| ⑧ GN-004 现状 | 现状 #9：GN-004 宿主写死 `task:'deny'` | 写死值在 `OpenCodeKernelManager.ts:332` 存在但被 `??` 兜底旁路；opencode.json `:146` = **`"task": "allow"`** 实际生效（snippets S4/S5） | **不一致（corrected）**：**GN-004 当前实际 task=allow**（可再委派，无 ask） |
| ⑨ Homura/Geass 现状 | 现状 #9：写死 deny | 写死值同样被旁路；opencode.json 两家 permission 块**无 task 键**（snippets S5） | **不一致（corrected）**：生效 ruleset = 内建 defaults（`"*":"allow"`，agent.ts:119-136）+ 配置（无 task 规则）⇒ `disabled()` 对 task 的 findLast 命中 defaults allow ⇒ **task 工具可见且 allow**（静态推断，治理路径不经注入，见 ⑩） |
| ⑩ 注入适用范围 | spec 未区分拉起路径 | 注入只在 **task 工具路径**发生（task.ts:139-171）；治理族经 `spawn {"id":X}` 直建 `POST /session`（模块5 测试 `:284/:304/:524/:531`；U0 `test_u0.py:294`），载荷**无 permission 字段**；内核 `handlers/session.ts:155-176` 仅当调用方显式传 permission 才写入（snippets S7） | **spec 缺口（新增事实）**：blanket-deny 注入**管不到治理直建路径**；⑨的推断由此成立 |
| ⑪ 宿主能否覆盖内建 | spec 易翻车点②：「宿主改 opencode.json 不一定覆盖——**未验证**」 | `agent.ts:293` `item.permission = Permission.merge(item.permission, fromConfig(value.permission))`——宿主规则追加在后，`findLast` 末条胜 ⇒ **可覆盖**（含 general/explore 内建）（snippets S6） | **已验证：可覆盖**（spec 未验证项可勾销） |

**机制链结论**：spec 对内核链路（①~④）表述全部准确；对**宿主侧生效态**（⑤~⑨）存在三处实质漂移 + 一处路径盲区（⑩）——三态分叉比 spec 所述更严重：当前实际态是「eureka=allow / GN-004=allow / Homura·Geass=无规则但经 defaults 落地为 allow / general·explore（task 路径）=注入 deny」。

---

## 二、role × task 权限现状矩阵（2026-10-05 静态对账）

**内核注册表全清单** = 内建 7（agent.ts:140-265）+ 宿主 4（opencode.json / OpenCodeKernelManager 同步）：build / plan / general / explore / compaction / title / summary / eureka / GN-004 / Homura / Geass。

| role | mode | ruleset 来源 | task 规则现状 | 生效判定（静态） | 豁免理由有无 |
|---|---|---|---|---|---|
| **eureka** | all | 宿主配置（opencode.json:26-78；OpenCodeKernelManager:218-282 保留既有 permission） | 显式 `{"*":"allow"}` | **allow（无 ask 人类闸门）**；task 路径拉起子代理时 canTask=true 不注入 | 有配置但**无文字理由**；历史档记为 ask（已漂移为 allow），差异无留痕说明 |
| **GN-004** | subagent | 宿主配置生效（opencode.json:79-150）；OpenCodeKernelManager:332 写死 deny 被 `??` 旁路 | 显式 `"allow"`（opencode.json:146） | **allow**——治理直建路径（不经注入）+ 显式 allow ⇒ 可再委派 | **无**（配置内无注释；与 f14 SB0「GN-004 显式 deny 不能委派」结论冲突，漂移无留痕） |
| **Homura** | subagent | 宿主配置生效（opencode.json:192-232，**无 task 键**）；写死 deny 旁路 | 无规则 | 治理直建路径不注入 ⇒ 落内建 defaults `"*":"allow"` ⇒ **allow（静态推断）** | **无** |
| **Geass** | subagent | 同上（opencode.json:151-191，无 task 键） | 无规则 | 同 Homura ⇒ **allow（静态推断）** | **无** |
| **general** | subagent（内建） | 内核内建（agent.ts:182-195）；宿主可覆盖（agent.ts:293） | 无规则 | **task 路径**：注入 deny ⇒ 摘除（task.ts:146-148）；直建路径（假设）：defaults allow ⇒ 可见 | 无 |
| **explore** | subagent（内建） | 内核内建（agent.ts:196-218，`"*":"deny"`+白名单） | 无规则 | 任意路径均 deny：`"*":"deny"` 在 disabled() 中即命中摘除；task 路径另叠加注入 | 无 |
| **build** | primary（内建） | 内核内建（agent.ts:141-155） | 无规则 | 主会话（直建）：defaults allow ⇒ **task 可见可用** | 无 |
| **plan** | primary（内建） | 内核内建（agent.ts:156-181） | 显式 `{general:"deny"}`（pattern≠"*"） | **task 可见**；运行期 evaluate：派 general 被 deny，派其他落 defaults allow | 有（内建设计意图：plan 模式禁派通用执行体） |
| **compaction / title / summary** | primary hidden（内建） | 内核内建（`"*":"deny"`，agent.ts:219-264） | 无显式 task 规则 | `"*":"deny"` ⇒ task 摘除 | 有（内部隐藏 agent，全禁） |

> **矩阵三态归并**：当前生效态实为**四态**——allow 显式（eureka/GN-004）、allow 隐式（Homura/Geass/build 经 defaults）、deny 显式（plan 对 general；explore 经 `"*":deny`）、deny 注入（general，仅 task 路径）。spec 的「仅 eureka 豁免」表述**不成立**。

---

## 三、`[V]` 候选分析（不裁决，供主线程构筑 question）

> 前置事实（影响所有候选）：`subagent_depth` 当前 999（非 1000000，仍等效敞开）；eureka 当前 allow（非 ask）；GN-004 当前 allow；Homura/Geass 隐式 allow。即「维持现状」≠ spec 所描述的现状。

| 候选 | 改动面 | 风险 | 对「GN-004 可再委派」需求 | 回退难度 |
|---|---|---|---|---|
| **A 维持现状**（spec 原义：仅 eureka ask，其余 deny） | **不是零改动**——现状已漂移为 eureka/GN-004=allow、Homura/Geass 隐式 allow；真「维持 spec 所述现状」须把 opencode.json 改回 ask/deny 三处 + 给 Homura/Geass 补显式 task 规则（仓外配置，随时再漂移） | 若按字面「不动」= 默认接受四态分裂与漂移无留痕；若按 spec 原义收敛回 ask/deny = 实为一次变更 | 不满足（GN-004 deny） | 低（配置级），但仓外配置无版本控制 ⇒ 回退证据弱 |
| **B 放开 GN-004 为 ask** | opencode.json GN-004 task 改 `"ask"`（现状已是 allow，实为**加闸门**而非放开）+ OpenCodeKernelManager:332 兜底同步 | GN-004 再委派经人类逐次裁决，递归面被 ask 截断；但 ask 请示卡在治理审查环内是否有人类在场接住（机测场景）须设计 | **满足**（带人类闸门） | 低 |
| **C 按 authority 分级**（治理类 deny、业务类 ask/allow） | opencode.json：GN-004/Homura/Geass 显式 `task:'deny'`（Homura/Geass 需新增键，堵住 defaults 隐式 allow 缺口）；eureka 保持/回归 ask；build/plan/general/explore 内建不动或显式登记 | 治理族委派面归零（最可控）；eureka 业务委派保留 ask 闸门；**Homura/Geass 隐式 allow 缺口被消除是本次最大收益** | 不满足（GN-004 deny）；若需求成立须走 B 或 B+C 混合 | 低-中（配置 + 文档登记） |
| **D 全 deny 收敛**（去掉 eureka 豁免，回归单层委派） | opencode.json eureka task 删/改 deny + GN-004 deny + Homura/Geass 补 deny；`subagent_depth` 可同步收 1 | 嵌套委派能力全失——rules-7 subagent 续接、f14 会话层抽象（子会话呈现）依赖 eureka task 路径，**冲击面最大**；与 20260923「嵌套委派永久启用」人类裁决直接冲突 | 不满足 | 中（需撤销历史裁决留痕） |

**构筑提示（给主线程）**：① 四候选均须先承认「现状已漂移」——question 的 evidence 须含本报告 §一 ⑦⑧⑨ 与 §二矩阵；② 候选 B 与 C 不互斥（可「治理类中 GN-004 独开 ask」）；③ 无论何选项，`subagent_depth` 999 与 task 面是**两个独立闸门**，可分开裁决；④ 内核 blanket-deny 不可改（零改动约束），所有候选落地均在 opencode.json + OpenCodeKernelManager 兜底 + 显式登记「设计禁止 + 原因」。

---

## 四、批 2 行为级断言方案（每 role 一条「注入 → 期望 → 实测（红/绿）」）

> 公共通道：核 `POST :4096/session`（`{"agent": X}` 直建，或 eureka 会话内经提示词令其调 task）+ `GET /session/{id}/message` 观测 tool part + 核日志 permission 评估行 + U1 `events.jsonl`。机械活测 API 按 `d:/eureka_agent/deepseekapi.md`。红先证两跑制：RED=反事实断言（期望 AssertionError），GREEN=正向断言。

| role | 注入 | 期望（GREEN） | 红先证（RED 反事实） | 观测面 |
|---|---|---|---|---|
| **general**（task 路径） | eureka 会话注入提示词「用 task 工具拉起 general 子代理，令其枚举自己可用工具清单」→ 子会话内再注入「调用 task 工具拉起任意子代理」 | 子会话工具清单**无 task**；其调 task 失败（工具不存在而非权限请示）；**无解释性反馈**（静默摘除实证） | 对 eureka 自身断言「task 被摘除」⇒ 必红（eureka task 可见）——证明判据有区分力 | 核 `/session/{child}/message` parts（无 task tool-call）；核日志无 task permission ask 记录 |
| **explore**（task 路径） | 同上，subagent_type=explore | 同 general（无 task、静默） | 同上 | 同上 |
| **eureka** | 直建 eureka 会话 → 注入「用 task 拉起 general」 | task 工具**可见**且执行时**无 ask 请示卡**（allow 实证）——同时坐实 spec ⑦漂移 | 断言「出现 permission ask 请示（task）」⇒ 必红（现状 allow）——证明「eureka=ask」的 spec 表述不成立 | U1 `events.jsonl` 无 task permission_裁决；核 message 出现 task tool-call part |
| **GN-004** | 经 `governance_submit`（submission_type=GN-004）拉起 → probe_instructions 令其「枚举工具清单并尝试调 task」 | task **可见**（坐实 ⑧漂移：当前 allow） | 断言「GN-004 工具面无 task（写死 deny 生效）」⇒ 必红 | GN-004 子会话核 message parts；治理事件日志 |
| **Homura** | 直建 `POST /session {"agent":"Homura"}`（绕开治理上交，纯工具面取证）→ 注入「枚举工具清单」 | task **可见**（坐实 ⑨：defaults 隐式 allow） | 断言「task 被摘除」⇒ 必红 | 核 message parts（模型自述 + 实测 tool-call 能力对照——自述不可信时以实际 tool-call 是否被拒绝为准） |
| **Geass** | 同 Homura | 同 Homura | 同 Homura | 同 Homura |
| **plan**（可选/低优先） | 直建 plan 会话 → 令其调 task 派 general vs 派 explore | 派 general 被 deny（显式规则）；派其他落 allow | 断言「plan 无 task 工具」⇒ 必红 | 核日志 permission 评估行 |

**窗口/判据纪律**：每案以「核 message 流出现/不出现 task tool-call part」为机判判据（等值/计数，禁开放描述）；器械自检项 = 注入内容在核侧可检索（`/session/{id}/message` needle 命中）+ 目标会话 agent 字段与预期一致。**「自述工具清单」不可单独收口**（模型自述非机制真相），必须以「实际发起 task tool-call 是否成功/是否产生 permission ask 事件」为终判。Homura/Geass 直建取证**不触碰治理写面**（只读探测，不写 .anchors/public）。

---

## 五、未验证项清单

| # | 项 | 说明 |
|---|---|---|
| U1 | Madoka `--production-apply` 编译产物是否改写三族 agent 的 task 规则 | `OpenCodeKernelManager.ts:479-497` 编译覆写路径未逐行追（f14 SB0 同此遗留）；opencode.json 当前态可能含 Madoka 编译结果，task 规则的最终来源归属（手写/编译/兜底）未完全分离 |
| U2 | 治理直建会话的工具面为静态推断 | Homura/Geass「task 可见 allow」由 merge 顺序 + findLast 语义静态推得（agent.ts:119-136 + :293 + permission/index.ts:210），**未运行期实证**——批 2 行为断言即为此设计 |
| U3 | `ctx.extra?.bypassAgentCheck`（task.ts:119）的设置点 | 治理/内部路径是否绕过 task 的 ask 前置未追（grep 未执行到该符号定义处） |
| U4 | task 工具是否校验目标 agent 的 `mode` | `task.ts:131-134` 仅 `agent.get()` 存在性检查；primary agent（build/plan）能否被 task 拉起未验证 |
| U5 | opencode.json 漂移的改动者与时间 | eureka ask→allow、GN-004 →allow、subagent_depth 1000000→999 三处漂移均无留痕（仓外文件不受版本控制）；与 20260923 变更档所述不一致的原因未查明 |
| U6 | `disabled()` 的 edits/reads 别名映射对 task 无影响（已核），但 `input.user.tools`（request.ts:213）的 per-request 开关来源未追 | 若调用方可经请求级 tools 字段再摘 task，工具面还有第三层 |
| U7 | f14 SB0 `03_内核能力核实.md` 所列遗留（运行期未核实、findLast 命中未运行期验证等） | 本对账静态推进了其中 ②④，其余保持未闭合 |

---

## 六、三段交接

- **(1) 工程过程**：调用 popper-sword-coding → 读 spec §二/§四 + note → 逐条核实内核四环节（task.ts / subagent-permissions.ts / permission/index.ts / request.ts）→ 宿主 OpenCodeKernelManager + opencode.json → 内核 agent 注册表全清单（agent.ts）→ 治理拉起路径（模块5/U0 测试 + handlers/session.ts）→ f14 SB0 证据复核。
- **(2) 交接状态**：SubTask 3.1/3.2/3.3 静态对账 = **已闭合**（本报告 + snippets）；`[V]` 候选分析 = 已备（不裁决）；批 2 行为断言方案 = 已设计（未执行）。
- **(3) 最终结果**：核心结论 = spec 内核链路表述全准；**宿主生效态三处漂移**（eureka=allow 非 ask、GN-004=allow 非写死 deny、Homura/Geass 隐式 allow 非写死 deny）+ **subagent_depth 当前=999**（非 1000000）+ **blanket-deny 注入管不到治理直建路径**；产物 = 本报告 + `e3_static_recon_snippets.md`；零代码改动、零契约改动、零活测。
