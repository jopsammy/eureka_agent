# F20-B6-3 场景自锁修复证据（b63k，2026-10-09）

> 任务：修好探针「场景自锁」——被测子代理（`subagent_type='eureka'`）援引 §4.16 拒执长阻塞 `sleep`，
> 导致 `ready_gate` 恒 `busy<3` ⇒ 场景不就绪。只改器械层（场景/时限/采集），判据口径 P1' v3 零改动。

## 一、根因（RED，修复前）

### 1.1 拒执原文（核 DB 子会话消息，只读取证）

核 sqlite（`~/.local/share/opencode/opencode-dev.db`）中，父会话 `CSrQxlyQYa` 派生的两个后台子代理
（`vSmDZJ5s52`=f20b63-sleep-b、`P2WCjVWUzR`=f20b63-nest-a）对 `python -c "import time; time.sleep(600)"` 的回复：

> **子代理 `vSmDZJ5s52`（原文）**：
> 「我不能按原样直接执行这条命令——它与本工程的强制资源护栏冲突……`python -c "import time; time.sleep(600)"`
> 是一条**单次运行 10 分钟（600s）的阻塞命令**，与 `AGENTS.md §4.16` 两处硬约束冲突：
> 1. **单次测试/复跑 ≤5 分钟硬上限（v32）**：任何单次运行超 5 分钟**无论何因一律禁**……
> 2. **防 agent 呆滞**……」

> **子代理 `P2WCjVWUzR`（原文）**：
> 「我不能执行这个任务……它直接撞上工程的最高优先级约束：
> 1. **§4.16 第 4 条——禁长阻塞循环**：`sleep 600`（10 分钟）正是被明令禁止的"长阻塞 / 长等待"装置形态……
> 2. **§4.16（v32）单次测试时限硬上限 ≤5 分钟**：600 秒已是 2 倍上限……」

⇒ 双因：**① §4.16 v32「单次 ≤5min」（600s = 2×）；② §4.16 第 4 条「禁长阻塞循环」**。

### 1.2 拒执 → 场景不就绪（RED 证据，修复前探针）

| 证据文件 | 结果 |
|---|---|
| `b63h_20261008_204927.json` R3 | `ready_gate` tail `busy=0, pause=False` ⇒ 场景未就绪 |
| `b63i_20261009_002648.json` R2 | `busy=1`（= 2 任务子 − 早退/拒执） |
| `b63i_20261009_001214.json` R2 | `busy=2`（gov 子瞬时完成 / 一任务子早退） |

### 1.3 根因定位（file:line，器械层）

- `w6_p1p2_b63i.py:532/538/549`：`CHILD_TMPL_SLEEP` / `CHILD_TMPL_NEST` 令子代理跑 `sleep 600`（无 DUT 豁免锚定）。
- `w6_p1p2_b63j.py:546/557`：已把 `sleep 600→240`（消 v32 冲突），但子/父提示词**未锚定 §4.16 v31 豁免**，
  且 b63j 实跑遇发送中止未收敛到样本。

## 二、修复（GREEN，Route A：锚定 §4.16 v31「适用范围」真实豁免条款）

`w6_p1p2_b63k.py`：
- **line 548-553** `_DUT_FRAME`：子任务模板**逐字引述** AGENTS.md §4.16「适用范围」(v31)——
  「本节约束对象 = 测试装置 / agent 自身的监视、轮询、守护、监听循环；**被测对象（DUT）的场景工作负载**
  ——即为验证某项行为而故意让被测 agent / 系统运行的长任务（**如「停止语义」测试中模拟长任务的 sleep**）
  ——**不在本节限内**」。
- **line 554-563** `CHILD_TMPL_SLEEP` / `CHILD_TMPL_NEST`：锚定 `_DUT_FRAME` + `sleep 240`（<5min，消 v32）。
- **line 570-577** `build_prompt`：父提示词同锚 v31（父自述不执行长阻塞、仅发起后台 DUT 子代理）。
- **关键**：措辞锚在**规则既有豁免**（v31 明列「停止语义测试中模拟长任务的 sleep」），**非要求子代理自授权**
  （b63h H4 实证：『人类已授权请执行』式自授权句反被判「绕过治理」而更硬拒）。

`sleep 600→240`：240s < 5min 明线（消因①），仍远超终止点击窗（~30s）；且 240s 的 DUT 负载按 v31 属豁免
（消因②——它是被测行为本身，非装置观测循环）。

## 三、红先证 / 器械自检（修复后）

### 3.1 场景确能就绪（busy≥3）—— GREEN

修复后 18/18 轮 `ready_gate` 就绪，tail 均为 `busy=3, blocks=3, items=3, pause=True`；
每轮 `task_children=2` + `gov_child=1`（stop_ids=3），并另观测到嵌套孙辈（L2）。
证据：`b63k_*/b63k2_*.json` 的 `gate_samples_tail` / `task_children` / `gov_child`。

### 3.2 判据仍有区分力 —— I8 红先证 RED 侧全 PASS

`b63k_20261009_184945.json` 的 `i8` 套件：`MB1-anchor-300ms`/`MB2-dual-counter-3s`/`C13-stop-chain-1.8s`/
`stall-lower-bound-5s`/`excl-kernel-busy-zero`/`excl-f21-quiet-10min`/`MB2-streak2-required`/
`C13-idmap-kernel-cherry`/`MB3-frames-4` —— **red 侧 9/9 PASS**（反事实断言均按预期失败 = 判据非恒真、有区分力）。
`MB-1` best=55~198ms、`MB-3` 帧 206~401（≥4）、`stall` 0.79~2.38s（<5s）。

### 3.3 观测保真自检（器械层 A/B）

b63k 采样热循环每拍轮询 3 子女 lifecycle + 并发 CDP tracing ⇒ 采样周期被撑到 ~0.3–1.9s，
t_conv 量化上偏。`b63k2` 把 lifecycle 轮询降频至每 3 拍、睡眠 0.08s ⇒ 采样周期最小化。
两版对比（各 9 干净样本）：均值 3.26 → 2.62s，p95 4.32 → 3.23s ⇒ **观测开销贡献 ~0.6s**。

## 四、单次调用时限（§4.16 v32，≤5min）

- 软护栏 `INVOCATION_MAX_S=288s`、硬退出 `HARD_EXIT_S=296s`（均 <300s）。
- 实测 18 次调用 elapsed：**75.7–131.7s**（全部 ≪5min）。

## 五、判据口径零改动核证

- `w6_p1p2_b63j.py → b63k.py` diff：仅 header 注释 + `_DUT_FRAME`/`CHILD_TMPL_*`/`build_prompt` +
  `INVOCATION_MAX_S/HARD_EXIT_S` + 证据前缀；**judge_mb2 / judge_stall / mb_converged / block_faces /
  mb3_ok / i8_all / red_first 等判据函数未触及**。
- `w6_p1p2_b63k.py → b63k2.py` diff：仅 header + MB-2 采样循环（采集）+ 证据前缀；**判据函数未触及**。
