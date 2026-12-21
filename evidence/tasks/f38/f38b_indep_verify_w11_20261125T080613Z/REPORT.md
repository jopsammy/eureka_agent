# f38-b W11-A · 独立复核报告（独立复核叶 · 只读批判性核对）

> **角色**：独立复核叶（同一会话，独立于执行组）。**不做**实现、修复、裁定、宣称闭合。
> **对象**：`modules/模块14_崔判官系统/cui/producer.py`（sha `90c336a3…e68b`）、变更档 `20261124_模块14_f38b多窗turn核算修复.md`、`execution/E3/PRODUCER_MULTIWINDOW_W11_REPORT.md`、`W11-A/B f38b_w11_arms_20261125T073344Z/`、`f38b_w11_prodfix_20261125T072632Z/`（redgreen/oldpkg）、scale `f38b_w11_arms_scale_20261125T075155Z/`、`GROUP_CONTRACT §4.1/§4.2/§4.3`、`E2/J_FROZEN.md`、上一轮 `f38b_indep_verify_w10_*/REPORT.md`。
> **写面**：本文件（唯一）。未改 `.trae/**`/`modules/**`/`public/**`/`current-note.md`；未启实例、未碰共享核/桥、未调用 `question`。
> **claim 上限**：只判本修复；不构成 G3/产品/策略/九成/causal。
> **生成时间（UTC）**：2026-11-25T08:06:13Z

---

## §0 召回记录（每节点点名；未点名=未召回）

> 我是谁：**独立复核叶**（同一会话，上级链指定为叶；不建代表、不主持协商、不裁定、不宣称闭合、不升格中层）。未向下委派。

| 节点 | ① M4-ringofamphoreus | ② TSL=cross-branch-coordination | ③ lelouch（G0） | 产物/证据落点 |
|---|---|---|---|---|
| N1 读入 | 叶：只读+只写自身写面 | 卡4 只读供料叶：I-1 锚点先行；无涉争面 | 叶：判闭合/接口/验收；自算≠独立验证⇒从零复算 | 本文件头+§1 |
| N2 修复语义 | 只读复算，不自闭合 | 证据带路径 | 读新实现全文+diff | §2 |
| N3 真伪/不变量 | 给判据与三值，不裁 | 逐条判据；未覆盖处标"不可判定" | 追 window_index 来源+跑测试 | §3–§4 |
| N4 收口 | 交回，不宣称 G2–G7 | I-7 各锚其锚 | 叶：交付物+证据+未闭合+回退 | §5–§6 |

---

## §1 判定速览

- **修复语义：正确**（"每写/step turn 一窗"成立；step 不再吃掉 window_index；无重复计数）。
- **重复计数：否**（S3 同窗 step/turn 的 paths 不相交；step 仍清空 changes ⇒ 无字节重复）。
- **S0 无漂移：成立**（old==new S0 turn 触发逐字相同；结构上新分支对 S0 不可达）。
- **multi-window 真实性：成立**（来自 producer `turn`/`turn:`，非 driver 改写）。
- **残余瑕疵**：`turn_had_activity` 为**死变量**（实际推进条件用 `turn_step_emitted`）；只测了"3 个写 turn"同构场景，**读-only/全拒绝 turn 不推进**的异构场景未覆盖；S2 的窗无 `turn:` checkpoint（仅 step 点承载）。

---

## §2 Q1｜红先证是否真"能红" — **成立**（附"未重跑 live RED"）

1. **旧副本忠实**：`f38b_w11_prodfix_20261125T072632Z/oldpkg/producer_old.py`（我 diff 核）：**无 `turn_had_activity`/`turn_step_emitted`**；`_finalize` 保留 **`:857 buf.changes = {}` 无条件清空**；`if not changes:` 直接 skip+`return None`（`:860-876`），**不推进 turn_counter**；`turn_counter` 仅在非空发布 `:949` 更新。⇒ 忠实复现"step 吃空 turn ⇒ 单窗"旧行为。
2. **RED/GREEN 不同代码路径**：RED=旧副本文件、GREEN=新 `cui/producer.py`，**非同一函数两种配置**。红先证数据（`redgreen_report.json`，同一 106 帧真实回放）：`old_s2.step_window_index=[1×8]`（set `{1}`,`RED_true=true`）；`new_s2.step_window_index=[1,1,1,1,1,1,2,3]`（set `{1,2,3}`,`GREEN_true=true`）。旧代码结构上必然恒 1（skip 不推进 ⇒ turn_counter=0 ⇒ window=1），非数据偶然。
3. **我实跑回归**：`python test_cui_producer.py` → `{"verdict":"PASS","failures":[]}`（T1–T6 + bridge-E2E 全 PASS）。
4. **局限**：我**未重跑** 106 帧 live 红先证（需 runtime 物化，按纪律不启实例）；RED 以 `redgreen_report.json`+`oldpkg` 忠实性为据，GREEN 另由 W11-B 独立 live run（`s2k1` window_index 1,2,3）佐证。

**三值：成立。**

---

## §3 Q2｜修复语义是否正确（关键）— **正确**

**实现（diff 仅 6 处小改，均不触碰 counted/verified/publish）**：
- `_SessionBuffer` 增 `turn_had_activity`(:324)/`turn_step_emitted`(:327)；
- `_observe_tool` :564 `turn_had_activity=True`；
- `_finalize` :856 `had_activity=…`；**:873-877 空窗 skip 时 `if not is_step and buf.turn_step_emitted: turn_counter+=1`** 并重置两标志；:965 step 成功 `turn_step_emitted=True`；:967-969 turn 成功重置两标志。

1. **"每 turn 一个窗口"是否成立 — 对"写/step turn"成立。** S0：`turn:<sid>:1,2(,3)` 真实发布（W11-B s0 / prodfix s0）。S2k1：3 turn → `window_index` {1}→{2}→{3}（W11-B s2k1 = `[1,2,3]`；prodfix new_s2 = `[...,2,3]`）。**但**：推进条件 = `turn_step_emitted`（本 turn 是否发过 step），**不是** `turn_had_activity`；故**读-only/全拒绝、且无 step 的 turn 不推进 turn_counter**（这属既有"S0 空窗不推进"语义的延续，非本修复新增，但"每 turn 一窗"严格说只对"有 checkpoint 的 turn"成立）。
2. **step 是否仍吃掉 turn 窗口 — 窗口边界不再被吃（bug 已修），但 turn 的 checkpoint 对 S2 仍不发布。** 因 step 仍 `buf.changes={}`（:865，**未改**），被 step 吃空的 turn 在 idle 时 changes 空 ⇒ 走 skip 分支（不发布 `turn:`），但 `turn_counter` 现会 +1 ⇒ 后续 step 的 `window_index` 正确前进。**S2 的窗靠 step 点承载、无 `turn:` window_close 记录**（覆盖轴用 step 点，可算 d_w）。语义可接受，但须知晓"S2 窗无 turn checkpoint"。
3. **是否引入重复计数 — 否（见 §4 重复计数判定）。** 修复只改"窗口归属/计数推进"，**不新增决策点、不改 bytes**；`buf.changes={}` 仍在 ⇒ step 与 turn 的 changes 不相交。
4. **`window_index = turn` 是否与 §4.1 一致 — 一致（写 turn 场景）。** driver `w11b_driver.py:166` `window_index=(turn if isc else turn+1)`，`turn` 取自 producer publish 的 `turn` 字段：turn 触发给 1-based turn、step 触发给 enclosing turn+1 ⇒ 均为 1-based 窗口序，= §4.1 的 window 序（turn 边界）。**注意**：若存在"读-only turn 不推进"，则 window_index ≠ 真实 turn 序（会发生压缩），此时 §4.1 的 `d_w` 以"被推进的窗"为距，与物理 turn 距可能不一致（残余，见 §6）。

**三值：正确（写/step turn 语义）；另有异构 turn 与"死变量"两处须登记。**

---

## §4 重复计数判定：**否**（依据 file:line + 数据）

- S3 同一窗（win=1）确有 **step 点 + turn 点两枚**：`s3/step_trace.jsonl` win1 `step:…:1`(bytes 4243, paths=[`…t1_a/b/c.txt`]) 与 win1 `turn:…:1`(bytes 4320, paths=[`…t1_d/e/f.txt`])。**paths 完全不相交**（a,b,c vs d,e,f）⇒ 捕获的是**不同文件**，cost 求和**不重复**。
- 机制：`_finalize:865 buf.changes={}` 仍无条件清空 ⇒ step 发布后 turn 只承载"step 之后的新 changes"，故 step/turn 的 payload **天然不相交**（修复**未**移除清空，故未制造重叠）。
- density：同窗两枚是 S3 的**真实两类决策**（`per_k` step + `window_close` propensity=1.0，见 `decision_rules=["random_same_density","window_close"]`）⇒ 计 2 是真实决策数，**非同一事件重复**；cost 为 distinct 字节和，**不虚高**。
- **残余口径风险（非重复计数）**：若下游 cost 用"per-window 单点/累计 max"而非"逐点 distinct 求和"，同窗双点可能被 **max 低估**（非高估）——属 §4.2 口径问题，与本修复无关。

**判定：不存在导致 density/cost 虚高的重复计数。**

---

## §5 Q3/Q4/Q5

**Q3｜S0 无漂移 — 成立。** `redgreen_report.json`：`old_s0.turn_triggers == new_s0.turn_triggers`（`turn:…:1,2,3`）、`bytes_after_len_sum_per_pub` 均 `[8362,1484,1582]`；`new_s0_arm_rule_prop=[["S0"],["idle"],[]]`。结构上：**S0 不 step-publish ⇒ 永不置 `turn_step_emitted` ⇒ 新推进分支（:873 需 `turn_step_emitted`）对 S0 不可达** ⇒ S0 触发/密度/成本口径不变。**三值：成立。**

**Q4｜不变量 — 成立。** `oldpkg→new` 的 6 处 diff **均不触及 `counted/verified/persisted/_publish`** ⇒ INV-B3（`counted⟺persisted∧verified`，来自 `runtime.verify`）未改；两处新增仅布尔标志 + `turn_counter` 递增（**确定性、无 RNG**）⇒ INV-P3（确定性臂同输入同决策序列）保持；`test_cui_producer.py`（含 bridge-E2E）PASS。**三值：成立。**

**Q5｜多窗是否真实（非驱动伪造）— 成立。** W11-B `s0/step_trace.jsonl` 触发为 producer 真发的 **`turn:ses_zrbi…:1`、`turn:…:2`**（`decision_event=window_close`）。`s2k1` 的 `window_index=1,2,3` 由 driver 从 **producer publish 的 `turn` 字段**投影（`w11b_driver.py:164-166` `turn=p.get("turn")`，非 driver 事后改写 window）；该 `turn` 前进正是本次修复所致（prodfix new_s2 同回放 `[…,2,3]`）。**精度说明**：S2 的窗是 producer `turn` 计数的投影（step 记录上），**非** `turn:` 触发（S2 不发布 turn checkpoint）；但**来源仍是 producer**，非驱动伪造。**三值：成立。**

---

## §6 Q6｜最重要剩余风险 + 最可能自欺

**最重要剩余风险：`window_index` 现由"`turn_step_emitted`（是否发过 step）/writes 存在"驱动，而非原始 turn 边界；读-only 或全拒绝（无写无 step）的 turn 不推进 `turn_counter`。** 若真实语料出现异构 turn（写 turn 之间夹读-only turn），`window_index` 会**压缩**（≠ 物理 turn 序），进而使 §4.1 的 `d_w`（被判窗距）与物理回合距不一致，污染 `coverage@loss(d)` 的 d 语义。红先证只测了**3 个写 turn 的同构**场景（S2k1 每 turn 有写），**未覆盖**读-only 夹层；该残余尚未被证伪。

**最可能自欺点**：① 宣传"**每 turn 一窗**"成立，而实现严格是"**每个产生 step/写 checkpoint 的 turn 一窗**"——读-only/空 turn 不推进（延续旧语义），heterogeous 场景的口径未测就外称为"每 turn 一窗"。② 变更档称用 `turn_had_activity` 区分"真空窗 vs 被 step 吃空"，但**代码实际推进条件用 `turn_step_emitted`，`turn_had_activity` 赋值后未被使用（`had_activity` :856 为死变量）**——文档理由与实现不符（虽然 `turn_step_emitted` 更精确，但"承诺的标志"未参与判定，易掩盖"activity 但无 step/写 的 turn 不推进"这一情形）。③ S2 窗无 `turn:` checkpoint（仅 step 点）——若下游按"S0 式每窗一个 window_close"理解，会误以为 S2 缺窗。

---

## §7 三值交接

- **(1) 过程**：N1 读入（producer 全文+diff、变更档、W11 报告、W11-B/prodfix/scale 证据、redgreen/oldpkg、coverage、driver）→ N2 读 `_finalize/_observe_tool/_SessionBuffer` 全逻辑 + `oldpkg→new` 6 处 diff → N3 跑 `test_cui_producer.py`（PASS）+ 比对 S0/S2k1/S3 step_trace + 核 S3 step/turn paths 不相交 + 追 `window_index` 来源 → N4 成文。
- **(2) 交接状态**：**修复语义=正确**（写/step turn 一窗；step 不再吃 window_index；无重复计数）；**S0 无漂移=成立**；**不变量=成立**；**多窗真实=成立**。残余：`turn_had_activity` 死变量、读-only turn 不推进（异构未测）、S2 无 `turn:` checkpoint。**本叶不宣称 G2–G7/全局闭合。**
- **(3) 结果**：见 §1–§6。报告唯一写面=本文件。
