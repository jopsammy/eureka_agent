# F16 E5 craft 候选报告——渲染层对抗用例集（五类 · 缺陷注入手法 · I8 红绿对照）

> **性质**：候选草案（rules-8 §5.6 六条纪律起草），**未写入手册**。手册注入由主线程收口时统一走 craft → GN-004 → H4 人类批准 → s0401 流程。
> **目标落点**：手册 `§B-增补5「渲染面活测手法」`（E5 对抗用例集条目）+ `§二 已知陷阱`（两条新增）。
> **日期**：2026-10-05　**证据根**：`test_reports/f16_live/`（E5 批 C 全量产出：`e5_case_*.py` ×5 + `e5_redgreen_*.json` ×5 + `e5_summary.json`）。

---

## 条目 1（§B-增补5 · E5 手法条目）

- **标题**：渲染层对抗用例集——五类缺陷的页内桩注入与「三选一不变量 + I8 五步」判据骨架
- **作用域标签**：`[实现内通用]`（凡本工程 dev 实例渲染面回归验证；CDP 9333 单点串行约束不变；popper-sword-coding 主对端）
- **内容**：
  1. **统一 I8 五步证据结构**（`e5_case_lib.py`，C-2-2 承重四步的 E5 实例化）：① GREEN（正常态/健康入口）→ ② RED 反事实断言（期望 AssertionError，证判据非恒真）→ ③ DEFECT（页内桩注入缺陷态 ⇒ 判据红 + 红归因锚三件套）→ ④ 消融缺陷注入⇒回绿 → ⑤ 摘除探针⇒回红（判据不可判 = 非绿，证探针承重）。红绿对照一律落盘 `e5_redgreen_<类名>.json`。
  2. **吞显示（swallowed）**：不变量 = 「注入后 500ms 窗口内（刷新预算 8.33ms×60，实测 ~32ms ×15 安全系数）element-timing paint 证据存在」。缺陷桩 = `Node.prototype.appendChild` 拦截器对目标 id 前缀**佯装成功但不插入 DOM**（模拟 store 更新/渲染提交被丢弃），run 毕还原。对照设计 = 同窗注入第二 marker（B）不受影响 ⇒ 渲染链存活 ⇒ 红归因于桩而非页面静止（实测桩 dropped=1、B ok、presented=908、时钟桥一致）。
  3. **重复渲染（duplicate）**：不变量 = 「一次更新 ⇒ `[elementtiming=tag]` DOM 命中数==1 且 element-timing paint 条目数==1」。缺陷桩 = 进程内替换 `e3_onscreen_criterion.INJECT_A_JS` 模块常量（运行时替换、不改盘文件）一次创建两个同标识元素（原型 = 主控 §1.3 委派块渲染两次 keptLocal 未去重）。实测 GREEN 1/1 ⇒ DEFECT 2/2。**注意**：E3 捕获内部 cleanup 会先删 marker ⇒ DOM 计数判据必须跳过其 cleanup（替换 `e3.CLEANUP_JS`）、测完自清。
  4. **渲染断裂（fracture）**：不变量 = 「200ms 感知窗聚合（E1 `aggregate()`）的 stall_max_ms < 400ms」。阈值标定 = 实测正常最大帧间隔 103.04ms（`e1_frames_main.json` n=320，p99=21.16）× ~4 安全系数。缺陷桩 = 捕获中段 CDP evaluate 注入 1200ms 主线程同步忙等（实测 600ms 阻塞产 595.24ms 送显间隙，`e3_onscreen_i8green.json` ⇒ 剂量-间隙比 ≈1 ⇒ stall ≥ 800ms = 阈值 2 倍余量）。断裂是**瞬态**——阻塞后恢复送帧 ⇒ 判据须同时断言「阻塞后 coverage>0.5」以区别于整页死亡。
  5. **按钮失效（dead_button）**：不变量 = 「点击到达后 2.5s 窗口内（E2 同标定）必须产生 I7 可观测效果（snap_diff 非空 ∨ 状态位迁移）」。本案缺陷**非注入**而是产品既有缺陷（Sessions.tsx:334-336 同值 no-op）⇒ ③ = 对失效入口跑判据取红（复用 E2 红证：捕获监听证点击到达 + diff 空 + activeSessionId 不变）；①/④ GREEN = 健康入口（委派区条目点击进子视图，readonlyBadge 0→1）作「修复后绿」代理对照；⑤ = 摘除捕获监听 ⇒ 到达不可证 ⇒ 只能「当前不可判定」。**入口选取教训**：消息流委派组折叠头锚点依赖「当前会话消息流内含委派组」，不恒存在；健康入口应选与失效入口同面板的恒在控件。
  6. **空会话（empty_session）**：不变量 = 「#messages 挂载可见 ∧ 可见文本 < 20 字符（空态渲染 null，`AgentSessionMessages.tsx:563-575`）∧ 前会话残留文本缺席 ∧ 输入栏在场」。缺陷桩 = 向 #messages 注入含前会话文本的 `__e5_residual` 残留元素（模拟空会话误渲染残留）。空会话经人类路径创建（「添加会话」AddButton）⇒ 前会话文本即残留参照。
  7. **环境前置门（rAF 依赖型捕获必挂）**：`e5_case_lib.ensure_dev_window_visible()`——按 9333 owner PID 找 dev 窗口（区分生产 Cherry 窗），最小化则 `ShowWindow(SW_RESTORE)`（窗口状态恢复 ≠ 重启进程）。依据 = 本批 fracture 首跑器械假红实录（见条目 2 陷阱⑮）。
- **证据**：`e5_case_{swallowed,duplicate,fracture,dead_button,empty_session}.py`、`e5_redgreen_*.json` ×5（overall 全 True）、`e5_summary.json`（J5=达成 判定矩阵）、关键数字：swallowed GREEN latency 31.98/36.08ms vs DEFECT dropped=1；duplicate GREEN 1/1 vs DEFECT 2/2；fracture GREEN stall_max=0/gap_max 18.7ms vs DEFECT stall≥800ms（1200ms 阻塞）；dead_button GREEN clicks=1+diff 非空+readonlyBadge 0→1 vs DEFECT clicks=1+diff 空+状态不变；empty_session GREEN textLen=0 vs DEFECT textLen≥20+残留在场。
- **日期**：2026-10-05
- **失效条件**：Chromium 使 element-timing 经 `getEntriesByType` 可得（⑤ 消融承重点须重选）；E3 捕获流程内部结构变更（`INJECT_A_JS`/`CLEANUP_JS` 模块常量替换点失效）；产品侧修复落地后对应案 ③ 转绿（即回归生效，非条目失效）。

## 条目 2（§二 已知陷阱追加）

- **标题（陷阱索引用）**：⑮ **dev 窗口最小化 ⇒ rAF 遮挡节流 ~1fps ⇒ 一切帧连续性判据器械性假红**——页面仍报 `visibility=visible`、`hasFocus` 可经 CDP 恢复 True，但 rAF 实测 ~1fps（本批实证：rafCount=6/6s），送显帧间隔 ~1000ms ⇒ fracture 类判据 GREEN 假红。判据特征：rafCount 远低于 刷新率×时长（健康 = 120fps×6s≈720）。**前置门**：按 9333 owner PID 定位 dev 窗口（机器上可能同时有生产 Cherry 窗，须 PID 区分），最小化则 ShowWindow(SW_RESTORE)（窗口状态恢复 ≠ 重启）；恢复后 rAF 实测 120.65fps。`document.visibilityState/hasFocus` **不足信**，须以 rAF 实测速率为准（已固化 `e5_case_lib.ensure_dev_window_visible()`）；⑯ **复用他案捕获脚本做判据测量时，先核对其内部 cleanup 是否先于测量删除证据**——E3 捕获末尾自删 marker 元素，DOM 计数判据若在捕获后另开连接测量 ⇒ 恒得 0 ⇒ 假红（本批 duplicate 案设计期拦截）：处置 = 进程内替换其 `CLEANUP_JS` 常量为 no-op，判据测量完成后自清。
- **作用域标签**：`[实现内通用]`（⑮ 环境前置门原理）/ `[本实例]`（⑮⑯ 具体实测数字与本工程脚本结构）
- **证据**：fracture 首跑器械假红（rafCount=6/6s、stall_max 假红、③ 步「阻塞后恢复送帧」对照 FAIL）与复绿重跑（rafCount 734/729、overall=True）——**教训登记**：首跑假红 JSON 已被同名复绿重跑覆盖，假红关键数字留存于执行会话日志与 diag 输出（**后续对抗案建议红态证据带时间戳落盘，防覆盖**）；窗口对照 = hwnd=11470086 pid=8296 iconic=1（dev）vs hwnd=592016 pid=24988 iconic=0（生产）；rAF 速率实测 `e5_fracture_diag.py` 日志（1.07fps → 120.65fps）；⑯ = `e5_case_duplicate.py` `SKIP_CLEANUP_JS`/`CLEAN_ALL_JS` 处置。
- **日期**：2026-10-05
- **失效条件**：CDP 端口环境变量化改口落地（按 PID 定位窗口的前提变更，须随改）；E3 捕获脚本内聚判据测量钩子（替换 cleanup 的必要消失）。

## §C 晋升登记候选（供主线程评估，不在本批动作范围）

- 「对抗用例的缺陷注入必须**页内运行时桩**（零产品码改动、reload 即消、消融可回绿），判据红绿对照必须**同锚点同窗**（B 对照 marker / 健康入口对照）」——原则层疑似过 k3，建议与 popper-sword-coding 手法 7（变因对照/消融）合并由主线程收口批评估；**本报告不主张直接晋升**，仅登记候选。

---

> **起草人**：F16 批 C E5 执行 subagent　**下一步**：主线程收口时审查并走注入流程。
