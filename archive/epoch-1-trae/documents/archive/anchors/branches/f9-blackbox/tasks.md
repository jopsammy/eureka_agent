---
支线任务: f9-blackbox
文档: tasks（批次 / subagent 台账 / 闭合判据）
状态: 已闭合（2026-09-22 人类 [V] 批准闭合，blackbox 支线全面收官）——批 0/T1、批 1 [P]G1、批 2/T4、批 3 [P]G2、批 4/T6 已闭合；批 5/T8 机跑侧已闭合 + GN-004 交付前审查 = 警示放行（CAUTION-PASS，无 [SOFT_BLOCK]，2026-09-19）；T8 实机窗口已于 2026-09-19/20 推进（r10 清场重启实证 + 启动链路三连修复）；**2026-09-22 人类 [V] 批准闭合**（原话「批准。至此 blackbox 支线全面闭合。更新所有锚点，对齐现状」，见 spec.md §十(2)）；遗留观察项 O-2/O-5/O-7/O-8 登记备查（非阻断）。
依赖: spec.md §四不变量（I1-I5）、§三输出契约；详细规格见规划稿（融合稿）对应章节
---

> 📌 【上下文保留规则】本文件为核心规则文件，任何上下文压缩场景必须完整保留。
> 📌 【三段交接】本文件的三段交接（工程过程 / 交接状态 / 最终结果）统一由 `spec.md` §十承载，本文件不重列（GN-004 T1 第 1 轮 O-2 处置）。

> **【口径更正登记（2026-09-22）】** 原状态头表述为「执行中（批 0 / T1 + 批 1 [P]G1 + 批 2/T4 + 批 3 [P]G2 + 批 4/T6 已闭合；**批 5 / T8 机跑侧已闭合 + GN-004 交付前审查 = 警示放行（CAUTION-PASS，无 [SOFT_BLOCK]，2026-09-19）**——闸门 1 全绿（模块10 14 文件 129 passed + tsc 0 / cherry blackbox 46 / main 1262·0 failed / 契约 49 / typecheck web 18·node 39 基线逐数相等 blackbox 双零）+ M1–M16 机跑对账 + M11（BlackboxGuard 两级 ErrorBoundary）/ O1-1 / O-G3-2 三处施工闭合 + dist md5 `73F7398B…` 同步；闸门 2/3 如实登记「未跑」；**未闭合 = 实机挂账群（O-G2-5 四项 / T6 六项 / checklist §二①–⑧ / M11 墓碑观感 / R6·R7 实机确认）——窗口安排待人类；随后 [V] 终批 → 支线闭合**）」，原文保真 → `archive/assets/spec/20260922_改前快照/f9-blackbox__tasks.md`（rules-6 变更留痕：`20260922_模块0_锚点净化现状对齐.md`）。**同原子其余残留表述（GN-004 复审 `OV-a`）**：本档 §三批次台账 T8 行状态列 `进行中` 与 §五 中「未闭合…随后 [V] 终批」亦已被 **2026-09-22 人类 [V] 批准**取代——属**历史台账行**，按「不静默贴齐」纪律**保留原文**，以本登记 + spec.md §十 为取代依据。

# f9 黑盒真相感知系统 —— 任务分解

## 一、任务清单

> **编号映射**：下表 `T*` = 本支线任务号；`对应阶段` 列指向规划稿 §十 的 `P0–P7`。**规格细节一律引用规划稿章节，不在本表重列。**

| Task | 对应阶段 | 内容 | 依赖 | 闭合判据（预定义，可复算） |
|---|---|---|---|---|
| **T1** | P0 | **契约与真相面冻结**：s0201 产出 `public/schema/blackbox/` 四契约（`snapshot` / `frames` / `ipc` / `probes`），**`probes.schema.json` 须完整覆盖** N1–N7 的 `id`/超时/`enabledWhen`/`T_idle`/`phase`/`chainSegment`/`T_path_ok`；四契约各附**测试套件 + rubric**；`CHANGELOG.md` 四必填；`工程目录拓扑.md` v4（含 §六 参考仓隔离、§七 并行可行组）；**治理区隔第三域（观测域）登记**；并裁决规划稿 §十二 **#4 / #5 / #9**；**并出 #17（多窗口/多实例语义）一句话定义**；**并落地 #15（P0 收紧项）**：「结构元素」豁免改为白名单定义（仅"框 / 分隔 / 坐标基准"，且不得携带可读真值以外的信息），白名单落入契约或共享常量 | 无 | ① 四契约落盘且**测试套件全绿 + rubric 全覆盖**（逐字段可枚举）；② CHANGELOG 四必填齐备；③ 拓扑 v4 与第三域登记同步；④ `T_min`/`T_idle`/`T_path_ok` **三阈值表 + 标定依据**就位；⑤ #4/#5/#9/#17 各有裁决留痕；⑥ **#15 白名单定义已落盘且有留痕**（无白名单则 A1 括注的豁免口子未收紧，T1 不得闭合） |
| **T2** | P1 | **后端 add-only 补口**：`u0_http_bridge.py` 追加 **4 个**只读端点（N1–N4）+ `touch_unit()`；**并核实事件通道形态**（规划稿 §十二 #16 三级判据：SSE 断开事件 → 轮询连败 → 兜底哨兵帧） | T1 | ① 四端点可 curl 通且返回契约字段；② **既有 17 条路由逐条零改动**（基数已独立清点）；③ "禁止以 `stat`/`mtime` 反推模块活跃" **机械化断言**落地（源码不得出现对 `events.jsonl`/`.anchors/*.json` 的 `stat`/`mtime`）；④ 通道形态核实结论 + #16 落地路径写入变更文档；⑤ rules-6 变更文档 + s0601 契约补口（若涉既有字段） |
| **T3** | P2 | **模块10 立起**：构建链（`@eureka/blackbox`）+ `src/shared/`（五态词表、三面映射、`compress` 不变式、生命链几何与链线判定、节拍模型、投影纯函数）；**双向** depDag 断言（反向扫描**新建** + 显式 allowlist + **先红 fixture**）；模块级 `AGENTS.md`（s0301） | T1 | ① `vitest run` 全绿；② 规划稿 §2.1 判定区分表、§2.5 三条 `compress` 不变式、§4.3 链线两态阈值**逐条单测覆盖**；③ **空间序一致**断言（链 / 演出项（去 DEV）/ 面板区 1 前 5 行 三处序列相等；**不断言**点亮时间序）；④ 反向依赖断言**先红后绿**（allowlist 外插一行 `import` 必变红），消融后 SHA256 原样还原 |
| **T4** | P3 | **cherry 主进程探针层** `services/blackbox/` + `blackbox:` IPC + preload 面（宿主能力注入 + 两级节拍 + 快照组装） | T3 | ① **7 个探针（N1–N7）各自可独立触发并被观测**；② 规划稿 §九 各项预算逐项有断言（含 ① pulse 与 ② 链层采样的恒定性）；③ 核实 `monitorEventLoopDelay` / `getProcessMemoryInfo` 在 Electron 主进程的可用性（规划稿 §十二 #11）；④ dist 消费纪律验证（改 `src` 未 rebuild 时行为不变 ⇒ 证明经 dist） |
| **T5** | P4 | **生命链**（5 节点 + 链线）+ **启动演出** + 反假死双件（② 呈现降级为默认；① 须单独 [V]）；**形态对照物 = `sandbox/blackbox_mockup/index.html`**（静态稿、非 runtime 产出、不含真实遥测；数值逐字可信但章节指针失真——见 spec §八 O2-2，**P4 启动第一件事即修正样张指针**（GN-004 第 3 轮 O3-2）；实现以融合稿 §四/§六 冻结值为唯一权威，样张只做形态对照、不做真相源） | T4 | ① kill 桥接 → 链上 BRG ≤1 采样周期转赤；② **挂起**桥接 → BRG 转**暗格而非**赤色；③ 冻结主进程 → 链线转断续；④ 最小化窗口不得呈现为冻结；⑤ 链面**零周期定时器**断言（无 `setInterval`/`rAF` 常驻）；⑥ 演出六项**空间序**=链序、耗时全为实测；⑦ 实机核实系统按钮避让间距（**不得依赖行号推断**）；⑧ **形态与对照物逐格比对**（比对清单 = 融合稿 §4.4/§6.4 冻结值引用，不复制数值），差异项须留痕裁决 |
| **T6** | P5 | **黑盒面板**：二维三角色版式五区 + TIMELINE + as-of 自证 | T5 ∥ T7 | ① 五区数据各自可回链（逐值给出探针字段与时刻）；② **空闲时 EVENT FLOW 定格**（抓帧逐像素相同）；③ 三面词表不混写；④ 版式四条不变量可机械断言（见规划稿 §6.2） |
| **T7** | P6 | **诊断导出**：快照包（`snapshot.json` / `timeline.jsonl` / `bringup.log` / `README.txt`） | T4 | ① **桥接已死状态下导出仍成功**；② 缺失字段为 `null + reason`（**不省略、不填默认值**）；③ 含链线判定依据（`PULSE AGE` + `T_path_ok`）+ dist md5 + `seq` 游标；④ `README.txt` 为**模板化事实摘要**（非 LLM 生成）；⑤ 隐私口径按 T1 裁决（#9）落地 |
| **T8** | P7 | **三重闸门 + 交付前审查**：s0402 顺序（单测 → E2E → Mock 回归）+ GN-004 交付前审查 | T6 | ① 三闸门**按序**通过（无条件的闸门如实登记"未跑"，**不得伪装**）；② 验收清单（`checklist.md`）逐条兑现；③ GN-004 交付前审查无 `[SOFT_BLOCK]` 或已按人类裁决处置 |

## 二、批次与 [P] 并行组

| 批次 | [P]组 | 承接 | 说明（并行理由 / 冲突规避） |
|---|---|---|---|
| 批 0 | — | T1 | [V] 前置，必须单独先行 |
| 批 1 | **[P]G1** | T2 ∥ T3 | **无共享写面**：T2 只写 `modules/模块0_核适配层/u0_http_bridge.py`；T3 只写 `modules/模块10_黑盒真相感知/**` |
| 批 2 | — | T4 | 依赖 T3；改 cherry 主进程侧 |
| 批 3 | **[P]G2** | T5 ∥ T7 | T5 写链/演出组件；T7 写导出面——**不同入口文件，无共享文件面** |
| 批 4 | — | T6 | **与 T5/T7 共享同层 store，同批会冲突** ⇒ 串行 |
| 批 5 | — | T8 | [V] 收口 |

> 上限：单批 ≤2（`MAX_PARALLEL_PER_BATCH`），全局 ≤3；同文件冲突必须同 subagent 承接。本表与规划稿 §十「并行组（唯一权威分组）」同源，**不得另行诠释**。

## 三、subagent 执行台账（rules-0 §四-11）

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|
| T1 契约冻结 | —（前置） | GN-004 | 契约与 spec 审查结论 | 缺失 / 当前不可判定（两轮 Task 结束后系统提示面均未见 `Agent ID:` 行，按融合稿 §13.2 先例以 rules-7 §三 `ABSENCE_PROOF.valid` 形式登记，不以状态描述替代） | `.trae/specs/f9-blackbox/spec.md` §九 | 规划稿（修订后重提） | 已完成（两轮：第1轮阻断 B-1 已修、第2轮警示放行无 SOFT_BLOCK） |
| T1 契约产出 | —（前置，串行） | 主线程（非subagent） | `public/schema/blackbox/` 四契约 + 测试套件 + rubric + 拓扑 v4 | 主线程（非subagent） | `.trae/documents/20260918_模块10_f9黑盒契约冻结.md` | 规划稿 §3.2 | 已完成（四契约 + 38/38 测试绿 + 拓扑 v4 + 第三域登记；GN-004 P0 两轮审查警示放行无 SOFT_BLOCK → **人类 [V] 已批准（2026-09-18，含 O2-B 补实例层钉死）→ 49/49 全绿正式闭合**；下游批 1–4 已按此契约消费） |
| T1 契约冻结审查（P0） | —（前置） | GN-004 | P0 契约审查结论 | 缺失 / 当前不可判定（两轮 Task 结束后系统提示面均未见 `Agent ID:` 行，按 rules-7 §三 `ABSENCE_PROOF.valid` 形式登记） | `.trae/specs/f9-blackbox/spec.md` §九 | 规划稿（修订后重提） | 已完成（两轮：第1轮阻断 B-1/B-2 已修、第2轮完整复审警示放行无 SOFT_BLOCK） |
| T2 后端补口 | **[P]G1** | parallel-sub-agent | `u0_http_bridge.py` 4 端点 + `touch_unit()` + 通道形态核实 | 缺失 / 当前不可判定（Task 结束后系统提示面未见 `Agent ID:` 行，按 rules-7 §三 `ABSENCE_PROOF.valid` 形式登记，不以状态描述替代） | `.trae/documents/20260918_模块0_黑盒后端补口.md` | T1 契约冻结态 | 已完成（4 端点 N1–N4 + touch_unit + TestRouteFreeze 17 条逐字冻结；14+53+49 全绿；#16 判据①命中；GN-004 批1 审查警示放行无 SOFT_BLOCK） |
| T3 模块10 立起 | **[P]G1** | parallel-sub-agent | 构建链 + `shared/` + 单测 + 双向 depDag 断言 + 模块级 `AGENTS.md` | 缺失 / 当前不可判定（Task 结束后系统提示面未见 `Agent ID:` 行，按 rules-7 §三 `ABSENCE_PROOF.valid` 形式登记，不以状态描述替代） | `.trae/documents/20260918_模块10_黑盒模块立起.md` | T1 契约冻结态 | 已完成（@eureka/blackbox 骨架 + shared 投影 + 双向 depDag 先红 fixture；vitest 46/46 + tsc/build 绿 + 契约 49 回归绿；GN-004 批1 审查警示放行无 SOFT_BLOCK） |
| T4 探针层 | —（串行） | 主线程（非subagent） | `services/blackbox/` + `blackbox:` IPC + preload 面 | 主线程（非subagent）；GN-004 合流前审查 2 轮（actual agent id 缺失 / 当前不可判定，同 T1 登记先例） | `.trae/documents/20260918_模块10_cherry主进程探针层.md` | T3 完成态 | **已完成**（2026-09-18：判据① harness 六场景实测 / 判据② 模块10 67 + cherry 35 双侧预算断言 / 判据③ #11 实测 / 判据④ dist md5 三步实证全闭合；GN-004 第 1 轮警示放行 [SOFT_BLOCK] SB-B（tsconfig.web.json paths 漏项）→ 人类裁 A 修复 → 第 2 轮复审通过 SB-B 闭合；遗留登记 U-3 typecheck 基线红 / #24 观测词表缺口，均非本批责任面） |
| T5 生命链+演出 | **[P]G2** | parallel-sub-agent | 生命链（5 节点 + 链线）+ 启动演出 + 反假死双件 | 缺失 / 当前不可判定（Task 结束后系统提示面未见 `Agent ID:` 行，按 G1 先例以 rules-7 §三 `ABSENCE_PROOF.valid` 形式登记，不以状态描述替代） | `.trae/documents/20260918_模块10_生命链与启动演出.md` | T4 完成态 | 已完成（2026-09-18：模块10 ui/ 五件 + 24 用例（累计 91/91）+ cherry 渲染层 blackboxHost.ts + AgentNavbar +2 行挂载 + O2-2 样张指针修正闭合 + O2-3 放弃留痕 + 反假死②默认落地；判据⑤⑥⑧ 断言闭合、①②④⑦ 合成帧/结构性证据等价验证（实机项挂账 T8，O-G2-5）；差异 3 项保守留痕；dist md5 `AD4A83B1…`；GN-004 批 3 警示放行无 SOFT_BLOCK；#14 反假死① 人类裁 A 不启用） |
| T6 面板五区 | —（串行） | parallel-sub-agent | 黑盒面板 + TIMELINE + as-of 自证 | 缺失 / 当前不可判定（Task 结束后系统提示面未见 `Agent ID:` 行，按 G1 先例以 rules-7 §三 `ABSENCE_PROOF.valid` 形式登记，不以状态描述替代）；GN-004 批 4 审查 actual agent id 同例登记 | `.trae/documents/20260918_模块10_黑盒面板五区.md` | T5/T7 完成态 | 已完成（2026-09-18：模块10 ui/ 新增 panelLayout/panelModel/visibilityGate/BlackboxPanel 四件 + 32 用例（累计 123/123）+ BlackboxCorner add-only +6 行 + ui/index.ts +4；cherry blackboxHost.ts 41→131 行（组合根 + onOpenPanel 接线 + 面板期订阅生命周期 + 租约闸门 + [EXPORT] 三件套）；判据①–④ 断言闭合（五区逐值回链 + asOf / 空闲定格引用相等 / face3Mark 词表不相交 / 版式四不变量机械断言吻合 §6.2 冻结值）；T5-3 panelVisibility 租约制 OR 闸门协调闭合、#24 未触发确认；typecheck 18/39 零劣化；dist md5 `6B440CA2…`；GN-004 批 4 警示放行无 SOFT_BLOCK，O-G3-1~3 登记 §八） |
| T7 导出 | **[P]G2** | parallel-sub-agent | 诊断导出包 | 缺失 / 当前不可判定（Task 结束后系统提示面未见 `Agent ID:` 行，按 G1 先例以 rules-7 §三 `ABSENCE_PROOF.valid` 形式登记，不以状态描述替代） | `.trae/documents/20260918_模块10_诊断导出.md` | T4 完成态 | 已完成（2026-09-18：cherry `services/blackbox/export.ts`（四件快照包 + deepSanitizeExport + BringupRecorder 有界缓冲）+ 11 用例（blackbox 套件累计 46/46）+ main 全量 1262 通过 0 失败 + preload `onExportProgress` +10 行补齐（IpcChannel 零改动——7 键已含）；判据①–⑤ 全兑现（桥接死态导出成功 / null+reason / 判定依据+distMd5+seqCursor 入包 / README 模板化逐字节相等 / 隐私 #9 结构性排除+进度恰三态）；GN-004 批 3 警示放行无 SOFT_BLOCK；U-5 登记 spec §八） |
| T8 三重闸门 | — | 主线程（机跑侧）；GN-004（交付前审查） | 验收文档 + 交付前审查结论 | 机跑侧 = 主线程（非subagent）；GN-004 交付前审查 actual agent id = 缺失 / 当前不可判定（Task 结束后系统提示面未见 `Agent ID:` 行，按 G1 先例以 rules-7 §三 `ABSENCE_PROOF.valid` 形式登记，不以状态描述替代） | `.trae/documents/20260918_模块10_T8三重闸门验收.md` + `.trae/documents/20260919_模块0_GN004批5T8交付前审查.md` + `.trae/specs/f9-blackbox/spec.md` §九 | T6 完成态 | **进行中**（2026-09-19：机跑侧完成——闸门 1 全绿（129/46/1262·0 failed/49/18·39 基线逐数相等）+ 闸门 2/3 如实登记未跑 + M1–M16 对账 + M11·O1-1·O-G3-2 三缺口人类裁决后施工闭合；GN-004 交付前审查 = 警示放行无 SOFT_BLOCK；**余实机窗口（人类裁先审查后窗口）+ [V] 终批**） |

## 四、下发给每个 subagent 的硬性纪律（模板）

> **调度修订注记（GN-004 T1 第 1 轮 O-1 处置）**：本台账 T2 行 `subagent_type = parallel-sub-agent`，与融合稿 §十/§13.2 所写「P1 由主线程自行执行」**不一致，此为有意修订**——依据 rules-0 §四-4 subagent 优先原则，G1 组两个分支均以 subagent 承接以取得真并行与隔离上下文；分组（G1 = T2∥T3）与无共享写面前提不变。

1. **先写 rules-6 变更文档再改码**（`YYYYMMDD_模块N_变更简述.md`），status 推进并填最终结果；三段交接的"交接状态"用**三值词汇**（已闭合 / 未闭合 / 当前不可判定）。
2. **先红后绿 + 红归因锚三件套**（缺陷栈 / 日志行 / 状态前快照）；无红不得进绿；**消融必须 SHA256 自证还原**。
3. **不得放宽既有断言**；须改按 Guardrail ⑥ 论证必然连带。不得手写镜像 mock。
4. **不得触碰** `public/` 与 `.trae/rules/`（契约写入仅经 T1 的 s0201/s0401 路径 + P0 人类 [V] 授权）；**不得**直接编辑既有契约文件。
5. **禁止添加规划稿 §7.2 禁止项清单内的任何元素**（周期动画 / 链线第三态 / 评分仪表 / LLM 生成的状态文案 / 装饰性 hex 与扫描线等）。每加一个视觉元素须过一次该清单。
6. **黑盒不得成为关键路径**：它挂了不影响任何业务功能；**不新增 fs watcher**。
7. **测试**：以仓库**权威 project** 为准；禁止把 jsdom 数字当闸门证据。
8. **s0402**：闸门 1（单测）必须全绿并给数字；闸门 2（E2E）/ 闸门 3（Mock 回归）无条件则**如实登记"未跑"，不得伪装**。
9. **非 git**：改前记录改动文件与关键行 SHA256 到变更文档"回退"节。
10. **不重启 dev**（Vite 5173 / 主进程 23334 / 核 4096 / 桥 8770 / CDP 9222 在运行）。
11. **cherry 侧改动逐条留痕**（`AgentNavbar.tsx` / `IpcChannel.ts` / `preload/index.ts` / `main/index.ts`），按拓扑 §六 参考仓隔离条目登记。
12. **改 `modules/模块10/src` 后必须 rebuild dist**（模块8 OOM 排查期"消融全成 no-op"的直接教训）。

## 五、施工结果回填

> 每批完成后回填：改动文件 + 红→绿数字 + 未闭合项 + GN-004 结论。

**批 0 / T1（2026-09-18，主线程）**：改动 = `public/schema/blackbox/` 四契约 + `probes.registry.json` 权威实例（新增）+ `tests/contract/blackbox/test_blackbox_contract.py`（新增，rubric R1–R5）+ CHANGELOG 条目 + 拓扑 v4 + 区隔文档第三域附录 + 融合稿 §2.1/§十二 裁决回写 + spec §八之一 + 变更文档 `20260918_模块10_f9黑盒契约冻结.md`。红→绿 = 先红 11 例（$id 前缀致 $ref 错位）→ 29 绿 → GN-004 第 1 轮阻断（B-1/B-2 + O-1~O-5）→ 修正 → 38/38 绿 → 第 2 轮完整复审警示放行（无 SOFT_BLOCK）→ **人类 [V]（同日）：O2-B 裁「P0 补实例层钉死」（否决 T3 承接）+ 批准 T1 闭合（以补强落地为条件）**→ O2-B 落地（contains 逐字段钉死 + positional 空间序 + registry 实例 + 9 用例；途中自查捕获 draft-07 `$ref` 同级忽略陷阱、登记一起"报成功未落盘"事故）→ **第 3 轮审查 = 警示放行（无 SOFT_BLOCK；O3-A/B/C 低成本收尾，同轮已全部闭合）→ 49/49 全绿**。**T1 正式闭合**。未闭合项 = 三阈值推导初值待 P3/P4 实测复核；融合稿 #16 通道形态待 T2 核实；O2-2 样张章节指针失真待 P4 前置修正。GN-004 结论链 = 阻断 → 警示放行 → 警示放行（见 spec §九 T2 行）。

**批 1 / [P]G1（2026-09-18，两 parallel-sub-agent 真并行）**：
- **T2 后端补口**：改动 = `u0_http_bridge.py`（add-only：N1 `/healthz`、N2 `/api/blackbox/units` + `touch_unit()`、N3 `/api/blackbox/ledger-tail`、N4 `/api/blackbox/pending`）+ `test_u0_blackbox.py`（新增 14 用例，含 TestRouteFreeze 17 条既有路由逐字冻结 + 全文件零 stat/mtime 机械化断言）+ 变更文档 `20260918_模块0_黑盒后端补口.md`（已关闭）。红→绿 = 14/14 + 既有 53/53 + 契约回归 49/49 全绿。**#16 核实结论 = 判据①命中**（SSE 断开事件可作通道已死判据；哨兵帧不启用、契约零改动无需 s0601）。未闭合 = U-1（SubmissionStore 公开 pending 枚举面）/ U-2（touch_unit 首轮埋点超写面授权）——均已回写 spec §八 + 融合稿 §十二 #20/#21。
- **T3 模块10 立起**：新建 = `modules/模块10_黑盒真相感知/` 全骨架（`@eureka/blackbox` 构建链 + `src/shared/` 契约投影层（probes.registry.json 唯一数据源）+ `collector/`、`ui/` 占位 + 模块级 AGENTS.md + dist 产物）+ 变更文档 `20260918_模块10_黑盒模块立起.md`（已关闭）。红→绿 = vitest 首跑 45/46（registry 投影漏 `compressRange.disjointness` 被契约测试当场抓住 = 钉死非空转实证）→ 补字段后 **46/46 全绿** + tsc 零错 + vite build 绿 + 契约回归 49/49；双向 depDag 断言含先红 fixture（仿真树恰好 2 处违规）+ 消融 SHA256 还原自证。未闭合 = snapshot/frames/ipc 三契约 TS 投影随 T4/T5 消费面定型时补；反向 allowlist preload 条目待 T4 回填；O1-1（相对路径绕过面，T8 前评估）已登记融合稿 §十二 #22。
- **GN-004 批 1 合流前审查 = 警示放行（无 [SOFT_BLOCK]）**：九项全过（写面合规 mtime 取证 / 契约一致性 / 独立实跑 49+14+53+46+tsc+build 全绿 / TestRouteFreeze 断言强度 / depDag 真双向 / #16 取证成立 / rules-6 两文档合规 / 假闭合侦测阴性 / 模块10 AGENTS.md 四部分齐备）；观察项 O1-1~O1-3 登记 spec §八（O1-2/O1-3 当场闭合）；未独立验证项 4 条如实登记（红绿历史叙事 / 改前 SHA256 影像 / agent id / 生产 8770 实时可用性——按纪律 10 不重启 dev，四端点生产生效待桥接重启）。

**批 3 / [P]G2（2026-09-18，两 parallel-sub-agent 真并行）**：
- **T5 生命链+启动演出**：改动 = O2-2 样张指针修正（仅文字）+ 模块10 `ui/` 新建五件（chainModel/bringupModel/BlackboxChain/BlackboxBringup/BlackboxCorner + 24 用例）+ `src/index.ts` +1 行 barrel + package.json/tsconfig/vite.config（react jsx 支持）+ cherry 渲染层 `blackboxHost.ts`（新建）+ `AgentNavbar.tsx` +2 行挂载 + 变更文档 `20260918_模块10_生命链与启动演出.md`（已关闭）。红→绿 = 先红 3 文件（实现缺失）→ 模块10 **91/91** + tsc/build 绿 + cherry blackbox 46/46（途中红锚：react-jsx-runtime external 不匹配 → 修 vite.config）+ typecheck 18/39 零劣化 + 契约 49/49。判据：⑤⑥⑧ 断言闭合；①②④⑦ 合成帧/结构性证据等价验证，实机项如实登记挂账 T8（O-G2-5）。差异 3 项保守留痕（透明度取样张值 / O2-3 hover 放弃 / WCH 采契约 label）。**#14 反假死① 人类裁 A（不启用）**——链面全事件驱动+零周期定时器，节流卡不到黑盒；② 降级已默认落地。
- **T7 诊断导出**：改动 = cherry `services/blackbox/export.ts`（新建：BringupRecorder 有界缓冲 + deepSanitizeExport + 四纯函数格式化器 + runDiagnosticsExport）+ `index.ts` +28/-4（占位 handler→真实实现）+ `__tests__/export.test.ts`（11 用例）+ preload `onExportProgress` +10 行 + 变更文档 `20260918_模块10_诊断导出.md`（已关闭，issue_id 修正为 模块10-20260918-05）。红→绿 = blackbox 套件 **46/46**（35+11）+ main 全量 **104 文件/1262 通过/8 跳过/0 失败** + typecheck 18/39 零劣化。判据①–⑤ 全兑现（桥接死态导出成功 / null+reason 不省略不填默认 / T_path_ok+pulseAgeMs(null 诚实标注)+distMd5+seqCursor 入包 / README 模板化逐字节相等 / 隐私 #9 结构性排除 PROMPT_SECRET + 路径仅末段 + export-progress 恰 sanitizing→sanitized→exported）。IpcChannel 零改动（7 键已含 ExportProgress）。环境事件：node.exe 新进程被拒，全程 ELECTRON_RUN_AS_NODE + electron.exe（内嵌 Node v24.14.1）等价绕行。
- **GN-004 批 3 合流前审查 = 警示放行（无 [SOFT_BLOCK]）**：九项全过（独立实跑全部复算吻合 / 写面合规零越界 / T5、T7 判据逐项核实 / 假闭合侦测阴性 / rules-6 文档合规）；观察项 O-G2-1~O-G2-6（O-G2-1/2 当场修正、O-G2-3/4 主线程回填已执行、O-G2-5 实机四项挂账 T8、O-G2-6 已经人类裁 A 闭合）；未独立验证项 7 条如实登记（红绿历史叙事 / 改前 SHA256 影像 / agent id / node.exe 被拒根因 / 判据①②③④实机语义 / cherry renderer 套件归 T8 / 锚点回写状态）。新增登记：U-5（EurekaAgentService.timing.test.ts unhandled rejection，非本批写面）。

**批 5 / T8（2026-09-18/19，主线程机跑 + GN-004 交付前审查）**：
- **机跑侧（09-18 深夜~09-19）**：闸门 1 全量复跑通过（契约 49 / 模块10 123→129 / cherry blackbox 46 / main 1262·0 failed（U-5 存量 1 error 登记）/ typecheck web 18·node 39 基线逐数相等 blackbox 双零）；闸门 2/3 如实登记「未跑」（无专属资产，实机序列承接，不伪装）。M1–M16 对账发现 **M11 真实缺口**（渲染层无 ErrorBoundary）→ 人类两轮裁决（「补防护栏+口径修订」+「按此设计施工」+ 补强两级区分与复活鲁棒性）→ **BlackboxGuard 两级 ErrorBoundary 施工**（新增 BlackboxGuard.tsx + blackboxGuard.test.ts 6 用例 + ui/index.ts 导出 + cherry blackboxHost.ts 两级接线；途中自曝两红已修：注释 `#B0362F` 字面量被自身嗅探抓住 / cherry typecheck +2 TS2769 → children 改可选）。检测面两缺口收紧闭合：**O1-1**（depDag 增 `references-module10-path` 相对路径规则 + fixture 双命中断言，5/5 绿）/ **O-G3-2**（noPeriodicTimer 标识符出现即违规 + 别名反面样例，4/4 绿，人类裁「就这么改」）。修后全量 = 模块10 14 文件 129 passed + tsc 0 + typecheck web 18 逐数相等 blackbox 0 + dist rebuild（MD5 `73F7398B…`）。验收留痕 = `20260918_模块10_T8三重闸门验收.md`（含两处改前 SHA256 未落盘流程偏差登记 + 教训沉淀）。
- **GN-004 交付前审查（09-19）= 警示放行（CAUTION-PASS，无 [SOFT_BLOCK]）**：独立复跑 129/46/18·0/49 + SHA256/dist MD5 全部逐数相等；逐项 A–H 全过；观察项 O-T8-1~6 非阻断（O-T8-1/3/5 已低成本处置 = 验收文档阶段注记+related_files 补全+§四教训沉淀；O-T8-2/4/6 维持登记）。报告 = `20260919_模块0_GN004批5T8交付前审查.md`。
- **未闭合**：实机挂账群（O-G2-5 四项 / T6 六项 / checklist §二①–⑧ / M11 墓碑观感 / R6·R7 实机确认）——人类 2026-09-19 裁「先跑 GN-004 审查」，窗口安排待人类；随后 [V] 终批 → 支线闭合。
