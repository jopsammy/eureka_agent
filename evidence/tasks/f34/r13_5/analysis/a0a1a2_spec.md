# R13.5 P9 · A0-static / A1-frame-only / A2-quiescent 器械规格与证据说明

> 叶 P9（R13.5）。仅测试 harness；**未改产品 / cherry / U0 / public**。共享 4096 / 8770 / 23333 只读未重启。
> 状态：**A0-static = PASS（n=100）**；**A1-frame-only = PASS（n=3）**；**A2-quiescent = PASS（n=3）**。
> 所有阈值/判据均为**预注册**；**不使用事实 200ms**。

---

## 1. A0-static（PASS，n=100）

### 1.1 做法（忠实复用同一树）

| 项 | 实现 |
|---|---|
| 真实组件 | `modules/模块12_集群树可视化/src/view/ClusterTreePanel`（经 `@eureka/cluster-tree` alias；Panel → Iso → Canvas → Cube/Node/Label 全链，含 SVG 轨道） |
| 真实数据面 | `buildClusterTree`（domain）+ `layoutClusterTree`（domain），**非手写 div** |
| 树 | 31 节点：1 root + 6 child + 24 leaf；目标 `g2-1` |
| 唯一变化 | `g2-1`：`running → succeeded`（一次 VM 快照差） |
| 无竞争 | 无核 / 无流式 / 无 observer 竞争；仅 React 更新 + 一个 MutationObserver（测量用） |
| fresh mount | 每样本 `root.unmount()` → 清空容器 → `createRoot` 新根；n=100；1 次不计入的 warmup |
| 环境 | 独立 Vite dev（rolldown-vite 7.3.0，root=`a0_static`）+ headless Chromium（Playwright 1.57，1600×980，DPR=1） |
| 依赖 | `setup_junctions.py` 以 junction 指向 cherry 已锁定的 react 19.2.3 / react-dom / styled-components / vite / playwright；**不联网、不复制包** |

```text
d_commit = t_commit(更新后首个 layout effect) − t_start(root.render 前瞬间)
d_dom    = t_dom_flip(MutationObserver 目标节点 data-cluster-state/terminated) − t_commit
d_paint  = t_paint(更新后第 2 个 rAF) − t_commit
```

- VM/layout 在 `t_start` 之前构建（产品在 render 内构建）⇒ **A0 d_commit 是同树下界**。
- `t_commit` 为父级 layout effect（子级先执行），与产品 `ClusterTreeTrigger` 的 `f02Mark('commit')` 同构。

### 1.2 结果（正式 F40 运行，n=100）

证据：`f40/p9_a0/` + `raw/a0_static/a0_static_20261113_115511.jsonl` + `harness/a0_static/last_run.json`。

| 指标 | p50 | p95 | p99 |
|---|---|---|---|
| d_commit | 16.85 ms | 44.61 ms | 60.20 ms |
| d_dom | 21.00 ms | 58.31 ms | **65.73 ms** |
| d_paint | 58.80 ms | 71.21 ms | 81.36 ms |

- n=100 / n_ok=100 / n_fail=0 / truncated=false。
- 同配置非正式直跑（n=100）d_dom p99 = 68.58 ms（阈值保守取值用）。

### 1.3 差异（相对 F34 live 树）

1. 无宿主层（cherry store / HUD props / 终端 facts / 相机交互）；组件本身相同。
2. 无流式/observer 竞争（A2 覆盖该面）。
3. 固定 1600×980@1x。
4. dev React build（与 cherry dev 一致）；未做 production build（H6 不在本叶）。
5. VM/layout 预构建 ⇒ d_commit 为下界。
6. 树固定 31 节点；大树/压力形态不在本叶。

### 1.4 器械自检 + 红先证

| 检查 | 结果 | 证据 |
|---|---|---|
| DOM 锚点命中 | warmup 31；每样本目标=1 | `anchor_hits_after_warmup=31`；`anchor_hits=1` |
| Profiler 安装 | 是 | `profiler_installed=true` |
| Profiler commit | 500（100×mount+update） | `profilerCommits=500`；每样本 `commit_count=2` |
| 红侧 commit=0 | **AssertionError** | `red_first.checks[0].ok=true` |
| 绿侧实测>0 | 通过（measured=2） | `red_first.checks[1].ok=true` |
| 非恒真 | 0 ≠ measured | `red_first.checks[2].ok=true` |

### 1.5 资源与墙

- 代码级墙：node 115s / Python 118s / 单样本 800ms / 单案 ≤120s；F40 case 120 / whole 120 / step 30 / stall 30。
- RSS：child 峰值 **1026.3MB** + adapter 27.4MB = 1053.8MB；按 **renderer-browser 类重载运行器例外** 使用 `--rss-limit-mb 1536 --approval-ref "R13.5-P9-human-task:..."`；avail min 9314.5MB。
- 默认 1024 限制下曾 `BLOCKED(resource_rss_high)`（证据保留）；**未改产品，仅按既有例外放宽 RSS 上限**。

---

## 2. A1-frame-only / A2-quiescent（PASS，n=3）

### 2.1 关键发现：`onChunk` 被 contextBridge 冻结，改在 preload 世界拦 `ipcRenderer.emit`

- `window.api` 与 `agentSessionStream.onChunk` 均为 contextBridge 深度冻结面：
  `onChunkWritable=false`、`configurable=false`，赋值抛 `TypeError: Cannot assign to read only property`。
  在主世界直接包裹 `onChunk` **不可行**（已留能力证据 `capability()`）。
- 但 **Electron Isolated Context（preload 世界）** 里 `ipcRenderer` 是活 EventEmitter：
  `process.getBuiltinModule('module').createRequire(...)('electron').ipcRenderer` 可取到；
  `emit` 可覆盖、`listenerCount` 可用（实测 `before=0 → after=1`）。
- 因此把过滤器安装在 **preload 世界**，只拦 `agent-session-stream:chunk` 通道的 `emit`：
  - 覆盖**已存在与未来**的所有 `onChunk` 订阅（无需重新订阅 / 无需 reload）；
  - `subscribe` 完全不动；
  - 无产品改动，纯运行期探针补丁。
- 这是对“包裹 onChunk”的**上游等价拦截**（同一通道、同一 chunk 载荷，`arguments[2]`）；差异已记录。

### 2.2 做法

`harness/a1a2_live_arms.js`（单一源，探针注入 + 红先证共用）：

- `classifyChunk`：terminal = `type==='chunk' && chunk.chunk.rawValue.type==='subagent-terminal'`（与主进程 `isTerminalFrameChunk` 同谓词）；其余 `chunk` 为 nonterminal；`complete/error/connection-state/user-message` 为 lifecycle；无法判定 → `unknown`（丢弃 + 计数，probe 判 `BLOCKED`，不猜）。
- **A1 terminal-only**：`emit` 只放行 terminal；其余丢弃并分类计数；`all` 为 no-op（旧行为逐字不变）。
- **A2 after-commit**：`emit` 预提交全放行；在首个 `__f02m.commit[child]`（无 marks 时回落 **DOM flip**）后丢弃后续 chunk，并注入本页 `animation:none/transition:none`（可 `thawCss` 回退）。每个样本前 `reset()`（单回合语义），累计计数保留。
- probe 参数：`--frame-mode all|terminal-only`、`--quiescent off|after-commit`（默认 all/off）。
- 路由：两臂都强制 **terminal 专用通道 OFF**（否则终态帧绕过 chunk 通道，A1 看不到 terminal、A2 无法起 watch）；文本流仍走 chunk。记录 `terminal_channel_forced_off=true`、`expected_route=chunk`。
- 每样本 ≤120s 总墙；A2 reset 后有界累计。

### 2.3 结果（正式 F40 运行，n=3）

**A1-frame-only（terminal-only）**

| 项 | 值 |
|---|---|
| probe 主体 | OK，n_valid=3 |
| 臂判定 | **PASS** |
| 过滤统计 | total=13，passed=3（terminal），dropped=10（nonterminal 7 + lifecycle 3），unknown=0 |
| 证据 | `raw/a1_frame_only/*.jsonl`、`out/p9_a1/timeline.json`、`f40/p9_a1/` |

**A2-quiescent（after-commit）**

| 项 | 值 |
|---|---|
| probe 主体 | OK，n_valid=3 |
| 臂判定 | **PASS** |
| 过滤统计 | 3 回合全部 engage；dropped_total=6；frozen/stylePresent=true；trigger=dom_flip |
| DOM 稳定性 | `dom_stable=false`（engage 后 1s 内目标 DOM 仍变化） |
| D_DOM（逐样本） | 338.2 / 21.8 / 282.7 ms（n=3） |
| 证据 | `raw/a2_quiescent/*.jsonl`、`out/p9_a2/timeline.json`、`f40/p9_a2/` |

**A2 因果信息（重要，交 P10/R14）**：在**停止 post-commit chunk 更新 + 停 CSS 动画**后，D_DOM 仍有 2/3 样本为 282–338ms，且 `dom_stable=false`。⇒ D_DOM 慢簇**不由 post-commit chunk / CSS 动画驱动**，更可能来自非 chunk 的 commit 后路径（observer / 终止记录推送 / 二次 commit / paint / 主线程）。这与 H3/H9 的剩余面一致，而不是 H1。

### 2.4 红先证（器械逻辑，17/17）

`harness/a1a2_redfirst.mjs` 直接 `require` 探针注入的同一 JS 模块：

- A1：terminal-only 下成对 nonterminal 被丢弃、terminal 放行；`all` 下同一输入放行；unknown 被标记。
- A2：`after-commit` 下 pre 放行 / post 丢弃 / sink 冻结；`off` 下同一输入改变 sink；`__f02m.commit` 与 DOM flip 两种触发；CSS freeze 可逆。
- 每条判据两跑（反事实必须 `AssertionError`，正向必须通过），并有非恒真对照。
- 每次 probe 运行写入 `red_first_arms`：本次 A1/A2 均 **17/17**。

---

## 3. 慢阈值标定（预注册）

规则：`慢样本 = D_DOM > p99(底噪) + 30ms`；**不得使用事实 200ms**。

- A0-static（n=100，无竞争地板）：d_dom p99 = **65.73ms**（formal）/ 68.58ms（direct）。
- A2-quiescent（n=3）：p99 ≈ 336ms，但 **n=3 且包含待判定的慢簇本身**，不能作为“底噪”标定（会循环定义）。
- **临时预注册阈值 = max(A0 formal 65.73, A0 direct 68.58) + 30 = 98.58ms（≈98.6ms）**。
- A2 的 p99 分量**待 P10 n≥21** 后再并入（届时若 A2 仍是 300ms 量级，说明“底噪”本身包含慢簇，需要按分位数/分群重新定义，不能直接加 30）。
- 环境/构建/树规模变化须重新标定并留痕。

---

## 4. 回退

- A0：删除/忽略 `harness/a0_static/**`；junction 仅在 `a0_static/node_modules`；Vite/Chromium 自清理。
- A1/A2：默认 `all`/`off` 完全不注入；即使显式开启，也只 patch 运行期 `ipcRenderer.emit`（页面生命周期内），不写产品文件、不重载页面。
- 未写 `public/`、未改 N++ 默认、未重启共享 4096/8770/23333。

---

## 5. 残余

1. A1/A2 n=3（smoke）；正式 n≥21 交 P10。
2. A2 的 D_DOM p99 不能用于阈值底噪（n 小 + 含慢簇）；阈值当前仅 A0 分量 98.6ms。
3. A0 树固定 31 节点、dev build；大树/生产 build 未标定。
4. A0 d_commit 不含 VM 构建（下界）。
5. A1/A2 的 `emit` 拦截点为 preload 世界（等价上游），非字面 `onChunk` 包裹；两者对 chunk 载荷语义一致。
6. A2 的 commit 触发在隔离世界读不到主世界 `__f02m`，使用 **DOM flip** 触发（任务允许 t_commit/DOM flip 二选一）；相对 t_commit 的延迟 < 1 个 observer microtask 量级，可接受但非严格等值。
7. 正式 A0 使用 renderer-browser 类 RSS 例外（1536MB，approval-ref 已记录）；实际 1053.8MB。
8. 未使用/切换 provider 模型；共享核配置未改（v47 模型纪律）。
