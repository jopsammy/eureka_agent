# GN-004 独立观察 · f38-b (B4 / F1-v2) · W84

> 角色：GN-004 独立观察者（无知之幕）。**只观察与反馈，不授权 / 不闭合 / 不发放"通过"**。
> 三值口径：成立 / 不成立 / 不可判定。claim 上限核验：交付文档均标 `model-conditional`、明确"不宣称产品可用/已闭合"。
> 召回（逐字执行）：`G0-zero-mask-meta-discipline-ritual`（已显式调用）· `M4-ringofamphoreus`（只读）· `cross-branch-coordination`（共享面只读；未起实例）。
> 写面：仅本文件。未改代码/冻结物、未起实例、未宣称闭合。

---

## §0 读取实体（独立读取，非摘要）

- 交付文档：`D:\eureka_agent\E15\{B4_ROLLOUT_W81,CA_RT_B4_W82,MDLT_PERF_B4_W83,GAP_CLOSURE_W84}.md`
  （**实际位置 = 仓库根 `E15/`，非任务所述 `.trae/specs/…/execution/E15/`**；见 §3-H3）
- 报告/台账：`.trae/specs/f38-b-cui-strategy-search/execution/E15/{FINAL_REPORT_W80.html,LEDGER_W80.md,FIGS…}`
- 证据：`test_reports/f38/f38b_w82_ca_rt/20261201T183635Z/{L0..L5,RT}`；`f38b_w83_mdlt/20261201T191125Z/mdlt_b4/*`；`f38b_w83_perf/20261201T190801Z/{micro,e2e_b4,e2e_b3,e2e_inline}/*`；`f38b_w84_gap/20261202T032938Z/*`
- 代码：`cui/f1/concurrency/b4/{q_snapshot,shared_ring,process_learner,learner_process}.py`；`cui/producer.py`；`cui/f1_strategy.py`；`u0_cui_producer.py`；`start_dev.py`；`tests/test_f38b_w84_gap_closure.py`；`tests/redteam_v2/rtv2_cases.py`

---

## §1 逐条判定

### 1. 默认开 F1-v2 的失败路径 — 部分成立（存在 1 条未覆盖路径）
- 已覆盖并实证：学习进程死→回退最近已发布快照（L5.1）；无快照→fail-closed S0（L5.6，`producer.py:1329` gate）；坏 JSON 快照→S0（L5.7）；环满→dropped 如实上报（L5.4）；崩溃→重启（L5.2）；b4 起不来→降级 b3（`producer.py:939-952`）。
- **未覆盖（H1）**：超过 `max_restarts=3` 后 `_dead=True`，但 `published` 仍为 1 ⇒ `is_ready()` 仍 True（`process_learner.py:261-268`）、`_f1_learner_available()` 仍 True（`producer.py:970-985`）⇒ 决策侧永久使用**冻结的陈旧 q**，只有 health 标 `dead=true`，无升级/告警/降级时限。这是"默认开 F1-v2"下一处真实的静默长期降级路径。
- **未覆盖（H2）**：`b4_learner_snapshot.json` 为**合法 JSON 但版本错配**时：`_initial_snapshot` 不做版本/schema 校验（`process_learner.py:116-128`），子进程 `policy.load` 在 `try` **之外**（`learner_process.py:92-93`）⇒ 子进程加载即崩→重启循环（≤3 次，每次重读坏文件，不隔离）→ 最终 S0。结果安全（fail-closed），但无隔离/无快速失败，浪费 spawn 且下次启动重复。
- provider 不可用属核/provider 层，非 B4 路径；MDLT P0 用真实建会话求证（见 §3）。判定：**部分成立**。

### 2. B4 跨进程一致性与 MAX_LAG_WAKE_CYCLES — 双缓冲/栅栏成立；lag 常量为"声明+机制"非运行时强制（部分成立）
- 双缓冲+版本栅栏**成立**：`write` 填非活动缓冲→barrier→写版本→翻 active→置 published（`q_snapshot.py:111-138`）；读者 seq 闭包校验，撕裂重试超限抛 `TornSnapshotError`（`:141-173`）；L1.9/torn 红先证、`test_version_fence_never_returns_mixed_buffer`（50 轮交错）通过。
- `MAX_LAG_WAKE_CYCLES=1`：**常量在代码中定义并导出**（`q_snapshot.py:55`），语义由"读最近已发布快照"结构保证 ≤1 唤醒周期；`wait_for_version`/`wait_for_publish` 提供强一致升级（`:188-211`，超时抛 TimeoutError 不返陈旧）。**但**：`test_lag_contract_constant` 仅断言 `==1`（`test_f38b_w84_gap_closure.py`），**无运行时采样断言实际滞后 ≤1 周期**。故"实现"= 常量+机制，非"运行时强制"。判定：**部分成立**（不把文档当唯一载体，但亦无强制断言）。
- 发布序 payload-before-head 成立（`shared_ring.py:79-105`）；弱内存序不可移植已诚实标注（TSO caveat）。

### 3. 通道 A 28/28、红队 24/24 可复算性 — 成立（有阴/阳双判），复算依赖重跑脚本
- 通道 A：`L0..L5 detail_*.json` 逐案 `status=PASS`，counts `FAIL/BLOCKED/UNDECIDABLE=0`（L0 6/L1 10/L2 3/L3 1/L4 1/L5 7=28）。W84 直跑复核 L1 10/10、L2 3/3 一致。
- 红队：`RT/ALL_CASES.txt` 24 案 `adapter_status=PASS`；逐案 `detail_*.json` 均 `yang_detected=true ∧ yin_pass=true ∧ status=PASS`（脚本核 24/24，bad=0）；W84 `redteam_dev` 26/26 亦全 yang/yin=True。**未发现"阳对照不 FAIL 也算过"的宽松**——阳=构造违规须被检出、阴=干净须通过，双向判据在位。
- 复算性：判据由 `w82_ca_b4.py`/`w82_run_case.py`/`rtv2_*` 可重跑；detail 文件为 run-scoped 汇总，单条数值需重跑复算（符合 MDLT run-scoped），非自包含。判定：**成立**。

### 4. MDLT P0–P3 与 1.08× — P0 成立；性能"同条件"不完全等价、"1.08×"为选择性口径（部分成立）
- P0–P3 **成立**：`mdlt_b4/preflight.json` 全 check=true（kernel pid==listen owner、bridge healthz 200、真实建会话 200、model=deepseek-v4-flash、resource）；`manifest_validation.json` gate=hard、recipe_hit、problems=[]；14 环全 true、selfcheck ok、fixed_points_preserved。`route_agents=headless_producer` **诚实记为 headless（不冒名 UI PASS）**。
- 性能口径：native=`F1PolicyV2.p`（含正则守卫+字符串键后验），b4 走 O(1) int 桶（绕开字符串键）——**输入同流，但计算不等价**（b4 自带索引优势），§4.2 已披露机制。
- **"1.08×"**：取**逐轮中位** 1.0814；合并 1.1103；**逐轮 [0.8433, 1.3508, 1.0, 1.0814, 1.2158]——2/5 轮 >1.2，最高 1.35**。报告如实列出全区间与合并值（非隐藏），但"≤1.2×"仅中位/合并成立、非每轮成立；>2× 触发调优从不发生，"无需调优"结论稳。判定：**部分成立**（结论方向稳，口径需按逐轮分布表述）。

### 5. W84 6 修 4 登记 — 代码存在为真；"11 红先证"标签略宽松（成立，透明度小瑕）
- 6 修均落到代码：#1 attestation（`producer.py:76-145`，`_publish` verify 后 append、失败不改发布决定）；#2 结构化 S6（`classify_public_deny` `producer.py:244`，结构化 permission/路径优先、文案回退保留、带 detector）；#3 `signal_audit.py` 存在且 `producer._v2_observe_tool:1063-1118` 接入、发 `f1_v2_signal_gap`；#4 `E2B/E3B`（`rtv2_cases.py:508/547`，redteam 26/26）；#5 `MAX_LAG`+`wait_for_version`+`barrier`（`q_snapshot.py`）；#8a `version()未发布返回0`（`:176-183`）。回归 54 passed / 67+57 subtests / 26 红队 / L1 10 / L2 3。
- **标注精度**：`gap_tests.txt` 实为 "Ran 11 tests OK"（11 用例，部分为 red-first 结构），而 w84 `redfirst.json` 仅含 1 对（L1.update_dir）；"11 红先证"表述优于证据严格度，非伪报。判定：**成立**（修真有实现；标签应精确）。

---

## §2 硬问题（file:line / 证据）

- **H1（真实缺口）**：学习进程永久死亡后陈旧 q 无升级——`process_learner.py:261-268`（`is_ready` 在 `published=1` 时永真）+ `producer.py:970-985`（gate 永过）。默认开 F1-v2 的未覆盖静默降级路径。
- **H2（鲁棒小缺）**：坏快照无版本/schema 校验、不隔离——`process_learner.py:116-128`；`learner_process.py:92-93`（`policy.load` 在 try 之外→崩溃重启循环）。
- **H3（锚点路由）**：W81–W84 交付 md 位于**仓库根 `D:\eureka_agent\E15\`**，与 `FINAL_REPORT_W80.html`/`LEDGER_W80.md`（`.trae/specs/…/execution/E15/`）**分裂两处**；任务所述 spec-E15 路径并不含这四份。非伪造，但破坏四锚证据共置路由（W82 文档自述"位于仓库根 E14/E15"）。

---

## §3 观察级注意（非硬问题）

- 性能："1.08×≤1.2×"为逐轮中位；2/5 轮 >1.2（最高 1.35）、合并 1.11。建议按逐轮分布表述。
- 通道 A L3/红队 E2/E3 部分用遗留原语——W84 已补 E2B/E3B 原生案并 26/26，未以 B3 冒充 B4（诚实）。

---

## §4 残余登记是否诚实 — 是
`GAP_CLOSURE_W84 §4` 将 #6 UI=`BLOCKED`、#7 密度/回合起点=`UNDECIDABLE`、#5 弱内存序 / #8b 收敛率 / #8c attestation 轮转=登记，**未把"未做"写成"已做"**；`LEDGER_W80` 如实列 adapter 16 案 BLOCKED、null 消费陷阱、S6 文案耦合等。残余三值标注到位。唯一"诚实瑕疵"为 §1-4/§1-5 的口径/标签选择，属披露质量而非假闭合。

---

## §5 建议（≤5）
1. 为 H1 增设陈旧度上限：learner 永久死且 q 超 N 个周期未刷新 → 升级信号或降级 S0，补齐默认开 F1-v2 的未覆盖路径。
2. H2：`_initial_snapshot` 增版本/schema 校验；坏文件改名隔离（`.bad`）以终止重启循环。
3. 将 W81–W84 文档与 `execution/E15/` 证据共置（或登记根 `E15/` 为正式落点），修复四锚证据路由分裂。
4. 性能与红先证按精确口径表述：p99 报逐轮分布（或注明"2/5 轮 >1.2×"）；"11 测试"与"11 红先证对"分开表述。
5. 可选：加运行时 lag 采样断言，使 `MAX_LAG_WAKE_CYCLES` 从"声明+机制"变为可执行断言。

---

**观察结论**：证据真实、残余登记诚实、claim 上限守得住；存在 1 条未覆盖的静默长期降级路径（H1）与 2 处鲁棒/路由小缺（H2/H3），以及性能与红先证的口径选择瑕疵。本观察不构成授权、不宣称闭合；是否放行由主张者与人类裁定。
