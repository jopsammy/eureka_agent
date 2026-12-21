# 核潜力审计 · 第 1 波基线采样（wave1_baseline）

> 目的：隔离双核 rig 上采旧核（opencode serve）vs 新核（prokaryon exec plane）的 21 样本基线，量化结构性潜力兑现与缺陷。
> 本波只采样，不做修复/深度归因（第 2 波做）。

## 1. 目录

```
wave1_baseline/
  rig/
    rig.py               # 隔离双核/双桥启动·停止·状态·preflight
    probe_cell.py        # 单格×单核探针（B1-B9），经 adapter 运行
    run_battery.py       # 薄编排：逐格 shell 到 F40 adapter（不直跑探针）
    analyze.py           # raw -> summary.json（p50/p95/min/max/mean + 差分）
    bin/*.pid|*.json     # rig 记录的精确 PID
    logs/                # 旧核/新核/双桥 stdout/stderr、新核 SHARD_DOWN 证据
    old-kernel-xdg/      # 旧核隔离 XDG_DATA_HOME/CACHE/STATE
    new-kernel/truth.db  # 新核隔离真相库
  raw/Bx_{old,new}.jsonl # 每样本一行
  raw/_adapter/          # F40 adapter 九件证据（每格）
  raw/_evidence/         # selfcheck_/redfirst_ 片段
  preflight.json summary.json redfirst.json selfcheck.json cleanup.json
```

## 2. 隔离与端口（见 `preflight.json` / `cleanup.json`）

| 角色 | 端口 | PID（最终跑） | 隔离 |
|---|---|---|---|
| 旧核 opencode serve | 4098 | 38736 | `XDG_DATA_HOME/CACHE/STATE` → `rig/old-kernel-xdg/*`；config 只读沿用 `~/.config/opencode/opencode.json` |
| 新核 prokaryon | 23337 | 40252 | `--db rig/new-kernel/truth.db`；`DEEPSEEK_API_KEY` 只读注入，未落盘/未打印 |
| 旧核专用桥 | 8773 | 40720 | sidecar/guard/log 落 `rig/` |
| 新核专用桥 | 8774 | 27284 | sidecar/guard/log 落 `rig/` |

- **未触碰**：共享核 23336、共享桥 8770、Cherry 23333、dev-58；清理只按 rig 记录 PID `taskkill /PID <pid> /T /F`。
- 模型：旧核 `Cherry-deepseek/deepseek-v4-flash`（配置只读）；新核 `deepseek-flash`（`F701_MODEL`）。
- 资源门：每格 adapter preflight `avail≥6144MB` / RSS 上限；实测 avail 全程 ≥6156MB。

## 3. 口径（每格）

| 格 | 触发 | 延迟定义 | 有效判据 |
|---|---|---|---|
| B1 | `POST /session`（直连） | 请求→响应 | 2xx 且含 session id |
| B2 | `POST /session/:id/prompt_async`（直连，受理后 abort） | 请求→受理 | 200/202/204 |
| B3 | 新建会话 + `prompt_async("Reply with the single word: OK")` | prompt 发出→首个 assistant token | 观测到 first token 且 terminal |
| B4 | 派生自 B3 raw | legacy idle / canonical terminal 到达时刻 | 有 idle |
| B5 | 先造 50 空会话，再 `GET /session/status` ×21 | 请求→响应 | 200；记录返回条数/字节 |
| B6 | 1 会话 1 轮填充后 `GET /session/:id/message` ×21 | 请求→响应 | 200；记录消息数/字节 |
| B7 | 经专用桥 `POST /api/session` 与 `/api/session/:id/prompt` ×21 | 请求→响应 | 2xx；与 B1/B2 直连对照 |
| B8 | `prompt_async` 要求 5 次 bash 工具调用 | 整轮→terminal；记录 tool 事件数 | 有 terminal |
| B9 | 长任务 prompt → 1.0s 后 abort | abort→terminal | abort 后观测到 terminal |

- **B3/B4 流选择（偏差声明）**：B3/B4 在**核的 per-session 流**上测量——旧核 `/event`（全局，唯一流）；新核 `/api/event?session_id=`（durable，可靠且含 canonical `session.terminal`）。**未用桥的全局 `/api/event`**：实测该全局流对每个连接重放并重复大量帧、非 per-session，不适合延迟测量。生产桥最终代理的也是同一 durable per-session 语义。
- **B5 旧核语义**：旧核 `GET /session/status` 只返回 busy 会话，50 个空闲会话返回 `{}`（0 条）；新核返回全部会话（72 条）。这是真实语义差异，不是采样失败。

## 4. p50 / p95 结果（ms；详见 `summary.json`）

| 格 | 旧核 p50 / p95 | 新核 p50 / p95 | 新−旧 Δp50 / Δp95 |
|---|---|---|---|
| B1 建会话 | 50.3 / 88.4 | 23.6 / 75.8 | −26.7 / −12.6 |
| B2 prompt 受理 | 35.1 / 72.6 | 33.8 / 63.9 | −1.3 / −8.7 |
| B3 首 token | 1362.4 / 1863.6 | 767.2 / 1175.4 | −595.2 / −688.3 |
| B4 终态 | 2239.7 / 2939.9 | 767.3 / 1187.4 | −1472.4 / −1752.5 |
| B5 status 枚举 | 15.0 / 35.0（0 条/2B） | 5.2 / 25.5（72 条/3385B） | −9.8 / −9.5 |
| B6 消息读 | 18.6 / 25.4 | 5.9 / 7.8 | −12.7 / −17.6 |
| B7 桥 create | 119.3 / 214.2 | 73.2 / 182.1 | — |
| B7 桥 prompt | 117.9 / 202.3 | 32.7 / 49.3 | — |
| B8 工具轮次 | 14987 / 17636（每轮 5 tool） | 3764 / 5189（n=9，p50 tool=0） | −11223 / −12446 |
| B9 中断→终态 | 73.1 / 205.9 | 56.2 / 88.8 | −16.9 / −117.1 |

> B3 新核 first-token 与 terminal 同刻（非增量流式）：新核在整轮结束时一次性发 `part.text`/`session.terminal`，因此"首 token"实为整轮时延；旧核首 token 显著早于 terminal（增量流式）。

## 5. 未达标 / 未跑（如实登记）

- **B8 新核 = PARTIAL 9/21 valid**（53 次尝试中 44 次 `no_terminal`）。非预算问题，而是新核事件面缺陷（见 §6）在工具轮次上放大。
- 其余各格均 **21/21 valid**（B7 为 21 create + 21 prompt = 42 观测）。
- 无 `NOT_RUN(budget)`；B4 全部由 B3 派生。

## 6. 新核关键缺陷观测（第 2 波归因，不在本波深挖）

- `logs/new-kernel.err.log`：`EUREKA_SHARD_DOWN: 写通道不可达 ... [WinError 10048]` + `ConnectionAbortedError [WinError 10053]`。
- 后果：新核在压力下事件面间歇丢帧——B3 尝试 53 次仅 21 次拿到 token+terminal（32 次 `no_first_token_or_terminal`）；B8 尝试 53 次仅 9 次拿到 terminal（44 次 `no_terminal`）。
- 初跑该缺陷更严重，故最终新核数据在**重置 truth.db 后**的干净实例（PID 40252）采集；这是同一二进制、同一 rig 的干净态，不与旧核数据共享状态。

## 7. 复跑

```powershell
# 1) 起隔离双核 + 双桥（脚本自行校验端口 FREE / 资源门）
python test_reports\kernel_potential_audit\wave1_baseline\rig\rig.py preflight
python ...\rig.py start-old
python ...\rig.py start-new
python ...\rig.py start-bridge-old
python ...\rig.py start-bridge-new

# 2) 经 F40 唯一入口逐格采样（run_battery 只 shell 到 adapter）
python test_reports\kernel_potential_audit\wave1_baseline\rig\run_battery.py `
  --kernel old --base http://127.0.0.1:4098 --bridge http://127.0.0.1:8773
python ...\run_battery.py --kernel new --base http://127.0.0.1:23337 --bridge http://127.0.0.1:8774
# 模型格样本率低时：--cells B3 --n 21 --num-shards 3

# 3) 聚合
python ...\rig\analyze.py

# 4) 清理（只按 rig 记录 PID）
python ...\rig.py stop bridge_old; python ...\rig.py stop bridge_new
python ...\rig.py stop old;        python ...\rig.py stop new
```

直接经 adapter 的单格示例（等价）：

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/kernel_potential_audit/wave1_baseline/rig/probe_cell.py `
  --script-arg --cell --script-arg B1 --script-arg --kernel --script-arg old `
  --script-arg --base --script-arg http://127.0.0.1:4098 `
  --script-arg --out --script-arg test_reports/.../raw/B1_old.jsonl `
  --script-arg --n --script-arg 21 `
  --case-timeout-s 280 --whole-timeout-s 295 `
  --approved-overrun --approval-ref wave1-baseline-human-authorized `
  --stall-s 60
```

## 8. 证据与红先证

- `redfirst.json`：每格 RED（反事实断言必须 `AssertionError`）+ GREEN（正向通过），全部 red=true/green=true，`raw/_evidence/redfirst_*`。
- `selfcheck.json`：从 raw 复算的 rows/valid/invalid 与原因分布；`raw/_adapter/<cell>_<kernel>/` 为 adapter 权威九件证据。
- 器械自检：端口 owner、请求计数、SSE 帧计数、样本数达标均在 selfcheck/adapter 证据中可核。
