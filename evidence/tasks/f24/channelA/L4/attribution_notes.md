# f24 · 通道 A · L4 · 归因台账（run1 异常项逐条 · 证据与复算）

> 生成：2026-10-18（A-05 叶执行）｜ 对象：L4 首轮（run1, 16:24:09→16:26:41）的 4 项异常/观察
> 配套：`history/run1_20261018T162409/`（run1 原件快照）· `cases/*.json`（现行案件文件）
> 纪律：逐条归因到具体会话 id / 具体时间戳 / 具体成因；未归因即红（AGENTS.md §4.14 D1 口径）。

---

## A-1 · g3「k2c=1」= 并发外部会话的核镜像登记瞬态（已归因，自愈复核 k2c=0）

**观测（run1）**：`cases/g3.json.k2c_c2k` = kernel 3269 / cherry 3268 / **k2c=1** / c2k=0；
样本 = `ses_eb1e33718ffe8thchvHkUO8E9T`。探针判 FAIL（"非零未归因"——探针不做归因，归因由本台账闭环）。

**该会话身份（核 DB 只读直查）**：

| 字段 | 值 |
|---|---|
| id | `ses_eb1e33718ffe8thchvHkUO8E9T` |
| directory | `C:/Users/jopsa/AppData/Local/Temp/opencode/f23_live/proj_c`（**外部支线 f23_live 临时工作区**） |
| agent | `e6ctl`（非 eureka 治理链） |
| title | 周报工具需求梳理与可行性确认 |
| time_created | 1792311871719 = 2026-10-18 16:24:31.719 (+08) |

**登记事实（dev-11 agents.db 只读直查）**：行 `id=session_1792311891233_vh7ybm6em`，
`agent_session_id=ses_eb1e33718ffe8thchvHkUO8E9T`，`configuration={"kind":"kernel-mirror","mirror":true}`，
`created_at=2026-10-18T08:24:51.233Z`（本地 16:24:51.233）。

**因果链**：会话于 16:24:31.7 创建 → run1 g3 的 k2c 检查在 ~16:24:43 快照（此时未见该行）→ 镜像登记于
16:24:51.2 完成（登记延迟 **+19.5s**）→ 复核重查（16:26:50 / 16:31 多次）**k2c=0**（追平，自愈）。

**批量式登记延迟实测谱（同窗 10 条，kernel time_created → agents.db created_at）**：

| kernel 创建 | 登记 | 延迟 |
|---|---|---|
| 08:09:12.882 | 08:09:12.966 | +0.1s |
| 08:20:56.939 | 08:24:15.137 | +198.2s |
| 08:21:59.385 | 08:24:15.111 | +135.7s |
| 08:22:15.692 | 08:24:15.095 | +119.4s |
| 08:22:18.095 | 08:24:15.064 | +117.0s |
| 08:22:20.443 | 08:24:15.038 | +114.6s |
| 08:22:22.948 | 08:24:15.004 | +112.1s |
| 08:23:49.246 | 08:24:14.320 | +25.1s |
| 08:24:31.719 | 08:24:51.233 | +19.5s |

**判读**：核镜像登记为**批量式追赶**（登记批 at 08:24:14-15 / 08:24:51 …），并发外部活动下存在
「已创建未登记」瞬态窗口（≤观测最大值 ~198s）。**非本链缺陷**（会话与登记均在外部支线活动侧触发）；
对本层检查的意义 = 全集 K2C 检查在并发环境下可能捕获瞬态 → 见 M-2（复跑时点策略）。
**本叶不裁「登记时延是否违契约」**——测量与归因留案，供 A-07/A-08 与审查方裁定。

**复算**（只读）：

```python
# k2c 复核（核 DB vs dev-11 agents.db 全集差）
import sqlite3, os
kc = sqlite3.connect('file:%s?mode=ro' % os.path.expanduser('~/.local/share/opencode/opencode-dev.db').replace('\\','/'), uri=True)
dc = sqlite3.connect('file:D:/eureka_agent/test_reports/instances/dev-11/userData/Data/agents.db?mode=ro', uri=True)
k = {r[0] for r in kc.execute('select id from session')}
c = {r[0] for r in dc.execute("select agent_session_id from sessions where agent_session_id is not null and agent_session_id != ''")}
print('k2c=', sorted(k-c), 'c2k=', sorted(c-k))
```

---

## A-2 · 红先证 GREEN C2/C3 失败 = 器械假红（案间连跑窗口重叠；判据函数未动）

**观测（run1 green）**：C2「G1 user==1 且 assistant==1」失败（计数不等）；C3「G1 末条 assistant
含 marker」失败。

**实证（核侧消息逐条复读 + 时间窗复算）**：

| 量 | 值 |
|---|---|
| g1.t0 | 1792311884805 ｜ elapsed_round_s=21.1 |
| **g1 红先证有界窗** | [t0−2.5s, t0+21.1+10.0s] = **[1792311882305, 1792311915905]（span 33.6s）** |
| g2.t0 − g1.t0 | **26.5s（背靠背连跑；B-01 原轮为 ~245s 间隔——分案独立调起）** |
| g2 首条 user 消息 | dT1 = **+28.0s ∈ g1 窗内**（内容= g2 的 prompt，mkG1=False） |
| g1 自身回合 | user +1.7s / assistant +2.1s（均在窗内，含 marker） |

**因果**：窗内出现 g2 的 user（计数 1→2）+ g2 的起始 assistant（作为"末条"不含 g1 marker）→ C2/C3
如实报错。**这是检查窗与执行节拍（案隙 26.5s < 窗宽 33.6s）的交叠，非产品/证据缺陷**——B-01 历史已
登记同类（"事后复读混入后续回合消息"）并做了第一版修正（单侧窗→有界窗）；本层复现的残余形态
= 有界窗上界余量（+10s）小于背靠背案隙所需。

**修正（器械层，不动判据函数）**：`run_l4.py` 增加 `INTER_CASE_PAUSE_S=25` 案间冷却 →
实案隙 = elapsed_total + 25 + 注入前置 ≈ 51-60s > 窗宽（21-29+12.5s）⇒ 各案窗互不重叠。
**RED 侧不受影响**（反事实断言 6/6 如期 AssertionError）。复跑复核结论见 summary.md。

---

## A-3 · 器械缺陷：中止轮覆写结账文件（已修复）

**事件**：run2 尝试（16:30:21）在 preflight 资源门（avail 6091MB < 硬门 6144MB，§4.16 规则 2/7）
如期中止，但中止路径**仍写**了 `numbers.json` / `selfcheck.json` / `run_l4_results.json`
（覆写 run1 对应文件）。

**归因**：run_l4.py 早期版本 `_finalize` 未区分「完整轮」与「中止轮」。**非产品问题，属本层 runner 缺陷。**

**修复**：① 中止路径不再调 selfcheck、不再写 numbers；`numbers.json` 仅由完整轮（非 abort/非 precheck）
写；② 中止记录仅入 `run_l4_results.json`（含 `accounting_written: false` 标志）；
③ run1 原件已手工快照至 `history/run1_20261018T162409/`（含本台账），防后续覆写丢失。

**丢失影响**：run1 的 `numbers.json`/`selfcheck.json` 原件已被中止轮覆写；其**数值**可由
`l4_golden*.txt`（rc/elapsed）+ `cases/*.json`（verdict/数值）+ `redproof.json` 复算，
selfcheck 3/3 结论有控制台记录 + `cases/g3.json.selfcheck` 字段佐证。复跑轮（若环境允许）将重写完整结账。

---

## A-4 · 观察（非异常）：g3_dom.txt 缺席 + 外部活动/内存压力

- **g3_dom.txt 缺席**（run1）：探针案尾 DOM 快照步骤 `except Exception: pass` 静默失败（g1/g2 同步骤正常）。
  g3 的 DOM 证据仍在 `cases/g3.json.dom_post`（hits/msgNodes）；B-01 侧该文件存在（对照）。
  属探针既有静默失败路径（不改探针；登记观察）。
- **环境**：run1 期间与之后，外部支线 f23_live 活跃（10 分钟内 8 个新会话，均为 temp 工作区 proj_c/proj_r）；
  整机内存受压（vmmemWSL ~3.9GB + 多个外部 opencode agent ~3GB）→ run2 于 16:30 触发资源门停手、
  16:31/16:33 观测 avail 6045-6269MB 在硬门（6144MB）上下波动。按 §4.16 不叠加负载；bounded 观察。

---

*本文件由 A-05 叶执行者撰写（不作为合规判据；供 A-07/A-08/审查方取证）。*
