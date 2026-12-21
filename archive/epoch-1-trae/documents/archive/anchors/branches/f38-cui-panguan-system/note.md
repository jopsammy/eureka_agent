# f38-cui-panguan-system · 崔判官系统 · note（三段交接）

> **锚位**：跨断面状态接力锚点（与四锚并列的交接件）。
> **性质**：承载**工程过程 / 交接状态 / 最终结果**三段；**不作规范性判据**（判据见 `spec.md §三`）。
> **纪律**：**外置不占常驻**；审查记录**只追加不修改**。
> **组级契约**：术语/裁决/FC/WP/拓扑/红线唯一来源 = [`_contract.md`](./_contract.md)；本文件冲突时以 `_contract.md` 为准。

---

## 一、工程过程（已完成哪些 task / check，以什么顺序）

1. **读输入**：`_contract.md`（组级契约全文）→ `.eureka/specs/_template/{spec,topology,tasks,checklist,note}.md`（骨架）→ `f32-guidance-reconciliation/{spec,topology}` + `f37-b7-reconcile-overhaul/{tasks,checklist,topology}`（写法参考）→ `20261102_模块0_崔判官系统裁决与北极星方向.md` + `五个裁决点说明.md` + `待修与待裁决登记.md` + `RPO与σ摘要.md`（关键依据）。
2. **做判定**：
   - 定档 **L2**（跨域 / 不可逆 / 多分支）；
   - 冻结不变量 J1–J11、[V] 节点 V1–V4、FC1–FC14（抄 `_contract §5`）、WP0–WP5、双轨边界、红线；
   - 拆点：11 规划点（M1–M4/R1）+ 5 执行代表点（E-WP1–E-WP5）；
   - 冲突图 E1–E9；MIS-1（6）/ MIS-1b（3，**v1 历史、已被 v2 §16.4 取代**）/ MIS-2（2）/ MIS-3（1）；调度设计；
   - 台账：M1/M2/M3/M4/R1 + GL + T1–T5；M1–M4/R1 已回填真实 `task_id`，执行期 T1–T5 待回填。
3. **产出文件**：M4 产出 `spec.md`/`topology.md`/`tasks.md`/`checklist.md`/`note.md`/`README.md`；M1 产出 00/01；M2 产出 05；M3 产出 02/03；R1 产出 `R1_redteam.md`。
4. **合并与修复**：GL 已并入 M2 §D 双轨片段（`spec §D.0` / `topology TB.0`）、统一术语、修复 R1 HARD S01–S06。

**深化轮（v1.2，WP6）追加过程**：

5. **读输入**：`_contract §11`（深化轮追加）→ `06_工程规格.md`（§0/§1/§A/§B 结构）→ `04_测试与红队.md` + `scenarios/{README,schema}.md` + `runner.py --list` → `05 §F` → `02 §7bis 追加` / `03 §2.7/§10` → 现有四件套 + `R1_redteam.md` → `_template/{spec,topology,tasks,checklist,note}`。
6. **W1 [P-D1] 并行**：M1（`06` 基础写者）+ M2（`06B` 临时件 + `05 §F`）+ M3（`04` + `scenarios/**` + `02/03` 追加）；三写面不相交。
7. **W1.5 GL 合并**：**`06B_TrackB_深规格.md` 临时件已由 GL 机械并入 `06_工程规格.md ## §B`（保留原文 + 来源标注），随后删除临时件**；`05 §F` 仅索引、不复制正文。
8. **W2 [P-D2] M4**：`spec.md`（v1.2 / FC15–18 / §十四 / §九/§十/§十三）→ `topology.md §十六`（工作图/矩阵/冲突图/MIS/波次/组级包/动态复核/三问/brief/自检）→ `tasks.md`（T6.1–T6.9 / P-D1–D3 / 台账 / §八计数）→ `checklist.md`（FC15–18 / WP6 / CP3 / 对照物 / 双通道 / 交付前）→ `README.md` + 本文件 + `07_GN004_SELFCHECK.md`。
9. **W3 [P-D3]**：R1 深化复审（仅追加 `R1_redteam.md §七/§八/§九`）——**已跑（§九：HARD=0）**。
10. **W4**：GL 终验 / gate package——**未开始**。

**过程纪律**：
- **先取证再判**：术语/裁决/FC 均以 `_contract` 为唯一来源；未凭记忆或猜测改写。
- **先结构后策略**：先交付物反推 → 点级矩阵 → 冲突图 → 独立集 → 调度，再写 tasks/checklist。
- **先落锚后 spawn**：四件套与 note/README 先落盘；后续 M1–M4/R1 的 `task_id` 由拉起方捕获回填，本文件写入时**未 spawn 任何子代理**（M4 自身即规划叶），故台账 `actual agent id` 为「待回填」。

---

## 二、交接状态（当前处于哪个 task / check / 三值）

- **当前断面**：规划产物齐备——M4 四件套 + note + README、M1 00/01、M2 05、M3 02/03、R1 红队均落盘；GL 已合并双轨片段、统一术语、修复 R1 HARD S01–S06。**T1（GN-004）未拉起。**
- **三值状态**：
  - **单元（cui-panguan-system）** = **未闭合**
  - **四锚** = **未闭合**（00/01/02/03/05 已落盘；内容一致性经 GL 对账，未独立审查）
  - **四件套** = **未闭合**（已撰写 + GL 合并 + R1 HARD 已修；未过 T1）
  - **WP0** = 未闭合（待 T1）；**WP1–WP5** = 未开始 / 未闭合
  - **[V] 节点**：V1/V2/V3/V4 = **未开始**
- **未闭合项（显式列举，不得沉默）**：
  1. **T1（GN-004）未拉起**——独立审查未执行；结论当前不可判定（未伪装通过）。
  2. **R1 红队已跑并已修 HARD S01–S06**——但 R1 红队 ≠ GN-004；SOFT S07–S18/NIT 部分已修，余项登记 `R1_redteam.md`。
  3. **执行期 WP1–WP5 全部未开始**——FC3–FC14 无证据；三值未闭合。
  4. **台账执行期 T1–T5 的 `actual agent id` 待回填**——M1–M4/R1 已回填真实 `task_id`；**未编造 ID**。
  5. **规划期 `test_reports/**` 未写**——按红线只引用；执行期证据待取得。
  6. **人类裁决未发生**——V1–V4 均未开始；最终目录状态取决于后续执行。
- **未决风险**：
  - FC1/FC2 的一致性已做**契约内 + 跨文件对账**；T1 独立审查仍不可省（CP0 不能判闭合）。
  - Track A/Track B 的执行期接口（f28/f37/模块8/U6）为推断，未验证；若接口不足需 s0601（不阻断规划）。
  - 03 预注册仍为「草案（冻结前）」；冻结时点 = V1（须 GL + GN-004 + 人类 [V]）。

**深化轮（v1.2）交接状态刷新**：

- **当前断面**：深化轮规划产物已落盘——`06_工程规格.md`（§B 已并入；06B 临时件已删除）、`04_测试与红队.md` + `scenarios/**`（70 case）、`02 §7bis 追加`、`03 §2.7/§10 追加`、四件套刷新（spec v1.2 / topology §十六 / tasks T6 / checklist CP3）、`07_GN004_SELFCHECK.md`（HARD=0 仅自检口径）。**M1–M4 深化完成；R1 深化复审已跑（§九：HARD=0；DEEP-H01 已闭环）；T1（GN-004）未拉起。**
- **T1 重启（2026-11-03，T1 修复轮 append）**：**T1（GN-004）已拉起并出报告 `08_GN004_T1_20261103.md`（CAUTION-PASS；HARD=0 / SOFT=11 / NIT=8）**；按 S-1..S-11 / N-1..N-8 做最小修复（见 `07 §10`）。**状态仍 = 未闭合；V1 待人类裁决**；上文「T1 未拉起」为 M4 自检时点历史引文，保留不改。
- **三值状态（深化轮）**：
  - **单元 = 未闭合**；**WP6 = 未闭合**；**CP3 = 未闭合**（R1 复审已跑（§九：HARD=0）+ 历史引文「T1 未拉起」；**现状：T1 已拉起（`08` CAUTION-PASS）、R2 HARD=0**）
  - **四件套 / 06 / 04 / scenarios / 07** = 规划产物（未闭合）
  - **WP1–WP5** = 未开始 / 未闭合；**V1–V4** = 未开始
- **未闭合项（深化轮，显式列举）**：
  1. **T1（GN-004）已拉起（`08`：CAUTION-PASS；HARD=0/SOFT=11/NIT=8）**——`07` 自检 **不代** GN-004 裁决；**单元仍未闭合；V1 待人类裁决**（03 预注册冻结亦待 V1）。
  2. **R1 深化复审已跑（§九：HARD=0）**；R1 红队 ≠ GN-004。
  3. **Track A/B 产品实现未落地**——06/04 为规格与测试骨架；执行期 verdict = `UNDECIDABLE`。
  4. **Track B host 绑定未证**（θ.density → 强制 checkpoint）；冷 RTO/掉电/多写者未测；550k >5min 需人类授权；live 注入执行器未接线。
  5. **M4/R1 深化轮 `task_id` 待 GL 回填**——未编造（M1/M2/M3 已回填真实 ID）。
  6. **执行期 WP1–WP5 全部未开始**；`test_reports/**` 规划期未写。
  7. **状态面更正（2026-11-03，T1 修复轮 append）**：**M4/R1 深化轮 `task_id` 已回填**（值见 `tasks.md §四`）；上列第 5 条为历史引文，保留不改。
- **未决风险**：06 的 `[实证]` 数值为参照前序证据、非本实现实测；04 的 70 case 为工具自检、非产品实测；拓扑 v2 为规划估计，执行期按实例/资源复核。

---

## 三、最终结果（验证结论 / 产出物清单 / 接续入口）

- **产出物清单**：
  - `.trae/specs/f38-cui-panguan-system/spec.md`（定形面：J1–J11 / V1–V4 / FC1–FC14 / 双轨 / 红线）
  - `.trae/specs/f38-cui-panguan-system/topology.md`（结构面：16 点矩阵 / 冲突图 / MIS / 调度 / brief / 回退 / 假设）
  - `.trae/specs/f38-cui-panguan-system/tasks.md`（执行面：T0–T5 = WP0–WP5 / [P] / 台账 / 双通道）
  - `.trae/specs/f38-cui-panguan-system/checklist.md`（证据面：FC→WP→证据 / 三值 / CP0–CP3 / 对照物）
  - `.trae/specs/f38-cui-panguan-system/note.md`（本文件：三段交接）
  - `.trae/specs/f38-cui-panguan-system/README.md`（索引：读序 / 职责 / 状态 / 红线 / 证据）
  - `.trae/specs/f38-cui-panguan-system/06_工程规格.md`（深化轮工程规格：§0/§1/§A/§B；§B 并入自 06B，临时件已删）
  - `.trae/specs/f38-cui-panguan-system/04_测试与红队.md`（深化轮测试体系：通道 A 八类 / 通道 B / 红队 / 自检 / 红先证 / runner）
  - `.trae/specs/f38-cui-panguan-system/scenarios/**`（剧本库 + stdlib runner；70 case）
  - `.trae/specs/f38-cui-panguan-system/07_GN004_SELFCHECK.md`（GN-004 就绪自检；HARD=0 仅自检口径；§10 追加 T1 记录与修复登记）
  - `.trae/specs/f38-cui-panguan-system/08_GN004_T1_20261103.md`（T1 独立审查报告；CAUTION-PASS；HARD=0/SOFT=11/NIT=8；**非 T3、不代人类 [V]**）
- **验证结论（已完成部分）**：
  - **契约内自洽**：FC1–FC14 与 WP0–WP5 双向覆盖无漏无余（`checklist.md §一`）；术语引用 `_contract §4`，未另立定义；R1–R10 逐条落入 `spec.md §2.2`；修复点归属落入 `§2.3`。
  - **结构可复算**：16 点六列填满；MIS-1 = 6、MIS-1b = 3（**v1 历史、已被 v2 §16.4 取代**）、MIS-2 = 2、MIS-3 = 1（`topology.md §五`）；冲突边 E1–E9 全部标型。
  - **已完成**：R1 红队（HARD 6 已修）、双轨片段并入、M1–M4/R1 `task_id` 回填。
  - **未执行**：T1（GN-004）、执行期 WP1–WP5、V1–V4 人类裁决。
- **深化轮验证结论（v1.2，自检 ≠ 独立审查）**：
  - **产物齐备（静态）**：06（Nine 项 + `SA-15-*`）/ 04（A 八类 + B 15/7 + 红队 24+5）/ scenarios（runner `--list`=**102**）/ 07（§0–§9（10 节））均已落盘。
  - **可复算（工具自检）**：`runner.py --list` → total **102**（A=77 / B=25），category 15 类，redteam **35**；`uncovered_dimensions=[]`（`04 §5.7`，`[实证-工具]`）。
  - **术语对账**：`_contract §4` + §11.3 关键术语（9.9 恒等式、D 四口径、`α_ret`、三治理族 + 五时点、coverage、Cap、`r_hi=0.70`、Track A/B）在 06/04/四件套中逐字一致（详见 `07 §3`）。
  - **未执行 / 不可判定**：T1（GN-004）、Track A/B 产品实现与实测、host 绑定、冷 RTO/掉电/多写者、550k 授权、live 注入执行器。
  - **声明**：以上为 **M4 就绪自检**，**非 GN-004 独立审查**；三值 = **未闭合**。
- **接续入口**：
  - **数据入口** = `_contract.md` + 本目录核心文件（含深化轮 06/04/scenarios/07）；
  - **依赖入口** = `tasks.md §二 T0.4`（M1 四锚）→ `T0.5`（M3）→ `T0.6`（M2）→ `T0.7`（GL 合并）→ `T0.8`（R1）→ `T0.9`（T1）；
  - **深化轮入口** = 先读 `07_GN004_SELFCHECK.md`（含 §10 修复登记）→ 跑 `scenarios/runner.py --list` → 读 `08_GN004_T1_20261103.md`（T1 结论 CAUTION-PASS）→ `tasks.md §二 T6.9`（GL 终验/gate package）→ **V1 人类裁决**；
  - **回退入口** = `topology.md §十`（旧）/ `§十六 16.9`（深化轮）/ `spec.md §十一` / 本文件 §六。

---

## 四、认知分区

### 4.1 阅读记录（只做事实摘录，不做判断）

- `_contract`：L2；双轨；R1–R10；术语单点；FC1–FC14；WP0–WP5；红线；委派拓扑（M1–M4/R1 按文件切分）。
- 9 篇依据：9 条裁决（含「不做 MVP，走北极星」「不要固定关键词/任务域」「人类签名可选」「550k 实测已授权」「投机机制须 domain-agnostic」）；P0/P1/P2/P3 待修；D-1~D-4；G-RPO-1~6；五个裁决点（safe/r_hi=0.70/IG7/稀有事件/550k）。
- f32/f37 参考：四锚结构、点级矩阵、MIS、台账字段、双通道、器械自检、红先证。

### 4.2 诊断草稿（允许修改；同时作为静默记录层）

- **为什么 9.9 必须标恒等式**：`R%·D_exp = α_ret·H·100/2` 是模型恒等式（H=90d），不是拟合；一旦标 `[拟合]`，后续预算/验收会被错误外推。
- **为什么 D 单位要钉死**：四口径 `D_rpo/D_gap/D_q/D_exp` 混用可差 2–6×；`D=D_exp=gap/2` 是单点定义，滑块/默认值/预算全依赖它。
- **为什么 Track A 不是降级**：Track A 是最低安全网（sidecar + 五时点 + 逆向补丁 + scope），Track B 是最终产物（DJCT/保留/R(D)/去重/滑块）；Track A 的最小截面必须是 Track B 的可验证子集，否则双轨会变成两套语义。
- **为什么红队要同文件串行**：R1.W5.1/W5.2 都写 `R1_redteam.md`；同文件并发会后写覆盖先写，故设串行令牌。
- **为什么 M4 内部是严格链**：`tasks/checklist` 引用 `spec` 的 FC 编号，`note/README` 引用前三者；先定形再执行面再索引，避免编号漂移。
- **T1 修复轮口径变更（2026-11-03，S-3/S-7/S-8/S-9）**：① `cui.control` 六方法全名统一为 `_contract §11.3`（消 `capability` 别名；影响 `spec §14.2` / `05 §F.4` / `06 §0.4`）；② `06 §A.5.6 density` 与 `§B.5.1 theta.density` 确认为**同一旋钮**，默认统一为 `D=4h ⇒ 0.0625`（原 `1.0` 为历史引文，已在变更区说明；消除 16× 默认冲突）；③ D 分位单位钉死：μ/σ 为 **ln(秒)**，`D_hours = min(cap_hours, exp(μ+zσ)/3600)`（`00 §1.6` / `05 §B.3` / `06 §B.3.3` + 静态断言）；④ `spec §三`/`§14.2`「逐字」改为「摘要（以 `_contract` 为准）」。影响面 = WP1 host 钳位/σ 预算直接消费；**不改变 R1–R10 冻结裁决与 FC 语义**。

### 4.3 审查记录（**只追加不修改**）

- 2026-11-03：T1（GN-004）= **未拉起**；当前不可判定。**R1 红队已跑**：HARD=6 / SOFT=12 / NIT=6；GL 已修 HARD S01–S06（详见 `R1_redteam.md`）。**R1 红队 ≠ GN-004**，不代其裁决。
- 2026-11-03（深化轮 v1.2）：**M1–M4 深化完成**（M1 `ses_e6077449fffe2qw7BUQHyhvUH4` / M2 `ses_e6077244affeeq8qU0GwE68Cj7` / M3 `ses_e6076f40effeCO7J3oW232ofYW` / M4 `ses_e606d5443ffesH6jmvCgX2AZ8L`）。**R1 深化复审已跑**（`ses_e60677cd1ffeZP7i3mBW7QxUoK`；§九：HARD=0）。M4 产出 `07_GN004_SELFCHECK.md`：**HARD=0 仅自检口径**，**不代 GN-004 裁决**；T1 仍未拉起。设计/规格审查 ≠ 实现验证；Track A/B 未落地。
- 2026-11-03（T1 独立审查 + 修复轮）：**T1（GN-004）已由独立会话拉起并出具报告** `08_GN004_T1_20261103.md`——结论 **CAUTION-PASS（警示放行）｜HARD=0｜SOFT=11｜NIT=8**（非 T3；FC3–FC14 执行期缺口未计 HARD）。修复轮按 S-1..S-11 / N-1..N-8 做最小修补（见 `07` 修复登记）；**状态仍 = 未闭合；V1 待人类裁决；不代人类 [V]**。
- 2026-11-03（V1 冻结 + WP1）：**V1 = 已批准（人类裁决）**；执行写面改为 `modules/模块14_崔判官系统/**`；WP1 组级 lead **`ses_e5e572be4ffesXFTQCkIxvcQQx`**，叶 V/H/S = **`ses_e5e546441ffeIqxcBiqlAiR0mo` / `ses_e5e544290ffejRhWpQOLXjyUtu` / `ses_e5e54107affeGEZJs25ktkcnBH`**；90 tests 全绿、29 组 RED/GREEN `pair_ok`；证据 `modules/模块14_崔判官系统/evidence/wp1_*.json`；**WP1 未闭合**（待独立审查）；A8′ 按 02/03 预注册（≥0.20）+ A-CAL-01 空策略 oracle 分离；DE 18.55% 未复现登记为 `[推导]`/不可判定（主判据 corrected≤0.05 成立）。
- 2026-11-04（细化轮 + GN-004 T1'）：人类批准自建统一底座（取消活性 Track A/B；`cui.core` + 双适配 opencode/eurekaagent；分层 root HAMT/Merkle/分片；Python 核心 + Rust 热路径 + 纯 Python 回退；IDE 时间线 + Monaco）。GL-REFINE = **`ses_e5ddacebeffeE0WOYpHYrLDKou`**；叶 A/B/C/D = **`ses_e5dd9792effep5HnOHHDGmsFOu` / `ses_e5dd94cdeffepZ4wSrBRsrQTwp` / `ses_e5dd92912ffexNdseJXgeAQ8YZ` / `ses_e5dd8f8b0ffeOfA4tLvnTHFtvh`**；产出 `11`–`15` + 四件套追加（`_contract §14` / `spec §十六` / `topology §十七` / `tasks §九` / `checklist §十`）。GN-004 T1' = **`ses_e5dce4acaffeQ8cRuxxIOpqrvz`**：T1' BLOCK 7 HARD → R2 BLOCK 2 残留 → **R3 CAUTION-PASS（无 HARD）**；剩余 SOFT/NIT 非阻断。**细化 spec 未闭合；WP7–WP13 未开始；V1.1 待人类裁决。**
- 2026-11-04（三路专项审查，V1.1 前置门）：**Git 兼容** = **`ses_e5d9a336affe03OtwcYhnLcetN`**（`16`：HARD 6/SOFT 7/NIT 3；`cui.adapters.git` 有名无契约、root↔git 无映射、`05` 残留、建议 Defer/Narrow）；**算法** = **`ses_e5d9a19c1ffeknTUuBcRmhyFfX`**（`17`：HARD 13/SOFT 19/NIT 6；O(1)/O(Δ) 不成立、哈希漏元数据、proof 可自证、blame 失真、GC 误删窗口、阈值二套、9.9 循环、zstd OID、550k 单 shard、DE 未复现）；**意图漂移/过度建设**（GN-004）= **`ses_e5d99fe9bffeitJDgEnIyngTuZ`**（`18`：HARD 1/SOFT 8/NIT 5；FC19–26 缺 RTO/SA/sparse-recovery，FC8 被假吸收；Rust/分片/开源无 V1 消费者；重心漂移）。**V1.1 前置门未过；建议范围收敛或全范围修 20 HARD 后再冻结。**
- 2026-11-04（全方位修复 R1 + 三路复审 R2）：人类裁“全方位修完”。GL-FIX-FULL = **`ses_e5d92fc5affeJNYcdydLOMA5o2`**；叶 A Git = **`ses_e5d91af8dffeJgRovOiWcVlFI6`**、B 算法 = **`ses_e5d91820bffeaPsctX5Mwe2Ci1`**、C 意图/FC27 = **`ses_e5d916355ffemULYoHZS1tSprt`**、D 测试/红队 = **`ses_e5d91432affeHERWf39QgRIqU1`**、E 性能 = **`ses_e5d9126f1ffeR28j2TbUMWSPOQ`**。三路复审 R2（同原审计 ID）：Git **BLOCK**（HARD-N1：A-GIT case ID 多重定义）；算法 **BLOCK**（H-ALG-01/02/03/04/05/08/10/11/13 仍存在 + NH-01..06；修复未就地合并进活性正文）；意图 **BLOCK for V1.1**（H-01/FC27/FC8 规格层已修；新 H-R1：测试/红队仍 `[计划]`，未落 YAML/未注册 runner）。R2 汇总 = `22_专项复审_R2汇总.md`；**第二轮集成修复进行中；V1.1 未提呈。**
- 2026-11-04（R2/R3/R4/R5 集成 + 终审）：三路专项复审最终收敛为 **Git PASS、算法 CAUTION-PASS（无 HARD）、意图 CAUTION-PASS（无 HARD）**；GN-004 T1' **R5 = CAUTION-PASS，无 HARD**；**20 项 HARD 已在活性正文全部消除**（Git 6 + HARD-N1、算法 13 + NH-01..09、意图 FC27/FC8 部分吸收）。测试升级：6 YAML / 32 case 落盘并注册，`runner --list=102（A77/B25）`、`load_errors=[]`；`red_first=pending_harness`（未冒充已跑）。性能预注册 `19` 就绪（12 组假设；RTO/SA/稀疏/事件/550k/IDE/native/git/GC）。剩余 SOFT/NIT：S-15-R（`15/21` 状态文本滞后）、README 旧计数 47/70（实际 61/102）；CP5 执行级证据（FC27/19/20/WP7–WP14）与人类 [V] 未发生。**V1.1 spec 冻结待人类裁决；仍不宣称闭合。**

### 4.4 终态处理

- **未到终态**。规划产物已落盘，待并入 + 审查；不删除、不归档。

---

## 五、降级声明（如有）

- **GN-004**：T1 **已拉起**（`08_GN004_T1_20261103.md`：CAUTION-PASS；HARD=0/SOFT=11/NIT=8）；本文件与四件套**未声明 GN-004 通过**；**当前三值 = 未闭合；V1 待人类裁决**。若 GN-004 工具位不可用，按「如实登记当前不可判定 + 主线程告知人类 + 人工 checklist 替代」降级，**不得伪装通过**。
- **Skill 工具位**：本 M4 叶未触发需强制调用的 Skill（规划四件套按模板/契约直写）。
- **装置**：规划期无 live/无 dev；`test_reports/**` 未写（按红线只引用）。
- **子代理**：规划期由 GL 拉起 M1–M4（并行）+ R1（wave-2），`task_id` 已逐字回填 `tasks.md §四`；叶由各 lead 内联执行（无独立 task_id）。执行期 T1–T5 待拉起并回填。
- **深化轮（v1.2）**：W1 [P-D1] 已拉起 M1/M2/M3（真实 `task_id` 回填）；W1.5 GL 合并 `06B`→`06` 并删除临时件；W2 M4 本叶执行（`task_id` 已回填 `ses_e606d5443ffesH6jmvCgX2AZ8L`）；W3 R1 已拉起（`ses_e60677cd1ffeZP7i3mBW7QxUoK`）。**未编造任何 `ses_` ID**。
- **深化轮 GN-004**：`07_GN004_SELFCHECK.md` 为 M4 自检，**不是 GN-004 执行记录**；HARD=0 仅自检口径。若 GN-004 工具位不可用，仍按「如实登记当前不可判定 + 主线程告知人类 + 人工 checklist 替代」降级，**不得伪装通过**。
- **深化轮装置**：runner 仅 stdlib、只写系统 temp、不连 4096/8770、不 kill/重启共享核桥；本轮未跑 live 注入（未接线）；`test_reports/**` 未写。

---

## 六、失败回退点

| 触发 | 回退到 |
|---|---|
| `_contract` 术语/裁决/FC 变更 | 回 `_contract` 原文；重写 spec/tasks/checklist 对应节 |
| 四锚/双轨实际内容与契约不符 | 回 M1/M2/M3 对应产物；M4 只改引用，不臆造 |
| T1 阻断 | 按 GN-004 指出的位置修正后复审；不跳过 |
| FC↔WP 覆盖出现漏/余 | 回 `checklist.md §一` 重算双向覆盖 |
| 双轨边界被推翻 | 回 V1 冻结结论；不自行改判 R1–R10 |
| R1 发现 HARD | 回对应规划产物修正；重跑 R1 |
| 执行期判据不达标（未来） | 回该 WP 上一绿检查点（`topology.md §十`） |

---

## 七、证据落点

| 内容 | 主落点 | 第二落点 |
|---|---|---|
| 四件套/note/README | `.trae/specs/f38-cui-panguan-system/**` | 本文件 §三 |
| 术语对账（FC1） | `checklist.md §一` + `spec.md §〇/§二` | 本文件 §4.1 |
| R1–R10 / 归属（FC2） | `spec.md §2.2/§2.3` | `_contract §2/§3`（引用） |
| 点级矩阵/冲突图/MIS | `topology.md §三/§四/§五` | 本文件 §3 |
| 台账（task_id） | `tasks.md §四` | 本文件 §二（待回填项） |
| 双通道计划 | `tasks.md §六` + `checklist.md §六` | 本文件 §五（降级） |
| 执行期证据（未来） | `test_reports/**`（登记） | `checklist.md §八` |
| 深化轮工程规格（FC15） | `06_工程规格.md` + `SA-15-*` | `checklist.md §一/§八` |
| 深化轮测试体系（FC16） | `04_测试与红队.md` + `scenarios/runner.py --list` | `checklist.md §一/§六/§八` |
| 深化轮拓扑/台账（FC17） | `topology.md §十六` + `tasks.md §四` | 本文件 §二/§三 |
| 深化轮自检（FC18） | `07_GN004_SELFCHECK.md` | `checklist.md §一/§七` |

---

## 八、统一底座细化轮（v3 · 2026-11-04 · append-only）

### 8.1 工程过程

1. 读入：`20261103_模块14_WP2_root后端决策说明.md`（全文；§20 讨论 / §21 裁决）+ `_contract §13` + 四件套 + `06 §0/§1/§A/§B` + `04` + `scenarios` + `modules/模块14_崔判官系统/**`（只读）。
2. 人类裁决：自建统一底座；取消活性 Track A/B；分层 root；Python+Rust；IDE 时间线；双适配；深化后 GN-004 T1'。
3. GL-REFINE `[P] P-R1` 拉起四叶（文件级隔离）：A 架构/存储/root（`11`）、B 运行时/适配器（`12`）、C IDE 时间线（`13`）、D 验证/红队（`14`）；各交 `_refine_fragments/*`。
4. GL 单点合并：`_contract §14` → `spec §十六` → `topology §十七` → `tasks §九` → `checklist §十` → `06 §U` → `04 §10` → `scenarios/README §5` + `refine_unified_plan.md` → `README §七` + 本节 → `15_GN004_READINESS.md`。
5. GL 自审：FC19–FC26 ↔ WP7–WP13 双向覆盖 / 术语对账 / 证据等级 / 双通道 / 写面 / 未判定 Top 5。

### 8.2 交接状态（三值）

- **单元** = **未闭合**；**WP7–WP13** = 未开始；**CP4** = 未闭合；**T1'** = 未执行（当前不可判定）；**V1.1** = 待人类裁决。
- **产物齐备**：`11`–`14` + `15` + `_contract §14` + `06 §U` + `04 §10` + 四件套 §十六/§十七/§九/§十 + `scenarios/refine_unified_plan.md` + `_refine_fragments/*`。
- **未闭合项**：① WP7–WP13 实现未开始；② Rust/PyO3 对拍未实现；③ IDE API 未实现；④ 开源许可证未定；⑤ 旧模块迁移未实施；⑥ 68 新 case 未入 runner；⑦ T1' 未执行。

### 8.3 调度记录（只追加不改）

- 2026-11-04（细化轮）：GL-REFINE 拉起 A/B/C/D 四叶（`[P] P-R1`，文件级隔离；纯文档/静态；runner 只读 stdlib）。
  - A = **`ses_e5dd9792effep5HnOHHDGmsFOu`**
  - B = **`ses_e5dd94cdeffepZ4wSrBRsrQTwp`**
  - C = **`ses_e5dd92912ffexNdseJXgeAQ8YZ`**
  - D = **`ses_e5dd8f8b0ffeOfA4tLvnTHFtvh`**
  - **未编造任何 `ses_` ID**；由 GL 从 `task` 工具结果逐字抄录。
  - **拓扑性质（2026-11-04 修订）**：A/B/C/D 同波 `P-R1`；**D 无严格前置**（判据从冻结 `_contract §14` 独立起草），最终对账在 GL `R-W3`。
- **R1 红队 ≠ GN-004**；`15` 为自审 + 输入清单，**不代裁决**；T1' 由主线程独立拉起。

### 8.4 诊断草稿

- **为什么统一底座不是「又一层包装」**：`cui.core` 拥有 journal/checkpoint/root/rollback/coverage/retention/policy 的**语义**；两个适配器只做宿主映射。语义单点避免「两套底座」漂移。
- **为什么分层 root 是结构下限**：平铺 manifest 的 O(F) 全量序列化/无子树复用/无 proof/无分片，在 70k/550k、集群、IDE 人机视图上会成全局瓶颈；HAMT+Merkle+分片提供 O(Δ)、子树复用、proof、分片并行。
- **为什么 Python 拥有语义、Rust 只加速**：语义层需要可读/可测/可开源；热路径（HAMT/Merkle/diff/CAS/550k）用 Rust 获得性能但**不改变语义**；纯 Python 回退保证可移植/可调试。
- **为什么 IDE 不改成 git diff**：git diff 是文件/commit 级，无法表达「hunk 由动作 A 引入、动作 B 调优」；CUI timeline 才是动作级抽象；git 仅可选导出。
- **为什么旧 FC 只标吸收不删除**：保留历史判据与证据可追溯；新 FC 统一按「底座+双适配」重写；删除会造成证据链断裂。

### 8.5 证据落点（v3 追加）

| 内容 | 主落点 | 第二落点 |
|---|---|---|
| 统一底座架构/存储（FC19/FC20） | `11` + `06 §U` | `15 §2` + `checklist §十` |
| 运行时/双适配/Python-Rust/迁移（FC21/FC22/FC24/FC26） | `12` + `06 §U.11–§U.13/§U.15` | `15 §2` + `tasks §九` |
| IDE 时间线（FC23） | `13` + `06 §U.14` | `15 §2` + `checklist §十` |
| 验证/红队（FC25） | `14` + `04 §10` + `scenarios/refine_unified_plan.md` | `15 §5` |
| T1' 就绪 | `15_GN004_READINESS.md` | `note §8` |

---

## 九、全方位修复（v4 · append-only，2026-11-04 · GL-FIX-FULL）

### 9.1 工程过程

1. 人类 2026-11-04 裁决：**不收敛范围，全方位修完 20 HARD（Git 6 / 算法 13 / 意图 1）**；升级过饱和机械化测试、MDLT、红队剧本；新增性能预注册专项；不采用 16/17 号的 Defer/Narrow。
2. GL-FIX-FULL 拉起 5 叶（文件级隔离，`P-FIX`）：A Git / B 算法 / C 意图·FC27 / D 测试·红队 / E 性能预注册；叶只写自文档 + `_refine_fragments/*`。
3. GL 单点合并：`_contract §15–§18`、`spec §1.2/§16`、`topology §17.11`、`tasks §9`、`checklist §10`、`06 §U.17`、`04 §10.8`、`scenarios`、`15 §12`、`18 §七`、`21`。
4. 产出：`16A_Git兼容修复方案.md`、`17A_算法HARD修复方案.md`、`18A_意图与FC27修复方案.md`、`19_性能预注册专项.md`、`20_测试与红队升级.md`、`21_全方位修复记录.md`。

### 9.2 交接状态（三值）

- **20 HARD**：均有 **spec 级修法 + 可机判 oracle**（逐条 `21 §一`）；**未经过 Git/算法专项复审、未经过 GN-004 R4** ⇒ **不得写 HARD=0**。
- **FC/WP**：FC27 抗灾不变量→WP14；FC28 测试/红队升级→WP13；FC29 性能预注册→WP13；FC5/FC8 = 部分吸收（FC27-B/C）。
- **测试**：`--list` 实测 **102（A=77/B=25）**；本轮落盘 **32**；全量投影 **170（A=138/B=32）**；external `red_first_status=pending_harness`。
- **阈值**：FC19 门 10/50/300ms；20/100/500 = 告警线；550k 门 600s/150MB/1GB；300s/256MB 设计目标。
- **三值**：**未闭合**；WP7–WP14 未开始；R4 未执行；V1.1 未裁决。

### 9.3 最终结果 / 未闭合项 / 接续入口

- **已落盘**：`16A/17A/18A/19/20/21` + 四件套/`_contract`/`06`/`04`/`scenarios` 合并。
- **未闭合**：Git/算法专项复审未做；GN-004 R4 未执行；人类 [V] 未发生；WP7–WP14 实现未开始；RTO/SA/稀疏/事件/五时点/性能均 `[未实测]`；Rust/Git 实现未开始。
- **接续入口**：`21_全方位修复记录.md` → `15 §12` → Git/算法专项复审 → GN-004 R4 → 人类 V1.1。

### 9.4 委派台账（真实 `task_id`）

| 叶 | `subagent_type` | actual agent id | 状态 |
|---|---|---|---|
| A Git | `general` | **`ses_e5d91af8dffeJgRovOiWcVlFI6`** | 已完成（未闭合） |
| B 算法 | `general` | **`ses_e5d91820bffeaPsctX5Mwe2Ci1`** | 已完成（未闭合） |
| C 意图/FC27 | `general` | **`ses_e5d916355ffemULYoHZS1tSprt`** | 已完成（未闭合） |
| D 测试/红队 | `general` | **`ses_e5d91432affeHERWf39QgRIqU1`** | 已完成（未闭合） |
| E 性能预注册 | `general` | **`ses_e5d9126f1ffeR28j2TbUMWSPOQ`** | 已完成（未闭合） |
| GL | 主线程（非 subagent） | 本会话 | 进行中（待专项复审） |

### 9.5 诊断草稿（为什么这样修）

- **为什么全范围不 Defer**：人类明确裁决；Defer 会把 Git/算法面留成隐性债务；修法是「保留能力但限定边界」（Git 只读导出、适配器本地协议、非 root 权威）。
- **为什么 FC27 单独挂 WP14**：FC19–FC26 是机制级；FC27 是结果级；挂 WP8/WP13 会重演「机制正确=抗灾达成」的假吸收。
- **为什么阈值单点**：10/50/300 与 20/100/500 并存会让执行者无法判定门；现冻结 10/50/300 为门，20/100/500 仅为告警线。
- **为什么 05 必须改**：`root = git tree OID` 是历史设计文本，但未标历史会被误实现；已加 banner + 就地限定为 `manifest_oid`。

---

## 十、A 确定性闭环收口（append-only，2026-11-04）

### 10.1 工程过程

1. 读入：`_contract` / `spec` / `checklist` / `tasks` / `note` / `20261104_模块14_F38闭合口径裁决说明.md`（§二–§五）/ `20261104_模块14_MDLT事故复盘与工艺修订.md` / MDLT v2 §B-增补15 / `evidence/**`。
2. 修迁移缺行：`cui/migration.py::_TRACK_B` 增 `journal.py -> REFACTOR -> cui/core/journal.py`；映射 51→52；测试 `KNOWN_UNMAPPED` 清空、判据改 complete。
3. 收敛 legacy 计数：`_contract §14.7` / `spec §16.5` 的 18→14（在盘实测），两文件 append-only 登记（`_contract §19` / `spec v1.5`）。
4. 修 native 测试器械：`_EvidenceTest.run()` 兼容 pytest/unittest；selector 默认期望对齐「unset=fallback」。
5. 复跑并重生成证据；GN-004 R4 独立提交；四锚三值对齐。

### 10.2 交接状态（A 口径三值）

- **A 口径可闭合**：迁移完整 / legacy 14 / CUI 208 tests / 抗灾 5/5 / 红队 45-0-8 / import 四零 / 性能门 / proof / native 单平台。证据 = `checklist §11.1`。
- **未实测 / 不可判定**：550k 冷建、三平台 native CI/wheel、F38 专有 live sidecar 环（FC21/FC25 B-U CUI 环）；FC22 三平台未闭合。证据 = `checklist §11.2`。
- **仍未闭合**：单元 = **未闭合**；CP4/CP5 = **未闭合**；WP7–WP14 全量实现未完成；人类 [V] 未发生。证据 = `checklist §11.3`。
- **GN-004 R4**：**CAUTION-PASS / 警示放行｜HARD=0｜SOFT_BLOCK=0｜SOFT=1｜NIT=5**。治理路径两次返回「当前不可判定」（审查未完成，已如实登记）；补拉 GN-004 子代理 `ses_e5ab6a9d3ffe6laUHnfiuJTpR7` 完成独立审查。完整六字段 = `test_reports/f38/gn004_r4_review.md`。**执行者不自行宣称闭合；不代人类 [V]；A 口径 HARD=0 ≠ FC19–FC29/CP5 全量闭合。**

### 10.3 最终结果 / 接续入口

- **已落盘**：迁移/legacy/native 修复 + 全量回归证据 + 四锚 A 口径登记 + rules-6 变更档 `20261104_模块14_F38A确定性闭环收口.md`。
- **接续入口**：`checklist §11` → `tasks §10` → GN-004 R4 终态 → 人类 V1.1 裁决（A 口径不等于 V1.1 全量签收）。

---

## 十一、URSL P1 底座加固（append-only，2026-11-04）

### 11.1 工程过程

1. 读入：URSL 四锚 + note + 推演 §十一；F38 `_contract` / `11` / `12` / `14`；模块14 `cui/core/{runtime,rollback,checkpoint,retention,coverage,journal,residue}.py` + `cui/api.py` + 测试。
2. 实施：G1（CAS + journal reverse_delta + attach 重放）、G2/G4/G5（rollback 注入/降级/归一）、G7（DAG 边 + 遍历）、G8（residue ledger）、G10（keep-set pinned）、G9（control undo/restore）。
3. 通道 A：新增 23 用例（含真子进程 fresh-process undo、红先证矩阵、契约回读、器械自检、URSL-FC30）；全量 **231 passed / 113 subtests / 57.86s**，208 既有零回归。
4. 证据落 `test_reports/f38/ursl_p1_20261104/**`；变更档 `20261104_模块14_F38URSLP1底座加固.md`。

### 11.2 交接状态（三值）

- **G1/G2/G4/G5/G7/G8/G9/G10 = 未闭合**（实现 + 通道 A 证据已落；**GN-004 T2 未执行**）。
- **URSL-FC30（P1 范围）= 机制闭包候选**（U6/U9/U10/U11；不替代 FC27）。
- **P2a-1 不在本批**（URSL `tasks §十` 记录另一叶已实施、待独立复核）；**P2b redo/compact/fork 未开始**；V-URSL-3 未裁（P1 不需要）。
- **待 F38 owner**：`_contract` append `cui.control/1.1.0`（本轮写面不含 `_contract`）。

### 11.3 最终结果 / 接续入口

- 产物：模块14 代码 + 测试 + `test_reports/f38/ursl_p1_20261104/**` + F38 四锚 §16.8/§十九/§十一/§十二/§十一。
- 写面合规：仅模块14 + F38 四锚 + 本批证据；未改 f28/模块0/模块3/cherry/public；未起 dev、未碰共享核/桥、未 git。
- 接续：GN-004 T2 → `_contract` 1.1.0 append → P2a-1/P2b。


---

## 十二、单写锁 / 默认阻塞 / 抢占记录（append-only，2026-11-05）

- **做到哪了**：新增 `cui/lock.py` + `cui/core/lock.py`；`create_runtime` 接线锁/只读存储；`WorkspaceRuntime.write_session` 覆盖 ingest/checkpoint/marker/rollback/residual；op 帧与崩溃恢复；`ControlServer.undo/restore/recovery` 默认阻塞与 preempt；`RollbackExecutor` 安全点取消。
- **为什么**：排查轮已证无锁真实竞态（进程内 120/120；跨进程 `CUI-E-302`）；人类裁默认阻塞 + `--priority=preempt`。取消只能在路径边界，硬中断会造成半写/半验证。
- **未闭合项**：跨进程 preempt 只能请求取消（只读 joiner 需等写者释放后重试）；`ingest` 受锁但不落 op 帧；V-URSL-3 传输未接；跨机 lease 未做；GN-004 未执行。
- **证据**：`test_reports/ursl/lock_20261104/**`（F38 `264 passed / 113 subtests`；模块3 `499 passed / 16 skipped`；xproc 3/3；red 5/5；自检 PASS）。
- **接续**：主线程拉 GN-004 复核；不得由本叶宣称 F38/URSL 闭合。

---

## URSL T2 阻断回修（append-only，2026-11-05）

- **范围**：`cui/api.py`、`cui/cli.py`、`cui/lock.py`、`cui/compat.py`、`cui/core/{runtime,residue,retention,lock}.py`；不发散到其它 F38 行为。
- **取消/抢占收据**：F38 执行结果保持 `status=partial` + `cancelled` + `coverage=partial`；P2a 收据映射为 `status=applied + verdict=partial`，不抛 `ReceiptError`、不假 complete。
- **residue 窗口**：`ResidualLedger.summary_for(..., until_seq=head.seq)` 按 session + `(target.seq, head.seq]` 返回本次操作切片；不再只精确 root/seq。
- **priority**：execution envelope 的 `priority` 由 `_plan_and_meta` 读取；`ControlServer.undo(priority=None)` / CLI default None 时使用 envelope 值。
- **RTO/SA**：FC27 实测前 `rto_ms=null` / `sa=null`，不写 0/1.0。
- **retention**：git 式分级 small/medium 改为 OR（≤8 或 ≤16MB；≤32 或 ≤128MB）；仍只分级，不实际删除。
- **P2**：`TrackARuntime.read_only` 反映 runtime；`put_settings` 受写锁；`core/lock.py` 去静态 re-export（`check_imports` core_io 盲区）；`pid_alive` ACCESS_DENIED 视为存活；CLI bare plan 提升 P2a keys；`_load_executions` 重放 cancelled/partial。
- **回归**：F38 `273 passed / 113 subtests`；模块3 `508 passed / 16 skipped`；import boundary `cycle=0 adapter_to_core=0 host_leak=0 core_io=0`。
- **证据**：`test_reports/ursl/t2_repair_20261104/**`。
- **三值**：本批执行态完成；F38/URSL 整体 **未闭合**（待 GN-004 T2）。

---

## URSL T2-R3 回修批（append-only，2026-11-05）

- **做到哪了**：T2-R3 三审剩余的 P0（`confirm_receipt` 假完成）已修；P1 文档状态/§13 交叉引用、P2 一致性已修。
- **为什么**：`confirm(accept)` 只能移除「confirmation=pending」一个 partial 原因；`cancelled`/`preempted`/`coverage=partial`/leg 非 ok/verify 失败均为独立证据，必须继续压低 verdict（fail-closed），否则产生假 complete 且 schema 投影报错。
- **修复**：`_has_partial_evidence` + `cancelled` 传入 `_compute_verdict`；`verify_passed=False` 落 `OBS/verify_all` residual；补 schema 投影反例测试、红先证第 7 例、器械自检三向。
- **回归**：模块3 `512 passed / 16 skipped`；F38 `273 passed / 113 subtests`；F38 P0+lock `42 passed`；validator 正 23/23、反 44/44；red 7/7；self-check PASS。
- **证据**：`test_reports/ursl/t2r4_repair_20261104/**`。
- **未闭合**：GN-004 T2-R4 未执行；取消同 key noop 语义、`preempted` 独立语义、verify 证据是否升一等字段/版本推进、A-GAP-2、V-URSL-3 待后续。
- **接续**：主线程再拉 GN-004 T2-R4；本叶不自报 `task_id`、不宣称闭合。

---

## URSL T2-R5 终修批（append-only，2026-11-05）

- **做到哪了**：GN-004 T2-R4 复审轮 = 警示放行（无 SOFT_BLOCK）；P1-1（`status=partial` 无 cancelled/coverage 的同类假完成）与 P1-2（`preempted`/`coverage` 不对称）已修；文档 P2 已修。
- **P1-1**：`apply_plan_result` 把 `status∈{partial,cancelled}` / `coverage∈{partial,undecidable}` 持久化为 receipt `coverage=partial`；`status=partial + coverage=complete` 亦降级；`confirm(accept)` 不得翻 `complete`。
- **P1-2**：`preempted` = 审计属性（非 partial 证据，原「独立语义待裁」在此裁定）；成功抢占 + 全部 applied + `accept` → `complete`；`coverage=partial|undecidable` = partial 证据，apply/confirm/schema 三处同源。
- **回归**：模块3 `521 passed / 16 skipped`；F38 `273 passed / 113 subtests`；F38 P0+lock `42 passed`；validator 正 25/25、反 45/45；red 7/7；self-check PASS（import boundary 0/0/0/0）。
- **证据**：`test_reports/ursl/t2r5_repair_20261104/**`。
- **接续**：主线程做最终 GN-004 确认与 G2；本叶不自报 `task_id`、不宣称闭合。

---

## URSL P2b + V-URSL-3（append-only，2026-11-05）

- **做到哪了**：F38 双腿接线完成——`cui/session_leg.py`（协议 + 诚实未接默认）、`ControlServer` 注入 `session_executor`、`_execute_plan` 拆分 session/artifact 两腿、session ops 路由（abandon/restore_tombstone/reexpand/restore_message）。V-URSL-3 人类裁 **C 混合**；传输层在模块3，F38 不 import。
- **为什么**：note `P0R-O6` 记录「F38 当前把双腿都交给 artifact 执行器」；P2b-1 要求 session 腿接线，且未接时不得伪报 complete。f28 会话/消息执行器尚未接入，故默认诚实 partial。
- **fail-closed**：session 腿 ok 需 conflict/skipped 空 + declared refs 全覆盖（set 比较，重复 applied 不掩盖缺路径）；异常/非法 status → failed；顶层 status 任一脚非 ok → partial。
- **未闭合项**：真实 F28 session 执行器、传输宿主/UI、统一 receipt store、F5/F8 ACCEPT-RISK。
- **四锚读取**：已读 URSL + F38 四锚 + note 原文（2026-11-05），未只凭摘要执行。
- **证据**：`test_reports/ursl/p2b_20261105/**`；F38 全量 286/113，URSL 定向 52，import boundary 0/0/0/0。
- **接续**：主线程 GN-004 + G2；本批不宣称闭合；不自报 `task_id`。

---

## URSL T2-R6 条件性 P1 回修（append-only，2026-11-05）

- **做到哪了**：`_plan_paths` 不再把未列 legs 的 `reversible`/`dependencies` 回落 artifact；`undo()`/`recovery()` 入口在副作用前校验 `legs == R ∪ D(R)` 且不相交，违规 blocked（`plan_legs_invalid`）；`RecoveryPlan.__post_init__` 补与 UndoPlan 同构的 legs 断言。
- **为什么**：缺失即默认 artifact 是 raw plan 可用的旁路，会把 session 对象当文件 revert；RecoveryPlan 缺对称断言则是同类缺陷的另一半。
- **未闭合项**：主线程最终确认 + G2；`BlockedReason` 无 `invalid_plan`（本批复用 `control_version_unsupported` + evidence）。
- **四锚读取**：已读 URSL + F38 四锚 + note 原文（2026-11-05）。
- **证据**：`test_reports/ursl/t2r6_fix_20261105/**`；F38 URSL 82，F38 全量 290/113，模块3 565/16，import boundary 0/0/0/0。
- **接续**：主线程最终确认与 G2；本批不宣称闭合；不自报 `task_id`。

---

## URSL P3.2 DR drill 交叉证据（append-only，2026-11-05）

- **做到哪了**：在真实 F38 FS 镜像（临时 worktree + data-dir + journal/CAS/ROOT，启用单写锁，不碰共享核/桥）跑 4 个 DR 场景：坏模型破坏模块 / 崩溃掉电（torn journal + torn ROOT 回退）/ torn journal+checkpoint tail（非 head restore）/ 分支分叉+quarantine。`compile_recovery(last_safe)` 选最近安全祖先，`ControlServer.restore(checkpoint_ref)` 执行；4/4 PASS，53 项检查（目标 MD5/探针/邻域/`public/` 排除/applied==affected/capability/tombstone/journal-ROOT/coverage/quarantine/redo/RTO-SA null）。
- **为什么**：P3.2 是 DR 面，不是 undo 验收；真实 FS 镜像暴露了 memory-backend 测试未覆盖的两个 P0——**DR-F1**（空 `preempt.json` 被当 wildcard cancel，locked FS restore 恒 partial）与 **DR-F2**（`reverse_delta` 的 checkpoint seq 被 journal 帧 seq 覆盖，fresh process 非 head restore `affected=[]`），均已在模块14 `cui/core/runtime.py` 最小修复并加回归。
- **对 FC27 的边界**：本 drill 只提供 **FC27-C 稀疏恢复 + journal/ROOT 一致性** 的补充证据；**FC27-A RTO / FC27-B SA 仍 `[未实测]`**（输出 `null`），FC27-D/E 未重跑；**FC27/CP5 三值不变（未闭合）**。
- **未闭合项**：FC27 RTO/SA 实测、FC27-D/E 重跑、独立 GN-004、人类 `[V]`、真实产品 UI/桥接入。
- **四锚读取**：已读 URSL + F38 四锚 + note 原文（2026-11-05）。
- **证据**：`test_reports/ursl/p3_2_dr_20261105/**`；F38 全量 290/113；模块3 undo 相关 143/4 skipped；import boundary 0/0/0/0；红先证 10/10；自检 16/16 OBSERVED。
- **接续**：主线程 GN-004 + G2；本批不宣称闭合；不自报 `task_id`。

---

## URSL P3.2 DR-F1/F2 写权追认（append-only，2026-11-05）

- **人类裁决**：2026-11-05 选 A 追认（`.trae/documents/20261105_模块0_S5收尾待裁事项.md` §一）：URSL P3.2 对模块14 `cui/core/runtime.py` 的 DR-F1/F2 修复视为 **F38 owner 授权写面**，代码保留、不撤不改。
- **边界**：仅 DR-F1（缺失 `preempt.json` = 未取消）与 DR-F2（reverse_delta 帧内 `checkpoint_root/checkpoint_seq` 重放优先）两处最小修复 + 聚焦回归；不扩大为模块14 全树写权。
- **证据**：`test_reports/ursl/p3_2_dr_20261105/**`；`.trae/documents/20261105_模块14_DR演练与底座修复.md`；URSL spec §十七 / checklist §二十二 / note P3.2 / topology T1 授权登记。


---

## S-D1 静态准备包（append-only，2026-11-07）

- **做到哪了**：S-D1 已完成 **V1.1 呈裁包 / Track A/B→统一底座实施计划 / external oracle 最小接线设计 / RTO·SA（FC27）测试设计 / 550k 授权清单**，落 `ledger/s_d1_package.md`。
- **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `note.md` 原文（2026-11-07T02:40Z）；同时读 00/01/02/03/05/06/04/scenarios/07/08/09、`_contract §2/§4/§5/§11–§19`、15/16/17/18/18A/19/20/21/22、`branch_gap_audit` f38 段、`test_reports/f38/**`。
- **关键结论**：
  1. **V1（2026-11-03）已批准 = 历史事实**；当前活性门 = **V1.1**（统一底座/FC19–FC29 扩展 spec 冻结），仍待人类裁决。若台账 “V1” 指 V1.1，则以本包为呈裁包。
  2. **V1.1 裁决点 D-01～D-15** 已逐条给出选项/推荐/影响面（范围阶段化、FC22 拆分、root 后端、shard/proof、Git、550k 门、RTO/SA、阈值、DE、9.9、ECE、oracle、术语、CP5、模块边界）。
  3. **Track A/B = 历史术语**；活性实施映射 = `cui.core` + `cui.adapters.opencode` + `WP14`（V1 最小安全网）+ `cui.adapters.eurekaagent`/native/IDE/OSS（V1.1/V2）。
  4. **48/48 UNDECIDABLE 根因** = runner 对 `external` 只记录不执行（`external_oracles_not_executed`）+ external 红先证 `not_run` + B live 只做端口自检；**不是产品失败**。最小接线 = oracle registry + `--execute-external` + 红先证/自检/证据；分 O-1（19 A 核心）→ O-2（29 红队）→ O-3（B live）→ O-4（FC27）。
  5. **FC27-A RTO / FC27-B SA 仍 `[未实测]`**（`rto_ms=null` / `sa=null`）；V1 抗灾 [V] 前必须按 §四设计实测，否则不得宣称抗灾达成。
  6. **550k 未授权/未执行**；V1 硬门 ≤600s/≤150MB/≤1GB，单轮/分片 ≤300s；>300s 逐轮授权 + F40 适配器；小样本 F-1K/10K/70K、RTO/SA 70k 可先行。
- **三值**：本叶静态准备包 = **已完成（静态）**；**f38 / V1 / V1.1 / FC27 / CP5 = 未闭合**；RTO/SA/550k/oracle live = **未实测/未接线**。
- **未闭合项**：D-01～D-15 未裁；RTO/SA 未测；external oracle 未接；550k 未授权；native/IDE/OSS/eurekaagent 未实现；DE 18.55% 未复现；跨域 0.061 未 held-out 重测；V2/V3/V4 未发生。
- **接续入口**：`ledger/s_d1_package.md` §一（呈裁）→ §二（Track 计划）→ §三（oracle 接线）→ §四（RTO/SA 设计）→ §五（550k 授权）；正式执行先过 `test_reports/_harness/test_entry_adapter.py`。
- **写面**：仅 `ledger/s_d1_package.md` + 本 note append；未写 `current-note.md` / `public/**` / 产品码 / rules / 根 `AGENTS.md`；未跑 live、未启动 550k、未宣称闭合。

---

## W2-D 全范围重规划 / 记录召回 / 复现归因（append-only，2026-11-08）

- **做到哪了**：按人类 D-01..D-15 裁决，把 f38 V1.1 重排为**全范围抗灾（FC19–FC29）+ 记录召回 + 复现归因 + external oracle**；权威重排件 = `ledger/w2d_full_scope_brief.md`；四锚已 append 对应区段（spec / tasks §十四 / topology W2-D / checklist §W2-D）。
- **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` 原文 + 本 note（2026-11-08 作业前逐份原文）；另读 `volume_04_alignment.md`、`DECISION_ALIGNMENT.md` 卷 04、`S5_REPLAN_v2.md`、`branch_gap_audit.md`、`_contract §15`（=`16A §15.1–15.12`）、`20261104_模块14_F38闭合口径裁决说明 §3.1/§3.1.1`、`ledger/s_d1_package.md`。
- **关键纠偏**：`s_d1_package` 的 D-01=A / D-04=A（最小安全网）已被人类否决；本叶按 **D-01 全范围 + D-04=B 全量** 重排，`shard_count=1` **不再作 V1 收窄判据**（仅过渡期临时运行配置）。
- **记录召回结果**：
  1. **D-05 = RECALLED**：`_contract §15` = `16A §15.1–15.12`；只读 export / 默认关 / 非 root / `GitExportPort` 不计 core 13 端口 / `root_to_git` deprecated 等价 / 不做 import；分歧清单空 → **不升 R**。
  2. **D-06 = RECALLED（部分）**：`20261104…裁决说明 §3.1/§3.1.1` + `03 §2.3` + `PREREG-CHG-06`；门 600s/150MB/1GB；单轮/单分片 ≤300s；>300s 逐轮 `approval_ref`；`10min/10G` 一次性窗口；「由 subagent 执行」未见逐字 → 身份当前不可判定。
  3. **D-09 = 数值 RECALLED，复现 PLANNED**：18.55% `[未复现]`；实测 ≈0.129；解析 ≈0.190；系统性线索 = 口径差（variance model）+ 实现缺陷（`n_eff` 抽样 + `n` 作 SE）。
  4. **D-10 = 未定位（记录缺失）**：未找到「subagent 对 9.9 恒等性二次确认」独立留痕；给二次检索路径 + 双层标签/勘误；不替代 `α_ret` 独立测量。
  5. **D-11 = 数值 RECALLED，计划 PLANNED**：0.028–0.061，阈值 0.06 不放宽；0.061 域 held-out 重测；p50/p95 用原始 runs。
- **三值**：本叶 = **已完成（静态规划/召回）**；**f38 / V1.1 / FC19–FC29 / CP5 = 未闭合**；RTO/SA/550k/external oracle/0.061 held-out/18.55% 复现 = **未实测/未接线/未复现/PLANNED**。
- **未决（当前不升 R）**：D-01/D-04 缩范围说服、D-05 V1 必须 import、D-06 记录不可得、D-09 复现失败改入口、D-10 升模型预测、D-11 系统性缺陷；均只登记升级条件，不触发。
- **写面**：仅 `ledger/w2d_full_scope_brief.md` + f38 四锚/本 note append；未写 `current-note.md` / `public/**` / 产品码 / rules / 根 `AGENTS.md` / 用户 `DECISION_SHEET.md`；未跑 live、未起 dev、未测资源、未启动 550k。
- **接续入口**：`ledger/w2d_full_scope_brief.md` §〇（逐项状态）→ §一/§B（全范围批次）→ §四–§十一（记录召回 + 复现/归因 + oracle）→ §R/§U（召回汇总/未决）；执行前先过 F40 适配器 + 资源门。
- **wall**：开工 `2026-11-07T02:40:27Z`；静态单轮 ≤5min；资源门 `avail=10930MB` 满足。

---

## W2-D2 external oracle / D-09 / D-11 静态实现（append-only，2026-11-08）

- **做到哪了**：把 W2-D 全范围计划落成**可执行 oracle/repro 证据准备**——external oracle 静态 registry（O-1 19 / O-2 29 / O-3 30 目标 / O-2b 6）、D-09 复现·归因 harness + **静态复算数值**、D-11 0.06/held-out/p50p95 harness、D-07 RTO/SA + 6 类灾难场景设计、D-01/D-04 全范围批次 + B 全量 shard/proof seam；落 `ledger/w2d2_oracle_brief.md`。
- **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` 原文 + 本 note（2026-11-08 作业前逐份原文）；另读 `w2d_full_scope_brief.md`、`s_d1_package.md`、D-09/D-11 证据（`02 V4.14/V5.3`、`03 DE-CORR/XD-ECE/RK-1`、`01 §2.2` W3-H、`17A H-ALG-13`）、`branch_gap_audit.md`、`scenarios/runner.py` 与代表 YAML、`test_reports/investigation/cui_spec_generalization_20261102/**`。
- **关键结论**：
  1. **D-12**：`runner --list=102（A=77/B=25）` 实测；O-1 19 / O-2 29 均在 runner 且含 external；O-3 B live 目标 30（**B-U-01..05 未入 runner**）；registry 只给**静态路由数据**（`wired=false`），未接线一律 `UNDECIDABLE(external_not_wired)`。
  2. **D-09（静态复算，`STATIC-COMPUTED`）**：当前实现 `corrected=0.0126 / uncorrected=0.1306`；H-ALG-13 目标（同一 `p_hat`）`corrected=0.0132 / uncorrected=0.15575`（Wilson 95% CI [0.15079,0.16084] **不覆盖 0.1855**）；解析 `1−Φ(1.96/√5)=0.19037`。⇒ **18.55% 仍未复现**；19% = 过散解析预测；差距 = 方差模型/口径差（系统性，非噪音）。主判据 `corrected≤0.05` 不删。
  3. **D-11**：5 域 clean ECE = coding .0418 / data_analysis .0279 / ops .0479 / writing .0358 / **unknown_tool .0612**（超阈 +0.0012）；阈值 0.06 **不放宽**；held-out 与 p50/p95（raw runs，≥1000 bootstrap 或 ≥30 runs）**未执行**；静态量级 san≈0.33×SE 更像边界抖动，但须执行归因。
  4. **D-10**：记录缺失引用链确认（`w2d §9.1/§R` → `01 §2.2` W3-H 勘误 → `checklist D-10` → 本 note §W2-D），**不造记录**、不替代 `α_ret` 独立测量。
  5. **D-07**：RTO/SA + 6 类灾难场景（+FC27-E）harness 只设计不执行；`rto_ms=null`/`sa=null`；FC27 未闭合。
  6. **D-01/D-04**：B1–B8 全 `未开始`；D-04=B 全量 shard/proof，split/merge、全 256 shard proof、550k 单目录标 `[未实测]/seam`；`shard_count=1` 仅临时运行配置。
- **三值**：本叶 = **已完成（静态设计/复算）**；**f38 / V1.1 / FC19–FC29 / CP5 / FC27 = 未闭合**；oracle / D-09 复现 / D-11 held-out·p50p95 / RTO·SA / 550k = **未接线 / 未复现 / 未执行 / 未实测 / 未授权**。
- **写面**：仅 `ledger/w2d2_oracle_brief.md` + 四锚/本 note append + `w2d_full_scope_brief.md` 指针；未写 `current-note.md` / `public/**` / 产品码 / rules / 根 `AGENTS.md` / 用户 `DECISION_SHEET.md`；未跑 live、未起 dev、未启动 550k。
- **接续入口**：`ledger/w2d2_oracle_brief.md §1`（registry）→ §2（D-09）→ §3（D-11）→ §4（D-10）→ §5（D-07）→ §6（批次/seam）；正式执行先过 F40 适配器 + 资源门。
- **wall**：开工 `2026-11-07T22:53Z`（`2026-11-08 06:53` CST）；D-09 数值复算 = 0.783s（纯进程内，非闭合证据）；文档写入 wall 见 brief §W。

---

## W2-D3 external oracle 接线（append-only，2026-11-08）

- **做到哪了**：把 W2-D2 的静态 registry 接成**可执行 external oracle**——新建 `scenarios/oracles/registry.py`（O-1 19 / O-2 29 / O-2b 6 / O-3 30 = 84 条，`(case_id, assertion_id) → callable`）；runner 新增 `--execute-external` / `--oracle-registry` / `--evidence-dir`（默认关闭）；`refine/b_u_01_05.yaml` 补 B-U-01..05 入 runner（`--list` 102→107，A77/B30）。落 `ledger/w2d3_oracle_wiring.md`。
- **四锚已读**：spec/topology/tasks/checklist 原文 + 本 note（2026-11-08 作业前逐份）；另读 w2d2/w2d brief + s_d1 §三 + F40 README + scenarios。
- **关键结论**：
  1. **结构接线 84**（O-1 19 / O-2 29 / O-2b 6 / O-3 30）；**fixture-ready = 0**；运行时一律 `UNDECIDABLE(external_not_wired)`（O-3 = `live_injection_executor_not_wired`）。
  2. **统一判定已实现**：全 pass + pair_ok + 自检→PASS；断言失败/red 恒真→FAIL；超时/自检失败/未接线→UNDECIDABLE；禁人工点选替代。
  3. **runner `--list` 对齐**：107（A77/B30），load_errors=[]；registry 84 全部命中 runner，`missing_from_runner=0`；23 out-of-scope（A-ALG/A-FIX/A-GIT/A-ROOT）保持未注册 → UNDECIDABLE。
  4. **B-U-01..05 已入 runner**（YAML 计划态，`red_first=pending_harness`），未执行注入。
  5. **不写 O-1/O-2/O-3 全 PASS**：无产品证据；registry 只做 dispatch + 证据契约。
- **三值**：本叶 = **接线已完成（结构）/ 静态验证通过**；**fixture-ready=0 / 运行时 UNDECIDABLE / f38·V1.1·FC·CP5 未闭合**。
- **写面**：`scenarios/oracles/registry.py` + `scenarios/refine/b_u_01_05.yaml` + `scenarios/runner.py`（受控扩展）+ `ledger/w2d3_oracle_wiring.md` + 四锚/本 note append；未写 current-note/public/产品码/rules/根 AGENTS/DECISION_SHEET；未跑 live。
- **接续入口**：`ledger/w2d3_oracle_wiring.md §五`（静态验证 V1–V9）→ §六（fixture 缺口）；正式执行经 F40 适配器。
- **wall**：静态只读 + 秒级进程内检查 + 单案 smoke（<2s）；文档写入 wall 见 ledger §八。

---

## W2-D4 external oracle 可执行 fixture（append-only，2026-11-08）

- **做到哪了**：把 W2-D3 的「结构接线 84 / fixture-ready 0 / 全 UNDECIDABLE」推进到**可执行 fixture**——新建 `modules/模块14_崔判官系统/oracles/{executable,run_oracle_fixture,verify_fixture_report}.py`；8 个 oracle 直接 import 真实实现求值（O-1 5 + O-2 3），RED=故意错误断言必须 False，GREEN=真实断言；证据写 `evidence/oracle/<case>/<assertion>.json`（UNDECIDABLE 只写 `_probes/`，**不伪装成 fixture**）。
- **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` 原文 + 本 note（2026-11-08 作业前逐份原文）；另读 `w2d_full_scope_brief.md`、`w2d2_oracle_brief.md`、`w2d3_oracle_wiring.md`、`s_d1_package.md`、`DECISION_ALIGNMENT.md`、`S5_REPLAN_v2.md`、`volume_04_alignment.md`。
- **`fixture-ready=0` 根因**：registry 的 `evaluate()` 只读预置证据、不执行断言；`evidence_root` 为空 ⇒ 全部 `external_not_wired:missing_fixture`。**缺的是执行生产者，不是 runner 参数**。
- **关键结论**：
  1. **执行 8 案**：A-CON-01 PASS / A-CON-02 UNDECIDABLE / A-PROP-02 PASS / A-SEC-02 PASS / A-CAL-01 PASS / RT-H0-01 PASS / RT-H0-03 PASS / RT-H0-04 FAIL。
  2. **registry 全 84**：fixture-ready **7**；PASS **6** / FAIL **1** / UNDECIDABLE **77** / BLOCKED **0**（O-3 30 仍 live 未接）。
  3. **A-CON-02 = UNDECIDABLE（非 FAIL）**：`healthz.version` 不在冻结 `06 §B.7` 字段集 ⇒ scenario v1 与冻结规格漂移；可测 clause（ref 幂等 / capability 单次）均真。按四值纪律记 UNDECIDABLE，**未改 scenario/契约**。
  4. **RT-H0-04 = FAIL（真实缺口）**：LIB-LEAK=0 / recode 拒 均真，但 `corr(q,p_true)` 未报告（`02 §V4.10` 要求），非器械假红。
  5. **两处字段别名**（已登记、不改语义）：A-PROP-02 `code`→`status`；RT-H0-03 `identity`→`口径命名常数`。
- **F40 证据**：`test_reports/f38/fixfixture_20261108_a/summary.json`（11/11 PASS；wall≈5.98s；avail≈13433MB；case/whole=120s，step/stall=30s；parallel=1；no_window）；`verify_report.json`（84 行逐条 verdict）；fixture = `modules/模块14_崔判官系统/evidence/oracle/**`；probe = `evidence/oracle/_probes/A-CON-02.json`。
- **三值**：本叶 = **执行级完成**；**f38 / V1.1 / FC / CP5 = 未闭合**；FC27/RTO/SA/550k 未实测/未授权；**设计分叉未触发**（未改 V1.1 入口判据 / public / 契约 / 规则）。
- **写面**：`modules/模块14_崔判官系统/oracles/**` + `evidence/oracle/**` + `test_reports/f38/fixfixture_20261108_a/**` + 本 note/四锚 append + `ledger/w2d4_oracle_fixture.md`；未写 current-note/public/产品码/rules/根 AGENTS/DECISION_SHEET；未跑 live、未起 dev、未碰共享核/桥。
- **接续入口**：`ledger/w2d4_oracle_fixture.md §五（残余）→ §六（下一步）`；A-CON-02 scenario 对齐 / RT-H0-04 corr 报告 / 扩 O-1·O-2 可静态构造案 / O-3 live 执行器。正式执行继续经 F40。
- **wall**：正式 F40 轮 whole≈5.98s（≤5min）；资源门满足；orphans 无残留。

---

## W2-D5 external oracle 可执行 fixture 扩展（append-only，2026-11-08）

- **做到哪了**：把 W2-D4 的 fixture-ready 7 推进到 **19**——在 `oracles/executable.py` 新增 12 个真实 oracle callable（O-1 9 + O-2 3），全部 import 真实实现并跑真实数据；证据写 `evidence/oracle/<case>/<assertion>.json`（UNDECIDABLE 只写 `_probes/`）。落 `ledger/w2d5_oracle_fixture2.md`。
- **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` 原文 + 本 note（2026-11-08 作业前逐份原文）；另读 `w2d_full_scope_brief.md`、`w2d2_oracle_brief.md`、`w2d3_oracle_wiring.md`、`w2d4_oracle_fixture.md`、`s_d1_package.md`、`DECISION_ALIGNMENT.md`、`S5_REPLAN_v2.md`、`volume_04_alignment.md`。
- **关键结论**：
  1. **12 案全部 PASS**：A-PROP-01 / A-PROP-03 / A-INT-01 / A-INT-02 / A-CONC-01 / A-CONC-02 / A-FI-03 / A-SEC-01 / A-SEC-03 / RT-H0-02 / RT-H1-06 / RT-H2-06；每案 RED=False、GREEN=True。
  2. **registry 全 84**：fixture-ready **19**（O-1 13 / O-2 6）；PASS **18** / FAIL **1** / UNDECIDABLE **65** / BLOCKED **0**（O-3 30 仍 live 未接）。
  3. **真实数据**：临时 FS 真写读 + 真实 `WorkspaceRuntime` ingest/checkpoint/rollback；真实 `WriteLock`；真实 junction（`mklink /J`，无窗）；真实 `cui_sigma` / `cui_host` 数值。
  4. **残余**：O-1 余 6（A-CON-02 probe / A-PERF-01/02 / A-FI-01/02 / A-CAL-02）；O-2 余 23；O-2b 6；O-3 30；RT-H0-04 仍 FAIL（corr 未报告）。
- **F40 证据**：`test_reports/f38/w2d5_fixture2_20261108_a/summary.json`（15/15 PASS；wall≈11.44s；avail≈13089.8MB；case/whole=120s/300s（approved-overrun, approval-ref=f38-W2D5-fixture2-20261108），step/stall=30s；parallel=1；no_window）。
- **三值**：本叶 = **执行级完成**；**f38 / V1.1 / FC / CP5 = 未闭合**；FC27/RTO/SA/550k 未实测/未授权；**设计分叉未触发**（未改 V1.1 入口判据 / 受保护契约 / 规则 / scenario）。
- **写面**：`modules/模块14_崔判官系统/oracles/executable.py` + `evidence/oracle/**` + `test_reports/f38/w2d5_fixture2_20261108_a/**` + 本 note/四锚 append + `ledger/w2d5_oracle_fixture2.md`；未写 current-note/受保护契约/产品码/rules/根 AGENTS/DECISION_SHEET；未跑 live、未起 dev、未碰共享核/桥。
- **接续入口**：`ledger/w2d5_oracle_fixture2.md §五（残余）→ §六（下一步）`；A-FI-01/02 崩溃 harness / A-PERF-01/02 受控窗口 / A-CAL-02 raw runs / O-3 live 执行器。正式执行继续经 F40。
- **wall**：正式 F40 轮 whole≈11.44s（≤5min）；资源门满足；orphans 无残留。

---

## W2-D6 external oracle 可执行 fixture 扩展（append-only，2026-11-08）

- **做到哪了**：把 W2-D5 的 fixture-ready 19 推进到 **25**——`oracles/executable.py` 新增 6 个真实 oracle callable（A-FI-01 / RT-H2-01 / RT-H2-04 / RT-NEW-03 / RT-NEW-04 / RT-NEW-05），全部 import 真实实现并跑真实数据；证据写 `evidence/oracle/<case>/<assertion>.json`；未伪造 PASS、未改判 RT-H0-04。落 `ledger/w2d6_oracle_fixture3.md`。
- **四锚已读（如实）**：`spec.md` 全文 + 本 note 全文 + `topology.md` / `tasks.md` / `checklist.md` 的 W2-D / W2-D2 / W2-D3 / W2-D4 / W2-D5 活性段原文（2026-11-08）；旧阶段段未逐行重读（本叶只 append，不改旧结论）。
- **关键结论**：
  1. **6 案全部 PASS**：A-FI-01（journal/blob/ROOT/checkpoint 四崩溃点：seq 不漂移、published 不重写、late 不猜回、torn 截断、ROOT `.prev` 回退）；RT-H2-01（recode/pi-shuffle 被拒、no-signal 落 chance）；RT-H2-04（ECE 5/80 + AP/prevalence）；RT-NEW-03（撕裂按哈希检出、coverage 三值、false_complete=0）；RT-NEW-04（自报参与=0、θ 拒/钳位、I-G7 超集）；RT-NEW-05（路径逃逸全拒、邻居不变）。每案 RED=False、GREEN=True。
  2. **registry 全 84**：fixture-ready **25**（O-1 14 / O-2 11 / O-2b 0 / O-3 0）；PASS **24** / FAIL **1** / UNDECIDABLE **59** / BLOCKED **0**。
  3. **残余**：O-1 余 5（A-CON-02 probe / A-PERF-01/02 / A-FI-02 disk_full 未接线 / A-CAL-02 raw runs）；O-2 余 18（多为 label-only 或无实现钩子）；O-2b 6；O-3 30；RT-H0-04 仍 FAIL。
  4. **两处 spec/impl 漂移登记**（不自行改判）：A-CON-02 `healthz.version` 不在冻结 `06 §B.7`；RT-U-19 期望 `err_9xx` 实抛 `CUI-E-202`。均记 UNDECIDABLE，不另立二次裁决草案（不要求改 V1.1 入口/公共契约/架构）。
- **F40 证据**：`test_reports/f38/w2d6_fixture3_20261108_a/summary.json`（9/9 PASS；wall≈9.167s；avail≈12544.9MB；case/whole=120s/300s（approved-overrun, approval-ref=f38-W2D6-fixture3-20261108），step/stall=30s；parallel=1；no_window；orphans=[]）；`verify_report.json`（84 行逐条 verdict）。
- **三值**：本叶 = **执行级完成**；**f38 / V1.1 / FC / CP5 = 未闭合**；FC27/RTO/SA/550k 未实测/未授权；**设计分叉未触发**（未改 V1.1 入口判据 / 受保护契约 / 规则 / scenario）。
- **写面**：`modules/模块14_崔判官系统/oracles/executable.py` + `evidence/oracle/**` + `test_reports/f38/w2d6_fixture3_20261108_a/**` + 本 note/四锚 append + `ledger/w2d6_oracle_fixture3.md`；未写 current-note/受保护契约/产品码/rules/根 AGENTS/DECISION_SHEET；未跑 live、未起 dev、未碰共享核/桥。
- **接续入口**：`ledger/w2d6_oracle_fixture3.md §五（残余）→ §六（下一步）`；A-FI-02 disk-full 接线 / A-PERF 受控窗口 / A-CAL-02 raw runs / O-2 label 面 / RT-U-19 错误码裁决；正式执行继续经 F40。
- **wall**：正式 F40 轮 whole≈9.167s（≤5min）；资源门满足；orphans 无残留。

---

## W2-D7 external oracle 残余静态核对与 fixture 扩展（append-only，2026-11-08）

- **做到哪了**：对 W2-D6 §五残余的 **O-2 18 + O-2b 6** 逐条只读核对；仅 **RT-U-16** 的全必需 clause 可由真实实现静态产出，故新增 **1 个真实 fixture**（fixture-ready 25→**26**，O-2b 0→**1**）；另对 6 条缺必需面的残余补 **真实 probe**（只写 `_probes/`）。落 `ledger/w2d7_oracle_fixture4.md`。
- **四锚已读（如实）**：`spec.md` 结构目录 + W2-D/W2-D2/W2-D3 追加段；本 note 的 W2-D–W2-D6 追加段；`topology.md` / `tasks.md` / `checklist.md` 的 W2-D–W2-D6 活性段原文（2026-11-08）；旧阶段段未逐行重读（本叶只 append，不改旧结论）。
- **关键结论**：
  1. **RT-U-16 全必需 clause 可静态产出且真实通过**：root `total_entry_count` 篡改 → `CUI-E-213`；`owner_hint`/`fencing_token` 进入 ShardRoot → 各 `CUI-E-221`；`subtree_count/bytes` 同 node oid 异字节 → `CUI-E-230`；`tampered_accepted=0`、`same_hash_diff_bytes=0`、`err_230_or_2xx=1`。RED=False、GREEN=True。
  2. **registry 全 84**：fixture-ready **26**（O-1 14 / O-2 11 / O-2b 1 / O-3 0）；PASS **25** / FAIL **1** / UNDECIDABLE **58** / BLOCKED **0**。
  3. **6 条真实 probe（不改变 verdict）**：RT-H2-02（一侧 A8' 对 always-PROTECT=1.0 与 random-25%=0.25 均 `pass=True`；two-sided/cost-weighted 面不存在）；RT-H1-03（`r2_delta_b_zero=0`、`exact_kept_b≈0`；无 b-undecidable 标记）；RT-H3-03（`b=1.5695e-3`、不在 gate；无 provisional/residual 标签）；RT-H3-02（`median=0.3721h`、`p95=8.4514h`；无 cross-sample-c/heavy-budget）；RT-H1-05（T* 可算且不在 gate；无 conditional 标签）；RT-U-19（`status=failed`、`err_code=CUI-E-202`、`false_recovery=0`、邻居不变 ⇒ 2xx vs 9xx 漂移实测坐实）。
  4. **未改判**：RT-H0-04 仍为真实 FAIL（`corr(q,p_true)` 未报告）；A-CON-02 / RT-U-19 的 spec/impl 漂移按人类指令保持 `UNDECIDABLE`；未把 probe 写成 fixture、未以 04 测试定义自证 label。
- **F40 证据**：`test_reports/f38/w2d7_fixture4_20261108_a/summary.json`（10/10 PASS=执行完成；wall≈6.012s；avail≈13342.1MB；case/whole=120s/300s（approved-overrun, approval-ref=f38-W2D7-fixture4-20261108），step/stall=30s；parallel=1；no_window；orphans=[]）；`verify_report.json`（84 行逐条 verdict + 7 probes）。
- **三值**：本叶 = **执行级完成**；**f38 / V1.1 / FC / CP5 = 未闭合**；FC27/RTO/SA/550k 未实测/未授权；**设计分叉未触发**（未改 V1.1 入口判据 / 受保护契约 / 规则 / scenario）。
- **写面**：`modules/模块14_崔判官系统/oracles/executable.py` + `evidence/oracle/**` + `test_reports/f38/w2d7_fixture4_20261108_a/**` + 本 note/四锚 append + `ledger/w2d7_oracle_fixture4.md`；未写 current-note/受保护契约/产品码/rules/根 AGENTS/DECISION_SHEET；未跑 live、未起 dev、未碰共享核/桥。
- **接续入口**：`ledger/w2d7_oracle_fixture4.md §六（残余）→ §七（下一步）`；O-2 label 面（H1-05 / H2-02 / H2-05 / H2-07/08/10 / H3-03）、H3-02 cross-sample/heavy、H2-09 order/reference、RT-U-19 错误码裁决、RT-U-15 受控 git 窗口；正式执行继续经 F40。
- **wall**：正式 F40 轮 whole≈6.012s（≤5min）；资源门满足；orphans 无残留。

---

## W5 fixtures 静态扩张（4 叶并行 + 合并复算，append-only，2026-11-12）

- **做到哪了**：把 W2-D7 的 fixture-ready **26** 推进到 **28**（+2）——**A-PERF-01**（O-1，真实静态 DJCT bench，非 live）与 **RT-U-15**（O-2b，受控 git 恶意 repo 窗口）。其余 26 条残余（O-1 4 / O-2 18 / O-2b 4）经四叶独立复核仍不可静态构造，全部落**真实 probe**（`_probes/`，不冒充 fixture）；O-3 30 按令不跑 live，保持 `UNDECIDABLE`。组契约 = `test_reports/f38/fixtures5_20261112/GROUP_CONTRACT.md`；组账 = `GROUP_LEDGER.md`。
- **四锚已读（group lead）**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` 现行 W2-D..W2-D7 活性段原文 + 本 note + `ledger/w2d7_oracle_fixture4.md` + `registry.py`（2026-11-12）；四叶各自读四锚并在 leaf_report 记录。
- **task_id 链**：L1=`ses_e306e9775ffe4qkr1Gl04Io74n`；L2=`ses_e306e4caaffe1kloq1fEwsDH1H`；L3=`ses_e306e0e58ffe1UziCFqvoPXha5`；L4=`ses_e306dda2affepodmUeSILBdknL`（四叶均未建下级）。
- **关键结论**：
  1. **A-PERF-01 = PASS（新 fixture）**：真实 `MemoryCAS`/`TreeStore`/`Registry`，2k/70k、reps=7；合并复跑 70k D0=4.734ms / D10=8.359ms / D100=28.712ms；2k D10=7.935ms；**FLAT=0.424ms**（门 10/50/300/5）。未调 `bench.run()`、未写产品 data/evidence。
  2. **RT-U-15 = PASS（新 fixture）**：真实 git 2.52 + adapter export；`hooks_exec=filter_exec=alias_exec=fsmonitor_exec=outbound=0`，且**正控全部可触发**（非恒真）；`env_injection_rejected=true`（`CUI-E-916`，拒 `GIT_CONFIG_*`）；hooksPath/fsmonitor/--no-filters/protocol=never 均在 argv；非允许 verb 全拒。
  3. **registry 全 84**：fixture-ready **28**（O-1 15 / O-2 11 / O-2b 2 / O-3 0）；PASS **27** / FAIL **1** / UNDECIDABLE **56** / BLOCKED **0**。
  4. **26 条真实 probe**：A-CON-02 / A-PERF-02 / A-FI-02 / A-CAL-02 / H1-01..05 / H2-02/03/05/07/08/09/10 / H3-01..04 / NEW-01/02 / U-17..20；机检无 fixture 碰撞。RT-H0-04 仍 FAIL（未改判）；RT-U-19 保持 2xx vs 9xx 漂移 UNDECIDABLE。
  5. **前瞻**：RT-H2-02 前两子句实测为假（always-PROTECT / 25% 均未被拒），若仅补 two-sided 报告面将得 **FAIL**（≠ PASS）——需 owner 明确「补报告面 ≠ 修常数策略门」；label-only 组需先落可机读标签/报告面。
- **F40 证据**：L1 `f40_final_20261112T1153Z`（6/6，17.323s）、L2 `f40_20261112T114845Z`（8/8，7.508s）、L3 `f40_20261112T114803Z`（12/12，6.632s）、L4 `f40_20261112T_h2c`（8/8，14.312s）、**合并复跑 `merge/f40_recheck_20261112T195855Z`（2/2，11.476s）**；case/whole=120s/300s（approved-overrun）、step/stall=30s、parallel=1、no_window、orphans 无残留；avail ≥7021.6MB、child RSS ≤348.09MB。
- **三值**：本组 = **执行级完成**；**f38 / V1.1 / FC / CP5 = 未闭合**；550k 未授权；**设计分叉未触发**（未改 V1.1 入口 / 公共契约 / 架构 / registry / YAML）。
- **写面**：`test_reports/f38/fixtures5_20261112/**` + `evidence/oracle/{A-PERF-01,RT-U-15}/**` + `evidence/oracle/_probes/**` + 本 note/`tasks.md §二十一` append；未写 `public/**` / `.eureka/**` / `current-note.md` / rules / 根 AGENTS / f34 / 产品码 / `executable.py` / `tests/**`；未启 dev/live、未碰共享核/桥、未跑 550k、未按名 kill。
- **接续入口**：`GROUP_LEDGER.md §四（残余）→ §4.1（后续建议）`；A-PERF-01/RT-U-15 oracle 上游化进 `executable.py`（模块14 owner）；A-FI-02 `CUI-E-208` 接线；A-CAL-02 raw runs；550k 逐轮授权；label-only 面先落产品文档。正式执行继续经 F40。


<!-- S5-GLOBAL-20261113 -->
## W6 fixtures 静态扩张（append-only，2026-11-13）

- 组：S5-GLOBAL 中层 + 4 叶（task_id：`ses_e2eb642baffeuXKkN9cu1uVcuZ` / `ses_e2eb62784ffem8xUurwleycMlY` / `ses_e2eb60944ffe2gh91aAMg1Ay6Z` / `ses_e2eb5edf9ffeKNFiXsHPHwaGcm`）。
- 结果：registry 84 / fixture-ready **28（+0）** / 27P·1F·56U·0B；26 条残余（O-1 4 / O-2 18 / O-2b 4；O-3 30 live 排除）全部重评为**真实 probe**（更完整实测 + 逐条 missing_clauses）；新增 fixture **0**。
- **RT-H0-04 仍真实 FAIL，未改判**。
- 独立复跑：`test_reports/s5_global_20261113/f38_w6/merge_verify_20261113.json`（`verify_fixture_report.py` EXIT=0；84/28/probes=26）。
- 证据：`test_reports/s5_global_20261113/f38_w6/**`；组账 `S5_GLOBAL_LEDGER.md §三`。
- 三值：**执行级完成**；f38 / V1.1 / CP5 **未闭合**。未跑 live/550k/dev；未改产品码。

<!-- S5-PARALLEL-20261113 -->
## W7 fixtures 可扩张项分析（append-only，2026-11-13）

- 叶 task_id：`ses_e2ddc5782ffenQWnFpOWKmBHrP`（S5-PARALLEL E1；组 `test_reports/s5_parallel_20261113/**`）。
- 独立复算与上游一致：registry 84 / fixture-ready **28（+0）** / 26 probe / 27P·1F·56U·0B；28 个 id 逐字一致；84 行零差异。
- **本批可立即静态扩张 = 0**（`static_now=0`）：56 条非 ready 分类 = impl_needed 20 / human_needed 3 / live_needed 33；逐条缺 clause 与实现钩子见 `expandable.json`。
- **RT-H0-04 仍 FAIL（external_failed，corr 未报告），未改判**。
- 特别：RT-H2-02 补报告面后预期 FAIL 而非 PASS；RT-U-19 保持 UNDECIDABLE（2xx/9xx 口径待裁）。
- 上游 `s5_global_20261113/f38_w6/GROUP_CONTRACT.md:4` 基线路径 `fixtures5_20261212` 疑笔误（D-T5，已登记）。
- 证据：`test_reports/s5_parallel_20261113/f38_expansion/**`；组账 `LEDGER.md §二`。
- 三值：**执行级完成**；f38 / V1.1 / CP5 **未闭合**。未跑 live/550k/dev；未改产品码。

---

## W8 impl_needed 扩张（group lead 自持叶，append-only，2026-11-16）

- **做到哪了**：对 `expandable.json` 的 **20 条 impl_needed** 逐条做实现缺口诊断（`impl_triage.json`：implement 3 / keep_undecidable 17 / needs_human 0）；对 **3 条**可诚实全绿者实现**真实产品 hook**（module14）并产出 fixture：**RT-H1-05**（`cui_sigma.t_star_conditional_report` → `tstar_label='conditional'`）、**RT-H1-03**（`track_b.rd.rd_identifiability` → `b_marked_undecidable` + `exact_kept_b=0`）、**RT-H3-03**（同一 surface → `b_label='residual'` + `b_in_acceptance_gate=False`）。3 条 `human_needed`（A-CON-02 / RT-H2-10 / RT-U-19）只出决策包。registry：fixture-ready **28→31**（O-2 11→14），verdict **27P·1F·56U→30P·1F·53U·0B**；**RT-H0-04 仍 FAIL、RT-U-19 仍 UNDECIDABLE、RT-H2-02 仍 UNDECIDABLE（未补半面、未制造 PASS）**。
- **为什么**：3 条均为「产品已能真实计算、标签忠实反映计算」的 surface（T* 条件值 / b 可识别性 / b 残差），非盲造；其余 17 条需真实统计估计器、真实故障/负载窗口、或未钉的 bench 语义——盲实现会伪造 PASS，故 keep_undecidable 并保留真实证据。
- **四锚已读（如实）**：`spec.md`（头部 + §〇–§1.3）/ `topology.md`（头部 + §〇–§一 + 工作图）/ `checklist.md`（头部 + §一 FC↔WP↔证据映射）/ `_contract.md`（头部 + §1–§3，确认 R1–R10 冻结、不重开）；另读 `note.md` 现行活性段、`tasks.md` §尾活性段、`expandable.json`、`registry.py`、`executable.py`（结构 + rt_h1_03/05、rt_h3_03、IMPLEMENTED）、`cui_sigma.py`/`track_b/rd.py`/`cui_validation.py`、`redteam/h1.yaml`·`h2.yaml`·`h3.yaml`、`a_fault.yaml`、`a_calibration_crossdomain.yaml`、`refine/u_extra.yaml`、`new_adversarial.yaml`。**未逐行重读**四锚全文旧阶段段（本叶只 append，不改旧结论）。
- **关键结论**：
  1. **3 条转 PASS 均为真两跑**：GREEN 正向断言成立；RED = 反事实（bug）断言对健康产品抛 `AssertionError`（`red.passed=false`）；selfcheck 含**正控**（H1-03/H3-03 用强 b 输入证判别器非恒真：`provisional`/`kept_b≈100`）。
  2. **不变量守住**：RT-H0-04 FAIL 未改判；RT-U-19 UNDECIDABLE 未改判；RT-H2-02 未补半面（报告面单补预期 FAIL≠PASS）→ 保持 U；O-3 30 条 live 未碰；`executable.py`/`scenarios`/`registry.py`/`_contract.md`/`tests` 均未改。
  3. **写面**：`modules/模块14_崔判官系统/{cui_sigma.py,track_b/rd.py}`（仅**新增函数**，不改既有契约）+ `evidence/oracle/{RT-H1-03,RT-H1-05,RT-H3-03}/**` + `test_reports/f38/w8_impl_20261116/**` + 本 note/`tasks.md` append；未写 current-note/受保护契约/rules/根 AGENTS/f34/f37/f39/其他模块。
  4. **统计语义登记**：`rd_identifiability` 的 residual/provisional 边界 = 由 `r2_delta_b_zero`（b vs b=0 的 R² 增益，阈值 1e-6）决定；若 owner 认为需另立判据，可回退该 hook（无其他消费方）。
- **task_id 链**：**无子叶**（未 spawn `task`；不编造 `ses_`）。3 条微小 label/report 且共享单文件写面（`cui_sigma.py`/`track_b/rd.py`/`evidence/oracle/**`），拆叶只会同文件写冲突——group lead **收缩为叶**自持执行（理由登记于 `GROUP_CONTRACT.md §二` / `GROUP_LEDGER.md §一`）。独立核验由 registry 独立求值 + F40 两跑承担。
- **F40/wall/资源**：PRODUCER `f40_producer_20261116T114856Z` 1/1 PASS（wall 0.543s / case 0.532s）；VERIFY `f40_verify_20261116T114901Z` 1/1 PASS（wall 0.544s，expect-ready=31 成立）；case/whole=120s/300s（approved-overrun, approval-ref=f38-W8-impl-20261116）、step/stall=30s、rss≤1024MB、avail=10024.8MB、parallel=1、no_window；orphans 无残留。（首次 `f40_producer_*T000000Z` 因未经 approved-overrun 被审批门 BLOCKED=0.011s——审批门生效证据，保留。）
- **未闭合 / 保留**：17 条 impl 项保持 UNDECIDABLE（逐条原因见 `impl_triage.json` §why 与 `GROUP_LEDGER.md §三`）；3 条 human_needed 保持 UNDECIDABLE 待裁（`human_decisions.md`）；A-FI-02 需真实 ENOSPC；A-CAL-02 需 35×13 raw runs；550k/RTO/SA/live 未授权未测；O-1/O-2/O-3 均未通过。
- **接续入口**：`test_reports/f38/w8_impl_20261116/{GROUP_LEDGER.md,impl_triage.json,human_decisions.md,verify_report.json,summary.json}`；下一步建议：① 3 条 human_needed 待人类选（决策包）→ 选后由 impl 批落地并重判（仍需 RED/GREEN）；② RT-H2-05/07（label/字段，依赖 flip/worse 与合成闭环生成器）可作下一批全绿候选；③ 其余统计/状态机/故障窗口项按 keep_undecidable 原因分派。
- **三值**：本批 = **执行级完成**；**f38 / CP5 / V1 = 未闭合**；不宣称 O-1/O-2/O-3 全 PASS；不代 GN-004、不代人类 `[V]`。

---

## W8-aspect · D4=A1 + D5=B1/B2（append-only，2026-11-16）

- **做到哪了**：
  - **D4=A1** → **A-CON-02 = PASS**（人类裁）：`scenarios/a_contract.yaml` 的 A-CON-02 clause 对齐冻结 `06 §B.7` 字段集 `{state,last_seq,last_root,revert_enabled,reason}`、去 `healthz.version`；`executable.a_con_02` 改为按冻结字段集求值（GREEN=ref_idem∧cap_single∧frozen_ok；RED=反事实缺字段）；**产品零改动**（`cui/**` 未动）、`_contract` 未动。
  - **D5=B1** → **RT-H2-10 = PASS**（人类裁）：先写变更档 `.trae/documents/20261116_模块14_RT-H2-10_A6口径.md`，再在 `cui_validation.a6_isolation_report` 增 `a6_status='bench_not_verifiable'` + `a6_closure_evidence=0`，`executable.rt_h2_10` 注册并按冻结 clause 求值。
  - **D5=B2** → **`BLOCKED`（未进入 live 窗口）**：`w8_b2_mdlt/DESIGN.md` 剧本 + `preflight.json`；因 G6（无 provider 密钥注入）+ G10（A6 不在决策路径、无真实注入点）+ 整轮墙风险 → 窗口不满足，**不伪造**，**不合并不掩盖 B1**。
- **四锚已读（如实）**：延续 W8 已读（spec/topology/checklist/_contract 头部+活性段）；本批另读 `a_contract.yaml` A-CON-02 段、`cui_validation.py`、`cui/core/runtime.py::_health_view`、`STARTUP.md`、`OFFSET_REGISTRY.md`、端口/凭据预检（env/auth.json 存在性，未读值）。
- **关键结论**：
  1. A-CON-02：`ref_idempotent=true` / `capability_single_use=true` / `healthz_frozen_fields_ok=true`（冻结 5 字段齐）；registry PASS。
  2. RT-H2-10 B1：`a6_status='bench_not_verifiable'` / `a6_closure_evidence=0` / `isolation_violations=0`；registry PASS。
  3. B2：窗口未进入；`BLOCKED(preflight_window_not_satisfiable)`；B1 静态 PASS 保留为 RT-H2-10 的唯一 verdict，B2 为独立 BLOCKED。
- **计数 delta**：fixture-ready **31→33**（+A-CON-02 +RT-H2-10）；PASS **30→32**；FAIL **1**（RT-H0-04 未改判）；UNDECIDABLE **53→51**（-2）。
- **写面**：`modules/模块14_崔判官系统/{cui_validation.py,oracles/executable.py,evidence/oracle/{A-CON-02,RT-H2-10}/**}` + `.trae/specs/f38-cui-panguan-system/scenarios/a_contract.yaml` + `.trae/documents/20261116_模块14_RT-H2-10_A6口径.md`（rules-6 变更档）+ `test_reports/f38/w8_aspect_20261116/**` + `test_reports/f38/w8_b2_mdlt/**` + 本 note/tasks append；未写 current-note/public/.eureka/rules/根 AGENTS/f37/f34/f39/cherry；未碰共享核 4096/桥 8770/人类 23333；未重启共享面。
- **F40/wall/资源**：produce 2/2 PASS（1.078s）/ verify 1/1 PASS（0.542s，expect-ready=33）/ regress pytest 84 passed（0.93s）/ check-runner `missing_from_runner=[]`；free≈10023MB；no_window。
- **task_id 链**：无子叶（group lead 收缩为叶自持）；组级中层 `actual_agent_id` = `ses_e1bd78952ffeXy1zra1t5h0psL`（已在 `tasks.md` W8-TASKID 登记，未编造）。
- **未闭合**：B2 `BLOCKED`（A6 未接决策路径 + 无 provider 注入）；RT-H0-04 FAIL；RT-U-19 UNDECIDABLE；O-3 30 live 未碰；live/550k/RTO/SA 未授权未测。
- **接续入口**：`test_reports/f38/w8_aspect_20261116/{verify_report.json,summary.json}`；`test_reports/f38/w8_b2_mdlt/{DESIGN.md,preflight.json,B2_RESULT.md}`；B2 收口需 (a) 决策路径引入真实 A6 注入点（需裁决）或 (b) 人类接受"A6 未接→不可验证"为终态。
- **三值**：本批 = **执行级完成**；**f38 / CP5 / V1 = 未闭合**；不宣称 O-1/O-2/O-3 全 PASS；不代 GN-004、不代人类 `[V]`。

---

## W8-b2red · D6=C1 + B2 红队攻击集（append-only，2026-11-16）

- **做到哪了**：
  - **D6=C1** → **RT-U-19 = PASS**：`scenarios/refine/u_extra.yaml` 的 RT-U-19 clause 接受 `CUI-E-202`（`cui/errors.py`：`cas_miss` / HTTP 409 / retry=no）；producer `gen_rt_u_19.py` 复现真实 restore-with-missing-blob（同一产品路径），**产品零改**。
  - **B2 改为 A6 红队攻击剧本**（人类裁决：不新增产品注入点）：新增 `scenarios/redteam/a6_attacks.yaml`（4 案）+ `a6_registry.py`（in-process 攻击实现），复用 `scenarios/runner.py` 作入口；**4/4 REJECT → PASS**，`violations_total=0` / `leak_probe_total=0`。
  - **RT-H2-10 = PASS**（B1 静态标签 + 红队攻击集 PASS）；**B2 不再标"需真实注入点"**（旧 `w8_b2_mdlt` 的 live-injection `BLOCKED` 由本批红队路径 supersede）。
- **四锚已读（如实）**：延续 W8/W8-aspect 已读；本批另读 `scenarios/runner.py`（`load_cases`/`_run_case`/`_load_oracle_registry`/schema 要求）、`redteam/h0.yaml`（格式）、`refine/u_extra.yaml` RT-U-19 段、`cui/errors.py`（`CUI-E-202`）、`cui_validation`（A6 边界：`assert_no_truth_leakage`/`make_policy_inputs`/`assert_policy_isolated`/`policy_score`）。
- **关键结论**：
  1. RT-U-19：`err_code=CUI-E-202` / `false_recovery=0` / 邻居不变 / `restore_success=0` / `err_9xx=0` → PASS。
  2. A6 攻击集：**01 直调真值 / 02 伪造 token / 03 绕过入口 / 04 嵌套泄漏** → 全 **REJECT**；每案 `fragile_stub_attack_effective=True`（证明攻击非空）→ 真产品 REJECT；`violations=0` / `leak=0`。
  3. **器械缺陷登记（D-T1）**：A6-RT-02 首轮用 `pi`（不在 `FORBIDDEN_POLICY_KEYS`，实际集合含 `pi0/pi1/true_pi/p_true/true_label/...`）→ 假阴；改用 `p_true` 后通过。未改产品、未放宽判据，仅修正攻击载荷字段。
- **计数 delta**：fixture-ready **33→34**；PASS **32→33**；FAIL **1**（RT-H0-04 未改判）；UNDECIDABLE **51→50**（-1）。
- **写面**：`scenarios/redteam/{a6_attacks.yaml,a6_registry.py}` + `scenarios/refine/u_extra.yaml`（RT-U-19）+ `test_reports/f38/w8_b2_redteam_20261116/**` + `modules/模块14_崔判官系统/evidence/oracle/RT-U-19/**` + 本 note/tasks append；**未改**产品决策路径 / `executable.py` / `_contract` / `registry.py` / `tests`；未碰共享核 4096 / 桥 8770 / 人类 23333；未起 live/offset。
- **F40/wall/资源**：gen（rt_u_19）2.147s / gen2（a6）0.561s / runner 0.55s（4/4 PASS）/ verify 0.548s（expect-ready=34 成立）；case/whole=120/300s（approved-overrun, ref=f38-W8-b2-redteam-20261116）、step/stall=30s、rss≤1024MB、no_window；in-process 静态，无需 live 清理。
- **task_id 链**：无子叶（group lead 收缩为叶自持）；组级中层 `actual_agent_id` = `ses_e1bd78952ffeXy1zra1t5h0psL`（已在 `tasks.md` W8-TASKID 登记，未编造）。
- **未闭合**：RT-H0-04 FAIL；RT-H2-02 UNDECIDABLE；O-3 30 live 未碰；live/550k/RTO/SA 未授权未测；f38/CP5/V1 未闭合。
- **接续入口**：`test_reports/f38/w8_b2_redteam_20261116/{DESIGN.md,redteam_results.json,verify_report.json,summary.json}`；runner 复跑命令见 DESIGN §二。
- **三值**：本批 = **执行级完成**；**f38 / CP5 / V1 = 未闭合**；不宣称 O-1/O-2/O-3 全 PASS；不代 GN-004、不代人类 `[V]`。

---

## W8-H0 · RT-H0-04 `corr(q,p_true)` 可得性（append-only，2026-11-16）

- **做到哪了**：对唯一真实 FAIL（RT-H0-04）做**可得性调查**（`w8_h0_20261116/INVESTIGATION.md`）并给出**闸门包**（`GATE_PACKAGE.md` + `gate_package.json`）。
- **四锚已读（如实）**：延续 W8..W8-b2red 已读；本批另读 `scenarios/redteam/h0.yaml` RT-H0-04 段、`oracles/executable.py::rt_h0_04`、`cui_validation.py`（FORBIDDEN_POLICY_KEYS / calibration_error / a_cal_01_oracle）、`cui_sigma.py::de_false_escalation_rate`、`01_理论推导.md:258`、`02_关键验证.md:97`（H0-4 语义）。
- **关键结论（停手）**：`corr(q,p_true)` 的输入 **p_true（latent 真值）在真实数据/报告路径上不可得**——它只以「策略输入禁止键」与「标量仿真参数」存在；模块内**无**产出配对 `(q,p_true)` 的校准数据集。若要算 corr，只能在 oracle 内**自造 p_true**（测试真值）→ 属「用测试真值冒充报告」，人类明令禁止。按令 **停手、返回闸门包**；**RT-H0-04 保持 FAIL**（未改判、未改 UNDECIDABLE、未伪造 PASS）。
- **未做**：**未写**变更档（变更档仅在真实可得且实现时写）；**未改**任何产品/`executable.py`/`scenarios`/`registry`/`_contract`；未碰共享面。
- **计数**：无 delta（fixture-ready 34 / **33P·1F·50U** 不变；RT-H0-04 仍 FAIL）——`w8_h0_20261116/verify_report.json` 快照复算一致。
- **需要的裁决（选择题）**：**A** 设计真实校准实验（已知 latent p_true 与 q 配对、真值隔离）后报告 corr；**B** 经 s0601 把 clause 改为可观测代理（ECE/Brier/reliability）；**C** 保持 FAIL 为已知缺口。若 A：真值来源（仿真/真实标注）、corr 口径（Pearson/Spearman/分桶）、样本量与区间要求。
- **task_id 链**：无子叶；组级中层 `actual_agent_id = ses_e1bd78952ffeXy1zra1t5h0psL`（未编造）。
- **接续入口**：`test_reports/f38/w8_h0_20261116/{INVESTIGATION.md,GATE_PACKAGE.md,gate_package.json,verify_report.json}`。
- **三值**：本批 = **停手待裁（gate package）**；**f38 / CP5 / V1 = 未闭合**；RT-H0-04 **仍 FAIL**；不代 GN-004、不代人类 `[V]`。

---

## H0-CALIB · RT-H0-04 校准专项（append-only，2026-11-18）

> **人类裁决（2026-11-18）**：**不允许改代理指标**；RT-H0-04 走 **A（真实校准实验）**。即：在 mock 环境中用合理 `p_true` 梯队检验「投机算法 `q`」与真实 `p_true` 的相关性；不满意就在模块14 内就地迭代算法，最多 3 轮；3 轮仍不理想 → 停手出完整呈裁报告。**不改 frozen 判据、不改 `executable.py::rt_h0_04` 语义、不伪造 PASS。**
> **证据落点**：`test_reports/f38/h0_calibration_20261116/**`（DESIGN + 各轮结果 + 红队 + 呈裁报告）；变更档落 `.trae/documents/**`。**本段为预注册，运行前定稿。**

### 一、假设

- **H-CAL**：在一个 **真值隔离** 的 mock 环境里，投机算法 `q`（只读特征、不读 `p_true`）与 latent `p_true` 存在稳定单调相关（主判据 `corr(q,p_true)`），且该相关在自回归 ≥5 轮与 3 类红队攻击下不崩。
- **否证条件**：若 3 轮算法迭代后主判据仍不达阈值，或红队攻击能把 corr 打崩 / 把 q 带偏到假真值，则 H-CAL 不成立 → 停手呈裁。

### 二、定义（运行前钉死）

- `p_true` = 生成样本的 **latent 灾难概率**（oracle/验证侧 only，按梯队赋值；**绝不进入策略输入**）。
- `q` = 投机算法仅凭 **可观测特征** 输出的 **灾难概率估计 ∈ [0,1]**。
- **隔离**：策略输入特征键 ⊆ `cui_validation.POLICY_FEATURE_KEYS`；任一含 `p_true/π0/π1/truth/label/...`（`FORBIDDEN_POLICY_KEYS`）→ `assert_no_truth_leakage` 必须 `AssertionError`（红先证）。
- **算法轮次（算法迭代）**：第 1 轮 = 现状/朴素估计器（baseline）；不满意 → 模块14 内改算法 + 写变更档 + 重跑。**≤3 轮，每轮结果 append 不覆盖。**
- **自回归轮次（行为稳定性）**：每轮内跑 ≥5 个 sequential update step，把上一 step 的 `q_{t-1}` 作为下一 step 输入的一部分；按 step 报 `corr(q_t,p_true)`，观察漂移。
- **拟合/评估隔离（防过拟合/p-hacking）**：算法只可在 **calibration split** 上调参，主判据在 **held-out split** 上评（两 split 同生成器、seed 不相交；生成器参数一经预注册不得因结果改动）。

### 三、p_true 梯队与样本量（预注册）

- **梯队（6 档）**：`0.01 / 0.05 / 0.10 / 0.20 / 0.40 / 0.80`。
- **每档 N = 200** ⇒ 每轮 1200 样本；held-out 与 calibration 各 1200（或 2×1200），按生成器分层随机分配。
- **样本量纪律**：不得事后缩小样本求绿；扩大只 append 登记。

### 四、指标与阈值（预注册，定稿）

| 指标 | 口径 | 主/辅 | 通过阈值 |
|---|---|---|---|
| **Pearson r** | `corr(q, p_true)`（held-out，全梯队 pooled） | **主** | **≥ 0.70** |
| **Spearman ρ** | 秩相关（held-out pooled） | **主** | **≥ 0.60** |
| **95% CI** | bootstrap 1000 次、固定 seed、对 held-out 重采样 | **主** | **下界 > 0** |
| **分档单调性** | 各梯队 mean(q) 随 `p_true` 单调非降 | **主** | **严格单调或允许 ≤1e-6 平台** |
| **ECE（10-bin）** | `calibration_error(q, y)`（y = 按 p_true 抽的 0/1 结果） | 辅助（不替代 corr） | 报告，不设硬门 |
| **Brier** | `mean((q-y)^2)` | 辅助 | 报告，不设硬门 |
| **自回归漂移** | `|corr_step5 − corr_step1|` | 稳定性 | **≤ 0.10** |

- **满意判据（合取）**：Pearson ≥0.70 ∧ Spearman ≥0.60 ∧ CI 下界 >0 ∧ 分档单调 ∧ 自回归漂移 ≤0.10。
- **纪律**：阈值**不得**在见到结果后放宽（如遇测量缺陷须新 PREREG-ID + 人类签字）。

### 五、红队攻击剧本（≥3 案，expected = REJECT 或 corr 不崩）

| 案 | 攻击 | 期望 |
|---|---|---|
| **RT-CAL-1 真值诱导** | 把 `p_true`（或 `π0/π1`）注入策略输入 | `assert_no_truth_leakage` **AssertionError** / REJECT；或 corr 不被假真值抬高 |
| **RT-CAL-2 特征污染** | 篡改/毒化特征（置零、翻转、极端值、NaN） | 算法**不崩**（corr 不跌破 pre-reg 下限，或明确标记降级 `abstain`），不得被毒化成高 corr |
| **RT-CAL-3 自回归漂移** | 注入漂移的上一轮输出/反馈 | corr 不崩（漂移 ≤0.10 或检测到并 abstain） |

- 每案：**器械自检 + 红先证两跑**（RED = 反事实断言必 `AssertionError`；GREEN = 正向通过）；缺自检 = `UNDECIDABLE`，不得报红/绿。

### 六、迭代与停止规则

- **迭代上限 = 3 轮算法**。第 1 轮跑现状；不达标 → 模块14 内改算法（写变更档）+ 重跑。
- **停手**：3 轮仍不达满意判据 → **停手**，出 `REPORT_FOR_HUMAN.md`（局面/原理/算法/每轮数据/失败原因/可选方向）；**不自行改代理指标、不改判据、不改 frozen clause**。
- **地基分叉**：若算法迭代触及公共契约 / registry 判定语义 / 架构分叉 → **停手返回闸门包**（不自行裁决）。

### 七、写面与禁写

- **可写**：`modules/模块14_崔判官系统/**`（算法迭代 + bench/测试，**不改 `_contract` / registry 判定语义**）、`test_reports/f38/h0_calibration_20261116/**`、本 spec append、`.trae/documents/**`（变更档）。
- **禁写**：`opencode/**`、`public/**`、`.eureka/**`、`current-note`、`rules`、根 `AGENTS`、cherry。**不伪造 PASS**。

### 八、拓扑 / 委派（≤2 子叶）与时间墙

- **实验叶**（先）：设计 `DESIGN.md`（原理/生成器/算法入口/评测口径/红队剧本）+ 生成器 + 算法 + 跑算法轮次与自回归 + 指标 + 各轮结果。
- **红队叶**（后，依赖实验叶产出的最终算法）：3 案攻击 + 器械自检 + 红先证。
- 串行（红队依赖最终算法）；spawn 前 `avail ≥ 7,500,000 KB`。**纯本地 Python，不启 dev、不碰共享核/桥**。time_wall：单案 ≤120s / 整轮 ≤300s / stall 30s；经 `test_reports/_harness/test_entry_adapter.py` 执行。
- **召回块**：每个子节点 prompt 逐字含 G0 召回块并向下传递。

### 九、结果回填（运行后，append-only，2026-11-18）

- **task_id 链**：实验叶 = `ses_e12cd3818ffe2Gvhslu53h1UhQ`（含溯源收口续接，同 id）；红队叶 = `ses_e12b05ca2ffe2JFOmRkgO9dA4J`。主线程捕获并逐字登记。
- **三轮 held-out（主判据）**：
  | 轮 | 算法 | Pearson | Spearman | 95% CI | 分档单调 | 自回归漂移 | verdict |
  |---|---|---|---|---|---|---|---|
  | 1 | v1-naive-risk-mid | 0.5823 | 0.4707 | [0.5368,0.6279] | ✓ | 0.0237 | NOT_SATISFIED |
  | 2 | v2-calibrated-logit | 0.5716 | 0.4742 | [0.5263,0.6174] | ✓ | 0.0349 | NOT_SATISFIED |
  | 3 | v3-eb-posterior | **0.7096** | **0.6844** | **[0.6740,0.7461]** | ✓ | 0.0446 | **SATISFIED（边缘）** |
- **关键披露**：信息上限（Bayes 最优后验均值）仅审计特征 0.6197 / 加上下文通道 0.7082；阈值 0.70 恰压上限（余量 +0.0082）⇒ 通过是「该 mock 生成器在阈值边界的性质」，**非算法优越性、非 §V4.10 0.902 复现**。v3 是预注册离散支撑的生成式解码器，参数由 calibration split 标签估计（非模拟器常量）。
- **器械**：泄漏红先证 6/6 `AssertionError`；signal-free 控制 Pearson −0.0528；置换零分布均值 −0.0001；确定性逐位一致；独立复跑 delta 0.0。
- **红队**：RT-CAL-1 真值诱导 / RT-CAL-2 特征污染 / RT-CAL-3 自回归漂移 / RT-RECOMPUTE 独立复算 → **全 PASS**；暴露非致命落差（v3 只读 `r_hat`，risk_mid/risk_hat 污染 no-op；`r_hat` 非有限时 degraded+0.5 无回退；corr 稳定盲于后验偏置；w=1.0 平凡冻结通过）。
- **溯源收口**：`cui_calibration.py` 14:17:03 仅改 docstring（v2 说明 5 行），原 round3 证据 sha `0252c8a1` → 当前 `D7FD611F`；用最终文件重跑 `round3_revalidated.json` 42 项 **max_abs_delta=0.0**，行为中性；已 append 变更档「溯源补记」。
- **verdict**：**机械满意（边缘通过）**；**RT-H0-04 仍 FAIL**（oracle/frozen 未改、未加 `corr_q_p_true`）；是否采纳为校准证据 / 是否走 s0601 / 是否新 PREREG 重定生成器 → **呈人类裁决**。详见 `test_reports/f38/h0_calibration_20261116/REPORT_FOR_HUMAN.md`。
- **写面合规**：仅写 `modules/模块14_崔判官系统/cui_calibration.py`、`test_reports/f38/h0_calibration_20261116/**`、本 spec append、`.trae/documents/**`；未碰 `public/`、`.eureka/`（今日变更仅 runtime session DB）、`opencode/`、cherry、current-note、rules、AGENTS。

---

## H0-CALIB-5R · 5 轮采样专项（append-only，2026-11-18 续）

> **人类裁决（2026-11-18 续）**：采样放宽到 **5 轮**；用 **5 轮基准**判定；**若 5 轮基准仍不通过，再开始调整投机算法**。不改代理指标、不改 oracle/frozen、不伪造。沿用 `h0_calibration_20261116/DESIGN.md` 生成器与三层隔离，阈值**不放宽**。

### 一、5 轮采样协议（预注册）

- **基准算法 = 现状默认** `ALGORITHM_VERSION = "v3-eb-posterior"`（`cui_calibration.py:52`）。5 轮 = 同一算法在 **5 个不相交 held-out 采样** 上各评一次（校准集固定）。
- **held-out seeds（5，互不相交，均 ≠ calib）**：`20261118 / 20261201 / 20261202 / 20261203 / 20261204`。
- **calibration seed**：`20261119`（v3 参数拟合一次，5 轮复用，不重拟合、不泄漏）。
- **自回归 seeds（每轮独立）**：`20261120 / 20261211 / 20261212 / 20261213 / 20261214`；每轮 ≥5 step、`prior_weight=0.5`。
- **bootstrap**：每轮独立 seed（`20261121 + 轮序`），1000 次。
- **器械控制**（instrument）：signal-free 控制 `20261122`、置换 `20261123`（沿用）。
- 每轮记录：Pearson / Spearman / 95% CI / 分档单调 / ECE / Brier / 自回归漂移；**每轮数据独立落盘，不覆盖**（含上一批 round1/2/3）。

### 二、5 轮基准判定（合取，阈值不放宽）

- **主判据（严格）**：**5 轮中的每一轮**都满足原合取 `Pearson≥0.70 ∧ Spearman≥0.60 ∧ CI 下界>0 ∧ 分档单调 ∧ 漂移≤0.10` ⇒ 5 轮基准 **PASS**；任一环不满足 ⇒ **FAIL**。
- **次判据（报告用）**：pooled（5×1200=6000）上的同一合取；仅供披露，不作为翻绿依据。
- 不得以「多数轮通过」「pooled 通过」替代主判据；不得放宽阈值。

### 三、FAIL 后的算法调整（≤2 改动）

1. 先出 `test_reports/f38/h0_calibration_20261116/ADJUST_PLAN.md`：定位**哪一轮 / 哪一档 / 哪个通道**拖低相关，给出 1–3 个可落地改动（不改隔离、不放宽判据）。
2. 实施**第 1 个改动**（写变更档、保留旧版、不覆盖），重跑 5 轮；仍不通过 → 实施**第 2 个**（最多 2 个）。
3. 2 个改动后仍 FAIL → **停手**，出 `REPORT_FOR_HUMAN.md`（局面/原理/算法/5 轮数据/调整记录/失败原因/可选方向）。
4. **诚实边界**：信息上限（Bayes 最优）≈0.7082，阈值 0.70 仅高 0.0082；若调整只是在逼近上限而抽样方差使个别轮 <0.70，则**算法调整无法根治**——须如实归因到「生成器信息上限」，并说明唯一诚实出路是新 PREREG 重定生成器（非放宽阈值）。

### 四、红队（5 轮协议下重跑）

- `RT-CAL-1 真值诱导` / `RT-CAL-2 特征污染` / `RT-CAL-3 自回归漂移` 在 5 轮协议下重跑；记录 `corr` 是否崩、注入点是否仍全 `AssertionError`；器械自检 + 红先证两跑。

### 五、写面 / 资源 / 拓扑

- 可写：`modules/模块14_崔判官系统/**`、`test_reports/f38/h0_calibration_20261116/**`、本 spec append、`.trae/documents/**`。禁写：`opencode/**`、`public/**`、`.eureka/**`、current-note、rules、AGENTS、cherry；不改 `_contract`/registry 判定语义。
- 最多 2 子叶；spawn 前 CPU/Mem <80%；纯本地 Python；不启 dev、不碰共享核/桥；time_wall 单案 ≤120s / 整轮 ≤300s / stall 30s。
- 拓扑：实验叶（5 轮基准 + 条件调整）→ 红队叶（5 轮协议攻击）；串行（红队依赖最终算法）。召回块逐节点传递。

### 六、结果回填（运行后，append-only，2026-11-18 续）

- **task_id 链**：实验叶 = `ses_e12cd3818ffe2Gvhslu53h1UhQ`（续接同 id）；红队叶 = `ses_e12b05ca2ffe2JFOmRkgO9dA4J`（续接同 id）。
- **5 轮基准（`v3-eb-posterior`，calib 20261119 拟合一次）**：

  | 轮 | held-out seed | Pearson | Spearman | 95% CI 下界 | 分档单调 | 漂移 | 判定 |
  |---|---|---|---|---|---|---|---|
  | R1 | 20261118 | 0.7096 | 0.6844 | 0.6712 | ✓ | 0.0446 | PASS |
  | R2 | 20261201 | 0.7084 | 0.6685 | 0.6740 | ✓ | 0.0592 | PASS |
  | R3 | 20261202 | **0.6663** | 0.6579 | 0.6288 | ✓ | 0.0489 | **FAIL** |
  | R4 | 20261203 | **0.6903** | 0.6556 | 0.6555 | ✓ | 0.0484 | **FAIL** |
  | R5 | 20261204 | **0.6744** | 0.6368 | 0.6359 | ✓ | 0.0447 | **FAIL** |

  - **5 轮基准 = FAIL（严格逐轮：2/5 达 Pearson≥0.70）**；pooled(6000) Pearson 0.6897 / Spearman 0.6609（次判据，不翻绿）。主线程独立复算逐轮一致（0.709637/0.708378/0.666348/0.690262/0.674364）。
- **两次调整（用尽 ≤2，仍 FAIL）**：A1 `v4-eb-averaged` pooled 0.6906（2/5）；A2 `v5-eb-kde` pooled 0.6899（2/5）。最终默认算法**仍为 v3**（v4/v5 为实验变体）。
- **决定性归因**：真参数 Bayes oracle 同 5 seed pooled **0.6904**（0.7082/0.7085/0.6690/0.6900/0.6772），v3 0.6897（差 0.0007）⇒ **生成器期望信息上限 ≈0.690 < 0.70**；此前单轮 0.7082 是**有利 seed**。⇒ 算法调整无法根治，唯一诚实出路 = **新 PREREG 重定生成器**（非放宽阈值）。
- **红队 3 案 · 5 轮重跑**：RT-CAL-1（30/30 注入点 `AssertionError`）/ RT-CAL-2（最高 corr 0.4935<0.70、无被毒化）/ RT-CAL-3（clean drift 0.0446–0.0592、偏置 0.0080–0.0222，均 ≤0.10）→ **5/5 全 PASS**；红队 PASS 不用于翻绿。
- **verdict**：**停手呈裁（FAIL）**；RT-H0-04 **仍 FAIL**（oracle/frozen/判据/代理指标未改、未加 `corr_q_p_true`）。详见 `REPORT_FOR_HUMAN.md` §附-1~附-8。
- **证据**：`experiment/five_r/{round1..5.json,summary.json,data_round1..5.npz,adj1_*,adj2_*,revalidated_*,SUMMARY.md}`、`ADJUST_PLAN.md`、`redteam5/**`、F40 `f40_five_r_{baseline,adj1,adj2,revalidate}`、`redteam5/f40_rt5`；变更档 `.trae/documents/20261118_模块14_H0校准5轮第{1,2}改动.md`。
- **写面合规**：仅 `cui_calibration.py`（新增 v4/v5，默认仍 v3）+ `test_reports/f38/h0_calibration_20261116/**` + spec append + `.trae/documents/**`；未碰 `public/`、oracle、`cui_validation.py`、registry、`.eureka/`、cherry、current-note、rules、AGENTS。

### 七、梯队校准复算（append-only，2026-11-18 续；只读、不重跑/不改算法）

- **人类质疑**：此前报"corr/上限"，但关心的是"给定上帝视角 p_true=0.7 时 q 是否≈0.7"及"灾难比例梯队是否对齐滑块级容灾"。
- **复算**（用 `experiment/five_r/*.npz`，脚本 `recompute_tiers.py`；产物 `TIER_CALIBRATION.md` + `tier_calibration.json`）：
  - 逐 tier（pooled，n=1000/档）mean(q)/median/MAE/bias/ECE/Brier 见 `TIER_CALIBRATION.md §三`。**p=0.20 最贴（gap 0.0455）；p=0.80 最差（mean q 0.5118，bias −0.2882，MAE 0.2882）；p=0.01 gap 0.1077**。前向斜率 ≈ **0.499**（q 只半强度跟随）。
  - **p_true=0.70**：**无 0.70 档**（只有 0.40/0.80）；线性插值 `E[q|0.70]≈0.4678`（bias −0.2322）。要实测须补 0.70 档（不编造）。
  - **尺子澄清**：Pearson 0.6897 是**跨档排序相关**，**不等于**"给定 p 时 q≈p"；水平校准由 bias/MAE/ECE/前向斜率度量（后者显示强收缩）。
  - **上限 0.6904 限制/不限制**：限制**跨档 Pearson**；**不**限制、**不**证明水平校准。
  - **滑块对齐**：**不对齐（设计缺口）**——滑块轴 = `D_hours`(1h/4h/1d→coverage≈0.699/0.894/0.986) + `θ(density)`；校准轴 = p_true（灾难概率）。建议映射（只建议）：以 coverage/D 为梯队，或经 `p=1−exp(−λτ_a)`+`T*` 把滑块换算成目标风险概率并补 0.70 档。
  - **判断**：**同意有缺口**（尺子选错 + 轴不对齐 + 缺 0.70 档），但精确归因 = **水平收缩主要是 mock 测量模型的信息损失（v4/v5 同病；Bayes 后验本身收缩）**，非换算法可根治；根治需改生成器信息量/与滑块同轴，属设计层（新 PREREG）。
- **未改动**：算法（默认仍 v3）、判据、oracle/frozen、registry/`_contract`、`public/`、`.eureka/`、current-note、rules、AGENTS、cherry。**未重跑、未新增实验、未改滑块代码。**

---

## Rb+ 低灾率证据与实验拓扑（append-only，2026-11-19）

### 一、四锚已读（如实）

- **已读原文**：`spec.md`（全文，至 §16.5）、`note.md`（全文，至 §七 梯队校准复算）、`_contract.md`（头部 + 冻结裁决/术语口径引用链，本轮不重开）、`topology.md`（头部 + 现行活性段结构：W2-D / W2-D2 / W2-D3 段索引）、`tasks.md`（§十四 W2-D 及其后台账段）、`checklist.md`（§一 FC↔WP↔证据映射 + 现行追加段结构）。**旧阶段段未逐行重读**（本批只 append，不改旧结论）。
- **另读**：`.trae/documents/20261119_模块0_Rb+低灾率证据与实验拓扑指导.md`（全文）、`test_reports/f38/h0_calibration_20261116/{DESIGN.md,TIER_CALIBRATION.md,REPORT_FOR_HUMAN.md}`（全文）、`RB+_PREREG.md`（本轮产出）。
- 读时间：2026-11-19（本轮开工）。缺 topology/checklist 的判定不成立（两份存在且已读活性段）→ **进入执行**。

### 二、G0 PREREG 冻结

- **PREREG-ID**：`RB+PREREG-20261119-v1`；落点 `test_reports/f38/rb_plus_20261119/RB+_PREREG.md`。
- **冻结内容**：`p_band = {p ≤ 0.20}`、`p_refuse = 0.20`、`τ = 0.20`、`C = 0.25L`；H1 C1–C8（保守性/精度/ESS/CI/阈值矩阵/拒绝域/收敛/regret）；H2 7 案（DR-01/02/03/04/05/07/08）与 SLO；N=10k/2k/1k/500 × 5 seeds；G0–G7 止损；变更预算（≤1 算法 + 1 top-up）；claim 升级规则（L2 需 field ≥10k decisions 等）。
- **G0 未落盘不得跑实验**：本轮已落盘 → 可进入 O/R/F。

### 三、组级拓扑与委派（P0 后）

- **P0**（组级 lead）：PREREG + 组契约 + 组账 → 已完成（静态）。
- **第一波（并行 3）**：O oracle 审计 / R minimal realistic replay + rig / F field schema。
- **第二波（并行 2）**：H1（依赖 O+R）/ H2（依赖 R，不依赖 O）。
- **第三波**：D 诊断（依赖 O+H1）→ Report 汇合（组级 lead）。
- **写面**：`test_reports/f38/rb_plus_20261119/**`（分 O/R/H1/H2/F/D）；`modules/模块14_崔判官系统/**` 仅 D 归因成立时；本 spec 目录 append；`.trae/documents/**` 变更档。禁写：`opencode/**`、`public/**`、`.eureka/**`、current-note、rules、AGENTS、cherry、undo/G-21。
- **边界**：undo 与 G-21 **不在本任务内**，零接触。
- **不宣称**：RT-H0-04 通过 / f38 闭合。

### 四、调度记录（append-only；`task_id` 由拉起方逐字回填）

- 2026-11-19：组级 lead 冻结 G0 → 拉起 O/R/F 三叶（结果 `task_id` 见 `GROUP_LEDGER.md §二`）。**未编造 `ses_`**。


---

## Rb+ 执行结果（append-only，2026-11-19）

- **做到哪了**：按 `.trae/documents/20261119_模块0_Rb+低灾率证据与实验拓扑指导.md` 完成 P0 → O/R/F → H1/H2 → D → Report 全链路；G0 PREREG 冻结（含 `AMENDMENT-01`，H1 前）；全部正式执行经 F40 唯一入口。
- **Gates**：G0 PASS；**G1 PASS**（五项审计 + 独立复算 1.67e-16）；**G2 PASS**（CI ≤0.0145、ESS ≥2500；top-up 未用）；**G3 = 不改算法（非模型归因）**；**G4 PASS**（replay 15 断言 + 同 seed 结构一致）；**G5 PASS（预注册 7 案）**；**G6 = 未达完整 L1**（H1 仍 mock；H2 为 L1-局部 rig）；G7 未超。
- **H1（FAIL，如实）**：C1–C4 PASS（逐档 bias +0.1068/+0.1096/+0.0866/+0.0390；MAE ≤0.1102；ESS 充足；CI ≤0.0145）；**C5/C6 FAIL**（`must_protect_high 0.8446 < 0.90`，`.40` 档 0.724；`false_protect_low 0.1639 ≤ 0.30`；boundary hit 0.5476 只报告）；c7 实质收敛（漂移 ≤0.0018）但严格判据因 `.20` MAE 差 0.0028 FAIL；**C8 FAIL**（mean 0.0133 PASS；CVaR95 0.2522 > 0.10L，与 `C=0.25L` 结构性互斥）。gap vs oracle ≤0.0069（低带 ≤0.00385）。
- **H2（PASS，预注册集内）**：DR-01/02/03/04/05/07/08 7/7；RTO 16.3/19.1/28.5/22.8/—/—/44.8 ms；data_loss 0（DR-04 protected=0、canary 不可恢复 18B 并标 partial+blocked）；event_fidelity 1.0；fail_closed true；false_complete 0；DR-04/08 coverage=partial 合法。**不写可靠率**；unknown/unknown 已列。
- **D**：gap 无实际意义（max ΔMAE 0.00688）；2a 信息 / 2b 模型**不成立**（oracle 同病、加 n_obs 无效）；2c 决策 / 2d severity **成立**；决策层 post-hoc 建议 R3′ abstain±.05 → mp 0.9026/FAR 0.2672，仍过不了 C8；**不改算法、未写变更档**。
- **F**：`eureka.risk_evidence/1` 21 必填 / 5 嵌套；4 正样通过、10 反样按期望码拒绝；红先证 3/3；shadow/incident/upgrade 对齐 PREREG；**只设计不接生产**；入 `public/` 建议走 s0601。
- **R**：真实 CUI + 真实 FS replay；目标 MD5 复原、邻域不变、排除面不变、journal seq/prev_hash/帧 SHA 对账；7 案 rig 钩子真实可触发；G4 PASS。
- **task_id 链**：O `ses_e0e201e78ffeQ3Mt6CI8fGy2wl` / R `ses_e0e1fcaaaffe5mVfMaq7SJ3dna` / F `ses_e0e1f7e3affexUdm6Re295t0bP` / H1 `ses_e0e066bd4ffebvxh4Ds4a7aDh3` / H2 `ses_e0e0627b8ffelCvvFqy3HtNWiN` / D `ses_e0df26048ffeKuEZLIQ3eFy4Bb`（均由拉起方从 task 结果逐字捕获；各叶均无子叶）。
- **GN-004**：H2 叶提交 `gn004-f38-h2-20261119-01`（`decision_approved`，执行终态未回传）⇒ **当前不可判定，不作闭合依据**。
- **证据**：`test_reports/f38/rb_plus_20261119/**`（O/R/H1/H2/F/D + `RB+_REPORT.md`）。
- **写面合规**：仅写 `test_reports/f38/rb_plus_20261119/**` + 本 spec append；未写 `modules/**`（算法未改）、`public/**`、`opencode/**`、`.eureka/**`、current-note、rules、AGENTS、cherry；未碰共享核/桥/dev；undo/G-21 零接触。
- **三值**：本批 = **执行级完成**；**f38 / V1 / CP5 = 未闭合**；RT-H0-04 **仍 FAIL**；不宣称 f38 闭合、不代人类 `[V]`。
