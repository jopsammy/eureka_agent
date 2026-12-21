# G-6a Task 6a-4 并发干扰族 REPORT（SC，2026-09-12）

> 方法论 = popper-sword-coding（先红后绿 / 红归因锚三件套 / 窗口常量标定纪律 / 竞态结构性制造）。
> 测试落点：`modules/模块9_IDE监视宿主/src/host/__tests__/stress/concurrency.6a4.test.ts`（4 用例 = ①② × 红绿双臂）。
> 本报告数字全部可复算：原始输出 = 同目录 `concurrency_full_run4.log`（full，EXIT=0）/ `concurrency_default_run5.log`（真 default，EXIT=0）；分布 JSON = `watch_roots_red.json` / `watch_roots_green.json` / `gate_eval_red.json` / `gate_eval_green.json`（full 档 writeEvidence 落盘）。

## 一、红绿双臂关键数字

### ① 风暴期间面板开闭（G1 承接：watchRoots IPC 往返 p95<50ms）

| 臂 | 形态 | 静默 p50/p95/p99 (ms) | 风暴 p50/p95/p99 (ms) | 劣化比 | 判定 |
|----|------|----------------------|----------------------|--------|------|
| 红（full run4） | chokidar as-is 同进程（F7 生产红本尊） | 9.57 / 10.04 / 10.04 | 283.95 / **335.2** / 364.5 | **33.39×** | 破 G1 预算 50ms（6.7×）✓红成立 |
| 红（default run5） | 同上 | 8.75 / 10.41 / 10.41 | 274.57 / **348.11** / 366.2 | **33.44×** | 同上 ✓ |
| 绿（full run4） | 模块9 全链（Debouncer+Guard+Emitter 分片，真进程 parcel 子进程） | 0.46 / 0.99 / 1.73 | 0.36 / **0.77** / 4.34 | 0.78× | **p95=0.77ms < 50ms ✓ G1 达成**（余量 65×） |
| 绿（default run5） | 同上 | 0.45 / 0.75 / 1.22 | 0.42 / **0.75** / 0.84 | 1.00× | ✓ |

- 绿臂口径：开 = `watch-roots(panelRoot)`+ack 往返、闭 = `unwatch-roots`+ack 往返 ×50 循环 = 100 次采样；风暴期间管线真实工作（fbStorm=8-10 批合批帧透传）；零 fault-report、子进程无失控。
- 红臂口径：α 同进程形态无 IPC 层——「面板开闭」= `chokidar.watch(panelDir)→'ready'` 回环 ×20 循环（仪器层差异显式登记，两侧测同一构造「面板开闭手感」）。
- 红臂负载实证：eventsDuringStorm=2362-2383（含 **node_modules 事件 600 = 字符串 glob 死参数实证**）、loop p99=32-41ms、`queueActiveAtWindowEnd=true`（窗口闭幕时 chokidar 事件队列仍在排空 = 风暴贯穿全程）。

### ② 风暴期间门控求值（M7 不劣化，与 rc3_gate_20260911 四格表互证）

| 臂 | 形态 | 静默 p50/p95 (ms) | 风暴 p50/p95 (ms) | 劣化比 | 判定 |
|----|------|------------------|------------------|--------|------|
| 红（full run4） | chokidar as-is 与求值同 loop | 28.38 / 35.59 | 119.79 / **167.66** | **4.71×** | M7 劣化实证 ✓红成立 |
| 红（default run5） | 同上 | 29.83 / 32.94 | 105.59 / **135.95** | **4.13×** | ✓ |
| 绿（full run4） | γ 进程隔离（引擎在子进程，主进程仅收合批帧） | 30.85 / 35.41 | 18.31 / **42.39** | 1.20× | ≤ max(3×35.41, 150) ✓ 不劣化 |
| 绿（default run5） | 同上 | 30.64 / 33.35 | 22.57 / **45.25** | 1.36× | ✓ |

- 终态备忘命中子臂（绿）：风暴期 **零新增桥请求**（stormMemoReqsDelta=0）+ p95=0.01-0.02ms ≤ 50ms（M7 桥活绿档）——备忘语义不被噪声破坏。
- **四格表互证**（rc3_gate_20260911 §四，2026-09-11 13:21 实测 vs 本族绿臂静默相位）：
  - 桥活格 first=14ms（串行 Σ 795ms→并发尾延迟）vs 本臂静默非终态 p50=15.4-30.85ms——**同量级成立**（本 harness 为真 HTTP 桥 52 并发，含 TCP 栈开销，略高属预期）；
  - 桥活格 second=0ms（终态备忘命中零查询）vs 本臂静默备忘 p95=0.01-0.03ms、请求数恒定——**一致**；
  - 门控族 6a-6（批次1 gatingBridgeDead）桥死悬挂格 ≤1.5s fail-closed 与本族互不矛盾（不同相位）。
- **红② 升级形态实证（单次观测）**：full 放大首轮（concurrency_full_run3.log）chokidar 10k 平铺重读块 >1s 时，1s race 截断被击穿 → 求值 fail-closed（AssertionError at runGateEvals 原文在案）——α 形态下 RC-3 修复的 1s 截断也兜不住极端噪声，M7 红档的完整链条实证。该形态在 default 档未复现（failClosed=0），按过饱和口径不升级为常驻断言（见 §四偏差登记 D2）。

## 二、标定依据（算式 + 出处，逐条可复算）

| 常量 | 值 | 算式/出处 |
|------|----|----------|
| WATCH_P95_GREEN_MS | 50ms | **G1 设计档溯源**（非拍脑袋）：方案α L170 / 方案δ L173「subscribe = 一次内核调用（亚 ms 级），50ms 含百倍余量与 IPC 往返」；方案γ L203「投递+ack = MessagePort 微秒~毫秒级，50ms 含数量级余量」；增强A §A3.4 G1 行（L155） |
| ACK_TIMEOUT_MS | 5000ms | = 100× G1 绿档 50ms；超时即悬挂 FAIL（失败关闭窗口化） |
| RED_DEGRADE | 2× | fail-visible 下界取实测劣化比的 1/3 以下（实测 26-38×，G-1a C0 loop p99 199.49ms vs 绿档 50ms = 4×）——劣化消失则红臂先红报警，无静默绿 |
| GATE_GREEN_RATIO / ABS | 3× / 150ms | 比率：γ 形态主进程仅收合批帧增量≈0，实测比率 0.5-1.5 ×2 余量取 3；绝对：(桥活底噪 40ms + M3 绿档 50ms) × 1.67 = 150ms（增强A §A2.1 M3 + G-3b 桥活格 first=14ms） |
| GATE_MEMO_P95_MS | 50ms | M7 桥活绿档（增强A §A2.1 M7）；备忘命中零网络查询 ≈0ms，全为调度余量 |
| CHOKIDAR_FLAT_FILES | 3000（固定，不随 F7_STRESS 放大） | 两次实测回填：①无 flat 形态 loop p99 仅 27.6-29.5ms（run3）破不了 G1；②flat=10000 放大形态初始扫描+每事件 10k 重读 → >300s 超时、单窗口仅 293 事件 = **过饱和负收益**（红锚 38× 已饱和，popper 判据落位纪律：最低层钉一次，加量零信息量） |
| RED_STORM_ROUNDS | 3（固定轮数） | 协作停止形态下 chokidar 处理速率（~30 事件/s）≪ 注入速率（~580/s）= 积压正反馈失控（run5 红① 180s 超时实证）；固定 3 轮 ≈ 1740-2900 事件（run4 实测 2900 事件下面板开 p95=382.52ms 且整场 <60s）——负载与窗口时长解耦 |
| GATE_WARMUP | 3 | 首跑实测冷 HTTP 连接把静默 p95 抬到 93-96ms（52 并发首连建连），风暴相位反吃 keep-alive 红利（p95=22ms）——混杂因子，暖机 3 次排除 |
| MIN_ROUND_MS（绿臂 pacing） | 1200ms | 复用 stressUtils 标定：引擎合并窗 ∈(292,840)ms（本族 run1/run2 + G-1a 三点实测），×1.43 余量 |
| NOISE_FILES（绿臂） | default 150 / full 400 | parcel 回调按 tick 合批（实测 150/轮 → 整场 11 批），规模只定单批帧数；与风暴族 SCALE 缩比同构 |

## 三、红归因锚三件套

### 红①（chokidar as-is 风暴期面板开 ready 破 G1 预算）

```yaml
red_attribution_anchor_1:
  defect_stack:
    - "风暴期 ready 延迟分布 p50=283.95/p95=335.2/p99=364.5ms（full run4 [STRESS-EVIDENCE] concurrency-watch-red 原文）vs G1 预算 50ms"
    - "同源生产实证：G-1a C0 挂载 DNF（1800s abort）/ 风暴 loop p99=199.49ms（baseline_table.md M-a/M-e 行）；F7 生产 durationMs 5463/17307"
  log_line:
    - "eventsDuringStorm=2383（full）/2362（default），nmEventsDuringStorm=600（字符串 glob 死参数实证——生产逐字参数不生效，node_modules 事件全量进 JS）"
    - "loopDuringStorm p99=32.06-40.86ms + queueActiveAtWindowEnd=true（窗口闭幕时事件队列仍在排空）"
  state_snapshot:
    - "注入前（同臂静默）：ready p95=10.04ms（5 文件小目录扫描底噪）"
    - "窗口结束：ready p95=335.2ms（33.39×）——同一测量代码、同一 watcher 装配，唯一变量 = 风暴"
  attribution_argument:
    - "本红的触发路径 = chokidar as-is 每事件目录重读+快照 diff（α-D5）在平铺巨目录形态下于单一 loop 排队（RC-1），同臂对照 + 死参数计数 + 队列存续三件套共同排除 harness/机器底噪解释"
```

### 红②（chokidar as-is 噪声传染门控求值 loop，M7 劣化）

```yaml
red_attribution_anchor_2:
  defect_stack:
    - "风暴期求值 p95=167.66ms vs 静默 35.59ms（4.71×，full run4 concurrency-gate-red 原文）"
    - "升级形态（单次观测，full_run3.log）：1s race 截断被 >1s 重读块击穿 → fail-closed（runGateEvals AssertionError 原文）——RC-3 修复的截断在 α 同进程极端噪声下失效"
  log_line:
    - "eventsDuringStorm=2375 + loopDuringStorm p99=34.73ms（与红①同窗口同机制）"
  state_snapshot:
    - "静默相位 15 次求值全部 available=true；风暴相位 failClosed=0（default 档）但延迟分布整体上移 4-5×"
  attribution_argument:
    - "劣化来自求值 Promise 链与 chokidar 事件处理在同一 loop 的排队竞争（v3 §七「no-glob 形态下噪声也不传染主进程」的反面）；γ 绿臂同求值器同桥仅换进程隔离即回落 1.2×——变量唯一"
```

## 四、偏差登记

- **D1（红臂设计变更，已论证）**：tasks 派发建议红臂「parcel 裸引擎直发帧洪泛挤占 IPC 信道」首跑**证伪**——parcel 回调按 tick 合批（150 文件/轮风暴全场仅 11 批 frame-batch），直通形态形不成洪泛，往返劣化比 0.85-1.12 = 无劣化（与 G-1a L77 回填一致）。红锚改取 F7 生产红本尊 chokidar as-is 同进程形态（论证全文见测试文件头注【红臂设计变更论证】）。红绿仪器层差异（红 = in-process ready 回环 / 绿 = 跨进程 IPC 往返）已显式登记——无防护形态本身没有 IPC 层。
- **D2（过饱和发现）**：红臂 chokidar 树 full 放大（flat=10000）→ 初始扫描+每事件 10k 重读使整场 >300s 超时、单窗口仅处理 293 事件 = 加量零信息量。红臂规模固定 default 档（判据落位纪律）。红② fail-closed 升级形态因此仅有单次观测（full_run3），default 档 failClosed=0——登记为观察项，不升级为常驻断言。
- **D3（基建瞬态，Guardrail ⑤ 登记）**：default run3 红②静默相位出现 1 次 fail-closed（当时未捕获 cause，run3/4 又因 F7_STRESS 环境泄漏实为 full 绿档）；已在 runGateEvals 加 failCauses 捕获（断言消息带 cause），后续 run4/run5/full_run4 共 3 轮未复现。判定：本地 HTTP 桥/调度瞬态嫌疑（非产品缺陷），若复现凭 cause 归因。**另登记**：default run3/run4 的 F7_STRESS 环境泄漏（终端有态）已识别，真 default 由 run5（显式 Remove-Item Env:F7_STRESS）承接，JSON 证据不受污染（writeEvidence 仅 full 档写盘，run4 full 为最终证据）。
- **D4（输出捕获基建）**：PowerShell `Tee-Object`/`Out-File`/`*>` 对 launcher.py 输出均截断（452B-880B 残留已清理）；最终采 Python 级 tee（launcher 同层）落盘原始输出，完整日志 = full_run4/default_run5。
- **D5（背景噪声声明）**：30min soak 探针后台在跑。绿①风暴窗 max 单次尖刺 7.38-18.16ms（各轮 ≤1 次，p99 ≤4.34ms 正常）——远低于 50ms 断言线，背景 churn/IDE 负载嫌疑，如实记录未调参；红臂 loop max 38-116ms 与自身负载同量级，无异常尾部。

## 五、当前不可判定项

1. **Electron 真机 MessagePort 形态的 G1 复测**：本族信道 = Node child_process IPC pipe（FIFO 同构，形态映射已登记）；真机 `utilityProcess.fork` 端到端 = G-6a 承接 OV-1（SD 支线）/ G-7b 联合活测窗口闭合，本族不冒充全覆盖。
2. **ack 口径边界**：ack 在 engine.watchRoots 发起订阅后即回（不等 settled）——G1 口径 = IPC 全程往返；订阅挂载耗时 = M1 口径（G-1a 已闭合 C3 15.9ms），两者不混淆，生产「开面板全耗时」= M1+G1 的活测命题（G-7b）。

## 六、闭合状态

- 测试：`4 passed (4)` × 2 档（full run4 EXIT=0 / 真 default run5 EXIT=0）+ typecheck 零错 + GetDiagnostics 零诊断。
- 证据：红/绿各轮原始输出（full_run4.log / default_run5.log / full_run3.log 过饱和存档 / default_run3.log 瞬态存档）+ 分布 JSON×4 + 本报告。
- 生产代码零改动（仅测试文件 + stressUtils writeEvidence 族枚举增量 'concurrency'，不破坏既有调用）。
- 缺陷发现：**零产品缺陷**——绿双臂全部达标（G1 p95=0.77ms / M7 比率 1.2-1.36 / 备忘零查询）；红双臂为既有生产形态（chokidar as-is）的反例实证，非模块9 缺陷。
- 状态：**已闭合**（待主线程 GN-004 审查 + tasks.md 台账/checklist/note 收口）。
