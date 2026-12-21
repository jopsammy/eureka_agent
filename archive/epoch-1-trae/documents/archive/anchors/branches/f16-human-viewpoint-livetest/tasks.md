# Tasks —— F16 活测手法与观测面重建（全局前置门）

> 支线内部任务明细（**深化版**）。依赖：`→`；并行：`[P]`；价值判断：`[V]`。
> 机械活测 API：`d:/eureka_agent/deepseekapi.md`（`api.deepseek.cn/v1/chat/completions`，modelid `deepseek-flash`）。
> 进度/交接/台账写本目录 [note.md](file:///d:/eureka_agent/.trae/specs/f16-human-viewpoint-livetest/note.md)（唯一进度源）。
> **执行终态（2026-10-05）**：下列任务（E1~E6 + 收口）已全部执行完毕并经人类复呈终审批准；支线已闭合〔旧口径（仅规划 / 待执行）→ 归档 09 §B4〕。
> **checkpoint = 手法跃迁点**（非打勾），跃迁阶梯见 `spec.md` §二。

---

## Tasks

- [x] **Task 1（E1·CP1）: 送显帧真值采集** `[P]组A-1`
  - [x] SubTask 1.1: `[P]` 主径——CDP `Tracing.start`（categories `devtools.timeline` + `cc`/`viz`/`gpu`）抓 `DrawFrame`/`CompositeLayers`/`SwapBuffers` 时刻（CDP 9333，`index.ts:117` 硬编码）
  - [x] SubTask 1.2: `[P]` 备径——`Page.startScreencast`（帧自带 `metadata.timestamp`）可行性实测
  - [x] SubTask 1.3: 显示器刷新率探测 → jank 预算标定（60Hz≈16.7ms / 120Hz≈8.3ms）；未标定前标「当前不可判定」
  - [x] SubTask 1.4: 「人类感知窗」聚合（每 100–200ms 可见进展）
  - [x] SubTask 1.5: `→ 1.1` I7 器械自检（帧数>0 + Tracing 事件计数与页内计数交叉）+ I8 红先证（承重四步）
  - [x] SubTask 1.6: `→ 1.1,1.4` 手法注入手册 §B-增补5 + §A（可行性/开销）+ §二（观测者效应）
  - **依赖**：SubTask 1.3/1.4 `→ 1.1`；1.5 `→ 1.1`；1.6 `→ 1.1,1.4`
  - **产物**：`test_reports/f16_live/**` 探针脚本 + 送显帧序列证据；手册 §B-增补5 条目
  - **闭合判据**：J1 + 手册注入完成

- [x] **Task 2（E2·CP2）: 人类输入/点击模拟** `[P]组B-2`（开发可与 E3 并行；CDP run 与 E1/E3 串行）
  - [x] SubTask 2.1: playwright/CDP 真实点击/键入/滚动基座（原生 value setter + `input` 事件 + Enter；React 控件 `mousedown+mouseup+click` 三连）
  - [x] SubTask 2.2: `→ 2.1` 覆盖主控 §1.3 全部反馈条目路径（委派区点击 / 子视图进入返回 / 终止 / 展开折叠）
  - [x] SubTask 2.3: `→ 2.1` 机械活测链路接 `deepseekapi.md`
  - [x] SubTask 2.4: `→ 2.1` I7 动作发生性（点击后 DOM/状态 diff 非空）+ 全新 userData 的 Onboarding 屏障处置
  - [x] SubTask 2.5: `→ 2.2` 手法注入手册 §B-增补5（人类路径复现脚本清单）
  - **产物**：`test_reports/f16_live/**` 复现脚本集；手册条目
  - **闭合判据**：J2 + 手册注入完成

- [x] **Task 3（E3·CP3）: 渲染成功探针** `→ Task 1`
  - [x] SubTask 3.1: `[P]` `paint` / `element-timing`（`PerformanceElementTiming.renderTime`）/ `largest-contentful-paint`
  - [x] SubTask 3.2: `[P]` `long-animation-frame`（LoAF）帧内分段（`renderStart`/`styleAndLayoutStart` + 脚本归因）
  - [x] SubTask 3.3: `→ 3.1,3.2` 定义「渲染是否成功/何时上屏」可判口径（与 E1 送显帧轴自洽）
  - [x] SubTask 3.4: `→ 3.3` I8 红先证（承重四步）+ 手法注入手册 §B-增补5
  - **产物**：探针口径 + 证据；手册条目
  - **闭合判据**：J3 + 手册注入完成

- [x] **Task 4（E4·CP4）: 机测可信度判据** `→ Task 1,2,3`
  - [x] SubTask 4.1: 复盘「机测闭合、人类测出不同」实例（E51，`01_对照实验报告.md` §五）
  - [x] SubTask 4.2: `→ 4.1` 判据落盘——I7 前置硬判据（C-2-1 四类模板）+ I9 四维覆盖矩阵（含人类真实格）+ 「不一致 ⇒ 当前不可判定」
  - [x] SubTask 4.3: `→ 4.2` 校准层设计（送显帧遥测 ↔ 人类主观打分）——**未设计，标「未验证」**
  - [x] SubTask 4.4: `→ 4.2` I8 红先证 + 手法注入手册 §B-增补5（+ 若过 k3 则 `rules-8`）
  - **产物**：可信度判据落盘；手册条目
  - **闭合判据**：J4 + 手册注入完成

- [x] **Task 5（E5·CP5）: 渲染层对抗用例集** `→ Task 1,2,3`
  - [x] SubTask 5.1: `[P]` 五类用例（吞显示 / 重复渲染 / 渲染断裂 / 按钮失效 / 空会话）
  - [x] SubTask 5.2: `→ 5.1` 每类过 I8 红先证（两跑 + 承重四步），红绿对照入库（popper-sword-coding）
  - [x] SubTask 5.3: `→ 5.2` 手法注入手册 §B-增补5（对抗用例集）
  - **产物**：用例集 + 红绿证据；手册条目
  - **闭合判据**：J5 + 手册注入完成

- [x] **Task 6（E6·CP6）: 观测仪器修复（blackbox 越权误报）** `[P]组A-2`（无 CDP，与 E1 开发并行）
  - [x] SubTask 6.1: 复核根因链（`orchestrator.ts:471-488`/`:477`/`:338`/`:956-957`；`eventPolicy.ts:96-101`；`e57.test.ts:296-309`）
  - [x] SubTask 6.2: `→ 6.1` `[V]` 修复候选定夺（(a) 检出器侧空间归一 = 首选零契约改动 / (b) 字段语义修复 = 或触 `public/schema/blackbox/**`）
  - [x] SubTask 6.3: `→ 6.2` 实现修复（按定夺方案；改 `modules/模块10/**`）
  - [x] SubTask 6.4: `→ 6.3` 补跨空间红先证用例：R1 跨空间误报红 / R2 真越权仍检出 / R3 不可判定（`e57.test.ts`）
  - [x] SubTask 6.5: `→ 6.4` 真实数据回归——`blackbox_20261004_231408/anomalies.json` claims 重放 → 越权应为 0（结构族 3 条 unknown_form 不变）
  - [x] SubTask 6.6: `[V]` 若需改 `public/schema/blackbox/**` ⇒ s0601 + 人类授权
  - [x] SubTask 6.7: `→ 6.5` 手法注入手册 §B-增补5（id 空间归一）+ §二（跨空间比较陷阱）
  - **产物**：`orchestrator.ts` 修复 + 单测红绿 + 真实包回归；手册条目
  - **闭合判据**：J6 + 手册注入完成；契约若变已 s0601

- [x] **Task 7（收口）: 闭环永久化 + 复核** `→ Task 1~6`
  - [x] SubTask 7.1: J1~J6 判据逐条对账
  - [x] SubTask 7.2: 手法注入核验——手册 §B-增补5/§A/§二/(c)(e) 索引齐备；范式级者登记 §C / `rules-8`（`[V]` 授权）
  - [x] SubTask 7.3: 变更留痕 `.trae/documents/YYYYMMDD_模块0_F16手法注入工艺锚点.md`（`rules-6`）
  - [x] SubTask 7.4: GN-004 独立审查（含闭环判据核查：未注入即未闭合）
  - [x] SubTask 7.5: note 更新 + 主控登记（宣告 F17~F21 渲染判据可用）
  - **产物**：闭环注入 + 变更档 + GN-004 记录；note/主控登记
  - **闭合判据**：§七 闭环判据全通 + GN-004 通过

---

## Task Dependencies

- Task 1（E1）无前置（先做）；Task 6（E6）无前置（`[P]` 与 Task 1 同批）。
- Task 3（E3）`→ Task 1`。
- Task 2（E2）无前置（`[P]`，与 Task 3 同批；run 串行）。
- Task 4（E4）`→ Task 1,2,3`。
- Task 5（E5）`→ Task 1,2,3`。
- Task 7（收口）`→ Task 1~6`。

---

## 串并行编排（支线内）

| 批 | 任务 | 组标记 | 依赖 | 并行/串行说明 |
|---|---|---|---|---|
| 批 A | Task 1（E1） ＋ Task 6（E6） | `[P]` | — | 写面不同（`test_reports/` vs `modules/模块10/`）；E6 无 CDP，真正并行 |
| 批 B | Task 3（E3） ＋ Task 2（E2） | `→ E1` / `[P]` | E1 | 开发并行；**CDP run 与 E1 串行**（观测面单点 9333） |
| 批 C | Task 4（E4） ＋ Task 5（E5） | `→ E1,E2,E3` | E1,E2,E3 | 判据 vs 用例集不同写面，可并行 |
| 批 D | Task 7（收口） | `→ E1~E6` | 全部 | 串行 |

- **`[P]` 组上限**：单批 ≤2（`rules-0 §四-4` `MAX_PARALLEL_PER_BATCH=2`）；全局 ≤3。
- **CDP 单点约束**：E1 / E3 / E2 的 CDP run 结构性串行（手册 §一 / E52-4）；开发阶段可并行编写。
- **串行链**：`E1 → E3 → E4 → E5`；`E2 → E5`；`E6` 独立。

---

## subagent 执行台账（`rules-0 §四-11`，8 字段）

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|
| 批A·E1 | A-1 | general | 探针脚本 + 送显帧序列证据 + 手册 §B-增补5 条目 | `ses_ef7d69863ffeZtyc4X0utGxCNg` | `.trae/specs/f16-human-viewpoint-livetest/note.md` | 本支线启动点 | 已完成 |
| 批A·E6 | A-2 | general | `orchestrator.ts` 修复 + 跨空间红绿 + 真实包回归 + 手册条目 | `ses_ef7d623d1ffe8o405l1TFrblaG` | `.trae/specs/f16-human-viewpoint-livetest/note.md` | 本支线启动点 | 已完成 |
| 批B·E3 | — | general | 渲染成功探针口径 + 证据 + 手册条目 | `ses_ef7c35372ffe74igOLNGK42FaH` | `.trae/specs/f16-human-viewpoint-livetest/note.md` | E1 完成点 | 已完成 |
| 批B·E2 | B-2 | general | 人类路径复现脚本集 + 手册条目 | `ses_ef7c2da5fffevtYd5h13WNdHjW` | `.trae/specs/f16-human-viewpoint-livetest/note.md` | 本支线启动点 | 已完成 |
| 批C·E4 | — | general | 可信度判据落盘 + 手册条目 | `ses_ef7aa5e72ffekEOSpLKxk9ZiBD` | `.trae/specs/f16-human-viewpoint-livetest/note.md` | E3 完成点 | 已完成 |
| 批C·E5 | — | general | 五类对抗用例 + 红绿证据 + 手册条目 | `ses_ef7a9fa82ffeJgfLTiH0kSdpWQ` | `.trae/specs/f16-human-viewpoint-livetest/note.md` | E3 完成点 | 已完成 |
| 批D·收口 | — | 主线程（非subagent） | 手法注入核验 + 变更档 + note/主控登记 | 主线程（非subagent） | `.trae/specs/f16-human-viewpoint-livetest/note.md` | E5 完成点 | 已完成 |
| 批D·GN-004 | — | GN-004 | 独立审查结论（含闭环判据核查） | `ses_ef7807c2bffevKzluc0hSWK9cG` | `.trae/specs/f16-human-viewpoint-livetest/note.md` | E5 完成点 | 已完成（警示放行，无 [SOFT_BLOCK]，3 观察项已处置） |
| 修正·playwright 攻坚 | — | general | playwright 主轨打通（attach 配方）+ E2 重建（四路径 + deepseek 注入全绿）+ craft 草案 | `ses_ef5f887d5ffeeZRBXBlrDSg0H` | `.trae/specs/f16-human-viewpoint-livetest/note.md` | 人类终审否决点 | 已完成（A/B/C 全绿） |
| 修正·GN-004 E2 增量复核 | — | GN-004 | E2 重建增量独立复核报告 | `ses_ef5cd8d69ffeQ4NOXiLcQlw9LR` | `.trae/specs/f16-human-viewpoint-livetest/note.md` | playwright 攻坚完成点 | 已完成（警示放行，无 [SOFT_BLOCK]；O-1/O-2/O-3 已处置） |

> **台账纪律**（`rules-0 §四-11`）：
> - `actual agent id` **必须填入真实拉起标识符**，禁止以状态描述（"已完成"/"第N次重拉"）替代；未启动填「待回填」；主线程内联执行填「主线程（非subagent）」；ID 丢失须注明"缺失"及原因。
> - 双落点：本台账 + 第二落点（`note.md`）。
> - lineage：同阶段重开时保留前驱 ID 为 `previous_id`，追加 `retry_count` / `failure_reason`。
> - 降级：指定 `subagent_type` 不可用时须记录降级路径并保持可追溯。
> - GN-004 必须由主线程拉起，subagent 不得自扮或自拉。
