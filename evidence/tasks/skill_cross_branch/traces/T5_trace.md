# T5（E2）执行追踪 —— references 五件套

> 支线：F22 跨支线协同纪律（Skill `cross-branch-coordination`）· 批 2 · Task T5（E2）
> 执行者：隔离上下文 subagent（本任务不派生下级 subagent）
> 日期：2026-10-07

---

## ① Skill 工具调用记录（⚑M1）

| 项 | 内容 |
|---|---|
| name | `acp-skill-creator-6-1` |
| 调用方式 | Skill 工具显式调用（参数 `name='acp-skill-creator-6-1'`） |
| 结果 | **成功**——返回 skill_content（Hard Rules / Core Loop / Canvas 硬规则 / Workflow / 能力索引表） |
| base directory | `D:\eureka_agent\.opencode\skills\acp-skill-creator-6-1` |
| 执行到的步骤 | 本次只执行其 Action Flow 的【**结构 → 实现 → 冒烟自检**】段：<br>1. **结构**——按其文件结构规范（`references/` 目录 + 分件命名）确定 E2 五件命名与落位（`references/01~05_*.md`）；<br>2. **实现**——五件逐段对照设计稿 v2 对应部搬入（第二/三/四/六部 + 附录 A/B）；<br>3. **冒烟自检（本批口径）**——机械逐行比对（非空行全等，0 diff）＋ 行数统计 ＋ 章节完整性抽查 ＋ 附录完整性抽查（证据见 ④ 节比对结果）。 |
| 未执行（归后续 task） | 触发评测（T8/E3）、打包（T13/E6）。「Plan → user confirm」已由 F22 CP1 人类批准替代（任务书明示），未再拉起人类确认。 |

---

## ② 读过的文件清单

| # | 文件 | 行数 | 读法 |
|---|---|---|---|
| 1 | `D:\eureka_agent\.trae\documents\20261007_模块0_跨支线协同纪律skill设计.md`（设计稿 v2·冻结只读） | 636 | 全文（两段读完：1-581 / 582-636） |
| 2 | `D:\eureka_agent\.trae\documents\20261007_模块0_F20F19_终止语义与集群事件架构协同.md`（金标准实例·只读） | 795 | 全文（两段读完：1-501 / 502-795） |
| 3 | `D:\eureka_agent\.trae\specs\f22-cross-branch-coordination\spec.md`（只读） | 478 | 全文 |
| 4 | `D:\eureka_agent\.trae\specs\f22-cross-branch-coordination\checklist.md`（只读） | 127 | 全文 |
| 5 | `.opencode\skills\acp-skill-creator-6-1\SKILL.md`（经 Skill 工具注入） | — | skill_content 载入 |

---

## ③ 写出的五件路径 + 各件行数

| # | 路径 | 行数（总行） |
|---|---|---|
| 1 | `D:\eureka_agent\.opencode\skills\cross-branch-coordination\references\01_protocol.md` | 183 |
| 2 | `D:\eureka_agent\.opencode\skills\cross-branch-coordination\references\02_cluster-playbook.md` | 70 |
| 3 | `D:\eureka_agent\.opencode\skills\cross-branch-coordination\references\03_anchor-template.md` | 71 |
| 4 | `D:\eureka_agent\.opencode\skills\cross-branch-coordination\references\04_stress-test.md` | 105 |
| 5 | `D:\eureka_agent\.opencode\skills\cross-branch-coordination\references\05_case-replay-F20F19.md` | 76 |

目录创建：`.opencode\skills\cross-branch-coordination\references\`（原不存在，本 task 新建；`SKILL.md` / `skill-canvas.md` 归 T4，未触碰）。

---

## ④ 对照表：每件 ↔ 设计稿 v2 对应部/章节号（含机械比对结果）

**机械比对方法**：提取设计稿 v2 对应部行区间 → 去掉空行 → 与所写文件自「第 N 部」标题起的内容去空行后逐行 `.Trim()` 比对。结果：

| 文件 | 设计稿 v2 对应部 | 章节号 | 搬入方式 | 机械比对结果 |
|---|---|---|---|---|
| `01_protocol.md` | 第二部 协议（行为级完整规范） | §2.1~§2.11（含六角色 / 四产物 / 协同通知 / 九步主流程 / 十条不变量 / 六张行为卡 / 直接回复出口 / 失败路径 13 条 / 上级阻塞 B1~B5+R1~R8 / 多支线 / 边界与非目标） | 全文逐段搬入 ＋ 文首关系说明（最小衔接语） | 非空行 **134/134**，**diff=0** |
| `02_cluster-playbook.md` | 第三部 集群复杂协同预判（行为级） | §3.1~§3.8（多 episode 并发与冻结叠加 / 嵌套协同 / 冻结层级化与最小化 / 循环等待与死锁 / 优先级与抢占 / 支线动态变化 / 信号卫生 / 规模验收线 S1~S6） | 全文逐段搬入 ＋ 文首关系说明 | 非空行 **46/46**，**diff=0** |
| `03_anchor-template.md` | 第四部 协同锚点文档规范 | §4.1~§4.4（完整模板 / 写作七条 / 生命周期 / 命名与归档） | 全文逐段搬入 ＋ 文首关系说明 | 非空行 **52/52**，**diff=0** |
| `04_stress-test.md` | 第六部 压力测试方案（波普尔之剑级） | §6.1~§6.7（双目标与原则 / 环境与实例构造 / 用例族 T1~T5 / 观测与器械自检 / 判据与验收 / 编排预算与证据落点 / 与仓内测试纪律关系） | 全文逐段搬入 ＋ 文首关系说明 | 非空行 **73/73**，**diff=0** |
| `05_case-replay-F20F19.md` | 附录 A（证据索引）＋ B（术语表）＋ F20F19 实例（§一~§十一） | 附录 A/B；实例 §一~§十一 | 附录 A/B **完整搬入**；实例按「**摘编 + 索引**」口径（背景与奠基指令 / 八断面回放表 / 各环产物对照表含章节指针），不逐字全抄 | 附录完整性抽查通过（A/B 标题、人类奠基指令原文、v1 快照 SHA256、阻塞穿透等术语条目、F20 会话 ID 均在场） |

**自检补充**：① 四部比对命令（PowerShell，UTF-8）复算可重跑；② 01~04 表格与判据编号（I-1~I-10 / B1~B5 / R1~R8 / S1~S6 / T1-a~T5 / Q 编号等）均保持原结构完整搬入；③ 新增内容仅限各件文首「本文件与 SKILL.md 的关系」＋「来源」两行最小衔接语，未发明新条款；④ 行为级红线自查：搬入文本中的 schema/引擎/自动判定词仅出现在**设计稿原文的否定语境**（如 §1.5 引用、§6.1「不用机械夹具mock协议」），无新增机械语义。

**K2 对照结论**：五件与设计稿 v2 对应部逐段对照无遗漏、无自造条款（05 按摘编口径，允许实例名与环境词，未把案例细节写成规范条款）。

---

## ⑤ 给 T11 的修订提议（单列；均未擅改，供迭代决策）

1. **02 文件保留的批准前时点语言**：设计稿第三部开头 blockquote 原文「**本部的每一条都是待批准后进入技能正文的规范**」——设计稿已于 2026-10-07 获批，该句为批准前时点语言。按 K2「逐段搬入、无自造条款」纪律**原文保真保留**；建议 T11 迭代时评估：加一句最小注记（如「已于 2026-10-07 批准」）或维持原样（原文保真优先）。
2. **附录 C（版本记录）未搬入 05**：任务口径为「附录 A + B 完整搬入」，C 属设计沿革信息未搬；若 T11 认为版本沿革对案例素材有价值，可评估增补（低优先，不阻塞）。
3. **05 摘编粒度**：八断面表与产物对照表为任务书指定摘编口径；T9/E4 金标准回放若需要更细的逐条映射（如实例 §9.3 修正 1/2/3 逐条 → 角色行为卡对照），建议在 `test_reports/skill_cross_branch/rolewalk/**` 单独扩展，不改 05 的摘编定位。

---

## ⑥ 隔离与边界合规声明

- 写面仅限：`references/01~05_*.md` 五件 ＋ 本 trace（`test_reports\skill_cross_branch\traces\T5_trace.md`）。
- 未写：`public/**`、`.anchors/**`、`sandbox/**`、`.trae/**`、其它 skill 目录、`SKILL.md` / `skill-canvas.md`（归 T4）。
- 未修改：note / spec / 设计稿 v2 / F20F19 实例（全部只读）。
- 未派生下级 subagent；未做进程操作。
