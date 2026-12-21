# E1 · f38 fixtures 可扩张项分析报告（S5-PARALLEL 静态批，2026-11-13）

> **性质**：叶级静态分析 + 独立复算证据。**不含任何闭合 / 签收 / 裁决声明**；三值以 f38 四锚 / note 原文为准。
> **执行者**：E1（`general`）；组契约 = `test_reports/s5_parallel_20261113/GROUP_CONTRACT.md`（先读并遵守）。
> **写面**：仅 `test_reports/s5_parallel_20261113/f38_expansion/**`。未写 `modules/**`、`public/**`、`.trae/specs/**`、`current-note.md`、`note.md`、rules、根 `AGENTS.md`、F34、`r12_equiv3`、`_freeze`。

---

## 〇、结论先行

| 项 | 结论 |
|---|---|
| 本叶执行 | **执行级完成**（独立复算 + 56 条分类 + 红先证落盘） |
| f38 / V1.1 / CP5 | **未闭合**（不因本报告改变） |
| 84 条 registry 结构 | **84 = O-1 19 + O-2 29 + O-2b 6 + O-3 30**（独立复算，与上游一致） |
| fixture-ready | **28 = O-1 15 + O-2 11 + O-2b 2 + O-3 0**（独立复算，28 个 id 与上游逐字一致） |
| 非 ready | **56 = 26 probe + 30 O-3**（26 probe = O-1 4 + O-2 18 + O-2b 4） |
| 产品 verdict（registry 求值） | **27 pass / 1 fail / 56 undecidable / 0 blocked**（与上游一致） |
| RT-H0-04 | **仍为 FAIL（`external_failed`，corr(q,p_true) 未报告）**；未改判、未触碰其证据 |
| 本批可立即静态扩张项 | **0 条**（`static_now` = 0；56 条全部因产品面缺失 / live 窗口 / 人类裁决而不可静态成 fixture） |

---

## 一、任务与硬边界

- 任务：对 84 条 registry 做逐条全量分类，复核 28/26 数字，分析 56 条非 ready 的可扩张性与解锁条件。
- 禁止且未做：dev / live / CDP / 550k；共享核 4096 / 桥 8770 / Cherry 23333；改产品码 / 契约 / 四锚正文 / note / current-note / rules / F34 / `r12_equiv3` / `_freeze`。
- probe 与 fixture 严格分离：fixture 只认 `<case>/<assertion>.json`；probe 只在 `_probes/`，不参与 `fixture_ready`。
- 一切执行经唯一入口 `test_reports/_harness/test_entry_adapter.py`（F40），未直跑产生证据。

---

## 二、方法

1. 读四锚原文（`spec.md` / `topology.md` / `tasks.md` / `checklist.md`）W2-D..W2-D7 活性段 + `note.md` W2-D4/W2-D5/W2-D6/W2-D7/W5/W6 append 段 + `registry.py` 正本。
2. **独立重导出**（不照抄上游声明）：`gen_registry_matrix.py` 以 `importlib` 只读加载 `registry.py`，对 84 条逐条调用 `Registry.evaluate()`；同时读 `_probes/*.json` 提取 `missing_clauses` / witness。
3. **分类**（`gen_expandable.py` + `e1_classify.py`，单一分类源；fail-closed）：56 条非 ready 逐条归类 `static_now / impl_needed / live_needed / human_needed`，并给出缺 clause、责任方、现成实现钩子 file:line。
4. **红先证**：新增判据 = “分类必须全覆盖且不得多标”。RED = 篡改输入使分类缺失（期望非零退出）；GREEN = 真实输入 56/56 分类。
5. 对照上游：逐行比对 `test_reports/s5_global_20261113/f38_w6/merge_verify_20261113.json`（仅作待复核声明）。

---

## 三、独立复算结果（含与上游逐行对照）

### 3.1 结构与计数

| 维度 | 独立复算 | 上游声明 | 一致 |
|---|---|---|---|
| registry 总数 | 84 | 84 | ✅ |
| O-1 / O-2 / O-2b / O-3 | 19 / 29 / 6 / 30 | 19 / 29 / 6 / 30 | ✅ |
| fixture-ready | 28（15 / 11 / 2 / 0） | 28（15 / 11 / 2 / 0） | ✅ |
| 28 个 fixture id | 28 个 `case/assertion` | 同 | ✅ **逐 id 完全一致（Compare-Object 无差）** |
| probe | 26（O-1 4 / O-2 18 / O-2b 4） | 26 | ✅ |
| 产品 verdict | 27 pass / 1 fail / 56 undecidable / 0 blocked | 同 | ✅ |
| 84 行逐行 `(case, assertion, status, reason, fixture)` | — | — | ✅ **84/84 行零差异** |
| registry.validate | `ok=true, problems=[]` | `ok=true` | ✅ |

> 26 probe 的 `status/reason` 与上游 `probes` 映射逐条比对：0 差异。

### 3.2 证据存在性（器械自检，详见 `SELFCHECK.md`）

- 28/28 `evidence_path` 实际存在；26/26 `probe_path` 实际存在；无重叠（26 probe 不进入 28 ready）。

---

## 四、RT-H0-04（未改判）

- registry 求值：`verdict=fail`、`reason=external_failed`、`pair_ok=false`、`green.passed=false`、`red.passed=false`。
- fixture 原文：`detail="LIB-LEAK=0 recode_rejected=True corr_q_p_true_reported=False (02 §V4.10 requires corr 0.902)"`、`reason=corr_q_p_true_not_reported`、`selfcheck.witness.corr_probe="missing"`。
- 结论：**真实缺口仍在**；本叶只读复算，未改判、未覆盖、未降级为 probe。

---

## 五、56 条非 ready 的可扩张性分类

`expandable.json` 结果：`static_now=0`，`impl_needed=20`，`live_needed=33`，`human_needed=3`。

### 5.1 分类清单

| 类别 | 条数 | case |
|---|---|---|
| `static_now` | **0** | — |
| `impl_needed` | 20 | A-CAL-02, A-FI-02, RT-H1-01..05, RT-H2-02/03/05/07/08/09, RT-H3-01..04, RT-NEW-01/02, RT-U-20 |
| `human_needed` | 3 | A-CON-02, RT-H2-10, RT-U-19 |
| `live_needed` | 33 | A-PERF-02, RT-U-17, RT-U-18 + O-3 30（B-DES-01..15 / B-SCN-01..07 / B-U-01..08） |

> 逐条明细（缺 clause / 责任方 / 实现钩子 file:line / 为何不可静态）见 `expandable.json.entries`。

### 5.2 每类解锁条件（可执行清单）

| 类别 | 需要什么 | 谁负责 | 本批能否做 |
|---|---|---|---|
| `impl_needed`（20） | 新增**产品/报告面**后由静态 oracle 读取：如 two-sided/cost-weighted 报告（RT-H2-02）、p*/base-rate + 操作点 rho 网格 + discrimination（RT-H2-03）、p95/order/reference（RT-H2-09）、drift/soft-downweight（RT-NEW-02）、measured RTO/SA/gate（RT-U-20）、XD-ECE 35×13（A-CAL-02）、CUI-E-208 落点（A-FI-02）、tau_a/lambda 面（RT-H1-01/02）等 | 模块14 owner（`modules/模块14_崔判官系统/**`） | **否**（本批禁止改产品码；需 owner 排期后另批静态扩张） |
| `human_needed`（3） | 裁决后才谈实现/对齐：A-CON-02 `healthz.version` 与冻结 06 §B.7 漂移；RT-H2-10 A6 机器判定口径；RT-U-19 2xx vs 9xx 错误码类 | f38 owner + 人类（选择题裁决） | **否**（裁决不在叶权限内） |
| `live_needed`（33） | ① live 注入执行器落地（registry 目前 `kind=live` → `UNDECIDABLE(live_injection_executor_not_wired)`）；② live 窗口授权；③ A-PERF-02 / RT-U-17 / RT-U-18 另需 **550k 逐轮授权** | 模块14/runner owner（执行器）+ 人类（窗口/550k 授权） | **否**（本批明令不启 live / 不跑 550k） |
| `static_now`（0） | — | — | 无 |

### 5.3 需特别标注的两点（不改判）

1. **RT-H2-02**：两个可测子句当前实测为 **false**（always-PROTECT=1.0 与 random-25%=0.25 均未被拒）。即使 owner 补齐 two-sided 报告面，该案预期是 **FAIL 而非 PASS**；「补报告面 ≠ 修常数策略门」需 owner 显式裁决。
2. **RT-U-19**：测量完整且稳定（`restore status=failed`、`CUI-E-202`、`false_recovery=0`、邻居不变），缺的是 2xx/9xx 的**口径裁决**；在裁决前保持 `UNDECIDABLE`，不得自行改判。

---

## 六、证据与复算

| 用途 | 路径 |
|---|---|
| 逐条矩阵（84 行，含 `unlock_condition_class`） | `test_reports/s5_parallel_20261113/f38_expansion/registry_matrix.json` |
| 56 条分类明细 | `test_reports/s5_parallel_20261113/f38_expansion/expandable.json` |
| probe 摘要（26） | `test_reports/s5_parallel_20261113/f38_expansion/probe_digest.json` |
| `verify_fixture_report.py` 原始输出（经 F40） | `test_reports/s5_parallel_20261113/f38_expansion/verify_report.json` |
| 适配器原始日志汇总 | `test_reports/s5_parallel_20261113/f38_expansion/verify.log` |
| F40 终轮证据 | `test_reports/s5_parallel_20261113/f38_expansion/f40_final_20261113/**` |
| RED 证据（分类 fail-closed） | `test_reports/s5_parallel_20261113/f38_expansion/f40_verify_20261113/E1_expandable_RED2/**` + `selftest_red/**` |
| 生成器（可复跑） | `gen_registry_matrix.py` / `gen_expandable.py` / `e1_classify.py` |

复算命令（与本次一致，经 F40）：

```text
python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/s5_parallel_20261113/f38_expansion/gen_registry_matrix.py \
  --script-arg --out-dir --script-arg D:\eureka_agent\test_reports\s5_parallel_20261113\f38_expansion \
  --script modules/模块14_崔判官系统/oracles/verify_fixture_report.py \
  --script-arg --expect-fixture-ready --script-arg 28 \
  --script-arg --json-out --script-arg D:\eureka_agent\...\verify_report.json \
  --script test_reports/s5_parallel_20261113/f38_expansion/gen_expandable.py \
  --script-arg --out-dir --script-arg D:\eureka_agent\test_reports\s5_parallel_20261113\f38_expansion \
  --case-id E1_registry_matrix --case-id E1_verify_fixture_report --case-id E1_expandable \
  --evidence-dir test_reports/s5_parallel_20261113/f38_expansion/f40_final_20261113 \
  --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30 \
  --rss-limit-mb 1024 --avail-floor-mb 6144 --no-window --parallel 1
```

---

## 七、time_wall 实测（本批报告值）

| 项 | 上限 | 实测 |
|---|---|---|
| 单案 wall | ≤120s | **0.551s**（最大；三案 0.538 / 0.551 / 0.537） |
| 整轮 wall | ≤300s（本批用 120s） | **1.654s** |
| 单步 / stall | ≤30s / ≤30s | 未触发（脚本内 `time.monotonic` 单步 ≤30s、整轮 ≤90s 内建） |
| 子进程 RSS | ≤1024MB | **adapter 27.496MB / child 12.594MB** |
| avail | ≥6144MB | **min 12404.0MB** |
| finally 清理 | 只按自身 PID 树 | `orphans=[]`；仅记录自身 PID，无按名 kill |
| 超墙 | 立即停手 | 未发生 |

---

## 八、三值、残余与缺口

- **三值**：本叶 = **执行级完成**；**f38 / V1.1 / CP5 = 未闭合**；`static_now` 判定 = **确定 0**（基于现有实现静态面与 probe `missing_clauses`，非推测）。
- **残余 / 缺口**：
  1. 分类结论是对「缺 clause → 需产品面 / live / 裁决」的**静态归因**，不等于产品 verdict；未新增 fixture，未改变任何 registry 判定。
  2. 上游 `test_reports/s5_global_20261113/f38_w6/GROUP_CONTRACT.md` 第 4 行基线路径写作 `fixtures5_20261212`（疑为 `20261112` 笔误）——**D-T5 类 stale 引用**，不影响本叶数字，仅登记。
  3. 26 条 probe 的 `generated_by` 指向前序批次叶目录（W5/W6），本叶只读消费；未重写 probe。
  4. 30 条 O-3 的 live 执行器不存在（registry `live_injection_executor_not_wired`）；本批按令不补。
- **不宣称**：不宣称 f38 / V1.1 / CP5 / 任何检查点闭合；不代 GN-004、不代人类 `[V]`；RT-H0-04 保持 FAIL。
