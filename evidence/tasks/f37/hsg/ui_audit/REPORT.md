# F37 星座 UI 查证报告（只读）

| 项 | 值 |
|---|---|
| 日期 | 2026-11-04 |
| 查证者 | f37 只读查证叶（星座 UI） |
| 性质 | 只读取证；未改代码/未启 dev/live/核/桥/未弹窗/未 git |
| 唯一写面 | 本文件 |
| 证据范围 | 模块13 ui/**、模块0 源码、cherry 渲染层与 alias、test_reports/f37/hsg/** |
| 结论 | **部分**（基础星座 UI 已实现并挂载；冻结样张风格与 live/真实语料未产品化） |

## 一、证据表

| # | 证据（文件:行） | 结论 |
|---|---|---|
| 1 | `modules/模块13_Homura-s-gun锚点契约/ui/react/src/index.ts:1-40` | 组件库 `@eureka/hsg-ui` 公开面：HsgEntry/HsgOverlay/HsgButton + snapshot/scene/state 导出 |
| 2 | `.../ui/react/src/components/{HsgEntry,HsgOverlay,HsgStage,DetailPanel,Hud,PushBanner,HsgButton}.tsx` | 星座 UI 组件齐备（trigger/overlay/舞台/详情/HUD/推送条） |
| 3 | `.../ui/react/src/state.ts:23-29` | 五视图：constellation/task/evidence/time/responsibility（非"单一归档星座"） |
| 4 | `.../ui/react/src/snapshot.ts:4-12,213` | 数据源 = **静态 import** `../../snapshots/live_snapshot.json`；不 fetch、不依赖 8779 |
| 5 | `.../ui/react/src/components/HsgOverlay.tsx:60,85-119,199` | 默认 loader = `getBundledSnapshot()`；"刷新"只是重跑 loader（无网络/无事件流） |
| 6 | `.../ui/react/src/snapshot.ts:225-229` | `source=archive && archive.total>0` 时渲染 `archive.views`（归档只读投影） |
| 7 | `.../ui/snapshots/live_snapshot.json`（Python 解析） | `schema=hsg-ui-snapshot/v1`、`source=archive`、counts 0/86/86、generated_at 2026-10-31T03:52、constellation active 0 节点；archive.views 87/86 |
| 8 | `.../ui/live_snapshot.py:1-24,58` | "live"生产者实为**一次性 CLI**（读 .anchors/ledger 后写 `ui/snapshots/live_snapshot.json`），不是运行时刷新 |
| 9 | `.../ui/serve.py:1-13` | 8779 仅是本地静态 harness（H-10 页面），非产品运行时通道 |
| 10 | `.../ui/h14_snapshot.py:13,39-40` | 真实语料（44 active）生产者已建，但产物默认落 `test_reports/**`，自述为 "staging artifact"；未进产品打包 |
| 11 | `modules/模块0_核适配层/**/*.py`（全量扫描 `hsg|8779|constellation|hsg-ui-snapshot`） | **0 命中**：模块0 无星座 UI、无 HSG 推送通道/API |
| 12 | `modules/模块0_核适配层/data/logs/bridge.log:8792,9976-9977` | 仅出现 `ch-hsg2-...` 等 **submission_id 字串**，与星座 UI 无关 |
| 13 | `modules/模块13.../signal_api/push.py:274` + 快照 `provenance.push_source` | push 卡由离线库函数预计算入快照；无实时推送 |
| 14 | `cherry.../pages/agents/components/HsgEntry.tsx:10,20,24` | cherry 薄挂点消费 `@eureka/hsg-ui`，只读 `settings.madokaEnabled` 后透传 |
| 15 | `modules/模块13.../ui/react/src/components/HsgEntry.tsx:49` | 库内门控：`madokaEnabled !== true` 直接 `return null` |
| 16 | `cherry.../store/settings.ts:356`；`store/migrate.ts:3484-3485` | `madokaEnabled` **默认 false**；旧 profile 迁移也 backfill=false |
| 17 | `cherry.../pages/agents/AgentNavbar.tsx:24,105`；`AgentPage.tsx:96` | 已挂载：AgentNavbar 右区 `<HsgEntry />`，由 AgentPage 主态渲染 |
| 18 | `cherry.../pages/agents/AgentPage.tsx:85-92,137-157` | 空态/服务停止/无 agent 走 `AgentStatusNavbar`，**不含 HsgEntry**（"任意页面可见"不成立） |
| 19 | `cherry/electron.vite.config.ts:159`；`tsconfig.web.json:27`；`vitest.config.ts:90,119` | alias 指向模块13 `ui/dist/index.js|.d.ts`（消费 dist，不 import src） |
| 20 | `cherry.../components/hsgHost.ts:33-73,122-174` | portal host + 局部 error boundary；与数据源无关 |
| 21 | `modules/.../ui/react/src/scene.ts:233-267` | 节点只映射 color/impact/brightness/labels/state/owner/proof；无 family/文档/状态弧语义 |
| 22 | `modules/.../ui/react/src/components/DetailPanel.tsx:34-46` | 详情卡仅 claim/evidence/root/owner/at/labels/members；无"打开锚点文档/证据"链接，原始 hash 直露 |
| 23 | `test_reports/f37/hsg/ui-redesign/samples/frozen_new_standard_v2/FROZEN.md:3-4` | 人类已冻结：纸面砂墨、单一归档星座、折叠/展开、状态弧、文档直达、家族分层、关系轨迹、人因卷宗 |
| 24 | `.../frozen_new_standard_v2/NOTES.md:17-24,26-32,34-42,68-75,87` | 上述冻结能力全部只在样张实现；明示 "No modules/** changes" |
| 25 | 全量检索 `new_standard_v2|frozen_new_standard|hsg-new-standard-snapshot`（modules/** 非 dist + cherry src/config + dist/index.js） | **0 引用**（与预期一致） |
| 26 | `test_reports/f37/hsg/ui-redesign/audit/ui_diagnosis.md:160-163,322` | 审计确认：刷新只重载 bundled；无 live；详情缺断言状态/桶/文档字段 |
| 27 | `test_reports/f37/hsg/mdlt_20261103/h13d_live.json:245-252,391-392` | 产品 dev 实测：`source=archive`、archived=true、archiveTotal=86 |
| 28 | `test_reports/f37/hsg/mdlt_20261103/chsg16_live.json:92` | 明示快照 as-of 86，当前 `.anchors` 已漂到 92（6 新）→ 静态快照非实时 |
| 29 | `test_reports/f37/hsg/ui/ASSESSMENT.md:18,38,47-55` | 归档 86 与真实语料 44 是不同投影；产品 host 未消费 44；G-1~G-5 写权闸门 |
| 30 | `test_reports/f37/hsg/ui/handoff/INTEGRATION_ORDER.md:20-25`；`INTEGRATION_FRAGMENT.md:44-46` | 集成叶片段：静态注入 h14 快照；资源落 cherry assets（写权不在本 lane） |

## 二、六问速答

1. **模块13 有星座 UI**：`ui/react/src/**`（库源码）+ `ui/dist/**`（产物）+ `ui/snapshots/live_snapshot.json`（archive 86 打包数据）+ `ui/data/snapshot.json`（H-10 旧静态页数据，未被产品引用）；另有 `ui/h14_snapshot.py`（真实语料生产者，产物在 test_reports）。
2. **模块0 没有**：源码 0 命中；无 UI、无 HSG 推送 API。仅 bridge 日志的 submission_id 含 "hsg" 字样（#11/#12）。
3. **cherry 已挂载**：AgentNavbar → HsgEntry → `@eureka/hsg-ui`；受 `settings.madokaEnabled` 门控，**默认 false**；空态导航条不挂载。
4. **冻结样张未进产品**：单一归档星座 / 折叠展开 / 状态弧 / 家族分层 / 文档直达 / 关系轨迹 / 人因卷宗 7 项均只在 `frozen_new_standard_v2/index.html`；产品五视图 + 原样 proof 字段；冻结标识 0 引用。
5. **产品数据源 = bundled 静态**：静态 import `ui/snapshots/live_snapshot.json`（archive 86），刷新仅重跑同一 bundled loader；非 live。
6. **三值 = 部分**。

## 三、三值结论与理由

**部分（已实现基础星座 UI 并产品挂载；冻结风格与实时/真实语料未产品化）**

- 已实现：组件库、trigger/overlay、五视图、archive 86 投影、portal + error boundary、madoka 门控、cherry 挂载与 alias。
- 未实现：冻结 new_standard_v2 的 7 项风格/交互；live 刷新；真实 44 active 语料进产品；模块0 推送通道。
- 不能判"已实现"：冻结样张与产品形态差异是信息架构级（单星座/折叠/家族/文档），不是配色微调；且产品数据 as-of 已漂移（92 vs 86）。
- 不能判"未实现"：基础 UI 已真实挂载并有 dev 取证（#27）。

## 四、最小实现路径（不含越界写入）

| 步 | 动作 | 精确写面 | 授权状态 |
|---|---|---|---|
| P0 | 冻结风格落到组件库：新增折叠/展开状态、单一星座默认布局、状态弧、家族分层、文档/证据直达、选中关系轨迹、人因卷宗 | `modules/模块13.../ui/react/src/{types.ts,scene.ts,state.ts,theme.ts}` + `components/{HsgOverlay,HsgStage,DetailPanel,Hud}.tsx`；随后 `ui/dist/**` 重建 | **f37 自有模块，可写**；改快照形状须与本支线契约/CH 对齐 |
| P1 | 数据补字段：`family`/`document_ref`/`evidence_ref`/`asserted_status`/`archive_document_ref` 进快照 | `modules/模块13.../ui/live_snapshot.py`、`ui/h14_snapshot.py`、`ui/react/src/snapshot.ts`（校验） | **f37 自有模块，可写**；若升公共契约须另立 CH（ASSESSMENT O-5） |
| P2 | 产品消费真实语料（44）而非 archive 86 | 方案 A（无需 cherry 写）：h14 生产者输出到 `ui/snapshots/**` 并让 bundled 指向它 —— 但会替换 archive 86 语义，需 lead/人类定源；方案 B：cherry `HsgEntry.tsx` 注入 `snapshot`/`loader` + `src/renderer/src/assets/h14_live_snapshot.json` | A：f37 可写但**语义需裁决**；B：E 组"只读避让"→ **只能交片段**；assets 路径**不在 §4.2.1 列名** → 授权缺口 |
| P3 | live 刷新 | 需主进程/协议只读通道 + E 组 loader 片段（`hsgHost` 不需改） | **未授权**：模块0 新 API = 共享面，按 §4.11 呈裁、按 §4.15 协同 |
| P4 | 入口补齐（空态/服务停止也可见） | `AgentPage.tsx:137-157`（AgentStatusNavbar）；`AgentNavbar.tsx` | **A 组集成叶单写**；f37 不得直写，只能提片段 |
| P5 | 验证 | 模块13 vitest/typecheck + cherry `typecheck:web` + MDLT（双通道） | 本轮只读叶**不执行** |

**写面清单（精确）**

- f37 可写：`modules/模块13_Homura-s-gun锚点契约/ui/react/src/**`、`ui/{live_snapshot.py,h14_snapshot.py}`、`ui/snapshots/live_snapshot.json`、`ui/dist/**`（构建产物）。
- 只交片段（E 组只读避让）：`cherry-studio-v1.9/src/renderer/src/pages/agents/components/{HsgEntry.tsx,hsgHost.ts}`、`.../AgentChatNavbar/AgentContent.tsx`。
- 集成叶单写（A 组 token）：`cherry-studio-v1.9/{electron.vite.config.ts,tsconfig.web.json,vitest.config.ts}`、`R/pages/agents/AgentNavbar.tsx`。
- 无授权：`cherry-studio-v1.9/src/renderer/src/assets/**`（新资源）；任何 cherry 未列名文件；模块0 新 API；`.anchors/**`、`public/**`。

## 五、未闭合项 / 授权缺口

1. **G-A（授权缺口）**：cherry `src/renderer/src/assets/h14_live_snapshot.json` 不在 §4.2.1 任何组列名 → 需人类单次授权或集成叶以列名外流程承接。
2. **G-B（授权缺口）**：E 组（HsgEntry/hsgHost/AgentContent）为"只读避让"，f37 不能直接改数据源/loader；只能交 `INTEGRATION_FRAGMENT.md` 片段。
3. **G-C（架构缺口）**：无 live 推送通道；新增模块0只读 API 属共享面，须 §4.11 呈裁 + §4.15 协同，不能由本叶提出即做。
4. **G-D（一致性缺口）**：`AgentPage` 空态/停止态不挂 HsgEntry，与"全局入口"表述不符；修需 A 组 token。
5. **G-E（数据口径缺口）**：冻结样张数据源是 `new_standard/snapshot_v2.js`（86 archive），h14 是 44 active 真实语料；两者不可互相冒充（ASSESSMENT #29）。落风格前须裁决"产品看 86 归档还是 44 活跃"。
6. **G-F（时效缺口）**：产品快照 as-of 2026-10-31；当前 `.anchors` 92（chsg16 #28），静态打包必然滞后。
7. **未做**：本轮未启 dev/live，未做像素级/真机核验；产品运行态结论取自 h13d/chsg16 既有证据（2026-11-03）。
