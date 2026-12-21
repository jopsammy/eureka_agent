# f43 启动 UI 构思 · 叶 D【架构可行性】

> 角色：叶 D（纯构思 / 只读分析；不改任何代码 / 配置 / 进程）。
> 输入：f43 启动演出诉求（覆盖 chatbox 启动到 `chatbox_ready`；预热移到 chatbox 右下角呼吸灯；高级感/排版可控/不重叠/自然）。
> 证据基准：本文所有结论均标注【证据】或【推断】；【证据】可回链 file:line，【推断】需实现前核对。

---

## 一、事实基线（先钉死，后面对照依赖它）

| # | 事实 | 证据 |
|---|------|------|
| F1 | 启动顺序：`.bat` **先** detached 拉起 `startup_ui/run.py`（pythonw，Tk），**后**跑 `start_dev.py`（其中再拉起 electron-vite/Electron） | 【证据】`启动Eureka座签活测.bat`（startup_ui 段 ~L111-115，随后 `start_dev.py --target`） |
| F2 | Electron 主窗 `show:false`，在 `ready-to-show` 才 `show()`（即 renderer 首绘后才可见） | 【证据】`cherry-studio-v1.9/src/main/services/WindowService.ts:69-106`、`:190-198` |
| F3 | `index.html` 已有静态 `#spinner`（logo 全屏层），由 `useAppInit` 挂载后 `remove()` | 【证据】`src/renderer/index.html:15-37`；`src/renderer/src/hooks/useAppInit.ts:56` |
| F4 | 首屏诚实门在 renderer：2 帧 rAF + 壳 + 输入 enabled + 无 longtask + 输入稳定 500ms，发布到 `window.__EUREKA_FIRST_SCREEN__` | 【证据】`src/renderer/src/App.tsx:23-80, 86-182` |
| F5 | 主进程每 250ms `executeJavaScript` 轮询该门；命中 → `recordChatboxReady()` 写 `chatbox_ready` 事件 → 再触发 deferred services + prewarm ensure | 【证据】`src/main/index.ts:526-650`；`EurekaRuntimeManager.ts:715-728` |
| F6 | `hasEnabledInput()` 只判 `offsetParent !== null` + disabled/readOnly，**不判视觉遮挡** | 【证据】`App.tsx:110-124` |
| F7 | renderer 有只读运行时 IPC：`eurekaRuntime.ensure/status/events/identity`（status 1s 轮询派生 `data-prewarm`） | 【证据】`preload/index.ts:1401-1416`；`useMadokaMode.ts:67-87,147-174` |
| F8 | 运行时 JSONL：Electron 主进程 writer tag 缺省 `'main'` → `main@<ts>-<pid>.jsonl`；start_dev writer → `dev-default@...jsonl`；Tk 优先 tail `main@*` | 【证据】`EurekaRuntimeManager.ts:639,1414-1417`；`start_dev.py:6411`；`startup_ui/paths.py:102-154`；磁盘实测 `instances/dev-default/runtime/main@*` 与 `dev-default@*` 并存 |
| F9 | Tk 当前在 `READY_CLOSING` 自动关闭；`READY_CLOSING` 包含 **prewarm_done / ready / chatbox_ready+run terminal ok+prewarm idle** | 【证据】`startup_ui/app.py:377-391,600-609`；`runtime_engine.py:362-371,463-471` |
| F10 | startup_ui 15 个测试文件全为 Python（engine/runtime 投影/lifecycle/headless）；**无任何测试 import `render_tk`** | 【证据】对 `startup_ui/tests/*.py` grep `render_tk|TkRenderer|tkinter` 零命中 |
| F11 | `App.tsx` **不在** cherry 受控写面清单；`MadokaSwitch.tsx`/`useMadokaMode.ts` 在 C 组；`index.html`/`electron.vite.config.ts` 属 F 组历史登记 / A 组 token 文件 | 【证据】`.trae/specs/s5-finalization/cherry-write-surface.md`（A/C/F 组） |
| F12 | 典型慢段在窗口出现**之前**：`start_dev.py` 前置（磁盘门/端口）+ electron-vite/vite 启动；窗口出现后才进入首屏门与 prewarm | 【证据】F1/F2/F5 组合；具体时长需实测（【推断】） |

> 结论先行：**"到 chatbox_ready"这段时间的主角是"Electron 窗口出现前"的加载段，renderer 在窗口 `ready-to-show` 前物理不存在。** 这是方案取舍的承重点。

---

## 二、两方案（+第三形态）逐项对照

> 术语：**A = 继续 Tk splash**；**B = renderer 内 splash overlay**；**C = Electron 独立 splash 窗（"壳+renderer 内容"的可落地形态）**。
> 注：题面"Tk 只做窗口壳、内容 renderer"在技术上**不成立**——Tk 无 Chromium，无法承载 renderer 内容；能落地的近似只有 C（Electron 独立 splash BrowserWindow）或「Tk 覆盖 Electron 前段 + renderer overlay 接管」的混合（C1）。

| 维度 | A. Tk splash（增强） | B. renderer 内 overlay | C. Electron 独立 splash 窗 |
|---|---|---|---|
| **写面（文件/目录）** | `modules/模块0_核适配层/startup_ui/**`（自建 §4.1，可写）；预 warm 呼吸灯另算 renderer | 新增 `R/components/Eureka/*` + 改 `App.tsx`（+可能 `index.html`）；全属 cherry 受控面，**需授权** | `WindowService.ts` / `main/index.ts` + 新 `splash.html` + `electron.vite.config.ts`（**A 组 token，叶不可写**）+ 可能新内部 IPC；**需授权** |
| **是否触碰 cherry 受控面** | 否（splash 部分） | 是 | 是 |
| **是否触碰 opencode 本体 / public 契约** | 否 | 否（不改 IPC/public；复用现有 status/events） | 否（内部字面量 IPC，非 public schema） |
| **时序：谁先出现** | Tk 子进程先于 Electron 窗口（F1）；覆盖 **进程启动→窗口出现前** 整段 | Electron 窗口 `ready-to-show` 后才出现；**覆盖不到窗口前空窗** | Electron 进程 `whenReady` 即建 splash 窗；覆盖 **electron-vite/vite→主窗**，但**覆盖不到 Python `start_dev` 前置**（除非与 Tk 混合） |
| **chatbox_ready 前能否渲染** | 能（独立进程 + tail `main@`，早于 chatbox_ready） | **窗口前不能**；窗口后到 chatbox_ready 仅 ~0.5-1.5s 级（首屏门 settle 500ms）【推断，需实测】 | 能（Electron 进程内），但起点晚于 Tk |
| **冷启动空窗/闪屏风险** | 无空窗；风险=双窗口短暂重叠（Tk always-on-top 盖在刚出现的 Electron 窗上），属"窗口叠加"非桌面空窗 | 有**窗口前空窗**（只有桌面/无 Tk）；窗口后无二次闪 | 大幅缩小空窗；风险=主窗 `ready-to-show` 时 splash 与主窗切换闪烁 |
| **打包/分发** | **依赖 Python 运行时**（pythonw）；打包需带 Python 或放弃 Tk | 随 Electron 打包，无 Python 依赖 | 随 Electron 打包，无 Python 依赖（但 Python `start_dev` 前置段无覆盖） |
| **首屏探针影响** | **零**（独立进程不碰 renderer DOM；chatbox_ready 语义不变） | **有语义风险**：overlay 遮挡内容时 `hasEnabledInput` 仍判 true（F6）→ 可能"名义 chatbox_ready、视觉被遮"；且 overlay 自身若重会制造 longtask 延迟门 | 零污染主 renderer 首屏门（splash 是另一窗口）；但需主进程额外协调，不改 gate 代码 |
| **对现有 130 测试的影响** | projection/engine/headless 全复用；仅编码"在 prewarm_done 关闭"的 closeout/lifecycle 子集需随"改在 chatbox_ready 交接"调整（约 `test_runtime_closeout.py`/`test_app_lifecycle.py`，**证据 F9**）。Tk 渲染无测试、不存在"作废" | 130 全不动（投影不变）；新增 renderer-browser 组件测试负担（§4.8） | 同 B（投影不变；新增 splash 窗测试 + 主进程测试） |
| **「高级感/排版可控/不重叠」能力** | Canvas 手绘：可控但天花板较低（字体/动效/DPI/响应式都要手写；现有 `clip/wrap` 手工排版） | **最高**（CSS/typography/动画/响应式；"不重叠"=布局层可精确控制） | **高**（HTML/CSS，等同 B 的表达力，且能覆盖窗口前段） |
| **风险与回退** | **最低**；回退=保持现状 Tk | 高：cherry 热区 + 首屏语义 + 空窗 | 中高：主进程窗口生命周期 + build 配置 + 双窗切换 + 授权面最大 |
| **结论** | **机制最准确、改动最小、风险最低** | 机制不占优（覆盖不到窗口前）+ 有诚实话术风险 | 表达力最好，但写面/授权/切换风险最高，且仍漏 Python 前置段 |

### 2.1 关键机制判定（为什么 B 被 dominated）

- "到 chatbox_ready"的时间主要花在 **Electron 窗口出现之前**（F1/F2/F12）。B 的 overlay 活在 renderer 里，窗口 `ready-to-show`（F2）前 overlay 不存在 ⇒ **B 无法覆盖用户真正在等的那段**；它只能覆盖窗口出现后的短尾（首屏门 settle 期）。
- B 覆盖内容时，首屏门只看 `offsetParent`（F6），不判遮挡 ⇒ 会**继续发出 `chatbox_ready`**，但用户看到的仍是 splash ⇒ `chatbox_ready` 从"诚实可交互"退化为"名义可交互"。这不是测试能自动抓的，是语义诚实问题。
- 因此 B 不是"更简洁的 A"，而是"表达力更强但机制错位 + 诚实风险"的方案。

---

## 三、推荐方案与回退

### 3.1 推荐：**A+ 拆分交接**

> **A+ = Tk 启动演出负责 [进程启动 → `chatbox_ready`]；"预热"从 splash 剥离，改由 renderer 在 chatbox 右下角呼吸灯显示 [`chatbox_ready` → prewarm done/ready]。**

理由（按「机制准确 + 精简 + 风险低」排序）：

1. **机制准确**：Tk 是独立进程，天然覆盖 Electron 窗口前的加载段（B 做不到）；且不碰 renderer DOM，首屏门/`chatbox_ready` 语义零污染（A 相对 B/C 的唯一硬优势）。
2. **精简**：splash 侧只改 `startup_ui/**`（自建可写）；projection/engine/headless 测试全复用；呼吸灯复用现有 `eurekaRuntime.status`（F7），**无需新 IPC/新契约**。
3. **风险低**：不引入双 splash 握手、不改窗口可见性；回退即"当前 Tk + 呼吸灯"。
4. **与人类诉求天然对齐**：人类把诉求切成两段——"演出覆盖到 chatbox_ready" + "预热放 chatbox 右下角"。分界点正是 `chatbox_ready`，也正是 renderer 变"诚实可用"的时点。

> 唯一让步：Tk 的"高级感"天花板低于 CSS。若人类判定"高级感不可妥协"，见 3.2。

### 3.2 若"高级感"不可妥协：升级为 **C（Electron 独立 splash 窗）**

- 表达力等同 B、且能覆盖 electron→主窗前段；但需要主进程窗口生命周期 + 新 HTML entry + build 配置（A 组 token）+ 授权，风险显著高于 A+，并且**仍漏 Python `start_dev` 前置段**（除非保留 Tk 做极早段 = 混合，写面更大）。
- 立项前需明确：是否接受"极早段（Python 预检）无自绘 splash"。

### 3.3 回退路径（最小可用形态）

**保持当前 Tk splash 原样（不升级视觉），只新增 renderer 右下角呼吸灯。** 这是满足"预热移到呼吸灯"的最小改动；启动演出维持现状，后续再迭代。

---

## 四、关键边界 / 未决问题

| # | 边界/问题 | 结论 | 证据/备注 |
|---|---|---|---|
| B1 | splash 与 chatbox 窗口谁先可见 | **Tk 先可见**；Electron 主窗在 `ready-to-show` 才可见 | 【证据】F1/F2 |
| B2 | splash 关闭 ↔ 呼吸灯接管的握手 | 建议 **splash 在 `chatbox_ready` 关闭（+~300-900ms 收尾动画）**；呼吸灯在 `chatbox_ready` 后由 `status` 轮询自然进入 `prewarming` | 【证据】F5 先 `recordChatboxReady` 再 ensure prewarm；F7 呼吸灯已有轮询 |
| B3 | 是否需要新 IPC（只读） | **A+ 不需要**（Tk 读 JSONL；呼吸灯复用 `eurekaRuntime.status/events`）。C 需要 main↔splash 的内部字面量 IPC（非 public 契约） | 【证据】F7/F8 |
| B4 | 是否可复用现有 status/events 而不新增契约 | **可以**（`RuntimeHandle.state` 已含 idle/prewarming/prewarmed/engaging/ready/degraded/blocked/failed；events 环形含 seq） | 【证据】`EurekaRuntimeManager.ts:69-91,746-751` |
| B5 | 交接点从 `prewarm_done` 前移到 `chatbox_ready` 的连带 | Tk 的 `_is_terminal`/`READY_CLOSING`/closeout 测试需改；splash 不再展示 prewarm 步骤、不再持有 prewarm 失败操作（转呼吸灯 degraded/blocked） | 【证据】F9；【推断】需改测试子集 |
| B6 | `#spinner` 静态层能否复用做 B 的首绘 | 技术上可作窗口后首绘层，但它只覆盖"窗口已出现"之后，且会被 `useAppInit` 早删；不解决窗口前空窗 | 【证据】F3；移除时机【推断】 |
| B7 | renderer 内 breathing light 能否挂在已授权文件避免动 `App.tsx` | `MadokaSwitch.tsx`（C 组）可承载 fixed 右下角元素，但其挂载页范围/是否常驻全路由 **需实现前核对**；否则需新增组件 + `App.tsx` → 新授权 | 【证据】F11；挂载范围【推断】 |
| B8 | 打包态 Python 依赖现状 | Tk 依赖 pythonw；打包分发是否随包 Python **需实现前核对** | 【推断】 |

---

## 五、实施边界声明（本构想不改任何代码；以下为"若采纳后预计触碰"的文件级写面）

> 重申：本文件为构思，**未修改任何代码/配置/进程**。下表仅登记预计写面与授权属性。

### 5.1 A+ 路径（推荐）

| 预计写面（文件级） | 归属 | 是否需人类授权 | 备注 |
|---|---|---|---|
| `modules/模块0_核适配层/startup_ui/render_tk.py` | 自建 §4.1 | 否（走 rules-6 变更档） | 视觉升级 / "演出" |
| `modules/模块0_核适配层/startup_ui/app.py` | 自建 §4.1 | 否 | 关闭条件由 `READY_CLOSING(prewarm_done)` 改为 `chatbox_ready` 交接 |
| `modules/模块0_核适配层/startup_ui/tests/test_runtime_closeout.py`、`test_app_lifecycle.py` | 自建 §4.1 | 否 | 随交接点调整（非"作废"，仅改断言） |
| `R/components/Eureka/<呼吸灯新组件>.tsx`（新增） | **cherry 受控面（未列名）** | **是** | 右下角呼吸灯 |
| `R/renderer/src/App.tsx`（挂载呼吸灯） | **cherry 受控面（未列名）** | **是** | 若改挂 `MadokaSwitch.tsx`（C 组）则可能免此项，但布局受限，需核对 |
| `R/i18n/locales/{zh-cn,en-us,zh-tw}.json`（若需文案） | C 组（已列，仅 `eureka.*`） | 否（限 key 追加） | 不得删改他支线 key |

### 5.2 C 路径（若采纳，额外写面）

| 预计写面 | 归属 | 是否需授权 |
|---|---|---|
| `cherry-studio-v1.9/src/main/services/WindowService.ts` / `src/main/index.ts` | cherry 主进程 | **是** |
| `src/renderer/splash.html`（新）+ `electron.vite.config.ts` | cherry renderer / **A 组 token** | **是（A 组 token 非叶可写）** |
| 新内部 IPC（main↔splash，字面量，非 public） | 内部 | **是** |

**明确不触碰**：`public/**`（契约保护）、`opencode/**`（基线零改动）、`packages/shared/IpcChannel.js`（不在授权）。

---

## 六、待人类裁决点（选择题式，≤3）

> 【证据】= 有 file:line 支撑；【推断】= 需实现前核对/产品取舍。

- **D1｜启动演出载体**
  - (a) **A+：Tk 演出（到 chatbox_ready）+ 呼吸灯**（推荐：机制最准/风险最低）【证据 F1/F2/F9】
  - (b) C：Electron 独立 splash 窗（表达力最好，但写面/授权/切换风险最高，仍漏 Python 前置段）【证据 F11；时长推断】
  - (c) B：renderer 内 overlay（不推荐：覆盖不到窗口前空窗 + `chatbox_ready` 诚实风险）【证据 F6】

- **D2｜交接边界**
  - (a) splash 在 `chatbox_ready` 关闭，预热全部转右下角呼吸灯（推荐，符合本诉求）【证据 F5/F7/F9】
  - (b) 维持 splash 展示到 `prewarm_done` 再关（改动小，但与"预热移呼吸灯"重复）【证据 F9】

- **D3｜呼吸灯授权**
  - (a) 授权新增 `R/components/Eureka/*` + `App.tsx` 挂载（为满足诉求所必需）【证据 F11】
  - (b) 先挂到已授权 `MadokaSwitch.tsx`（免 `App.tsx`，但布局/常驻范围受限，需核对）【推断 B7】
  - (c) 呼吸灯延后到单独授权批次（启动演出先行）

---

## 七、交接（三段）

- **工程过程**：已读 startup_ui（app/runtime_engine/render_tk/paths/run）、cherry 首屏门（App.tsx/useMadokaMode/Router）、主进程窗口与 chatbox_ready 观测（WindowService/main.index/EurekaRuntimeManager/preload）、launch bat、cherry 受控写面清单。
- **交接状态**：本叶（架构可行性）**已产出**；结论=推荐 A+，C 为高级感升级路径，B 不推荐。未实现、未改代码。
- **最终结果 / 未闭合项**：待人类裁决 D1–D3；D1 若选 C/B 需新授权面与实现前核对项（B6/B7/B8）。回退 = 当前 Tk + 呼吸灯最小形态。
