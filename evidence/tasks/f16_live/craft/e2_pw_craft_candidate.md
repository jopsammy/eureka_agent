# §B-增补5 草案 · E2 playwright 主轨（F16 攻坚 · 2026-10-05）

> **性质**：craft 候选（只起草，未写入手册；主线程统一注入）。走 spec §11.3 通道：craft 候选报告 → GN-004 → H4 人类批准 → s0401 → 按 rules-8 §5.6 六条追加至 `工艺锚点族/10_机器活测与对账手册.md` **§B-增补5**（渲染面活测手法）+ **§二 已知陷阱**。
> **来源**：F16 支线 playwright 攻坚专项（人类 2026-10-05 终审：「本机 playwright 肯定是可用的。搞通这个活测手法再说。这是核心中的核心。」）。
> **证据根**：`test_reports/f16_live/pw_probe/`（诊断/配方）+ `e2_pw_i7/`（I7 快照）+ `e2_pw_results.json`（聚合）。
> **与既有条目关系（拟同步改写）**：① 本草案 E2-PW-1/E2-PW-6 拟**追加**为 F16-E2-1 的「playwright 主轨脚本族」子条；② E2-PW-3 拟**追加**为 F16-E2-5 的「第三轨（最高保真）」子条（原两轨表述保留）；③ E2-PW-2/E2-PW-4/E2-PW-5 拟追加至 **§二 已知陷阱** 新条目（⑦~⑲ 之后顺延编号）。

---

### E2-PW-1 · playwright attach 路线配方——prewarm + connect_over_cdp（人类输入模拟主轨）

- **作用域标签**：`[实现内通用]`（本工程 dev 实例渲染面活测；CDP 9333 单点约束不变）
- **内容**：
  1. **配方**（两步，幂等）：`python pw_probe/pw_prewarm.py`（空 URL page target 唤醒，见 E2-PW-2）→
     `playwright.chromium.connect_over_cdp("http://127.0.0.1:9333", timeout=15000)`。
  2. **版本矩阵（唤醒后全通）**：python playwright 1.55.0（0.81s）/ node 1.57.0（0.6s）/ node 1.55.0（0.55s）/ node 1.53.0（0.22s）；
     `http://` 与 `ws://…/devtools/browser/<id>` 端点均可。**失败与版本无关**（唤醒前任一版本都受空页阻塞）。
  3. **Electron 能力边界**：连接后 `browser.contexts` 恒为 1、不可 `newContext()`（上游 playwright#34769）；不要对 connected browser 调 `newContext`。
  4. **node 直调约束**：node.exe 经 python subprocess 调（本机安全层）；python 直接可跑（主选 python 轨）。
  5. **安全边界**：`browser.close()` 对 connectOverCDP = 断开 transport，不杀远端浏览器（实测 dev 存活）；进程零启停。
- **证据**：`pw_probe/pw_prewarm.py`、`pw_probe/pw_py_probe.py`；`pw_py_py155_warm.result.json`、`pw_node_node{157,155,153}.result.json`、`pw_py_py155_ws.result.json`；`e2_pw_smoke.py`（内嵌配方全链）。
- **日期**：2026-10-05
- **失效条件**：dev 实例 CDP 端口环境变量化/多实例化（单点约束解除）；Electron/Chromium 升级修复空页行为（E2-PW-2 失效则 prewarm 可省）；playwright 修复「单页初始化失败拖垮 connect」（上游 #41397 类）。

### E2-PW-2 · 陷阱：空 URL page target 使 connect_over_cdp 恒超时——先 prewarm 再 connect

- **作用域标签**：`[实现内通用]`（Electron 系 dev 实例 + playwright connectOverCDP）
- **内容**：dev 实例 CDP 端点含一个**空 URL page target**（用户不可见辅助窗口），其 **renderer 从未被导航/spawn**：
  对该会话的 `Page.enable`/`Runtime.enable`/`Log.enable`/`Network.enable`/`Emulation.*`/`Runtime.runIfWaitingForDebugger`
  **一律无响应悬挂**（3s TIMEOUT 实测），仅浏览器进程域命令（`Target.*`）可响应。playwright `CRBrowser.connect` 的
  `_waitForAllPagesToBeInitialized()` 等**所有** CRPage 初始化 ⇒ 单页永挂 ⇒ **connect 恒超时**（不是慢，是永不返回）。
  **判据**：connect 超时且 DEBUG 协议流显示 renderer 域命令无响应（注意调试日志单条 ~128B 截断）⇒ 原始 CDP 逐 session
  试 `Page.enable` 定位（`pw_cdp_identify2.py` 模式）。**解法**：connect 前对空页发一次 `Page.navigate({url:"about:blank"})`
  （浏览器侧，0.02s 返回）⇒ renderer spawn ⇒ `Runtime.enable` 0.12s 响应 ⇒ connect 成功。封装 = `pw_prewarm.py`（幂等，
  只动空 url 的 page target，不触 5173 页/扩展 SW/进程）。
- **证据**：`pw_probe/protocol_diagnosis.md`（逐命令归因）；`pw_py_py155_http.parse_summary.txt`（10 条无响应命令）；
  `pw_cdp_identify2.result.json`（TIMEOUT→navigate→OK 三步）；`pw_py_py155_http.result.json`（超时）vs `pw_py_py155_warm.result.json`（0.81s 成功）。
- **日期**：2026-10-05
- **失效条件**：Electron 使未导航窗口 renderer 预 spawn / 或 playwright 跳过未初始化页（上游修复）⇒ prewarm 退役；dev 实例不再有空页 target ⇒ 本条转历史案例。

### E2-PW-3 · trusted 输入证据手法（isTrusted 采样对照）——playwright 真实输入 vs JS 派发

- **作用域标签**：`[实现内通用]`（凡验收含「真实输入事件链」语义的活测）
- **内容**：在 document 捕获阶段挂 click/mousedown/keydown/input 监听，记 `{type, isTrusted, target, t}`：
  playwright `locator.click()` / `page.mouse.click` / `page.keyboard.type` 产生的事件 **isTrusted=true**；
  JS `dispatchEvent(new MouseEvent(...))` 产生的事件 **isTrusted=false**——同事件类型直接对照，作为「可信输入」硬证据。
  **实证**：真实点击 trusted mousedown+click；真实键入 42 keydown + 42 input 全 trusted 且驱动 React 受控 textarea
  （value 更新 + Enter 发送 + 核侧 needle 持久化）——SB4b「React 19 受控输入不被原生 setter/CDP insertText 驱动」的失效面
  在**真实逐键键入**下不成立。**推论**：凡验收含「真实 UI 事件链」语义，playwright 轨优先；既有 JS 派发轨降为低成本状态迁移断言用。
  另：真实鼠标事件天然产生 mousedown+mouseup+click ⇒ 手册 §二「部分 React 控件须三连」的 workaround 在 playwright 轨**不需要**。
- **证据**：`e2_pw_i7/e2_pw_smoke.json`（A1 真实点击 trusted / A1c JS 对照 untrusted / A2 键入 42+42 trusted + needle）；`e2_pw_replay_stop_button.json`（92+92 trusted）。
- **日期**：2026-10-05
- **失效条件**：浏览器/playwright 变更 isTrusted 语义（几乎不可能）；或验收不再含真实事件链语义（降为可选）。

### E2-PW-4 · 陷阱：消息流虚拟化/分页致历史锚点不可见——真实滚轮加载前置

- **作用域标签**：`[实现内通用]`（长会话的消息流锚点活测：`[data-gov-block]` 等）
- **内容**：长会话（消息增长后）主消息流**只渲染近端窗口**，历史锚点（如 `[data-gov-block="delegation-group"]`）
  初始命中 0——**不得按 C-2-1 直接判产品红**。处置：对 `.messages-container` 悬停后**真实滚轮向上**（`page.mouse.wheel(0,-500)`，
  有界 ≤30 轮），每轮复查锚点；上滚触发历史加载（实测 scrollHeight 726→1310→2347，第 2 轮命中组）。封装
  `scroll_search_gov_group`（返回 wheels/trail 供复算）。锚点仍未达 ⇒ 「当前不可判定」+ 搜索轨迹登记。
- **证据**：`e2_pw_i7/e2_pw_replay_expand_collapse.json`（search trail + 组展开折叠全绿）；`pw_probe/pw_msgscroll.result.json`（加载轨迹）。
- **日期**：2026-10-05
- **失效条件**：消息流改为全量渲染（虚拟化移除）⇒ 前置退役；容器 class（`.messages-container`）变更 ⇒ 选择器重定。

### E2-PW-5 · 协议级诊断法——DEBUG 截断 + 原始 CDP 逐命令配对（connectOverCDP 疑难通用）

- **作用域标签**：`[实现内通用]`（playwright 连接/握手类疑难归因）
- **内容**：connect 疑难三步法——① `DEBUG=pw:protocol` 抓协议流（**注意：单条日志截断 ~128B，sessionId/长 params 会缺尾**，
  解析需按「SEND id / RECV id 配对」而非全文 JSON）；② 用原始 websockets CDP 探针复刻 playwright 的
  `Target.setAutoAttach{autoAttach,waitForDebuggerOnStart,flatten}` 并逐 session 试命令（3s deadline），定位「哪个 target 卡、卡在哪个域」
  （浏览器域响应 vs renderer 域悬挂是判读分水岭）；③ workaround 单变量试验（activateTarget / navigate / runIfWaitingForDebugger 逐条）。
  **反面教训**：attach 事件在 `setAutoAttach` 响应**之前**到达——只收「响应后事件」的探针会误得 0 attach（首版探针即此坑）。
- **证据**：`pw_probe/parse_pair.py`（配对解析）、`pw_cdp_identify2.py`（逐 session 探针）、`pw_cdp_dump.py`（attach 事件先于响应实证）；`protocol_diagnosis.md`。
- **日期**：2026-10-05
- **失效条件**：playwright 调试日志改全量输出 ⇒ 截断注意项退役；CDP auto-attach 时序变更 ⇒ 第②步判读重定。

### E2-PW-6 · playwright 主轨复现脚本族（J2 资产升级）

- **作用域标签**：`[实现内通用]`（会话/委派域人类路径复现）
- **内容**：playwright 版四路径 + 注入（与既有 JS 轨同锚点、同断言、同证据格式；输入轨换真实输入）：
  `e2_pw_smoke.py`（A：真实点击/键入/Enter + trusted + deepseek 注入）/ `e2_pw_replay_delegation_click.py`（B）/
  `e2_pw_replay_subview_enter_return.py`（C2：死按钮红证 + 工作返回绿）/ `e2_pw_replay_expand_collapse.py`（C3：含 E2-PW-4 滚轮前置）/
  `e2_pw_replay_stop_button.py`（C4：真实键入长任务 + 核侧落地前置 + 真实点击暂停）。共享库 `pw_probe/pw_lib.py`（prewarm/connect/快照/trusted/核侧）+ `pw_probe/pw_e2lib.py`（锚点/等待/真实点击辅助）。
  **对照结论**：五案与既有 CDP/JS 轨**结果一致**（B/C2/C3/C4 全同；A 为能力升级：真实键入首次打通受控输入）。
- **证据**：`e2_pw_results.json`（覆盖矩阵 + 对照表）；`e2_pw_i7/*.json` + `e2_pw_i7/screens/*.png`（I7 + 截图）。
- **日期**：2026-10-05
- **失效条件**：同 F16-E2-1（锚点/组件重构）；死按钮经 F18 修复后对应红证转历史案例。

---

> **草案完**。以上 6 条按 rules-8 §5.6 体例起草（追加为主 / 逐条带元信息〔作用域标签+证据+日期〕 / 标失效条件 / 不承载状态）；E2-PW-2/4/5 拟入 §二 已知陷阱，E2-PW-1/3/6 拟入 §B-增补5；待 GN-004 审查 + 人类批准后由主线程统一注入。
