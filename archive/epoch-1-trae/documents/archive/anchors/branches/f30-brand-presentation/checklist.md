# f30 品牌与表现层统一 · 证据面（checklist.md）——Eureka Agent

> **锚位**：f30 四锚「证据面」。**定位**：承载**判据 → 独立证据映射 / 逐工作包证据 + 复算命令 / 三值检查点 / 双通道测试计划 / 重开条件**。读者 = 验证者、接续者、GN-004。
> **纪律**：**判据无独立证据 = 未定义**。勾选至多表示动作完成，**闭合须证据**。
> **修订记录 v1（2026-10-15）**：初版。
> **修订记录 v2（2026-10-15）**：F2——B1/B4 复算命令改 `rg -n -e …` 多模式 + §二加「红先证两跑」注；F6——§1.2 B2 归属统一为「V5 前置、不承载支线判据」。
> **修订记录 v3（2026-10-15）**：GN-004 v2 复审=警示放行（F1 HARD 已真修复）；就地修正残留覆盖漏——N1（§二 B1 复算命令纳入 `packages/shared/**` + `-i` + `CherryHQ`/`cherry-studio`/`cherry-ai.com` 模式）；N2（§1.1/§1.2/§二 B5 纳入 `i18n/translate/*.json`）；N3（B1 窗口标题载体校正）；N4（补记主进程身份串模式）；O2（§一/§1.2 注明 B2 工作包级闭合信号=V5 记录）；N5（§五 重开条件记写面 vs §4.2 张力）。
> **修订记录 v4（2026-10-16）· 跨锚引用节号同步**：本文件对 `topology.md` 的引用按归一后新节号同步（§对照物清单：点级矩阵 §三 / 冲突图 §四 / 独立集 §五 / 调度 §六 / brief §八 / 假设 §十二 / 回退 §十；重开 §十三）；**本节号同步含他锚引用**（同批改 spec/tasks/note 三锚）。
> **修订记录 v5（2026-10-21，H1 终裁）**：H1 人类终裁 = f30 批准闭合；CP1/CP2/CP5 更新；新增品牌资产模块与 U15 证据行（⑩ `pnpm i18n:check` exit 0；模块 MANIFEST 自检）；CP3/CP4（V1–V3）未启动随终裁归档；残余 ⑨ 另批 / ⑪ f26 W2。仅改 f30 锚点 + 品牌模块 + translate 排序。

---

## 一、判据 ↔ 工作包双向覆盖（无漏无余）

### 1.1 判据 → 工作包（无漏）

| 判据 | 承载工作包 | 说明 |
|---|---|---|
| C-B（身份=Eureka Agent） | B1 | 含 `packages/shared/config/constant.ts` + 主进程身份串（`src/main/index.ts`/`ProtocolClient.ts`）；窗口标题载体=`src/renderer/index.html <title>` |
| C-BR（品牌资源无 cherry 残留） | B3 | 依赖 B2 |
| C-U（更新源铲净） | B4 | — |
| C-T（文案/链接清理闭合） | B5 | 含 `i18n/translate/*.json`（9 语言机翻） |
| C-S（侧边栏处理） | B6 | — |
| C-V（全局视觉一致） | V1/V2/V3 | V1 产基线、V2 动效、V3 兜底 |
| C-EV（双通道+证据齐） | 全部 | 汇总 |

### 1.2 工作包 → 判据（无余；B2 为 V5 前置例外）

| 工作包 | 承载判据 |
|---|---|
| B1 身份落地 | C-B |
| B2 logo 定稿 | —（**V5 前置，不承载支线级 C 判据**；其**工作包级闭合信号 = V5 记录**；相关判据由 B1/C-B、B3/C-BR 承载） |
| B3 资源置换 | C-BR |
| B4 更新铲除 | C-U |
| B5 文案清理 | C-T |
| B6 侧边栏 | C-S |
| V1 视觉基线 | C-V |
| V2 动效统一 | C-V |
| V3 兜底收敛 | C-V |

> **核对结论**：7 判据 ↔ 9 工作包双向覆盖，无漏（每判据有承载）；无余（每工作包有承载，**例外 B2**）。B2 作为 B1/B3 的 [V] 前置，**不承载支线级 C 判据**——其**工作包级闭合信号 = V5 记录**（`test_reports/f30/b2_logo/V5_decision.md`）。

## 二、逐工作包证据 + 复算命令

> 证据落点 = `test_reports/f30/<wp>/`；每包须含 **器械自检证据** + **红先证（两跑）证据** + 正向断言结果。

| 工作包 | 独立证据 | 复算命令（示例，执行者按实况补全） |
|---|---|---|
| B1 | 身份字符串扫描报告 + typecheck 输出 | `rg -n -i -e "Cherry Studio" -e "CherryStudio" -e "CherryHQ" -e "cherry-studio" -e "cherry-ai" -e "cherry-ai.com" -e "cherrystudio" -e "kangfenmao" cherry-studio-v1.9/package.json cherry-studio-v1.9/electron-builder.yml cherry-studio-v1.9/packages/shared/config cherry-studio-v1.9/src/renderer/index.html cherry-studio-v1.9/src/renderer/src/config cherry-studio-v1.9/src/main`（对照白名单）；`pnpm typecheck` |
| B2 | V5 裁决记录（应用名+logo 定稿） | 人工核对 `test_reports/f30/b2_logo/V5_decision.md` |
| B3 | 图标资源对照（尺寸齐全 + 哈希≠cherry）+ 启动截图 | `Get-FileHash cherry-studio-v1.9/build/icons/*`（对照改动前快照）；启动 screenshot |
| B4 | publish 静态断言 + 网络观测（无更新检查）+ DOM 无入口 | `rg -n -e "publish" -e "releases.cherry-ai.com" -e "checkForUpdates" cherry-studio-v1.9/electron-builder.yml cherry-studio-v1.9/src/main/services/AppUpdater.ts`；CDP 网络记录 |
| B5 | 残留扫描清单（脚本 + 白名单）逐项闭合 + i18n 校验（含 `i18n/translate/*.json` 9 语言） | `python test_reports/f30/b5_copy/scan_brand.py`（扫描面含 `i18n/locales/` + `i18n/translate/`；红先证：注入假 cherry 串→必红）；`pnpm i18n:check && pnpm i18n:hardcoded:strict` |
| B6 | V5c 判定记录 + DOM（无冗余「智能体」入口，eureka 入口可达） | `querySelector` 命中断言（`sidebar_title`/nav 锚点）；启动 DOM 快照 |
| V1 | V5b 裁决记录（视觉一致基线） | 人工核对 `test_reports/f30/v1_baseline/V5b_decision.md` |
| V2 | reload 证据（timeOrigin 变 + nav_type=reload）+ 呼吸点 computed style/截图 | CDP reload 探针 + `getComputedStyle` 断言（对齐基准 + 点色） |
| V3 | 一致清单闭合 + 人类坐签⑤记录 | 逐项核对清单 + 坐签记录 |
| H1 品牌资产归档 | `modules/模块11_品牌资产/` 24 项资产 + README/LEGAL/MANIFEST/AGENTS；MANIFEST 逐文件字节/SHA256 自检 | `Get-FileHash` 对照 MANIFEST；模块文件数 28 |
| U15 ⑩ i18n 排序 | translate 9 文件按 `sortedObjectByKeys` 排序；语义/键不变 | `pnpm i18n:check`（2026-10-21 exit 0） |

> **B1/B4 扫描命令的红先证（两跑，F2）**：`rg` 须用 **`-e` 多模式**（**禁用 `\|`**——在 rg 中 `\|` 为正则**字面竖线**，恒不命中＝假绿）。**RED** = 对 **cherry 原样**（未改）跑 → 期望**命中**（证明模式有效、扫描非恒空）；**GREEN** = 对 **f30 改后**跑 → 期望**无命中**。两跑均成立方可判 C-B/C-U；若恒不命中即模式失效 → 判「当前不可判定」。
> **N1 补注（v3）**：B1 命令**加 `-i`（大小写不敏感）**并纳入 **`packages/shared/**`**（`constant.ts::APP_NAME='Cherry Studio'`）+ **主进程身份串模式**（`CherryHQ`/`cherrystudio`/`CherryStudio`/`com.kangfenmao.CherryStudio`）——**旧模式漏此面即假绿**（N1 根因）。

## 三、检查点（三值）

| 检查点 | 判据 | 状态（三值） |
|---|---|---|
| CP0 本 spec 四锚齐 + GN-004 T1 通过 | T1 无 HARD | **已闭合**（T1 已执行 = 警示放行） |
| CP1 品牌段 [V] 门 | V5 / V5c 裁决 + GN-004 | **已闭合**（V5/V5c 已裁 2026-10-17） |
| CP2 品牌段工作包收口 | C-B/C-BR/C-U/C-T/C-S + 双通道全绿 | **已闭合**（B1–B6 完成；R0–R5 证据在案；H1 终裁 2026-10-21） |
| CP3 视觉收敛段 [V] 门 | V5b 裁决 + GN-004 | **未启动**（H1 终裁：V1–V3 随 f30 归档，后续可选） |
| CP4 视觉收敛段收口 | C-V（含人类坐签⑤） | **未启动**（H1 终裁：V1–V3 随 f30 归档，后续可选） |
| CP5 交付前 T3 + 人类批准 | C-B/C-BR/C-U/C-T/C-S/C-V/C-EV 满足 | **已闭合**（H1 人类终裁 2026-10-21；GN-004 T3 未执行） |

> **前置依赖检查点**：视觉收敛段（CP3/CP4）**必须**在 UI 支线（f25–f29）收口（S5 CP4「UI 支线收口」）之后进入（I8）。

## 四、双通道测试计划与机测纪律

> 详表见 [tasks.md §三](file:///d:/eureka_agent/.trae/specs/f30-brand-presentation/tasks.md)。**要点**：每工作包含通道 A（过饱和机械化）+ 通道 B（UI 级机测）；两通道全绿才进人类活测。**f30 通道 B 判定「提示词注入范式不适用」**（不驱动 agent 行为链，属纯 UI 形态类），理由与判据见 tasks.md §三。**例外**：B2/V1 为纯人类裁决型，**通道 B 不适用**（人类 V5/V5b 裁决归 [V] 记录，见 tasks §三）。

**机测纪律（红线）**：
- **器械自检**：报红/绿前须提交「观测动作确实发生」证据（reload/DOM/注入/进程/网络 类）；不成立 → 判「当前不可判定」。
- **红先证（两跑制）**：新增/修改判据先证能红（RED=反事实断言期望 `AssertionError`；GREEN=正向断言）；两跑成立方判非恒真。

## 五、重开条件（对齐 topology §十三）

| 触发 | 动作 |
|---|---|
| 人类对 V5/V5b/V5c 裁决与假设不符 | 重评 B1/B2/V1/B6 与排程 |
| 刺探暴露侧边栏与 eureka 入口强耦合 | 重评 B6 |
| UI 支线（f25–f29）落地形态与 §6.3 所有权图不符 | 重评 V 段收敛范围 |
| cherry 渲染层写面与 f27 实况冲突 | 重评占位避让与 W1 排程 |
| 外部漂移（cherry 基底升级 / electron-updater 变更） | 重评 B4 与回退锚点 |
| **f30 写面扩张至 cherry 本体 vs `AGENTS.md §4.2`「本体零改动」张力（N5）** | **待人类裁决**（§4.2 定向改造清单外的表现层写面授权）；未裁决前 B 段不落地；不实际改 `AGENTS.md` |
| H1 终裁后品牌资产需变更 | 人类显式授权 + 更新 `modules/模块11_品牌资产/MANIFEST.md` + 新批次留痕 |
| ⑨ 面外 374/2,337 标识清理启动 | 独立「面外标识清理批」，不在 f30 内执行 |
| ⑪ f26 W2 对账发现载波/接口差异 | 转 f26 W2 处置，不回灌 f30 闭合结论 |

## 六、T1 对照物清单（GN-004 必备输入）

- [x] spec.md（定形面）
- [x] topology.md（结构面）
- [x] tasks.md（执行面）
- [x] checklist.md（证据面，本文件）
- [x] 工作包级点级矩阵（topology §三，六列）
- [x] 工作包级冲突图（topology §四）
- [x] 工作包级最大独立集（topology §五）
- [x] 调度设计（topology §六）
- [x] 逐工作包委派 brief（topology §八）
- [x] 逐次委派台账（tasks §一/§二/§四）
- [x] 双通道测试计划（tasks §三 / 本文件 §四）
- [x] 假设清单（topology §十二）
- [x] 回退点清单（topology §十）
- [x] note.md（三段交接 + 未闭合项）

**缺任一 → 探针⑥红 → 阻断（组织不可评定）。当前：全在案。**

## 七、锚点闭合校验清单（交付前）

- [x] spec 四锚闭合信号全部满足（H1 人类终裁 2026-10-21；C-V/V1–V3 未启动随终裁归档）
- [x] note 终态处理已标注（⑦ 吸收完毕 / 归档）
- [x] `.trae/documents/` 变更记录已填最终结果（本批按人类限定写面未新建；变更留痕 = note §⑤ U15-H1 + 本节 §八）
- [x] 三段交接结构完整（过程 + 状态 + 结果；spec §十一 (0)~(3)）
- [x] 未闭合项已显式标记（⑨ 另批 / ⑪ f26 W2 / V1–V3 未启动）
- [x] 支线锚点更新含 `topology.md`（§十四 append-only H1 登记；结构面未变）

## 八、H1 终裁记录（2026-10-21）

- **人类裁决（H1）**：f30 批准闭合。闭合方式 = 人类终裁；GN-004 T3 未在本批执行。
- **品牌资产模块**：`modules/模块11_品牌资产/`——24 项资产（B2 final 的 brand_assets/fonts/icons/icon.ico/icon.icns/FINAL_README + B3 tray 三件）+ README/LEGAL_SELF_BUILD/MANIFEST/AGENTS，共 28 文件；MANIFEST 逐文件字节/SHA256 自检通过。
- **U15 推荐包**：⑥ 保留（provider registry 真名/home 事实标签）；⑦ `LEGAL_SELF_BUILD.md` 已落，PrivacyPopup 入口保留；⑧ 兼容别名保留不迁；⑨ 面外 374/2,337 → 独立批，不执行；⑩ translate 9 排序修复，`pnpm i18n:check` exit 0；⑪ 转 f26 W2。
- **残余**：⑨ 另批 / ⑪ f26 W2 / V1–V3 未启动（后续可选）。
