# f29 W0 · 静态载波证据（只读）

> 日期：2026-11-01 · 性质：**静态源码阅读**（grep/Read），**非运行期验证**。
> 边界声明（须遵守 `AGENTS.md §4.10` 同源纪律）：下列「已存在」只证明**代码层面有该路由**；实际语义（是否真正达成「下一轮生效」/「title 不被覆盖」）必须由 WP0 只读核查 + WP6 端到端活测确认。在此之前**不得**对外宣布「f29 不触核」。
> 未启 dev、未请求共享核/桥、未改任何文件。

## 一、E7 热加载（WP6）

| 证据 | 位置 | 内容 |
|---|---|---|
| `E-REL-1` | `opencode/packages/opencode/src/server/routes/instance/httpapi/groups/config.ts:48` | `HttpApiEndpoint.post("reload", root + "/reload", ...)` |
| `E-REL-2` | 同上 `:53` | `identifier: "config.reload"` |
| `E-REL-3` | 同上 `:54` | `summary: "Reload configuration"` |
| `E-REL-4` | `current-note.md`（2026-10-19 段） | F4 已做 `config.ts` reload + `provider/agent` invalidate + `POST /config/reload`；Cherry `OpenCodeKernelManager` shared 分支已改调 reload |

**推论（待验证）**：WP6 不应按绿地重写 → **gap audit 优先**；需回答：① reload 是否覆盖 `AGENTS.md` / skills；② U0 是否已暴露 reload；③ 「下一轮生效」实测是否成立。

## 二、E9 命名（WP8）

| 证据 | 位置 | 内容 |
|---|---|---|
| `E-TTL-1` | `opencode/.../groups/session.ts:52` | `title: Schema.optional(Schema.String)` |
| `E-TTL-2` | 同上 `:260` | `description: "Update properties of an existing session, such as title or other metadata."` |
| `E-TTL-3` | `cherry-studio-v1.9/src/renderer/src/hooks/useTopic.ts:118` | `export const autoRenameTopic = async (assistant, topicId) => {...}` |
| `E-TTL-4` | 同上 `:127` / `:156` | `const enableTopicNaming = getStoreSetting('enableTopicNaming')` / `if (!enableTopicNaming) return` |
| `E-TTL-5` | `modules/模块0_核适配层/*.py`（grep `title` / `update_session`） | **未发现** title 更新直通端点；`title` 仅出现于测试夹具 |

**推论（待验证）**：核侧**可能无需改**（走既有 `session.update`）；缺口在 **U0 直通** + **子/深嵌套覆盖** + **索引回填**。⇒ V2 scope 对 WP8 预期记 `no-touch`，最终以 WP0 为准。

## 三、E1 探测（WP1a）相关现状

| 证据 | 位置 | 内容 |
|---|---|---|
| `E-PRB-1` | `cherry-studio-v1.9/src/renderer/src/components/Eureka/EurekaQuickStartButton.tsx` | 既有 eureka 入口按钮（f26/f30 载波）→ f29 只挂 probe，不重建按钮 |
| `E-PRB-2` | `.eureka/` 目录枚举 | `specs/` `config/` `documents/` 不存在 → probe 需正确报 `pairs.<x>=false` |
| `E-PRB-3` | `.eureka/.anchors/` `.eureka/archive/` `sessions.index.jsonl` | 非六对标物 → probe **不得**把它们算作「已初始化完整」依据 |

## 四、共享面现状（与 f26/f28）

| 面 | 现状 | 对本设计的约束 |
|---|---|---|
| cherry `components/Eureka/` | 已有 `EurekaQuickStartButton` / `EurekaToggle` / `MadokaSwitch` / `MadokaRuntime` / `madokaCore` | f29 只加新文件 + 挂点；不得重写既有 |
| cherry `hooks/useTopic.ts` | 已有自动命名链 | WP8 在此扩充，不与 f26 的 toggle 文件相交 |
| U0 桥 | 无 title/reload 直通（见上） | WP6/WP8 的 U0 写面需与 f28 WP2 / f36 lease 区段所有权或串行 |
| 核 | `config.reload` / `session.update(title)` 已存在 | 单轨：f28 触核段 → f29 触核段 |

## 五、复算命令（可重放，只读）

```powershell
Select-String -Path "D:\eureka_agent\opencode\packages\opencode\src\server\routes\instance\httpapi\groups\config.ts" -Pattern "reload"
Select-String -Path "D:\eureka_agent\opencode\packages\opencode\src\server\routes\instance\httpapi\groups\session.ts" -Pattern "title"
Select-String -Path "D:\eureka_agent\modules\模块0_核适配层\*.py" -Pattern "title|reload"
Get-ChildItem -LiteralPath "D:\eureka_agent\.eureka" -Force
```
