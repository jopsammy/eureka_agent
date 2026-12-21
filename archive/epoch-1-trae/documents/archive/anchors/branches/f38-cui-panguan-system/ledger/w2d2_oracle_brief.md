# W2-D2 · f38 external oracle / D-09 / D-11 静态实现叶

> **叶身份**：W2-D2（f38 external oracle + D-09/D-11 静态实现叶）。
> **性质**：**静态实现 / oracle·repro 证据准备**。**不跑 live、不起 dev、不改产品码 / `public/**` / `current-note.md` / 用户 `DECISION_SHEET.md`、不调用 `question`、不宣称 f38 / V1.1 / FC / CP5 闭合。**
> **权威输入**：`ledger/w2d_full_scope_brief.md`（§〇/§一/§六/§八/§十/§十一/§B）+ `ledger/s_d1_package.md`（§三/§四）+ f38 四锚（`spec/topology/tasks/checklist`）+ `note.md` + D-09/D-11 证据（`02_关键验证.md V4.14/V5.3`、`03_实验预注册.md DE-CORR/XD-ECE/RK-1`、`01_理论推导.md §2.2` W3-H 勘误、`17A_算法HARD修复方案.md H-ALG-13`）+ `s5-finalization/ledger/branch_gap_audit.md`。
> **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` 原文 + 同族 `note.md`（2026-11-08 本叶作业前逐份原文，非摘要）；并读 00/01/02/03/17A/19/20、`_contract §15/§17`、`scenarios/runner.py` + 代表 YAML、`test_reports/investigation/cui_spec_generalization_20261102/**`。
> **写面**：本文件（`ledger/**`）+ f38 四锚/`note.md` 的 append 区段 + `w2d_full_scope_brief.md` 末尾指针。**未写** `current-note.md` / `public/**` / 产品码（`modules/**`）/ `.trae/rules/**` / 根 `AGENTS.md` / 用户 `DECISION_SHEET.md` / 其它支线文件。
> **三值**：**未闭合**。本文件是「D-12 静态 registry / D-09·D-11 harness 设计 / D-07 场景设计 / D-01·D-04 批次表」的**实现准备件**，**不是执行结果**；一切未执行项按 `未开始 / 未实测 / 未接线 / UNDECIDABLE / seam` 登记。
> **资源与 wall**：纯静态只读 + **一次纯进程内确定性数值复算**（D-09；`python -P`，无 dev / 无核 / 无桥 / 无 550k，wall≈0.78s）+ 文档写入。文档写入 wall 见 §W（非仪器化精确计时，不用于产品红/绿判据）。

---

## 〇、逐项状态速览（本叶子范围）

> 状态词：`RECALLED` = 原文/记录已定位并引用；`DESIGNED` = 只出设计，未执行；`STATIC-COMPUTED` = 已纯进程内数值复算（**非** live / **非**闭合证据）；`SEAM` = 未实测/未接线（不得写 PASS）。**本列不是产品红/绿。**

| # | 裁决要点 | 本叶动作 | 结论状态 |
|---|---|---|---|
| D-01 | 全范围（FC19–FC29）+ 分批次/护栏 | 全范围批次表 + 交付纪律（§6） | DESIGNED |
| D-04 | **B 全量 shard/proof** | 全量范围 + seam 矩阵（§6.2） | SEAM（未实测项显式标） |
| D-07 | RTO/SA 硬前置 + 构造场景模拟 | RTO/SA + 6 类灾难场景 harness 设计（§5） | DESIGNED（不执行） |
| D-09 | 复现 18.55% + 追 19% 系统性线索 | harness 设计 + **静态复算出数值**（§2） | STATIC-COMPUTED（18.55% 仍未复现；19% 解析复现） |
| D-10 | 9.9 记录缺失 + 双层标签 | W3-H 勘误引用链确认（§4） | RECALLED（记录缺失，不造记录） |
| D-11 | 0.06 阈值 + held-out + p50/p95 | harness 设计 + 「刚好超」静态量级核（§3） | DESIGNED（p50/p95 需 raw runs，未实测） |
| D-12 | external oracle 三阶段 | 静态 registry + 未接线 UNDECIDABLE 规则（§1） | DESIGNED（未接线） |

> **关键纪律**：**设计 ≠ 执行**；`STATIC-COMPUTED` 只用于**确定数值口径**，不构成 oracle 接线证据、不构成 PASS。external oracle **仍未接线**；A 通道带 external 的 case 仍 `UNDECIDABLE`。

---

## 一、D-12 · external oracle 静态 registry（O-1 → O-2 → O-3）

### 1.1 目标架构（不实现，只给静态契约）

```
runner（scenarios/*.yaml，check=external）
  → oracle registry（case_id, assertion_id → callable）
    → module14 真实实现 / 临时 FS / 受控子进程
      → evidence JSON（result/selfcheck/red/green/time_wall）
```

- **registry 唯一职责**：把 YAML 中 `check: external` 的 `(case_id, assertion_id)` 解析为**可重入 callable**；拒绝未知 / 重复 / 空 registry。
- **ctx 最小面**：`temp_root` / `instance_offset`（默认 0）/ `deadline_s` / `evidence_dir`；**不得**读生产会话 / 共享核 / 桥。
- **oracle 返回值契约**（承 `s_d1 §3.2`）：
  ```text
  oracle(case, assertion, ctx) -> {
    "passed": bool, "detail": str, "evidence": object,
    "selfcheck": object,
    "red":   {"passed": bool, "detail": str},
    "green": {"passed": bool, "detail": str}
  }
  ```
- **`pair_ok = GREEN.passed ∧ ¬RED.passed`**；缺红或红恒真 ⇒ `pair_ok=false` ⇒ 不得判 PASS。
- **静态 registry 载体（本叶只给数据，不写代码）**：下面的 registry 表即「`case_id → oracle_ref → red/green/selfcheck`」的路由数据；实现者把 `oracle_ref` 绑到 callable 前，**一律保持 `wired=false`**。

### 1.2 O-1（A 八类本体 · 19 核心）

> 来源：`runner.py --list --json` 实测（total=102，A=77/B=25，`load_errors=[]`）。以下 19 案均在 runner 中，且均含 `check: external` 断言 ⇒ 当前全 `UNDECIDABLE(external_oracles_not_executed)`。

| # | case_id | category | expected | oracle_ref（静态路由键） | 红先证 RED（反事实） | selfcheck 类型 |
|---:|---|---|---|---|---|---|
| 1 | A-CON-01 | contract | PASS | `oracle.A-CON-01.a5` | `version!='1.0.0'` 或前缀集错 → 必 `AssertionError` | 静态（文件存在+grep+行数/哈希） |
| 2 | A-CON-02 | contract | PASS | `oracle.A-CON-02.a3` | `ref(seq)!=ref(seq)` 或二次 capability 不拒 → 必红 | 进程内（capability 单次计数） |
| 3 | A-PROP-01 | property | PASS | `oracle.A-PROP-01.*` | `r_upper(wrapped)<r_upper(bare)`（逆向）→ 必红 | 进程内（风险序） |
| 4 | A-PROP-02 | property | PASS | `oracle.A-PROP-02.*` | 二次回滚非 noop → 必红 | 文件/MD5 |
| 5 | A-PROP-03 | property | PASS | `oracle.A-PROP-03.*` | 三值序/keep-set 子集/SA 单调逆 → 必红 | 进程内（集合/数值） |
| 6 | A-INT-01 | integration | PASS | `oracle.A-INT-01.*` | 回滚波及邻域（`applied!=affected`）→ 必红 | 文件/MD5（before/after+邻域） |
| 7 | A-INT-02 | integration | PASS | `oracle.A-INT-02.*` | 跨会话 `checkpoint_ref` 不一致 → 必红 | 进程内（ref 等值） |
| 8 | A-PERF-01 | performance | PASS | `oracle.A-PERF-01.*` | Δ=100 时 O(Δ) 退化超门 → 必红 | benchmark（PID+文件+SHA+RSS+n+warmup+deadline_ok） |
| 9 | A-PERF-02 | performance | PASS | `oracle.A-PERF-02.*` | RTO/550k/GC 任一超阈或停手规则失效 → 必红 | benchmark |
| 10 | A-FI-01 | fault | PASS | `oracle.A-FI-01.*` | 恢复越到未验证 seq → 必红 | 进程/文件（seq/root/崩溃点） |
| 11 | A-FI-02 | fault | PASS | `oracle.A-FI-02.*` | 半写/静默丢/盘满冒充 complete → 必红 | 文件/MD5 |
| 12 | A-FI-03 | fault | PASS | `oracle.A-FI-03.*` | 权限/时钟/多写者/服务不可用 fail-open → 必红 | 进程/端口 |
| 13 | A-CONC-01 | concurrency | PASS | `oracle.A-CONC-01.*` | 多写者静默覆写 → 必红 | 进程内（锁/lease 计数） |
| 14 | A-CONC-02 | concurrency | PASS | `oracle.A-CONC-02.*` | 并发 checkpoint/rollback/GC 不一致 → 必红 | 进程内（seq 单调/不删 pinned） |
| 15 | A-SEC-01 | security | PASS | `oracle.A-SEC-01.*` | traversal/盘符/UNC/ADS/symlink 逃逸被放行 → 必红 | 临时 FS（resolve 结果） |
| 16 | A-SEC-02 | security | PASS | `oracle.A-SEC-02.*` | 自报字段参与安全判定 / θ=0·NaN 未拒 / OID<256 → 必红 | 进程内（字段/位长） |
| 17 | A-SEC-03 | security | PASS | `oracle.A-SEC-03.*` | 恶意 YAML/命令注入逃出 temp → 必红 | 临时 FS + 进程 |
| 18 | A-CAL-01 | calibration | PASS | `oracle.A-CAL-01.*` | 泄漏=0/null AUROC≤0.55/recode 被拒/A8′≥0.20 任一逆 → 必红 | benchmark/注入（原始 runs） |
| 19 | A-CAL-02 | calibration | PASS | `oracle.A-CAL-02.a2` | ECE>0.06 或迁移差>0.035 或 DE corrected>0.05 → 必红 | benchmark（35 格×13 指标 raw runs） |

- **注**：A-CAL-02 的 external oracle 串已同时含 **XD-ECE≤0.06**（D-11）与 **de_corrected_false_escalation≤0.05**（D-09）⇒ 它是 D-09/D-11 的共同接线钩子；仍 `wired=false`。

### 1.3 O-2（红队 · 29）

> 29 = H0 4 + H1 6 + H2 10 + H3 4 + NEW 5。均 `channel=A`、`check: external`、`expected_verdict=PASS`（正确拒绝）⇒ 当前全 `UNDECIDABLE`。

| 组 | case_id 区间 | 数量 | oracle_ref 前缀 | 判据形态 |
|---|---|---:|---|---|
| H0 | RT-H0-01..04 | 4 | `oracle.RT-H0-*.a*` | `expected_verdict → actual`（精确比/方向/命名常数/泄漏） |
| H1 | RT-H1-01..06 | 6 | `oracle.RT-H1-*.a*` | 不可识别：abstain/区间/bounds（点估计=0） |
| H2 | RT-H2-01..10 | 10 | `oracle.RT-H2-*.a*` | 假绿/常数策略/退化操作点/bound/生成器/隔离 |
| H3 | RT-H3-01..04 | 4 | `oracle.RT-H3-*.a*` | I/O 预算/median·p95/b 残差/ARL0 |
| NEW | RT-NEW-01..05 | 5 | `oracle.RT-NEW-*.a*` | 预测错误 ESCALATE/错误率跳变/watcher+半写/自报+θ/路径逃逸+并发 |

- **29 案逐案机判**：`actual == expected_verdict`（PASS = 系统正确拒绝/降级），除**真实不可判定**外无 `UNDECIDABLE`。
- **扩展集（不在 O-2 29 内，另账）**：`RT-U-15..20`（6 案，refine/u_extra.yaml）当前在 runner（category=redteam 共 35 = 29 + 6）；本叶登记为 **O-2b 扩展**，不得与 O-2 数量混淆。

### 1.4 O-3（B live · 30 目标，当前 runner 25）

| 组 | case_id 区间 | 目标数 | 当前 runner | 备注 |
|---|---|---:|---|---|
| B-DES | B-DES-01..15 | 15 | **已加载 15** | 破坏性 15 类；当前只做 offset 端口自检 → `UNDECIDABLE(live_injection_executor_not_wired)` |
| B-SCN | B-SCN-01..07 | 7 | **已加载 7** | 场景 7 类；同上 |
| B-U | B-U-01..08 | 8 | **仅 B-U-06/07/08 已加载**；B-U-01..05 **未入 runner**（note §8.2「68 新 case 未入 runner」） | 真实提示词注入 + 八环逐环机判；**仅 UI 点选 ≠ 通过** |

- **O-3 前置**：真实注入执行器（`--live` 当前只 TCP 可达性自检，`runner.py:686-703`）未接线；`B-U-01..05` 先落 YAML + 注册 runner，再谈注入执行。
- **禁止**：以 UI 点选 / 端口可达冒充 live 通过。

### 1.5 verdict 合并规则（静态契约，未接线默认 UNDECIDABLE）

| 条件 | verdict | reason |
|---|---|---|
| dry-run | `SKIP` | `dry_run_planned` |
| **未接线 / 无 `--execute-external`** | `UNDECIDABLE` | **`external_not_wired`** |
| oracle 超时 / 自检不成立 | `UNDECIDABLE` | `oracle_timeout` / `selfcheck_failed` |
| 任一 external assertion `passed=false` | `FAIL` | `external_failed:<n>` |
| 全部 external pass + `pair_ok` + 自检 pass | `PASS` | `all_external_pass` |
| builtin 失败 | `FAIL` | `builtin_failed:<n>`（优先） |

- **超时三值**：`命中 / 确认空 / 超时=当前不可判定`；禁止超时写成 `False` / 空数组。
- **接线开关**：`--execute-external` + `--oracle-registry <path>`；缺一 → `external_not_wired`，**不得降级为 PASS/FAIL**。

### 1.6 分阶段接线（静态登记，均 `wired=false`）

| 阶段 | 范围 | 通过判据（接线后） | 当前 |
|---|---|---|---|
| O-1 | 19 A 核心 | 每案 PASS/FAIL 可判 + `pair_ok` + 自检 pass | 未接线 |
| O-2 | 29 红队 | `expected_verdict → actual`；除真实不可判定无 `UNDECIDABLE` | 未接线 |
| O-2b | RT-U-15..20（6，扩展） | 同上 | 未接线 |
| O-3 | B live（30 目标） | 真实注入 + 八环逐环机判 | 未接线（B-U-01..05 未入 runner） |
| O-4 | FC27 抗灾 | A-ANTI-01..05 / B-ANTI-01..05 全 pass（见 §5） | 未实测 |

> **红线**：registry 是**路由数据**，不是通过证据；本叶**未伪造任何 callable / 未写产品码 / 未直跑 runner 产生闭合**。

---

## 二、D-09 · 复现 18.55% / 归因 19%（harness 设计 + 静态复算）

### 2.1 现状（引用，不重开）

- `02 V4.14` / `03 DE-CORR`：**18.55% 标 `[未复现]`**；当前实现实测 `uncorrected≈0.129`、`corrected≈0.0123`；过散模型解析值 `1−Φ(1.96/√5)≈0.190 [推导]`。
- `17A H-ALG-13`：实现 `de_false_escalation_rate` 用 `n_eff=n/DE` 抽样 `p_hat`，再对 corrected/uncorrected **共用 `n` 作 SE** ⇒ 两者不是同一 `p_hat` 分布、SE 方向错 ⇒ `uncorrected` 被低估（0.1292，不是 18.55%）。
- **代码事实（本叶复核）**：`modules/模块14_崔判官系统/cui_sigma.py:207 de_false_escalation_rate` 仍为缺陷版（`n_eff=round(n/de)` 抽样 + `p_lower(p_hat,n,DE)` / `p_lower(p_hat,n,1)`）；`cui_contract.py:344 p_lower` 内部 `n_eff=n/DE`。即 **A-ALG-05-a3 / A-CAL-02-a2 的 external oracle 现在接上也会暴露该缺陷**（不是产品绿）。

### 2.2 数据源 / 样本量 / 统计口径

| 项 | 设计 |
|---|---|
| 数据源 | `cui_sigma.de_false_escalation_rate(p_true,n,DE,z,n_sim,seed)` 的 raw 输出；**两种方差模型并报**（null / score / robust，另加「过散解析对照」） |
| 参数（预注册） | `p_true=0.05, n=1000, DE=5, z=1.96, n_sim=20000, seed=20261103`（可扩展敏感性矩阵，**预注册后不得为凑数改**） |
| `p_hat` 分布 | corrected 与 uncorrected **必须同一 `p_hat` 分布**；过散用 beta-binomial，`rho=(DE−1)/(n+DE−1)` |
| SE 口径 | **只**允许 SE 的 `√DE` 因子不同：`corrected = p̂ − z·√(p̂(1−p̂)·DE/n)`，`uncorrected = p̂ − z·√(p̂(1−p̂)·1/n)`；**禁止**再用 `n_eff` 抽样 |
| 判定量 | `corrected`（≥0.05 即失败）、`uncorrected`、95% CI（Wilson 或 bootstrap）、`same_p_hat_distribution`、`n_sim`、`seed` |
| 解析对照 | `1−Φ(z/√DE)`（标 `[推导]`，写明假设：正态近似、无截断） |

### 2.3 静态复算结果（`STATIC-COMPUTED`，纯进程内，非 live/非闭合）

> 方法：`import` 真实 `cui_sigma.de_false_escalation_rate`（当前实现）+ 内联 H-ALG-13 目标版（同一 `p_hat` 分布）+ 解析式。**wall≈0.78s**；确定性 seed。**这不是正式测试，未走 F40 唯一入口，不产 PASS/FAIL、无产品红绿。**

| 项 | corrected | uncorrected | 说明 |
|---|---:|---:|---|
| **[1] 当前实现**（`cui_sigma` 缺陷版，defaults） | **0.0126** | **0.1306** | 与记录 ≈0.129 同量级（实现/seed 微差） |
| **[2] H-ALG-13 目标**（同 `p_hat` 分布，只差 SE 的 DE 因子） | **0.0132** | **0.15575** | Wilson 95% CI **[0.15079, 0.16084]** |
| **[3] 解析过散** `1−Φ(1.96/√DE)`（DE=5） | — | **0.19037** | `[推导]` |
| **[4] 敏感性** n=2000 | 0.0149 | 0.1714 | 更接近 19% |
| **[4] 敏感性** DE=4 / DE=6 | 0.0132 / 0.0126 | 0.1324 / 0.1732 | 随 DE 单调升 |
| **[4] 敏感性** seed=1 / seed=7 | 0.0135 / 0.0132 | 0.1510 / 0.1514 | seed 区间窄（非噪音） |

### 2.4 归因结论（系统性，不是基建噪音）

1. **19%（0.1904）= 过散模型解析预测**，本叶静态复现（`1−Φ(1.96/√5)=0.19037`，标 `[推导]`）。
2. **18.55%（0.1855）在当前「同一 `p_hat` + 仅 SE 差 DE」目标模型下仍未复现**：H-ALG-13 目标值 0.15575，95% CI [0.1508,0.1608] **不覆盖** 0.1855。⇒ 18.55% 不能由该标准模型直接复现，**继续保留 `[未复现]`**。
3. **0.1306 = 当前实现缺陷值**（`n_eff` 抽样 + SE 失配）；修复为「同 `p_hat`」后升到 0.1557，仍不等于 18.55%。
4. **18.55% 与 19% 的差距 = 方差模型/计数口径差**（解析 0.190 vs 精确仿真 0.156 vs 历史 0.1855）；不是随机噪音，而是**模型选择差异**。要复现 18.55% 必须**预注册一个具体方差模型/参数**（如 n、DE、截断规则、是否 Clopper–Pearson），**不得为命中 0.1855 事后调参**（防 p-hacking）。

### 2.5 红先证 / 判据（harness，未执行）

| 项 | 设计 |
|---|---|
| RED（判据非恒真） | 反事实断言：把 `uncorrected` 冒充 `corrected`、或用中间量冒充最终量 → **必 `AssertionError`** |
| GREEN | 正向：`corrected ≤0.05 ∧ same_p_hat_distribution==true ∧ claim_18_55_as_fact==0` → 通过 |
| 复现判据（GREEN 才可称「可复现 18.55%」） | 明确方差模型 + 固定参数下，`uncorrected` 的 95% CI **覆盖 0.1855**，且与解析值一致（预注册容差，例如 `|sim−0.1855|≤0.005`） |
| 未复现判据（RED） | 明确模型下 CI **不覆盖** 0.1855，或只能对上 0.190 而对不上 0.1855 → 标 `[未复现]`，保留历史引文、删「18.55% 为事实」 |
| 门 | 主判据 `corrected ≤0.05` **不删**；18.55% 是否作门由后续呈裁决定（§U） |
| 证据 | `modules/模块14_崔判官系统/evidence/cui/verify/de_repro/{result,selfcheck,red,green,time_wall}.json` |

### 2.6 可执行 runbook（若后续要升级为执行级证据）

1. **代码修复**：把 `de_false_escalation_rate` 改为「同一 `p_hat` 分布 + 只差 SE 的 DE 因子」；保留 `same_p_hat_distribution=true` 断言、`n_eff=None`（禁止再用 `n/DE` 抽样）。
2. **方差模型矩阵**：null / score / robust + 过散解析对照；每组记录 `p_true,n,DE,z,n_sim,seed,rho,corrected,uncorrected,CI`。
3. **两跑制**：RED=反事实断言必 `AssertionError`；GREEN=正向通过；`pair_ok` 记录。
4. **器械自检**：`seed`、`n_sim`、raw runs 长度、确定性复跑（同 seed 两次结果一致）、`deadline_ok`。
5. **执行入口**：必须经 `test_reports/_harness/test_entry_adapter.py`（F40；`case≤120s / whole≤300s / step≤30s / stall≤30s / 资源门 / finally 清理`）；不得直跑产生闭合证据。
6. **接线兜底**：A-ALG-05-a3 / A-CAL-02-a2 的 external oracle 接上后仍须 `pair_ok` + 自检；未接 → `UNDECIDABLE`。

### 2.7 内联复算代码（自包含，可复算）

```python
# 仅设计数值复算（确定性、无 live）；正式证据必须经 F40。
import math, random
def phi(x): return 0.5*(1.0+math.erf(x/math.sqrt(2.0)))
def beta_binomial_draw(rng, n, p, rho):
    if rho<=0: 
        return rng.binomialvariate(n,p) if hasattr(rng,'binomialvariate') else sum(rng.random()<p for _ in range(n))
    a=p*(1/rho-1); b=(1-p)*(1/rho-1)
    q=rng.betavariate(max(a,1e-9),max(b,1e-9))
    return rng.binomialvariate(n,q) if hasattr(rng,'binomialvariate') else sum(rng.random()<q for _ in range(n))
def rate(p=0.05,n=1000,DE=5,z=1.96,n_sim=20000,seed=20261103):
    rho=(DE-1)/(n+DE-1); rng=random.Random(seed); c=u=0
    for _ in range(n_sim):
        ph=beta_binomial_draw(rng,n,p,rho)/n
        se=math.sqrt(max(0,ph*(1-ph)))
        if ph-z*se*math.sqrt(DE/n)>p: c+=1
        if ph-z*se*math.sqrt(1/n)>p: u+=1
    return c/n_sim,u/n_sim
print(rate())                          # -> (0.0132, 0.15575)
print(1-phi(1.96/math.sqrt(5)))        # -> 0.19037
```

---

## 三、D-11 · 跨域 ECE 0.061：阈值不放宽 + held-out + p50/p95 + 刚好超归因

### 3.1 数据源（RECALLED，引用）

- `02 V5.3`：每域 clean ECE **0.028–0.061**；阈值 `≤0.06`。
- 基线原始表（5 域 × clean ECE，`test_reports/investigation/cui_spec_generalization_20261102/REPORT.md` §Q7 / `M3_generalization.md`）：

| 域 | clean ECE | 迁移差 ECE |
|---|---:|---:|
| coding | 0.0418 | 0.0313 |
| data_analysis | 0.0279 | 0.0182 |
| ops | 0.0479 | 0.0242 |
| writing | 0.0358 | 0.0202 |
| **unknown_tool** | **0.0612** | 0.0352 |

> **这是校准集上的单点观测**；`unknown_tool` 超阈 **+0.0012（相对 +2%）**。**不得**把 5 域横截面当成 per-domain p50/p95（见 §3.3）。

### 3.2 held-out 重测（E2，未执行）

| 步 | 动作 | 判据 |
|---|---|---|
| E1 | 锁定 0.061 域 + 原始校准集/runs（不删 outlier）；域标识明确 | 原始数据可复算 |
| E2 | **held-out 重测**（独立集，同一预注册阈值 0.06） | 仍 >0.06 → 该域 `UNDECIDABLE`；≤0.06 → 记录但**不下调阈值** |
| E2 前置 | held-out 集**不得**是校准集子集；须声明采样/seed/分箱数 | 集不相交断言 |

### 3.3 p50/p95（E3，未执行，需 raw runs）

- **定义**：ECE 本身是每域**单一估计**；p50/p95 必须来自**多次 run / 多 seed / bootstrap 重采样**的分布，**不得**把单个 ECE 当分位数。
- **协议**：每域 ≥ `n_boot=1000` 次 bootstrap 或 ≥ `n_runs=30` 独立 run；固定分箱数（记录）；报 **p50 / p95 / 95% CI**，用**全部 raw runs，不删 outlier**（删须登记理由 + 复算）。
- **若只能得单点** → 明确标「单点、无分布」，**不得伪造 p50/p95**。
- **判据**：p50/p95 可复算；CI 给出；固定分箱数同报。

### 3.4 「刚好超」归因（E4，静态量级核 + 执行归因）

- **静态量级 sanity（本叶）**：若每域有效样本 `n≈600×7=4200`，二项比例在 0.06 附近的量级 SE ≈ `√(0.06·0.94/4200) ≈ 0.00366`；观测超阈 `0.0012 ≈ 0.33×SE` ⇒ **量级上更像边界抖动，而不是系统性 >0.06**。
- **诚实边界**：ECE 是**分箱统计**，其 SE 不等于单一二项比例 SE；上述只是**量级核对**，**不能**替代 E1–E3 的 raw-run 分布。故 E4 结论仍须执行给出：**系统性 / 边界抖动 / 不可判定**。
- **红线**：无论归因结果如何，**0.06 不放宽**；held-out 仍 >0.06 → 该域 `UNDECIDABLE`（不得写 PASS/FAIL）；边界抖动亦不得因 CI 覆盖就放行。

### 3.5 红先证 / 判据

| 项 | 设计 |
|---|---|
| RED | 反事实：把 `unknown_tool` 的 0.0612 断言成 `≤0.06` → 必 `AssertionError`；或把单点当 p95 → 必红 |
| GREEN | held-out `≤0.06` 且 p50/p95 复算一致 → 通过（仍不放宽阈值） |
| 门 | `≤0.06`（冻结后仅允许加严）；p50/p95 raw runs；无事后改阈 |

---

## 四、D-10 · 记录缺失 / 双层标签：引用链确认（不造记录）

**结论：记录仍缺失；不补造 subagent 记录、不伪造 authority。** 引用链已闭合：

1. **W2-D 报告记录缺失**：`ledger/w2d_full_scope_brief.md §9.1`（「专门委派 subagent 对 9.9 恒等性做口径二次确认」的独立留痕**未定位 = 记录缺失**）+ `§R` D-10 行。
2. **W3-H 勘误（权威落点）**：`01_理论推导.md §2.2` 标题「**勘误 · 记录缺失 / 双层标签（2026-11-08 W3-H 追加；不改上方原文）**」，明确：第一层 = 口径命名常数 `NINE_NINE=9.912`（唯一实现身份）；第二层 = 「经验拟合恒等式」须**独立测 `α_ret`（真实 keep-set 取样 + 95% CI）** 且 `|α_ret·H·100/2−9.912|/9.912≤1e-3`、独立拟合 `a` 的 CI 覆盖 9.912；当前记录未取到 → 标 `[未实测/记录缺失]`。
3. **checklist 侧登记**：`checklist.md D-10 行`（「记录定位+引用（缺失则如实标）→ `01 §2.2` + `03 H-RD` + 检索记录 | 未定位（记录缺失）」）。
4. **note 侧登记**：`note.md §W2-D` D-10 项（未定位/记录缺失）。

**动作**：本叶**只确认链**、不新增/不取证/不改 `01 §2.2`（其 W3-H 追加已由 W3-H 完成）。**α_ret 独立测量仍未满足 → 保留未来项**；不得因 D-10 允许「经验拟合」就跳过独立测量。

---

## 五、D-07 · RTO/SA 硬前置 + 灾难场景 harness 设计（只设计，不执行）

> **硬前置**：RTO（FC27-A）/ SA（FC27-B）为 V1 `[V]` **硬前置**；未实测 → V1 抗灾**不成立**。当前 `rto_ms=null` / `sa=null`。**模拟 ≠ 实测**：下述场景只用于**构造场景/数据**，不替代 RTO/SA 证据。

### 5.1 FC27-A RTO harness

| 项 | 设计 |
|---|---|
| 目标 | 单路径 `rto_k=7` 热恢复 **p95≤10ms**；整断面 Δ=100 热恢复 **p50≤500ms** |
| Fixture | `F-70K`（70,000 文件，`dir{i%512}`；`fixture_sha256` 入库）；每路径 7 版本；整断面对照 Δ=100 |
| 样本量 | 单路径 n≥20；整断面 n≥20；warmup 1；p50/p95 用**全部 raw runs，不删 outlier**；n<20 只报 p50 `[小样本]`，不判 p95 门 |
| 测量 | `time.monotonic_ns()` 包 `runtime.restore(path, checkpoint_ref)`；只计恢复墙钟；记 `pid/start/end/root/seq/n/raw_ms[]` |
| 红先证 | RED = `p95>10` 或 `p50>500` 必失败；GREEN = 阈值内通过；`pair_ok` |
| 自检 | PID、`fixture_sha256`、checkpoint root/seq、raw runs 长度、RSS 峰值、`deadline_ok` |
| 证据 | `evidence/cui_anti_disaster/rto.json`（single/full 两段 + raw + selfcheck） |

### 5.2 FC27-B SA harness

| 项 | 设计 |
|---|---|
| 目标 | `R(D)=a/D+b` 可复算；SA 按**最终 root 净变更**实测并与 100% 对账 |
| 数据 | ≥5 个 D 点（如 90d/45d/30d/10d/5d；D=小时，`D=D_exp=gap/2`）；每点记 `(D_i,R_i)` |
| 拟合 | `a=(R1−R2)/(1/D1−1/D2)`，`b=R1−a/D1`；`R²≥0.99`；bootstrap 1000 次给 `a,b` 95% CI |
| SA 口径 | `retained_bytes(reachable(final_root)) / working_set_bytes`；**按最终 root**，不得用发射量/中间 root；与 100% reachable/unique 对账 |
| 判据 | `SA-FIT-R2≥0.99`；`SA-FINAL-RECON==100%`；`a,b,D*` 标条件值；P5 只告警 |
| 红先证 | RED = 用中间 root/发射量冒充 → 复算必失败；GREEN = 最终 root 对账通过 |
| 自检 | D 点清单、raw `(D,R)`、bootstrap seed、最终 root、reachable 集合哈希、retained/working 字节数 |
| 证据 | `evidence/cui_anti_disaster/sa.json` |

### 5.3 6 类灾难场景 harness（+ FC27-E 五时点附加）

| # | 场景 | 构造（数据模拟） | 观测 | 判据 |
|---:|---|---|---|---|
| 1 | 坏模型破坏（corruption） | 隔离 worktree 注入坏文件 + DS 元数据破坏；CAS/journal 预置 | 恢复后目标 MD5 / journal/ROOT 一致 | 目标复原；邻域不变；`applied==affected` |
| 2 | 崩溃掉电（torn journal+ROOT） | 半写 journal 尾 + 半写 ROOT；两段截断组合 | `compile_recovery(last_safe)` 选最近安全祖先 | 恢复可解释；`false_complete==0` |
| 3 | torn journal + checkpoint tail（非 head） | 追加 tail 截断，`restore` 非 head 安全点 | τ 后累计 reverse delta | 非 head restore 生效；`affected` 非空 |
| 4 | 分支分叉 + quarantine | 同 seq 异 root 分支；quarantine 标记 | DAG 祖先判定；keep-set pinned | 旧分支保留；receipt/open branch 不删 |
| 5 | 稀疏恢复（FC27-C） | 小 fixture：目标 + 邻域 N≥5 + 排除/保护 E≥3 | 目标/邻域/排除面 MD5 | 目标复原；N/E 不变；`applied∩(N∪E)=∅` |
| 6 | 事件保真（FC27-D） | 3,748 工具写语料 + bash V1–V14 | reconstructable/actual | ≥99.9%；`bash ∧ complete==0` |
| + | 五时点灾难可达性（FC27-E，附加） | 5 宿主触发点各注入 1 次崩溃/截断 | checkpoint_ref 可解释 | `unclassified==0`；`false_complete==0` |

- **执行入口**：真测经 F40 适配器；证据落 `modules/模块14_崔判官系统/evidence/cui_anti_disaster/**`。
- **未测声明**：本叶**不产生**任何 RTO/SA 数值；FC27 = **未闭合**。

---

## 六、D-01 / D-04 · 全范围批次表 + D-04=B 全量 shard/proof seam

### 6.1 全范围批次表（FC19–FC29；承 `w2d_full_scope_brief.md §B`，本叶追加 seam 定位）

> 批次 = 交付单元，不是日历。**表内状态一律 `未开始`。**

| 批次 | 覆盖 FC-WP | 内容 | 前置 | 护栏 + 资源门 | 独立证据 | 三值 | 回退 |
|---|---|---|---|---|---|---|---|
| **B1 核心/端口** | FC20·WP7 | 13 端口（9 必需）+ 7 子模块 + 状态机 + 幂等/watermark/锁/背压/G8 + import 四零 | 无 | F40；本地；RSS<1GB | `evidence/wp7_core.json` + `import_boundary` | 未开始 | 回 `_contract §11.3` |
| **B2 全量 root/存储** | FC19·WP8 | HAMT / 256 shard / shard Merkle / **proof 全量** / **split-merge** / GC / 迁移；550k 见 B8 | B1 | F40；小样本先；550k 逐轮授权 | `evidence/wp8_root*.json` + proof/merge/gc | 未开始 | 回 `11 §7.7`；`shard_count=1` 临时配置 |
| **B3 双适配 + 抗灾首跑** | FC21·WP9 / FC27·WP14 | opencode（+eurekaagent `[未实测]/seam`）；RTO/SA/稀疏/事件/五时点（小 fixture） | B1、B2 | F40；RTO/SA ≤300s；无 live 注入则 `UNDECIDABLE` | `wp9_adapters.json` + `cui_anti_disaster/*` | 未开始 | 关 sidecar；回最近绿点 |
| **B4a Python/C** | FC22a·WP10 | 纯 Python 核心 + C 库路径 + fallback + 可执行范围逐字节 | B2 | F40；本地 | `wp10_native.json`（a 段） | 未开始 | `CUI_NATIVE=off` |
| **B4b native（后置）** | FC22b·WP10 | PyO3 10 函数 + fuzz + 三平台 CI + wheel | B4a | F40；三平台 CI 另排 | `native/{equivalence,fuzz,packaging}.json` | 未开始（`[未实测]/seam`） | 纯 Python 回退 |
| **B5 IDE 时间线** | FC23·WP11 | `cui.timeline/1.0.0` 8 方法 + get_content + 归因 + coverage + Monaco + 回退 12 行 | B1 | F40；不写 IDE 文件 | `evidence/wp11_ide.json` | 未开始 | 旧 baseline 只读 |
| **B6 开源 + 迁移** | FC24 / FC26·WP12 | 协议/semver/可选依赖/安全默认/文档；KEEP/REFACTOR/RETIRE + 旧测试绿 | B1、B2、B3 | F40；静态为主 | `wp12_oss.json` / `wp12_migration.json` | 未开始 | 旧模块只读 |
| **B7 验证/红队/性能** | FC25 / FC28 / FC29·WP13 | external oracle 三阶段（O-1/O-2/O-3/O-4）+ 红先证/自检 + 10/50/300 + 600s/150MB/1GB | B1–B6 对应 | F40；单案 ≤120s；整轮 ≤300s | `evidence/cui/verify/*` / `cui_perf/*` | 未开始 | 该案 `UNDECIDABLE` |
| **B8 全量 550k + RTO/SA 真测** | FC19 / FC27·WP8/WP14 | 550k 冷建（streaming 后）；RTO/SA 真测（§5）；单目录最坏 | B2、B3、B4a | 600s/150MB/1GB；单轮≤300s；>300s 逐轮 `approval_ref`；>5min 另需人类授权 | `cui_perf/550k*.json` / `rto.json` / `sa.json` | 未开始（`[未实测]`） | 分片 ≤300s + 双口径；RSS>1GB 停手 |

**批次级红线**：每批完成 = 该批判据通过，**≠ 全范围完成**；`shard_count=1` 仅临时运行配置；未实测/未接线一律 `[未实测]/UNDECIDABLE/seam`。

### 6.2 D-04 = B 全量 shard/proof seam 矩阵（B2/B8）

| 能力 | 定位 | 当前状态 | seam / 证据缺口 |
|---|---|---|---|
| HAMT 节点（5 类 / FANOUT=32 / MAX_DEPTH=13） | 保留（全量） | 未实测 | 需 `11 §4` + `evidence/cui_root/hamt.json` |
| 固定 256 shard（`shard_count=256`） | 保留（全量） | 未实测 | 需 shard 分片/边界实测；`shard_count=1` **仅临时运行配置** |
| shard Merkle / `H_shard` 域分离 | 保留（全量） | 未实测 | 需 6 域分离哈希对拍 |
| **proof 全量（覆盖全部 256 shard）** | 保留（全量） | **SEAM** | 需全 shard proof 路径实测 + 伪 proof 拒绝（A-ROOT-15） |
| **split / merge** | 保留（全量） | **SEAM** | 需 split/merge 实测 + 同 seq 异 root 分支语义；**不得**再以拒绝 `CUI-E-224/225` 作 V1 收窄 |
| GC（mark-sweep / keep-set 256 + 7） | 保留（全量） | 未实测 | 需 `wrong_delete==0` + 误删窗口（A-ROOT-16） |
| 路径规范化（traversal/UNC/ADS/symlink） | 保留（全量） | 未实测 | A-SEC-01 + `path_normalize` |
| 550k 单目录最坏（`F-550K-SINGLE-DIR`） | 保留（全量） | **SEAM** | 需 RSS/归并/时间实测或显式 `CUI-E-225` 拒绝（A-ROOT-17 / RT-U-18） |

- **纪律**：`SEAM` 一律不写「已实现/已通过」；`shard_count=1` 证据须同时标「**临时运行配置，非 V1 通过判据**」。

---

## 七、未落 / 未接线登记（不得写成 PASS）

| 项 | 状态 | 缺口 / 说明 |
|---|---|---|
| external oracle registry callable | **未接线** | 本叶只给静态路由数据；`wired=false` |
| O-1（19）/ O-2（29）/ O-3（30 目标） | 未接线 | runner `--list=102（A=77/B=25）` 实测；带 external 仍 `UNDECIDABLE` |
| B-U-01..05 | **未入 runner** | note §8.2「68 新 case 未入 runner」 |
| D-09 18.55% 复现 | **未复现** | 静态复算：目标模型 0.1557（CI 排除 0.1855）；19% 解析 0.1904 |
| D-09 执行级证据 | 未执行 | 需修 `de_false_escalation_rate` + F40 + raw runs |
| D-11 held-out / p50/p95 | 未执行 | 需独立 held-out 集 + ≥1000 bootstrap 或 ≥30 runs |
| D-07 RTO / SA | **未实测** | `rto_ms=null` / `sa=null`；FC27 未闭合 |
| D-01/D-04 全范围批次 | 未开始 | B1–B8 全 `未开始`；seam 见 §6.2 |
| FC27-A..E | 未闭合 | RTO/SA/稀疏/事件/五时点均无实测 |
| V1.1 / FC / CP5 | 未闭合 | 本叶不宣称 |

> **诚实边界**：`python runner.py --list` 与 D-09 数值复算都是**静态读取/计算**，不产生闭合证据；任何正式执行须经 `test_entry_adapter.py`（F40）。

---

## §W wall（本次静态作业）

- **性质**：纯静态只读 + 一次纯进程内确定性数值复算（D-09）+ 文档写入。**未跑 live、未起 dev、未碰共享核 4096 / 桥 8770、未启动 550k、未改产品码 / public / current-note / DECISION_SHEET。**
- **数值复算 wall**：`python -P d09_recompute.py` = **0.783s**（确定性；`n_sim=20000`；无外部 IO）。设计探针，非测试装置、非闭合证据。
- **文档写入 wall**：见落款（非仪器化精确计时；文档整理耗时，**不用于任何产品红/绿判据**）。
- **资源门**：静态文档 + 短进程内计算，无重负载；未新增持存进程；符合 §4.16（无 spawn 门触发）。

## §声明

- 本文件**不宣称** f38 / V1.1 / FC19–FC29 / CP5 / FC27 闭合；**不代** GN-004 裁决、**不代**人类 `[V]`。
- 未写 `current-note.md` / `public/**` / 产品码 / `.trae/rules/**` / 根 `AGENTS.md` / 用户 `DECISION_SHEET.md` / 其它支线文件；未跑 live、未起 dev、未启动 550k。
- 所有未执行项按 `未开始 / 未实测 / 未接线 / UNDECIDABLE / seam` 登记；**未把「设计」写成「已通过」**，**未把 `STATIC-COMPUTED` 写成 PASS**。
- 落款：W2-D2 · 开工 `2026-11-07T22:53:39Z`（`2026-11-08 06:53` CST）；结束 `2026-11-07T22:55:27Z`（`2026-11-08 06:55` CST）；**全程 wall ≈ 108s（≤5min）**。其中 D-09 数值复算 0.783s（纯进程内、非闭合证据）；其余为静态阅读 + 文档写入（非仪器化精确计时，不用于产品红/绿判据）。
