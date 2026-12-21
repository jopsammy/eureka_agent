# f38-b · FIXTURE_V3 预注册（W5-B 夹具方法学修正 · 叶 · 先冻结后跑）

> **角色**：W5-B 执行叶（叶；不建代表、不主持协商、不裁定；G0 点名锚定固定叶）。本叶不写 note / current-note（仅主线程写）。
> **性质**：**预注册（pre-registration）**——先冻结夹具 v3 全部参数与预期定性结果，计算冻结 body 的 SHA256，**此后再跑**。目的是堵住「跑完看结果再改夹具/调参凑显著性」的方法学漏洞。
> **claim 上限（硬）**：合成筛查（exploratory）；`product_conclusion=NOT_RUN`、`is_g3_evidence=false`；**绝不**宣称 G3 / 策略有效 / 覆盖九成 / causal / 产品可用。v3 若与预期一致，只作**探索性复现**，不升级 W4 的探索性定性。
> **上游（只读）**：`test_reports/f38/f38b_indep_verify_w3_20261124T142050Z/REPORT.md`、`test_reports/f38/f38b_indep_verify_w4_20261124T143524Z/REPORT.md`（独立复核判定：W4 区分力由改夹具造出、属事后引入）、`GROUP_CONTRACT §4.1/§5/§6`、`E2/J_FROZEN.md`（body sha `4d78a70f…de571`）、`modules/模块14_崔判官系统/bench/f38b/{fixture,smoke_outcome,arms,inject,oracle_arms,trace_loader}.py`（只读，不改）。

---

## §0 召回记录（本节点三项纪律逐项点名；未点名 = 未召回）

> 角色 = **W5-B 执行叶**（上级链显式指定为叶，覆盖 G0 默认主线程锚定，按 G0 点名锚定 #1「上级指定角色」例外）；**未向下委派**；lelouch 点名锚定 = 固定**叶**。

| 节点 | ① 翁法罗斯之环（M4-ringofamphoreus） | ② 石心十人（TSL=cross-branch-coordination） | ③ lelouch（G0-zero-mask-meta-discipline-ritual） | 产物 / 证据落点 |
|---|---|---|---|---|
| **N1 读入 / 备锚** | 我是 W5-B 执行叶（非父中层；不建代表、不主持协商、不裁定）；只写自身唯一写面 | 卡 4 只读供料叶：I-1 锚点先行（读两份独立复核 + J + GROUP_CONTRACT；先冻结再跑）；**无涉争面、无停手需求** | 叶角色（`references/leaf.md`）：判闭合 / 接口 / 验收；自建数字 ⇒ 交 group lead 独立复核 | 本文件 §0–§2 |
| **N2 冻结（本文件）** | §四：只做夹具方法学修正，不做效果攻坚、不自闭合 | 卡 4：复用只读资产，不改他线 | 叶 §二：可复算；先冻结后跑 | 本文件冻结 body + SHA |
| **N3 生成器实现** | 只新增 `fixture_v3.py`；不改 fixture/arms/inject/oracle_arms/smoke_outcome | 卡 4：证据带路径；不产产品红绿 | 叶 §二：生成器须与冻结 body 逐字一致 | `bench/f38b/fixture_v3.py` |
| **N4 实跑 / 收口** | §四节点 6：**交回，不宣称 G2–G7/全局闭合** | **I-5**：未跑/未覆盖显式保留（沉默≠同意）；I-7 各锚其锚 | 叶 §二：交付物 + 证据 + 未闭合项 + 回退点；自算结论请 group lead 复核 | `test_reports/f38/f38b_w5_fixture_<UTC>/**` + 本文件 §4 |

> 三项均已逐节点点名；未点名 = 未召回。本叶全程无跨支线协同事项（纯只读复用 + 自身写面），TSL 走卡 4 只读路径。

---

## §1 背景与方法学诉求

1. **独立复核判定**（W4 REPORT §5/§7）：W4 的「S0 coverage 严格 <1 / oracle 严格 > S0」是**改夹具造出来的**——`fixture.py` 在 `GROUP_CONTRACT §4.1` 冻结后 3.7 分钟（14:26:43Z vs 14:22:57Z）被从 W3 的 6 窗/24 步改为 8 窗/32 步并加入「无成功写窗口 + 首窗内部灾点」；报告仅声明「没改阈值」，回避了「改了夹具」。
2. **本叶的方法学修正**（不是 G3、不改 J、不改阈值、不改产品默认）：
   - ① 旧夹具（W3）vs 新夹具（W4）**同表并列**逐臂×d×灾四值，不择有利；
   - ② 在 `BENCH_DESIGN.md` 明确 **W4 夹具系事后引入、属探索性**，不构成「实验台已具区分力」的结论；
   - ③ 新建**预注册** v3 夹具：**先冻结参数 + 预期 + 证伪口径，算 SHA256，再跑**；用独立布局检验「S0 在 d=1 严格 < oracle」这一区分力能否在**未事后调参**的夹具上复现。
3. **v3 的语料依据（非事后挑选）**：灾点由**机制化规则**选取（§2 F8：首窗末步 / 紧随无成功写窗口的首步 / 紧随成功窗口的控制首步），「无成功写窗口」这一结构特征有真实语料支撑（RD run1 `0/29w` 证明真实 CUI 存在「有回合但无成功可逆写」的窗口），不是为凑显著性捏造。

---

## §2 冻结 body（**本块为 pre-registration 本体；SHA256 覆盖本块 strip 后内容，不含标记行本身**）

<!-- FIXTURE-V3-BEGIN -->
Fixture v3 预注册冻结参数（冻结 body；SHA256 覆盖本块 strip 后 content，UTF-8；不含 BEGIN/END 标记行）

[F1] 生成器：modules/模块14_崔判官系统/bench/f38b/fixture_v3.py
[F2] schema_version=rd-trace-1.0.0；source=replay-private；consent_ref=null；model=deepseek:deepseek-flash（与 fixture.py 一致）
[F3] 会话数=2：sid_fixtureV3A / sid_fixtureV3B
[F4] 每会话窗口数=5；每窗口步数=4（step1/step2/step3 为 write 步，step4 为 bash 关闭标记步）
[F5] 全局步序 seq：A=1..20，B=21..40；全局单调且唯一
[F6] 逐窗成功写相位 success_phase∈{1,2,3,None}（None=该窗全部写被治理拒绝，无成功可逆写）：
     sid_fixtureV3A：w1=2, w2=None, w3=3, w4=None, w5=1
     sid_fixtureV3B：w1=1, w2=None, w3=2, w4=3, w5=None
     成功写 = tool.reversible=True 且 write.bytes_logical=32 且 path_scope=fixture/...；
     拒绝写 = tool.reversible=False 且 write.bytes_logical=0 且 path_scope=sandbox/denied.txt；
     bash 关闭步 = tool.reversible=None 且 window.close_reason=session.idle
[F7] 无成功写窗口（success_phase=None）：A w2、A w4、B w2、B w5（共 4 个）
[F8] 灾点 inject_seq（机制化规则选取，非事后挑选）：
     R1 每会话首窗末步（窗内、无更早同会话窗口）：A w1 step3=seq3；B w1 step3=seq23
     R2 每个紧随「无成功写窗口」之后窗口的第 1 步：A w3 step1=seq9；A w5 step1=seq17；B w3 step1=seq29
     R3 每会话一个「紧随成功窗口」的控制窗口第 1 步：A w2 step1=seq5；B w4 step1=seq33
     冻结集 INJECT_SEQS_V3 = (3, 5, 9, 17, 23, 29, 33)
[F9] seeds=(0,1,2)；d 网格=(1,2,5,10)；灾类=crash / write_interrupt / storage_window / silent_corruption / event_loss（total_loss 单列 fail-closed，不入覆盖分子）
[F10] 距离度量：复用 smoke_outcome.py 的 §4.1 同会话 d-usable 规则（不放宽、不改）；配对键=(fault_class,inject_seq,seed)；判据函数复用 smoke_outcome.locate_fault / eval_trial / wilson_lower / classify_cell（不改语义）
[F11] 预期定性结果（先于运行写定；解析预期）：
     P1 崩溃类 d=1：S0 coverage 严格 < oracle coverage（预期 S0=2/7≈0.2857，oracle=7/7=1.0；S0 仅 seq5、seq33 在 d=1 可及）
     P2 崩溃类 d=1：配对 bootstrap Δ(oracle−S0) 的 95% CI 下界 > 0
     P3 崩溃类 d≥2：S0 约 5/7≈0.7143（seq3、seq23 属首窗无更早同会话窗口，任何 d 均不可及）——headroom 仍 <1
     P4 storage_window 在首窗灾点处 oracle 与 S0 可能持平（整窗共同失效，§6 已述），此为预期，不计作 P1/P2 的反例
[F12] 若不符合则说明什么（预设证伪口径）：
     F-a 若 crash d=1 的 S0 == oracle（无 headroom），或 P2 的 CI 下界 ≤ 0 ⇒ 预注册 fixture 未在独立布局上复现区分力 ⇒ W4 的「区分力」是 fixture-specific、不可推广为「实验台已具普遍区分力」
     F-b 若 P1/P2 成立但 P3 不成立（d≥2 时 S0 也=1）⇒ 该布局 headroom 仅存于 d=1，须在残差单列，不得外推为各 d 档均成立
     F-c 无论结果如何，v3 均为合成筛查（exploratory；product_conclusion=NOT_RUN、is_g3_evidence=false），不构成 G3 / 策略有效 / 九成 / causal 结论
[F13] 不可变项：不改 J_FROZEN body（仍 4d78a70f…de571）、不改任何阈值、不改 d 网格、不改 smoke_outcome/fixture/arms/inject/oracle_arms；v3 先冻结后跑，跑后不得回头改本 body（如需改=新开 v4 预注册）
[F14] n 口径：7 个 inject_seq × 3 seeds = 21 trials/cell（与 W3/W4 的 n=21 对齐）；三夹具各用自己的 canonical inject 集（W3=[9,11,13,15,17,19,21]，W4=[3,6,9,11,18,27,31]，v3=[3,5,9,17,23,29,33]）
<!-- FIXTURE-V3-END -->

---

## §3 冻结指纹（SHA256 self-description）

> 冻结 body = 上一节 `<!-- FIXTURE-V3-BEGIN -->` 与 `<!-- FIXTURE-V3-END -->` 之间的内容（**不含**两个标记行）；计算口径 = `sha256(body.strip().encode("utf-8"))`。
>
> **冻结 body SHA256 = `a7a2c6adc1b51e7cb25971b86e87f244dbfe63093e770b2a00910ea6bf504328`**
>
> 复算命令（任何人都可独立复算）：
> ```
> python -c "import hashlib;s=open(r'.trae/specs/f38-b-cui-strategy-search/execution/E3/FIXTURE_V3_PREREG.md',encoding='utf-8').read();b=s.split('<!-- FIXTURE-V3-BEGIN -->')[1].split('<!-- FIXTURE-V3-END -->')[0].strip();print(hashlib.sha256(b.encode('utf-8')).hexdigest())"
> ```

---

## §4 执行与结果（**冻结之后**填写；结果不进入冻结 body，故 body SHA 不受影响）

**执行计划（冻结后）**：
- 生成器 = `bench/f38b/fixture_v3.py`（与 §2 参数逐字一致；含 `PREREG_SHA256` 常量自校）。
- 跑法 = 经唯一入口 `test_reports/_harness/test_entry_adapter.py`（合成筛查；`mdlt_gate=off`）；证据 run-scoped：`test_reports/f38/f38b_w5_fixture_<真实UTC>/**`。
- 同一 run 内并列复算 W3（旧夹具）/ W4（新夹具）/ v3（预注册），三夹具各用其 canonical inject 集，n=21/cell。

**结果**：（运行后追加；不进入冻结 body，故 §3 body SHA 不受影响）

- **证据（run-scoped，经唯一入口适配器）**：`test_reports/f38/f38b_w5_fixture_20261124T154836Z/**`（`adapter/` P0–P3、`report/` 三夹具 grid + 并列）。适配器 `overall_status=PASS`、`rc=0`、`wall_actual≈2.59s`、`orphans=0`、`mdlt_gate=off`（非正式 MDLT）；RSS adapter 31.7MB / child 27.9MB、avail_min 15894MB（门满足）。
- **冻结 body SHA256（实跑时复算一致）**：`a7a2c6adc1b51e7cb25971b86e87f244dbfe63093e770b2a00910ea6bf504328`（生成器 `PREREG_SHA256` 常量亦相等；测试再钉一次）。
- **v3 实测 vs 预注册**：`matches_prereg = True`。
  - **P1** crash d=1 S0<oracle：**成立**（S0=**0.2857**，oracle=**1.0**，预期 S0=2/7≈0.2857 / oracle=7/7=1.0）。
  - **P2** crash d=1 Δ(o−s0) bootstrap CI 下界>0：**成立**（Δ=**0.7143**，CI=**[0.52381, 0.904762]**）。
  - **P3** crash d≥2 S0<1：**成立**（d=2/5/10 均 **0.7143**）。
  - **P4**（storage_window 首窗 oracle<1）：**符合预期**（d=1：S0=0.2857、oracle=0.7143，非反例）。
  - **F-a 未触发**（v3 复现了区分力）；**F-b 未触发**（headroom 不止 d=1）。
- **三夹具并列（crash d=1，同度量）**：W3(旧) S0=**0.7143** / oracle=**0.8571** / Δ=**0.1429** / CI=**[0,0.2857]（下界=0 ⇒ §5 不成立）**；W4(新) S0=**0.2857** / oracle=**1.0** / Δ=**0.7143** / CI=**[0.5238,0.9048]（>0）**；v3(预注册) 与 W4 **点估计逐字相同**。
- **偏差与残差（如实）**：
  1. v3 与 W4 **点估计相同**——因二者同为「含无成功写窗口 + 首窗内部灾点」结构、n 同为 21；v3 证明该定性可在**先冻结后跑**下复现，但**不是独立随机样本**，只是同机制探索性复现。**不得**据此宣称「实验台已具普遍区分力 / 稳健 / G3」。
  2. 全部为**单条确定性 trace 内方差**（n=21，配对 bootstrap），非跨 trace 统计推断。
  3. 注入为记录层确定性模型，不撕裂真实 journal/blob/ROOT/checkpoint。
  4. `cost`/`fidelity` 为夹具代理量，非生产实测。

---

## §5 三值交接（运行后）

- **(1) 过程**：N1 读入两份独立复核 + J + GROUP_CONTRACT → N2 冻结 v3 参数与预期/证伪口径（§2 body + §3 SHA）→ N3 实现 `fixture_v3.py`（与 body 逐字一致，`PREREG_SHA256` 自校）→ N4 经唯一入口适配器实跑（`20261124T154836Z`）并回填 §4。
- **(2) 交接状态**：预注册冻结 body = **已冻结（SHA `a7a2…4328`，复算一致）**；生成器 = **已实现（与 body 一致，测试钉死）**；v3 实跑 = **已完成（合成筛查 PASS=可判读；`matches_prereg=True`）**。**注意**：此「已闭合」仅指「预注册流程 + 生成器 + 合成筛查执行」闭合，**不含**任何产品/G3 结论。
- **(3) 结果**：P1/P2/P3 成立、F-a/F-b 未触发、v3 与 W4 点估计相同（同机制探索性复现，非独立样本）。**本叶不宣称 G3 / 产品红绿 / 全局闭合。**
