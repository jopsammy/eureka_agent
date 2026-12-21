# F16 E3 craft 候选报告——渲染成功探针（「是否上屏 / 何时上屏」口径）

> **性质**：候选草案（rules-8 §5.6 六条纪律起草），**未写入手册**。手册注入由主线程收口时统一走 craft → GN-004 → H4 人类批准 → s0401 流程。
> **目标落点**：手册 `§B-增补5「渲染面活测手法」`（E3 条目）+ `§二 已知陷阱`。
> **日期**：2026-10-05　**证据根**：`test_reports/f16_live/`（E3 批 B 全量产出）。

---

## 条目 1（§B-增补5 · E3 手法条目）

- **标题**：渲染成功探针——「是否上屏 / 何时上屏」可判口径（marker + element-timing + 送显帧轴 + Mark 时钟桥）
- **作用域标签**：`[实现内通用]`（凡本工程 dev 实例需把「某次 DOM 更新」绑定到送显帧的渲染面活测；CDP 9333 单点串行约束不变）
- **内容**：
  1. **口径（v1）**：`t0` = marker DOM 注入时刻（performance.now，即「发起更新」）；`t_paint` = `PerformanceElementTiming.renderTime`（marker 元素带 `elementtiming` 属性，绘制完成证据）；**上屏时刻 = E1 送显帧轴（`Display::DrawAndSwap`）上首个 ≥ t_paint 的帧**。三值：`ok` / `indeterminate_<reason>`（无 paint 证据 / 无时钟桥 / 无后续帧均不得报绿或报产品红）。
  2. **时钟桥**：Tracing categories 追加 `blink.user_timing`（E1 `CATEGORIES` 进程内追加即可，勿改 E1 文件）；marker 注入同刻 `performance.mark()` 同时产生 ①页内 mark.startTime（pnow 域）②trace `blink.user_timing` 事件（trace ts 域）⇒ `offset = trace_ms − pnow_ms`。实测 A/B 双桥互差 **≤0.03ms**（两批各 29222588.396/423 与 .427/.398）。
  3. **paint 证据通道选型**：element-timing / LCP / LoAF / paint 四类条目在本实例**全部为 observer-only**（`performance.getEntriesByType` 不暴露 element/lcp/long-animation-frame）——摘除注册即结构性不可得，天然成为 I8 消融承重点。
  4. **「发起更新 ≠ 上屏」区分证据**：`(t0, t_paint)` 区间内仍出现的送显帧 = 更新已发起但不含本 marker 的帧；另以「注入后同步阻塞主线程 600ms」制造对照——阻塞下 t0→上屏时延 ≈ 阻塞时长（实测 612.2/621.1ms），非阻塞 ≈ 2~4 帧（27.9/33.8ms @120Hz）。
  5. **LoAF 帧内分段**：`long-animation-frame` 可取 `renderStart` / `styleAndLayoutStart` / `blockingDuration` + `scripts[]`；阻塞帧实测 renderStart 恰在阻塞结束点（±0.2ms）。
  6. **I7 自检（本案化）**：observer 条目计数>0 ∧ marker element-timing 条目>0 ∧ 送显帧>0 ∧ 时钟桥双桥一致（<20ms）交叉非空。
  7. **I8 承重四步**：GREEN（8 断言）→ RED 反事实 ×4（latency<0 / B<100ms / presented==0 / 桥不一致，如期 AssertionError）→ **消融 = 摘除 observer 注册（`--no-observers` + 页内缓冲置空）⇒ A/B 判据回红（indeterminate_no_paint_evidence），同期送显帧 1148 + 时钟桥一致 ⇒ 归因承重点非页面静止** → 还原复绿。
- **证据**：`e3_onscreen_criterion.py`、`e3_render_probes.py`、`e3_onscreen_i8green.json`（A latency 27.9ms / B 621.1ms）、`e3_onscreen_i8ablation.json`、`e3_onscreen_i8restore.json`、`e3_lcp_paint_main.json`、`e3_loaf_main.json`（56 条 LoAF）、`e3_i7_selfcheck.json`（PASS）、`e3_i8_redgreen.{json,md}`（四步全成立）。
- **日期**：2026-10-05
- **失效条件**：Chromium 使 element/lcp/loaf 经 `getEntriesByType` 可得（消融承重点须重选）；`Display::DrawAndSwap` 事件改名/移除（随 E1 回退链重取）；`blink.user_timing` 事件形态变更（时钟桥须重定）。

## 条目 2（§二 已知陷阱追加）

- **标题（陷阱索引用）**：⑪ **presented-frame 与 rAF/LoAF 口径差异**（送显帧=合成器 DrawAndSwap；element-timing renderTime=主线程绘制完成；LoAF startTime=动画帧起点、renderStart 在其内——三者同经 `blink.user_timing` Mark 桥换算到 performance.now 域才可互比，直接用 trace ts 与 pnow 混算会差一个 ~29222s 的时钟偏移）；⑫ **element-timing 只对「创建时即带 `elementtiming` 属性的元素」出条目**——本实例对既有元素动态补属性后三轮机制（transform 合成器层变更 / 背景色重绘 / 文本颜色重绘，跨帧保持 300ms）均 0 条目；故既有元素钉呈现时刻须产品码挂属性，MDLT 只能以「注入 marker 元素」为观测对象；⑬ **observer 缓冲与 PerformanceObserver 跨 run 存活（页面不 reload 不清）**——marker 标识符/Mark 名跨轮重用会取到陈旧条目（本批实证：t_paint 取到上一轮 renderTime 致 latency 为负、GREEN 断言假红）⇒ **标识符必须逐轮唯一（nonce）**，且 REGISTER 脚本须对「缓冲被消融置空」做 fresh 重建；⑭ **LoAF `scripts` 归因与 `blockingDuration` 对 CDP `Runtime.evaluate` 注入的同步忙等为空/为 0**（本实例两批实测：duration 301/604ms 的阻塞帧 scripts=[]、blockingDuration=0）——帧内脚本归因对「真实事件/回调驱动任务」才可能非空，判读时不得以 scripts 空反推「帧不阻塞」。
- **作用域标签**：`[实现内通用]`（⑪⑬口径原理）/ `[本实例]`（⑫⑭具体实测数字与 Chrome/146 行为）
- **证据**：`e3_onscreen_i8green.json`（offset=29222588.4ms 双桥）；`e3_lcp_paint_{main,etfix}.json` + `e3_et_crossframe.json`（既有元素三轮 0 条目 vs 新元素 renderTime 可得）；nonce 修复前后 `e3_onscreen_green.json` vs `e3_onscreen_i8green.json`（本批 I8 首跑假红留痕于会话日志）；`e3_loaf_main.json` / `e3_onscreen_i8green.json` 的 loaf_covering（scripts=[]、blockingDuration=0）。
- **日期**：2026-10-05
- **失效条件**：Chromium 元素计时策略变更（既有元素动态补属性可出条目 ⇒ ⑫修订）；LoAF 脚本归因覆盖 evaluate 任务（⑭修订）；活测页每轮强制 reload（⑬缓冲存活前提消失，nonce 退为可选保险）。

## §C 晋升登记候选（供主线程评估，不在本批动作范围）

- 「『某次更新是否上屏』的判据必须锚在 paint 证据 + 送显帧，而非『发起了更新』或 rAF 回调」——原理层疑似过 k3，建议与 E1 候选（「呈现真值优先于负载代理」）合并由主线程在 E4/收口批评估；**本报告不主张直接晋升**，仅登记候选。

---

> **起草人**：F16 批 B E3 执行 subagent　**下一步**：主线程收口时审查并走注入流程。
