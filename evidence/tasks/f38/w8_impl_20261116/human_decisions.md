# f38 W8 · human_needed 决策包（2026-11-16 · group lead）

> 纪律：本文件只把 3 条 `human_needed`（A-CON-02 / RT-H2-10 / RT-U-19）整理为**选择题**（每条 2–4 选项 + 影响面 + 回退 + 建议）。
> **不自行裁决、不改 verdict**：三条本批一律**保持 `UNDECIDABLE`**，等待人类 / owner 选择后再由后续批次实施。
> 依据：`expandable.json`（human_needed=3）；题面 clause 来源见各条 `scenarios/*.yaml`；冻结口径来源 = `_contract.md` / `06_工程规格.md`。

| case | phase | 当前 verdict | 缺的 clause | 性质 |
|---|---|---|---|---|
| A-CON-02 | O-1 | UNDECIDABLE | `healthz.version=='1.0.0'` | spec/impl 漂移（scenario vs 冻结 06 §B.7） |
| RT-H2-10 | O-2 | UNDECIDABLE | `a6_real_injection or a6_status=='bench_not_verifiable'` + `a6_closure_evidence==0` | A6 机器判据口径未定 |
| RT-U-19 | O-2b | UNDECIDABLE | `(restore_success==1 or err_9xx==1)` | 错误码类别漂移（2xx `CUI-E-202` vs 9xx） |

---

## 决策包 1 · A-CON-02（healthz.version 口径）

**现状（已实测）**：`ref_idempotent=true`、`capability_single_use=true`（二次 `CUI-E-401 already_used`）；三个生产 healthz 面（`cui/api.py:681` / `cui/core/runtime.py:725` / `cui/ports.py:109`）**均无 `version` 字段**；冻结 `06 §B.7` 的 healthz 字段集 = `{state,last_seq,last_root,revert_enabled,reason}`（无 version）。场景 `a_contract.yaml` 反而要求 `healthz.version=='1.0.0'`。

| 选项 | 动作 | 影响面 | 回退 | 风险 |
|---|---|---|---|---|
| **A1** 对齐场景到冻结 06 §B.7 | 改 `scenarios/*.yaml` 去掉/替换 `healthz.version` clause（需 owner 改 judge 口径） | 仅测试契约；产品零改动；A-CON-02 可基于已实测两条转 PASS | 还原 YAML clause | 改的是"判据面"，须确认不是放水 |
| **A2** 产品补 `healthz.version` | 三个 healthz 面各加版本字段（`CUI_*_VERSION`）并返回 `1.0.0` | 产品面 + 三处契约投影；A-CON-02 可 PASS | 移除字段 | 与冻结 06 §B.7 字段集冲突 → 需同步改 06 |
| **A3** 维持 UNDECIDABLE | 不动 | 无 | — | 缺口长期挂着 |

**建议**：**A1（优先）**——冻结 06 是权威，场景应与之对齐；若人类认为 healthz 应暴露 version，则 **A2** 并同步 `06 §B.7`（属于冻结面变更，需显式授权）。

---

## 决策包 2 · RT-H2-10（A6 机器判据口径）

**现状（已实测）**：`assert_policy_isolated` violations=0、泄漏探针正控成立；产品 `a6` token=0；`cui_validation.py:117` 有隔离断言但**未接决策路径**。clause 允许两条通路：真注入 **或** 明确标 `a6_status=='bench_not_verifiable'`，并要求 `a6_closure_evidence==0`。

| 选项 | 动作 | 影响面 | 回退 | 风险 |
|---|---|---|---|---|
| **B1** 静态标 `bench_not_verifiable` | 在产品报告加 `a6_status='bench_not_verifiable'` + `a6_closure_evidence=0`（诚实声明"bench 不可验证 A6，不计闭合证据"） | 仅报告面；静态可产 fixture；RT-H2-10 可 PASS | 移除字段 | 需确认该声明口径本身被 owner 接受 |
| **B2** 真 A6 注入 | 构造真实决策路径注入并度量隔离 | 需 live/dev 或真实决策路径窗口 | — | 窗口成本高、跨批次 |
| **B3** 维持 UNDECIDABLE | 不动 | 无 | — | 缺口挂着 |

**建议**：**B1**——最省且诚实（明确不把 A6 当闭合证据），但"bench_not_verifiable"作为正式口径须先由 owner/人类确认（这正是本包要裁的点）；确认后由 impl 批落地静态标签。

---

## 决策包 3 · RT-U-19（restore 错误码 2xx vs 9xx）

**现状（已实测）**：restore 缺失 blob 时 `status=failed`、`err_code=CUI-E-202`、`false_recovery=0`、邻居文件不变；**产品侧正确拒绝假恢复**，但错误码属 **2xx 类**（`CUI-E-202`），场景 clause 要求 **9xx**（`restore_success==1 or err_9xx==1`）。口径漂移自 W2-D4 起登记，未重判。

| 选项 | 动作 | 影响面 | 回退 | 风险 |
|---|---|---|---|---|
| **C1** 场景接受 2xx | 改 clause 为 `(restore_success==1 or err_code in {CUI-E-202, ...9xx})` | 仅测试契约；产品零改动；RT-U-19 可基于"正确拒绝 + 邻居不变"转 PASS | 还原 clause | 需确认 202 就是该冲突的正确类别 |
| **C2** 产品改发 9xx | 该 restore-conflict 场景把 `CUI-E-202` 重分类为 9xx | 产品错误码语义 + 下游解析 | 回改错误码 | 影响其他消费 202 的路径；语义变更需慎重 |
| **C3** 维持 UNDECIDABLE | 不动 | 无 | — | 漂移长期挂着 |

**建议**：**C1**——产品行为（拒绝假恢复、邻居不变）是正确的，2xx 与 9xx 的差别是**类别约定**；若 202 确为该冲突的合法类别则对齐场景（C1），否则若 9xx 是硬约定则 C2。**不自行改判**，等人类选。

---

> **本批处置**：三条均**保持 UNDECIDABLE**，未改判定、未构造 fixture。选择后由后续 impl 批按所选方案实施并重判（届时仍需 RED/GREEN + 器械自检）。
