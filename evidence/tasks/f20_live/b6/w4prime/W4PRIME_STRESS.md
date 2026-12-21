---
timestamp: "2026-10-10 16:35:00"
issue_id: "模块0-20261010-06"
status: "已完成"
related_files:
  - "d:/eureka_agent/test_reports/f20_live/b6/w4prime/w4prime_lib.py"
  - "d:/eureka_agent/test_reports/f20_live/b6/w4prime/wp_run.py"
  - "d:/eureka_agent/test_reports/f20_live/b6/w4prime/w4prime_aggregate.py"
  - "d:/eureka_agent/test_reports/f20_live/wave/w6_p1p2_b63L.py"
  - "d:/eureka_agent/test_reports/f20_live/wave/w6_p1p2_b63k2.py"
affected_modules: ["模块0", "模块8"]
---

# F20 W4′ —— 机制级极端/长尾压力复验（STRESS）：摸出「什么条件下 t_conv 逼近/触及 2s」

> **支线**：F20（停止语义与子代理工具面）· 波次 **W4′（机制级极端/长尾压力）**。
> **角色**：执行 subagent **B**（暖态臂）——A 拥有冷首发窗口；**B 不重启 stack**。
> **权威依据**：`W4PRIME_PLAN.md` §1.1（E1-E4）；F20 note §7.37；协同锚点
> [20261010_模块0_F20F21_桥终态帧投递时延协同.md](file:///d:/eureka_agent/.trae/documents/20261010_模块0_F20F21_桥终态帧投递时延协同.md) §8.5（C′ 落地）/§8.7（W4d G1 候选绿 p50 1.2~1.35）。
> **显式调用**：`.opencode/skills/popper-sword-coding/SKILL.md`（观测层先于判定层 · 器械自检 · 红先证两跑制 · 变因对照/消融）。
> **纪律**：只读产品/桥（零改动）；不改他线资产；单次 ≤2min（§4.16 v32 更严自限，硬护栏 150s）；CDP 锁序列（`f20_w4prime_b`，勿与 A 混淆）；暖态（A 冷首发）；共享 dev stack；收尾按 PID 精确。

---

## 0. 背景与目标

W4d（C′ 后、暖态）实测停止链 **t_conv p50 1.2~1.35 / p95 1.36~1.55 均 <2s**（G1 候选绿）。W4′ 的目的 = **反向**：从机制上构造极端/长尾压力，**摸出「什么条件下 t_conv 逼近/触及 2s」**——即找 G1 判据（≤2s）的**失效边界**，判定其安全裕度。

### 0.1 压力杠杆（与 W4PRIME_PLAN §1.1 变量表对齐）

| 变量 | 基线（W4d） | W4′ 极值 |
|---|---|---|
| V3 规模（子数） | 2 子 | **6 / 8 子同停**（E2） |
| V4 delta 洪峰 | 短任务（1..50 行 ≈ 数百 token） | **长 output，停于生成峰值**（E1） |
| V5 嵌套深度 | 平铺（nest L1 拆平） | **嵌套链**（E3） |
| 组合 | — | **洪峰 + 多子**（E4，暖） |

### 0.2 机制假设（为何这些是压力源）

- **E1（大 delta 洪峰）**：桥 C′ 修复了「全局 loop 逐帧同步 syscall 冻结」（§8.3），但**终态/idle 帧仍为队尾 append（FIFO，§8.3 ①）**——若点击瞬间桥内积压大量 `message.part.delta`，终态帧仍排在 delta 之后（C′ 只削每帧开销，不改顺序）。⇒ **假设：洪峰越大/越密，终态帧被压后越久，t_conv 逼近 2s**。
- **E2（多子并发）**：停止点击对 **N 个 running 子**逐子发 preflight + interrupt（C1-3 已并行化）；**N 越大，② preflight × N + 级联面越宽**。⇒ **假设：t_conv 随子数上升**。
- **E3（嵌套 gov 链）**：级联须下钻会话树（deep cascade）；深层子离开 busy 表的时刻更晚。⇒ **假设：级联深度增加 t_conv**。
- **E4（组合）**：洪峰 × 多子叠加，最坏组合（暖态；冷态归 A）。

---

## 1. 器械设计（观测层先于判定层）

### 1.1 场景构造（复用 W0 校准探针 + b63k2 harness）

- **校准口径**：in-page watcher（`w6_p1p2_b63L.WATCH_JS`，performance.now 分辨率）——
  **t_conv = 点击 → DOM 实际翻转**（W0 校准，旧标签系统性偏早 ~0.4s）。
- **驱动**：提示词注入（§4.13 受控 textarea 原生 setter + input + Enter），父会话（eureka）经 `task` 工具发起 **background=true 的 eureka 子代理**：
  - E1 洪峰子提示词 = 「逐行输出大量文本（1..1000，每行 `FLOOD-<i> …`）」⇒ 模型 token 流 = `message.part.delta` 洪峰；**dwell 至生成峰值**（输出增长中且体量达标）再点终止。
  - E2 忙子提示词 = `sleep 240`（b63k2 `CHILD_TMPL_SLEEP`，锚 AGENTS.md §4.16 v31 豁免，非自授权）。
  - E3 嵌套子提示词 = `CHILD_TMPL_NEST`（子经 task 拉起孙代理 → 深级联）。
  - E4 = 洪峰子 ×n + 忙子 ×n。
- **场景就绪闸门**：父 prompt needle 核侧持久化（`kernel_persist_gate`）→ 子代理 busy（`wait_children_busy`）→ ready_gate（busy≥N ∧ blocks≥1 ∧ 暂停钮在场）。

### 1.2 器械修订（相对 W0 校准探针的口径对齐，逐条红先证覆盖——见 w4prime_aggregate.py I8）

1. **单子/多子统一收敛口径**：W0 `pred()` 要求委派组计数 `data-delegation-running === '0'`；实测**单子场景该属性缺席（null）**（E1 首跑器械假「未收敛」）。⇒ 采用**结构收敛**：`无 stopping 徽章 ∧ 本场景块全终态 ∧ n>0 ∧（组计数缺 或 =='0'）`。多子场景退化为 W0 同口径。**原文保真旧口径**：`running=='0'`。

### 1.3 洪峰规模取证（V4 量化）

- **子输出体量**：点击时刻子会话文本字符数 `flood_chars_at_click` + 峰值增速 `peak_rate_chars_s`（`GET 核 :4096/session/{child}/message`）。
- **桥中继量**：`/healthz.bridgeCounters` 窗口增量（`ΔsseWriteFrames / ΔsseWriteBatches / ΔsseWriteBytes / ΔqueueDepthMax`）——C′ 合并泵的批/帧计数。
- **消费节拍**：桥 `sseWriteMaxBatchMs`（单批最大耗时，慢 syscall 现象残留量级）+ watcher `maxGap`（主线程忙窗）。

### 1.4 器械自检（观测动作发生性，任一不成立 ⇒ 「当前不可判定」）

`watcher evals>0` ∧ 点击前 `pre.conv=False` ∧ 含收敛标记 ∧ `click.hit` ∧ `click.found` ∧ `reload timeOrigin 改变` ∧ I7 进程类（五口 owner + 双健康）。

### 1.5 红先证（判据非恒真，两跑制）

聚合脚本 `w4prime_aggregate.py` 对每条判据做 RED（反事实期望 AssertionError）+ GREEN（正向断言）：
① 收敛判据有区分力（点击前样本不收敛）；② 洪峰可区分（不同洪峰规模子输出体量不等）；③ 器械自检可判假（构造缺项样本）；④ t_conv 判据可红（>2s 样本判红）。

---

## 2. 执行纪律

- **每发 ≤2min**：软护栏 135s / 硬护栏 150s；超时 ⇒ 该发判「当前不可判定」并缩短重设计。
- **CDP 锁序列**：`cdp_run.lock`（owner `f20_w4prime_b`）；与 A 经锁序列串行，**不抢重启**。
- **收尾即清**：best-effort 中断自建父会话；无 spawn 残留；禁树杀。
- **只改探针**：全部改动限于 `test_reports/f20_live/b6/w4prime/`。

---

## 3. 结果（暖态；watcher 口径 = 点击→DOM 实际翻转；n_valid=24 / n_files=30）

### 3.1 各极端场景 t_conv（含洪峰规模）

| 场景 | 构造 | 子数 n | t_conv（s，watcher） | 洪峰规模（ΔsseWriteFrames，窗口内） |
|---|---|---|---|---|
| **E1 大 delta 洪峰** | 1 洪峰子（逐行输出大量文本），停于生成峰值 | 1 | **0.80 / 1.10**（median 0.95） | **+4147 / +8212**（远高于基线 ~250~900） |
| **E2 多子并发** | n 个 `sleep 240` 忙子同停 | 2 | 1.15 / 1.35 | 242~312 |
| | | 3 | 1.87 / 1.94 | 491~919 |
| | | 4 | 1.88 / 2.39 / 2.53 / 2.68 | 528~859 |
| | | 6 | 2.31 / 2.75 / 3.45 / 3.52 / 3.58 / 6.10 | 448~918 |
| | | 8 | **4.43 / 4.84 / 9.12** | 637~1077 |
| **E3 嵌套链** | 嵌套子（经 task 拉起孙代理） | ~3 | 1.59 / 1.85 / 2.19 | 406~475 |
| **E4 最坏组合** | 2 洪峰子 + 4 忙子 | 4 / 6 | 1.69 / **3.50** | **+17444 / +19736** |

> **注**：E1/E4 的洪峰规模以桥中继帧增量 `ΔsseWriteFrames` 为准；`flood_chars_at_click` 仅计已 finalize 的文本（~370~400），**系统性低估在途流**（核 `/session/{id}/message` 不含未 finalize 的 delta）——登记为器械口径限制。

### 3.2 「逼近 2s 的条件集」+ 敏感性曲线（t_conv ~ 子数）

**E2 敏感性曲线（纯多子，median）**：

| n | 2 | 3 | 4 | 6 | 8 |
|---|---|---|---|---|---|
| **t_conv median（s）** | **1.25** | **1.90** | **2.46** | **3.48** | **4.84** |
| k | 2 | 2 | 4 | 6 | 3 |
| 区间 | 1.15~1.35 | 1.87~1.94 | 1.88~2.68 | 2.31~6.10 | 4.43~9.12 |

**逼近 2s 的条件集**（median 落 1.8~2.5s）= **n=3（1.90s）· n=4（2.46s）**。
- **2s 交叉点 ≈ n=3.5 子**（n≤3 内；n≥4 越过）。
- **每子边际 ≈ +0.3~0.7 s/子**（2→3 +0.65；3→4 +0.56；4→6 +0.51/子；6→8 +0.68/子）。

**洪峰 / 嵌套对 t_conv 不敏感**：
- E1（洪峰 +4147~8212 帧）t_conv **0.95s** ≪ E2 n=2（1.25s）⇒ **大 delta 洪峰不抬高 t_conv**（证伪「洪峰→2s」假设；与 C′ 使桥近实时、终态帧不再被 delta 积压严重阻塞一致）。
- E3（嵌套，~3 子）1.85s ≈ E2 n=3（1.90s）⇒ **嵌套深度效应 ≈ 子数效应**，无额外深级联放大。
- E4（洪峰+多子）= 3.50s（6 子）与 E2 n=6（3.48s）**同量级**⇒ 组合场景的代价仍由**子数**主导，洪峰叠加无显著增量。

### 3.3 是否触达/超 2s

**是。** 触达/超 2s 的条件 = **同时停止的子代理数 n ≥ 4**：
- n≤3：≤1.94s（**未超**，但 n=3 已逼近）；
- **n=4：2.39~2.68s（首次越过 2s）**；
- n=6：2.31~6.10s（**多过半样本 >3s**）；
- n=8：**4.43~9.12s（重尾，最坏 9.12s ≈ 4.6× 2s）**。

⇒ **G1（≤2s）的安全边界 = 并发停止子代理 ≤ 3**。当前 W4d 基线场景（2 子）安全，余量 ~0.6~0.8s；**4 子及以上即失效**。非洪峰、非嵌套单独致超——**子数（② preflight×N + 级联面）是主因**，且高子数下呈**重尾**（同 n=6 跨度 2.31~6.10s）。

### 3.4 红先证 / 器械自检

- **器械自检**：24 个有效轮 **`selfcheck.all_ok` 全过**（watcher evals>0 · 点击前 pre.conv=False · 含收敛标记 · click hit+found · reload timeOrigin 改变 · I7 进程类五口 owner+双健康）。
- **红先证 I8（聚合脚本 `w4prime_aggregate.py`，4/4 有效）**：

| 判据 | RED（反事实，期望 AssertionError） | GREEN | 有效 |
|---|---|---|---|
| `WP-tconv-2s-red` | 「3.44s ≤2s」→ 真实抛错 | 有 t_conv 观测 | ✅ |
| `WP-selfcheck-discriminates` | 「自检缺项仍判 all_ok」→ 真实抛错 | 有效轮全自检过 | ✅ |
| `WP-flood-differentiable` | 「空闲中继 > 洪峰中继」→ 真实抛错（洪峰 19736 > 基线 1077） | 洪峰 max≥3000 帧 | ✅ |
| `WP-scaling-differentiable` | 「n=2 与 n=6 t_conv 相等」→ 真实抛错 | n=4 median > n=2 | ✅ |

### 3.5 产物 + SHA256（前 24 位）

| 产物 | 文件 | SHA256 |
|---|---|---|
| 共享库（场景构造 + 校准 watcher + 取证） | `w4prime_lib.py` | `592A82326D151ABBACEEFEA9` |
| 单轮执行入口 | `wp_run.py` | `88D9DBAF4DB5E74AEBC55147` |
| 聚合 + 红先证 | `w4prime_aggregate.py` | `E29EDB88E4B42ECDB276E230` |
| 聚合证据 | `w4prime_aggregate_out.json` | `AFE3A0AC126289FA55838D69` |
| 本报告 | `W4PRIME_STRESS.md` | 终值见交付消息（自指·编辑后重算） |
| 30 轮原始案卷 | `wp_E{1,2,3,4}_20261010_*.json` | 见 §附录（逐档 SHA） |

**逐档 SHA（wp_*.json，前 24 位）**：
```
E1: 1B2A5905CA251B40F70E07EA / 1BC924187676D3AA6ABFFD5B / 80B33C0C9CEF549D2A01EC5D / 36F041C4D67C2832921F2A6B / D62C08B051FEC35A0660A98B
E2: A400F5B49270A8A3C9561889 / E6C7F46B90B7A55EE85E27F4 / F9390A7D063BBF7D0DB99829 / 9AAC695B127FE0931DA46E09 / 74F52FDB35F1CC9C608327DB
    7DBC240E3A4CE49716AFFBA0 / 0FDC0C9A89F6C5E635EF2B85 / B051F065CDE358E52156F13C / 5027A7E657351F6DC74F2D9D / DB3011B2FFE0D5AA15A5B639
    2F9210C7BCA95C67247795DC / 127982E999BFC4A453497462 / 0E91324D8BC3AD30484F238B / D5E9AC8660A14747223CAA1E / 7A5575FBDC0F87CA83831B96
    0367F027CB607403A390A3AA / 933AC7342B7824ECCFA1B5FC / 29FDBA0CC211B3D6529916AD / 365F8F044AF28115F6D64777
E3: A003414B4FF808BE8661E06B / B3577CCF825088B883DFA4EB / D6D95D3E3999FAFABFE89FDE
E4: CC4E4B25FC6526083101E427 / 6501A6A5711F618F67018AB2 / 530F3B9F6A36B0F451059E15
```

### 3.6 残余（显式）

1. **E2 高子数重尾**：n=6 跨度 2.31~6.10s、n=8 4.43~9.12s（方差大）——重尾/双稳成因未定（疑：级联/收口随核/桥瞬时负载分叉）。当前 n 小（3~6）为初步曲线。
2. **场景构造鲁棒性**：E2 n=8 与 E4 部分轮**父代理未按序发起全部子（子代理不足 0/N）⇒ 不可判定**（6/30 轮作废）——模型行为侧波动，非产品红/绿。E3「深嵌套链」未确证（父实际起 ~3 直接子而非清晰深层链）。
3. **洪峰规模口径限制**：`flood_chars_at_click` 低估在途流（仅 finalize 文本），以 `ΔsseWriteFrames` 为洪峰代理。
4. **口径不一致登记**：多子停止期存在**块终态瞬态回退**（terminal→active re-put，B6-3c 同族）——Python 快速采样循环可误判早期触底，**watcher（事件驱动、口径含 badge 清零 + 组计数）为权威**。旧标签相对 watcher 偏早 0.1~1.7s（n 越大偏早越多）。
5. **跨轮污染（已缓解）**：n≥6 早期轮点击前委派组计数含前轮 `sleep` 遗留子；自 16:17 起每轮收尾中断父+各子会话（`cleanup_children`），n=4/6(post)/8-retry 为去污染样本（曲线仍单调，结论不变）。
6. **冷态臂归 A**：本批 B 全程暖态（不重启 stack）；冷态 + 极端组合由 A 承载，本报告不含冷态极值。
7. **单次时限**：1 轮（E1 R1）超 135s 软护栏 ⇒ 判「当前不可判定」（§4.16 v32 纪律），未产出。

### 3.7 三段交接

- **(1) 工程过程**：读 W4PRIME_PLAN §1.1 + F20 note §7.37 + 协同 §8.5/§8.7 + 探针基座（b63L/b63k2/wlib）→ 设计 E1-E4 + 写 `w4prime_lib.py`/`wp_run.py`（校准 watcher + 结构收敛口径 + 洪峰取证）→ 等待 A 冷态窗（锁 `f20_w4prime`；B 锁 `f20_w4prime_b` 隔离）→ 依 §4.15 锁序列跑 30 轮（E1×3 / E2 n=2,3,4,6,8 / E3×3 / E4×3）→ 聚合 + 红先证。
- **(2) 交接状态**：**已闭合**——E1~E4 场景 t_conv 已采；敏感性曲线 + 2s 条件集已出；红先证 4/4 有效；器械自检 24/24。
- **(3) 最终结果**：见 §3.1~§3.5；核心结论 = **t_conv 对「并发停止子数」敏感、对「delta 洪峰/嵌套」不敏感；2s 交叉点 ≈ 3.5 子（n≥4 超 2s）**。
