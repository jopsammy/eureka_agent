# 2026-12-10 已落盘未生效修复清单（Pending Activation Report）

> 只读对账报告。数据来源 = 实际 `os.path.getmtime` / `psutil.Process.create_time()` 读取，**不采信变更档自述**。
> 生成时刻：2026-12-10（本报告由叶节点机械对账产出，未做任何写入越界、未触碰任何进程）。
> 原始数据落点：`test_reports/pending_activation_20261210/_related.json`（变更档 related_files 抽取）、`_stat.json`（每文件 face + mtime + 判定）。

## 0. 判定口径（含一处对委托口径的必要修正）

| 面 | 生效基线 | 判据 |
|---|---|---|
| cherry app electron main（PID 24952） | **out/ 构建时间** `out/main/index.js` = 2026-12-10 04:16:18 | `package.json.main = ./out/main/index.js` ⇒ app 加载的是 **out 产物**，不是 `src/`。src mtime 早于 11:04:48 但晚于 04:16:18 的改动 **仍未生效** |
| cherry renderer / preload | `out/renderer/index.html` = 04:16:28 / `out/preload/index.js` = 04:16:18 | 同上 |
| 核 Prokaryon（PID 30304） | 2026-12-10 11:04:52（实测 create_time 吻合） | .py mtime > 11:04:52 ⇒ 未加载 |
| 桥（PID 27024，含 `模块0_核适配层` 全部 py） | 2026-12-10 11:04:51（实测吻合） | .py mtime > 11:04:51 ⇒ 未加载 |
| HSG 8779（PID 38712 / 35232） | 11:05:37 / 11:05:43（实测吻合） | **代码** mtime > 11:05:37 ⇒ 未加载；`ui/**` 由 serve.py 以 `SimpleHTTPRequestHandler(directory=REPO_ROOT)` **静态直服**，故 `ui/data/*.json`、`ui/src/*.js` 属**每次请求读盘**，改写后**刷新页面即生效、不需重启 HSG** |
| CUI（PID 940） | 11:05:38 | 本批无涉及文件 |

> **修正说明**：委托口径为「文件 mtime vs 该面进程启动」。对 cherry 面该口径会**误判为已生效**（src 早于 11:04:48，但 out 构建于 04:16:18，中间改动不在 bundle 内）。本报告对 cherry 面一律以 **out 构建时间**为基线，并在表 A 注明该差异。

## 表 A · 变更档 → 涉及面 → 是否已生效 → 生效所需动作

图例：✅ 当前实例已加载 ｜ ⚠️ 部分未加载 ｜ ❌ 全部未加载

| # | 变更档（`.trae/documents/20261210_…`） | 涉及面（运行时代码） | 已加载/待生效 | 现状 | 生效所需动作 |
|---|---|---|---|---|---|
| 1 | `模块0_MCP桥接与设置页.md` | 桥 `u0_http_bridge.py`；cherry main `EurekaMcpService.ts`/`ipc.ts`；preload；renderer `EurekaConfigSettings.tsx` + i18n | 7 / 1 | ⚠️ | `ipc.ts`(11:42:57) 不在 out ⇒ **electron-vite build + 重启 app**（桥侧已生效，无需重启桥） |
| 2 | `模块0_question历史回填待答态修复.md` | 桥 `u0_kernel_adapter.py`；main `EurekaAgentService.ts`；renderer `AskUserQuestionCard.tsx` | 0 / 3 | ❌ | **重启桥**（11:41:50）+ **build + 重启 app**（11:40:59 / 11:41:06） |
| 3 | `模块0_u6拉取失败误核销修复.md` | main `ipc.ts`；renderer `useU6AwaitingPull.ts`；renderer store `u6Adjudication.ts` | 1 / 2 | ⚠️ | **build + 重启 app**（11:42:57 / 11:43:10） |
| 4 | `模块0_子代理登记竞态与停住修复.md` | main `SessionService.ts`/`EurekaAgentService.ts`/`subagentTree.ts`/`subagentControl.ts` | 3 / 1 | ⚠️ | **build + 重启 app**（`EurekaAgentService.ts` 11:40:59）。⚠️ 该档自述「不重启共享面」仅表示未改核/桥，**不等于已生效** |
| 5 | `模块0_终态丢失与重渲染事故取证.md` | main `EurekaAgentService.ts`/`SessionService.ts`/`subagentTree.ts`；renderer `AgentChat.tsx`/`subagentState.ts`/`subagentCallbacks.ts` | 5 / 1 | ⚠️ | **build + 重启 app**（`EurekaAgentService.ts` 11:40:59） |
| 6 | `模块13_星轨更新解耦冻结计数.md` | HSG `real_snapshot.py`/`constellation.js`/`HsgEntry.tsx`；数据 `ui/data/real_snapshot.json` | 3 / 1（数据面） | ⚠️ 数据面 | **无需重启 HSG**：`real_snapshot.json`(11:38:07) 经 serve.py 静态直服 ⇒ **刷新页面**（或 `POST /api/refresh` 重生成）。代码侧全部早于 11:05:37 已加载。<br>注：`ui/react/src/components/HsgEntry.tsx`(12-10 02:27:59) 晚于 `ui/dist` 最新(12-08 13:42:26，仅 `.d.ts`)，但 HSG 页面入口 `index.html → constellation.html`（原生 JS），8779 主页面不消费该组件；若他面以 dist 方式消费需**重建模块13 dist**（本批未证） |
| 7 | `模块8_GN004后冻结与订阅计数修复.md` | main `sessionStreamIpc.ts`；renderer `finalReplyReconcile.ts`/`AgentSessionMessages.tsx`/`liveTurnStallMerge.ts`/`sessionSubscriptionLedger.ts` | 5 / 0 | ✅ | **无需动作**（全部 mtime < out 构建时间，已在当前 bundle 内）。自述「不重启运行实例、不构建 out」与实测一致 |
| 8 | `模块i_MCP客户端能力.md` | 核 `mcp_config.py`/`mcp_client.py`/`mcp_hub.py`/`server.py`/`builtin_tools.py`/`http_api.py`/`pool.py`/`contracts/mcp_config.schema.json`；`execution.py` | 8 / 1 | ⚠️ | **重启核**（`execution.py` 11:22:19） |
| 9 | `模块i_压缩对话summarize修复.md` | 核 `http_api.py`/`router.py`/`readmodel/projector.py`；桥 `u0_http_bridge.py`；`execution.py` | 4 / 1 | ⚠️ | **重启核**（`execution.py` 11:22:19） |
| 10 | `模块i_思考档位与方言映射.md` | 核 `provider_dialects.py`/`provider_runner_pool.py`/`model_runner.py`/`http_api.py`/`contracts/provider_contract.json`/`execution.py`；桥 `u0_http_bridge.py`/`u0_provider_catalog.py`；cherry main `prokaryonProviderContract.ts`/`EurekaAgentService.ts` | 15 / 4 | ⚠️ | **重启核**（11:22:19）+ **build + 重启 app**（11:40:59）；另有 **2 个测试文件缺失**（见 §3） |

**frontmatter 完整度**：10/10 档均含 `related_files`，未出现缺失 frontmatter。共 108 条引用、93 个唯一路径；**2 条路径不存在**（见下）。

**`缺失` 路径（如实标注，未编造）**：
- `cherry-studio-v1.9/src/renderer/src/pages/agents/components/__tests__/AgentSessionInputbar.reasoning.test.tsx` —— 文件不存在
- `cherry-studio-v1.9/src/renderer/src/pages/home/Inputbar/tools/components/__tests__/ThinkingButton.reasoning.test.tsx` —— 文件不存在
（两条均属 `模块i_思考档位与方言映射.md` 的测试项；不存在不影响运行面，但该档测试清单与实际落盘不一致，建议由该档 owner 校正。）

## 表 B · mtime 晚于对应基线的运行时代码文件（按面分组，精确到秒）

### B-1 核 Prokaryon（PID 30304，基线 11:04:52）— 需重启核
| mtime | 文件 |
|---|---|
| 2026-12-10 11:22:19 | `modules/模块i_EurekaProkaryon/session/execution.py` |

> 广扫（`模块i_EurekaProkaryon/**/*.py` + `模块0_核适配层/**/*.py`，排除 `__pycache__`/`data`/`test_*`）结果：**共 2 个**未加载，即上表 1 个 + 下表 1 个。

### B-2 桥（PID 27024，基线 11:04:51；承载 `模块0_核适配层`）— 需重启桥
| mtime | 文件 |
|---|---|
| 2026-12-10 11:41:50 | `modules/模块0_核适配层/u0_kernel_adapter.py` |

### B-3 cherry 主进程 out/main（构建 04:16:18）— 需 electron-vite build + 重启 app
| mtime | 文件 |
|---|---|
| 2026-12-10 11:42:57 | `cherry-studio-v1.9/src/main/ipc.ts` |
| 2026-12-10 11:40:59 | `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts` |

### B-4 cherry 渲染层 out/renderer（构建 04:16:28）— 需 build + 重启 app
| mtime | 文件 |
|---|---|
| 2026-12-10 11:43:10 | `cherry-studio-v1.9/src/renderer/src/pages/agents/components/u6/useU6AwaitingPull.ts` |
| 2026-12-10 11:41:06 | `cherry-studio-v1.9/src/renderer/src/pages/home/Messages/Tools/AskUserQuestionCard.tsx` |

### B-5 cherry preload（构建 04:16:18）— 无待生效文件
（本批 related_files 中 preload 文件 `index.ts` mtime 早于构建时间，已生效）

### B-6 HSG 8779 — 无待生效**代码**；仅有数据面更新（不需重启）
| mtime | 文件 | 性质 |
|---|---|---|
| 2026-12-10 11:38:07 | `modules/模块13_Homura-s-gun锚点契约/ui/data/real_snapshot.json` | 数据（静态直服，刷新页面即读新值） |

> HSG 运行时代码广扫（`modules/模块13_*/**/*.{py,js,mjs,html,css}`，排除 tests/node_modules/data）：**0 个**晚于 11:05:37。

### B-7 其他（非本工程运行进程 / CUI）
- `modules/模块16_TUI终端面/src/{app.rs,bridge/client.rs,ui/command.rs,ui/layout.rs}`（01:46–01:50）：Rust CUI 源码，**需 cargo build + 重启 CUI** 才生效；但均为 01:47 前后（早于 CUI 11:05:38），且不在 10 份变更档的运行面内 —— 若 CUI 二进制在 11:05 前未重建则该批 Rust 改动仍未生效，**本报告未取证 CUI 二进制时间，标 待确认**。
- `test_reports/**`、`*.test.*`、`__tests__/**`、`.md`：**不涉及运行进程**（93 路径中 42 条）。

## 表 C · cherry out/ 构建时间 vs src 最新 mtime

| 项 | 值 |
|---|---|
| `out/main/index.js`（app main 入口，`package.json.main`） | **2026-12-10 04:16:18** |
| `out/preload/index.js` | **2026-12-10 04:16:18** |
| `out/renderer/index.html` | **2026-12-10 04:16:28** |
| app 进程启动（PID 24952） | 2026-12-10 11:04:48 |
| `src/{main,renderer,preload}` 中 mtime 晚于对应 out 且属 2026-12-10 的文件数 | **7**（其中**非测试 4 个**、测试 3 个） |

**top 5（按 mtime 降序）**：
1. 2026-12-10 11:43:53 `src/main/__tests__/u6IpcSmoke.probe.test.ts`（测试，不参与运行）
2. 2026-12-10 11:43:10 `src/renderer/src/pages/agents/components/u6/useU6AwaitingPull.ts`（**运行时代码**）
3. 2026-12-10 11:42:57 `src/main/ipc.ts`（**运行时代码**）
4. 2026-12-10 11:42:24 `src/renderer/src/pages/home/Messages/Tools/__tests__/KernelQuestionCard.e5b3.test.tsx`（测试）
5. 2026-12-10 11:42:07 `src/main/services/agents/services/__tests__/EurekaAgentService.questionPendingBackfill.test.ts`（测试）

> 第 6/7 名（未列入 top5）：`AskUserQuestionCard.tsx` 11:41:06、`EurekaAgentService.ts` 11:40:59 —— 两者为运行时代码，同样需 rebuild。
> **结论**：`out/` 构建于 04:16，早于 app 启动 6h48m；04:16 之后的所有 cherry 改动（含本批 4 个运行时文件）均**不在当前 bundle**，**重启 app 而不 rebuild 不会加载任何一项**。

## 4. 结论段

### 4.1 「一次受控重启（核 + 桥 + app）」能一次加载哪些修复

> 前提：**只重启进程、不 rebuild** ⇒ 只能加载 Python 侧（核 / 桥）。app 重启**加载不到任何 cherry 改动**，因为 bundle 未更新。

| 动作 | 可加载的未生效文件 | 覆盖的变更档 |
|---|---|---|
| 重启核（23336） | `modules/模块i_EurekaProkaryon/session/execution.py`（11:22:19） | 8 `模块i_MCP客户端能力`（**全部生效**）、9 `模块i_压缩对话summarize修复`（**全部生效**）、10 `模块i_思考档位与方言映射`（核侧部分） |
| 重启桥（8770） | `modules/模块0_核适配层/u0_kernel_adapter.py`（11:41:50） | 2 `模块0_question历史回填待答态修复`（桥侧部分） |
| 重启 app（24952） | **无**（out 未重建） | — |

⇒ **仅靠一次重启可完全落地的档 = 2 档**（#8、#9）；#10、#2 只落地一半。

### 4.2 必须 rebuild 后才能生效的清单

**cherry（`electron-vite build` → 再重启 app）**，4 个运行时文件：
| 文件 | mtime | 激活的档 |
|---|---|---|
| `src/main/services/agents/services/EurekaAgentService.ts` | 11:40:59 | #2 #4 #5 #10 |
| `src/main/ipc.ts` | 11:42:57 | #1 #3 |
| `src/renderer/src/pages/home/Messages/Tools/AskUserQuestionCard.tsx` | 11:41:06 | #2 |
| `src/renderer/src/pages/agents/components/u6/useU6AwaitingPull.ts` | 11:43:10 | #3 |

**模块13（条件性）**：`ui/react/src/components/HsgEntry.tsx`(02:27:59) 晚于 `ui/dist`(12-08 13:42:26) —— 仅当该组件被以 dist 形式消费时才需重建模块13 dist；HSG 8779 主页面（`constellation.html` 原生 JS）不依赖它，**当前无证据要求重建**。

### 4.3 完全不需要任何动作的档
- #7 `模块8_GN004后冻结与订阅计数修复`：5/5 文件已在 bundle 内（自述「不重启实例、不构建 out」与实测一致 ✅）
- #6 `模块13_星轨更新解耦冻结计数`：代码已加载，数据文件**刷新页面 / `POST /api/refresh`** 即生效

### 4.4 自述口径核对
| 档 | 自述 | 实测 | 判定 |
|---|---|---|---|
| #4 `模块0_子代理登记竞态与停住修复` | 「不改 renderer/kernel/bridge，不重启共享面」 | 仅「不改共享面」成立；`EurekaAgentService.ts` 11:40:59 **不在 out** | ⚠️ **表述易误导**：不重启共享面 ≠ 已生效，实际仍需 build + 重启 app |
| #7 `模块8_GN004后冻结与订阅计数修复` | 「不重启/终止运行实例；不构建 out」 | 5/5 已加载 | ✅ 一致 |
| #10 `模块i_思考档位与方言映射` | 「已 electron-vite build（out/ 2:27 刷新）；需重启 Electron」 | out 入口产物实测 **04:16:18/04:16:28**（晚于其自述的 2:27/2:54）；核 `execution.py` 11:22、cherry `EurekaAgentService.ts` 11:40 均晚于该构建 | ⚠️ 自述的 build **只覆盖了当时（≤2:54）的改动**；之后的改动仍未进 bundle，**当前仍需再次 build** |

### 4.5 未闭合项 / 回退点
1. **CUI（模块16，Rust）二进制构建时间未取证** ⇒ 该批 Rust 改动是否生效标 `当前不可判定`（需读 `模块16_TUI终端面/target/**` 或 exe mtime，本次未做以避免超时）。
2. **#10 的 2 个测试文件缺失**（frontmatter 指向不存在路径），需该档 owner 校正清单。
3. 本报告未读取 `out/main/index.js` 源码内容做「新代码是否在包内」的二次验证，仅用 mtime 判据 + `package.json.main` 指向；如需铁证可 grep bundle 中的新符号（如 `useU6AwaitingPull` 的新分支标识）。
4. 全程零写入越界（仅 `test_reports/pending_activation_20261210/`）、零进程操作、零源码/配置/锚点改动。
