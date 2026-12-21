# F16·playwright 攻坚报告（playwright 驱动 dev 实例活测手法）

> 日期：2026-10-05 · 支线：F16（活测手法与观测面重建）专项 · 人类终审明令：「本机 playwright 肯定是可用的。搞通这个活测手法再说。这是核心中的核心。」
> 结论：**attach 路线打通（connectOverCDP 可用）；A/B/C 验收全过（A=绿 / B=绿 / C2=复现成功 / C3=A绿B绿 / C4=绿）**。
> 归因档：[protocol_diagnosis.md](protocol_diagnosis.md)；聚合结果：[../e2_pw_results.json](../e2_pw_results.json)；I7 证据：[../e2_pw_i7/](../e2_pw_i7/)。

---

## 一、可复现配方（核心交付）

### 1.1 一句话配方

```
① python test_reports/f16_live/pw_probe/pw_prewarm.py     # 唤醒空 URL page target（幂等；每次 dev 重启后首跑需执行）
② python test_reports/f16_live/e2_pw_smoke.py             # 或任一 e2_pw_replay_*.py（内部已含 ①）
```

脚本内部即：`prewarm() → playwright.async_api.connect_over_cdp("http://127.0.0.1:9333", timeout=15000)`。

### 1.2 环境与版本

| 项 | 值 | 说明 |
|---|---|---|
| dev 实例 | CherryStudio/1.9.13 dev（Chrome/146.0.7680.188 · Electron/41.2.1） | CDP 9333（dev-only 硬编码） |
| python playwright | **1.55.0**（全局，本报告主选） | `connect_over_cdp` 唤醒后 0.81s 连上 |
| node playwright | 1.57.0 / 1.55.0 / 1.53.0（本机 npx 缓存三份） | 唤醒后全部可连（0.2~1.2s）；版本矩阵结果在 `pw_node_node1*.result.json` |
| 端点格式 | `http://127.0.0.1:9333` 或 `ws://127.0.0.1:9333/devtools/browser/<id>` | 两者均可（`pw_py_py155_ws.result.json`） |
| 连接参数 | `timeout` 建议 ≥15s；无其他必需参数 | 连接后 `browser.contexts` 恒为 1（Electron 限制，不可 `newContext()`） |
| 环境变量 | 无需；`DEBUG=pw:protocol,pw:browser*` 仅用于诊断 | 调试日志单条截断 ~128B（诊断时注意） |
| node 直调约束 | node.exe 须经 python subprocess 调用（本机安全层） | 已封装 `run_node_probe.py` 先例 |

### 1.3 关键前置：空页唤醒（`pw_prewarm.py`）

dev 实例的 CDP 端点含一个**空 URL 的 page target**（用户不可见的辅助窗口；`/json/list` 可见 `page | (空 url)`）。
其 renderer **从未被导航/spawn**：对它的 `Page.enable` / `Runtime.enable` / `Log.enable` / `Network.enable` /
`Runtime.runIfWaitingForDebugger` 一律**无响应悬挂**（3s TIMEOUT 实测），只有浏览器进程域命令（`Target.*`）能响应。
playwright `connectOverCDP` 会 auto-attach 全部 target 并等**所有页初始化完成**
（`CRBrowser._waitForAllPagesToBeInitialized()`）⇒ 该页初始化永不完成 ⇒ **connect 恒超时**。

**修复动作**：对该空页发一次 `Page.navigate({url:"about:blank"})`（浏览器侧命令，0.02s 返回）⇒ renderer 真正 spawn
⇒ `Runtime.enable` 0.12s 响应、`Page.enable` 立即响应 ⇒ playwright connect 成功。
`pw_prewarm.py` 幂等实现（空页已唤醒/不存在时 no-op exit 0；不触碰 5173 页与扩展 SW；不启停任何进程）。

---

## 二、验收结果（A/B/C 三值）

### A. 真实输入驱动（`e2_pw_smoke.py`）→ **绿**

- 真实点击「会话」tab：`locator.click()` → trusted mousedown+click；点击后 DOM 快照 diff 非空（I7；before/after 快照落盘）。
- **可信输入对照证据**：同事件类型下 playwright 真实输入 `event.isTrusted=true`；JS `dispatchEvent` 三连 `isTrusted=false`（对照档在案）。
- **真实键入**：`page.keyboard.type` → 42 keydown + 42 input 事件**全部 trusted**，textarea value 完整（len=42），
  `page.keyboard.press('Enter')` 后清空 ⇒ 核侧 needle 持久化命中（deepseek 注入链路通）。
  > 相对既有轨的意义：SB4b 记录的「React 19 受控输入不被原生 setter/CDP insertText 驱动」失效面，
  > 在 playwright 真实逐键键入下**不成立**——真实键盘事件可完整驱动受控输入（人类输入语义最强证明）。

### B. 端到端一条链路：委派区点击 → 子视图（`e2_pw_replay_delegation_click.py`）→ **绿**

真实点击 `[data-delegation-role]`（trusted）→ 只读视图徽章 0→1 + 子视图返回按钮 0→1 + inputbar 2→1 + diff 非空。

### C. 四条路径 + deepseek 注入 → **全部达成**

| 路径 | 脚本 | 结果 | 与原轨道对照 |
|---|---|---|---|
| C2 子视图进入·返回 + 死按钮 | `e2_pw_replay_subview_enter_return.py` | A=死按钮红证（hit_ok+trusted click+状态原地）；B=绿（返回恢复+diff 非空）⇒ 复现成功 | 与原 E2 完全一致 |
| C3 委派组/块展开折叠 | `e2_pw_replay_expand_collapse.py` | A=绿（0→1→0，blocks 0→5）；B=绿（0→1→0） | 一致；新增「真实滚轮加载历史」前置（消息流虚拟化） |
| C4 终止（暂停） | `e2_pw_replay_stop_button.py` | 绿（真实键入长任务→核侧落地→真实点击暂停→UI 停+核侧定格） | 一致 |
| deepseek 注入 | 内嵌于 smoke/C4 | 绿（needle 核侧 hits=1，msg_count 递增） | 一致 |

### 失败侧 / 备选路线说明

- **attach 路线已成功**，故 Electron `_electron.launch` 路线未启用（按任务「若 attach 全败则为主路」条款不需要）。
  可行性侦察（只读）：`cherry-studio-v1.9/node_modules/electron/dist/electron.exe`、`out/main/index.js`、`out/renderer/index.html` 均在，
  package.json `main=./out/main/index.js`（`electron-vite preview` 可起独立实例）——留作 attach 未来失效时的备选，未执行。
- 失败侧完整归因（协议日志逐命令 + 版本矩阵 + issue 调研）→ [protocol_diagnosis.md](protocol_diagnosis.md)。

---

## 三、归因链（摘要，全文见 protocol_diagnosis.md）

```
现象：python playwright 1.55 connect_over_cdp 15s 超时（<ws connected> 为最后阶段）
  → DEBUG=pw:protocol 解析（parse_pair.py）：29 条命令 / 10 条无响应
  → 无响应命令 = Page/Runtime/Log/Network/Emulation（renderer 域），同一 session 的 Target.setAutoAttach（浏览器域）有响应
  → 原始 CDP 探针（pw_cdp_identify2.py）：卡住 session = 空 URL page target；5173 页与扩展 SW 正常
  → workaround 试验：Runtime.runIfWaitingForDebugger 也 TIMEOUT；Page.navigate(about:blank) OK ⇒ Runtime.enable/Page.enable 转 OK
  → 机制链（playwright 源码 crBrowser.js）：CRBrowser.connect → _waitForAllPagesToBeInitialized 等所有 CRPage 初始化
  → 结论：空页 renderer 未 spawn ⇒ CRPage 初始化永不完成 ⇒ connect 超时
  → 修复：pw_prewarm.py（navigate 唤醒）→ connect 0.81s OK（python/node 各版本同验）
```

上游 issue 调研（4 条，URL 与结论见 protocol_diagnosis.md §五）：playwright#41397（同类「单页悬挂拖垮 connect」，
closed not_planned）、obscura#715（raw WS 正常/playwright 悬挂的握手内幕）、playwright#34769（Electron 连接能力边界）、
playwright#38741（官方承认 auto-attach 全页初始化可致超时）。未检索到与本机形态完全一致的已归档 issue。

---

## 四、遗留边界（诚实登记）

1. **prewarm 全链复验待 dev 重启**：空页一经唤醒不可复位，故「prewarm 自动唤醒 → connect」的全链证据
   待下次 dev 重启后 `pw_prewarm.py` 首跑时补录（脚本逻辑路径已由原始 CDP 逐命令实证 #2/#3）。
   在重启发生前，若 connect 再次超时，请先跑 `pw_prewarm.py` 看 `woken` 数。
2. **Electron 能力边界**（connectOverCDP 固有）：仅 1 个 BrowserContext、不可 `newContext()`；
   部分 Playwright 高级功能（context-level tracing 等）受限（上游 #34769）。
3. **消息流虚拟化**：长会话中 `[data-gov-block]` 等历史锚点需先真实滚轮向上加载（`.messages-container`，
   封装 `scroll_search_gov_group`）；锚点命中 0 时按 C-2-1 先判「不可判定」而非产品红。
4. **器械纪律**：所有结论过 I7（trusted 事件/核侧 needle/diff 非空）；trusted 对照、双击/三连需求差异
   在 playwright 真实输入下不再需要「三连」（真实鼠标事件天然产生 mousedown+mouseup+click）。
5. **共享 dev 状态漂移**：委派组 total 从 3→5（会话消息增长所致）；测试期活动会话切换已恢复原值
   （`pw_restore_active.result.json`）。
6. **调试日志截断**：`DEBUG=pw:protocol` 单条 ~128B 截断；深挖时以原始 CDP 探针为准（避免误读）。

---

## 五、证据索引

| 产物 | 路径 |
|---|---|
| 聚合结果 | `../e2_pw_results.json` |
| I7 快照/截图 | `../e2_pw_i7/*.json`、`../e2_pw_i7/screens/*.png` |
| 实现脚本 | `../e2_pw_smoke.py`、`../e2_pw_replay_{delegation_click,subview_enter_return,expand_collapse,stop_button}.py` |
| 共享库 | `pw_lib.py`（connect/快照/trusted/核侧）、`pw_e2lib.py`（E2 锚点/等待/真实点击辅助） |
| prewarm | `pw_prewarm.py` + `pw_prewarm.result.json` |
| 协议诊断 | `protocol_diagnosis.md`、`pw_py_py155_http.debug.log`、`pw_py_py155_http.parse_summary.txt`、`pw_cdp_identify2.result.json` |
| 版本矩阵 | `pw_py_py155_{http,warm,ws}.result.json`、`pw_node_node{157,155,153}.result.json` |
| 现场还原 | `pw_restore_active.result.json` |
| craft 候选 | `../craft/e2_pw_craft_candidate.md` |
