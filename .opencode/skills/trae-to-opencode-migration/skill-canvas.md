# skill-canvas：Trae→opencode Skill 迁移（trae-to-opencode-migration）

> **v1（2026-10-05）**：首版。依据 = 根级规范正本 [OPENCODE_MIGRATION.md](file:///d:/eureka_agent/OPENCODE_MIGRATION.md)（§2 工具名唯一权威替换表 + §4 skills 改写规范 + §7 验收标准）；样本 = 2026-10-05 一次性迁移批产出的 27 件 `.opencode/skills/` 改写副本与改写台账。
> **v1.1（2026-10-05）**：**自包含化**（人类澄清：「Skill 本身已自包含所有规则和知识」）——移除对根级 `OPENCODE_MIGRATION.md` 的**运行时依赖**（原「每次运行先读正本」降级为历史溯源，不读取、不作依赖）；运行时唯一执行权威改挂包内 `references/`（mapping-table + update-mode-protocol）。上列 v1 原文保真保留。
> **v1.2（2026-10-05）**：**校验器第二轮校准**（`launch(` 假阳性修复）——硬判收窄为**裸调用**（`(?<![\w.])launch\s*\(`，`x.launch(` 库方法调用不判）；新增**已裁误报通道**（行内 `port-check-waive: <理由>` 降级 waived，不阻断、须留痕）；`--selftest` 补 `library-method-launch-green` / `waive-downgrade` 样例。依据 = 外部迁移批实测假红两例（Playwright `p.chromium.launch(headless=True)`、JS `chromium.launch()`）；留痕 = `.trae/documents/20261005_模块0_迁移校验器误报修复.md`。上列 v1/v1.1 原文保真保留。
> **v1.3（2026-11-07）**：**覆盖扩展**——新增 **rules 1:1 迁移**（仅 `.trae/rules → .opencode/rules`，结构分歧一律停手）、**三个治理 agent**（GN-004 / Geass / Homura）检查与缺失补齐（不覆盖、差异只报告）、**加载通道检查**（`.opencode/opencode.json` 的 `instructions` 缺失须人类授权）、**收尾固定完成文案（内含重启提醒，不得拆分）**；包内新增 `references/agents/` 三份 prompt 副本。依据 = 人类 2026-11-07 裁决 + 变更档 `.trae/documents/20261107_模块0_trae迁移skill增强rules与agents.md`；**`scripts/port_check.py` 不改**（仅文档流程，复用 scan/pair）。上列 v1/v1.1/v1.2 原文保真保留。
> **定位**：把「一次性迁移批」固化为「可复用的转换 Skill」——后续任何**新增 / 更新**的 trae 侧 skill，都能按同一口径正确转换到 opencode 侧，而不是每次即兴重做。

> **设计纪律**：SKILL.md 只写「怎么做」；映射细则与语义改写规则 → `references/mapping-table.md`；更新模式（差异对照最小改动）细则 → `references/update-mode-protocol.md`；机械校验 → `scripts/port_check.py`（**只验不改**）。

## Canvas 四格

| 画布字段 | 答案 |
|---|---|
| **Trigger / 触发器** | ①`.trae/skills/<name>/` 出现**新 skill**（`.opencode/skills/` 无同名副本），或既有 skill 在 trae 侧**已更新**需同步；②`.trae/rules/` 有 **1:1 同名同扩展**规则需同步到 `.opencode/rules/`（**仅 `.trae/rules → .opencode/rules`**）；③需检查/补齐 `.opencode/agents` 下 **GN-004 / Geass / Homura** 三个治理 agent；④需核查 `.opencode/opencode.json` 的 `instructions` 是否加载 `.opencode/rules/`；⑤人类/agent 显式要求上述任一动作。**输入边界** = 明确的目录/文件集（转换规则自包含于本 Skill 包，无外部文档依赖）。**排除**：从零新建 skill（走 `acp-skill-creator-6-1`）；反向/横向 rules（`.eureka`↔`.trae`、`.opencode`→`.trae`）；纯 agent prompt 改写/新建 agent；skill 重命名/业务语义改写（禁止）。**触发但必停手**：rules **结构分歧**（单↔多 / 多↔单 / 非映射性差异 / 交叉引用）→ 回报人类裁决，不自动拆分/合并。 |
| **Context / 上下文约束** | 十四锁：①**权威自包含** = 包内 `references/`（mapping-table + update-mode-protocol）为**运行时唯一执行权威**，不依赖任何外部文档；②`.trae/` 源侧（skills/rules 等）只读，**改写落点限定** `.opencode/skills/**`（skill 分支）、`.opencode/rules/**`（rules 1:1 分支）、`.opencode/agents/**`（仅缺失补建），`.trae/documents/**` 仅限留痕/快照两类受控写入；③`public/`、`.anchors/`、根 `AGENTS.md`、`.eureka/**` 零触碰（**不写 `.eureka/**`**）；④**不重命名技能**；frontmatter：`name` == 目录名且匹配 `^[a-z0-9]+(-[a-z0-9]+)*$`、`description` 1–1024；⑤**保留不改**：`.trae/` 路径、专名（GN-004/Geass/Homura/Madoka/Eukaryon/AC 范式/HC/SC/EC）、`governance_submit`/`governance_query`；⑥改写范围 = 目录内**所有 `.md`** + **承载工具名断言的 `scripts/*.py`**，其余脚本/资产**仅复制不动**；⑦**更新模式 = 差异对照后最小改动**；⑧**先留痕后动手** + 覆盖既有副本前**改前快照**；⑨校验口径 **case-sensitive**；⑩**rules 仅 1:1 同名同扩展**，结构分歧停手；⑪**agents 缺失才复制、已存在绝不覆盖、差异只报告**；⑫**加载通道缺失不得自行修改**，须人类授权；⑬收尾固定文案**内含「请重启 opencode 以完整加载」**；⑭固定完成文案**字符串不得改写、不得拆分**。 |
| **Action / 动作执行流** | **分支制（按需选择，互不替代）**。**A. skills（8 步不可跳步）**：①读内置规则→定模式（新增/更新）；②清单与分类（改写范围/仅复制）；③新增模式：复制全树→§2 映射+语义改写→frontmatter 校验；④更新模式：差异对照→三分类（A/B/C）→仅对真漂移最小搬迁→快照后写；⑤机械校验：`port_check.py scan` + 文件清单对齐；⑥红先证自检（`--selftest`）；⑦留痕；⑧交接摘要。**B. rules（仅 1:1 同名文件）**：①枚举配对；②**结构分歧闸门**（单↔多/多↔单/非映射性差异/交叉引用 → 命中即停手回报）；③映射+语义改写；④更新模式快照+三分类；⑤只写 `.opencode/rules/**`；⑥`pair` 复验。**C. agents（GN-004/Geass/Homura）**：①先查三目标；②存在→不覆盖、MD5 差异只报告；③缺失→从包内 `references/agents/` 复制并校验 MD5；④包内缺→停。**D. 加载通道**：①读 `.opencode/opencode.json` 的 `instructions`；②判是否等价覆盖 `.opencode/rules/`；③命中=PASS（记录条目原文）；④缺失=停手作闸门包请求人类授权。**E. 收尾**：原样输出**内含重启提醒的固定完成文案**（不得拆分/省略）。 |
| **Guardrail / 防幻觉护栏** | ①**未知 token / 工具名 → 停**，`question` 请示，不得猜映射；②残留命中（token / 赋值形态）→ **阻断**；说明性提及降级 soft、已裁误报（`port-check-waive` + 留痕）降级 waived，均逐条检视不静默；用 waiver 掩盖真残留 = 违规；③源目录缺失、或「目标已存在但更新意图未确认」→ 停；④**脚本只验不改**；⑤差异三方分类拿不准 → 标注「需人工判定」，不虚构归类；⑥覆盖/删除既有副本内容前无快照 → 阻断；⑦对 `.trae/` 源侧、`public/`、`.anchors/`、根 `AGENTS.md`、`.eureka/**` 的任何写入尝试 → 立即阻断（`.trae/documents/**` 仅留痕/快照受控写入除外）；⑧frontmatter 不合规 → 允许修正格式（不得改技能名），修正后复验；⑨校验输出必须真实产生（扫描动作发生性 + 判据红绿双向）；⑩**rules 结构分歧 → 停手，不自动拆分/合并**；⑪**加载通道缺失 → 不擅改，作闸门包请求人类授权**；⑫**agents 已存在 → 绝不覆盖，差异只报告**；⑬**固定完成文案字符串不得改写**；⑭**`.eureka/**` 零触碰**。 |

## 器械设计要点（port_check.py）

| 子命令 / 开关 | 功能 | 口径 |
|---|---|---|
| `scan <skill_dir>` | 残留扫描（六 token **case-sensitive**）+ 语义残留（`launch(` / `resume` / `response_language` / `"query"` 等）+ 全部 `SKILL.md` frontmatter 校验 | 硬命中 → 非零退出（说明性提及降级 soft、**已裁误报**降级 waived 报告，均须逐条检视）；输出命中文件:行:原文；豁免目录另报命中数（信息性）；`launch(` 硬判**仅捕裸调用**（`x.launch(` 不判） |
| `pair <trae_dir> <opencode_dir>` | 差异对照报告：文件清单对齐 + 对源做**内存预期变换**后与目标逐文件 diff → 分类「预期映射差 / 疑似真漂移」 | 不做任何写操作；报告只给线索，**裁定权在 agent + 人** |
| `--selftest` | 内置红绿样例：植入残留（应报红）+ 干净样例（应报绿，含 case-sensitive / 库方法调用防假阳性）+ waiver 降级样例 + 变换正确性样例 | **先自检后扫描**；自检不过 → 本次结论「当前不可判定」 |
| `--json` | 机器可读输出（供留痕/对账） | — |

> 变换引擎只服务 `pair` 的对照基线（内存），**不执行落盘改写**——与用户裁决「只验不改」一致。

## 待确认项

1. **rules 已按 1:1 覆盖；结构分歧与双本同步机制仍不在本 Skill**：本 Skill（v1.3）已纳入 rules **1:1 同名文件**迁移（`.trae/rules → .opencode/rules`）；但「`.trae/rules` ↔ `.opencode/rules` 的**自动双本同步机制**」与**结构分歧（如 `.trae/rules/rules-7.md` 对 `.opencode/rules/rules-7-a.md` + `rules-7-b.md`）的拆分/合并裁决**仍不在本 Skill——前者属机制批，后者须人类裁决（本 Skill 遇之停手回报）。
2. **触发评测（已执行·降级口径）**：20 例 eval set 已随包交付（`evals/trigger-evals.json`）并完成隔离子代理代理评测（20/20）；环境无外部模型后端，`run_loop.py` 严格循环待有后端时补跑；eval set 可再经人类确认。
3. **GN-004 审查（已完成）**：警示放行（无 `[SOFT_BLOCK]`），观察项 O1–O5 已处置（O1/O2 修订、O3/O4 更正登记、O5 增强）；人类验收仍为最终闸门。
4. **迁移批遗留观察项**（不阻塞本 Skill）：`acp-skill-creator-6-1/scripts/model_runner.py` 仍断言 Claude 系工具名、`references/schemas.md` 指标键、anchor `diagnosis-playbook.md`「search 型」表述——若后续转换触碰这些文件，按本 Skill 规则一并处置或另行登记。
