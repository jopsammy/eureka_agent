# f38-b · W47 · v2 器械（并行重建）— V2_INSTRUMENT_W47

> **角色 / 性质**：叶 · 器械修复。本文件只记录 **v2 器械** 的构建、红先证与修复前后对照；**不闭合 G3/G4/G5**，**不改冻结判据**，**不宣称策略有效 / 产品可用 / 真实九成 / causal**。claim 上限 = `model-conditional`（器械与对照），核心效应对照 = `instrument-only（受声明的崩溃模型约束）`。
> **写面**：本文件 + `modules/模块14_崔判官系统/bench/f38b/v2/**` + `test_reports/f38/f38b_w47_v2/**`。其余只读。
> **冻结物只读核验**：`execution/E2/J_FROZEN.md` 的 `body_sha256` 复算 = `sha256:4d78a70f…de571`，与冻结自述**逐字一致** ⇒ 未改动。`PREREG_ENGINEERING.md` / `PREREG_THEORY.md` / `GROUP_CONTRACT.md` 未写。旧判据代码**保留可用**（未删）。
> **三值纪律**：`已证实` = 有代码/复算直接支撑；`推断` = 有方法+证据非直接钉死；`不可判定` = 缺数据/需裁决。

---

## §1 一句话结论

**v2 器械可用**：三处缺陷各有一组 RED/GREEN 红先证（7/7 pair_ok），且在真实 trace 上复算——
旧 oracle d1 `.8298` 对应新 `P(L≤1)=1.0`、旧 front d1 `.8298` 却只有新 `P(L≤1)=.3085`（缺陷 #1 暴露）；
重索引把 close d1 从 `.1064` 拉到 `.4894`（缺陷 #2 暴露）；
风险条件化崩溃下 danger-front 相对 uniform 的 `P(L≤1)` 随危险档单调上升（W40b S3：low `+.044` → medium `+.131` → high `+.178`），而均匀崩溃下该优势消失/反转（缺陷 #3 的核心效应**在受声明崩溃模型下显现**，但**不是产品结论**）。

---

## §2 为什么改（W45 复核确证的三处器械缺陷）

| # | 缺陷 | 旧做法 | 证据（W45） |
|---|---|---|---|
| 1 | 度量是「存在性」非「丢失量」 | `coverage@loss(d)` 只问「d 窗内有无严格更早安全点」，丢弃窗内位置 ⇒ 丢 1 写步与丢 41 写步同分 | `PLAN_AUDIT_W45 §A1/A3`；旧 oracle `.8298` 是画布结构上限 |
| 2 | 空窗断档 | 15 个 0 写步空窗被过滤，`window_index` 断档（gap2×2 / gap3×4）⇒ `d_w` 虚高 | `PLAN_AUDIT_W45 §A1`；v2 `gap_report` 复现（§4.2） |
| 3 | 灾点定义退化 | 每个 `tool_event` 都当灾点 ⇒ 标签恒 1、`H(y)=0`，q 不可评估 | `PLAN_AUDIT_W45 §A2`；注入是固定网格、非风险条件化 |

修复只针对**器械**；冻结的 `J` / `PREREG` / `GROUP_CONTRACT` 的判据、阈值、停止规则**一律不动**。

---

## §3 改了什么（`modules/模块14_崔判官系统/bench/f38b/v2/`）

新目录、不改原文件。纯 std-lib、离线、seeded、无 I/O 副作用（除写 `test_reports/.../f38b_w47_v2/`）。

| 文件 | 职责 | 关键定义 |
|---|---|---|
| `loss_metric.py` | 缺陷 #1：丢失工作量度量 | `L = crash.seq − nearest_earlier_safe.seq`（同会话、写步单位）；两种口径：`CALIBER_SESSION_START`（无安全点→回退会话起点，`L=crash.seq−(start−1)`）与 `CALIBER_CEILING`（`L=L_CEILING`，永不 ≤ 有限 d）；指标 `P(L≤d)` |
| `reindex.py` | 缺陷 #2：有工作量窗重索引 | `workload_reindex`：非空窗取 0..n−1 工作序号；空窗**0 距离**；`window_distance_old` vs `window_distance_new`；`gap_report` |
| `crash_model.py` | 缺陷 #3：风险条件化崩溃 | 三档危险结构 `low/medium/high`（`TIER_PARAMS` 可调）；`hazard(features,tier)` 只读**可观测特征**（窗内位置 / 窗大小 / logical bytes / 大写入连续段）；`Y_phys`（真灾）与 `Y_proxy`（审计信号，精度/召回<1 by construction）分离；放置策略（uniform / danger_front / front / close）**只接 features，不接灾点真值**（`LeakGuard`） |
| `trace_source.py` | 真实 trace 装载 | `load_w15_pooled`（W15 pooled S2：35 窗/20 有工作量/15 空/94 点/10 会话，**逐字复现 W45 画布**）、`load_w40b`（window_keys 含空窗 + per-case step_trace） |
| `compare.py` | 三块对照 | 旧存在性指标（忠实复制 `_w16_ind`）vs 新 `P(L≤d)`；重索引前后；风险崩溃 uniform vs danger-front（含 dense 窗 ≥3 分层） |
| `selftest_v2.py` | 红先证两跑 | 7 条判据各一对 RED（断言必抛）/ GREEN（必过） |
| `run_all.py` | 驱动器 | 代码级 watchdog（Timer + `interrupt_main`）+ 分块 monotonic deadline + `finally` 落 partial 证据 |

---

## §4 红先证两跑（每条至少一对 RED/GREEN；RED 必抛 `AssertionError`）

产物：`test_reports/f38/f38b_w47_v2/selftest_results.json`（`all_pairs_ok = true`）。

| # | 判据 | GREEN | RED（必须抛断言） | pair_ok |
|---|---|---|---|---|
| C1 | 丢失量而非存在性（L 量级） | L(seq42)=41、L(seq2)=1、P(L≤1)=0.5 | 「远灾点坍缩为 L=1」→ AssertionError | ✅ |
| C2 | 两种口径（会话起点回退 / 无安全点上限） | 首步 `L=1`；ceiling `=L_CEILING`、`P(L≤12)=0` | 「回退==上限」→ AssertionError | ✅ |
| C3 | 空窗 0 距离重索引 | 窗 1,(空2),3：旧 dist 2、新 dist 1 | 「空窗仍膨胀距离 (new==2)」→ AssertionError | ✅ |
| C4 | 风险条件化 hazard 单调 | 尾+大+连续段步 hazard ≥ 早+小步；high 档 > low 档 | 「早小步比尾大步更危险」→ AssertionError | ✅ |
| C5 | `Y_phys` 非退化标签 | 崩溃稀疏（rate<0.5）、多数 seed 非全 1、尾/大步崩率 > 早/小步 | 「每个 tool_event 都是灾点」→ AssertionError | ✅ |
| C6 | 旧/新度量可区分 | 存在性 2/2 覆盖 vs 量级 P(L≤1)=1/2 | 「旧存在性已能区分量级」→ AssertionError | ✅ |
| C7 | 放置不读真值（leak guard） | 仅传 features 正常放置 | 传 `CrashSet` → AssertionError | ✅ |

**已证实**：7/7 对的 RED 实际抛出断言、GREEN 实际通过 ⇒ 新判据非恒真。

---

## §5 关键对照数字（真实 trace）

### 5.1 旧度量（存在性，d=窗）vs 新度量（`P(L≤d)`，d=写步）— 同一批窗

数据 = W15 pooled S2 画布（35 窗含 15 空 / 20 有工作量 / 94 点 / 10 会话；与 W45 逐字一致）。同一安全点放置、同一灾点集（S2 写步画布）。

| 放置 | 旧 d1 | 旧 d3 | 旧 d6 | 旧 d12 | 新 P(L≤1) | P(L≤3) | P(L≤6) | P(L≤12) | 新 meanL |
|---|---|---|---|---|---|---|---|---|---|
| oracle_full（每写步都打点） | .8298 | .8936 | .8936 | .8936 | **1.0000** | 1.0000 | 1.0000 | 1.0000 | 1.00 |
| close（窗尾） | .1064 | .4894 | .4894 | .4894 | .2128 | .5426 | .9362 | 1.0000 | 3.57 |
| front（窗首） | .8298 | .8936 | .8936 | .8936 | **.3085** | .6170 | .9468 | 1.0000 | 3.14 |
| uniform（1/窗随机） | .5638 | .7128 | .7128 | .7128 | .3085 | .7553 | .9468 | 1.0000 | 2.70 |

**已证实（缺陷 #1）**：旧 `oracle d1=.8298` 与旧 `front d1=.8298` 在新度量下分别变成 `P(L≤1)=1.0` 与 `P(L≤1)=.3085`。即旧度量的「覆盖」并不等价于「低丢失」：窗首放置看似 83% 覆盖，实际只有 31% 的灾点能在 1 写步内恢复；oracle 的 83% 是「窗号断档/窗首」造成的存在性缺口，真实丢失恒为 1 写步。

### 5.2 重索引前后（同一侧放置）

| 放置 | 旧 window_index d1 | 旧 d2 | 重索引后 d1 | 重索引后 d2 |
|---|---|---|---|---|
| close（窗尾） | .1064 | .2340 | **.4894** | .4894 |
| front（窗首） | .8298 | .8511 | **.8936** | .8936 |

**已证实（缺陷 #2）**：同一 close 放置，d1 覆盖从 `.1064` → `.4894`。差值来自空窗断档（`26wurrzf` 窗 1↔3 旧距 2、`2nbylwjg`/`3aczczkg`/`i7dujy2r`/`36lphfjy` 旧距 3）被重索引压平为工作窗相邻距离 1（`gap_report` 复现 gap2×2 / gap3×4）。⇒ 旧 `d_w` 确实虚高。

### 5.3 风险条件化崩溃：uniform vs danger-front（核心效应）

同一崩溃集配对评估两放置（各 1 点/工作窗）；种子固定 `0..39`，共 40 种子/会话；`P(L≤1)` 与 meanL 为跨种子/会话池化。

**W40b S3（信号最清晰）**

| 崩溃模式·危险档 | P(L≤1) uniform | P(L≤1) danger | gap(d1) | meanL gap（uni−danger） | dense 窗 gap(d1) |
|---|---|---|---|---|---|
| uniform_crash · high（对照） | .3968 | .3492 | **−.0476** | −.2540 | −.1053 |
| risk_conditioned · low | .4313 | .4750 | +.0437 | −.0375 | +.0119 |
| risk_conditioned · medium | .4271 | .5578 | **+.1307** | +.2563 | +.1398 |
| risk_conditioned · high | .4486 | .6270 | **+.1784** | +.3459 | +.2432 |

**W15 pooled S2（主数据；多为 1–2 步稀疏窗，效应被摊薄）**

| 模式·档 | gap(d1) | meanL gap |
|---|---|---|
| uniform_crash · high（对照） | −.0890 | −.3252 |
| risk_conditioned · medium | +.0688 | +.0324 |
| risk_conditioned · high | +.0848 | +.0855 |

**W40b S2k3**：risk_conditioned high `gap(d1)=+.0355`、meanL gap `+.0769`；uniform_crash high `gap(d1)=−.0789`。

**已证实（缺陷 #3 核心效应 · instrument-only）**：
- 在**风险条件化**崩溃下，danger-front 优于 uniform，且优势**随危险档单调上升**（S3：`+.044 → +.131 → +.178`；dense 窗 `+.012 → +.140 → +.243`）。
- 在**均匀崩溃对照**下，该优势**消失或反转**（S3 high `−.048`；W15 high `−.089`）。⇒ 器械能区分「放置确实重要」与「放置不重要」，不是恒偏向 danger-front。
- **限定**：崩溃由我们声明的 `crash_model`（可调参数）生成，属**模型/器械**证据；**不**等于真实生产环境中放置重要性的量级，**不**构成 causal。
- **`Y_phys` vs `Y_proxy` 分离已证实**：S3 risk high 下 proxy precision `.463` / recall `.580`，二者不同 ⇒ 审计信号不能直接当灾点真值（旧缺陷 #3 的反面）。

---

## §6 旧数字的「可引用 / 须标注 / 须撤回」清单

> 原则：**可引用** = 与缺陷度量无关的结构/定义性事实；**须标注** = 作为「存在性口径」仍成立但不得当「丢失量/恢复概率」；**须撤回** = 把旧存在性数字当丢失量/全canvas/信息上限的表述。

### 6.1 可引用（结构性事实，v2 已独立复算一致）
- 画布结构：S2 池 35 窗 / 20 有工作量 / 15 空窗 / 94 写步点 / 10 会话（`trace_source` 复现）。
- 会话内 `seq` 逐写连续（写步距离 == seq 差）——L 以写步计的前提。
- 空窗断档事实（gap2×2 / gap3×4）——`reindex.gap_report` 复现。
- `d_w` 每窗写步数分布、case_mix、所有画布点皆为写步。

### 6.2 须标注（保留数字，但必须带口径）
- 旧 coverage 点估计 `.8298 / .1064 / .5532 / .7340` 及同密度效应量：**仅在「存在性 · d 以 window_index 计 · 仅 20 个非空窗 · 灾点=全部 tool_event」口径下成立**；不得读作「丢失 1 步内恢复的概率」。
- 旧 `oracle d1=.8298`「画布结构上限」：须标注为**存在性口径 + 空窗断档伪影**；新度量下 oracle 为 `P(L≤1)=1.0`。
- 「稀疏不免费（sparse not free）」：须标注为**随机放置**结论（W45 F4）；窗首确定性稀疏在旧画布接近上限，新度量下 front `P(L≤1)=.3085` 说明其并非低丢失。
- 同密度 `oracle_k − random` 效应（k1 `+.2766` 等）：须标注为**存在性、window 单位**、且依赖被删空的 15 窗。

### 6.3 须撤回（口径错误，不得再作结论）
- 「`coverage@loss(d)` 是丢失/恢复概率」或「83% at d=1 = 83% 灾点可在 1 步内恢复」——**撤回**（缺陷 #1）。
- 「94 点是完整画布 / 分母无偏」——**撤回**（15 个空窗被丢，缺陷 #2）。
- 「oracle .8298 是信息/密度上限」——**撤回**（是画布+断档+存在性伪影；新度量 oracle=1.0）。
- 「q/S4 只是被 BLOCKED、仍有潜力」——**撤回为 `UNDECIDABLE`**（旧画布标签恒 1；v2 虽给出非退化 `Y_phys`，但旧 canvas 上仍无 q 信号，不能当作「已可识别」）。
- 任何「Go / 达标 / 九成」建立在上述存在性数字上的表述——**撤回**（仍受 `J` 冻结与 `d*` 未定约束）。

---

## §7 自查（为什么不伪闭合）

- **未动冻结物**：`J_FROZEN` body hash 复算一致；`PREREG_*` / `GROUP_CONTRACT` 未写；旧判据代码保留。
- **红先证**：7 条新判据均有 RED（实抛断言）+ GREEN（实过），非恒真。
- **器械自检**：画布 35/20/15/94/10 与 W45 逐字一致；`seq` 连续性已核；`gap_report` 复现断档；W40b 空窗元数据可 join。
- **不把模型当产品**：核心效应明确标 `instrument-only`，并给出 `uniform_crash` 反针对照证明器械可区分而非恒真。
- **三值**：结构性复算=已证实；核心效应=已证实（受模型）；真实生产量级 / causal / 九成=**不可判定/未闭合**。
- **资源/时限**：纯离线读 JSONL，无实例/端口/核桥/Cherry；代码级 watchdog + 分块 deadline（默认 240s，实测整轮 < 1s）；种子固定 `0..99` 区间内 `0..39`。

### 复算命令（offline）
```powershell
cd D:\eureka_agent
$env:PYTHONIOENCODING="utf-8"
python -c "import sys,importlib; sys.path.insert(0,r'D:\eureka_agent'); \
 m=importlib.import_module('modules.模块14_崔判官系统.bench.f38b.v2.run_all'); \
 print(m.main(['--base',r'D:\eureka_agent\test_reports\f38','--out',r'D:\eureka_agent\test_reports\f38\f38b_w47_v2','--seeds','40']))"
```
产物：`test_reports/f38/f38b_w47_v2/{v2_report.json, selftest_results.json, V2_SUMMARY.md}`。

---

## §8 未闭合项 / 回退点 / 三值

| 项 | 三值 | 解锁条件 |
|---|---|---|
| v2 器械可用性（三缺陷修复 + 红先证） | **已证实**（instrument） | — |
| 旧 vs 新度量差异（#1） | **已证实** | — |
| 重索引差异（#2） | **已证实** | — |
| 风险崩溃下放置核心效应（#3） | **已证实（受声明崩溃模型约束，instrument-only）** | 真实风险标签 / 生产 trace 才能升 `model-conditional→production` |
| 崩溃模型参数的现实性 | **不可判定** | 需自然失败标签 / 人类语义裁定 |
| 真实每步自然故障概率 / 对自然失败的 AUC | **不可判定** | 语料无自然失败标签 |
| 是否把 v2 立为正式判据 / 替换 J 口径 | **未闭合（需人类 [V]）** | 新 episode + 人类批 + 新旧并列（不改 J body） |
| V9-holdout / 更大 n 复跑 | **未执行** | 同协议复跑 |

**回退点**：删除 `bench/f38b/v2/` 与 `test_reports/f38/f38b_w47_v2/` 即回到 W45 状态；旧判据与冻结文件未受影响。

---

## §9 台账（task_id）

| 角色 | subagent_type | task_id（逐字，来自 `task` 工具返回） | 状态 |
|---|---|---|---|
| W47 v2 器械修复（本叶） | general（叶） | **当前不可判定**（本会话不可见自身 `task_id`，由拉起方从 `task` 工具返回结果捕获；不编造） | 已交付，不宣称闭合 |

> 本文件为器械证据，**不闭合 G3/G4/G5**，不替代 `current-note`，不声明「新度量更好」已冻结。
