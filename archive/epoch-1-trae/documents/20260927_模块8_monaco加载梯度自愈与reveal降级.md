---
timestamp: "2026-09-27 01:05:00"
issue_id: "模块8-20260927-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块8_IDE协同面/src/monacoLoader.ts"
  - "d:/eureka_agent/modules/模块8_IDE协同面/src/IdeEditorPane.tsx"
  - "d:/eureka_agent/modules/模块8_IDE协同面/src/IdeDiffView.tsx"
  - "d:/eureka_agent/modules/模块8_IDE协同面/src/__tests__/monacoLoader.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/idepanel/idePanelIpc.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/idepanel/__tests__/idePanelIpc.test.ts"
affected_modules: ["模块8", "cherry(cherry-studio-v1.9) 主进程 idepanel"]
---

# 模块8：monaco 加载失败梯度自愈 + reveal 宿主死降级（系统鲁棒性增强，f13 T9-A.8）

> 转置说明：本档由批内白名单落点的 evidence 变更档
> [a8_change_doc.md](file:///d:/eureka_agent/.trae/documents/f13-infra-sweep/evidence/T9A/a8_change_doc.md)
> 按 rules-6 模板转置而来（T9-A.7 O-2 循例核对结论：a8 与 a6b 同形态缺口，一并转置）；
> 原件保留为历史证据（rules-6 §三 版本归档），内容与本档一致。

## 第一章：问题分析

### 问题现象

**J5（monaco chunk 网络失败平台层无恢复力）**：dev 期 monaco chunk 请求失败（HMR 换代 /
网络抖动 / deps 重建窗口）后，渲染进程只有「人工点重试」一条路径；且 Chromium module map
对 import() fetch 失败的 URL 缓存失败条目——同文档重试 0ms 缓存 reject、零网络请求
（A.6 红证据 `a6_a3_j5probe.json`：ms=0、requests_after_retry=0），人工重试对该类失败
**原理上无效**，唯一恢复路径 = 跨文档 reload。改前实测：注入阻断后无任何自动恢复动作
（无梯度锚行、无自动 reload），错误面永驻等待人类。

**O-3（reveal 宿主死残留，GN-004 登记）**：`idePanelIpc.ts:443` reveal handler 内
`await idePanelService.watchRoot(parent)` 无降级包裹——watcher 宿主死（utilityProcess
退出/退避窗）时 rejection 逃逸为 IPC 级失败，reveal 整体失败（渲染层 toast/保留旧视图），
与 readFile/listTree 已落地的 A.5 降级模式不一致（同法不同命 = 韧性覆盖盲区）。

### 影响范围

- dev 期 IDE 面板编辑器/diff 视图在 monaco chunk 瞬态失败后的可用性（恢复完全依赖人类
  发现 + 人工 reload，且人工「重试」按钮对 import-fetch 类失败原理上无效）；
- reveal 通道在 watcher 宿主死窗口的可用性（本可降级为「reveal 成功但不监听」）。

### 根因分析（file:line）

1. `modules/模块8_IDE协同面/src/monacoLoader.ts:112-119`：catch 仅置
   `status:'error'` + console.error，**无失败分类、无自动梯度动作**——恢复责任全部
   推给消费点的人工按钮。
2. `IdeEditorPane.tsx:58-64` / `IdeDiffView.tsx:29-35`：重试按钮 = `retryMonacoLoad`
   （同文档重试）——对 import-fetch 类失败被 Chromium module map 缓存语义判死刑
   （A.6 J5 归因），按钮形同虚设。
3. `idePanelIpc.ts:440-446`：reveal 的 `watchRoot(parent)` 未按 A.5 模式 try/catch
   包裹（对照 readFile:307-316 / listTree:339-348 已有降级 catch）。

### 根绝边界（人类三问之①，此处登记，报告首节复述）

- **已根绝（发生源）**：A.2 `optimizeDeps.include` 消除 dev 期 dep chunk 404/504 主发生源
  （本任务不改 config，仅引述）。
- **不可原理根绝（环境固有瞬态）**：HMR 换代瞬间旧 chunk URL 失效、网络栈抖动、worker
  构造异常（CSP/资源压力）——dev 环境 vite 按需编译 + 浏览器 module map 语义决定 fetch
  失败概率不可能压到 0；工程上只能由**自愈机制吸收残余瞬态**（本任务的梯度设计）。
- **平台硬约束**：import-fetch 类失败同文档不可恢复（module map 失败条目缓存），
  跨文档 reload 是唯一恢复路径（A.6 实锤）——梯度设计必须尊重该约束分类施策。

## 第二章：修复方案

### 方案描述（梯度自愈 L0-L3 + reveal 降级）

**monacoLoader.ts（L1-L3 梯度，全部自动、人类兜底）**：

- **失败分类**：`classifyFailure(message)` —— 命中
  `/failed to fetch dynamically imported module|loading chunk|chunk load failed/i`
  → `import-fetch` 类；其余 → `other` 类（worker/初始化异常等）。
- **L1 自动同文档重试**（仅 `other` 类）：失败后按退避序列自动重试
  `MONACO_L1_RETRY_DELAYS_MS = [1000, 3000]`（标定：dev monaco chunk 本地加载实测
  百毫秒级底噪 ×10/×30 安全系数；瞬态初始化/worker 异常恢复窗口经验为秒级）。
  import-fetch 类直接跳 L2（同文档重试平台层无效，不浪费窗口）。
- **L2 自动整页 reload 一次**：L1 耗尽或 import-fetch 类 → sessionStorage 防循环标记
  （键 = `ide-panel-monaco-recovery:<失败签名>`，签名 = 归一化错误消息 djb2 哈希，
  归一化剥离 URL 查询串与数字防签名漂移）→ 无标记则置标记 + `window.location.reload()`；
  reload 前锚行留痕。加载成功时若标记在场 → 清标记 + console.info「已自动恢复」锚行。
- **L3 人类可读错误面**：标记已在且再次失败 → 不再 reload（防循环），状态 error 文案
  升级为完整诊断（失败类别 / 已自动尝试的梯度 / 建议动作）。
- **手工重试钮 = reload 级**：`recoverMonacoByReload()`（清标记 + 整页 reload，允许
  再试一轮），消费点按钮改接此入口。
- **可观测**：全部梯度动作 console 锚行 `[IDE_PANEL_MONACO_RECOVERY] L1/L2/L3 + 原因`；
  reload 注入点 `__setMonacoReloadHookForTest`（测试可替换，生产 = window.location.reload）。
- 三选一不变量归口：**(a) 自愈**——注入后 L1/L2 自动收敛到 ready 终态；耗尽后显式
  L3 错误面（非静默悬挂）。

**idePanelIpc.ts（reveal 降级，与 A.5 同模式）**：

- `watchRoot(parent)` try/catch 单独包裹：失败 → logger.warn 锚行
  `ide-panel reveal degraded: watcher host unavailable, watch skipped` +
  返回附 `degraded={capability:'watch', reason}`（结果类型本地拓宽为
  `IdePanelRevealResult & { degraded?: IdePanelDegraded }`，新增可选字段，
  正常路径零行为变更）。

### 替代方案及否决理由

- import-fetch 类也走 L1 同文档重试：否决——A.6 实锤 0ms 缓存 reject 零网络请求，
  纯浪费窗口且推迟唯一有效路径（reload）。
- 无签名裸布尔防循环标记：否决——不同失败签名共享标记会把「新类别失败」误判为
  「已 reload 过」，丧失对新故障的一次自愈机会。
- L3 手工按钮保留同文档 retryMonacoLoad：否决——对 import-fetch 类原理无效，
  给人类一个假希望按钮违反「禁止静默/假闭合」精神；保留 retryMonacoLoad 导出仅供
  内部 L1 与既有测试兼容。

### 风险评估

- sessionStorage 不可用（隐私模式）→ 放弃 reload 自愈直落 L3（显式错误面，不静默）。
- reload 标记泄漏（标记在但用户已自行恢复）：成功路径清标记兜底。
- 既有测试连带：monacoLoader.test.ts 既有 5 用例注入消息含 'chunk load failed'
  → 归类 import-fetch → 走 L2 分支（reload hook 默认窗 reload）；jsdom 下
  location.reload 为 no-op（仅虚拟控制台噪声），断言面（reject/状态机/冷却窗）
  不受影响；新增 beforeEach 清 sessionStorage + 注入 no-op reload hook 防串扰
  （属测试基建加固，非断言放宽——Guardrail ⑥ 论证：未改任何既有断言）。
- reveal 降级：仅新增可选字段与 catch 分支，正常路径（宿主活）行为零变化。

## 第三章：实现步骤

- [x] 1. 单测级红：monacoLoader.test.ts 新增 describe「T9-A.8 梯度自愈」（分类/L1 退避/
      L2 一次性 reload/防循环 L3/恢复清标记/手工 reload 级入口）；idePanelIpc.test.ts
      新增 reveal 降级用例 → 改前跑 = RED（`a8_red_vitest_module8.txt` /
      `a8_red_vitest_idepanel.txt`）
- [x] 2. MDLT 红：现 dev（旧 dist）注入 chunk 阻断 → 无梯度锚行/无自动 reload
      → `a8_red_mdlt.json`（R4 红：`a8_red_mdlt_r4.json`）
- [x] 3. 实现 monacoLoader 梯度 + 两消费点按钮升级 + reveal 降级
- [x] 4. 单测转绿（`a8_green_vitest_module8.txt` / `a8_green_vitest_idepanel.txt`）+
      typecheck 零新增 + 全量回归对账（基线 a6b_regression_*，零劣化）
- [x] 5. `pnpm build` 模块8（`a8_dist_build_log.txt`）→ dev 重启（a8b3 器械，
      根因见 `a8b_rootcause.json`）→ MDLT 复跑 R1-R4：器械 v1→v5 五代修正
      （全为器械观测结构缺陷，产品零改动），终判 `a8_mdlt_result_final.json`
      （R1-R4 全闭合，案卷 `a8_mdlt_case.md`）
- [x] 6. 报告 `test_reports/f13_t9a8_graduated_recovery.md`（首节回答人类三问）

## 第四章：预期效果

### 验证方式

- 单测：可控 mock 注入两类失败 + 可控时钟 + reload hook 计数 + sessionStorage 标记
  生命周期断言（手法库 #5 schema/接缝 mock + #4 可控时钟；窗口常量标定依据写注释）。
- MDLT（核心判绿）：R1 无人点击梯度自动执行（L2 锚行 + timeOrigin 跳变恰好一次）；
  R2 reload 后编辑器自动恢复（monacoReady=1/viewLines≥1）；R3 持续注入失败 → reload
  恰好一次后落 L3 错误面且无第二次 reload；R4 杀 watcher 宿主后 reveal 成功返回 +
  degraded={capability:'watch'}。

### 回滚方案

git 单文件 revert 六个改动文件；新增测试 describe 块可独立删除；无 public/ 契约变更、
无 config 变更，无其他耦合。

## 最终结果（修复后回填）

**状态：已完成（R1-R4 全部闭合，通道 A/B 证据链齐备）。**

### 红绿并排（同一注入面：CDP Network.setBlockedURLs 三条 monaco chunk 通配）

| 判项 | 红（改前） | 绿（改后） | 证据 |
|------|-----------|-----------|------|
| R1 自动梯度 | 零锚行零跳变，错误面永驻（`a8_red_mdlt.json`） | L2 锚行 + timeOrigin 跳变恰好一次 | `a8_mdlt_result6.json` phase_a |
| R2 自动恢复 | 同上（前提不成立） | recovered 锚行 + viewLines=1/monacoReady=1/错误面消失 | 同上 |
| R3 防循环 | （红侧不跑） | 跳变总数==1 + L3 锚行 + L3 诊断错误面 | `a8_mdlt_result6.json` phase_b |
| R4 reveal 降级 | 无降级包裹，失败逃逸（`a8_red_mdlt_r4.json`） | reveal ok + degraded={capability:'watch'} + 主进程 WARN 锚行 | `a8_mdlt_result.json` phase_c |

### 数字链

- 单测：monacoLoader 10/10 PASS（`a8_green_vitest_module8.txt`）；
  idePanelIpc 27/27 PASS（`a8_green_vitest_idepanel.txt`）；
- typecheck：模块8 / cherry node 双侧零新增（`a8_green_typecheck_*.txt`）；
- 全量回归对账：模块8 69 测 9 失败 / cherry idepanel 249 测 1 失败，均为基线既有族
  （React invalid-hook-call 测试基建族 + app.getPath mock 缺口），与 a6b 基线**零劣化**
  （`a8_regression_module8.txt` / `a8_regression_idepanel_main.txt`）；
- 构建：模块8 dist 重建成功（`a8_dist_build_log.txt`）；
- MDLT 终判：`a8_mdlt_result_final.json`（R1-R4 全闭合）；案卷：`a8_mdlt_case.md`；
  收口报告：`test_reports/f13_t9a8_graduated_recovery.md`。

### 器械 lineage（MDLT 绿侧，全为器械侧修正，产品零改动）

v1（`a8_mdlt_driver.py`）→ v2/v2.1（timeOrigin 序列 + 挂载自检 + markers 清理）
→ v3（t_inject 前移 + 全轮询）→ v4（触发模型重构：面板打开=失败显现触发器）
→ v5（R2 语义钉定：自动恢复=monaco 可加载性恢复，重开文件属正常使用路径，
依据 IdeEditorPane.tsx:76 file=null 初始态）→ `a8_mdlt_result6.json` 全闭合。

### 经验教训

1. sessionStorage 防循环标记按设计跨 reload 存活——恢复类测试每相注入前必须清
   「首失败态」前提（前缀清+全清双保险+计数留痕），否则前轮残留把首失败污染成
   「已 reload 过」（L2 被跳直落 L3，result2/result3 实证）。
2. 观测面结构必须按真实时序组织：编辑器面挂载即 loadMonaco（IdeEditorPane.tsx:77-79），
   L2 reload 会关闭面板——以「树挂载」为注入前提在 L2 路径下永不成立（result4 实证）。
3. 「recovered 锚行在而 viewLines=0」不是产品缺陷——须先读产品代码区分
   「恢复路径已走通但可视层未挂载」与「恢复失败」（result5 归因）。
4. dev 重启重型操作教训（D-T9-1 弹窗风暴 / a8b2 tee GBK 崩溃）：只能用
   a8b3_launch_dev.py（DETACHED + PYTHONIOENCODING=utf-8），根因见 a8b_rootcause.json。
