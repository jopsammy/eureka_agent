# E2 / G06 — 增量投影（delta_sink）LIVE 补测判定 · **待独立复核**

> 判定 owner = E2 补测叶（live 腿执行者）**≠ 独立复核方**。本 verdict = **待独立复核**，不得据以宣称点级闭合。
> 证据根：`test_reports/f702/e/e2live/run-20261126T045041Z/`（装置见 `MANIFEST.md`，时间锚见 `time_anchor.md`，统计见 `stats.json`）。
> E2 机制级本体证据（已达标）：`test_reports/f702/e/e2/run-20261126T041510Z/`。

## 0) 结论（四值，逐条）— **LIVE = PASS**（待独立复核）

| 判据 | 阈值 | LIVE 观测（n=21 delta / n=21 legacy） | 四值 |
|---|---|---|---|
| 首可见 p50（锚 C′：TTFT→首文本帧被客户端收到） | **≤ 424.5ms** | **delta 288.1ms** vs legacy 519.5ms（p50） | **PASS** |
| 短回复额外 delta 事件 | ≈0 | delta 臂 10/10 单条形，`part.text.delta` **0** | **PASS** |
| 写放大（prereg 工作负载 10 短 + 1 长） | ≤ **+10%** | 行 **+7.58%** / 字节 **+4.13%** | **PASS** |
| fencing（`EUREKA_FENCING_STALE`） | =0 | kernel.log 命中 **0**；error_codes **0** | **PASS** |

- **总判 = PASS**（按 E2 `prereg.json` 冻结口径；四项全 PASS）。**整体仍标「待独立复核」**（owner≠独立复核方）。
- **未把 BLOCKED/UNDECIDABLE 写成 PASS**；本 LIVE 真实注入真模型并逐环机判。

## 1) 首可见 p50 / p95（每臂 n=21，长回复）

| 锚（见 `time_anchor.md`） | delta p50 | delta p95 | legacy p50 | legacy p95 | Δ(p50, delta−legacy) |
|---|---|---|---|---|---|
| **C′ TTFT→首文本帧被客户端收到**（主判） | **288.1ms** | 582.3ms | 519.5ms | 760.4ms | **−231.4ms** |
| C TTFT→首 durable 文本（核内，prereg 次判） | 66.0ms | 86.0ms | 258.0ms | 326.0ms | −192.0ms |
| A prompt 受理→首文本帧（任务书字面，**含 TTFT**） | 3669.8ms | 5609.0ms | 4161.5ms | 6187.7ms | −491.7ms |
| D prompt 受理→首 durable 文本（核内，含 TTFT） | 3284.0ms | 5412.0ms | 3717.0ms | 5755.0ms | — |
| TTFT（`ttft_ms`，域无关时长） | 3220.0ms | 5357.0ms | 3417.0ms | 5491.0ms | — |

- delta 臂 A 范围 1895.2–5687.1ms；C′ 范围 158.6–610.1ms。legacy 臂 A 2066.0–10302.0ms；C′ 237.9–865.4ms。
- **对照臂（legacy）C′ p50 = 519.5ms > 424.5ms**（首文本 = end-of-stream 单条形）；delta 臂 C′ p50 = 288.1ms ≤ 424.5ms。
  即：delta 生命周期在**同一真实运行路径**上将「TTFT→首可见」压到阈值内，对照臂超出——差值成立、非恒真。

## 2) 短回复（delta 臂，n=10）

- 全部 10 turn：`db_part_types = {part.text: 1}`（单条形），`part.text.delta = 0`，`part.text.started/ended = 0`。
- 结论：短回复自适应回退成立（起始窗口内完成 → 从不提交生命周期 → **≈0 额外写**），与机制级一致。

## 3) 写放大（事件行数 / 数据字节；同内容代表工作负载 = 10 短 + 1 长）

| 臂 | 行数 | 字节 | 输出字符 |
|---|---|---|---|
| delta | 71 | 21422 | 345 |
| legacy | 66 | 20573 | 353 |
| **放大** | **+7.58%** | **+4.13%** | （≤ +10% 达标） |

- **次级（纯长单回合，21 长）**：行 **+94.44%** / 字节 **+39.32%**——这是「窗口合并封顶、非 per-token」下的纯长放大，**超出 +10%**；
  与 E2 机制级残余一致（`p4/verdict.json` residual「pure-long single-turn may exceed +10% row amp」）。
  本判据按 prereg 的代表性工作负载（短主导）判定为 PASS，纯长值**如实单列、不掩盖**。

## 4) fencing

- 全 run `kernel.log` 扫描 `EUREKA_FENCING_STALE|fencing_stale` = **0**；各 turn `error_codes` = **[]**；prompt HTTP 全 200（无 409 lease/fencing 冲突）。

## 5) 清理证据（自管 PID 精确）

- 每轮：bridge `--stop`（按 guard path）`rc=0`（`guardKilled/bridgeKilled=true`）+ kernel 精确 `taskkill /PID /T /F`；`ports_free={kernel:true,bridge:true}`（见各 `arm-*/cleanup.json`）。
- 收尾后复核（`ports_snapshot.json`）：**23451/8791 FREE**；无 e2live/u0_bridge_standalone/23451/8791 残留进程。
- **共享面 23336/8770/8779/4096 + 人类 Cherry 23333 全程 FREE、未触未重启**；offset 41 领用与释放各登记一行于 `OFFSET_REGISTRY.md`。
- 资源：起栈前 avail ≈ 16.5GB（≥6144）；结束 ≈ 14.6GB；本进程 RSS 远低于 1GB；串行启动；6 轮各自 ≤285s 代码级时间墙内完成（无超墙、无重试）。

## 6) 与机制级 200ms 的差异归因

- **机制级代理**（`e2/p1/p1_verify.json`，确定性 stub）：legacy 553ms → delta 200ms（Δ353ms），是**固定片节奏下的代理上限**，非真实 provider。
- **LIVE 核侧锚 C**：legacy 258ms → delta **66ms**（Δ192ms）——delta 更快（首 delta 在 TTFT 后 12–94ms），因为真实 provider 流式成token 且自适应窗口在约 48 字符即提交；**200ms 是代理量级而非下限**，实测更快。
- **LIVE 客户端锚 C′（=A−TTFT）**：delta **288.1ms**——比核侧 C（66ms）多出约 **222ms**，归因 = 桥 A3 映射 + 合并写泵 + 网络/SSE 投递（客户端实际「看得见」的额外开销）；对照 legacy C′ 519.5ms，与核侧 C 258ms 差约 262ms，同量级桥开销。
- **锚 A（prompt→帧，含 TTFT）≈3.7s**：由 provider 预填充/TTFT 主导（eureka system prompt `prompt_tokens≈1736`，TTFT p50≈3.2–3.4s），**与 delta 机制无关**，故不作 424.5ms 判据（见 `time_anchor.md §四`）。三者分解：**A ≈ TTFT + C′**。

## 7) 残余 / 未闭合

1. **桥原始 durable 跨会话帧泄漏**：`/api/event?session_id=` 的原始 `part.text*` 透传会向新订阅者重放/泄漏他会话帧（实证见 `MANIFEST.md §三` 与草稿 `smoke` 轮）。本叶以「映射帧按 `data.sessionID` 过滤 + durable 计数按 DB」规避，**不影响本判定**；泄漏属桥既有行为，非本叶写面，建议面-B/A3 owner 立项核查。
2. **纯长单回合写放大 > +10%**（+94% 行 / +39% 字节）：窗口合并封顶下的固有放大；按 prereg 代表工作负载判 PASS，纯长值单列（见 §3）。
3. **桥合并写泵对首可见的贡献 ≈222ms**：本叶以 C′ 观测其存在，未拆解泵内部 flush 周期（属桥面）。
4. **判据 owner 独立性**：本文件由执行者自算自写 → **待独立复核 / 盲复算**（建议用不同探针重算 C′ 与写放大工作负载；`e2live.py --arm ... --kind ...` 可复跑）。

## 8) 复算命令

```
python test_reports/f702/e/e2live/run-20261126T045041Z/e2live.py --run <RUN> --arm {delta|legacy} --kind {long|short} --n <N> --tag <T> --kernel-port 23451 --bridge-port 8791
python test_reports/f702/e/e2live/run-20261126T045041Z/aggregate.py <RUN>
```
