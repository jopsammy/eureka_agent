# F17 R5 缺陷诊断轮 E-R5-1 — DIAG STATUS（检查点 · 终版）

> 更新：2026-10-06 20:12（诊断闭合 + XR1 复跑完成）
> 第二落点：`.trae/documents/20261006_模块0_桥SSE零帧缺陷诊断.md`

## 状态：已闭合（诊断）＋ XR1 已复跑（行为面全绿；机器判读器标定未适配）

### 定性（已闭合 · 高置信）

- **「自管桥 /api/event 对客户端零帧」= 器械假红（诊断器械读法缺陷）**，非桥/环境缺陷。
- 根因：桥响应 HTTP/1.0 无 Content-Length 无 chunked（body-until-EOF）；`requests.iter_content` 不能增量读该形态（read(amt) 阻塞至缓冲满/EOF）⇒ 小帧永不浮现。核直连为 chunked ⇒ requests 可读（对照成立）。
- 决定性证据：
  - `diag/l6_trace.log`：`QUEUE → WFILE write 88B → flush` 写侧全通；loop 探针全程 ALIVE。
  - `diag/l7_ab.txt`：同桥同刻 A=requests **0 帧** / B=httpx **29 帧**（全回合事件序列）。
  - `diag/l8_final.py`：共享桥 8770 httpx **0.16s 首帧**。
  - B1 证据内部矛盾自洽：adapter（httpx）60+ 帧 vs probe（requests）0 帧 = 仪器分裂。

### 器械修复（已完成）

- 新增 `diag/sse_probe.py`（增量读标准探针 + 器械自检，零帧退出码 2）。
- `diag/README_INSTRUMENT.md`：读法注记 + B1 探针资产解读表（历史证据不重写）。
- craft 候选「读法陷阱」已落第二落点文档（待 GN-004/H4 批准后入族册）。

### XR1 复跑（已完成 20:03:11）

- `python _launch_r5.py run_seq4 XR1`：**6/6 轮**、`rc=0`；注入轮 r4 kill→respawn→GES 断连续接全链发生（down 31.2s，r4 58.82s 收敛 success）。
- 原始判据四项全成立：无悬挂（无 watchdog/无 M7；dev 收到 **196** 条 `Eureka kernel event`，B1 轮为 0）/ success / 文本对账 ✓ / 无重发（核侧 user=6、assistant=6，6 轮 1:1）。
- **机器判读器 verdict=「不可判定」因标定未适配**：M4 常数 `user==4 / n==10`（本轮 6 轮跑，实际 6/8）；anchor `prompt_submitted_anchor_seen=false` / `kill_in_run_window=false`（锚行未命中，注入仍实际执行）；`m7_log_present=false`（M7 为悬挂兜底，健康跑不应触发）。→ 判读器/anchor 标定问题，建议 B2/主线程修正标定后复判或人工复核。
- 运行异常 1 条：r1 topic 重锚（r1 新会话设计的观测记录，低危）。
- 产物：`run_XR1.json` / `run_XR1_stdout.log` / `_b1_analysis_XR1.json` / `_b1_summary_XR1.txt` / `pack_XR1_*`。

### 残留观察项（不阻塞）

1. B1 dev 侧「r1 会话零事件」（F20 会话事件持续到达）未复现（本轮 196 条正常）；候选机制=18:40:22 核 provider 配置改写时间相关（无实证）→ 当前不可判定。
2. 共享桥 `/api/session/status` 延迟 0.41–0.72s（核直连 0.00s）。
3. `units/touch` 轮询风暴（B1 单 run ≈2448 次）。
4. 共享桥 guardian 自动重启（20:03:01，23168→6184，respawn_ok；本轮零 kill 共享进程）。

### 纪律记录

- 产品码改动 = 0（桥/适配器/cherry 均未动）。
- 共享栈零 kill/零重启（只读 SSE/status 观测；XR1 授权复放写 6 会话轮于共享核 4096）。
- 自有实例全部回收：8777-8782 / 5175 / 9334 / 23335 / 4098 全 free。
- 器械自检与红先证：L3 核直连（requests 可读 chunked）阳性对照；L6 trace 写侧阴性排除；L7 A/B 同刻对照核心红先证；XR1 以 196 事件/6:6 计数作运行面证据。

### 接续入口

1. 主线程/B2：按修正标定复判 `run_XR1.json`（或人工复核四项原始判据）→ 更新 `B1_STATUS.md` 并解除「环境级桥 SSE 投递缺陷」阻塞。
2. 若后续需要：以 `diag/sse_probe.py` 为所有桥 `/api/event` 观测的默认器械。
