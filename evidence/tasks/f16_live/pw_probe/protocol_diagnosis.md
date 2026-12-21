# F16·playwright 攻坚 — 协议级归因记录（attach 路线）

> 日期：2026-10-05 · 实例：dev 栈 CDP 9333（Chrome/146.0.7680.188 · Electron/41.2.1 · CherryStudio/1.9.13）
> 结论一句话：**卡点 = dev 实例里一个「空 URL 的 page target」——其 renderer 从未被导航/spawn，
> 对它的 `Page.enable` / `Runtime.enable` / `Runtime.runIfWaitingForDebugger` 一律无响应；
> playwright `connectOverCDP` 因 `_waitForAllPagesToBeInitialized()` 等它而恒超时。
> 解法 = connect 前对该空页发一次 `Page.navigate(about:blank)` 唤醒（`pw_prewarm.py`）。**

## 一、失败现场（python playwright 1.55，11:08）

命令（探针 `pw_py_probe.py py155_http 15`，`DEBUG=pw:protocol`）：

```
[11:08:11] connecting http://127.0.0.1:9333 (timeout=15.0s) ...
[11:08:26] FAILED: TimeoutError: BrowserType.connect_over_cdp: Timeout 15000ms exceeded.
Call log:
  - <ws preparing> retrieving websocket url from http://127.0.0.1:9333
  - <ws connecting> ws://127.0.0.1:9333/devtools/browser/b316f36c-...
  - <ws connected> ws://127.0.0.1:9333/devtools/browser/b316f36c-...
```

原始协议日志：`pw_py_py155_http.debug.log`（UTF-16LE，1.4MB；`DEBUG=pw:protocol`，单条截断 ~128B）。
解析器 `parse_pair.py` → `pw_py_py155_http.parse_summary.txt`：

```
SENDs=29  with-response=19
NO-RESPONSE commands:
  id=4  Page.enable                          （session DCC68E802D87DD1F50B83E1711A909C1）
  id=5  Page.getFrameTree
  id=6  Log.enable
  id=7  Page.setLifecycleEventsEnabled
  id=8  Runtime.enable
  id=9  Page.addScriptToEvaluateOnNewDocument
  id=10 Network.enable
  id=12 Emulation.setFocusEmulationEnabled
  id=13 Emulation.setEmulatedMedia
  id=14 Runtime.runIfWaitingForDebugger
```

关键区分（同 session 对照）：
- 同一 session 上的 **浏览器进程域**命令有响应：`id=11 Target.setAutoAttach` → `{"id":11,"result":{},"sessionId":"DCC68E8..."}`；
- **renderer 进程域**命令（Page/Runtime/Log/Network/Emulation）**全部无响应**；
- 第二个 target（session 87CA07B5…= 5173 页）的同批命令 **全部有响应**。

⇒ 卡住的不是握手本身，而是**某一个 target 的 renderer 不处理 CDP 命令**。

## 二、target 识别（原始 CDP 探针，11:11）

探针 `pw_cdp_identify2.py`（复刻 playwright 的 `Target.setAutoAttach {autoAttach:true, waitForDebuggerOnStart:true, flatten:true}`）：

| 顺序 | target 类型 | url | 对 `Page.enable` |
|---|---|---|---|
| 1 | page | **（空）** | **TIMEOUT（3s）** |
| 2 | page | `http://127.0.0.1:5173/#/agents` | OK（0ms） |
| 3 | service_worker | `chrome-extension://.../background.bundle.js` | 错误响应（`'Page.enable' wasn't found`，非悬挂） |

对空页的 workaround 试验（逐条实测）：

| 命令 | 结果 |
|---|---|
| `Runtime.runIfWaitingForDebugger` | TIMEOUT |
| `Target.activateTarget` | OK（浏览器进程域） |
| **`Page.navigate {url:"about:blank"}`** | **OK（0.02s）** |
| `Runtime.enable`（navigate 后） | **OK（0.12s）** |
| `Page.enable`（重试） | **OK** |

⇒ **空页 renderer 从未 spawn；一次浏览器侧 `Page.navigate` 使其真正创建并开始处理 CDP 命令。**
（证据 JSON：`pw_cdp_identify2.result.json`）

## 三、机制链（playwright 源码级）

`playwright/driver/package/lib/server/chromium/crBrowser.js` → `CRBrowser.connect`（python 1.55 驱动同构）：

```js
browser._defaultContext = new CRBrowserContext(...);
await Promise.all([
  session.send("Target.setAutoAttach", { autoAttach: true, waitForDebuggerOnStart: true, flatten: true })
         .then(() => session.send("Target.getTargetInfo")),
  browser._defaultContext._initialize()
]);
await browser._waitForAllPagesToBeInitialized();   // ← 卡在这里
```

`_waitForAllPagesToBeInitialized` = `Promise.all(crPages.map(p => p._page.waitForInitializedOrError()))`。
每个 CRPage 初始化必须完成 `Page.enable` / `Runtime.enable` / …（renderer 域命令）；
空页 renderer 不响应 ⇒ 该 Promise 永不 settle ⇒ `connectOverCDP` 超时。

## 四、修复验证（变因对照）

| # | 条件 | 结果 | 证据 |
|---|---|---|---|
| 1 | 空页未唤醒 + python playwright 1.55 | connect TIMEOUT 15s | `pw_py_py155_http.result.json` |
| 2 | 空页未唤醒 + 原始 CDP 对空页 `Page.enable` | TIMEOUT | `pw_cdp_identify2.result.json` |
| 3 | 对空页 `Page.navigate(about:blank)` 后（同一 session） | `Runtime.enable` 0.12s / `Page.enable` OK | 同上 |
| 4 | 唤醒后 + python playwright 1.55 | **connect 0.81s OK**（2 页可见） | `pw_py_py155_warm.result.json` |
| 5 | 唤醒后 + node playwright 1.57 / 1.55 / 1.53 | 全 OK（0.2~1.2s） | `pw_node_node157/155/153.result.json` |
| 6 | 唤醒后 + ws:// 直连端点（python 1.55） | connect 2.19s OK | `pw_py_py155_ws.result.json` |
| 7 | 幂等重跑 `pw_prewarm.py`（无空页） | no-op，exit 0 | `pw_prewarm.result.json` |

> 诚实边界：变因对照的「唤醒前失败 / 唤醒后成功」为同一 dev 会话内的 A/B；空页一经唤醒即保持
> 唤醒态（无法复位），故「prewarm 脚本自动唤醒 → playwright connect」的**全链复验**待下次 dev 重启后
> 由 `pw_prewarm.py` 首次执行时完成（脚本逻辑路径已由 #2/#3 的原始 CDP 逐命令实证）。

## 五、上游 issue 调研（记录 URL 与结论）

| issue | 关联 | 结论 |
|---|---|---|
| https://github.com/microsoft/playwright/issues/41397 | 同类（connectOverCDP 永久悬挂于特定 tab：`page.url()=""`，`title()/evaluate()` 悬挂） | 根因不同（prerender 激活致 targetId≠frameId），但同属「单页初始化失败拖垮全 connect」；上游 closed not_planned ⇒ 本类问题需客户端 workaround |
| https://github.com/h4ckf0r0day/obscura/issues/715 | 「raw WS 正常、playwright 悬挂」的握手内幕 | 印证：问题常在 playwright 内部会话初始化路径（非 CDP 端点本身）；附 flattened session / attachedToTarget 时序要求 |
| https://github.com/microsoft/playwright/issues/34769 | connectOverCDP + Electron 的能力边界 | Electron 连接后仅 1 个 BrowserContext、不可 `newContext()`（与本实例一致：contexts=1） |
| https://github.com/microsoft/playwright/issues/38741 | 官方承认「connectOverCDP auto-attach 全部 page 目标，复杂页面初始化可致 30s 超时」 | 与本案机制同构（初始化等待），但超时对象是「慢」而非「永挂」；本机为确定性悬挂 |

未检索到与本机「空 URL 页 + renderer 未 spawn + Page.enable 无响应」完全一致的已归档 issue——本案属 Electron 辅助窗口/未导航 webContents 的具体形态。
