# Tasks —— F21 IDE 工作台舒适度与入口

> 支线内部任务明细。依赖：`→`；并行：`[P]`；价值判断：`[V]`。机械活测 API：`d:/eureka_agent/deepseekapi.md`。
> 进度/交接写 `note.md`（本目录）。**渲染类判据须经 F16 复核**；F16 未就绪标「当前不可判定」。
> 本 tasks 分**两组**：**阶段 A = 现阶段调研/方案（可立即执行，不等 F16）**；**阶段 B/C = 落实实施（口径定稿后）**。
> **终态（2026-10-12）**：F21 = 已闭合（人类批准「F21批准闭合」；GN-004 R18 警示放行）。R.0~R18 全链全绿；R11~R18 逐轮长文已原文保真抽离 → [归档 14](file:///d:/eureka_agent/.trae/documents/archive/anchors/spec/14_f21_过程叙事_20261013.md)（原位留一行结论）；勾选为终态保留。

---

## 阶段 A —— 现阶段调研/方案（可立即启动，零产品改动）

> 产物 = 五张选型对比表 + 可行性预判 + 拟采纳结论 + 探针脚本；落 `test_reports/f21/**` 与 `note.md`；达成判据 **K8 = CP1**。

- [x] **Task R（调研总入口，CP1）** `→ Task R1~R5` —— **已闭合（2026-10-05；K8 达成，待 GN-004 复核）**
  - [x] SubTask R.0：建立探针目录 `test_reports/f21/{e1,e2,e3,e4,e5}/`；核对与 F19/F20 的文件冲突清单（F19/F20 未启动 ⇒ 无冲突；主线程，2026-10-05）
  - [x] SubTask R.1（E1 调研）`[P]` —— 已闭合（subagent `ses_ef5a7cef3ffeUWSterN6DMIojX`；报告 `test_reports/f21/e1/research_report.md`）
    - [x] R.1.1：读证（全落 file:line；MermaidPreview 依赖闭包无 Redux ⇒ 直接复用成立）
    - [x] R.1.2：探针——A3 宿主注入：**已验证**（薄封装 ~40-60 行代价低；真实 Chromium 6/6 绿：markdown+GFM+mermaid 上屏/可卸载/错误降级）
    - [x] R.1.3：探针——mermaid 单例共享：**已验证零双份**（useMermaid 模块级单例 + import 两次同对象）
    - [x] R.1.4：探针——Monaco markdown-only：**已验证可行**（register.js 269B + tokenizer 6.6KB 惰性；实施须 cherry electron.vite.config.ts 补 2 个深路径 alias，缺失即 rolldown ENOENT）⇒ 可选增强交 CP2 [V]
    - [x] R.1.5：A1~A4 选型对比表**定稿**（A3 主实测加强 / A2 回退 / A1·A4 否决），落 note
  - [x] SubTask R.2（E2 调研）`[P]` —— 已闭合（subagent `ses_ef5a7395affeCS8LnGTXY8qA2g`；报告 `test_reports/f21/e2/research_report.md`）
    - [x] R.2.1：读证（占位=双层结构；diff 数据走 `ctx?.affectedFiles`（idePanelContextBus）不走 idePanelStore ⇒ 判据精化）
    - [x] R.2.2：探针——先红断言 2 红如期（`red_e2_direct.txt`）；基线 e48/e12 10 绿；删探针后全量 121 绿；临时文件零残留
    - [x] R.2.3：B1~B4 选型对比表**定稿**（B3 主 + B2 辅高置信；最小改动点 `IdePanel.tsx:432-433/:436-441` 两条件渲染；与 maximize 天然正交），落 note
  - [x] SubTask R.3（E3 调研）`[P]` —— 已闭合（subagent `ses_ef5a6b937ffeSRHCyByeBm1DuS`；报告 `test_reports/f21/e3/research_report.md`）
    - [x] R.3.1：读证（含锋利发现：7.2/14 是 12px 真实单元宽高，近似公式错字号标定）
    - [x] R.3.2：探针——版本兼容**定稿 `@xterm/addon-fit@^0.11.0`**（registry 同发布列车实证 + headless 运行时绿）
    - [x] R.3.3：探针——度量对比**已量化**（800×300 少 8 列/2 行；字号建议 11→12，13px 骤降 11 列不建议）
    - [x] R.3.4：探针——reflow 实证 resize 重排不截断（回放无需重排）；e7Replay 基线 3/3 绿
    - [x] R.3.5：C1~C4 选型对比表**定稿**（C1 采纳；C2 否决定稿）；**⚠️ spec 描述实测为假：`vite.config.ts:16` external 正则只含 `@xterm/xterm`，实施批必须扩为 `@xterm/(xterm|addon-fit)`**
  - [x] SubTask R.4（E4 调研）`→ R.5` —— 已闭合（subagent `ses_ef594e6d1ffe1207ha3QVqUFiO`；报告 `test_reports/f21/e4/research_report.md`）
    - [x] R.4.1：读证（单例锁在 `index.ts:186`，E60 文档 :154 已漂移；锁粒度=userData；`config.ts:7` 重定向条件仅 dev/自迭代 ⇒ 打包普通多开撞锁）
    - [x] R.4.2：探针——dev 拉起**可行**：最小 env 2 变量（`EUREKA_SPECTRUM_OFFSET`+`EUREKA_PROJECT_ROOT`）红先证两跑实证；真起第二 electron 端到端=未实测（登记）
    - [x] R.4.3：探针——单例锁**定论**（electron 源码实证 userData 粒度；dev 多开不撞、打包撞=缺口）
    - [x] R.4.4：D1~D4 选型对比表**定稿**（**采纳 D1 dev v1，无需回落 D2**；禁令：offset=0 清场含 23333）；副产物观测 ×2 登记（runtime_ports.api 勿读 / 23333 边界）
  - [x] SubTask R.5（E5 调研）`→ R.4` —— 已闭合（subagent `ses_ef589d39fffe3XQCcrC44732ku`；报告 `test_reports/f21/e5/research_report.md`）
    - [x] R.5.1：读证（**新事实：`window.api.relaunchApp` IPC 已存在（preload/index.ts:146 + ipc.ts:563-583）+ 4 处 relaunch 先例**）
    - [x] R.5.2：探针——自迭代端口谱/落点**隔离子进程实测全绿**（offset 20000 / 五口 / 落点 `.eureka-self-iteration/self-iteration-20000`；ensureSelfIterationEnv 沙盒实测 11 键+幂等）
    - [x] R.5.3：探针——relaunch **无 env 注入定论**（electron 41.2.1 官方文档）；标记载体定稿 = args flag `--self-iteration` + 启动最早处 argv→env 转换（~3 行幂等）
    - [x] R.5.4：F1~F3 选型对比表**定稿**（F1 可行性升级「高（行为面）」；F2 备选交 [V]；F3 否决）

- [x] **Task V（口径定稿，CP2）** `[V]` `→ Task R` `→ 人类裁决` —— **已闭合（2026-10-05）**：GN-004 阶段 A 审查警示放行（`ses_ef57e55abffe9aaDYJdI4Ryh05`）+ 人类四轮裁决全部落定——E1 = 默认预览+可切原始 + Monaco markdown-only 纳入；E2 = B3 主+B2 辅；E3 = **12px**（样张 `test_reports/f21/e3/sample/font_sample.png` + addon-fit@^0.11.0 授权）；E4 = 顶栏一键+二次确认（D1 dev v1）；E5 = **Blackbox 藏式暗红按钮**（四轮定稿，六点二次确认「确认，按此实施」）
  - [x] SubTask V.1：五口径全部定稿（E3 样张 subagent `ses_ef568dffaffebh4L9e8G4AEyDQ`；E5 四轮：否决 F1/F2 → 「巧妙/藏/梗」哲学 → blackbox 暗红按钮三点 → 六点梳理二次确认）
  - [x] SubTask V.2：**登记取代 f14「不做 GUI 开关」口径** = `.trae/documents/20261005_模块0_E4E5产品内入口取代f14不做GUI开关口径.md`（s0401 已过闸；人类原话留痕 ×5；K7 双落点齐）
  - [x] SubTask V.3：spec §三 E3 C1 行 external 正则登记式更正 + E5 节 CP2 终裁块 + §二 E5 行 + §6.1 批P3 行均已更新（原文保真保留）

---

## 阶段 B/C —— 落实实施（口径定稿后）

> 文件级并行组：**批P1 = E1 ∥ E3**；**批P2 = E2 ∥ E4**；**批P3 = E5（→E4）**。**E1↔E2 若同触 `IdeEditorPane.tsx` 则 E1 先行**。与 F19 文件冲突即让行。

- [x] **Task 1（E1）: markdown/mermaid 渲染 + 关闭开关** `[P]`（批P1）`→ Task V` —— **通道 A 已闭合（2026-10-05，subagent `ses_ef5593f7cffewjsqndLbjnpcgf`；变更档 `20261005_模块8_E1markdown渲染与开关.md`；证据 `test_reports/f21/e1/impl/`）**；渲染类终判 K1/K2 待通道 B（F16 手法）
  - [x] 1.1：`deps.ts` 扩注入面（`MarkdownPreview?` 可选字段 + `getIdePanelMarkdownPreview()` 未注入返 null）；cherry `idePanelHost.ts:17,54` 挂点接线
  - [x] 1.2：cherry 薄封装 `MarkdownPreview.tsx`（ReactMarkdown+remarkGfm；```mermaid 代码块映射既有 `MermaidPreview`；~50 行）——复用成立
  - [x] 1.3：`IdeEditorPane.tsx` 增 `PreviewToggleButton`（data-testid `ide-panel-editor-preview-toggle`，MaximizeButton 同族）+ 预览态分支优先于 monaco error 面 + 切换重挂载兜底首绑
  - [x] 1.4：开关态存 `idePanelStore.markdownPreview`（默认 true 预览态，纯 UI 态未入 public 契约）；mermaid 解析失败由 MermaidPreview PreviewError 降级
  - [x] 1.5：先红后绿（改前 5 红机制缺位 / 改后 10/10 绿 + cherry browser 4/4 绿 + 回归 131 绿）+ **F16 复核（K1/K2）= 待通道 B**（另：Monaco markdown-only 已纳入——`monacoLoader.registerMarkdownLanguage` + cherry electron.vite.config.ts 补 2 深路径 alias/optimizeDeps）
  - [x] 1.6：N/A——CP2 定稿 A3，未回落 A2

- [x] **Task 2（E2）: monaco 默认面治理** `[P]`（批P2）`→ Task V` —— **通道 A 已闭合（2026-10-05，subagent `ses_ef5486910ffepwfRUX23wBtIHb`；变更档 `20261005_模块8_E2默认面收敛.md`（GN-004 观察项⑥更正：原引「治理」为笔误，磁盘实名「收敛」）；证据 `test_reports/f21/e2/impl/`）**；K3 待通道 B
  - [x] 2.1：`IdePanel.tsx:445-460`（diff 区 `(ctx?.affectedFiles?.length ?? 0) > 0`）+ `:464-481`（时间线区 `traces.length > 0 || watcherHealth.length > 0`）按需浮现；B2 折叠 = `CollapseHeader`（testid `ide-panel-{diff,timeline}-collapse`）+ store `diffCollapsed/timelineCollapsed`
  - [x] 2.2：编辑器默认面 = 维持 fontSize 12（与终端 12px 对齐防倒挂，决策登记变更档）；`readOnly`/`minimap off` 保留；**未触 `IdeEditorPane.tsx`**（E1 文件面零触碰实证）
  - [x] 2.3：与 `editorMaximized` 幂等（B3 只加在 `!editorMaximized` 分支内，R5 三用例实证）
  - [x] 2.4：先红后绿（RED 11 failed 可归因 / GREEN 16/16 + 全量 154 绿 + typecheck 0）+ **F16 复核（K3）= 待通道 B**

- [x] **Task 3（E3）: 终端可读性** `[P]`（批P1）`→ Task V` —— **通道 A 已闭合（2026-10-05，subagent `ses_ef5591296ffeILSRyFmoDG13gF`；变更档 `20261005_模块8_E3终端fit与12px.md`；证据 `test_reports/f21/e3/impl/`）**；K4 待通道 B
  - [x] 3.1：`@xterm/addon-fit@^0.11.0` 引入（CP2 人类已授权；resolved 0.11.0 零 peerDeps）；**external 正则已按 R.3.5 实测扩为 `@xterm/(xterm|addon-fit)`**（`vite.config.ts:18`，spec C1 行登记式更正经 V.3 落）
  - [x] 3.2：`IdeTerminal.tsx` FitAddon 精确 fit 替代近似度量（`fitAddon.fit()` 单调用）；字号 11→12（CP2 样张裁决）；「仅底部自动滚」保留；回放不变（reflow 实证无需重排）
  - [x] 3.3：先红后绿（jsdom RED 3 红含近似 `[111,21]` 实值 / GREEN 7/7 + 真实 Chromium 探针 11px=119×25 vs 12px=109×21 + 反事实必败）+ **F16 复核（K4）= 待通道 B**
  - [x] 3.4：选型结论文档 = `test_reports/f21/e3/xterm_vs_alternatives_final.md`（K4 附带交付物）

- [x] **Task 4（E4）: 多开按钮（E60 产品内入口）** `[P]`（批P2）`→ Task V` —— **通道 A 已闭合（2026-10-05，subagent `ses_ef5482e2dffeF3sJ9wjz8No1MR` + env 消毒修复 `ses_ef5204d94ffe3GHvYlHL8uGGuK`；变更档 `20261005_模块0_E4多开产品内入口.md`；证据 `test_reports/f21/e4/impl/`）**；K5 端到端受控验证待通道 B
  - [x] 4.1：D1 落地——主进程 `EurekaInstanceLauncher.ts`（spawn `start_dev.py --no-kill` + offset 选取算法 N∈{100..2000} 四口全空最小 N，永非 0）+ IPC `IpcChannel.ts:441-443`/`ipc.ts:1085`/preload `eurekaInstance` 命名空间 + 渲染 `SpawnInstanceButton.tsx`（`AgentNavbar.tsx:96-97` 顶栏挂载，仅 dev 渲染）
  - [x] 4.2：入口含显式态提示（当前实例 tag / 端口谱）+ 二次确认；offset env 与 E60 端口谱同源（`PORT_SPECTRUM.services` 唯一真相源）
  - [x] 4.3：先红后绿（RED #1 模块缺席 / RED #2 反事实 6/6 AssertionError / GREEN main 22/22 + UI 6/6 真实 Chromium）+ K7 口径取代登记**已落**（CP2 V.2）；**「真起第二实例端到端」受控验证 = 待通道 B**（note 七字段 5 登记项）
  - [x] 4.4：N/A——R.4 证实 dev 可行，未回落 D2；**打包撞锁缺口 = 登记不做**（spec §三 E4 + 变更档）

- [x] **Task 5（E5）: 自迭代模式按钮（E61 产品内入口，CP2 终裁 = Blackbox 藏式暗红按钮）** `→ Task 4`（批P3，复用同一 spawn IPC，同入口机制串行）—— **通道 A 已闭合（2026-10-05，subagent `ses_ef534b087ffeYRYHCr93StJYbg`；变更档 `20261005_模块0_E5自迭代藏式入口.md`；证据 `test_reports/f21/e5/impl/`）**；K6 端到端（点火→端口谱就位）待通道 B
  - [x] 5.1：`blackboxHost.ts:44,297` 挂点 wrapper（面板 wrapper 兄弟挂载，add-only 带登记注释，**模块10 零改动**）+ `SelfIterationTrigger.tsx`（暗红小圆钮 + hover 梗「⛔ 千万不要点这个按钮」+ 副行）
  - [x] 5.2：二次确认警告梗 Modal（「都说了不要点。」/「我意已决，点火」/「饶它一命」+ `destroyOnHidden`）；确认后经 E4 共用 `spawnInstance({mode:'self-iteration'})` 拉起 `start_dev.py --self-iteration --no-kill`（新窗口并行、零 relaunch、零打断）
  - [x] 5.3：回显当前实例 tag/mode（确认层 + tooltip）；槽位算法 N∈{20000..20000+19·100} 五口全空最小 N（结构性永非 offset=0）+ 全族 env 消毒 25 键 + `EUREKA_SELF_ITERATION_SUFFIX=<i>`（与 E61 端口谱推导同源）
  - [x] 5.4：先红后绿（RED #1 分支未填充 14 failed / RED #2 反事实 7/7 AssertionError / GREEN main 38/38〔E5 16+E4 22〕+ UI 9/9 真实 Chromium；全程 mock spawn 零真进程、不撞 23333、不触 offset=0）；**点火→自迭代端口谱就位端到端 = 待通道 B**；K7 已登记（同 E4 合并档）

- [ ] **Task 6: 收口（CP5）** `[V]` `→ Task 1~5` —— **执行中（2026-10-05 本轮）**：dist 已重建并留 SHA256；余 = 通道 B 复核（K1~K6）→ 对账 → GN-004 → 人类终审
  - [ ] 6.1：K1~K8 判据逐条对账（**渲染类 K1~K4 经 F16 复核**——通道 B subagent 执行中）
  - [x] 6.2：`dist/` 已重建（2026-10-05 15:26，主线程统一），SHA256 证据 = `test_reports/f21/dist_sha256_after_rebuild.json`（24 件全录；本轮复核 24/24 与现盘一致）
  - [ ] 6.3：GN-004 独立审查 + note 更新 + 主控登记
  - [ ] 6.4：人类终审

---

## 阶段 R —— 人类活测返工批（2026-10-06，`[V]` 不批准七项 → 全部闭合）

> 发端：人类 2026-10-06 活测终审 = 不批准（七项反馈，原文见 note 审查记录）；本阶段 = 逐项返工 + 统一通道 B 收口。

- [x] **R1 终端收纳/放大/多终端**：R1-A 折叠+最大化（变更档 `20261006_模块8_终端区折叠与最大化.md`；rverify A 活体绿）+ R1-B 多终端「会话分组+调用级 tab」（`invocation_id` 契约 1.0.0→1.1.0；变更档 `20261006_模块8_多终端标签页与invocation契约.md`；rverifyB 活体 G1~G5 绿）
- [x] **R2 验收环境辅助**：obs⑩ Fix-1 落地（stdout 可见）+ rverifyB 演示帧（`rverifyB/frames/`）——终端效果可看
- [x] **R3 暗红钮遮挡（纯 bug）**：zIndex 1250 修复 + rverify A 视觉级绿（变更档 `20261006_模块8_自迭代按钮遮挡修复.md` + `20261006_模块8_E4弹层zIndex同族修复.md`）
- [x] **R4 多开实例配置迁移**：方案 B JSON seed 单向播种（变更档 `20261006_模块0_多开配置seed迁移.md`；r4seed 真 spawn 活测 C1~C3/C4a/C5~C7 达成；C4b 当前不可判定）
- [x] **R5 锁定状态条**：单灯牌+短文案+去二重（变更档 `20261006_模块8_锁定状态条精简修复.md`；rverify A 绿）
- [x] **R6 工作区搜索**：文件名优先通路（变更档 `20261006_模块8_工作区搜索缺陷修复.md`；rverify A 绿）
- [x] **R7 obs⑧⑩**：obs⑧ 点火验证（rverify B：api 43333 绿；kernel 腿当前不可判定）+ obs⑩ stdout 流式（变更档 `20261006_模块0_终端stdout流式修复.md`；rverifyB 活体转绿）
- [x] **R 批附带**：组件测试基建 cwd 盘符修复（变更档 `20261006_模块8_组件测试基建修复.md`）+ 桥 SSE 器械假红诊断（F17 域，`20261006_模块0_桥SSE零帧缺陷诊断.md`）
- [x] **D1（rverifyB 活体抓出）**：终端帧 session_id 双层回退修复（变更档 `20261006_模块0_终端帧sessionID双层回退修复.md`；d1fix RED4→GREEN22/273；d1live 新实例活体绿）
- [ ] **CP5 收口**：GN-004 终审 + 人类终审 [V] + craft 入册（执行中，本轮）

---

## 阶段 R8 —— 人类第三轮不通过（2026-10-07 五项）→ 修复与复验

> 发端：人类第三轮活测终审 = 不通过（多开不好使 / 红按钮未呈现自迭代实例 / UI 无实例辨识 / IDE 不能加 root / 要求机械活测演示或修批）；问题档 `20261007_模块0_F21三轮不通过问题登记与R8修复批.md`。

- [x] **R8-1/2 多开与自迭代（体验层 + 资源优化）**：并发守卫（`EUREKA_SPAWN_IN_PROGRESS` + cross-component latch）+ 就绪三段 toast（`eureka-instance:await-ready`）+ 核共享（shared 钉核口/健康复用/不杀非本实例核/config 变更跳过重启；F1 对齐基线实际核口）+ runningInstances 计数
- [x] **R8-3 顶栏实例徽标**：`InstanceBadge`（tone=regular/multi/self-iteration + hover 端口谱）；**F2** 空态/服务态/top 模式可达
- [x] **R8-4 IDE 加 root 可达性**：去 watchRoots 硬闸门（listTree 校验 + degraded 提示）+ 头部入口 + 浏览…（既有 selectFolder）
- [x] **R8-6 offset 实例 watcher 路径漂移修复**：`hostLifecycle` dev 四级解析 + `start_dev.py` 注入 `EUREKA_WATCHER_HOST_ENTRY`（同类漂移 2 处登记移交）
- [x] **F1（收尾）**：自迭代 spawn 携带 seed + awaitReady 兜底 + shared 核口对齐实际基线
- [x] **统一演示批（demo）**：案 A 多开全链闭合（守卫/核共享/徽标/加 root/watcher/零残留/baseline 存活；OOM 零复现）；案 B 点火守卫+独占核闭合、实例面不可判定 → 转 F1/F2
- [x] **复验批（demo2）**：案 B′ 自迭代点火即达 12/12；案 D 共享核口对齐 6/7（D5 前提失效）；案 E awaitReady 后置 ready；零残留 + 零 OOM
- [x] **R8-5 活测手法修正 + craft 入册**（已闭合：手册 §B-增补10 = F21-B-38~B-45，8 条；拆分评估=不拆留痕；方法审计三缺口+五步检查单；s0401 ALLOWED）
- [x] **GN-004（R8 批）**（已闭合：警示放行无 [SOFT_BLOCK]；O-2/O-4/O-7 已就地落实）
- [ ] **人类终审**（含 N1/N2/N3/N5 裁决 + 落实项 O-1/O-3）

---

## 阶段 R9 —— 人类第四轮不通过（2026-10-07 五项）+ 追命（黑窗/浏览器弹窗）· 已执行

> 发端：人类第四轮活测终审 = 不通过（五项）+ 追命「不要再看到弹窗」；策略档 `20261007_模块0_F21四轮不通过问题登记与R9策略.md`。**执行期经网络中断两次均按 rules-7 续接。**

- [x] **Wave 1（并行）**：R9-2α 调查（桥 SSE 协程饿死+守护误判→孤儿桥链定谳，`ses_eeae7ba72ffe1hNlsl00fKC4uV`）∥ R9-1a blackbox 实例标识（`ses_eeae78a8affefpgVib9tec3z6f`）∥ R9-3 锁定徽标入标题行（`ses_eeae75d1effeojuXa7Zip4sOAB`）∥ R9-4 红钮文案（`ses_eeae74010ffeGp01UsclZTPqvQ`）
- [x] **Wave 2（串行/合批）**：R9-2β 修复 + R9-5 黑框（`ses_eead00876ffeXtnhZMcpCDyBHy`）+ R9-1 徽标精简（`ses_eeacfd89effewiloN9C9KP6mYX`）
- [x] **弹窗全歼批**（人类追命独立攻坚）：浏览器根修（devOriginGuard 谱驱动）+ 守护误判硬化 + 全仓 64 文件补无窗旗标 + 看护闸（`ses_eea4fd8f3ffecAVXKPGywtujmn` + 主线程追记 t6c10 回合 GREEN）
- [x] **Wave 3 统一全面活测（双形态）**：S3（`ses_ee9881828ffez5sMP0BNAMQT3R`）骨架全绿 + obs⑧ kernel 腿闭合；抓出 F1/F2/F3 真缺陷 → **S4 修复批**（`ses_ee95ddccaffeBbTITXzyWjZgw6`，首拉限额中断→同会话续接）F1~F4 全修 + 双形态回合 GREEN → **S5 SI 配置生成源修复**（`ses_ee8fd6413ffexjmFp4gIjiym5O`）零手工回合 GREEN；S1 侧车刷新（`ses_ee998c3c6ffexif5q2g7Wb6bzy`）/ S2 收口 dossier+craft 候选（`ses_ee998828cffekHFXOn7PSwaa6X`）
- [x] **GN-004（R9 批+弹窗批+修复批收口包）**：警示放行（无 [SOFT_BLOCK]，ses_ee8e4ec30fferfFOy9TKVb5aNO；观察项已处置）
- [x] **craft 入册批（H4 人类批准）**：§B-增补11 = F21-B-46~B-64（19 条）+ §A×1；s0401 ALLOWED；手册 185,490B→213,661B（ses_ee8c7cd3fffeVk8OChUJCN7s6L）
- [x] **Wave 4（余）**：人类终审（第五次验收）= **不批准（2026-10-08，8 项）** → R10 批立案

### R10 批（2026-10-08 五轮不通过 8 项）

- [x] **W1**：#1 归因终判——主因=共享栈帧投递延迟+桥 SSE 池缺陷（f17 消融排除；配方 A 复现 100%）（ses_ee8a74e35ffevazABD3oTZAiZ7）
- [x] **W2**：#8 归因——投递积压+配对失配（非 F21 引入；F17 主修/F19 补）（ses_ee8a73e85ffetJPfsBrMXwFtod）
- [x] **W3**：#2 终端聚合重构完成（12/12+239/239+通道 B 6/6）（ses_ee8a72f4bffefCltdX621xu66N）
- [x] **W4**：#3 diff 修复（10648ms→4ms）+ #4 FollowSelect（ses_ee8a72270ffe4Np38W3UUMXJtL）
- [x] **W5**：#5 搜索修复（单 root 断点；9/9+244/244；空返回→原 id 续接）（ses_ee8a716c3ffezoEgHBGatOSB62）
- [x] **W6**：#6+#7 修复完成（33/33+通道 B 绿红绿）（ses_ee8a70981ffehV3VIcGc6exJak）
- [x] **W8**：桥 SSE 池修复完成（静态+mock；RED 6f/1p→GREEN 7/7；通道 B 延 W7）（ses_ee84cb19affeom6A2z1sP0A8qw）
- [x] **W9**：model=空 + 发送 400 修复完成（RED→GREEN 15/15；通道 B 延 W7）（ses_ee84ca487ffelEtMR18aKaE53p）
- [x] **W7-1**：环境重建 + W3~W6 live 抽查全绿（dev-280 四案；OFFSET_REGISTRY 首建）（ses_ee4f804faffe5TBXZiA0unk0uD）
- [x] **W7-2**：dist 终版重建完成（26 件幂等；ses_ee4d61c2dffe0r1SKebdx11lS8）
- [ ] **W7-3**：GN-004 终审 + 呈人类第六次验收
- [x] **W10-1**：多开阻塞归因与容量预算完成（策略因 9/11≈82%；端口撞号 0/16；单实例 2642MB/15 进程；安全 N=3~4；参数建议 24/48/32）（`ses_ee5b6ad86ffe7nfHX55NbYTvLR`）
- [x] **W10-2**：桥容量完成（u0_capacity_params.py 单点定义 24/48/32；RED 7f/4p→GREEN 11/11；回归全绿）（`ses_ee581bcb3ffexGYGeLpaZtfLQd`）
- [x] **W10-3**：并行实测完成（**多开可用 ✓**：3 实例并存+并发回合 5/5+桥爆测全绿；W8/W9 通道 B live 通过）（`ses_ee581abacffeizlKd6uiBJt3n0`）
- [x] **W10-4**：落盘完成（craft §B-增补12 12 条 + AGENTS v29〔v28 顺延〕）（ses_ee5117062ffeC4cQCO2wjKZYRM）
- [x] **W10-5**：完成（RED 8f/2p→GREEN 10/10+13/13；runbook 就绪；live 过渡留协同窗口）（ses_ee52f9ca2ffe5PBCKXCRpF3zj6）
- [x] **M1**：SI 隔离审计 + 启动审计 + dev-300 交付（SI 三面隔离活体成立；3 缺口登记〔.anchors/env-only/packaged〕；STARTUP 1 危险+3 高缺失；dev-300 交付运行）（ses_ee4c3b23fffeR3iYmHSEfyWk27）
- [x] **M2**：SI 隔离补口 + STARTUP 修正（.anchors 隔离落点 / env-only 对齐 / packaged 配置 / §三 重写；红先证 4f→4p；回归 40/40；typecheck 0）（ses_ee4bb13bbffeGFLi9UYFfAAvbb）
- [x] **M3-A**：搜索性能修复完成（取消/预算/并发 + 防抖稳定；红先证两跑；收口活验 G×7 绿）（ses_ee453f2f4ffeS2GL4k2931Vt8b）
- [x] **M3-B**：时间线下线与 diff 认知重造完成（双通道；收口活验 G×6 绿）（ses_ee453dae7ffeHT3hFtQU7AvmCQ）
- [x] **M3-C**：三修收口完成（组合回归 module8 33/251 + cherry idepanel 27/291 + 双 typecheck；dist 25 件幂等；dev-300 重启；通道B 三案 13 绿 + 红先证全过；回填+handover）（ses_ee43f671dffevoAcyLv6ueR22u）

### M4 批（2026-10-08 晚追加：diff 全屏放大 + 人类终端；发端=人类指令「继续追加task修…委派subagent继续调优」）

> 双流编辑登记：本段由同队列并行流先行登记；本流已实际完成 M4-A（含 live）与 M4-B Stage 1——成果见 note §7.1，请消费勿重做。
>
> **批状态 = 未闭合（2026-10-09 人类指令「暂不判闭合。对齐现状，更新锚点」）**——完成面 = M4-A / A-live / S / B2 / C；**闭合门四件**：① 契约落定（`F21:M4:contract-minor-01` = awaiting_human → Geass 落盘）② 契约正负例 ③ GN-004（M4 批 + s0601 适配）④ 人类终验。

- [x] **M4-A**：diff 区全屏最大化完成（三态互斥；编辑器/终端保挂载；RED 10F/1P→GREEN 11/11〔含受控回摆重证〕；module8 34/262；tsc 0；变更档 模块8-20261008-07）（ses_ee3d61cd1ffeyQIKKoH62kd6jt）
- [x] **M4-A-live**：热更 + 冒烟完成（dist `9568B33D…` 两跑幂等；dev-300 受控 reload；6/6 绿 + 红先证 6/6；人类可试）（ses_ee3ca6f8affeo6Dgzm6q0a8F50）
- [x] **M4-B Stage 1**：人类终端可行性 + 设计 + 契约提案完成（选型=@homebridge/node-pty-prebuilt-multiarch〔N-API 中立〕全链实锤；零生产改动；**待人类授权**）（ses_ee3d60499ffeXg5O5ViHCu2cI0）
- [x] **M4-S**：缺快照预判（diffable）+ 会话改动清单降噪完成（双通道红绿；module8 35/270 + cherry 27/295；并入同次契约 MINOR 提案；变更档 模块8-20261009-01）（ses_ee3b02d91ffe1r124UUxumqdCr）
- [x] **M4-B Stage 2**：人类终端实现完成（+按钮 + PTY 宿主 + IPC + 红先证；回归 module8 37/288 + cherry 28/307；Electron 7b 首验 PASS；变更档 模块8-20261009-02）（ses_ee39ed77affektkxCkNk2p6PTL）
- [x] **M4-C**：收口完成（组合回归 37/288 + 28/307 + 双 tc 0；dist 26 件 `BECDF8CC…` 两跑幂等；dev-300 重启〔root 8148 / electron 22316〕；通道 B 三案+B2b 全绿〔15 绿 + 红先证 15/15〕；F20 零扰动；**契约落定子项 = 待 Geass 落盘（阻断项登记）**；回填 + handover）（ses_ee38a6476ffeYnHffrtjF5ldeP）
- [ ] **M4 批闭合门**：契约落定（awaiting_human）→ 契约正负例 → GN-004（M4 批+s0601 适配）→ 人类终验（四件齐方可判闭合）

### R11 批（2026-10-10 晚 第六次验收不通过 9 项 · 调研定位批）

> 发端 = 人类基线 dev 试用 M4 后 9 项反馈（原话保真于 `20261010_模块0_F21六轮不通过问题登记与R11调研定位.md` §一）；人类指令 =「不闭合，继续优化。先调研，先定位，必要时波普尔之剑取证」。

- [x] **R11-0 问题登记 + 活体只读取证**（主线程）——#1 GN-004 假失败根因锁定 `u0_governance_consumer.py:2226-2232`（SSE 兜底结算无 asyncio loop ⇒ fail-close execution_failed；账本/核侧/Dexie 三方对账齐）；#2 逐步 reasoning 全量渲染；#3 假失败后置冒出 + T2 误判；详情 → 归档14 §B1
- [x] **R11-1 #4/#5 裁决中心调研**（`ses_eda9fe522ffeZqGDy1o3CqI6ZQ`）：无界面 = 内嵌卡列表（`U6QuestionCardList.tsx:20-26` 无 max-height + `U6QuestionCard.tsx:119-120` 无 clamp + `madoka_orchestrator.py:198` 无截断源）；#5 主链 `ClickableFilePath` 可零成本复用；报告 `r11/r11_u6_report.md`
- [x] **R11-2 #6/#7 性能调研**（`ses_eda9f6aebffe310Uymt6QbYWXQ`）：#6 = rg 无 `--threads` CPU 风暴（317,996 文件全树冷扫）+ 搜索面未 memo + store 无 selector 全量订阅；#7 = sessionDiff 每次全量重算（串行 stat ≤2000 + MD5）+ 双层零缓存 + 无 loading 态；报告 `r11/r11_perf_report.md`
- [x] **R11-3 #8/#9 设计调研**（主线程）：#8 sessionDiff 无轮次字段 ⇒ mtimeMs × 核消息轮边界 join 分组方案；#9 TabRow 无 overflow 约束（组折叠已有）
- [x] **R11-4 修复方案呈人类裁决 [V]**（2026-10-10 19:0x 已裁：全批 P0→P3 + 串并行；#4=整卡保留+tab；#2=只隐藏近空段；#8=轮次折叠+顺序导航；登记档 §六）
- [x] **R11-5 修复批执行（三波全绿 + 收口）**——Wave1 治理假失败根修 + 渲染侧（近空思考段隐藏/T2 同回合保护）；Wave2 裁决中心收纳 + 搜索性能；Wave3 会话改动缓存 + 轮次 diff；收口 = dist 28 件 `FA93457F` 幂等（22:29 受控重启全生效）；详情（各 Wave 判据 + id）→ 归档14 §B2
- [ ] **R12 修复批（第七轮 3 项；登记档 = `20261010_模块0_F21七轮问题登记与R12调研定位.md`）**：
  - [x] **R12-0/A/B/C + 收口**——R12-0 三案定位；R12-A 案1：主犯 = 文件树全量重渲（~3s）→ affected 快照迁 store（live 0 长任务）；R12-B 案2：根因修正 = 订阅期补产 restored 帧 + D_div 误收敛 → 静默自收口 + reconcileKernelTruth（live status=success/errBlocks=0）；R12-C 案3：GN-004 skip 活体直拉 46s 通过 + 工具描述修正；收口：dist 28 件 `5B88393D` ×3 幂等 + live 三案终验 + 陈测 23 红→0；残余 = 首击 ~0.2s / 树重渲其它触发面 / D_end 另族（F17 线）/ schema 文本 s0601 呈请；详情 → 归档14 §B3

### R13 批（2026-10-11 八轮问题 · 四路并行 · 波普尔之剑）

立案/取证总档：`.trae/documents/20261011_模块0_F21八轮问题登记与R13调研定位.md`；四路变更档 `20261011_模块8_R13{A,B,C,D}_*.md`。

- [x] **R13-A 案1 diff 缺改删**：根因 = BFS 2000 窗口边界文件无磁盘复核直判 deleted；修复 = 扫描缺席先磁盘复核 + truncated 语义显式（红先证 20/20；收口 live 0 假 deleted）；残余 = 截断 added 覆盖不全 / >256KB 无快照（设计边界）→ 归档14 §B4
- [x] **R13-B 案2 编辑器陈旧缓存**：根因 = 缓存命中不重读 + fs 帧仅刷 activeFile + 键大小写分裂；修复 = findIdeFileKey/refreshFileContent/键合并（红先证 6/6；live 绿）；残余 = oversize 不重读 / fs 帧无 mtime·size（契约冻结）/ unlink 不清缓存 → 归档14 §B4
- [x] **R13-C 案3 委派双渲染**：根因 = topic 键悬空致守卫 fail-open 重放重复建块 + 组无 id 去重；修复 = topic 引用面扫描 + 按 id 去重（live 重放 ×3 零新增）；残余 = 重放空 unknown 占位 / 脏行 b69dc79a → 归档14 §B4
- [x] **R13-D 案4 子会话分组拆分**：根因 = 运行中挂载 REPLACE + 流换代 + 逐实例 rekey 键错位；修复 = turnCoalesce 回合合并（RED 4 泡→GREEN 3 泡；红先证 10/10 + 43/43）→ 归档14 §B4
- [x] **R13 收口（主线程）**：范围核验（四 lane 零交叠/零 public）→ 受控重启（旧树 15764 停 → 新 start_dev 20064；03:01 起，03:02:16 就绪）→ live 终验（A 关闭脚本 PASS + C/D 重启后抽查过）→ 锚点回填 → 呈报人类第九次试用（核 4096 待 GUI 拉起）。

### R14 批（2026-10-11 九轮问题 · 五路并行调查 · 调查完成待裁决）

立案/汇报档：`.trae/documents/20261011_模块0_F21九轮问题登记与R14调查汇报.md`；证据根 `test_reports/f21/r14/{l1..l5}/`。

- [x] **L1 案1 diff 语义调查**（`ses_ed6c619d9ffemwz2l37Z4RLb9M`）：机制实证（创建晚于基线 2.4s → added → original='' → +707 −1 全绿顶红行）；「只改第三章」轮 = edit 载荷在核 DB、产品侧无前态；选项 A/B/C/D + 推荐（C 立即 + B2 目标）；待人类决策 5 点。
- [x] **L2 案5 回合中断调查**（`ses_ed6c5e530fferCPzkZ1AcX8YPx`）：根因 (c) 核真值未参与结算（D_self busy 盲区 + 瞬断 latch）；受控等值复现 α HIT（错误块时核 busy，核正常完成）；人类实例 12:17:04 错误块时核 busy 至 12:21:45；修复预案四件 + 环境洪峰线索。
- [x] **L3 案3 性能调查**（`ses_ed6c58d9affe7JMfR9iiuqN13w`）：点文件 175-366ms（IPC 非主犯）；热点五处（MarkdownPreview 无 memo / IdeEditorPane 全量订阅 / store 无 selector / trace 噪声 / 树等回执）；判定 (c) 叠加 IDE 为主；修复六件按序。
- [x] **L4 案2+6 调查设计**（`ses_ed6c5399affecmhk5Kz4cpu2DZ`）：空白期 3.4-13.5s（分段量化）；根因 = messageHasVisibleContent 滤除空助手消息 → 占位不可达；AgentWorkingIndicator 设计；案6 四处运行标识（左栏委派区零标识为最大缺口）。
- [x] **L5 案4 自动跟随调查设计**（`ses_ed6c50cadffebSHaWuv4T8303i`）：现状红证（跟随挂条数 deps + 末页重置）；侦测面实证（wheel/滚动条/程序性标记）；useStickToBottom 设计 + 双通道判据。
- [x] **R14 行动批（五路并行修复 + 收口，2026-10-11 13:5x-14:5x）**：人类裁决（按轮 B2 + s0601 授权）→ 五路完成（A 案5 哨兵四件 / B 案3 六件 / C 案4 useStickToBottom / D 案1 按轮快照 B2 零契约 / E 案2 指示器 + 案6 RunningPulse）；收口：点文件热态 58ms + 0 长任务、小文件冷开 57ms、打字 0 长任务；残余 = openRoundMerge 未接轮快照 / store 5 消费者迁移 / 大文件冷开 / 文案待审定；详情（5 路 id + 判据）→ 归档14 §B5
- [x] **R15 调查批（五路并行，2026-10-11 15:5x-16:3x）**：人类第十轮四案 → 五路只读交付（m1 卡顿双链；m2 尾部丢帧 >1000 帧；m3 **MDLT-RC 机制交付**〔三层六断言 + 红先证 R1~R6 全红〕；m4 冷开 0.37–9.6s 走饱和桥；m5 重入丢帧 + keptLocal 碎片）；汇报档 = `.trae/documents/20261011_模块0_F21十轮问题登记与R15调查汇报.md`；详情 → 归档14 §B6
- [x] **R15 行动批（六路并行修复 + 两路收口，2026-10-11 17:0x-18:3x）**：人类批准「并行开工」→ Wave1 四路（主进程 reconcile/bus/负缓存；渲染层重入自愈；md 首开延后；MDLT-RC craft 候选）+ Wave2 两路（SubagentLoadingIndicator；桥槽位解耦候选）→ 终验：**六断言主会话终跑全绿**、子会话冷开 42/78ms、切会话 130–138ms、§5.5 洪泛 ≥5000× 降幅；回归 **0 本批引入红**（4 条既有红定性归档）；未闭合：智能体 tab 冷挂载（新残余）/ B1 协同未发起 / 4 条既有红待裁决 / 加载文案待审；详情 → 归档14 §B7
- [x] **R16 调查批（四路并行，2026-10-11 19:4x-20:3x）**：会话消失 fact-check（**部分成立**：D1 镜像登记延迟 30min~18.8h、63 例永久残留；人类手聊 3 样本无延迟）+ 全工具链基线普查（**grep 异常实锤** p50 989ms / p95 42.1s / max 2.06m，全仓 55.6 万文件；read 正常 p50 19ms；4 探针工具恒错 `u.split`）；汇报档 = `.trae/documents/20261011_模块0_F21R16会话消失与全工具链基线调查汇报.md`；详情 → 归档14 §B8
- [x] **R17 批（共识驱动全执行，2026-10-11 晚~10-12 01:5x）**：人类逐项裁决「充分共识后开工」→ 全批执行完毕；收口终值：探针 4/4；**K2C 626→0**；S **6.2s→805/696ms**；**桥 counters 28/28 + 32 并发 0 失败**；J1 **+12.6s→+0.18s**；**7/7 既有红全转绿**；main **619/619**、browser 455 全绿；GN-004 双审 = 警示放行；汇报档 = `.trae/documents/20261012_模块0_F21R17批执行汇报.md`；待人类：craft H4 / D2 P0-P2 / D4 J2；详情（全 id）→ 归档14 §B9
- [x] **R18 批（grep 修复 + craft 入册 + git 化 + J2，2026-10-12 01:5x-03:4x）**：人类批准（craft H4 / D 系列优化 / grep 修复）→ Wave A 四路 + Wave B 收口；终值：grep 三层修复（P0 解析容错 + P1 limit 参数化 + 工程 git 化）全仓 **191.8s→7.7s（24.8×）**、**live 全仓 14.8s**；craft 入册 **§B-增补13/F21-B-77**；J2 孤儿 finish 有界缓冲（renderer 9/9 + main 3/3）；dist 停核窗替换 `B9847E38→F0BEE019`；main 622/0、browser 464 全绿；未闭合：legacy maxfs 接线（另批）/ J2 live 观察（人类下次使用）/ 冷首会话一次性预热 +37.9s 观察；详情 → 归档14 §B10
- [x] **支线闭合登记（2026-10-12 · 人类批准「F21批准闭合」）**：闭合证据 = note §八（R.0~R18 全链 + 双通道 + 全量回归全绿〔main 622/0、browser 464、jsdom/m8/typecheck〕+ GN-004 R18 警示放行〔`F21:R18:batch-gn004-01`，无 [SOFT_BLOCK]，三观察项已收〕）；残余登记 = legacy grep maxfs 接线（另批）/ J2 live 观察（人类使用中）/ 冷首会话一次性预热 +37.9s / c3 时间不确定度 / P2 co-load 口径（自披露）；接续 = 汇流合流收口（主控 converge-s45-render-alignment）→ 回主干 T18 收口 [V]。

---

## Task Dependencies & 串并行策略

- **阶段 A 可立即启动**（不等 F16；零产品改动）；`R.1 ∥ R.2 ∥ R.3`；`R.4 → R.5`（入口相关连做，E4 先）。
- **阶段 B/C 门禁**：`Task V（CP2 人类裁决）` 全部通过后方可进实施。
- **批P1**：`Task 1（E1）∥ Task 3（E3）`——文件不相交（E1 = `IdeEditorPane.tsx`+新组件+`deps.ts`；E3 = `IdeTerminal.tsx`+`package.json`）。
- **批P2**：`Task 2（E2）∥ Task 4（E4）`——文件不相交。
- **批P3**：`Task 5（E5）→ Task 4`——同入口面/relaunch 机制，**同文件串行**。
- **E1↔E2 文件级串行约束**：编辑器面（切换 + 空态）统一归 E1；E2 不触 `IdeEditorPane.tsx`。若无法避免 ⇒ E1 先行。
- **与 F19 冲突**：F19 触 cherry 渲染层；P2/P3 批启动前核对 F19 在写文件清单，冲突即让行（人类指挥）。
- **F16 依赖**：K1~K4 判据须 F16 复核；F16 未就绪时一律标「当前不可判定」，**不得勾选闭合**。

---

## subagent 执行台账（rules-0 §四-11，8 字段）

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|
| R E1 调研 | RA1 | general | E1 选型对比表+可行性+探针 | ses_ef5a7cef3ffeUWSterN6DMIojX | `note.md` + `test_reports/f21/e1/research_report.md` | 本支线启动点 | 已完成（2026-10-05） |
| R E2 调研 | RA1 | general | E2 选型对比表+可行性+探针 | ses_ef5a7395affeCS8LnGTXY8qA2g | `note.md` + `test_reports/f21/e2/research_report.md` | 本支线启动点 | 已完成（2026-10-05） |
| R E3 调研 | RA1 | general | E3 选型对比表+可行性+探针 | ses_ef5a6b937ffeSRHCyByeBm1DuS | `note.md` + `test_reports/f21/e3/research_report.md` | 本支线启动点 | 已完成（2026-10-05） |
| R E4 调研 | — | general | E4 选型对比表+可行性+探针 | ses_ef594e6d1ffe1207ha3QVqUFiO | `note.md` + `test_reports/f21/e4/research_report.md` | 本支线启动点 | 已完成（2026-10-05） |
| R E5 调研 | — | general | E5 选型对比表+可行性+探针 | ses_ef589d39fffe3XQCcrC44732ku | `note.md` + `test_reports/f21/e5/research_report.md` | E4 调研完成点 | 已完成（2026-10-05） |
| 口径定稿（CP2） | — | GN-004 | V 节点独立审查结论 + 人类裁决记录 | ses_ef57e55abffe9aaDYJdI4Ryh05 | `note.md` | R 完成点 | 已完成（2026-10-05，警示放行无 [SOFT_BLOCK]） |
| E1 实施 | P1 | general | 渲染+开关实现 + 先红后绿证据 | ses_ef5593f7cffewjsqndLbjnpcgf | `note.md` + `test_reports/f21/e1/impl/` + 模块8 `dist/` SHA256 | CP2 定稿点 | 已完成·通道A（2026-10-05）；K1/K2 待通道B |
| E3 实施 | P1 | general | 终端可读性改造 + fit addon + 选型结论 | ses_ef5591296ffeILSRyFmoDG13gF | `note.md` + `test_reports/f21/e3/impl/` + `dist/` SHA256 | CP2 定稿点 | 已完成·通道A（2026-10-05）；K4 待通道B |
| E2 实施 | P2 | general | 默认面收敛 + 空态治理 + 红绿 | ses_ef5486910ffepwfRUX23wBtIHb | `note.md` + `test_reports/f21/e2/impl/` + `dist/` SHA256 | CP2 定稿点 | 已完成·通道A（2026-10-05）；K3 待通道B |
| E4 实施 | P2 | general | 一键多开入口 + 一致校验 + 口径取代登记 | ses_ef5482e2dffeF3sJ9wjz8No1MR（+ env 消毒修复 ses_ef5204d94ffe3GHvYlHL8uGGuK，previous_id=E4 主，retry_count=1，failure_reason=regular env 消毒缺陷） | `note.md` + `test_reports/f21/e4/impl/` + `.trae/documents/20261005_模块0_E4多开产品内入口.md` | CP2 定稿点 | 已完成·通道A（2026-10-05）；K5 端到端待通道B |
| E5 实施 | P3 | general | 一键自迭代入口 + 一致校验 + 口径取代登记 | ses_ef534b087ffeYRYHCr93StJYbg | `note.md` + `test_reports/f21/e5/impl/` + `.trae/documents/20261005_模块0_E5自迭代藏式入口.md` | E4 实施完成点 | 已完成·通道A（2026-10-05）；K6 端到端待通道B |
| 通道B 复核（K1~K6） | — | general | F16 手法观感/行为复核证据（送显帧+真实输入+红先证+器械自检） | B1=`ses_ef4a1a5b5ffeDf5kCqrpNwH8XS`；K1fix=`ses_ef4583691ffelh9ODojxkRBQyz`；B2 系（B2/B2r/B2f2 续接同会话）=`ses_ef3c5ec71ffeWqGr8zK6OEwhro`；b2fix=`ses_ef39ba294ffem4TVWg0phqUuaO`；dbfix=`ses_ef35b3641ffeyVc2os7lAgjvZV`；apifix=`ses_ef31b8395ffeVpIqJ1nv3KbrIR` | `note.md` + `test_reports/f21/live/{,fix_k1,b2,b2fix,b2retest,dbfix,apifix,b2final2}/` | E1~E5 通道A 完成点 | **已完成（2026-10-06）**：K1~K6 全绿（K5 经三层根因链修复后终局 greens 12/12；真 spawn 共 5 次=K5×4+K6×1，全受控关闭零残留） |
| 收口（CP5） | — | GN-004 | K1~K8 对账 + 交付前审查结论 | ses_ef2eb0eebffee5ItjpiEmrru9X | `note.md` | E1~E5 完成点 | 审查已完成（2026-10-06，**警示放行无 [SOFT_BLOCK]**，观察项 12 条均不阻断，顺手项①~⑥已回填）；人类终审 [V] 待呈 |
| R 批收口·统一通道 B（R1-B/obs⑩） | — | general | 通道 B 活测（R1-B 多终端 + obs⑩ stdout 落屏 + R2 演示素材）+ 红先证 + 器械自检 | ses_eee6a34d8ffeohN3328Rm6MUhz | `note.md` + `test_reports/f21/live/rverifyB/` + `.trae/documents/20261006_模块0_F21收口通道Bsubagent台账.md` | R 批已落地点 | **已完成（2026-10-06 22:52）**：首轮 22:24:15 网络中断→同 task_id 续接；G1~G5 全绿 + I7/I8 齐；**抓出 D1 + D2 登记** |
| D1 修复（channel A） | — | general | 终端帧 session_id 双层回退（红先证/回归/typecheck） | ses_eee4a942fffe53NEa2eK2ANgl0 | 变更档 `20261006_模块0_终端帧sessionID双层回退修复.md` + `test_reports/f21/d1fix/` | rverifyB 证据点 | **已完成（2026-10-06 23:0x）**：RED 4→GREEN 22/22 + 反事实 2 + 回归 25/273 + typecheck 0 |
| R4 seed 真 spawn 活测 | — | general | seed 端到端（导出/落盘/导入/即删/非迁移面/零残留） | ses_eee3ece3fffeGZAAFEt7j47aOG | `test_reports/f21/live/r4seed/` | R4 通道 A 完成点 | **已完成（2026-10-06 23:4x）**：C1~C3/C4a/C5~C7 达成；C4b 当前不可判定 |
| D1 活体复验（新实例） | — | general | 新 spawn 浅隔离实例上验分组 session_id 非空+跨会话隔离 | ses_eee1b08b2ffe8MwS6GFua6iolg | `test_reports/f21/live/d1live/` | d1fix 完成点 | **已完成（2026-10-07 00:1x）**：已闭合绿（3 组非空逐位对上、I8 4/4、零残留、baseline 未扰） |
| R9 sidecar 残项（b）独立核查 | — | general | attach 路径 stale sidecar 修复的独立核查（检测并发流即停手防双写 + 复跑 + 消费兼容 + 时序核验） | ses_ee99459e1ffelbvSI9lR4yElCN | `note.md` 审查记录 + `test_reports/f21/r9/sidecar/`（复跑引用） | — | **已完成（2026-10-07 21:0x）**：零写入停手；独立复跑 37/37、消费兼容 7 项全过；活体回写由并发流 20:59 收口（LIVE_OK）⇒ 项已闭合（并发流本位） |
| R9 craft 直注（三课）→ 撤回 | — | general | 三课直注手册（s0401）→ 检测到并发流 §11.3 候选批次冲突 → 撤回恢复 | ses_ee994470bffe9QzeSpzsMmIjDF | `test_reports/f21/r9/craft_b11/presnap_manual.md`（恢复锚） | — | **已撤回（2026-10-07 21:1x）**：手册恢复原状（185,490B / SHA256 `01088C83…`，§B-增补11 零残留）；craft 归并发流 §11.3 通道（候选报告 19+1 条在盘） |
| R10 M3-A 搜索性能修复（协调面行 40） | [P] | general | ripgrepSearch 取消/预算/并发 + IdeSearchBar 防抖稳定（红先证/回归/typecheck） | ses_ee453f2f4ffeS2GL4k2931Vt8b | 变更档 `.trae/documents/20261008_模块8_搜索性能取消与预算.md` + `test_reports/f21/r10/m3_a_search/` | M3-C 收口点 | **已完成（2026-10-08 晚）**；通道B 由 M3-C 收口（`m3_c/live_search.json` G×7 绿 + 红先证全过） |
| R10 M3-B 时间线下线+diff 重造（协调面行 41） | [P] | general | IdeTraceTimeline 删除 + IdeDiffView 认知重造 + IdeStatusBar 承接（双通道红绿/诊断/复算） | ses_ee453dae7ffeHT3hFtQU7AvmCQ | 变更档 `.trae/documents/20261008_模块8_时间线下线与diff认知重造.md` + `test_reports/f21/r10/m3_b_panel/` | M3-C 收口点 | **已完成（2026-10-08 晚）**；通道B 由 M3-C 收口（`m3_c/live_timeline_diff.json` G×6 绿 + 红先证 7 过） |
| R10 M3-C 三修收口（协调面行 42） | [P] | general | 组合回归 + dist 重建 + dev-300 重启 + 通道B 三案活验 + 锚点回填 + handover | ses_ee43f671dffevoAcyLv6ueR22u | 变更档 `.trae/documents/20261008_模块8_M3三修收口.md` + `test_reports/f21/r10/m3_c/`（live/dist/scripts/handover）+ `OFFSET_REGISTRY.md` | 上游 M3-A/M3-B 落地点 | **已完成（2026-10-08 晚）**：13 绿 + 红先证全过；dist 25 件幂等（`E8598180…`）；dev-300 留活供人类复验（PID 树见 handover） |
| M4-A diff 全屏最大化 | [P] | general | 三态互斥最大化 + 红先证/回归 + 热更冒烟 | `ses_ee3d61cd1ffeyQIKKoH62kd6jt`（+ live `ses_ee3ca6f8affeo6Dgzm6q0a8F50`） | 变更档 `20261008_模块8_diff区全屏最大化.md` + `test_reports/f21/r10/m4_a_diff_max/`（含 live/） | M4-C 收口点 | **已完成（2026-10-08 晚）**：11/11 + 34/262 + tsc 0；dist `9568B33D…`；dev-300 6/6 绿 |
| M4-B 人类终端（Stage 1） | [P] | general | PTY 选型探针 + 设计 + 契约提案（零生产改动） | `ses_ee3d60499ffeXg5O5ViHCu2cI0` | 变更档 `20261008_模块8_人类终端立案与可行性.md` + `test_reports/f21/r10/m4_b_term/` | 授权后 Stage 2 | **Stage 1 已完成**；选型=@homebridge/node-pty-prebuilt-multiarch〔N-API 中立〕；**待人类授权** |
| M4-S 缺快照预判+清单降噪 | [P] | general | diffable 预判（主进程 stat 预算）+ 排序/置灰/自动打开首条 diffable + 红先证 | `ses_ee3b02d91ffe1r124UUxumqdCr` | 变更档 `20261009_模块8_缺快照预判与清单降噪.md`（模块8-20261009-01）+ `test_reports/f21/r10/m4_s/` | M4-C 收口点 | **已完成（2026-10-09 00:4x）**：module8 35/270 + cherry 27/295；契约 MINOR 并入同次提案；通道 B 由 M4-C 收口（`m4_c/live_m4c_s.json` G×4 绿 + 红先证 5/5） |
| M4-B Stage 2 实现（=M4-B2） | [P] | general | +按钮 + PTY 宿主 + IPC + 契约提案 + 红先证（受控回摆） | `ses_ee39ed77affektkxCkNk2p6PTL` | 变更档 `20261009_模块8_人类终端实现.md`（模块8-20261009-02）+ `test_reports/f21/r10/m4_b2/` | Stage 1 完成点 | **已完成（2026-10-09 00:5x）**：module8 37/288 + cherry 28/307 + 双 tc 0；Electron 7b 首验 PASS；通道 B 由 M4-C 收口（`m4_c/live_m4c_b2.json` + `live_m4c_b2b.json`） |
| M4-C 收口 | — | general | 组合回归 + dist + 重启 + 三案+B2b 活验 + 契约联动 + 回填 + handover | `ses_ee38a6476ffeYnHffrtjF5ldeP` | 变更档 `20261009_模块8_M4收口.md`（模块8-20261009-03）+ `test_reports/f21/r10/m4_c/` + OFFSET_REGISTRY.md | 上游落地点 | **已完成（2026-10-09 01:1x）**：组合回归 37/288 + 28/307 + 双 tc 0；dist 26 件 `BECDF8CC…` 幂等；dev-300 重启；三案+B2b 全绿；回填完成；**残余 = 契约落定子项（待 Geass 落盘，阻断项）** |

> **台账纪律**：`actual agent id` 一律填**系统提示的真 UUID**（`Agent ID: <UUID>`）；未启动者保持「待回填」；主线程内联任务注明「主线程（非subagent）」。同阶段重开须保留前驱 ID 作 `previous_id` 并追加 `retry_count` / `failure_reason`（rules-7）。
