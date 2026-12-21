# F20 B6-3b —— 排他窗口复验汇总（G1 干净归因 + B6-3c 六条可证伪预测验证）

> **任务**：B6-3 §七-1 既定的排他窗口复验——复用 B6-3 修订版探针（判据零改动），排他窗 3 轮同场景，验证 B6-3c §六 P1~P6 六条可证伪预测，分离「F21 负载贡献 / C1-3 结构性 / 产品缺陷」三层归因。
> **执行**：B6-3b subagent（general，popper-sword-coding 纪律：观测先行 / 红先证两跑 / 器械自检 / 三值）。2026-10-07 15:40~16:04（持 `cdp_run.lock`，owner=`f20_b63b_exclusive`，tag=b6-3b，跑毕释放）。
> **探针**：`test_reports/f20_live/wave/w6_p1p2_b63b.py`（= w6_p1p2.py 原文 + B6-3b 最小增量⑧~⑫；判据口径与 B6-3 完全一致，零改动）。
> **证据根**：`test_reports/f20_live/wave/b63b_20261007_154049.json`（全案）+ 逐轮 `b63b_r{1,2,3}_20261007_154049.json`。

---

## 〇、三值结论（执行摘要）

| 项 | 判定 | 一句话依据 |
|---|---|---|
| **排他窗状态** | **开跑前成立 / R1 中途关闭** | 15:33/15:40 两度复验全过（F21 静默 / busy=0 / CDP 锁空闲 / 五口 200）；**15:43:52 F21 r9/fix 批复活**（R1 点击后 63s），此后持续产文件至 16:05+ |
| **干净轮数** | **0/3** | R1 = 污染轮（点击窗检出外来 busy ×1）；R2/R3 = 轮前等待 600s×2 均未恢复排他（F21 文件持续 2→10 个/10min 窗） |
| **G1 干净归因** | **当前不可判定** | 0 干净轮 ⇒ 无干净样本可归因；不偷换为红/绿。探针机械 verdict「红（有效轮次 0<3）」仅指 MB-5 轮数不足，非 G1 干净判红 |
| **六预测 P1~P6（干净判定）** | **全部当前不可判定** | 干净轮为零；污染轮方向性观察另列（§四），不作判定 |
| **环境终态** | **dev 实例被 F21 拆除** | 15:44:38 renderer 死（主日志末行）；16:06:14 `bridge_restart_pre.json`；16:08 实测五口 = vite/api/核拒连 + CDP 超时 + 桥 200——**复跑在本会话内不可行（零进程操作边界，回报待命）** |
| 探针器械 | 2 处新缺陷已修（留痕） | WAL 正则不匹配 leveldb 结构化克隆格式（`status"<len>值"`）⇒ 修；pred_data post join 缺 child 键 ⇒ 补（均判据零改动） |

---

## 一、排他窗时间线（全案证据链）

| 时刻 | 事件 | 证据 |
|---|---|---|
| 15:17:29 | F21 窗前最后文件（`r9/badge/typecheck_web.txt`） | mtime 实测 |
| 15:33:44 | 本 subagent 第一次复验：F21 近 10min 零新文件 | 勘察输出 |
| 15:35~15:36 | 核 busy=0（`/session/status` 返回 `{}`）；CDP 锁空闲（`cdp_run.lock` 不存在）；五口 200（vite/cdp/api23334/核/桥） | 勘察输出 |
| 15:40:24 | 探针干跑：排他判据红先证两跑全过；F21 现场 1223 文件近 10min 新 0；WAL 可读（`000064.log`） | `b63b_dryrun`（本 subagent 会话输出） |
| 15:40:37 | 开跑前终验：busy=[] / f21 新 0 / 锁空闲 ⇒ EXCLUSIVE OK | 勘察输出 |
| 15:40:49 | 探针持锁启动 | 探针日志 |
| 15:41:38 | R1 轮前首查：**busy=2**（外来瞬时会话）→ 30s 后复查 | `excl_pre[1].tail` |
| 15:42:08 | R1 轮前复验通过（busy=0 ∧ f21_new=0）⇒ R1 开跑 | `excl_pre[1].tail` |
| 15:42:12~30 | R1 注入落核（needle_landed ✓）；3 子就绪（busy=3 ∧ blocks=3 ∧ pause=True） | `gate_samples_tail` |
| 15:42:47 | **R1 轮中污染检测：外来 busy ×1（`ses_eeab31efcffesGToxKulQfe4g2`）⇒ R1 标记污染轮** | `rounds[0].excl_mid` |
| 15:42:50.2 | R1 真实点击「终止」（按钮 found=True，坐标 (891.5, 689.2)；Δgov=24.2s；pre-click 3 块全 writing） | `click` / `pre_click_mb` |
| 15:42:51 | **点击后 ~0.8s：`GetHistory: brand-new session → confirmed-empty` REPLACE 清 store，`SUBAGENT block skipped` ×3** | 主日志 `.8.log` 窗口复核 |
| 15:43:40 | `F19 R4a: view delegation restore emitted`（重挂载补产） | 主日志 |
| 15:43:42 | R1 证据采集完毕（全判据数据落盘） | 探针日志 |
| **15:43:52** | **F21 r9/fix 批复活**（`r9/fix/red_startdev.txt`）——R1 点击后 63s | mtime 实测 |
| 15:44:38 | dev renderer 死（主日志末行；R1 完成后 56s）——F21 startdev 红→绿周期 | `.8.log` 末行 |
| 15:44:12~16:04 | R2/R3 轮前等待：f21_new 持续 2→10 个/10min（busy 多为 0，**阻塞项 = F21 文件**） | `excl_pre[2/3].tail` |
| 16:04:24 | R2/R3 各等待 600s 超时作废；探针收口、I8、释放锁 | 探针日志 |
| 16:06:14 | `r9/fix/bridge_restart_pre.json`——F21 重启桥 | mtime |
| 16:08 | 五口实测：vite/api23334/核 4096 **拒连**、CDP 9333 **超时**、桥 8770 200 | 勘察输出 |

---

## 二、R1（污染轮，单独归档）判据数字与现象

> **性质声明**：R1 点击窗检出外来 busy ×1（非零污染）⇒ 按协议**不并入干净判定**。以下数字仅为污染轮观测登记，不作 G1/预测判定。

### 2.1 判据数字（B6-3 同口径）

| 判据 | 数字 | B6-3 污染基线对照 |
|---|---|---|
| MB-1 半终止 ≤300ms | **首锚未出现**（watch 装载正常、基线缺席 ✓、观测发生性成立——15s+ 窗 `delStopFirst/subStopFirst` 恒 null、`subStoppingN` 恒 0） | B6-3：350/228/44.7ms（锚均出现） |
| MB-2 双计数器 | **未收敛**（15s 窗 running 恒 2；terminal=1 早现） | B6-3：8.812/5.743/未收敛 |
| 停留下限 5s | **12.585s 触发** | B6-3：7.564/2.045/14.985 |
| C1-3 停链 | **全静默**：短路锚 0 / P2 0 / P1 req 0 / done 0 / 核 cancel 0 / lifecycle 三子恒 running | B6-3：锚 1~3 条、P1 1~2 行 |
| MB-4 三面一致 | ✗（核非全 idle；协调器非全 failed/aborted；块 2 writing + 1 error） | B6-3：1/3 |
| MB-6 30s 零回退 | ✗（30 连续回退样本，running=2 滞留） | B6-3：2/3 |
| G4 子视图 | ✓ 进入 + 只读徽章 + 终态 chip（`chips=[]` 但 readonlyBadges=1；deleg_probe n=3） | B6-3：绿 |

### 2.2 块面演化（P 判定输入，污染轮登记）

| 块（role） | block_id（尾） | pre-click（Δgov=24.2s） | post（mb4） | failureReason |
|---|---|---|---|---|
| task1(nest-L1) | kk98m9qri | writing | **writing（卡）** | null |
| task2 | l0wkl431z | writing | **writing（卡）** | null |
| gov（Δ=24.2s>15s） | wvjsps72t | **writing**（未如 P1 预测在 15~20s 翻 error） | **error** | **null** |

- gov 建块 15:42:26.9（主日志 ref=`f20b63b-gov-ge0o5j` + WAL `createdAt 07:42:26.917Z` 双证）；pre-click 快照 ~15:42:48 时仍 writing，error 翻转发生在**点击之后**（15:42:48~15:43:20 之间，具体时刻秒级日志不可分辨——登记）。
- **WAL（P6 方向，污染轮）**：三块各**仅 1 版 = `writing`**（gov 的 store error 从未落盘）⇒ store-only 写与 B6-3c §二一致；且本轮停链未跑 ⇒ 亦无 failed/human_aborted 收口版。
- **ref 跨线复现**：l0wkl431z 行 `ref=task_ses_...cW7F4Ow2`（= task2 核 id）而 childSessionId 归 task2 自身——与 B6-3c §三数据点同族（不影响主键配对，登记）。

### 2.3 新发现（污染轮内实证，需干净窗复验）

1. **点击后 confirmed-empty REPLACE 竞态（B6-3c §五-4 缺陷链当场复现）**：点击 15:42:50.2 → 15:42:51 `GetHistory called` → `GetHistory: brand-new session (row exists, no mapping, no local messages) → confirmed-empty` → `SUBAGENT block skipped: no matching or fallback assistant message` ×3——活跃交换被误判空、REPLACE 清 store。15:43:40 R4a 补产恢复。
2. **停止面空转（新形态，区别于 B6-3 的一切形态）**：点击落点正确（按钮 found + 坐标）、看守干净、基线缺席——但**停止路径零日志**（短路锚/P2/P1/cancel/`Failed to interrupt` 全无）且 stopping 徽标永不出现。与 §2.3-1 时序咬合：REPLACE 清块 ⇒ `runningChildren` 空 ⇒ 停止循环 no-op（或点击处理与 REPLACE 竞态先后不可分辨——两腿登记，判腿需干净窗复验）。**若成立，此为比 B6-3 §六-2「部分缺员」更深的停止面缺口：全缺员。**
3. task1/task2 块 pre-click 均 writing（无提前 error/unknown）——近排他窗下 **B6-3 的 task2 提前 error 未复现**（污染轮方向性观察，P3 的「风暴致」分支方向，不作判定）。

---

## 三、R2/R3（未跑成）

轮前等待各 600s（15:43:42→15:53:55 / 15:53:57→16:04:24），逐 30s 复查：busy 大部分时刻为 0，**阻塞项 = F21 新文件持续**（2→10 个/10min 窗，r9/fix 批 red_startdev→typecheck_node→bridge_restart_pre 连续产件）。两轮按协议作废登记（`fail=轮前排他窗未恢复`），非场景失败。

---

## 四、六预测验证状态（B6-3c §六）

| # | 预测 | 干净判定 | 污染轮（R1）方向性观察（不作判定） |
|---|---|---|---|
| P1 | gov 块 error 不消失（Δ>15s 相位 15~20s 翻 error） | **当前不可判定**（0 干净轮） | Δ=24.2s 下 pre-click **未**在 15~20s 窗翻 error（仍 writing），error 落在点击后——**时相与预测有偏差**（D_div 未按 15s+5s 轮询相位如期可观测，或 pre-click 快照恰在其前）；error 终形态出现 ✓。偏差可能解释：哨兵轮询相位更长/「已见执行证据」条件迟满足/秒级日志不可分辨。**需干净窗判** |
| P2 | R2 相位（Δ<15s）gov 保持 writing 且 unknown 消失 | 当前不可判定（R2 未跑） | 本轮无 unknown 形态（但有一次 confirmed-empty→R4a 补产循环，若停链后发生可能产 unknown——未及观测） |
| P3 | task2 error 形态消失与否（判风暴致 vs 结构性） | **当前不可判定** | **task1/task2 pre-click 全 writing（未复现 B6-3 提前 error）**——「风暴/负载致」方向的首个正向数据点（污染：1 外来 busy、零 invalid 风暴行） |
| P4 | error/unknown 块 failureReason=null + P1 行缺员恒复现 | 当前不可判定 | gov error 块 failureReason=null ✓；P1 行 = 0 行（本轮停止循环整体未跑，缺员形态不同源） |
| P5 | 停链时延回落（外来 6~9→~0）但仍 >1.8s | 当前不可判定 | 停链未发生（0 行）——无可测时延 |
| P6 | error 块 Dexie 仅 writing 版 | 当前不可判定 | **WAL 实证：gov error 块仅 1 版 writing，error 未落盘** ✓ 方向一致 |

**小结**：六预测干净判定全部悬置；R1 污染轮给出 P3（正向数据点）/P6（直接实证）/P1（时相偏差待判）三条方向性观察。

---

## 五、归因对照（B6-3 污染轮 → B6-3b，未能完成干净分离）

| 层 | B6-3 判定 | B6-3b 现状 |
|---|---|---|
| F21 负载贡献 | R1/R2 时延放大 + R3 全链失败外因 | **未获干净样本分离**（窗关闭）；R1 仅 1 外来 busy + 零风暴行，但自身被标污染 |
| C1-3 结构性（预检腿 1~4s/子 + 确认尾 1.2~2.9s） | >1.8s 结构性超预算 | 本轮停链 0 行——**无法对照** |
| 产品缺陷（D_div/onError/restored/停止面） | 三族形态俱在 | R1 复现 confirmed-empty REPLACE 链 + gov store-only error + failureReason=null + **新增「停止面全空转」候选形态**（§2.3-2） |

**G1 判定（本批权威口径）**：**当前不可判定**——排他窗复验未获得干净样本；探针机械 verdict 的「红」仅指 MB-5 轮数不足，不构成 G1 干净判红。判绿归属线（≤2s 绿 / 2~3s 呈报 / >3s 红）在干净轮产出前不适用。

---

## 六、I7 器械自检 / I8 红先证两跑

| 类 | 项 | 结果 |
|---|---|---|
| I7 进程类 | 四端口 owner 双栈去重 + 双健康（15:41:38） | PASS（renderer 30588 / cdp 23196 / core 8412 / bridge 3160；healthz/health 200） |
| I7 端口对账 | runtime_ports.json（13:27 版）vs 实探 | 全 200 一致（开跑前） |
| I7 DOM 类 | 就绪门尾样本 delegatedItems=3 ∧ 我方块=3 ∧ 暂停钮 True（R1） | PASS |
| I7 注入类 | needle 核侧可检索（persist_gate） | PASS |
| I7 reload 类 | timeOrigin 点击前后不变（R1） | PASS |
| I7 观测发生性 | watch 装载时间戳/读取序贯推进、MB-2 采样 60+ 拍、日志窗增量 2556 行复核 | 观测确实发生 ⇒ 「无锚/未收敛」为真观测非器械缺失 |
| I8 MB-1/MB-2/C1-3/停留 | RED 全 PASS（沿用 B6-3 四案，样本不变） | GREEN 无干净样本可跑（0 干净轮）——正向判定悬置 |
| **I8 excl-kernel-busy-zero（新增）** | RED：非零 busy 样本喂反事实 → AssertionError ✓；GREEN：空集/自建豁免 → 过 | **判据有效（RED✓+GREEN✓）** |
| **I8 excl-f21-quiet-10min（新增）** | RED：窗口内新文件样本 → AssertionError ✓；GREEN：空集/窗口外旧文件 → 过 | **判据有效（RED✓+GREEN✓）** |

---

## 七、复算命令

```powershell
# 全案证据读取
python -X utf8 -c "import json; d=json.load(open(r'D:\eureka_agent\test_reports\f20_live\wave\b63b_20261007_154049.json',encoding='utf-8')); print(d['verdict']); print(d['excl_pre']); print(d['polluted_rounds'], d['clean_rounds'])"

# R1 污染轮判据/预测数据
python -X utf8 -c "import json; d=json.load(open(r'...\b63b_20261007_154049.json',encoding='utf-8')); r=d['rounds'][0]; print(r['excl_mid'], r['mb1'], r['mb2'], r['c1_3'], r['pred_data'], r['mb4'])"

# 停链静默复核（主日志 R1 点击窗 15:42:40~15:43:59，2556 行中 stop 族 = 0；
# confirmed-empty + SUBAGENT skipped ×3 在 15:42:51）
#   %APPDATA%\cherrystudioDev\logs\app.2026-10-07.8.log
#   grep: 'F20 C1-3 stop short-circuit' / 'P1 governance child interrupt' / 'P2 stopGovernanceChild'
#        / 'GetHistory: brand-new session' / 'SUBAGENT block skipped' / 'F19 R4a: view delegation restore'

# WAL 版本序列（gov error 块仅 writing 单版）
#   %APPDATA%\cherrystudioDev\IndexedDB\http_127.0.0.1_5173.indexeddb.leveldb\000064.log
#   块 id：blk_subagent_session_1791358946898_wvjsps72t（gov）/ ...941794_l0wkl431z（task2）/ ...942580_kk98m9qri（task1）
#   格式：status"<len字节>writing"（leveldb 结构化克隆，键无引号无冒号）

# F21 复活时间线
#   Get-ChildItem D:\eureka_agent\test_reports\f21 -Recurse -File | ? { $_.LastWriteTime -gt '2026-10-07 15:40' } | sort LastWriteTime

# 排他判据红先证复跑（纯函数层，零实机依赖）
#   干跑脚本见本 subagent 会话（kernel_excl_ok / f21_quiet 两跑样本见 §六）
```

---

## 八、未闭合项（显式，不沉默）

1. **排他窗复验本体未完成（最高优先）**：0/3 干净轮。复验前置条件（全部满足才可重跑 `w6_p1p2_b63b.py --rounds 1,2,3`）：F21 活动批结束且 ≥10min 无新文件 ∧ 核 busy=0 ∧ dev 实例重建（五口全 200 + `runtime_ports.json` 对账——**注意 16:06 后 dev 被拆，实例 pid/身份会变**）∧ CDP 锁空闲。探针已含轮前/轮中排他检查与污染分流，直接复用。
2. **「停止面全空转」新形态定罪**（§2.3-2）：点击 → confirmed-empty REPLACE 清块 → runningChildren 空 → 停止循环 no-op（或竞态先后不可分辨）——两腿均需干净窗复验 + 渲染层插桩判腿（info/debug 不落主日志，B6-3c §八-1 同缺口）。若成立 ⇒ B6-3c §七 F-5/F-7 修复候选的直接实证。
3. **P1 时相偏差**：Δgov=24.2s 下 pre-click 仍 writing、error 落在点击后——D_div 15s+5s 相位预测与实测有偏（污染轮，不可判）。
4. R1 遗留 3 个核子会话（sleep 600）在核被 F21 重启时清除（核会话 busy 态不持久）——无需清理动作，登记。
5. 本批 2 处器械修正（WAL 正则 / pred join）已回写探针 `w6_p1p2_b63b.py`（判据零改动）；`.trae/specs/` F20 tasks/note 台账回填在主线程边界，本 subagent 未触碰。

---

## 九、证据清单

| 件 | 路径 |
|---|---|
| 全案 JSON（I7/I8/R1 全量/排他检查/预测汇总） | `test_reports/f20_live/wave/b63b_20261007_154049.json` |
| 逐轮 JSON | `test_reports/f20_live/wave/b63b_r{1,2,3}_20261007_154049.json` |
| 探针（B6-3b 增量版；判据零改动） | `test_reports/f20_live/wave/w6_p1p2_b63b.py` |
| 探针基底（B6-3 修订版，原文未动） | `test_reports/f20_live/wave/w6_p1p2.py` |
| 主日志（R1 窗 + renderer 死亡末行 15:44:38） | `%APPDATA%\cherrystudioDev\logs\app.2026-10-07.8.log` |
| WAL（三块单版 writing） | `%APPDATA%\cherrystudioDev\IndexedDB\http_127.0.0.1_5173.indexeddb.leveldb\000064.log` |
| F21 复活证据 | `test_reports/f21/r9/fix/**`（15:43:52 起，mtime 序） |
| CDP 锁 | 已按协议释放（owner=f20_b63b_exclusive，16:04:24） |
