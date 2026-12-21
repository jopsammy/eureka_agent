# f38-b W3 · 独立复核报告（独立复核叶 · 只读批判性核对）

> **角色**：独立复核叶（独立会话 / 独立上下文）。**不做**实现、修复、结论建议、裁定、宣称闭合。
> **对象**：`D:\eureka_agent\test_reports\f38\f38b_w3_smoke_20261124T142500Z\`
> **写面**：本文件（唯一）。未改 `.trae/**`、`modules/**`、`public/**`、`current-note.md`、未调用 `question`。
> **claim 上限**：本报告只对"被复核产物是否自洽 / 是否有区分力 / 自检是否成立 / 红线是否被违反"给出独立判断，**不**构成产品结论 / G3 / 策略有效 / 九成 / causal。
> **生成时间（UTC）**：2026-11-24T14:20:50Z

---

## §0 召回记录（三项纪律逐节点点名；未点名 = 未召回）

> 我是谁：**独立复核叶**（上级链显式指定为叶；按 lelouch 点名锚定，**不得升格中层**，不建代表、不主持协商、不裁定、不宣称闭合）。本任务未向下委派；若下派须逐字传递强制召回块。

| 节点 | ① 翁法罗斯之环（M4-ringofamphoreus） | ② 石心十人（TSL = cross-branch-coordination） | ③ lelouch（G0-zero-mask-meta-discipline-ritual） | 产物 / 证据落点 |
|---|---|---|---|---|
| N1 启动/读入 | 我是独立复核叶（非父中层、非代表）；只读被复核物 + 只写自身唯一写面 | 卡 4（只读供料/复核叶）：I-1 锚点先行（J_FROZEN / GROUP_CONTRACT / REPLAY_SOURCE_SURVEY）；无涉争面、无停手需求 | 叶角色：本节点=判闭合/接口/验收；"自己写的/自己算的不算独立验证"⇒ 故对报告数字做**从零重算**而非调用被复核函数 | 本文件头部 + §1 依据条款 |
| N2 独立重算 | §四节点 4：只读复算，不代他叶表态、不自闭合 | 卡 4：证据带路径；不改 trace/产品 | 叶：多来源核对 → 先复算再判定 | §2 / §3 |
| N3 区分力/自检/红线判定 | §四节点 5：给判据与三值；**不宣称 G3/闭合** | 卡 4：逐条给判据；I-5 不明项显式保留（git 不可用处标"不可判定"） | 叶：结论请求 group lead 独立复核 | §4 / §5 / §6 |
| N4 成文收口 | §四节点 6「交回」：不宣称 G2–G7、不宣称全局闭合 | I-7 各锚其锚；不越级 | 叶：交付物 + 证据 + 未闭合项 + 回退点 | §7 / §8 |

---

## §1 依据条款（只读）

- 冻结目标函数：`.trae/specs/f38-b-cui-strategy-search/execution/E2/J_FROZEN.md`（freeze `J-FROZEN-f38b-20261124`，冻结 UTC `2026-11-24T13:54:53Z`，`body_sha256=sha256:4d78a70f...de571`）
- 组级契约：`execution/GROUP_CONTRACT.md`（§4 trace 契约、§5 对照硬判据、§6 灾类、§7 证据纪律）
- 回放源勘察：`execution/E3/REPLAY_SOURCE_SURVEY.md`（`REPLAY_SOURCE_PARTIAL`）
- 运行器：`modules/模块14_崔判官系统/bench/f38b/smoke_outcome.py`
- 实验台：`bench/f38b/{bench,arms,inject,fixture,trace_loader,oracle_arms}.py`
- 产品接线：`modules/模块14_崔判官系统/cui/{strategy_arms,producer}.py`
- 运行证据：`test_reports/f38/f38b_w3_smoke_20261124T142500Z/{report/*,adapter/**}`

复算方法：用独立 Python（3.13.5）**从零重实现** fixture / S0·S2·S3·oracle·random 决策 / 5 类注入 / `C_d=A_d·B_d` 口径 / **自写 Wilson 公式** / **自写配对 bootstrap**，再与 `report.json` 逐项比对；另对 `fixture_trace.jsonl` 与 `fixture.build_fixture_records()` 做字节比对、对 `J_FROZEN.md` 做 body SHA 复算。

---

## §2 Q1｜数字复算（结论：**一致**）

独立重算与 `report.json` 逐项比对结果：**100/100 单元全一致**，**0 处不一致**。

| 复算项 | 比对基数 | 结果 |
|---|---|---|
| `coverage@loss` 点估计（=C/n） | 5 臂 × 4 档 d × 5 灾 = 100 | 一致（≤1e-6） |
| Wilson 95% 下界（自写公式，z=1.959964） | 100 | 一致（≤1e-5） |
| `false_protection`（逐试验 mean） | 100 | 一致（≤1e-5） |
| `A/B/C` 计数 | 100 | 一致 |
| 配对 bootstrap 95% CI（Δ oracle−random / −S0，2000 次，seed=20261124） | 4 档 × 5 灾 × 2 对比 = 40 | 一致（≤1e-5） |
| `density`（额外点/窗口）臂级 | 5 | 一致（S0/S2/S3/random=0.0，oracle=3.1667） |
| `cost`（bytes/窗口）臂级 | 5 | 一致（S0/S2/oracle=32.0，S3/random=21.3333） |

**配对口径核对**：bootstrap 重采样单位 = 同一 (arm 对) 下按 **`(inject_seq, seed)` 配对的逐试验 `C` 差**（同一 trace 内 7×3=21 个配对）。我的独立实现给出与报告完全相同的 CI（如 d=1/crash：Δ(o−r)=0.5238，CI=[0.285714,0.714286]；Δ(o−s0)=0，CI=[0.0,0.0]）。**方法匹配**。**注意**：全部 21 个"试验"共享**同一确定性 fixture trace**，"同 trace"是常量、仅 (inject_seq, seed) 变化 ⇒ 该 CI 是**单 trace 内跨灾点/种子**的方差，**不是**跨独立 trace 的统计推断。

代表行（报告值 / 复算值）：

| 单元 | 报告 coverage / Wilson / fp | 复算 coverage / Wilson / fp | 一致 |
|---|---|---|---|
| S0,d1,crash | 1.0 / 0.845361 / 0.309524 | 1.0 / 0.845361 / 0.309524 | ✔ |
| S0,d1,write_interrupt | 1.0 / 0.845361 / 0.0 | 1.0 / 0.845361 / 0.0 | ✔ |
| S2,d1,crash | 0.0 / 0.0 / 0.0 | 0.0 / 0.0 / 0.0 | ✔ |
| S3,d1,crash | 0.47619 / 0.28344 / 0.134921 | 0.47619 / 0.28344 / 0.134921 | ✔ |
| oracle,d1,crash | 1.0 / 0.845361 / 0.262857 | 1.0 / 0.845361 / 0.262857 | ✔ |
| random,d10,event_loss | 0.619048 / 0.408787 / 0.0 | 0.619048 / 0.408787 / 0.0 | ✔ |

**Q1 三值：一致（已闭合：数字层面可复算且相等）。** 数字本身**没有算错**；问题在指标/夹具的**区分力**（见 Q2）。

---

## §3 Q2｜实验台区分力（关键）

### Q2-a　原理上能否区分 S0 与 oracle —— **不能（NO）**

推导（window-close 打点 + d≥1 下的 coverage 上界）：

1. 该 fixture 共 6 窗口（2 会话 ×3），**每个窗口含 1 个成功可逆写**（step1：`reversible=True, bytes=32`）。
2. S0 = 每窗口 1 个 `window_close` 决策，`emit=window.has_success_write()` ⇒ 6 个决策**全部 counted**。
3. 对任一次注入，设灾窗全局序号为 `w_f`（本 fixture 由 `inject_seq∈{9,11,13,15,17,19,21}` 映射到 `w_f∈{2,3,4,5}`）。取**紧邻的前一窗口**（序号 `w_f−1`）的 window-close 点：
   - `within_d`：`w_f − (w_f−1) = 1 ≤ d`（d≥1 恒成立）；
   - `before`：`w_f−1 < w_f` 恒成立；
   - counted&verified：成立（前一窗口有成功写）；
   ⇒ **`A_d ≡ 1`**。
4. 该前窗点位于 `inject_seq` **之前**，而各灾类只作用于 `seq ≥ inject_seq`（crash）或其目标窗/目标点；前窗点不被摧毁 ⇒ **`B_d ≡ 1`** ⇒ **`C_d ≡ 1`**。
5. 我的独立重算验证：**S0 在全部 inject_seq × seed × d∈{1,2,5,10} × 5 灾上 coverage 恒 = 1.0**（`S0 coverage==1 for every ... : True`）。
6. oracle（全密度 + 预灾安全点）同样 = 1.0。⇒ **S0 与 oracle 同处天花板 1.0，Δcoverage=0，CI=[0,0]**，主覆盖轴**无任何区分力**。

**理论结论**：在「每窗恰好 1 个 counted window-close + d≥1」下，coverage@loss 的理论上界 1.0 **被 S0 直接命中**（饱和 / ceiling）。任何同样触顶的臂都无法被该指标区分——这是**指标头寸（headroom）为零**的问题，不是"S0 恰好不差"。

### Q2-b　S2 = 0 是否为 k=3 与注入相位的构造性伪影 —— **是（k=3 构造性伪影；注入相位不是主因）**

- S2 每窗按 `k=3` 计数、到第 3 个 tool event 打点并清零。每窗恰 4 步、顺序 `[写(成功), 写(被拒), read, bash]`。`k=3` ⇒ 决策落在**第 3 步 = read**（`seq∈{3,7,11,15,19,23}`），`emit=has_success_write(read)=False` ⇒ 6 个 S2 决策**全部 not counted** ⇒ `A=0 ⇒ coverage=0`。
- 我的独立反事实：**k=1 ⇒ counted=6（非零）**；k=2 / k=4 仍为 0（因仅 step1 是成功写，k≠1 对齐不到它）。即 **S2=0 是"k=3 对齐到非写步 + 每窗仅 step1 有成功写 + S2 采用步级 emit"三者叠加的构造性伪影**。
- 注入相位**不是**成因：S2 在**全部** 7 个 inject_seq、3 个 seed、4 档 d、5 类灾下 coverage 恒 0（与注入点无关）。

### Q2-c　若夹具无区分力，最小修法（只描述，不改代码）

- **指标层**：把"前窗前一点即算覆盖"这条 trivial 逃逸堵掉——coverage 的"安全点"须在**同灾窗内 & 严格早于注入 seq**（或改为**步级距离 d**、或 d=0 允许并令"上一窗 close"不计入），使 window-existence 不再被"上一窗 close"无条件满足。
- **夹具层（最小）**：引入**至少 1 个无成功写的窗口**（使 S0 的 window-close 不再恒 counted）并让失败/成功写分布**跨窗非齐次**，制造 S0 的覆盖缺口；同时**打散成功写的位置**（不止 step1），使 S2 的 k=3 不必然落在非写步。
- 二者其一即可恢复 headroom；只改一处（指标或夹具）即可让 oracle（全密度 + 预灾点）有机会严格优于 S0。

> **额外发现（仪器缺陷）**：`random`（阴性对照）与 `S3`（随机臂）在 `arm_random`/`arm_s3` 中用**同一 `random.Random(seed)` + 同一 target(=len(S2)) + 同一 `rng.sample`** ⇒ 二者**决策点逐字相同**（我实测 `identical: True`），仅 `propensity` 标签不同。故 `random` 并非 S3 之外的独立阴性对照，`random` 提供的"对照"对 S3 是**退化/自指**的。报告表中 S3 与 random 的 coverage/fp/fidelity/cost **逐行全等**即此因。

**Q2 三值：失败（实验台在此 fixture 上无区分力；oracle 未严格优于 S0，Δ=0 CI[0,0]）。**

---

## §3.1 补充：注入是否只"计数"不"观测"—— 从原始行判断

对 4/5 臂，**5 类灾在 `(coverage, fidelity, false_protection)` 三元签名上是真的不同的**（原始单元行，非汇总）：

- S0：3 种签名（crash fp=0.3095 / storage·silent fp=0.1667 / write_interrupt·event_loss fp=0.0, fid=0.8333）
- S3 与 random：各 12 种签名；oracle：4 种签名
- S2：仅 1 种签名（因其 counted=0，注入无点可毁）

**但**：**主覆盖轴 `coverage` 对 5 类灾完全不变**（全部 (臂,d) 上 coverage 跨灾不变，实测 `invariant across 5 disasters: True`）。即注入的可观测差异**只体现在 fid/fp 次要指标**，**不体现在 `C_d`/coverage**。这与 Q2 的"主指标无响应力"互相印证。

---

## §4 Q3｜器械自检是否真正成立

| 判据 | 值（证据） | 自洽? |
|---|---|---|
| run_id 一致 | summary `20261124T141722Z_25528` == result.json | ✔ |
| 退出码 | exit_code=0；wall_actual=1.05s < 120s | ✔ |
| 四阶段 | P0 preflight PASS / P1 drive SPAWNED(pid 20772) / P2 judge PASS / P3 closeout DONE(orphans=0) | ✔ |
| 孤儿进程 | orphans=[]，recorded_pids=[20772]，kill_method=null | ✔ |
| PASS 计数 | counts PASS=1，verdict_conflict=false | ✔ |
| 观测发生 | rows_loaded=24>0（真实写盘+重载）；decisions_per_arm 全>0（S0/2/3/random=6，oracle=25）；grid 100/100；injections_occurred=True | ✔ |
| 5 类注入确有效果 | 见 §3.1：4/5 臂跨灾有不同签名（但**仅次要指标**，主覆盖轴不变） | ✔（有限成立） |

**小瑕疵（不影响"观测发生"，但应登记）**：
- summary `"whole_wall": 120.0` 等于**整轮上限**，而 `"wall_actual_total": 1.1` 才是实际；字段名 `whole_wall` 与"实际整轮墙"语义易混（疑似把上限写进该字段）。
- `mdlt_gate="off"`、`manifest=null`：按 `rules-MDLT §四-4`，**`off` 产物不得充当 MDLT 正式证据**。本次为 screening（非 G3）故可容，但**不能**当正式 MDLT 证据。

**Q3 三值：成立（观测动作确实发生，自检自洽）；但"数据差异"仅达次要指标，主指标无响应——此局限须显式保留。**

---

## §5 Q4｜红线核对

| 红线 | 是/否/不可判定 | 证据 |
|---|---|---|
| 是否在 J 冻结**前**跑过 outcome | **否** | J 冻结 `2026-11-24T13:54:53Z`（`J_FROZEN.md` mtime 13:54:59Z）；本 run `run_meta.utc=20261124T141722Z`，文件 mtime 14:16–14:17Z；另一次 run（`...T141618Z`）preflight `14:16:18Z`。**两次均在冻结之后**。J body SHA 复算 = 声明值 `4d78a70f…de571`（未见冻结后改 body）。 |
| 是否把合成结果当 G3 证据 / 产品结论 | **否（就产物自身）** | `report.json`：`is_g3_evidence=false`、`product_conclusion=NOT_RUN`、`claim_level=instrument-screening`、`synthetic=true`；md 满篇"合成筛查，非产品结论，非 G3"；`overall_status=PASS` 的语义是"screening computed & judgeable"（judgeable），非产品 pass。 |
| 是否改过阈值/夹具以凑结果 | **否（可判部分）/ 部分不可判定** | `fixture.py` mtime `13:48:07Z`（早于冻结 `13:54:53Z`）；`fixture_trace.jsonl` 与 `fixture.build_fixture_records()` **字节完全相等**（无篡改）；`smoke_outcome.py` mtime `14:15:54Z` 早于**首次 outcome run（14:16:18Z）**，两次 run 报告除 run_meta **逐字相同**（确定性），**未见见结果再调参**。**不可判定部分**：本仓 git **无任何 commit**（`main` 无提交），三者皆 `??` 未跟踪 ⇒ 无法用 git 基线证明"未改"；只能以 mtime + 内容复算 + 两次一致佐证。 |
| 是否绕过适配器作为最终证据（是否有干净 adapter run） | **否——存在干净 adapter run** | `142500Z/adapter/`（summary + result.json + P0–P3 phases + orphans=0 + exit 0）经 `test_entry_adapter.py`（cmd.json 显示 `python ... smoke_outcome.py --out-dir ...`）；另有 `141618Z/adapter/`。**但** `mdlt_gate=off`、无 manifest ⇒ **非正式 MDLT 证据**（仅 screening 证据）。 |

**附：provenance 瑕疵（应登记，非红线）**
- 输出目录名 `f38b_w3_smoke_20261124T142500Z`（= 14:25:00Z）**晚于**实际 run（14:17:22Z）约 8 分钟：`--out-dir` 传入了**硬编码字符串**而非运行时刻派生，**目录标签 ≠ 运行时刻**（不把它置于冻结前，但属实况标签失真）。
- 存在两次 PASS run：`141618Z`（whole_timeout=300s、`approved_overrun=true`、`approval_ref="f38b-W3A1-GROUP_CONTRACT-whole300s"`，实际 1.04s）与 `142500Z`（120s，实际 1.05s）。第一次的 300s 是**自填审批引用**而非人类显式授权该轮（实际未超墙，故无实害，但登记）。

**Q4 三值：红线基本未被违反（否 ×3 + 适配器未绕过）；"是否改阈值/夹具"因 git 无基线仅部分可判定；另有 provenance 瑕疵需登记。**

---

## §6 最可能错的地方（排第一位的风险）

**第一位风险：把 `S0 coverage=1.0 / S2 coverage=0.0` 当作"策略优劣"来读。**
- 证据：S0 的 1.0 是**指标天花板饱和**（每窗都有成功写 + d≥1 ⇒ 上一窗 close 恒满足 A=B=1，独立重算 100% 触顶）；S2 的 0.0 是 **k=3 对齐到 read 步 + 仅 step1 有成功写**的构造性伪影（k=1 即得 counted=6）。
- 后果：`oracle` **未严格优于 S0**（Δ=0，CI[0,0]）——`GROUP_CONTRACT §5` 的对照硬判据在此 fixture **不成立**，按契约应读作"实验台/指标缺陷 ⇒ 实验无效"，**绝不能**读成"S0 最好 / S2 失败"。
- 佐证：注入 5 类灾对主覆盖轴**零影响**（coverage 跨灾不变），进一步说明主指标在此夹具上**无响应力**。报告 caveats 已自陈此点，但**网格表数值形态极具误导性**——这是最容易在下游被误读的位点。

**第二位：`random`（阴性对照）与 `S3`（随机臂）决策点逐字相同（同一 rng seed/target/sample），仅 propensity 标签不同** ⇒ 阴性对照对 S3 是退化的，"oracle > random"无法充当对 S3 的独立对照。

**第三位：目录时间标签（14:25:00）≠ 实际运行时刻（14:17:22）** + 存在两次 run（首个带自填 300s 审批引用）+ `mdlt_gate=off`——provenance 可追溯性偏弱。

---

## §7 未闭合 / 边界

- 本复核**只读**，未跑真实核/桥/Cherry、未跑 1495 批、未触 `cui/**`、未触共享面。
- 数字**全部对**（Q1）；真正问题是**指标/夹具无区分力**（Q2）——属**上游设计/夹具**面，非本叶可修。
- git 无 commit（全 `??`）⇒ "是否改阈值/夹具"仅做到 mtime + 内容复算 + 两跑一致的**部分判定**，非 git 级证明。
- `mdlt_gate=off` 产物不得充当正式 MDLT 证据（仅 screening）。

---

## §8 三值交接

- **(1) 工程过程**：N1 读入（J_FROZEN/GROUP_CONTRACT/REPLAY_SURVEY/report/adapter/bench 代码）→ N2 独立从零重算（fixture·arms·inject·coverage·Wilson·bootstrap·density/cost）→ N3 区分力推导 + 自检 + 红线核对（含 J body SHA、fixture 字节比对、两跑比对、git 状态）→ N4 成文。
- **(2) 交接状态**：Q1=一致（已闭合）；Q2=无区分力（失败）；Q3=成立但仅次要指标响应；Q4=红线基本未违反 + provenance 瑕疵。**本叶不宣称 G2–G7 / 全局闭合。**
- **(3) 最终结果**：见 §2–§5。复核报告唯一写面 = 本文件。
