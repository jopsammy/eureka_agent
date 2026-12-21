# f13 T9-A.8 收口报告：monaco 加载失败梯度自愈 + reveal 宿主死降级

> 案号：f13-T9A8-20260926-01｜变更文档：`evidence/T9A/a8_change_doc.md`（status=已完成）
> MDLT 案卷：`evidence/T9A/a8_mdlt_case.md`｜终判：`evidence/T9A/a8_mdlt_result_final.json`
> 结论：R1-R4 全部「已闭合」（绿），通道 A/B 证据链齐备。

## 〇、人类三问（首节回答）

### ① 发生源是否已根绝？

**主发生源已根绝，残余瞬态由自愈机制吸收（根绝边界见 a8_change_doc.md 第一章「根绝边界」）：**

- **已根绝**：A.2 `optimizeDeps.include` 消除 dev 期 dep chunk 404/504 主发生源（本任务不改 config，仅引述 A.2 证据链）；
- **不可原理根绝（环境固有瞬态）**：HMR 换代瞬间旧 chunk URL 失效、网络栈抖动、worker 构造异常——dev 环境 vite 按需编译 + 浏览器 module map 语义决定 fetch 失败概率不可能压到 0，工程上只能由自愈机制吸收残余瞬态（即本任务的 L1-L3 梯度）；
- **平台硬约束**：import-fetch 类失败同文档不可恢复（Chromium module map 缓存失败条目，A.6 `a6_a3_j5probe.json` 实锤：人工重试 ms=0、requests_after_retry=0），跨文档 reload 是唯一恢复路径——梯度设计按此分类施策（import-fetch 跳 L1 直落 L2）。

### ② 梯度自愈是否兑现「无需人类干预自动恢复」？

**兑现。** MDLT 绿侧终判（`a8_mdlt_result6.json`，driver5，2026-09-27 00:53）：

- **R1（自动梯度执行）**：注入 monaco chunk 阻断后无任何人工干预，L2 锚行出现
  （`[IDE_PANEL_MONACO_RECOVERY] L2 自动整页刷新一次…`）+ timeOrigin 跳变**恰好一次**
  （`R1_nav_jumps` 长度=1，t=1790441639.4）——红侧对照（`a8_red_mdlt.json`）：同注入下
  零锚行零跳变，错误面永驻等人工；
- **R2（恢复）**：撤阻断后 monaco 自动加载成功（recovered 锚行「已自动恢复：Monaco 加载
  成功，自愈标记已清除」），重开文件后编辑器真实可用（viewLines=1 / monacoReady=1 /
  错误面消失），全程无人工重试、无人工 reload。语义钉定：自动恢复 = monaco 可加载性
  恢复；产品设计上不自动重开文件（IdeEditorPane.tsx:76 file=null 初始态），重开文件
  属正常使用路径；
- **R3（防循环）**：持续注入下 reload **恰好一次**后落 L3 诊断错误面（含失败类别 /
  已自动尝试梯度 / 建议动作 / reload 级重试钮），`nav_jumps_total` 长度=1、
  `second_auto_reload=false`——无 reload 死循环。

单测侧同判（通道 A）：monacoLoader.test.ts **10/10 PASS**（分类 / L1 退避序列 /
L2 一次性 reload / L3 防循环 / 恢复清标记 / 手工 reload 级入口六面全覆盖，
`a8_green_vitest_module8.txt`）。

### ③ reveal 降级是否兑现？

**兑现。** R4（首轮绿 `a8_mdlt_result.json` phase_c，2026-09-27 00:15）：真 kill
watcher 宿主 utilityProcess（pid 11120，手法库 #3）后 reveal **成功返回**
`{ok:true, status:'ok', opened:true}` 且附 `degraded={capability:'watch',
reason:'Error: [watcherHostClient] 子进程不在运行态'}`；dev 主进程日志 WARN 锚行
`ide-panel reveal degraded: watcher host unavailable, watch skipped`（独立反查源）。
对照组（宿主活）`control_pass=true`：无 degraded 字段，正常路径零行为变更。
单测侧：idePanelIpc.test.ts **27/27 PASS**（`a8_green_vitest_idepanel.txt`）。
红侧对照：`a8_red_mdlt_r4.json`（改前 reveal 无降级包裹，失败逃逸为 IPC 级失败）。

## 一、通道 A 证据对账（前轮齐备，本步引用）

| 证据 | 数字 | 文件 |
|------|------|------|
| 单测绿（模块8） | monacoLoader 10/10 PASS，exit 0 | `a8_green_vitest_module8.txt` |
| 单测绿（cherry 主进程） | idePanelIpc 27/27 PASS，exit 0 | `a8_green_vitest_idepanel.txt` |
| typecheck | 模块8 / cherry node 双侧零新增 | `a8_green_typecheck_module8.txt` / `a8_green_typecheck_cherry_node.txt` |
| 全量回归对账 | 模块8 69 测（60 过 / 9 失败）与 cherry idepanel 249 测（248 过 / 1 失败）——失败项为基线既有族（govVisual / watcherHealthTimeline 的 React invalid-hook-call 测试基建族 + watcherHealthVisibility 的 app.getPath mock 缺口），与 a6b 基线对账**零劣化** | `a8_regression_module8.txt` / `a8_regression_idepanel_main.txt` |
| 模块8 dist 重建 | pnpm build 成功（MDLT 跑的即新 dist） | `a8_dist_build_log.txt` |

## 二、通道 B（MDLT）器械 lineage 与终判

绿侧复跑历经五代器械（全部缺陷为器械侧观测结构问题，产品侧零改动）：

| 代 | 修正 | 结果 |
|----|------|------|
| v1 driver | 基线采样污染 + 未等树挂载 | `a8_mdlt_result.json`（R4 已 pass，R1-R3 器械缺陷） |
| v2/v2.1 driver2 | timeOrigin 序列记录器 + 挂载自检 + markers 清理 | result2（前轮残留标记致 L2 被跳）/ result3（树挂载抖动 I7 不成立） |
| v3 driver3 | t_inject 前移 + 全轮询 | result4（实证真实触发时序：面板打开→编辑器面挂载→loadMonaco） |
| v4 driver4 | 触发模型重构 | result5（R1/R3 闭合；R2 暴露语义缺口） |
| v5 driver5 | R2 语义钉定（重开文件属正常使用路径） | **result6：R1-R3 全闭合（终判采用）** |

终判三值：R1=已闭合 / R2=已闭合 / R3=已闭合 / R4=已闭合（引首轮绿），
汇总于 `a8_mdlt_result_final.json`（含判据→证据→红侧对照→窗口标定依据全链）。

## 三、未闭合项

- 无产品侧未闭合项。
- 登记（非本任务范围）：模块8 全量回归中 govVisual / watcherHealthTimeline 两文件
  9 例失败为 React invalid-hook-call 测试基建族（基线既有，非本变更引入）；
  cherry 侧 watcherHealthVisibility 1 例 app.getPath mock 缺口（同基线既有）。
  建议另立基建修复任务，不与本变更混同。

## 四、复算命令

```powershell
# 前提：5173/8770/9333/23333 LISTENING（electron CDP=9333；不依赖 4096 核与 23334）
# MDLT 绿侧复跑（R1-R3；R4 引首轮绿 a8_mdlt_result.json phase_c）：
python d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\T9A\a8_mdlt_driver5.py --out a8_mdlt_result_repro.json

# 单测（通道 A）：
node d:\eureka_agent\modules\模块8_IDE协同面\node_modules\vitest\vitest.mjs run src/__tests__/monacoLoader.test.ts   # cwd=模块8
node d:\eureka_agent\cherry-studio-v1.9\node_modules\vitest\vitest.mjs run --project main src/main/services/idepanel/__tests__/idePanelIpc.test.ts   # cwd=cherry-studio-v1.9

# 红侧禁止复跑（已坐实，见 a8_red_mdlt.json / a8_red_mdlt_r4.json）
```
