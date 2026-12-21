# f30 品牌与表现层统一 · note（长程接力锚点）

> **锚位**：f30 支线的**长程分析中间锚点**（rules-5 §三）。**外置不占常驻**；仅回溯/续接时读取。
> **四字段强制**：做到哪了 / 为什么 / 未闭合项 / 接续入口（每段必备）。
> **修订记录 v1（2026-10-15）**：初版。
> **修订记录 v2（2026-10-15）**：GN-004 T1 首轮=**阻断（HARD）**，就地修正 F1–F6（详情见下「v2 修正记录」）。
> **修订记录 v3（2026-10-15）**：GN-004 **v2 复审 = 警示放行**（F1 HARD 已真修复；残留 3 SOFT 覆盖漏 N1–N3 + 观察 N4/N5）→ 就地修正 N1–N5（详情见下「v3 修正记录」）。
> **修订记录 v4（2026-10-16）· 跨锚引用节号同步**：本文件对 `topology.md` 的引用按归一后新节号同步（文件所有权图 §6.3 / 点级矩阵 §三 / 调度 §六 / brief §八 / 重开 §十三 / 回退 §十；审查/修正记录内既有指向 topology 的裸节号一并归一）；**本节号同步含他锚引用**（同批改 spec/tasks/checklist 三锚）。
> **修订记录 v5（2026-10-17，R0 启动与裁决批）**：② 交接状态同步（R0 D1/D2 完成）；⑤ U5 已消解（D1 完成）；⑥ 接续入口更新；审查记录补 GN-004 T2（裁决批材料 = 警示放行，`ses_eb66d93afffeBzIM4Jz3a64Sxk`，观察 O1~O6）。仅改本支线目录。
> **修订记录 v6（2026-10-17，[V] 裁决落实）**：② 同步（V5/V5c 已裁、U9 授权、R1 解冻）；⑤ U2/U4/U9 消解；新增「[V] 裁决记录」节（V5/V5c 记录落点 `test_reports/f30/{b2_logo/V5_decision.md,b6_sidebar/V5c_decision.md}`）。仅改本支线目录。
> **修订记录 v7（2026-10-17，R1 执行批）**：② 同步（R1 三叶 D3/D4/D5a 完成）；⑤ 新增 U10~U12；⑥ 接续入口更新；新增「R1 执行登记」节（task_id + 证据落点）。仅改本支线目录。
> **修订记录 v8（2026-10-18，R2 设计轮）**：人类裁决回执（2026-10-18）后重定向——**D4-r2**（A 造型选定·六套配色已产出待重选）/ **D5a-r2**（Madoka 开关意图重构：`D5a_r2_plan.md` + `toggle_design/` + `D5a_brief_r2.md` 待整体确认；Q4=①保留〔机制在用〕/②保留+接线/③切干净）；② 同步；⑤ U10/U11 更新 + 新增 U13；「R1 执行登记」后追加 R2 段；回执记录 → 两份 decision 档 §三。仅改本支线目录。
> **修订记录 v9（2026-10-18，R3 批：B2 定稿 + B6 D5b 实施）**：① **D4 定稿 = 03 Ember**（人类逐字）——转曲/16-24 变体/ico+icns 完成（`final/`）；② **D5b-anim**：开关视觉改「logo 动态变换」（火箭弃用），blackbox 联动调研 + G-A 决策 + demo；③ **D5b-impl**：α→δ 全链实施 + 双通道全绿（offset 31）；④ ②/⑤/⑥ 同步 +「R3 执行登记」追加；回执 → 两份 decision 档 §四。仅改本支线目录。
> **修订记录 v10（2026-10-18/19，R4 收尾批）**：① 字体重转曲（Inter OFL）+ B3 置换；② B4 更新源铲除（+追加批）；③ i18n 令牌链（scan 436→244）；④ 波 2 合并 dev 批（四域 red-green-ok）；⑤ 微修（tray/命名）；⑥ **GN-004 O1~O3 改注落**（`D5b_animation_spec §9`；O4/O5 原文待补传）；⑦ ②/⑤/⑥ 同步 + U10/U14 更新 + 新增 U15 +「R4 执行登记」。仅改本支线目录。
> **修订记录 v11（2026-10-19，R5 残余清除批）**：人类裁定「**现在切。不应该到收口再做……传递性污染决策**」→ ① 文案面：CherryIN OAuth 登录链去除 + 死键 13+AppMenu 5（216 实例）+ **i18n:check 修复 exit 0**（L1 亲跑复证）；② 面外面：法务页/licenses/releases/菜单/worker/publish/releaseInfo 处置；③ ②/U15 同步 +「R5 执行登记」+ 并发观察（f33 切净批在飞，零冲突）。仅改本支线目录。
> **修订记录 v12（2026-10-21，H1 终裁与品牌资产归档批）**：① **H1 人类终裁：f30 批准闭合**（2026-10-21；闭合依据 = 人类终裁，GN-004 T3 未在本批执行）；② 品牌资产归档至 `modules/模块11_品牌资产/`（24 项资产 + README/LEGAL/MANIFEST/AGENTS；来源 f30 B2 final + B3 tray）；③ U15 推荐包落实——⑥ provider registry 真名/home 事实标签保留、⑦ 自用构建声明落盘且 PrivacyPopup 入口保留、⑧ 兼容别名保留、⑨ 面外 374/2,337 另立独立批不执行、⑩ translate 9 排序修复 + `i18n:check` exit 0、⑪ 转 f26 W2；④ ②/⑤/⑥/⑦ 同步。仅改本支线锚点 + 品牌模块 + translate 排序。

---

## ① 工程过程（已完成，按顺序）

1. 读上游 S5 四锚（`s5-finalization/`：spec/topology/tasks/checklist）——定位 f30 行（覆盖备忘 4/10/12/13/14/15）、§6.3 文件所有权图（f30 全局视觉+品牌）、§十回退（cherry 原样）。
2. 读教训 `03_S5规划优质实践记录.md`：§六「落地深化标准」（工作包级六列/冲突图/独立集/逐工作包 brief/逐次委派台账/判据双向覆盖）、§七「整体方案与 spec 层级」（判为**中层语义级**）。
3. 读方法论 `02_S5_Spec方法论建设总纲.md`：§4.6 拆点四步（从交付物反推）、§4.7 自检 A–E、§4.8 树级 F 组。
4. 读 `AGENTS.md`：§4.2 参考资产边界（cherry 零改动例外 / 禁触 `CodeToolsService.ts::run()`）、§4.10/4.13 双通道、§4.15 多开纪律。
5. 读备忘 4/10/12/13/14/15 + 源材料（`cherry-studio-v1.9/package.json`、`electron-builder.yml`、`build/icons/*`、`AppUpdater.ts`、i18n locales、`animation.css`）。
6. **从交付物反推** 9 工作包（品牌段 B1–B6 + 视觉收敛段 V1–V3）→ 六列矩阵 → 冲突图 → 最大独立集（品牌段 size 3 = {B2,B1,B6}）→ 调度设计（i18n 令牌 / electron-builder 分时 / dev 错峰 / 占位避让）→ 逐工作包 brief。
7. 落盘：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` / `note.md`。

## ② 交接状态（三值）

- **H1 终裁（2026-10-21）：f30 已闭合**（人类批准；品牌资产归档 `modules/模块11_品牌资产/`；U15 ⑥~⑪ 已落实；残余 = ⑨ 面外标识清理批另立 / ⑪ f26 W2 / V1–V3 未启动随终裁归档）。
- **H1 前状态（历史）：四锚 + note：未闭合**（已落盘；GN-004 T1 已执行 = **警示放行**〔首轮曾阻断 HARD → F1–F6 已就地修正 v2；v2 复审 → N1–N5 已就地修正 v3，见「审查记录（T1）」〕；**R0 已完成（D1/D2）；裁决批 GN-004 T2 = 警示放行；V5/V5c 已裁决；U9 已授权**；**R1 已执行（2026-10-17）：D3 完成（B1 身份落地，双通道全绿）· D4 候选产出 · D5a 方案产出**；**R2 已执行（2026-10-18，设计轮）：D4-r2 六套配色产出 · D5a-r2 开关重构方案产出**；**R3 已执行（2026-10-18）：D4-r3 定稿〔03 Ember〕· D5b-anim 动效/G-A · D5b-impl α→δ 全链实施（双通道全绿）**；**R4 已执行（2026-10-18/19 收尾批）：字体重转曲〔Inter OFL〕+ B3 置换 18/18 · B4 更新源铲除〔含 About〕· i18n 令牌链〔scan 436→244〕· 波 2 合并 dev 批〔四域 red-green-ok〕· 微修〔tray/命名〕；GN-004 O1~O3 改注落，O4/O5 待补传**；**R5 已执行（2026-10-19 残余清除批）：文案面〔CherryIN 登录链去除 + 死键 216 实例 + i18n:check exit 0〕+ 面外面〔法务页/licenses/releases/菜单/worker/publish/releaseInfo 处置〕**；V5b 待视觉收敛段）。
- **工作包**：**B1 已完成（闭合；证据 `test_reports/f30/b1_identity/`）**；**B2 定稿完成（03 Ember + Inter 开源转曲；`final/`）**；**B3 置换完成（18/18；波 2 静态 red-green-ok；托盘像素=环境不可判定待人类一瞥）**；**B4 完成（门控+入口移除+About；通道 A 17/17 + 波 2 网络 red-green-ok）**；**B5 双批收口（scan −192 + 残余清除〔OAuth 链/死键 216/面外切替〕）**；**B6 完成（D5b α→δ + 命名面）**；V1–V3 未开始（V 段待 UI 支线收口）；**R0~R5 全部执行完毕**。
- 逐工作包/检查点状态以 `checklist.md §三` 为准。

## ③ 做到哪了

支线 spec 已成型（工作包级）；两阶段（品牌段 B1–B6 / 视觉收敛段 V1–V3）结构、冲突图、独立集、调度、逐工作包 brief、双通道测试计划、判据双向覆盖**均已就位**。

**H1 终裁（2026-10-21）**：品牌段 B1–B6 + R0–R5 收尾批按人类终裁闭合；品牌资产已归档至 `modules/模块11_品牌资产/`；U15 推荐包已落实（⑥/⑧ 保留登记、⑦ 声明落盘、⑨ 另批、⑩ i18n 排序修复、⑪ 转 f26 W2）；V1–V3 视觉收敛段未启动，随终裁归档为后续可选。

## ④ 为什么（关键决策与理由）

- **为什么判「中层语义级」**：f30 = 一条「整体方案」（品牌与表现层统一），需融汇贯通（身份/logo/更新/文案/侧边栏/视觉共同决定「产品观感」这一语义结果），依 §七 不得拆为多条支线 → 内部下探工作包级。
- **为什么内部两阶段**：品牌段可独立于 UI 支线（写面=品牌资源/根级配置/i18n）；视觉一致段**必须**是全部 UI 支线（f25–f29）之后的**收敛段**（S5 §6.3「f30 收敛段兜底」+ 上游 topology §6.1「f30 视觉一致段 = 全部 UI 支线之后」）。
- **为什么品牌段独立集只有 size 3（非全并行）**：B1–B6 间存在**真实共享写面**（i18n、`electron-builder.yml`），故用串行/令牌；避免「写面自独占⇒全并行」的疑似伪并行（教训 §六）。
- **为什么 f30 通道 B 用 UI 手法**：f30 不驱动 agent 行为链，属纯 UI 形态类验证（§4.13 例外）。
- **为什么 V5/V5b/V5c 为 [V]**：品牌身份、视觉观感（备忘 10「让我整体决策一下」）、侧边栏切除（备忘 4「判断下…」）均为价值判断——LLM 不自行拍板。

## ⑤ 未闭合项（显式，非沉默）

| # | 未闭合项 | 性质 | 处置入口 |
|---|---|---|---|
| U1 | GN-004 T1 **已执行 = 警示放行**（首轮曾阻断 → F1–F6 已修正） | 流程（**已完成**） | 记录见「审查记录（T1）」 |
| U2 | ~~人类 V5（应用名+logo）未裁决~~ → **已裁决（2026-10-17）**：应用名「Eureka Agent」批准；logo = B2 先出候选 → 二次 V5 | 已消解 | `test_reports/f30/b2_logo/V5_decision.md` |
| U3 | 人类 V5b（视觉基线）未裁决 | 价值判断 [V] | AskUserQuestion |
| U4 | ~~人类 V5c（侧边栏切除判定）未裁决~~ → **已裁决（2026-10-17）= A 全切（含硬前置）+ 附带裁撤（先明细）** | 已消解 | `test_reports/f30/b6_sidebar/V5c_decision.md` |
| U5 | ~~B6「智能体」侧边栏与 eureka 入口边界未刺探~~ → **已刺探（D1，2026-10-17；候选 A/B/C + 附带范围问题 → `test_reports/f30/b6_sidebar/`）**；待 V5c 裁决 | ~~信息不充分~~ 已消解 | V5c（U4 呈裁） |
| U6 | 视觉不一致点**完整清单未梳理**（备忘 10 仅举例） | 信息不充分 | V1（D11，V5b 后） |
| U7 | 品牌残留白名单**未人审**（开源署名类保留项） | 判断 | B5 前请人审 |
| U8 | cherry 更新源是否有第二入口**未刺探** | 信息不充分 | B4 刺探 |
| U9 | ~~f30 写面扩张 cherry 本体 vs `AGENTS.md §4.2`「本体零改动」张力（N5）~~ → **已授权（2026-10-17，按 spec §五 写面清单）**；§4.2 登记走 s5 P4 条文③链路（不随批直写核心资产） | 已消解 | s5 tasks P4 + 本档 v6 |
| U10 | ~~B2 logo 二次 V5 未裁决 / 字体提示~~ → **已全部消解（2026-10-18/19）**：定稿 = 03 Ember；人类「现在换开源字体」→ **Inter v4.001（OFL-1.1）重转曲**（许可/来源/sha256 入 `final/fonts/FONT_INFO.md`；旧 Segoe 版留痕）；B3 置换同批完成 | 已消解 | `test_reports/f30/b2_logo/V5_decision.md §四/§五` |
| U11 | ~~B6 A 全切简裁未发生~~ → **已消解（2026-10-18）**：**整体方案批准** + icon 动效新指令（logo 动态变换、火箭弃用）；G-BB=**G-A**、交互=单击翻转（决议在案）；**D5b α→δ 实施完成**（双通道全绿）；开放项 → U14 | 已消解 → 实施完成 | `test_reports/f30/b6_sidebar/V5c_decision.md §四` + `d5b/**` |
| U12 | **功能性/决策类品牌残留族待批**（b1 surface 224 项未白名单：功能外联标识〔UA/遥测/服务发现/MCP/托盘 tooltip/备份/autostart/drizzle/api 文档串等〕+ 3 项刻意残留〔publish.url=归 B4、HOME_CHERRY_DIR、index.ts 注释〕） | 信息/决策（族批） | `test_reports/f30/b1_identity/evidence/residual_inventory.md`（待主线程归类：并入 B4/B5 或另立清理批） |
| U13 | ~~r2 跨支线登记与写面扩张待落~~ → **已随批准落账（f30 侧，2026-10-18）**：① f26 挂点以「全局左上区」为准（r2 设计；**f26 侧登记归主线程**）；② 写面扩张（`assistant.ts` 白名单）**已授权并执行**；③ Q4 三项已执行（③切干净①②按核实结论）；④ f29/f25 跨波登记 + i18n key 避让已在实施落地（D9/D10 避让：仅新增 `eureka.madoka.*`） | 部分消解（f26 侧登记外转） | `V5c_decision.md §四` + `D5a_r2_plan.md §8` |
| U14 | **D5b 开放项（残余）**：① ~~动效实机观感~~ → **人类「通过」（2026-10-18）**（微调参数留待需要）② G-B（每次 engage 重放演出）留 f26 W2 ③ 「首演对齐 vs 兜底」时间窗采样粒度（细粒度探针留后续）④ **交付验收（GN-004 T3 + 人类）归主线程** | 验收/后续 | `test_reports/f30/b6_sidebar/d5b/**` + `V5c_decision.md §四/§五` |
| U15 | **残余族（R5 处置后状态）**：**已消解**：① OAuth 登录链/推广字面（去除）；② 死键 13+AppMenu 5（删）；③ i18n:check（exit 0）；④ resources 法务页/license/releases（切/替）；⑤ cloudflare/publish/releaseInfo（移除）。**维持/新未决**：⑥ 保守保留项（provider registry 本体与真名 / home「Qwen｜CherryAI」事实标签——切需功能决策）；⑦ 法律文本正式处置（自用构建声明）与 PrivacyPopup 入口去留；⑧ 功能标识迁移（`cherry-studio/`+`cherry-assistant/` 目录名、`.cherry-assistant/`、`CHERRY_STUDIO_BUN_PATH`、`CherryStudio` 日志路径、`~/.cherrystudio`、issue-reporter `CherryHQ` 目标）；⑨ 面外大清单（374 文件 2,337 命中，多为 `@cherrystudio` 包名等功能标识；点例 `mcpServers/assistant.ts:587` releases fetch）待归类；⑩ translate 9 排序未修（i18n:check 不覆盖）；⑪ f26 对账（载波名/接口差异，W2 校） | 信息/决策（族批） | `residual_clear/{leaf1,leaf2}/summary.md` + `b5_copy/d9/residual_inventory.md` + `D5b_animation_spec.md §9` |
| U15-H1 | **H1 终裁落实（2026-10-21）**：⑥ provider registry 真名/home 事实标签 = **保留**（功能决策）；⑦ `LEGAL_SELF_BUILD.md` 已落 `modules/模块11_品牌资产/`，PrivacyPopup 入口保留；⑧ 兼容别名（目录/环境变量/日志路径/issue-reporter 目标）= **保留不迁**；⑨ 面外 374 文件/2,337 命中 = **另立独立「面外标识清理批」，本批不执行**；⑩ translate 9 = **已排序修复，`pnpm i18n:check` exit 0**；⑪ f26 W2 对账 = **转 f26 W2 登记** | 已落实/外转 | `modules/模块11_品牌资产/` + `test_reports/f30/` + f26 W2 |
| U16 | V1–V3 视觉收敛段未启动（V5b 未裁决） | 后续可选（不阻断 H1 闭合） | 随 H1 终裁归档；如后续需要，另立 UI 收敛批 |
| U17 | H1 闭合后品牌资产变更（含 MANIFEST 更新） | 变更控制 | 人类显式授权 + 模块 `AGENTS.md`/`MANIFEST.md` |

> 依 rules-5 §2.4：同一未闭合项连续 2 检查点仍「当前不可判定」时，须升级 L3 请示。当前均为**首断面**，未触发。
> **H1 终裁（2026-10-21）后的残余口径**：U3（V5b）/U6/U7/U8 随 V1–V3 未启动归档，不再作为 f30 闭合阻断；U12 与 U15-⑨ 合并为「面外标识清理批」（另立，不执行）；U14-④ 由 H1 人类终裁闭合（GN-004 T3 未执行）。

## ⑥ 接续入口

- **H1 终裁（2026-10-21）：本支线已闭合，无本支线续接。** 后续动作 = ⑨ 面外标识清理批（另立）/ ⑪ f26 W2（已转）/ V1–V3（可选，另批）。
- **H1 前接续入口（历史）**：本目录 `spec.md §十一 交接状态` + `topology.md §六 排程`。
- **H1 前若要开工（历史）**：GN-004 T1 / T2 均已执行；**R0~R4 已执行完毕**（收尾批 = 字体/B3/B4/B5 主体/B6 全链 + 四域通道 B red-green-ok）；**下一步 = 主线程验收（GN-004 T3 + 人类：动效/托盘观感 + 收尾批交付）→ 残余族批（U12/U15）与视觉收敛段（V1，待 UI 支线 f25–f29 收口）**。
- **B1 证据入口**：`test_reports/f30/b1_identity/README.md`（双通道 + 残留对账 + 观察项）；**若只做视觉收敛段**：确认 UI 支线（f25–f29）已收口（S5 CP4）后，从 `V1`（V5b 门）接起。

## ⑦ 终态处理

- [x] **H1 终裁（2026-10-21）：吸收完毕 / 归档。** f30 已闭合；品牌资产归档至 `modules/模块11_品牌资产/`；残余 ⑨/⑪/V1–V3 见 §⑤。

---

## v2 修正记录（F1–F6）

> 触发：GN-004 T1 首轮 = **阻断（HARD）**。**仅改本目录**（spec/topology/tasks/checklist/note），未触 core；已达标内容保留。

| # | 档 | 发现 | 处置 | 清否 |
|---|---|---|---|---|
| **F1** | **HARD** | 冲突图与点级矩阵互斥（B1 是否写 i18n：点级矩阵「否」/ 冲突图 `B1—B5`「是」/ §五 i18n 令牌组「是」/ `B1—B6 并行`——三处不能同真） | 采**方案②**：**B1 身份串确认落 `package.json`/`env.ts`/窗口标题（不写 i18n）** → 删 `B1—B5` 边、§五 i18n 令牌组移除 B1（→ B4/B5/B6）、§3.2 改「B5—f25/f26/f28」；**独立集 `{B2,B1,B6}` size 3 复算成立**（`B1—B4` 边因 `electron-builder.yml` 交集保留）。spec §五 产出1 载体标「不含 i18n」、产出4 载体「含 i18n」归属校正 | ✅ |
| **F2** | SOFT | checklist B1/B4 复算命令正则转义错误（`\|` 在 rg 为字面竖线 → 恒不命中＝假绿） | 改 `rg -n -e …` 多模式；§二加「红先证两跑（RED=cherry 原样必命中 / GREEN=f30 改后无命中）」注 | ✅ |
| **F3** | SOFT | B2/V1 的「通道 B」实为人类裁决而非机测 | 标「**不适用**（无提示词驱动行为链）+ 理由」；新增「人类 [V] 裁决记录」列承载 V5/V5b/V5c，**不混列通道 B**（tasks §三 / checklist §四同步） | ✅ |
| **F4** | 观察 | 写面扩张 cherry 本体超出 AGENTS §4.2 枚举清单，授权来源未注 | spec §五 注「授权来源 = S5 `topology.md §三` f30 行 + 备忘 12/13/14/15」 | ✅ |
| **F5** | 观察 | B5 扫描脚本时点不一（topology §六 Round 3 含脚本 vs tasks D2 R0→R1） | 统一为**委派 D2（R0→R1 前序备妥）**（topology §一.1/§六/§九一致） | ✅ |
| **F6** | 观察 | B2 判据归属表述不一（checklist §1.2 记 B2→C-B/C-BR vs spec §三 记 C-B 承载=B1） | 统一为「**B2 为 V5 前置、不承载支线判据**」（checklist §1.2 B2 行改「—」；spec §三加例外） | ✅ |

- **修正后状态**：四锚 + note v2（其后经 v2 复审 = 警示放行 → v3，见「v3 修正记录」）；未获人类 V5/V5b/V5c 裁决；未开工。
- **复核要点**：topology §三 B1 写面（无 i18n）↔ §4.1（无 `B1—B5` 边）↔ §五（size 3）↔ §六（i18n 令牌 B4/B5/B6）四处自洽；`B1—B4` 边保留。
- **未闭合项**：见 §⑤；其中 U1（GN-004 T1）**已执行 = 警示放行**。

---

## v3 修正记录（N1–N5）

> 触发：GN-004 **v2 复审 = 警示放行**（F1 HARD 已真修复；残留 3 SOFT 覆盖漏 N1–N3 + 观察 N4/N5）。**仅改本目录**（spec/topology/tasks/checklist/note），未触 core；已达标内容保留。

| # | 档 | 发现 | 处置 | 清否 |
|---|---|---|---|---|
| **N1** | SOFT | C-B 断言"全工程身份串无 cherry 指向"，但 B1 写面/扫描**漏** `packages/shared/config/constant.ts`（`APP_NAME='Cherry Studio'`，被 `AppUpdater.ts`/`AnalyticsService.ts` 消费） | B1 写面（topology §三/§八、spec §五 产出1）**纳入 `packages/shared/config/constant.ts::APP_NAME`**；checklist §二 B1 复算命令**加 `-i` + `packages/shared/**` 路径 + `CherryHQ`/`cherry-studio`/`cherry-ai.com` 模式** | ✅ |
| **N2** | SOFT | C-T 声明"i18n 三语言 + 组件硬编码"，但 `i18n/index.ts` 运行时**另加载 `translate/*.json`（9 语言）**，含 cherry 文案 | **取强档「纳入」**：B5 写面（topology §三/§八）+ C-T 范围（spec §三、spec §五 产出4）+ checklist §一/§二 **显式纳入 `i18n/translate/*.json`（9 语言社区机翻）**，机翻以主 locale 为真相源同步 | ✅ |
| **N3** | SOFT | B1 写面记"main 窗口创建标题"，实况窗口标题载体为 `src/renderer/index.html <title>`（另 miniWindow/selection 窗） | **校正载体**：topology §三 B1、spec §五 产出1 → `src/renderer/index.html <title>`（另 miniWindow/selection 窗）；`src/renderer/index.html` 纳入 spec §五写面 | ✅ |
| **N4** | 观察 | 未记其它进程身份串 | 补记 `src/main/index.ts`（crashReporter companyName='CherryHQ'/productName='CherryStudio'、`commandLine` class/name='CherryStudio'、`setAppUserModelId('com.kangfenmao.CherryStudio')`）与 `src/main/services/ProtocolClient.ts`（`CHERRY_STUDIO_PROTOCOL='cherrystudio'`）到 B1 写面枚举 + 扫描模式 | ✅ |
| **O1** | 观察 | 扫描/措辞 | B1 扫描模式措辞校正（加 `-i` 大小写不敏感；「cherry-ai」→ 补「cherry-ai.com」「cherrystudio」「CherryHQ」）；C-B 措辞补「覆盖 `packages/shared/**` + 主进程身份串」 | ✅ |
| **O2** | 观察 | B2 判据归属措辞 | checklist §一/§1.2 注明「**B2 不承载支线级 C 判据，其工作包级闭合信号 = V5 记录**」 | ✅ |
| **N5** | 观察 | f30 写面扩张 cherry 本体 vs `AGENTS.md §4.2`「本体零改动」张力 | **记入重开条件**（topology §十三、checklist §五）+ note §⑤ U9：**待人类裁决**授权范围；**不实际改 `AGENTS.md`** | ✅ |

- **修正后状态**：四锚 + note v3；**GN-004 T1 已执行 = 警示放行**（记录见「审查记录（T1）」）；未获人类 V5/V5b/V5c 裁决；未开工。
- **复核要点**：B1 写面（spec §五 产出1 = topology §三 = checklist §二命令）三处**均含 `packages/shared/**` + 主进程身份串 + `index.html <title>`**；C-T 范围（spec §三 = spec §五 产出4 = topology §三 B5 = checklist §一/§二）四处**均含 `i18n/translate/*.json`**。
- **未闭合项**：见 §⑤（U2–U9）；U1（GN-004 T1）**已执行 = 警示放行**；新增 **U9**（N5 写面授权待人类裁决）。

---

## 认知层分区

### 阅读记录（事实摘录，不做判断）
- cherry v1.9.13：`package.json` name=CherryStudio / author=support@cherry-ai.com / homepage=github CherryHQ；`electron-builder.yml` appId=com.kangfenmao.CherryStudio / productName=Cherry Studio / protocols=cherrystudio / publish=releases.cherry-ai.com；`build/icons/` 16–1024 + icon.ico/icns + logo.png + tray*；`AppUpdater.ts` 用 electron-updater；`env.ts::APP_NAME='Cherry Studio'`；i18n locales=zh-cn/en-us/zh-tw，含「欢迎使用 Cherry Studio」「sidebar_title=智能体」；`animation.css` 呼吸点 `--pulse-color`。
- **v3 补记（N1/N2/N3/N4 事实）**：`packages/shared/config/constant.ts::APP_NAME='Cherry Studio'`；`src/renderer/index.html <title>=Cherry Studio`；`src/main/index.ts` crashReporter `{companyName:'CherryHQ', productName:'CherryStudio'}` + `commandLine` `class/name='CherryStudio'` + `setAppUserModelId('com.kangfenmao.CherryStudio')`；`ProtocolClient.ts` `CHERRY_STUDIO_PROTOCOL='cherrystudio'`；`i18n/index.ts` 加载 12 locale（`locales/*` 3 主 + `translate/*` 9 机翻，机翻含 cherry 文案）。

### 诊断草稿（分析判断，可修改；= EC-6 Level 1 静默记录层）
- 备忘 15「logo/反馈连接/ui 说明置换」与备忘 12「design logo」高度耦合 → 合为 B2（design）+ B3（置换）。
- 备忘 13（更新源）与 14（身份）都触 `electron-builder.yml` → 用分时避免同文件并发。
- 备忘 4 判为**信息不充分**（「判断下…是不是已可完整切掉」）→ 先刺探再 V5c。

### 审查记录（T1）
- **GN-004 T1（2026-10-15）= 已执行 = 警示放行**：**首轮曾 = 阻断（HARD）**——F1（冲突图与点级矩阵互斥，B1 是否写 i18n 三处不同真）；附 SOFT F2/F3、观察 F4/F5/F6。→ **已就地修正 F1–F6（v2）**，见下「v2 修正记录」；结论 = 警示放行。对照物 = 本支线四锚 + note。
- GN-004 T1 v2 复审（2026-10-15）：**警示放行**——F1 HARD 已真修复；残留 3 SOFT 覆盖漏（N1 `packages/shared/config/constant.ts` 漏扫 / N2 `i18n/translate/*.json` 漏纳 / N3 窗口标题载体错记 `main` 应为 `index.html <title>`）+ 观察（N4 其它进程身份串 / N5 写面 vs §4.2 张力；O1 措辞 / O2 B2 闭合信号）。→ 已就地修正 N1–N5，见下「v3 修正记录」。
- **GN-004 T2（2026-10-17，裁决批材料审查）= 警示放行**（`ses_eb66d93afffeBzIM4Jz3a64Sxk`；观察 O1~O6，无 `[SOFT_BLOCK]`）——[V] 双闸门之闸门①（V5/V5c/U9 呈裁材料；O1 本档状态滞后即由本 v5 同步消解）。

### [V] 裁决记录（2026-10-17）
- **V5**：应用名终值「Eureka Agent」批准；logo = B2 先出候选 → 二次 V5 裁决。记录 → `test_reports/f30/b2_logo/V5_decision.md`。
- **V5c**：**A 全切（含硬前置：补左模式 eureka 入口 + agent 管理面去向）**；附带范围 = 一并裁撤（先出明细）。记录 → `test_reports/f30/b6_sidebar/V5c_decision.md`。
- **U9**：cherry 本体定向写面授权（按 spec §五 清单）；§4.2 登记走 s5 P4 条文③。闸门①（裁决批材料）= GN-004 警示放行 `ses_eb66d93afffeBzIM4Jz3a64Sxk`。

### R1 执行登记（2026-10-17，f30 支线级执行代理 L1）
- **D3（B1 身份落地）= `ses_eb5fc475dffege69QRXCZU3oWK` = 已完成（闭合）**：10 载体 37 处替换；通道 A（断言红绿 34/41→0/41 + 扫描红绿〔33 hits/30 白名单/**恰 3 项预期残留**〕+ tsgo node/web exit 0）；通道 B（offset 20 实例：器械自检 5/5 OK + 标题 RED `Cherry Studio`→AssertionError / GREEN `Eureka Agent`→通过；已清场释放）。证据 → `test_reports/f30/b1_identity/`。白名单追加 W-DEP-PATH（依赖非引号邻接形态）。
- **D4（B2 logo 候选）= `ses_eb5fc4042ffesYL0vquvVy1v5A` = 进行中（待二次 V5）**：候选 A 断面 E / B 启明星 / C 锚点轨迹环（各含 mark/mono/lockup + design_notes）+ `preview.html` + `derivation.md`；自检 XML 9/9。材料 → `test_reports/f30/b2_logo/`。
- **D5a（B6 方案/明细）= `ses_eb5fc3b50ffelWU2WXF2Muiqam` = 进行中（待简裁）**：`D5a_plan.md`（U1~U8 改动清单 + 新迁移 '210' + 两硬前置选项 Q1/Q2 + 附带裁撤 3 项明细 + f27 零交叠结论 + DOM 判据草案）+ `D5a_brief.md`。材料 → `test_reports/f30/b6_sidebar/`。
- **观察项（报主线程）**：① userData 目录随 name 更名（基线 `%APPDATA%\CherryStudioDev`→`EurekaAgentDev`；offset 实例不受影响）——跨支线重启基线前宜协同；② CherryIN OAuth redirect 随 scheme 更名需外部注册同步；③ 功能性外联标识族（U12）待族批决策。

### R2 执行登记（2026-10-18，设计轮；人类裁决回执后重定向）
- **回执落点**：`test_reports/f30/b2_logo/V5_decision.md §三` + `test_reports/f30/b6_sidebar/V5c_decision.md §三`（人类答复逐字 + 重定向说明 + 产物指针）。
- **D4-r2（B2 配色深化）= `ses_eb5fc4042ffesYL0vquvVy1v5A`（resume）= 已完成（待重选）**：A 造型选定（几何保真逐 path 一致）；六套配色件（01-blueprint 工程蓝 / 02-graphite 石墨黑 / 03-ember 暖橙 / 04-paper 墨纸 / 05-teal 深青 / 06-violet 紫罗兰；各 mark/mono/lockup + tokens.json + notes.md）；`preview.html` r2 区置顶 + `README.md` §六 呈裁区；自检 ALL PASS（18/18 SVG + 色值⊆token + RED 3/3）。材料 → `test_reports/f30/b2_logo/`。
- **D5a-r2（B6 方向重构）= `ses_eb5fc3b50ffelWU2WXF2Muiqam`（resume）= 已完成（待整体确认）**：核心 = **Madoka 开关**（双图标滑块式 44×24，两模式同位「全窗左上角区」；拨向某侧 = 确保该态 + 落位该侧的家；兼作二元状态展示）；三入口收纳（左栏图标移除 / 顶栏 tab 移除+可关 / 页内 tab → AgentRow）；火箭退役并入开关 engage 链；关闭态 = 不可达级门控 + 机制后台保留（显式口径）；Q4 = ①保留〔code-agent 在用机制）②保留+接线开关 ③切干净〔显示层+主进程白名单，后者写面扩张登记〕；f26 对齐（WP4/WP6 载波）与挂点差异（U13）。产物 → `test_reports/f30/b6_sidebar/`：`D5a_r2_plan.md` + `D5a_brief_r2.md` + `toggle_design/`（5 SVG）。r1 四件原样保留；零 cherry 写改（复核 via git status）。
- **呈裁包（报主线程）**：U10 配色重选（六套选择题）+ U11 整体确认（①批准整体方案〔D5b α→β→γ→δ〕/②修正后批准〔可翻转点：默认态 OFF、关≠停机制〕/③需重大调整）；U13 跨支线登记/写面扩张随批准落。

### R3 执行登记（2026-10-18，B2 定稿 + B6 D5b 实施）
- **D4-r3（B2 定稿）= `ses_eb5fc4042ffesYL0vquvVy1v5A`（resume）= 已完成**：定稿 = **03 Ember 暖橙**（人类逐字）；lockup 转曲 / tight16-24 变体 / `icon.ico`（7 档）/ `icon.icns`（11 条目）/ PNG 套件 → `test_reports/f30/b2_logo/final/`（RED 6/6 + ALL PASS；B3 资产图在 `FINAL_README.md`）。残余 = 字体提示（U10）。
- **D5b-anim（B6 动效）= `ses_eb5fc3b50ffelWU2WXF2Muiqam`（resume）= 已完成**：开关视觉主体改「logo 动态变换」（**火箭弃用**；chatbox=云 / eureka=完整 logo；E→三弧呼吸+blackbox 演出→圆飞入 / 反向对称）；blackbox 调研（演出 = 模块10「启动演出」〔角挂载首演、时长真相函数〕；无正式开始/完毕事件 → **G-A**：DOM 观测 `[data-blackbox="bringup"]` + 无演出兜底）。产物：`D5b_animation_spec.md` · `blackbox_survey.md` · `animation_demo/index.html`（双击直开）· `D5b_anim_brief.md`。
- **D5b-impl（B6 实施）= 同会话（resume）= 实施完成**：α→δ 全链（开关/状态/迁移 '210'/守卫/U6 条件挂载/清理/AgentRow/火箭退役/Q4；22 文件 pre_change 快照在案）；**通道 A** 红→绿 **26/26**（迁移 4 / madokaCore 10 / 静态 7）+ typecheck node/web RC0 + 回归（f18a7 2/2、f21r8f2 6/6）；**通道 B** offset 30 幽灵口失败（5203 ERR 10013/10048——Windows 保留段教训复现）→ **offset 31**：器械自检 + J1~J6 全绿（含**真实点开关 engage 实况** engaging→idle→`#/agents`+AgentRow+U6=on）+ 反向 eureka→chatbox 全序列 + 清场释放（registry 双实例行齐）。证据 → `test_reports/f30/b6_sidebar/d5b/**`。
- **运行期观察（非本批动作）**：核 4096 / 桥 8770 / f24 offset-11 为 **10-18 15:17 起新一代进程**（先于本批；本批双实例日志均「本实例端口空闲，无需清场」+ 共享面 attach 不触碰；registry 对照一致）；**基线 5173 自该重启后未拉起**——报主线程对照 `runtime_ports.json`（mtime 10-17 20:24，陈旧）与各支线核对。
- **呈裁/验收包（报主线程）**：D5b 交付验收（GN-004 + 人类动效观感〔demo 预览 / 实机〕）；残余开放项 = U14；字体提示 = U10 残余。

### R4 执行登记（2026-10-18/19，收尾批：字体重转曲 + B3 + B4 + i18n 链 + 合并 dev 批 + 微修）
- **D4-r3b·D6（`ses_eb5fc4042ffesYL0vquvVy1v5A` resume）= 已完成**：**Inter v4.001（OFL-1.1；release v4.1；许可/来源/sha256 入 `final/fonts/`）重转曲** lockup（旧 Segoe 版留痕 + RED 8/8 + ALL PASS）；**B3 置换 = 18/18 全变化**（build/** 16 件 + 渲染层 2 图；tray 由 mark mono 派生；hash_map + RED 3/3 + GREEN ALL；回退点 pre_change 21 件）。
- **D7·追加（`ses_eb044fa30ffeZdgUyqInezITYI`）= 已完成**：`UPDATES_DISABLED` 单点门控（构造器早退 + 四入口）；publish 块移除；dev-app-update.yml 中性化；三处挂载移除；**About 更新区移除**（+2/−204）；测试新语义 **25/25** + **四格判别矩阵红证 7/7**（未弱化）；通道 A 红 15 → 绿 **17/17**；typecheck node/web RC0。
- **D8~D10（`ses_eb044f50cffewtmWOfqZkSHauN`）= 已完成**：D8 死键 4×12 删除；D9 **scan 红 436 → 收口 244**（−192 = i18n 160 + 组件 32；白名单 57 不变；translate 9 件 219 ops；244 项分类 → `d9/residual_inventory.md`）；D10 `sidebar_title`→「Eureka」/`agent_one`→「Eureka Agent」；`i18n:check`/hardcoded 前后同因（分账在案）。
- **波 2 合并 dev 批（`ses_eb5fc3b50ffelWU2WXF2Muiqam` resume）= 已完成**：offset 32（领用前 **bind 实测**全 OK；领用/释放双行）；四域 **red-green-ok**——J-B3 静态（7 资产 vs HEAD + tray 发射件==build 源）/ J-B4（连接表全 loopback + 触发用例 `update check skipped` + 零新连接 + 正对照；About 0 命中）/ J-D9（六面 0 命中）/ J-D10（tabs=[首页, Eureka]）；**J-B3 托盘像素 = 环境不可判定**（任务栏自动隐藏/溢出区；截图+UIA 在案；建议人类一瞥）；发现 3 项（tray tooltip / CherryIN·CherryAI 字面 / 资产文件名）→ 两项当场微修、一项入 U15。
- **D6-r2 微修（`ses_eb5fc4042ffesYL0vquvVy1v5A` resume）= 已完成**：tray tooltip → 'Eureka Agent'；`cherry-text-logo.svg` → `eureka-text-logo.svg`（+NpxSearch import）；断言 RED 3/3 + GREEN ALL + typecheck 双 RC0。
- **GN-004 观察项处置（O1~O5）**：O1（反向 **3.76s** 实装口径）/ O2（**顺播为准**声明 + 理由）/ O3（载波收敛 `useMadokaMode`+`madokaCore`；`--sp` 仅 demo；f26 对账登记）→ `D5b_animation_spec.md` **就地改注 + §9 改注登记**；brief 未闭合④ 结项；**O4/O5 原文未随批传递**（检索未得）→ 延伸备忘（D5b 交付三项实现说明：arcBreath scale 补记 / tooltip 原生 title / engage 采样粒度）已落本档，**待主线程补传 O4/O5 原文后校勘补登**。
- **呈裁/验收包（报主线程）**：GN-004 T3 + 人类验收（动效观感已过；托盘像素一瞥 / 打包态兜底）；残余 = U12/U14/U15；f26 侧对账（挂点已落账；载波名/接口差异待 W2 校）。

### R5 执行登记（2026-10-19，残余清除批：文案面 + 面外/配置面）
- **人类裁定（逐字）**：「**现在切。不应该到收口再做。因为还存在后续整体视觉的统一。现在不切，就会带来传递性污染决策**」。防卡三原则全链强制（起栈类命令尤其）——两叶均报「无起栈；后台+日志+轮询；超时即停弃」，与操作口径一致（如与人类原定义有出入请校正）。
- **残余清除·文案（`ses_eb044f50cffewtmWOfqZkSHauN` resume）= 已完成**：① 提供商品牌面——onboarding CherryIN OAuth 登录链**整体去除**（WelcomePage/OnboardingPage/SelectModelPage/useOnboardingState；96 key-instances 删 + 24 中性化）；保守保留 18 类（registry 本体/服务真名/home「Qwen｜CherryAI」事实标签等——逐项留痕）；② 死键 **13 项 = 156 实例** 删除；③ **AppMenu 微叶追加**：5 键 = 60 实例删除（28 存活键保留；纯度证明 added=0）；④ **`i18n:check` 修复至 exit 0**（11 排序违例 + zh-tw 缺 10 键；改法逐条留痕；**L1 独立亲跑复证 exit 0**）；断言 RED→GREEN（8/8 + 11/11）；hardcoded 236→236；typecheck web RC0。证据 → `test_reports/f30/residual_clear/leaf1/`。
- **残余清除·面外（`ses_eb044fa30ffeZdgUyqInezITYI` resume）= 已完成**：license/releases.html 移除（0 引用）；privacy×2 中性化（原条款移除不改写；PrivacyPopup 入口留存待决）；builtin-agents/cherry-assistant 品牌替换（26 处 + plugins.json size/contentHash 重算）；resources/skills 品牌替换 5 处（功能变量保留）；agents json / drizzle 0 命中；Help 菜单块整体移除（无 eureka 渠道不发明 URL）；`scripts/cloudflare-worker.js`（529 行）移除 + ignore 引用清理；npm `publish` script 移除；`releaseInfo` 块移除（−42 行）。断言 RED 7/29 → GREEN 29/29；typecheck node RC0。证据 → `test_reports/f30/residual_clear/leaf2/`。
- **并发观察（非本批动作；零冲突核对在案）**：**f33「上游技能清收」（`f33-cherry-skill-harvest`，2026-10-19 立案；人类 10-18 逐字「原有上游的skill应该切掉……用不上的就删，用得上就转化……落地直接是.opencode\skills」）切净批在飞**——`.agents/skills` / `.claude/skills` / `scripts/skills-{check,sync,common}.ts` / `src/main/utils/builtinSkills.ts` 及其引用面（`.github/CLAUDE.md/.gitignore` 等）变更；另有 f31 offset-33 运行期验证（02:36–05:22 已释放）与 f24 SI（02:57–03:02）。**f30 侧写面与其零交叠**；f30 批次产物复核完整（build hash `81F960C0` / onboarding 零 cherryin / appMenu 键 0 / releaseInfo 0 / publish 0 / privacy 中性化）。
- **呈裁/验收包（报主线程）**：R5 处置齐（①②③④ 见终报）；残余未决 = U15 更新版（⑥~⑪）；托盘/任务栏观感人类一瞥维持；若 f33 切净面后续扩展至 `resources/skills` 等 f30 处置面 → 跨支线协同（现为 D3 待决、未切）。

### H1 终裁记录（2026-10-21）
- **人类裁决（H1）**：f30 批准闭合。闭合方式 = 人类终裁；GN-004 T3 未在本批执行。
- **品牌资产归档**：新建 `modules/模块11_品牌资产/`，从 f30 B2 `final/` 复制 `brand_assets/`、`fonts/`、`icons/`、`icon.ico`、`icon.icns`、`FINAL_README.md`，并从 B3 `generated/` 追加 tray 三件（与 final 无重复）；模块文件 = 28（24 资产 + README/LEGAL_SELF_BUILD/MANIFEST/AGENTS），逐文件字节/SHA256 见模块 `MANIFEST.md`。
- **U15 推荐包**：⑥ 保留（provider registry 真名 / home「Qwen｜CherryAI」事实标签）；⑦ `LEGAL_SELF_BUILD.md` 已落，PrivacyPopup 入口保留；⑧ 保留兼容别名（目录/环境变量/日志路径/issue-reporter 目标），不改；⑨ 面外 374 文件 / 2,337 命中 → 独立「面外标识清理批」，本批不执行；⑩ translate 9 排序修复（语义/键不变），`pnpm i18n:check` exit 0；⑪ f26 W2 对账转 f26 登记。
- **残余**：⑨ 另批；⑪ f26 W2；V1–V3 未启动（随终裁归档，后续可选）。
- **证据**：`test_reports/f30/b2_logo/final/`、`test_reports/f30/b3_assets/generated/`；模块 `MANIFEST.md` 自检；`pnpm i18n:check` exit 0。

### 终态处理
- 见 ⑦。
