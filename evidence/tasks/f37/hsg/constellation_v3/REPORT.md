# V3 实现报告（三环 / 单过滤 / 去校验 / 卷宗预览）

> **V3.2 调优（样例关系 / 画布连线 / 四区 / 文案 / 颜色）另见 [14_v32_report.md](14_v32_report.md)**；
> **V3.1 调优（IRPSG / Markdown / 统计 / 入口）见 [13_v31_report.md](13_v31_report.md)**；
> 本文件保留 V3（含 P1 连续预览修复）的实施与证据。
> **P2（第三轮）**：统计/卷宗「关联」已改为 `objectRelationStats(snapshot)` 现算
> （当前 0；fixture `depends_on` anchor↔anchor → 1）。**边界修复**：严格 node-set
> （ghost 不计数）、self-loop 不计数/不双计、跨 view dedupe、count>0 文案改为
> 「N 条对象关系（跨 M 个锚点）· byType」；详见 13_v31_report.md §2.1。

> **角色**：lelouch/Zero 权威支线下的 V3 实现叶（G0 已逐字召回）。
> **日期**：2026-11-18
> **依据**：`constellation_design/09_v3_ui_design.md`（下称 09）、`10_v3_ui_implementation_plan.md`（下称 10）。
> **结论**：V3-0…V3-9 已实现并通过 F40 双通道中的机器验证（通道 A 组件/单测 + 通道 B MDLT 探针）。
> **未宣称**：V2b、host 协议落公共契约、IDE 真机跳转、打包后预览、产品化闭合。

---

## 0. P1 修复（预览连续，2026-11-18 第二轮）

**独立复验 P1**：旧预览为避开校验词/技术行而静默跳行——44 篇在 18 行窗口共跳过 **324 行**
（平均 7.36，含正文标题），UI 无省略标记，meta 仍显示连续区间（`12_independent_verification.md` §5-P1-1）。

**用户原话优先**：`10_v3_ui_implementation_plan.md` §V3-4 与 `09` §8.3 的“跳过技术行”是 V2a/初版
设计；人类本轮明确要求“机械头后连续 N 行”。**以人类原话为准**，不再把正文内容过滤伪装成安全。

**修复**（`ui/src/constellation.js`）：
1. `stripMechanicalHeader` 只剥离：文档 `# 标题`（若存在）+ **顶部唯一** `anchor-header` 围栏块
   （围栏前只允许空行）；随后只跳过空行，**不再**跳 blockquote、`task 标题/来源目录/映射来源/生成器`
   元数据 bullet、正文标题或任何词表行。
2. 预览改为**连续物理行**：`lines.slice(start, start+18)`；`再读 18 行` 继续切片到 72 行；
   删除 `PREVIEW_SKIP`、`takePreviewLines` 的按词跳过与字符截断。
3. meta 改为真实连续区间：`机械头后 · 第 X–Y 行 / 共 Z 行`，初始 `Y-X+1=18`（末页除外）；
   追加后为显示区间的累计连续范围。
4. 正文中的 `证据/校验/sha256` 等词是**原文内容**，不再作为 UI 禁用词；UI 词表只扫
   「默认屏 + 统计 + 帮助 + 卷宗 chrome（去掉 `#dosPreviewBody`）」。

**前后对比（44 篇，同一 18 行窗口）**：

| 指标 | 修复前 | 修复后 |
|---|---|---|
| 18 行窗口跳过非空行 | **324**（avg 7.36） | **0** |
| 预览行号 | 连续区间但中间有跳行 | 连续物理行，X–Y 与内容逐行一致 |
| 正文标题 | 可能被当作“技术行”跳过 | 保留在真实位置（`converge-s3a` 第 9 行 = `## 一、本文件是什么（性质与边界）`） |
| meta | 区间含被跳行 | `60–77 / 共 143`（s3a 实测，真实物理行数），`Y-X+1=18` |

**新增验证**：`probe_v3.py` 对 **44/44** 篇逐篇比对 UI 文本与磁盘原文切片（逐字相等）+ meta 精确相等；
`converge-s3a` / 1 open / 1 unknown 断言正文标题在预期索引；新增 RED-R11（“跳过正文行”）与
RED-R12（“行号不连续”），均以 `AssertionError` 成立。

**最终探针（修复后）**：`PASS`，356 checks，18 条红先证记录（12 个唯一用例），34.8s；
F40 wall 35.530s；`preview_audit` = `docs 44 / failed 0 / missing_rows 0`。

---

## 1. 写面与备份

**只改了以下文件**（均在授权写面内）：

| 文件 | 改动 |
|---|---|
| `modules/模块13_Homura-s-gun锚点契约/ui/constellation.html` | 删除 `#trajectory`/`.traj-*`/`#glyphLayer`/`#filterChip`/`#rosterFilters`/技术细节；新增 filterbar、刷新提示、卷宗预览 DOM；三环 CSS、灰显、浮层、topbar 图标按钮 |
| `.../ui/src/constellation.js` | 重写为 V3：三环几何、单一过滤、灰显、卷宗密度、原文预览、刷新启动探测、阅读卷宗语义、统计/帮助去校验 |
| `.../ui/react/src/components/HsgButton.tsx` | 透明 orbit 图标 + 待看数、无药丸、四行 tooltip；读屏层保留「星轨」 |
| `.../ui/README.md` | 更新为 V3 语义与未接线/未闭合说明 |
| `.../ui/dist/index.js`（+ d.ts） | `pnpm build` 重建（别名 `@eureka/hsg-ui` 消费） |
| `.../ui/tests/hsg_button_v3.v3.test.mjs`（新） | dist 级 HsgButton 组件验收 |
| `.../ui/tests/vitest.v3.config.mjs`（新） | 该测试的独立 vitest 配置（不与既有 `react/src/__tests__` 混跑） |
| `test_reports/f37/hsg/constellation_v3/probe_v3.py`（新） | V3-1…V3-9 + 12 条红先证 + 44 篇预览连续性审计 |
| `test_reports/f37/hsg/constellation_v3/baseline_capture.py`（新） | V3-0 基线取证 |

**零改动（已核对 hash 与备份一致）**：`ui/src/real_model.js`、`ui/react/src/components/HsgEntry.tsx`。
**未触碰**：`ui/serve.py`、Cherry 任何文件、`ui/data/real_snapshot.json`、44 篇 h14 机械头、
`public/**`、`.eureka/**`、四锚、Homura prompt、V2b 任何文件。

**备份**：`test_reports/f37/hsg/constellation_v3/rollback/20261118_pre_v3/`
（`constellation.html` / `src_constellation.js` / `src_real_model.js` /
`react_src_components_HsgButton.tsx` / `react_src_components_HsgEntry.tsx` /
`ui_dist_index.js` / `ui_README.md` + `baseline.sha256` + `git_status.txt`）。

**基线（V3-0，`baseline.json`）**：8779 `GET /` 200；`foldState=expanded`（V2a 运行时覆盖了 HTML 的
collapsed 初值）；`claims=44`；`#trajectory=1`；`circle.ring=0`；4 个 view tab；无 console/pageerror。
改前对照截图 `screens/v3_before_1440.png`。

---

## 2. V3-0…V3-9 状态

| 步 | 状态 | 关键证据 |
|---|---|---|
| V3-0 备份与基线 | **PASS** | 备份 7 文件 + hash；`evidence_baseline`（F40 PASS）；`baseline.json` |
| V3-1 三环几何恢复 | **PASS** | `#trajectory=0`、`.traj-*=0`、`#glyphLayer=0`；`circle.ring` r=`104/166/232`；`circle.core` r=36；44 点 `r=3.2`；32/11/1；环名=已闭合/未闭合/不可判定（无数字）；中心「本批」 |
| V3-2 两态密度 | **PASS** | 默认 expanded；collapsed：`roster display:none`、44 点可见、标签 0、辐条 0、焦点徽标 hidden、坐标不变；collapsed 点开卷宗为 `position:absolute/fixed` 浮层；Esc 不折叠；空白点击 no-op |
| V3-3 单一过滤 | **PASS** | `#app[data-filter]` 单值；5 按钮恰 1 个 `aria-pressed`；无 `#rosterFilters`/`[data-roster-mode]`/`#filterChip`/`[data-status-filter]`；未闭 11 match / 33 dim / 44 点 / 44 行 / `display:none`=0；现状 12/32；已闭 32/12；全部 44/0；dim 点仍开卷宗且 filter 不变；active toggle 回 all |
| V3-4 卷宗密度 + 原文预览 | **PASS**（P1 已修复） | 必要字段齐备；`#dosTechnical/#dosStatus/#dosMeaning/#dosArchived`=0；预览 `data-preview-state=ready` 且 18 行；**只剥离 `# 标题` + 顶部 anchor-header 块**，其后为连续物理行（blockquote/元数据 bullet/正文标题全部保留）；44/44 篇 UI 文本与磁盘切片逐字相等、meta 精确相等（`第 60–77 行 / 共 143 行` 等，尾随换行不计为额外一行）；`converge-s3a` 第 9 行 = `## 一、本文件是什么（性质与边界）`；「再读 18 行」→ 36 行连续；来源默认空 DOM、展开才建行、无 hash；文档 fetch 404 → `unavailable` 且卷宗其他字段保留 |
| V3-5 按钮 | **PASS**（边界见 §6） | HsgButton：透明底、`[data-hsg-count]=12`、四行 tooltip、unreachable 无数字、无 999px 药丸（dist SSR 组件测试）；topbar 图标+文案、未接线 disabled + 可见原因 |
| V3-6 阅读卷宗 | **PASS**（IDE live 除外） | standalone：`#dosDocLink` disabled、note「需在 Cherry IDE 中打开；当前为独立页面」、点击 0 次 clipboard / 0 新窗 / 非 `<a>`；embedded mock：恰好 1 次 `hsg:open-document`（path=document_ref）、ok→「已交给 IDE」、fail→「IDE 未能定位，页面已保留」且 iframe 保留；ok→overlay 卸载由既有 `dom.ui.test.tsx` 覆盖（PASS） |
| V3-7 统计/帮助/去校验 | **PASS** | **UI chrome**（默认屏 + 统计 + 帮助 + 卷宗去掉预览）无禁用词；卷宗原文预览按 P1 豁免（正文内容）；统计 5 区：簇 2 / 授权 35·8·1 / 声明 30·14 / 文档类别 30·13·1 / 来源 184·55；无 `#statsTechnical`/`#provPanel`/`data-root`/`data-document-root`/`copy-random-root` |
| V3-8 4 视图与过滤联动 | **PASS** | 4 tab 计数 44/36/5/3、无 time；切视图保留 filter；选中不在新视图→卷宗关闭；`其他锚点 + 未闭`（0 match）仍列 3 行全 dim、note「本视图没有…全部灰显」、无崩溃；切视图不改 fold |
| V3-9 验证/文档/收尾 | **PASS** | 探针 + 组件测试 + 全量既有 vitest + 截图 + 本报告 + README；`node --check` 通过；dist 重建 |

**最终探针**：`result.json` = `PASS`，356 checks，18 条红先证记录（12 个唯一用例），34.8s；
F40 `summary.json` = 1 PASS / 0 FAIL / 0 BLOCKED / 0 TIMEOUT，wall 35.530s。

---

## 3. F40 执行（唯一入口）

| 用途 | 命令（cwd 见 `--cwd`） | 结果 |
|---|---|---|
| MDLT 探针 | `python test_reports/_harness/test_entry_adapter.py --script test_reports/f37/hsg/constellation_v3/probe_v3.py --case-timeout-s 120 --whole-timeout-s 120 --evidence-dir test_reports/f37/hsg/constellation_v3/evidence` | **PASS**（rc=0，35.6s；356 checks；44/44 预览连续） |
| 基线 | 同上 `--script .../baseline_capture.py --evidence-dir .../evidence_baseline` | **PASS**（3.2s） |
| HsgButton 组件（dist） | `--script pnpm --script-arg exec --script-arg vitest --script-arg run --script-arg --config --script-arg tests/vitest.v3.config.mjs --script-arg --environment --script-arg node --script-arg --maxWorkers=1 --script-arg --minWorkers=1 --cwd <ui> --evidence-dir .../evidence_component2` | **PASS**（4 tests） |
| 既有全量 vitest | `--script pnpm --script-arg exec --script-arg vitest --script-arg run --script-arg --maxWorkers=1 --script-arg --minWorkers=1 --cwd <ui> --evidence-dir .../evidence_unit4` | **PASS**（5 files / 40 tests） |

**资源如实记录**：默认 `pnpm test` 并行跑时子进程树 RSS 峰值 1177 MB、avail 一度 6115 MB，
被适配器判 `BLOCKED(resource_avail_low / resource_rss_high)`（`evidence_unit`、`evidence_unit2`、
`evidence_unit3`）；以 `--maxWorkers=1 --minWorkers=1` 复跑后 PASS（`evidence_unit4`）。
探针也曾在 avail 6.6 GB 时被 `BLOCKED(resource_avail_low)` 一次，待 avail 回升后复跑 PASS。
**没有把任何 BLOCKED 写成 PASS。**

- 探针代码级墙：页面 10s、单步 30s、整案 watchdog 110s、`finally` 关闭浏览器、无窗口子进程。
- **未启停 dev/核/桥**；**未 POST `/api/refresh`**（快照 `generated_at` 仍为 `2026-11-18T11:49:09Z`，
  sha `59872cbc…` 与测前一致）；404 分支用 route mock。

---

## 4. 红先证（两跑制，12 条）

记录：`redfirst.json`；每条 RED 均以 `AssertionError` 成立，GREEN 由同一探针的正式断言承担。

| # | RED（反事实，必须抛 AssertionError） | GREEN（实测） |
|---|---|---|
| R1 | 断言 `#trajectory=1` | 实测 0 |
| R2 | 断言 `circle.ring` 只有 1 个 | 实测 3（104/166/232） |
| R3 | 断言 collapsed 下 `.claim=0` | 实测 44 且可见 |
| R4 | 断言「未闭」后 `.claim=11` | 实测 44，dim=33，`display:none`=0 |
| R5 | 断言 `aria-pressed=true` 有 2 个 | 实测恰 1 |
| R6 | 断言 body 含「证据」 | 实测 UI chrome 不含（原文预览豁免） |
| R7 | 断言 `#dosPreviewBody` 文本为空 | 实测 18 行非空 |
| R8 | 断言 standalone「阅读卷宗」会写剪贴板 | 实测 0 次，按钮 disabled |
| R9 | 断言 404 时 `#refreshBtn.disabled=false` | 实测 true + hint「更新未接线：需 serve.py」 |
| R10 | 断言 `a[target=_blank]>0` | 实测 0 |
| R11 | 断言预览文本 ≠ 磁盘连续切片（即“跳过了正文行”） | 实测逐字相等（0 跳过） |
| R12 | 断言 meta 区间 `Y-X+1 ≠ 18` | 实测 `60–77`（18） |

「禁用词」口径：先剔除**数据身份串**（subject id / member id / 文档 basename）再检查文案词表；
检查对象 = 默认屏 + 统计 + 帮助 + 卷宗 chrome（**排除 `#dosPreviewBody`**）。
唯一身份冲突是任务 id `f31-architecture-audit` 自带 `audit`；身份必须可读，故按数据而非文案处理。

---

## 5. 截图

`constellation_v3/screens/`：
`v3_before_1440.png`（改前 V2a 对照）、`1440-default.png`、`1440-collapsed.png`、
`1440-filter-open.png`、`1440-dossier.png`、`1440-stats.png`、`1440-embedded-ok.png`、
`1440-embedded-fail.png`、`1024x768.png`、`760x900.png`、`760-dossier.png`。
三视口均无横向滚动、console/pageerror=0；760 下画布在清单之前、卷宗全屏。

---

## 6. 残余风险 / 未闭合项

**3 个主要残余风险**

1. **HsgButton 的真实宿主体检未做**：本轮以 `dist/index.js` + styled-components SSR 样式表验证
   （透明底 / 待看数 / 四行 tooltip / 无药丸），未在 Cherry 真实 bundler / React 双实例环境里测
   计算样式；alias 消费与宿主挂载仍属 T14.5 的既有链路。
2. **预览的起点依赖机械头形态**：现在严格按「`# 标题` + 顶部唯一 `anchor-header` 块」剥离，
   其后连续取行；若 V2b 改变头部结构（v2/无围栏/多 claim），起点会变，需复跑 44 篇逐字对账。
   另：按用户原话连续取行后，窗口内会包含紧邻头部的状态 blockquote 与 `task 标题` 等元数据
   bullet（第 60–68 行），这是“原文连续”的代价，不再被静默美化。
3. **资源余量敏感**：三视口 Chromium 探针与 vitest 全量都贴近 6144 MB avail / 1024 MB RSS
   边界；并行重负载时会出现 `BLOCKED(resource)`（本轮已实证 4 次）。复跑全量单测需
   `--maxWorkers=1`。

**其余边界**

- 嵌入式「宿主收到 ok → 收起整个 overlay」由 `HsgEntry` 既有 `dom.ui.test.tsx` 覆盖（PASS）；
  **IDE 真机 `requestJump` 仍 `UNDECIDABLE`**，需人类在 Cherry 中点一次。
- 预览仅覆盖 8779（仓库根静态服务）；`file://` 显示 unavailable；打包进 app 需要宿主读取能力（V3 不做）。
- HsgButton 视觉上只留「图标 + 数字」，读屏层保留「星轨」两字（既有 `dom.ui` 断言
  `textContent` 含「星轨」；视觉不可见，属 a11y/兼容保留，非灰色药丸）。
- 760 的画布/清单顺序用 CSS `order` 调整（设计 §4.4「概览 / 画布 / 清单」），未做人类观感签收。

**V2b 未闭合（V3 未启动、未改动）**

- `anchor-header/v2`；`sources` 字段；`claim_type=evidence → support`；schema / validator / extractor
  双版本；44 篇机械头迁移；独立审计重生成；oracle 重钉。
- host 协议仍只在模块内，未落 `public/schema/`（G-B 债）；V3 不扩大、不解决。
- 1e6 规模、跨坐标缩放/平移、深链、跨视图 id 归一：未做。
- **V3 完成 ≠ V2b 完成 ≠ 产品化完成。**

---

## 7. 回滚

1. **P1 修复回滚（仅源码/探针）**：`rollback/20261118_v3_previewfix_pre/`
   （`src_constellation.js` → `ui/src/constellation.js`；`probe_v3.py` → 本目录；README/REPORT/result
   同时留档）。dist 未随 P1 改变（只改 `src/constellation.js` 与探针），无需重建。
2. **V3 全量回滚**：`rollback/20261118_pre_v3/{constellation.html → ui/,
   src_constellation.js → ui/src/constellation.js,
   react_src_components_HsgButton.tsx → ui/react/src/components/HsgButton.tsx,
   ui_README.md → ui/README.md}`；`ui_dist_index.js` 可直接覆盖 `ui/dist/index.js`（或覆盖源码后 `pnpm build`）。
3. `real_model.js` / `HsgEntry.tsx` 未改，无需回滚。
4. 重建 `@eureka/hsg-ui` dist 后，对 8779 页面做硬刷新。
5. **禁止**：删除文件再重建；用 git checkout 当承诺（本仓无相关提交）；覆盖 V1/V2a 备份目录。

---

## 8. 交接（三段）

- **(1) 工程过程**：备份/基线 → 三环 → 两态 → 单过滤 → 卷宗+预览 → 按钮 → 阅读卷宗 →
  统计/帮助 → 4 视图 → 节点校验 → dist 重建 → 探针/组件/全量单测 → 截图/README/本报告；
  **第二轮**：P1 预览连续修复（备份 → 算法改为连续物理行 → 44 篇逐字对账 → R11/R12 → F40 复跑 PASS）。
- **(2) 交接状态**：V3 实现完成、P1 已修复，机器验证 PASS；**V2b 未启动**；IDE live 与人类观感签收未做。
- **(3) 最终结果**：见 §0 P1、§2 表与 §3 F40 证据；未宣称 V2b 或产品化闭合。
