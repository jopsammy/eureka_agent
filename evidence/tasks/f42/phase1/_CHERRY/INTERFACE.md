# f42 · cherry ↔ module16 (Phase-1 lead) 接口约定（P1.8/P1.9）

> 写者：f42「cherry 写面」组级 lead。日期：2026-11-26。依据：人类 [V3] 逐文件授权 + 四锚 + 模块16 只读核实。
> 本文件是 cherry 侧对 module16 的**seam 约定**（谁产出什么、消费什么）。未在模块16 实现的部分，标 `需 Phase-1 落地`。

## 1. P1.9 拉起：cherry → module16 CLI（已按真实二进制参数落地）

cherry `EurekaTuiLauncher.spawn()` 以如下参数拉起 `modules/模块16_TUI终端面/target/release/eureka-tui.exe`：

| 参数 | 值 | module16 侧要求 | 现状（只读核实） |
|---|---|---|---|
| `--surface-parent` | `gui:<实例 tag>`（如 `gui:dev-11`） | 出现该令牌 → `SurfaceMode::Spawned`（不可伪造，spec §16.1/J14） | ✅ `src/surface/protocol.rs:282` 解析；`src/decision/mode.rs:44-46` 据此判 spawned |
| `--bridge` | 实例桥 base URL（`resolveBridgeBaseUrl()`） | TUI 连该桥 | ✅ `src/app.rs:267-282` `parse_bridge_url` 认 `--bridge <url>` / `--bridge=<url>` |

> ⚠️ **命名差异（须 Phase-1 知悉）**：任务文本写 `--bridge-url`，但 module16 **实际解析 `--bridge`**。cherry 已按真实二进制发 `--bridge`（发 `--bridge-url` 会被忽略 → 回落默认口）。若 Phase-1 后续要把 flag 规范为 `--bridge-url`，须改 `parse_bridge_url` 并同步本 launcher + 单测。

**cherry 侧保证**：
- `windowsHide: false` + `detached: true` + `stdio: 'ignore'`——子进程获真实控制台窗口（**不用** CREATE_NO_WINDOW/windowsHide:true）。
- env 全族消毒（镜像 `EurekaInstanceLauncher.INSTANCE_STATE_ENV_KEYS` 26 键 + `EUREKA_SURFACE_PARENT/ID/LISTEN_FILE`），仅继承 PATH 等，TUI 经显式参数寻址。
- `app before-quit` **按自身 pid** 精确清理（禁按名杀）；`kill` 仅杀本 launcher 跟踪的 pid。

## 2. P1.9 spawned 语义：**module16 侧需实现/确认**（Phase-1 落地）

| 要求 | 说明 | 归属 |
|---|---|---|
| 恒 spawned | `--surface-parent` 在场即判 spawned（父/argv/管道不可伪造 root） | module16 P1.4（已实现判定） |
| **可见标记** | spawned 实例在 TUI 上**可见标注**（如标题/状态栏「spawned · 无裁决通道」） | **需 Phase-1 落地/确认**（fc8 判据要求可见标记） |
| **裁决键不注册** | spawned 不加载裁决代码路径（编译期 feature 或运行期拒绝），**非仅隐藏 UI** | module16 P1.4（spec §16.1 要求；cherry 侧仅负责传令牌） |
| 关闭人类裁决通道 | spawned 下权限请求不可本地裁决（只能等 root / 升级句柄） | module16 P1.4 |

> cherry 侧**只负责**：把 `--surface-parent` 传对（使实例恒 spawned）、UI 文案显式标注「spawned · 无裁决通道」。**标记渲染与裁决路径摘除的实现在 module16**，cherry 不替其宣称。

## 3. P1.8 深链：module16 产出 → cherry 消费

| 环节 | 约定 |
|---|---|
| TUI 产出深链 | `eurekaagent://reveal?path=<绝对路径>&line=<n?>&lineEnd=<n?>&source=chat_ref`（**复用既有 `eurekaagent` scheme，不新增**） |
| 触发方式 | OS 唤起已运行 GUI（`app.on('open-url')` / argv `eurekaagent://`）→ `ProtocolClient.handleProtocolUrl` 未知 hostname 兜底 `send('protocol-data')` → renderer `protocol.onReceiveData`（**cherry 已接通，无需改 ProtocolClient**） |
| cherry 消费 | `idePanelHost.ts` 订阅 `protocol-data`：`parseRevealProtocolData` → 合法派发模块8 `idePanelStore.requestJump({path,line,lineEnd,source})`；非法/缺 `path` 丢弃计数（不崩） |
| **需 Phase-1 确认** | TUI 产生深链的**具体方式**（终端里可点击/复制？经桥？）——cherry 只消费协议载荷，**产生端归 module16**。若 TUI 走「运行时注入 renderer 而非 OS 唤起」，需 Phase-1 与 cherry 另议（当前约定走 OS 协议链） |

## 4. 未决 / 诚实边界（cherry 侧）

- P1.9 通道走**字面量常量**（`eureka-tui:preview|spawn|kill`），未用 `IpcChannel.ts/.js`（原因：`.js` 为 Vite 运行时权威且不在 7 文件授权内）。若需 enum 形态，须授权 `packages/shared/IpcChannel.js`（变更档 §附 给出精确 diff）。
- 「目标实例选择」：当前 preview 回显**本实例桥**（`resolveBridgeBaseUrl()`）。跨实例选桥（拉 multi-target 列表）未做——workspace 未授权「列实例」IPC；Phase-1 如需多目标，需另立通道。
- P1.8 深链「reveal 命中」的**器械自检（FC7，recipe `f42.p18`）**属通道 B 活测，本批未做（见 `VERDICT.md`）。

---

## 5. module16 product-side commitment + PARAM ALIGNMENT FIX (Phase-1 lead, 2026-11-26 origin model)

> Human ruling 2026-11-26 (origin judgement): `--surface-parent` = machine/command signal -> ALWAYS `spawned` (cannot be overridden by a human token); GUI human click -> `--surface-origin human:gui` -> `root_gui` (CAN decide inside TUI).

### 5.1 module16 implemented (this side)
- SurfaceMode in {root, root_gui, spawned}; order: `--surface-parent` -> spawned; else `--surface-origin human:*` -> root_gui; else stdin console -> root; else spawned.
- spawned: persistent marker `SPAWNED · no decision channel (use root)` + startup banner; NO decision keys (decision_keys_registered==false); NO reply assembly; pending cleared each tick.
- root / root_gui: ordinary question box (title/summary; options [1/a]allow [2/d]deny [r]dismiss) + a/d/r + 1/2 keys; reply via /permission|/question reply.
- surface.state.payload: surface_mode in {root,root_gui,spawned} + origin in {terminal,gui,machine}.
- evidence: _LIVE/evidence/origin_{root,root_gui,parent_human}.*; p1_4/{origin_red.log,origin_green.log,keys_red.log,keys_green.log}.

### 5.2 !!! PARAM ALIGNMENT CORRECTION (cherry must change)
- Section 1's GUI one-click using `--surface-parent gui:<tag>` CONFLICTS with the new human ruling: `--surface-parent` now ALWAYS yields `spawned` (no decision). GUI human click must pass `--surface-origin human:gui` -> `root_gui` (decidable inside TUI).
- Keep `--surface-parent <id>` for MACHINE/command-signal launches (agent/internal commands) -> spawned.
- Do NOT pass both `--surface-parent` + `--surface-origin human:gui` (parent wins -> still spawned).
- If cherry cannot change now, the GUI one-click TUI will have NO decision channel (contrary to human intent); cherry must switch the flag.

### 5.3 Deep-link alignment (Section 3)
- Producer side = module16 (Ctrl-O emits `eurekaagent://reveal?...`; default via OS protocol handler fire-and-forget; `EUREKA_REVEAL_OPEN=0` suppresses). cherry Section 3 consumer chain (protocol-data -> reveal) matches module16 output; no ProtocolClient change needed on module16 side.
