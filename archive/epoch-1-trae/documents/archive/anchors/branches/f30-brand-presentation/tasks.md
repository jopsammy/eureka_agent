# f30 品牌与表现层统一 · 执行面（tasks.md）——Eureka Agent

> **委派与审查口径**：本文件中的 `parallel-sub-agent` / `general_purpose_task` = Trae 时代别名 → opencode `general`；`general` 可并行、可嵌套（`task` 权限 allow，`subagent_depth` 已启用）；不得据此断言「无 Task 工具」或「不能嵌套」。子代理可在自身委派范围内自行发起并闭环 GN-004 审查；不得越级自行宣称闭合；越级 / 人类裁决点返回闸门包 → 上级裁决 → 同一 `task_id` 续接。

> **锚位**：f30 四锚「执行面」。**定位**：承载 f30 的**批次 / [P]组 / 三值状态 / 逐次委派台账 / 回退点 / 双通道测试计划**。读者 = 执行者、主线程。**组织决策住 topology.md，本文件不复述。**
> **生命周期**：滚动；新工作走**追加批**（append-only）。
> **修订记录 v1（2026-10-15）**：初版——品牌段 B1–B6 + 视觉收敛段 V1–V3，逐次委派一行台账。
> **修订记录 v2（2026-10-15）**：F3——§三 B2/V1 通道 B 标「不适用（无提示词驱动行为链）」+ 新增「人类 [V] 裁决记录」列承载 V5/V5b/V5c，人类裁决不混列通道 B。
> **修订记录 v3（2026-10-15）**：GN-004 v2 复审=警示放行（F1 HARD 已真修复）；就地修正残留覆盖漏——D3(B1) 任务包内容补「含 `packages/shared/config/constant.ts` + 主进程身份串 + `src/renderer/index.html <title>`」；D9(B5) 补「含 `i18n/translate/*.json`（9 语言机翻）」；§三 B1/B5 通道 A 同步补相应断言。
> **修订记录 v4（2026-10-15，跨单元一致性就地修正）**：GN-004 T1 台账行回填为 **已执行 = 警示放行（2026-10-15）**（`actual agent id` = 缺失〔主线程直接拉起，未回填真实 ID〕）。仅改本支线目录，未触 core。
> **修订记录 v5（2026-10-16）· 跨锚引用节号同步**：本文件对 `topology.md` 的引用按归一后新节号同步（无自身 topology 节号引用；同批 spec/checklist/note 三锚已归一，本文件随批登记）；**本节号同步含他锚引用**。
> **修订记录 v6（2026-10-17，W1 启动首批回填）**：R0 两叶完成并回填真实 `task_id`——D1=`ses_eb6efdc52ffeFafaddDozV3Awl`（V5c 候选 A/B/C 已产出）、D2=`ses_eb6efc042ffe8mG55Fa2ChcHDc`（scan_brand.py + 白名单 + 红先证）；D3/D4/D5 待 V5/V5c 人类裁决后方可启动。仅改本支线目录。
> **修订记录 v7（2026-10-17，裁决批 GN-004 落实）**：GN-004 T2（裁决批材料审查）回填 = 警示放行（`ses_eb66d93afffeBzIM4Jz3a64Sxk`；观察 O1~O6，无 `[SOFT_BLOCK]`）；O1 状态同步已随批落实（spec v5 + note v5）；裁决批（V5/V5c/U9）已呈人类。仅改本支线目录。
> **修订记录 v8（2026-10-17，[V] 裁决落实）**：① **V5 = 应用名「Eureka Agent」批准 + logo = B2 先出候选 → 二次 V5**（记录 → `test_reports/f30/b2_logo/V5_decision.md`）；② **V5c = A 全切（含硬前置）+ 附带范围「一并裁撤（先出明细再裁）」**（记录 → `test_reports/f30/b6_sidebar/V5c_decision.md`）；**D5 重构** = D5a（方案/明细产出 → 呈简裁）→ D5b（全切实施）；③ **U9/N5 = 授权（按 spec §五 写面清单）**——§4.2 登记走 s5 P4 增补条文③链路（不随批直写核心资产）；④ D3/D4/D5 解除 V5/V5c 门（R1 可启动）。仅改本支线目录。
> **修订记录 v9（2026-10-17，R1 执行批回填）**：R1 三叶完成并回填真实 `task_id`——D3=`ses_eb5fc475dffege69QRXCZU3oWK`（B1 身份落地：通道 A 断言/扫描红绿 + typecheck + 通道 B 器械自检/标题红绿全绿；证据 → `test_reports/f30/b1_identity/`）、D4=`ses_eb5fc4042ffesYL0vquvVy1v5A`（B2 logo 三候选 + 派生规范已产出；**待二次 V5**）、D5a=`ses_eb5fc3b50ffelWU2WXF2Muiqam`（B6 A 全切方案/明细已产出；**待简裁**；D5b 未启动）。仅改本支线目录。
> **修订记录 v10（2026-10-18，R2 设计轮回填）**：人类裁决回执（2026-10-18）后重定向——**D4-r2**（resume `ses_eb5fc4042ffesYL0vquvVy1v5A`）：A（断面 E）造型选定、配色重开，六套配色方案已产出（→ `test_reports/f30/b2_logo/color_schemes/` + `preview.html` r2 区）；**D5a-r2**（resume `ses_eb5fc3b50ffelWU2WXF2Muiqam`）：按「Madoka 开关（拨动 / 状态二元展示器）」意图重构（→ `D5a_r2_plan.md` + `toggle_design/` + `D5a_brief_r2.md`）；Q4 核实 = ①保留〔机制在用〕/②保留+接线/③切干净。回执记录 → `test_reports/f30/{b2_logo/V5_decision.md,b6_sidebar/V5c_decision.md}` §三。仅改本支线目录。
> **修订记录 v11（2026-10-18，R3 批回填：B2 定稿 + B6 D5b 实施）**：① **D4-r3**（resume `ses_eb5fc4042ffesYL0vquvVy1v5A`）：配色定稿 = **03 Ember 暖橙**（人类逐字）——lockup 转曲 / 16-24 变体 / ico+icns 生成，终稿 kit → `test_reports/f30/b2_logo/final/`（供 B3/D6）；② **D5b-anim**（resume `ses_eb5fc3b50ffelWU2WXF2Muiqam`）：开关视觉主体改「logo 动态变换」（**火箭弃用**）；blackbox 联动调研（演出=模块10 启动演出，无正式事件 → **G-A** DOM 观测）+ 实施规格 + demo；③ **D5b-impl**（resume 同会话）：α→β→γ→δ 全链落地（开关/状态/迁移 '210'/守卫/U6/清理/AgentRow/Q4）+ 通道 A（绿 26/26 + typecheck RC0 + 回归）与通道 B（offset 30 幽灵口失败→offset 31：J1~J6 全绿 + 真实 engage 实况 + 反向序列 + 器械自检 + 清场释放）。回执 → 两份 decision 档 §四。仅改本支线目录。
> **修订记录 v12（2026-10-18/19，R4 收尾批回填）**：① **D4-r3b·D6**（resume D4）：人类「现在换开源字体」→ **Inter v4.001（OFL-1.1）重转曲**（许可/来源/sha256 入 `final/fonts/`）+ **B3 置换完成**（build/** 16 件 + 渲染层 2 图 = 18/18 全变化；tray 由 mark mono 派生）；② **D7·追加**（`ses_eb044fa30ffeZdgUyqInezITYI`）：`UPDATES_DISABLED` 门控 + publish 移除 + dev-app-update 中性化 + 三挂载移除 + **About 更新区移除** + 测试新语义（25/25 + 四格红证 7/7）；③ **D8~D10**（`ses_eb044f50cffewtmWOfqZkSHauN`）：i18n 令牌链——scan 436→244（−192）、translate 219 ops、sidebar_title=Eureka / agent_one=Eureka Agent；④ **波 2 合并 dev 批**（resume D5b，offset 32）：四域 red-green-ok（B3 视觉子项=环境不可判定，如实登记）；⑤ **D6-r2 微修**：托盘 tooltip→Eureka Agent + `cherry-text-logo.svg`→`eureka-text-logo.svg`；⑥ **GN-004 O1~O3 改注**（spec 就地+§9；O4/O5 原文待补传）；⑦ 回执 → 两份 decision 档 §五。仅改本支线目录。
> **修订记录 v13（2026-10-19，R5 残余清除批回填）**：人类裁定「**现在切。不应该到收口再做……传递性污染决策**」→ 两叶并行：① **残余清除·文案**（resume D8~D10，`ses_eb044f50cffewtmWOfqZkSHauN`）：onboarding CherryIN OAuth 登录链**整体去除**（4 组件 + 96 key-instances 删 + 24 中性化）；死键 **13 项（156 实例）+ AppMenu 微叶 5 项（60 实例）** 删除；**`i18n:check` 修复至 exit 0**（11 排序违例 + zh-tw 缺 10 键；**L1 亲跑复证 exit 0**）；② **残余清除·面外/配置**（resume D7，`ses_eb044fa30ffeZdgUyqInezITYI`）：`license/releases.html` 移除、privacy×2 中性化、builtin-agents/skills 品牌替换（plugins.json hash 重算）、Help 菜单块移除、`cloudflare-worker.js` / npm `publish` / `releaseInfo` 移除；断言 RED→GREEN + typecheck RC0。印刷残余（法律文本正式处置/功能标识迁移/面外大清单）→ U15 更新。**并发观察**：f33「上游技能清收」切净批在飞（非本批；零冲突核对在案）。仅改本支线目录。
> **修订记录 v14（2026-10-21，H1 终裁与品牌资产归档批）**：H1 人类终裁 = f30 批准闭合；新增 H1 收口批（主线程）：新建 `modules/模块11_品牌资产/`（24 资产 + 4 文档；MANIFEST 自检）+ U15 ⑥~⑪ 落实（⑩ translate 9 排序修复，`pnpm i18n:check` exit 0）；残余 ⑨ 另批 / ⑪ f26 W2；V1–V3 未启动随终裁归档。仅改 f30 锚点 + 品牌模块 + translate 排序。
> **状态标记三值**：`未开始` / `进行中` / `已完成（闭合）` / `阻塞` / `当前不可判定`（对齐 rules-5 §二）。

---

## 〇、任务总览（两阶段）

| 阶段 | 工作包 | [P]组 | [V]门 | 依赖 |
|---|---|---|---|---|
| **品牌段（W1）** | B1 身份 / B2 logo / B3 资源 / B4 更新 / B5 文案 / B6 侧边栏 | P1={B1,B2,B6} · P2={B3,B4} · P3=令牌序 | V5（B1/B2）· V5c（B6） | — |
| **视觉收敛段（UI 支线后）** | V1 基线 / V2 动效 / V3 兜底 | 串行 V1→V2→V3 | V5b（V1） | f25–f29 落地 |

> **执行模型**：主线程受人类指挥；工作包按 §〇 组并行/串行委派（`parallel-sub-agent`）；[V] 门由**主线程**拉起 GN-004 + AskUserQuestion。

---

## 一、品牌段：逐次委派台账（一委派一行）

| # | 批次 | 工作包 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| D1 | R0 | B6-刺探 | — | `general_purpose_task` | 刺探「智能体」侧边栏与 eureka 入口边界 | 仅传「读渲染层 nav/route/i18n」指令，不带未闭合判断 | 边界报告 + V5c 输入 | `test_reports/f30/b6_sidebar/` | cherry 原样 | ses_eb6efdc52ffeFafaddDozV3Awl | 已完成 |
| D2 | R0→R1 | B5-脚本 | — | `parallel-sub-agent` | 编写品牌残留扫描脚本（grep + 白名单） | 隔离：仅传扫描规则，不带品牌文案判断 | `scan_brand.sh/py`（f30 证据区） | `test_reports/f30/b5_copy/` | cherry 原文案 | ses_eb6efc042ffe8mG55Fa2ChcHDc | 已完成 |
| D3 | R1 | **B1** | P1 | `general` | 身份字符串全集落地（含 `packages/shared/config/constant.ts` + 主进程身份串 + `src/renderer/index.html <title>`） | 隔离：仅传「改身份串」brief + 白名单 | 身份落地 + 静态断言 | `test_reports/f30/b1_identity/` | cherry 原身份 | ses_eb5fc475dffege69QRXCZU3oWK | 已完成（闭合） |
| D4 | R1 | **B2** | P1 | `general` | eureka logo 候选（[V] 二次 V5） | 隔离：仅传设计约束 + V5 裁决要求 | logo 候选 3 套（矢量源）+ 派生规范 | `test_reports/f30/b2_logo/` | cherry logo | ses_eb5fc4042ffesYL0vquvVy1v5A | 已完成（定稿 03 Ember；见 D4-r3；B3 置换待 D6） |
| D5 | R1 | **B6-非i18n** | P1 | `general` | **V5c=A 全切**（左栏图标+顶栏 tab+页内 tab 移除）+ 硬前置（补左模式 eureka 入口 + agent 管理面去向方案）+ 附带明细（先出后裁）——不含 i18n；**D5a**（方案/明细 → 呈简裁）→ **D5b**（实施） | 隔离：仅传 nav/route 写面 + `V5c_decision.md` | 全切实施 + 前置方案 + DOM 证据 | `test_reports/f30/b6_sidebar/` | cherry 侧边栏 | ses_eb5fc3b50ffelWU2WXF2Muiqam（D5a 叶） | 实施完成（D5b α→δ；见 D5b-impl；待主线程验收） |
| D4-r2 | R2 | **B2-配色** | P2 | `general`（resume D4） | A（断面 E）配色深化——六套配色方案（人类重选） | 隔离：仅传人类答复原文 + 造型基座 A | 六套配色件（mark/mono/lockup/tokens/notes）+ preview/README r2 更新 | `test_reports/f30/b2_logo/` | cherry logo | ses_eb5fc4042ffesYL0vquvVy1v5A | 已完成（→ 定稿 03 Ember） |
| D5a-r2 | R2 | **B6-方向重构** | P2 | `general`（resume D5a） | 开关意图重构——Madoka 开关设计 + 会话栏呈现推演 + 关闭态设计 + Q4 性质核实（不再逐题呈裁） | 隔离：人类答复原文 + Madoka 定义（AGENTS §5.4）+ r1 产物 | `D5a_r2_plan.md` + `toggle_design/`（5 SVG）+ `D5a_brief_r2.md` | `test_reports/f30/b6_sidebar/` | cherry 侧边栏 | ses_eb5fc3b50ffelWU2WXF2Muiqam | 已完成（→ 批准；实施见 D5b-impl） |
| D4-r3 | R3 | **B2-定稿** | P3 | `general`（resume D4） | 配色定稿（03 Ember）+ 转曲 / 16-24 变体 / ico-icns | 隔离：仅传选色逐字 + 遗留项清单 | 终稿 kit（`final/`）+ B3 资产图 | `test_reports/f30/b2_logo/` | cherry logo | ses_eb5fc4042ffesYL0vquvVy1v5A | 已完成（定稿；B3 置换待 D6） |
| D5b-anim | R3 | **B6-动效** | P3 | `general`（resume D5a） | logo 动效设计 + blackbox 联动调研 + 可预览 demo | 隔离：人类动效逐字 + 模块10 只读 | 动效规格 + survey + demo | `test_reports/f30/b6_sidebar/` | cherry 侧边栏 | ses_eb5fc3b50ffelWU2WXF2Muiqam | 已完成（G-A 决策在案） |
| D5b-impl | R3 | **B6-实施** | P3 | `general`（resume 同会话） | α→β→γ→δ 全切实施（开关/清理/会话栏/Q4）+ 双通道机测 | 隔离：r2 计划 + 动效 spec + 决议 | 实施 + 通道 A/B 证据 | `test_reports/f30/b6_sidebar/d5b/` | cherry 侧边栏 | ses_eb5fc3b50ffelWU2WXF2Muiqam | 实施完成（双通道全绿；待主线程验收） |
| D6 | R2 | **B3** | P2 | `general` | 品牌资源置换（依赖 B2） | 隔离：仅传资源清单 + B2 定稿件 | 图标族/logo/tray 置换 | `test_reports/f30/b3_assets/` | cherry 原图标族 | ses_eb5fc4042ffesYL0vquvVy1v5A（D4-r3b 叶） | 已完成（18/18 置换 + 通道 A；波 2 静态 red-green-ok） |
| D7 | R2 | **B4-非i18n** | P2 | `general` | 更新源铲除（AppUpdater/electron-builder publish） | 隔离：仅传更新写面 | 更新禁用 + 网络观测 | `test_reports/f30/b4_updater/` | cherry 更新源 | ses_eb044fa30ffeZdgUyqInezITYI | 已完成（+追加批 About 更新区；通道 A 17/17；波 2 网络 red-green-ok） |
| D8 | R3 | **B4-i18n** | 令牌 | `general` | 更新入口/文案（获 i18n 令牌后） | 隔离：仅传 i18n 令牌占用段 | i18n 更新文案清理 | `test_reports/f30/b4_updater/` | cherry 更新源 | ses_eb044f50cffewtmWOfqZkSHauN（同叶链） | 已完成（死键 4×12 删除；存活键核留） |
| D9 | R3 | **B5** | 令牌 | `general` | cherry 文案/链接/反馈清理（含 `i18n/translate/*.json` 9 语言机翻；获 i18n 令牌） | 隔离：仅传扫描清单 + 白名单 | 清理清单闭合 | `test_reports/f30/b5_copy/` | cherry 原文案 | ses_eb044f50cffewtmWOfqZkSHauN（同叶链） | 已完成（scan 436→244〔−192〕；残余分类） |
| D10 | R3 | **B6-i18n** | 令牌 | `general` | 侧边栏 i18n（`sidebar_title`，获令牌） | 隔离：仅传 i18n 令牌段 | i18n 侧边栏清理 | `test_reports/f30/b6_sidebar/` | cherry 侧边栏 | ses_eb044f50cffewtmWOfqZkSHauN（同叶链） | 已完成（sidebar_title=Eureka；agent_one=Eureka Agent） |
| D4-r3b·D6 | R4 | **B2 字体·B3** | P4 | `general`（resume D4） | 开源字体重转曲（Inter OFL）+ B3 置换 + 通道 A | 隔离：字体指令 + FINAL 资产图 | 重转曲 lockup + 18/18 置换 + 证据 | `test_reports/f30/{b2_logo/final,b3_assets}/` | cherry 原图标族（pre_change 21 件） | ses_eb5fc4042ffesYL0vquvVy1v5A | 已完成 |
| D7·追加 | R4 | **B4 更新源** | P4 | `general`（resume D7） | 门控 + publish 移除 + 入口移除 + About 更新区 + 测试新语义 | 隔离：更新写面 + 判据 | 断言 17/17 + 测试 25/25 + 四格红证 | `test_reports/f30/b4_updater/` | cherry 更新源 | ses_eb044fa30ffeZdgUyqInezITYI | 已完成 |
| D8~D10 | R4 | **i18n 令牌链** | P4（令牌） | `general` | B4-i18n → B5 → B6-i18n（单写者独占；严格令牌序） | 隔离：扫描清单 + 白名单 + 令牌序 | scan −192 + translate 同步 + 分类残余 | `test_reports/f30/b5_copy/` | cherry 原文案 | ses_eb044f50cffewtmWOfqZkSHauN | 已完成 |
| 波2dev | R4 | **合并通道 B** | P4 | `general`（resume D5b） | B3/B4/D9/D10 四域合并 dev 观测（offset 32；领用前 bind 实测） | 隔离：观测点 + 机测纪律 | 四域 red-green-ok；B3 视觉=环境不可判定登记 | `test_reports/f30/b3_assets/evidence/wave2_dev/` | —（零写改） | ses_eb5fc3b50ffelWU2WXF2Muiqam | 已完成 |
| D6-r2 | R4 | **微修（tray·命名）** | P4 | `general`（resume D4） | 托盘 tooltip → Eureka Agent；`cherry-text-logo.svg` → `eureka-text-logo.svg`（+import） | 隔离：两项 + 断言 | 2 处改 + rename + 断言红绿 | `test_reports/f30/b3_assets/evidence/mini_fix/` | cherry 原名 | ses_eb5fc4042ffesYL0vquvVy1v5A | 已完成 |
| 残余清除·文案 | R5 | **B4/B5/B6 残余** | P5 | `general`（resume D8~D10） | 提供商品牌面（OAuth 登录链去除）+ 死键 13+AppMenu 5 + i18n:check 修复 | 隔离：人类裁定逐字 + 清单 | 处置清单 + check exit0 + 断言红绿 | `test_reports/f30/residual_clear/leaf1/` | cherry 原文案 | ses_eb044f50cffewtmWOfqZkSHauN | 已完成（含 AppMenu 微叶） |
| 残余清除·面外 | R5 | **resources 残余** | P5 | `general`（resume D7） | resources/** 清点处置 + Help 菜单 + cloudflare-worker + publish + releaseInfo | 隔离：人类裁定逐字 + 切/替 | 清单 + 3 文件移除 + 断言红绿 | `test_reports/f30/residual_clear/leaf2/` | 原文件快照 21 件 | ses_eb044fa30ffeZdgUyqInezITYI | 已完成 |
| H1 收口 | H1 | **品牌资产归档 + U15** | — | 主线程（非subagent） | 新建 `modules/模块11_品牌资产/`（复制 B2 final + B3 tray；README/LEGAL/MANIFEST/AGENTS）+ translate 9 排序 | 仅归档与排序，不动语义/其他支线 | 模块 28 文件 + MANIFEST 校验 + `i18n:check` exit 0 | `.trae/specs/f30-brand-presentation/` + `modules/模块11_品牌资产/` | 排序为语义等价（可用 `i18n:sync` 规范重生成）；模块删除需人类授权 | 主线程（非subagent） | 已完成（H1 终裁 2026-10-21） |

> **内核数**：品牌段外包 10 行（工作包 B1–B6 拆为逐次委派；同写面按令牌/分时拆 D4/D7/D8/D9/D10）。
> **i18n 令牌序**：D8 → D9 → D10（`locales/*.json` 独占）。
> **electron-builder.yml 分时**：D3(B1) → D7(B4)。

## 二、视觉收敛段：逐次委派台账

> **前置**：全部 UI 支线（f25–f29）落地；品牌段收口。**启动条件 = I8。**

| # | 批次 | 工作包 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| D11 | R4 | **V1** | — | `general_purpose_task` | 视觉基线梳理（[V] V5b） | 隔离：仅传「梳理不一致点」任务 + UI 支线产出清单 | 视觉一致清单 + 令牌基线 | `test_reports/f30/v1_baseline/` | cherry 现状观感 | 待回填 | 未开始 |
| D12 | R4 | **V2** | 串行(V1) | `parallel-sub-agent` | 动效一致性统一（`animation.css` + 使用处） | 隔离：仅传 V1 基线 + 动效写面 | 动效统一 + reload 证据 | `test_reports/f30/v2_motion/` | cherry 原 animation.css | 待回填 | 未开始 |
| D13 | R4 | **V3** | 串行(V2) | `parallel-sub-agent` | 兜底收敛（UI 支线交界，含嵌套逐项核对） | 隔离：仅传 V1 基线 + 交界清单 | 一致清单闭合 + 坐签⑤ | `test_reports/f30/v3_converge/` | 各 UI 支线产出原样 | 待回填 | 未开始 |

> **嵌套**：D13 内嵌「UI 支线交界逐项核对」子任务（仍工作包级）；执行者可再拆并行子委派，须回填台账。

## 三、双通道测试计划（AGENTS.md §4.10/§4.13）

> **原则**：每工作包**必须含通道 A + 通道 B**（**例外**：B2/V1 为**纯人类裁决型**、无提示词驱动行为链，**通道 B 不适用**，理由见下）；两通道全绿才进人类活测。**缺通道 B（且非上述例外）= 计划不完整。**
> **f30 通道 B 说明**：本支线为表现层/品牌类，**不驱动 agent 行为链**，故**可机测者**通道 B 采用 **UI 级机械化操作与断言手法**（启动观察 / screenshot / DOM / computed style / 网络观测），**判定「提示词注入范式不适用」并说明理由**（对齐 §4.13：纯 UI 形态类验证才允许以 UI 手法单独收口）。**B2（logo 设计定稿）/ V1（视觉基线梳理）无任何可驱动行为链**（设计件、视觉基线由人类审美/整体裁决），**通道 B 判「不适用」**；其人类裁决（**V5 / V5b**）记于 **[V] 记录列**，**不混列通道 B**。

| 工作包 | 通道 A（过饱和机械化） | 通道 B（UI 级机测：触发路径 → 机判判据 → 陷阱规避） | 人类 [V] 裁决记录 | 证据落点 |
|---|---|---|---|---|
| B1 | 身份字符串白名单静态断言（含 `packages/shared/**` + 主进程身份串）；typecheck | 启动 dev → 窗口标题（`index.html <title>`）/关于页名称=「Eureka Agent」（DOM 锚点命中>0） | V5（身份定稿；记录见 B2） | `test_reports/f30/b1_identity/` |
| B2 | 设计件存在性 + 派生规范断言 | **不适用**（无提示词驱动行为链；设计件由人类审美裁决） | V5 → `test_reports/f30/b2_logo/V5_decision.md` | `test_reports/f30/b2_logo/` |
| B3 | 图标资源哈希对照（无 cherry logo）；尺寸齐全断言 | 启动 → 任务栏/托盘图标为 eureka（screenshot 对照） | — | `test_reports/f30/b3_assets/` |
| B4 | publish 区/publish 指向静态断言；`AppUpdater` 默认禁用断言 | 启动 → 无更新检查网络请求（CDP 网络观测）；无更新入口（DOM） | — | `test_reports/f30/b4_updater/` |
| B5 | 残留扫描脚本（grep + 白名单，含 `locales/` + `translate/`）；`pnpm i18n:check`/`i18n:hardcoded:strict` | 启动 → 关键页无 cherry 品牌文案（DOM 文本核对） | — | `test_reports/f30/b5_copy/` |
| B6 | nav/route 静态断言；i18n `sidebar_title` 断言 | 启动 → 无冗余「智能体」入口，eureka 入口可达（DOM querySelector 命中） | V5c → `test_reports/f30/b6_sidebar/V5c_decision.md` | `test_reports/f30/b6_sidebar/` |
| V1 | —（人类裁决设备） | **不适用**（人类整体决策，非机测行为链） | V5b → `test_reports/f30/v1_baseline/V5b_decision.md` | `test_reports/f30/v1_baseline/` |
| V2 | `animation.css` 令牌断言 | reload → 呼吸三点对齐正文左边框 + 点色一致（computed style/截图） | — | `test_reports/f30/v2_motion/` |
| V3 | 一致清单静态核对 | 全观感比对（截图）；人类坐签⑤ | —（坐签⑤记于证据落点） | `test_reports/f30/v3_converge/` |

> **B2/V1 通道 B「不适用」归属（F3）**：二者的人类裁决（V5/V5b）为**价值判断 [V]**，归 **[V] 记录列**（V5→`b2_logo/V5_decision.md`、V5b→`v1_baseline/V5b_decision.md`），**不混入通道 B**（通道 B 仅承载机测行为链）。
> **H1 收口批（2026-10-21）**：通道 A = `pnpm i18n:check` exit 0 + 模块 MANIFEST 字节/SHA256 自检 + 文件数核对；通道 B = **不适用**（品牌资产归档与 JSON 排序均无提示词驱动行为链）。

**红线纪律（每案）**：
- **器械自检**（观测动作发生性）：reload 类=`timeOrigin` 变+`nav_type=reload`；DOM 类=目标锚点 `querySelector` 命中>0；网络类=请求确被发出；进程类=PID/端口 owner 一致。**不成立→判「当前不可判定」，不得报产品红/绿。**
- **红先证（两跑制）**：新增/修改判据先证能红（RED=反事实断言期望 `AssertionError`；GREEN=正向断言）；两跑都成立方判非恒真。

## 四、subagent 执行台账（rules-0 §四-11，字段不可删减）

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|
| D1 B6-刺探 | — | `general_purpose_task` | 边界报告 + V5c 输入 | ses_eb6efdc52ffeFafaddDozV3Awl | `test_reports/f30/b6_sidebar/` | cherry 原样 | 已完成 |
| D2 B5-脚本 | — | `parallel-sub-agent` | 残留扫描脚本 | ses_eb6efc042ffe8mG55Fa2ChcHDc | `test_reports/f30/b5_copy/` | cherry 原文案 | 已完成 |
| D3 B1 | P1 | `general` | 身份落地（含 `packages/shared/**`+主进程身份串）+ 断言 | ses_eb5fc475dffege69QRXCZU3oWK | `test_reports/f30/b1_identity/` | cherry 原身份 | 已完成（闭合） |
| D4 B2 | P1 | `general` | logo 候选 3 套 + 派生规范 | ses_eb5fc4042ffesYL0vquvVy1v5A | `test_reports/f30/b2_logo/` | cherry logo | 已完成（定稿 03 Ember；见 D4-r3） |
| D5 B6-非i18n | P1 | `general` | 方案/明细（D5a）→ 实施（D5b） | ses_eb5fc3b50ffelWU2WXF2Muiqam（D5a 叶） | `test_reports/f30/b6_sidebar/` | cherry 侧边栏 | 实施完成（D5b α→δ；见 D5b-impl；待验收） |
| D4-r2 B2-配色 | R2 | `general`（resume D4） | A 配色深化（六套）+ preview/README 更新 | ses_eb5fc4042ffesYL0vquvVy1v5A | `test_reports/f30/b2_logo/` | cherry logo | 已完成（→ 定稿 03 Ember） |
| D5a-r2 B6-r2 | R2 | `general`（resume D5a） | 开关重构方案 + 设计稿 + Q4 核实 | ses_eb5fc3b50ffelWU2WXF2Muiqam | `test_reports/f30/b6_sidebar/` | cherry 侧边栏 | 已完成（→ 批准；实施见 D5b-impl） |
| D4-r3 B2-定稿 | R3 | `general`（resume D4） | 终稿 kit（final/）+ B3 资产图 | ses_eb5fc4042ffesYL0vquvVy1v5A | `test_reports/f30/b2_logo/` | cherry logo | 已完成 |
| D5b-anim B6-动效 | R3 | `general`（resume D5a） | 动效规格 + blackbox survey + demo | ses_eb5fc3b50ffelWU2WXF2Muiqam | `test_reports/f30/b6_sidebar/` | cherry 侧边栏 | 已完成（G-A 在案） |
| D5b-impl B6-实施 | R3 | `general`（resume 同会话） | 全切实施 + 通道 A/B 证据 | ses_eb5fc3b50ffelWU2WXF2Muiqam | `test_reports/f30/b6_sidebar/d5b/` | cherry 侧边栏 | 实施完成（双通道全绿；待验收） |
| D6 B3 | P2 | `general` | 资源置换 | ses_eb5fc4042ffesYL0vquvVy1v5A（D4-r3b 叶） | `test_reports/f30/b3_assets/` | cherry 原图标族 | 已完成（18/18） |
| D7 B4-非i18n | P2 | `general` | 更新禁用 + 网络观测 | ses_eb044fa30ffeZdgUyqInezITYI | `test_reports/f30/b4_updater/` | cherry 更新源 | 已完成（+追加批） |
| D8 B4-i18n | 令牌 | `general` | i18n 更新清理 | ses_eb044f50cffewtmWOfqZkSHauN（同叶链） | `test_reports/f30/b4_updater/` | cherry 更新源 | 已完成 |
| D9 B5 | 令牌 | `general` | 清理清单闭合（含 `translate/*.json`） | ses_eb044f50cffewtmWOfqZkSHauN（同叶链） | `test_reports/f30/b5_copy/` | cherry 原文案 | 已完成（scan −192） |
| D10 B6-i18n | 令牌 | `general` | i18n 侧边栏清理 | ses_eb044f50cffewtmWOfqZkSHauN（同叶链） | `test_reports/f30/b6_sidebar/` | cherry 侧边栏 | 已完成 |
| D4-r3b·D6 | R4 | `general`（resume D4） | 字体重转曲 + B3 置换 + 通道 A | ses_eb5fc4042ffesYL0vquvVy1v5A | `test_reports/f30/{b2_logo/final,b3_assets}/` | cherry 原图标族 | 已完成 |
| D7·追加 | R4 | `general`（resume D7） | About 更新区 + 测试新语义 | ses_eb044fa30ffeZdgUyqInezITYI | `test_reports/f30/b4_updater/` | cherry 更新源 | 已完成 |
| D8~D10 | R4 | `general` | i18n 令牌链（单写者） | ses_eb044f50cffewtmWOfqZkSHauN | `test_reports/f30/b5_copy/` | cherry 原文案 | 已完成 |
| 波2dev | R4 | `general`（resume D5b） | 四域合并 dev 观测（offset 32） | ses_eb5fc3b50ffelWU2WXF2Muiqam | `test_reports/f30/b3_assets/evidence/wave2_dev/` | — | 已完成（B3 视觉=环境不可判定） |
| D6-r2 | R4 | `general`（resume D4） | 微修（tray tooltip + 资产重命名） | ses_eb5fc4042ffesYL0vquvVy1v5A | `test_reports/f30/b3_assets/evidence/mini_fix/` | cherry 原名 | 已完成 |
| 残余清除·文案 | R5 | `general`（resume D8~D10） | 处置清单 + check exit0 + 断言红绿 | ses_eb044f50cffewtmWOfqZkSHauN | `test_reports/f30/residual_clear/leaf1/` | cherry 原文案 | 已完成（含 AppMenu 微叶） |
| 残余清除·面外 | R5 | `general`（resume D7） | resources 清单 + 三项移除 + 断言红绿 | ses_eb044fa30ffeZdgUyqInezITYI | `test_reports/f30/residual_clear/leaf2/` | 原文件快照 21 件 | 已完成 |
| H1 收口 | H1 | 主线程（非subagent） | 品牌资产模块 + MANIFEST + U15 落实 | 主线程（非subagent） | `modules/模块11_品牌资产/` + 本目录 | 排序为语义等价；模块删除需授权 | 已完成（H1 终裁 2026-10-21） |
| D11 V1 | — | `general_purpose_task` | 视觉基线 | 待回填 | `test_reports/f30/v1_baseline/` | cherry 现状观感 | 未开始 |
| D12 V2 | 串行 | `parallel-sub-agent` | 动效统一 | 待回填 | `test_reports/f30/v2_motion/` | cherry animation.css | 未开始 |
| D13 V3 | 串行 | `parallel-sub-agent` | 兜底收敛 | 待回填 | `test_reports/f30/v3_converge/` | 各 UI 支线原样 | 未开始 |
| GN-004 T1（本 spec） | — | `GN-004` | 组织审查结论 | 缺失（主线程直接拉起，未回填真实 ID） | 本目录 | — | 已执行=警示放行（2026-10-15） |
| GN-004 T2（V5/V5c 裁决批材料审查） | — | `GN-004` | 检查点审查 | ses_eb66d93afffeBzIM4Jz3a64Sxk | 本目录 | — | 已执行=警示放行（2026-10-17；O1~O6，无 `[SOFT_BLOCK]`） |
| GN-004 T3（交付前） | — | `GN-004` | 交付前审查 | 未执行 | 本目录 | — | 未执行（H1 人类终裁直接闭合 2026-10-21） |

**降级规则**：若 `parallel-sub-agent` 不可用，记录降级路径（如 `general_purpose_task`）并保持台账可追溯。**`actual agent id` 禁止填状态描述**；未启动保持「待回填」。

## 五、依赖（Task Dependencies）

- R0 裁决/刺探（D1/D2）先行 → R1：`{D3,B1} ‖ {D4,B2} ‖ {D5,B6-非i18n}`（独立集）
- R2：`{D6,B3}（待 B2）‖ {D7,B4-非i18n}`（electron-builder.yml 分时，B1 之后）
- R3：i18n 令牌序 `D8 → D9 → D10`
- **R4（视觉收敛段）**：全部 UI 支线（f25–f29）落地 + 品牌段收口后启动
- 跨支线：f30 B6 ↔ f27 占位避让（W1 同波）
- 三段交接由 `spec.md §十一` + `note.md` 承载

## 六、追加批（append-only）

> 新工作以新批次入场（自带闭合判据/负责人/回退点），不污染既有闭合；追加不覆写。

- **H1 收口批（2026-10-21）**：品牌资产归档 + U15 落实；详见 §一 与 note.md §⑤ U15-H1。后续 ⑨ 面外标识清理批另立，不在本表内执行。
