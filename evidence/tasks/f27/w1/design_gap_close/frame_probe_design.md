# f27 · 帧级判据改写设计（P1-5 · 2026-11-02）

> **问题**：`CP_V_DESIGN.md:265-269` / `CPV-S2.timing.sameFrameSwap.maxGapMs=16.7` 要求「同帧替换」，但旧 live 探针 `--interval 0.075`（75ms）从外部轮询，采样粒度 > 判据粒度 → 绿/红不可区分（P1-5）。
> **本设计**：把观测移进**页面内**，用 `requestAnimationFrame` + `MutationObserver` 记录逐帧快照与属性突变，判据改为**帧序 + 帧间隔分布**，不再依赖外部轮询。
> **不接产品代码**：探针是运行期注入的独立脚本（CDP `Runtime.evaluate` / `Page.addScriptToEvaluateOnNewDocument`），不 import 产品模块、不改产品源码。
> **本轮未执行**：本批未起实例；本文件是**可执行设计 + 判据**，运行态三值 = 当前不可判定（§五）。

---

## 一、采样脚本设计（页内，ES2020，无依赖）

> **观测前提（缺一即判「当前不可判定」）**：
> 1. **面板已打开**：ghost / real / 统计 DOM 都在 `[data-cluster-panel-root]` 内；面板关闭时 ghost 不渲染，**不得把「面板未打开」判成 ghost=0 的绿**（D-B5-1 同类）。
> 2. **页面可见**：`document.visibilityState === 'visible'`；后台 rAF 节流 ≈1Hz，样本无效。
> 3. **动效媒体**：记录 `prefers-reduced-motion`；S2-C15 只在 `no-preference` 下按 120ms 淡入判，`reduce` 时按 0ms 规则另判。
> 4. **无注入长任务**：探针本身不得同步阻塞主线程（只做快照 + 排序）；否则自身制造掉帧。

### 1.1 注入与生命周期

```js
// 在 ClusterTreePanel 已挂载、且待测委派发生之前注入。
window.__cpvProbe = (() => {
  const state = { running: false, frames: [], mutations: [], rafId: 0, mo: null, t0: 0, opts: null };

  const attrs = [
    'data-r9-ghost', 'data-r9-ghost-visibility', 'data-r9-ghost-removal',
    'data-r9-intent-key', 'data-r9-intent-child-kernel',
    'data-cluster-node', 'data-r9-session-id', 'data-cluster-solver',
    'data-cluster-state', 'data-cluster-bucket',
    'data-r9-root-phase', 'data-r9-entry-phase', 'data-r9-pending-intents'
  ];

  const snap = (t) => {
    const q = (s, r = document) => Array.from(r.querySelectorAll(s));
    const centerOf = (n) => {
      // 统一取立方体 svg 的包围盒中心（ghost wrapper 是 0x0，不能直接用 wrapper rect）。
      const el = n.querySelector('svg') || n;
      const rc = el.getBoundingClientRect();
      return { x: rc.left + rc.width / 2, y: rc.top + rc.height / 2 };
    };
    const ghosts = q('[data-r9-ghost]').map((n) => {
      return {
        key: n.getAttribute('data-r9-intent-key'),
        childKernel: n.getAttribute('data-r9-intent-child-kernel'),
        visibility: n.getAttribute('data-r9-ghost-visibility'),
        removal: n.getAttribute('data-r9-ghost-removal'),
        rect: centerOf(n)
      };
    });
    const reals = q('[data-cluster-node][data-r9-session-id]').map((n) => {
      const svg = n.querySelector('svg');
      return {
        sid: n.getAttribute('data-r9-session-id'),
        root: n.getAttribute('data-cluster-solver') === 'true',
        state: n.getAttribute('data-cluster-state'),
        rect: centerOf(n),
        cubeOpacity: svg ? Number(getComputedStyle(svg).opacity) : null
      };
    });
    const chip = document.querySelector('[data-r9-entry-chip]');
    const pend = document.querySelector('[data-r9-pending-intents]');
    return {
      t,
      ghostKeys: ghosts.map((g) => g.key),
      ghostVisibility: Object.fromEntries(ghosts.map((g) => [g.key, g.visibility])),
      ghostRemoval: Object.fromEntries(ghosts.filter((g) => g.removal).map((g) => [g.key, g.removal])),
      ghostRect: Object.fromEntries(ghosts.map((g) => [g.key, g.rect])),
      realSids: reals.map((r) => r.sid),
      realRootSids: reals.filter((r) => r.root).map((r) => r.sid),
      realRect: Object.fromEntries(reals.map((r) => [r.sid, r.rect])),
      cubeOpacity: Object.fromEntries(reals.map((r) => [r.sid, r.cubeOpacity])),
      // 由驱动侧提供 pair 映射（来自 subagent.start：intentKey + childSessionId），
      // 用于同 intentKey 的 ghost/real 共存判定；无映射时为空对象。
      realIntentKeys: Object.fromEntries(
        (state.opts.pairs || []).map((p) => [p.intentKey, reals.some((r) => r.sid === p.realSid)])
      ),
      phase: chip ? chip.getAttribute('data-r9-entry-phase') : null,
      pending: pend ? pend.getAttribute('data-r9-pending-intents') : null
    };
  };

  const tick = (now) => {
    if (!state.running) return;
    const s = snap(now);
    s.frameInterval = state.frames.length ? now - state.frames[state.frames.length - 1].t : null;
    state.frames.push(s);
    if (now - state.t0 >= state.opts.durationMs) { state.running = false; return; }
    state.rafId = requestAnimationFrame(tick);
  };

  const start = (opts = {}) => {
    state.opts = { durationMs: 8000, pairs: [], ...opts };
    state.frames = [];
    state.mutations = [];
    state.t0 = performance.now();
    state.running = true;
    state.mo = new MutationObserver((list) => {
      const t = performance.now();
      for (const m of list) {
        const el = m.target;
        if (!(el instanceof Element)) continue;
        state.mutations.push({
          t,
          type: m.type,
          attr: m.attributeName,
          oldValue: m.oldValue,
          ghost: el.closest('[data-r9-ghost]')?.getAttribute('data-r9-intent-key') ?? null,
          sid: el.closest('[data-cluster-node]')?.getAttribute('data-r9-session-id') ?? null,
          visibility: el.getAttribute?.('data-r9-ghost-visibility') ?? null,
          removal: el.getAttribute?.('data-r9-ghost-removal') ?? null
        });
      }
    });
    const panel = document.querySelector('[data-cluster-panel-root]') ?? document.body;
    state.mo.observe(panel, {
      subtree: true, childList: true, attributes: true,
      attributeFilter: attrs, attributeOldValue: true
    });
    state.rafId = requestAnimationFrame(tick);
    return { ok: true, t0: state.t0 };
  };

  const stop = () => {
    state.running = false;
    cancelAnimationFrame(state.rafId);
    state.mo?.disconnect();
    const intervals = state.frames.map((f) => f.frameInterval).filter((x) => typeof x === 'number');
    const sorted = intervals.slice().sort((a, b) => a - b);
    const pct = (p) => sorted.length ? sorted[Math.min(sorted.length - 1, Math.floor((sorted.length - 1) * p))] : null;
    return {
      meta: {
        start: state.t0, end: performance.now(),
        ua: navigator.userAgent, dpr: window.devicePixelRatio,
        hw: navigator.hardwareConcurrency, visibility: document.visibilityState
      },
      frames: state.frames,
      mutations: state.mutations,
      stats: {
        frameCount: state.frames.length,
        frameIntervalP50: pct(0.50),
        frameIntervalP95: pct(0.95),
        frameIntervalMax: sorted.length ? sorted[sorted.length - 1] : null
      }
    };
  };

  return { start, stop };
})();
```

### 1.2 为什么用两种观测

| 观测 | 作用 | 不可替代性 |
|---|---|---|
| `requestAnimationFrame` | 每帧 `(ghost, real, rect, opacity, phase)` 快照 | 直接得到「相邻帧」关系，分辨率 = 显示帧率（60Hz ≈ 16.7ms；120Hz ≈ 8.3ms） |
| `MutationObserver` | 记录属性突变时间戳（含 `removing` / `removal` 这类短命状态） | rAF 掉帧时仍能捕获「曾经 removing」；用于 S3/S4 的移除原因、以及判断是否存在被跳过的中间帧 |
| `getComputedStyle(svg).opacity` | 真实立方体首帧可见度 | 替代不存在的 `REAL_FADE_IN` 常量；S2-C15 用 |

> **2026-11-02 r3b 附注（保留原文）**：r3 实现批已落地 `REAL_FADE_IN_MS=120` / 首帧 `opacity:0.6`（`ClusterTreeCanvas.tsx:123/1206/1515`）；原文「不存在的 `REAL_FADE_IN` 常量」现为**历史表述**。S2-C15 的运行态判据（`first_2_frames_after_swap`）仍待 live。

> **诚实边界**：rAF 在后台标签页会被节流（≈1Hz）；探针启动时记录 `document.visibilityState`，非 `visible` 的样本直接判「当前不可判定」，不得当产品红/绿。

---

## 二、判据（替代 16.7ms 单点阈值）

### 2.1 同帧替换（S2 / S8）

对每一对 `(intentKey, realSid)`：

1. **overlap = 0**：不存在同一 `intentKey` 的帧同时 `ghost=1 && real=1`。
2. **hole = 0**：`lastGhostFrame + 1 .. firstRealFrame - 1` 之间不存在 `ghost=0 && real=0` 的空帧。
3. **gapFrames = 1**：`firstRealFrame == lastGhostFrame + 1`（主判据）。
4. **gapMs 判据（负载敏感）**：`gapMs = t[firstReal] - t[lastGhost] ≤ max(16.7, 1.5 × P95(frameInterval))`。
   - 标注：**负载敏感**；全量并发红、单案绿时按 `AGENTS.md §4.13 R-04-4` 做连续 ≥2 次隔离复跑，不得直接判产品红。
   - 60Hz 下 1 帧 ≈ 16.7ms；120Hz 下 1 帧 ≈ 8.3ms；P95 用于吸收机器底噪。
5. **样本数下限**：`lastGhostFrame` 之前 ≥10 帧、`firstRealFrame` 之后 ≥10 帧，总窗口 ≥500ms；不足 → **当前不可判定（采样不足）**，不得判绿/红。
6. **P50 / P95 记录**：同时报告 `frameIntervalP50/P95/max`；P95 > 33.4ms 时标「高抖动」，需隔离复跑。

> **实装状态（2026-11-02 复审修正批，P0-1）**：上述 4/5/6 与 §2.3 淡入、§2.5 的 S5 `no_removing` 已实装于 `run_probe.py`（`judge_swap` 的 gapMs 上限断言、`judge_sample_sufficiency` 的采样下限 → `Undecidable`、`judge_jitter` 的 33.4ms 高抖动门、`judge_fade_in` 的首两帧 ≥0.6、`judge_restored_no_removing`）。每项均有 RED（反事实）+ GREEN（正向）两跑，见 `RED_FIRST.md`。

### 2.2 位置（S2）

统一取**立方体 `svg` 包围盒中心**：`|ghostCube.last.x - realCube.first.x| ≤ 2` 且 `|...y| ≤ 2`。
（ghost 的 `GhostWrap` 是 0x0 定位壳，不能直接用 wrapper rect；必须落到 `svg`。）

### 2.3 淡入（S2-C15，当前产品预期红）

- 替换后前 2 帧：`getComputedStyle(realCubeSvg).opacity ≥ 0.6`（任一首帧满足即可；若首帧 <0.6 但第 2 帧 ≥0.6，仍判「120ms 视觉空洞」——设计 O-2）。
- 现产品：`clusterGrowIn` 700ms，0% `opacity:0`（`ClusterTreeCanvas.tsx:1197-1202,1507-1509`）→ **预期红**；这是实现缺口，不是判据缺口。

> **2026-11-02 r3b 附注（保留原文）**：r3 后产品已改为 `clusterFadeIn` **120ms**、`0% opacity:0.6`（`ClusterTreeCanvas.tsx:123/1206/1515`），离线 computed-style 已绿（`r3/GREEN_run.log`）。原文「700ms grow / 预期红」= **r3 前状态**；S2-C15 运行态（替换后前 2 帧逐帧 opacity）**仍待 live**。

### 2.4 同 intent 共存窗口（S8）

任一 120ms 窗口内，同一 `intentKey` 的 `ghost=1 && real=1` 连续时长必须 `< 120ms`（`SAME_INTENT_COEXIST_WINDOW_MS`，`intentGhosts.ts:25`）。

### 2.5 移除原因（S3 / S4）

`MutationObserver` 在窗口内观察到 `data-r9-ghost-visibility="removing"` 且 `data-r9-ghost-removal` = 期望值（`timeout` / `cancelled`）。若 rAF 帧里已看不到 removing、且 MO 也无记录 → **当前不可判定**（不是「已通过」）。

### 2.6 reload 相位闪现（S10）

reload 后至首帧稳定：`data-r9-entry-phase="preparing"` 的采样次数必须为 **0**。

---

## 三、红先证（两跑制）

判据算法本身必须先证明「能红」：

| 用例 | 输入（合成帧） | 期望 |
|---|---|---|
| FRAME-RED-01 | `[ (g=1,r=0), (g=1,r=1), (g=0,r=1) ]`（重叠帧） | **`AssertionError`** |
| FRAME-RED-02 | `[ (g=1,r=0), (g=0,r=0), (g=0,r=1) ]`（空洞帧） | **`AssertionError`** |
| FRAME-RED-03 | 位置差 5px | **`AssertionError`** |
| FRAME-RED-04 | 同 intentKey 共存 130ms | **`AssertionError`** |
| FRAME-RED-05 | reload 后出现 1 帧 `preparing` | **`AssertionError`** |
| FRAME-RED-06 | removing 原因 `cancelled`，期望 `timeout` | **`AssertionError`** |
| FRAME-RED-07 | gapMs=56.6 > `max(16.7,1.5×P95=24.9)`（样本充足） | **`AssertionError`** |
| FRAME-RED-08 | 样本不足（前/后各 3 帧、窗口 99.6ms） | **`Undecidable`**（采样不足第三值，非产品红） |
| FRAME-RED-09 | P95 帧间隔 50ms > 33.4ms（高抖动） | **`AssertionError`** |
| FRAME-RED-10 | S2-C15 首帧 opacity 0.0（现 700ms grow） | **`AssertionError`**（静态预期红） |
| FRAME-RED-11 | S5 restored 后 ghost 进入 removing | **`AssertionError`** |
| FRAME-GREEN-01 | `[ (g=1,r=0), (g=0,r=1) ]`（相邻帧，充足窗口 20+20/664ms） | 通过 |
| FRAME-GREEN-02 | 位置差 1px | 通过 |
| FRAME-GREEN-03 | 无同 intent 共存 | 通过 |
| FRAME-GREEN-04 | reload 后无 preparing | 通过 |
| FRAME-GREEN-05 | removing 原因 `timeout` | 通过 |
| FRAME-GREEN-06 | gapMs=16.6 ≤ cap 24.9 | 通过 |
| FRAME-GREEN-07 | 样本充足（前/后 ≥10、窗口 ≥500ms） | 通过 |
| FRAME-GREEN-08 | P95 帧间隔 16.6ms ≤ 33.4ms | 通过 |
| FRAME-GREEN-09 | S2-C15 首两帧 opacity 1.0 | 通过 |
| FRAME-GREEN-10 | S5 restored 后 ghost 缺席且无 removing | 通过 |

**实跑记录**：`RED_FIRST.md`（命令 + 真实输出；`run_probe.py` 的 **19 RED 全部抛预期异常、21 GREEN 全部通过、failed=0**——唯一权威值 `total=40 / red=19 / green=21`）。

---

## 四、无 live 时的三值

| 项 | 三值 | 原因 |
|---|---|---|
| 帧级判据**设计/算法** | **清** | 算法可执行 + 红先证通过（合成帧） |
| 产品**运行态**（S2 同帧、S3/S4 移除、S10 不闪） | **当前不可判定** | 本批未起实例，无真实帧样本；不得以合成帧绿当产品绿 |
| S2-C15 淡入（现产品） | **静态预期红** | 代码可读事实：700ms grow、svg 0% opacity=0；非猜测 |
| S2-C15 淡入（r3 后现产品） | **静态实现层已绿 / 运行态当前不可判定** | r3 已实现 120ms / 首帧 0.6（离线 computed-style 证据）；`first_2_frames_after_swap` 逐帧判据仍需 live。上行保留为 r3 前状态（2026-11-02 r3b 附注） |

---

## 五、窗口内一次性取证步骤（下一批执行，不在本批）

1. **资源门**：`Get-CimInstance Win32_OperatingSystem` 查 `FreePhysicalMemory ≥ 6144MB`；不足 → 不起。
2. **offset 24**：`EUREKA_SPECTRUM_OFFSET=24`（vite 5197 / cdp 9357 / api 23557）；在 `test_reports/instances/OFFSET_REGISTRY.md` append 领用行（§15.7）。
3. **启动**：起 dev（串行、单实例）；等 CDP 9357 可连；**不连** 4096 / 8770 / baseline 9333。
4. **注入**：面板打开后，经 CDP `Runtime.evaluate` 注入 `__cpvProbe`（§1.1），并给出本次委派的 `pairs`（来自 `subagent.start` 的 `intentKey` + `childSessionId`）：
   ```js
   __cpvProbe.start({ durationMs: 8000, pairs: [{ intentKey: 'ses_root:ses_child_kX', realSid: 'session_child_X' }] })
   ```
5. **驱动**：用真实委派（提示词注入 / 既有 harness）触发 `intent → start`；保持面板可见、页面可见（`visibilityState==='visible'`）。
6. **取数**：`__cpvProbe.stop()` → `JSON.stringify` 导出到 `test_reports/f27/w1/design_gap_close/live/<run>.json`。
7. **判定**：离线跑本设计的判定函数（`run_probe.py` 的 `judge_*` 同构），记录 `gapFrames / gapMs / P50 / P95 / overlap / hole / opacity / removal`。
8. **清理**：按自有 PID 精确清理（禁树杀/按名杀）；`OFFSET_REGISTRY.md` append 释放行；记录 free 前后。
9. **时限**：单轮 ≤5min；超时即停、不挂跑；`P95 > 33.4ms` 标「负载敏感」并按 R-04-4 复跑 ≥2 次。
