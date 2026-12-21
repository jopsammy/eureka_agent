# R15 round2 · 消融/分解判定（verdict）

> 四值冻结：`PASS`/`FAIL`/`BLOCKED`/`UNDECIDABLE`。BLOCKED 不写 PASS。

## 分两部分

### P1 · 「56ms → 196ms」分因拆解（read-only 复算 E14 既有 n=21）—— **`PASS`**

- 源：`test_reports/r15/w1/e14/cases/c*/frames.jsonl`（`frame_emit.atMs` / `confirm_poll{t,d,result}`）；脚本 `analyze_e14_decomp.py`；输出 `e14_decomp.json`。
- 恒等式：`post_idle = rtt1 + inter_poll_wait(=50拍+starvation) + rtt2 + emit_delay`。
- 实测（n=21，与 note p50 65/p95 196 逐值吻合）：
  - `post_idle` p50 **65.0** / p95 **196.0** / max 234；
  - `starvation(=wait−50)` p50 14.5 / **p95 146.9** / max 183；
  - `fresh_rtt(rtt1+rtt2)` p50 8 / p95 37 / max 47；`rtt1≈0–1ms`（首拍回显 busy、零 fresh）。
- 尾（≥100ms：c03=100/c07=109/c16=196/c18=234）超出 56ms floor 的拆解：**starvation 81.3%** / fresh-RTT 18.7%。
- 具体：c16 = 100 + wait195(starv145) + rtt1+1/rtt2+8 ≈196；c18 = wait233(starv183)+rtt2 30 =234。
- **结论（数据，不是推断）**：floor≈56（50拍+6 RTT）；p95 196 ≈ **50 拍 + ~145 starvation + ~9 RTT**。**尾部主因 = 事件环 starvation 把 50ms 拍拉到 195–233ms**，fresh RTT 最大仅 47ms，首拍本身几乎零耗时。“首拍零 fresh”其害不在自身耗时，而在**迫使必须等下一被饿死的拍才 fresh**；故 F1/F4（首拍或语义点即 fresh）能在饿死拍前结算——这解释了为何 56 的结构下限会放大到 196。

### P2 · T3 根因（starvation 由谁造成：同步日志 / OS 调度 / SSE 分块）—— **`BLOCKED`**

- 未采样，未进入被测路径（非 UNDECIDABLE；UNDECIDABLE 指已观测但不足判）。
- 缺：4 臂 harness（从只读 `run_e14.py` 复制适配到本支线 `test_reports/f702/r15/harness/`）+ 事件环滞后/`logger.info` hrtime/`cpuUsage`/SSE 间隔探针 + 2 台隔离实例 + ~20 会话风暴 + A0–A3 paired（逐臂 ≤300s）。
- 设计已冻结于 `design.md`（prereg，先于采样）。

## 不冒充

P2 未产生任何根因数据；不降样本、不伪造。P1 为既有合法 n=21 数据的只读复算，可独立复跑 `analyze_e14_decomp.py` 复核。
