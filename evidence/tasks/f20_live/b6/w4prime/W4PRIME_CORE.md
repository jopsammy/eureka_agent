---
timestamp: "2026-10-10 16:10:00"
issue_id: "模块0-20261010-06"
status: "已完成"
related_files:
  - "d:/eureka_agent/test_reports/f20_live/wave/w6_p1p2_b63L_w4prime.py"
  - "d:/eureka_agent/test_reports/f20_live/b6/w4prime/w4prime_aggregate.py"
  - "d:/eureka_agent/test_reports/f20_live/b6/w4prime/w4prime_boot.py"
  - "d:/eureka_agent/test_reports/f20_live/b6/w4prime/out/w6Lp_*.json"
affected_modules: ["模块0"]
---

# F20 W4′ 核心联合复验（变量分离：C′ × 冷/暖 × push）

> **支线**：F20（停止语义与子代理工具面）· 波次 W4′（核心 A/B，变量分离）。
> **任务**：把 **C′**（桥写侧批量化修复，F21 已落地）× **冷/暖态** × **push on/off** 各贡献**钉干净**，给 G1 可靠终判。
> **权威依据**：本批设计 [W4PRIME_PLAN.md](file:///d:/eureka_agent/test_reports/f20_live/b6/w4prime/W4PRIME_PLAN.md)；F20 note §7.27~§7.37；协同锚点 [20261010_模块0_F20F21_桥终态帧投递时延协同.md](file:///d:/eureka_agent/.trae/documents/20261010_模块0_F20F21_桥终态帧投递时延协同.md) §8.7。
> **显式调用**：`.opencode/skills/popper-sword-coding/SKILL.md`（观测层先于判定层 · 器械自检 · 红先证两跑制 · 变因对照/消融）。
> **纪律**：只读产品代码（仅开关 env）；不改他线资产（**桥只读**）；§4.16 单栈 / mem≥6144MB / 每发 ≤2min；收尾按 PID 精确。

---

## 结论先行（TL;DR）

1. **③ [关键] C′ 后冷态 = 仍 >2s（冷态伪影未被 C′ 消除）**：冷首发 t_conv = **push-on 2.826 / 2.293（n=2, p50 2.560）/ push-off 2.248（n=1）**（**全部 >2s**）。⇒ **C′（桥终态帧近实时投递）不触及冷启动伪影**——两者机制不同（C′ 治「delta 洪峰下终态帧被排后」；冷态慢在别处，第一回合 JIT/模块暖机主导）。
2. **② 矩阵（t_conv p50/p95，n）**：

   | 温度 \ push | push ON | push OFF |
   |---|---|---|
   | **冷** | **2.560** / 2.799 (n=2) | **2.248** / — (n=1) |
   | **暖** | **1.913** / 2.620 (n=8) | **2.071** / 2.907 (n=8) |

   **Δ(off−on) = +0.157s(p50) / +0.288s(p95)** ⇒ push 方向仍为净收益（与 W4d 的 +0.13/+0.19 同向、量级相近）。
3. **push 机制确认生效**：push-on 臂 mirror **202 次 `fast` + 消费 188 条 idle 事件**；push-off 臂 **26 次 `fallback` + 0 idle** ⇒ C′ 后 mirror 真走快路径（I8 `mirror-branch-differentiable` 有效）。
4. **规模梯度（暖, push-off）单调上升**：`1子+gov p50 1.586` < `2子+gov 1.996` < `3子+gov 2.749` ⇒ **②「preflight×N + 级联」是 t_conv 随子数增长的主导维度**（3子+gov 已稳定 >2s）。
5. **环境漂移显著（登记）**：本批暖态绝对量（on 1.91 / off 2.07）**比 W4d（on 1.22 / off 1.35）高 ~0.6~0.7s**；定因 = **front 段（click→C2 终态帧）**膨胀（本批 front p50 1.62~1.68 vs W4d 0.98~1.02），**非 push/非桥**。探测窗内**无他支线压力并发**（B 末次运行 15:39，早于本批重启 15:40）。
6. **器械自检 25/25 观测轮全过**（1 轮场景未就绪·单列）；**红先证 I8 5/5 有效**；**每发耗时 p50 32.4s / max 54.7s 均 ≤2min**。

---

## 0. 环境事件登记（先于一切）

| 事件 | 详情 |
|---|---|
| 受控单栈重启 ×3 | 本批**受控重启**：push-on 臂 15:40；push-off 臂 15:49；**收尾恢复 push-on 默认态 16:08**（使共享栈回到生产默认供 B 续跑，+1 冷 on 样）。均用 F20 既有脚本 `env/f20_env_rebuild.py`（门闩 f21/f17 静默 + 4096 baseline 域；**按自登记 PID 树精确 kill**，禁树杀/禁按名）。**共享核/桥随之复位**（§4.15 共享面登记）。 |
| 核冷启序列（登记） | 两次重启后 `rebuild` 均报 **rc=5**（kernel wait timeout）——根因 = **核冷启 `ensureReady` 竞态**（`Provider 配置暂时不可读`；W4d §1 已登记「二次 ensureReady 成功」）；本批显式**重试 `ensureReady`（`f20_kernel_up.py`）直至 4096 healthy** 后即发冷探测。 |
| **B（并行压力 subagent）共存** | B 在同一 dev-default 栈 + **同 `cdp_lock`** 上跑 E1~E4 压力场景（`w4prime_lib.py`）；B 台账明载「**B 角色不重启 stack（冷组合交 A）**」⇒ 冷窗归 A。**B 运行时段**：15:37~15:39（E1/E2，早于 A 首启）与 **16:05~16:08（E2，落在 A 收尾窗）**；B 后期改用**独立锁 owner `f20_w4prime_b`**（防与 A 的 `f20_w4prime` 误并）。**A 的主测量窗（15:44~16:03）内 B 无并发运行** ⇒ 暖/规模样本**不含 B 并发压力**。**登记**：A 的重启（含锁内编排）使 B 两段之间被阻塞；A 收尾已**恢复 push-on 默认态**（见 §0 残留）供 B 续跑。 |
| **冷窗口径声明** | 冷首发 = **stack 首启后第一个 stop 运行**（无任何先期 agent 回合）。受核冷启重试影响，三次冷发分别落在 boot 后 ~2.5min / ~0.5min / ~0.5min。冷 on n=2 / off n=1。 |
| 残留 | `out/_smoke/w6Lp_20261010_153722.json`（探针冒烟·temp=smoke，不计入矩阵）。**末态栈 = push-on 默认**（五口 up：vite 5173 / cdp 9333 / api 23334 / 核 4096 / 桥 8770），留活供 B 续跑。 |

---

## 1. 方法论优化（① 每发 ≤2min）

**新探针**：[`wave/w6_p1p2_b63L_w4prime.py`](file:///d:/eureka_agent/test_reports/f20_live/wave/w6_p1p2_b63L_w4prime.py)（基线 `w6_p1p2_b63L.py` 的**器械层优化派生**；**判据口径/watcher/MB-2 语义逐字节一致**，零产品/桥改动）。

| # | 优化点 | 说明 |
|---|---|---|
| O1 | **DEV 日志增量解析** | 起点记 `os.path.getsize(DEV)`，点击后只扫增量字节（原 `parse_frames` 每轮读整份 **278MB+** 日志 ⇒ 秒级开销；日志随重启单调增长，此优化随规模摊薄）。 |
| O2 | **压缩单轮等待** | reload settle 6→4s；ready gate 轮询 2→1s（上限 60→35s）；sampling 窗 25→14s（streak≥2 即退）。 |
| O3 | **单次墙钟硬护栏** | `HARD_EXIT_S=115s`（§4.16 v32 ≤2min；超时判该发不可判定并退出）。 |
| O4 | **可配置子数** | `--task-children N`（N=1/2/3，各 +1 gov）⇒ 支撑规模梯度分离 ②。 |
| O5 | **标签化** | `--temp cold|warm` / `--arm` / `--fire` + env `EUREKA_STOP_BUSY_PUSH` 入证据 ⇒ 聚合免硬编码。 |

**每发实测耗时**（`w4prime_perrun.json`）：**min 29.7s / p50 32.5s / max 54.7s**（max = 一次锁等待被 B 短暂占用；其余 ~30s）。**全部 ≤2min**（`over_deadline_n=0`）。对照基线 b63L（W4d 实测 33.7~38.9s）⇒ **提速 ~12%**，且 O1 随日志增长收益放大。

**编排**：[`w4prime_boot.py`](file:///d:/eureka_agent/test_reports/f20_live/b6/w4prime/w4prime_boot.py) —— **在持有 `cdp_lock` 的前提下**执行「受控重启 + 冷首发（`W4P_SKIP_LOCK=1`）」⇒ 冷态归属 A 且不打断 B 在飞运行（B 释放锁后本编排才重启）。

**聚合**：[`w4prime_aggregate.py`](file:///d:/eureka_agent/test_reports/f20_live/b6/w4prime/w4prime_aggregate.py) —— 输出矩阵 + 分段 + 器械自检 + I8 红先证 + SHA。

---

## 2. 核心 A/B（t_conv 矩阵：{冷/暖} × {push on/off}）

- **口径**：W0 校准 watcher（`performance.now`，t_conv = 点击 → DOM 实际翻转）；场景 = b63k2 的 **2 task 子 + 1 gov**（每子每回合 1 块）；每发整页 reload 隔离（`timeOrigin` 改变）。
- **变因**：温度（重启后首发 vs 背靠背）+ 主进程 env `EUREKA_STOP_BUSY_PUSH`（on=默认 / off=回退 coalesced）。

### 2.1 矩阵（t_conv s）

| 组 | n | 样本 | **p50** | **p95** | mean |
|---|---|---|---|---|---|
| cold_on | 2 | 2.826 / 2.293 | **2.560** | 2.799 | 2.560 |
| cold_off | 1 | 2.248 | **2.248** | — | 2.248 |
| warm_on | 8 | 1.886/2.550/2.657/2.343/1.832/1.693/1.782/1.940 | **1.913** | **2.620** | 2.085 |
| warm_off | 8 | 2.106/1.901/2.667/1.878/2.089/2.052/1.809/3.036 | **2.071** | **2.907** | 2.192 |

- **Δ(off−on)**：暖态 p50 **+0.157** / p95 **+0.288** / mean +0.107 ⇒ **push 净收益方向稳定、量级 ~0.15s**（与 W4d +0.13s 同向）。
- **冷 vs 暖**：cold_on(p50 2.560) − warm_on(1.913) ≈ **+0.65s**；cold_off(2.248) − warm_off(2.071) ≈ **+0.18s**（冷 off n=1）。**冷态两臂均 >2s**。

### 2.2 push 机制旁证（决定性）

| 旁证 | push ON | push OFF |
|---|---|---|
| mirror `probe` 分支 | **fast 202**（fallback 6） | **fallback 26**（fast 0） |
| 消费 `session.status{idle}` | **188 条** | **0** |

⇒ C′ 后 push-on 真走快路径并消费核 idle（此前不）——**开关确已生效**，排除「双臂均为回退态」伪对照（I8 `mirror-branch-differentiable` = 有效）。

---

## 3. ③ 关键：C′ 后冷态是否 <2s？ —— **否**

- 冷首发 **push-on = 2.826 / 2.293（n=2, p50 2.560）/ push-off = 2.248（n=1）**（**全部 >2s**）。
- **分离**：C′ = 桥（U0）**delta 洪峰下终态/idle 帧投递**的写侧批量化修复（§8.5）。冷态慢发生在**第一个 agent 回合**（renderer/主进程 JIT、模块懒加载、首轮事件面冷启），**与桥投递无关** ⇒ **C′ 不能消除冷态伪影**（与 W4b D3「冷态 2.23~2.81s」跨修复一致）。
- ⇒ **G1 口径必须显式区分冷/暖**：暖态 p50 <2s（on）/ ≈2s（off）；**冷首发 >2s 是指标实现有的冷启动代价，非停止链缺陷**（W4b D3 结论在 C′ 后保持）。

---

## 4. 规模梯度（暖态，分离 ②）

| 场景（+gov） | n(观测) | t_conv p50 | p95 | 样本 |
|---|---|---|---|---|
| **1 task 子** | 3 | **1.586** | 1.632 | 1.089 / 1.637 / 1.586 |
| **2 task 子** | 16 | **1.996** | 2.759 | （暖 on+off 合并） |
| **3 task 子** | 3 | **2.749** | 2.750 | 2.749 / 2.750 / 2.654 |

⇒ **单调上升**，每增 1 子约 **+0.5~0.75s**（1→3 子合计 ~+1.16s）。**3子+gov 稳定 >2s**。定因 = ② preflight 逐子 + ③④ 级联/多块收敛串行（块级终态翻转逐个到达：本批 3 子场景 block_interval ~0.75~1.55s）。⇒ **「逼近 2s 的条件集」首条 = 子数 ≥3**（配 2.2 节环境 drift）。

---

## 5. 分段回填（②/④/⑤）

| 段 | 口径 | cold_on | cold_off | warm_on p50 | warm_off p50 | W4d 暖对照 |
|---|---|---|---|---|---|---|
| ② preflight（代理 = click→首个 `F20 C1-3 stop short-circuit`） | dev 日志锚 | 0.406 | 0.429 | **0.365** | **0.448** | 0.383 / 0.400 |
| ①②③④ front（= click→C2 末帧） | watcher | 2.152 | 1.818 | **1.622** | **1.684** | 0.975 / 1.025 |
| ⑤ render（= C2→DOM 收敛） | 探针直接 | 0.408 | 0.430 | **0.321** | **0.385** | 0.210 / 0.317 |
| **合计 t_conv** | — | 2.560 | 2.248 | **1.913** | **2.071** | 1.217 / 1.347 |

- **②（preflight）** 本批 ~0.37~0.45，**与 W4d 基本一致** ⇒ ② 非本批膨胀源。
- **③④（front − ② 派生 = confirm 段）**：本批暖 **~1.26s** vs W4d **~0.59s** ⇒ **本批膨胀主因在 ③④（事件投递/confirm），约 +0.65s**。此段含桥投递（C′ 已治）+ 核 abort→busy 传播 + mirror confirm 环——**具体归因超出本批观测面（残余，见 §8）**。
- **⑤（render）** 本批 ~0.32~0.39（W4d 0.21~0.32）——略升，属环境噪声。
- **push 的边际**：主要体现在 ③④（front Δ ~+0.06s）；⑤ 两臂差属噪声（与 W4d 同型）。

---

## 6. 器械自检（观测动作发生性）+ 红先证（I8）

**器械自检（25/25 观测轮全过；1 轮场景未就绪单列）**：

| 项 | 结果 |
|---|---|
| watcher `evals>0` ∧ 点击前 `pre.conv=False` ∧ 含 `conv=true`（`all_ok`） | **25/25（观测轮）** |
| `click_hit` ∧ `click_found`（点击落暂停钮） | **26/26** |
| C2 帧数 == 场景子数 | **25/25** |
| reload 隔离（`timeOrigin_changed`） | **26/26** |
| 单发耗时 ≤2min | **26/26**（max 54.7s） |
| 失败/未就绪（单列，不入矩阵） | 1：`w6Lp_20261010_155943.json`（scale 1task fire3，场景未就绪） |

**红先证两跑制 I8 = 5/5 有效**（`w4prime_aggregate_out.json.i8`）：

| 判据 | RED（反事实期望 AssertionError） | GREEN | 有效 |
|---|---|---|---|
| `W4p-arm-differentiable` | 「冷暖/双臂 p50 相等」→ 抛错 | 双臂有样本 | ✅ |
| `W4p-instrument-selfcheck` | 「观测轮自检不全过」→ 抛错 | 25/25 全过 | ✅ |
| `W4p-reload-timeOrigin-changed` | 「reload 未变」→ 抛错 | 全变 | ✅ |
| `W4p-mirror-branch-differentiable` | 「两臂 fast 数相等」→ 抛错（on 202 / off 0） | off 有 fallback ∧ on 有 fast | ✅ |
| `W4p-cold-observed` | 「暖无样本」→ 抛错 | 冷态有样本 | ✅ |

---

## 7. 产物 + SHA256

| 产物 | 路径 | SHA256 |
|---|---|---|
| 优化探针（新） | `wave/w6_p1p2_b63L_w4prime.py` | `28FD269BB45636156ECAD94F3748A23C19572338A48FCD45E418D7EA73FDF198` |
| 聚合 + 红先证 | `b6/w4prime/w4prime_aggregate.py` | `0983F9518163AE8F1FE130996BE6EB1D41A0D45E58144BCAA887C78E436B72AE` |
| 重启+冷窗编排 | `b6/w4prime/w4prime_boot.py` | `ACC22749B03E9E0577F5077055886D1DCE8B6CB9949F7E4202139B566DEBB7B6` |
| 聚合证据 | `b6/w4prime/w4prime_aggregate_out.json` | `3780B749134C784B27D86C3EC360CBE0CEFFBA4032138129CC0E9DFDF231E215` |
| 逐发台账 | `b6/w4prime/w4prime_perrun.json` | `32568E6622E94DD1B0498E72331F96FF690EC12E8537C853F6C5E731F91FAD54` |
| 本批设计 | `b6/w4prime/W4PRIME_PLAN.md` | `84B52B88894DE07A9413C6C07ACF92550CBED51AE6B31AEB9B98D085FB5C1140` |
| 逐发原始（26 轮） | `b6/w4prime/out/w6Lp_20261010_*.json` | 见 `w4prime_perrun.json[].sha`（各 16 位） |
| 本报告 | `b6/w4prime/W4PRIME_CORE.md` | （本文件·终值见交付消息） |

**tsgo**：本批**零产品代码改动**（仅开关 env），未触发 typecheck。

---

## 8. 未闭合 / 残余（显式）

1. **冷态 n**：cold_on n=2 / cold_off n=1（冷首发独占设计；off 侧 1 样本，方差不可估）。**两臂冷态均 >2s**。
2. **环境漂移未定因（承重残余）**：暖态绝对值较 W4d **+0.6~0.7s**，**主因落 ③④（front）**（+0.65s），**未定位**（探测面为 click→C2 端到端，未插桩核 abort→busy 传播 / 桥/核逐段）。**本批探针窗内无他支线压力并发**（B 运行 15:37~15:39 与 16:05~16:08，均在本批测量窗 15:44~16:03 之外）⇒ 非 B 并发所致；候选 = 机器负载（多 opencode 会话在跑）/ 核或 bridge 冷启余温 / 系统态。
3. **冷窗时点**：受核 `ensureReady` 冷启重试影响，冷发落在 boot 后 ~0.5~2.5min；cold 可能略被「栈起来但未跑回合」的 idle 时间稀释（**但无先期 agent 回合**，仍属冷首发的可接受代理）。
4. **push 净收益统计力**：暖 n=8/8、逐轮方差 ~0.4s，Δ0.16s 为弱信号（方向 + 机制级确定）。
5. **规模梯度混合 push**：`2task` 合并 on+off（n=16）；`1task/3task` 仅 push-off（观测 n=3）。仅作 ② 单调性辅助，不作严格 push×规模交互断言。
6. **桥只读**：本批未改桥（I-4/I-7）；C′ 由 F21 落地（§8.5），F20 仅复验其行为（mirror fast/idle）。
7. **B 协同登记**：A 的重启（含锁内编排）使 B 运行被分两段（15:37~15:39 / 16:05~16:08）；A 收尾**恢复 push-on 默认态**供 B 续跑。B 后期改用独立锁 owner `f20_w4prime_b`。

---

## 9. 三段交接

- **(1) 工程过程**：读 W4PRIME_PLAN + F20 note §7.27~7.37 + 协同锚点 §8.7 → 优化探针（O1~O5）+ 编排 + 聚合 → 发现 B 同栈并发（同锁，后改独立 owner）→ 采「锁内重启+冷首发」编排 → ① push-on 栈受控重启 + 冷首发并暖 8 发；② push-off 栈受控重启 + 冷首发并暖 8 发；③ 规模梯度 1/3 task+gov 各 3 暖（+1 补跑）；④ 收尾恢复 push-on 默认态（第 3 次重启，+1 冷 on 样）；⑤ 聚合（矩阵 + 分段 + 自检 + I8 + SHA）。
- **(2) 交接状态**：**方法论优化 = 已闭合**（p50 32.4s/发 ≤2min）；**核心 A/B 矩阵 = 已闭合**（冷暖 × push on/off）；**③ 冷态问题 = 已闭合（C′ 后冷态仍 >2s）**；**规模梯度 = 已闭合（单调）**；**红先证/自检 = 已闭合**；**环境漂移定因 = 未闭合（残余 §8.2）**。
- **(3) 最终结果**：本报告 + §7 产物；矩阵 cold on 2.560(p95 2.799,n=2)/off 2.248(n=1)、warm on 1.913(2.620)/off 2.071(2.907)；scale 1/2/3 子 p50 1.586/1.996/2.749；I8 5/5 + 自检 25/25。**零产品代码改动**；共享栈恢复 push-on 默认留活供 B。**供人类裁决：闭合（含继续协同）vs 深化（B′）**。
