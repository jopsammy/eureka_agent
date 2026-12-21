# f39 W0 · 契约草案 + 核/投影设计（索引）

> **状态**：**W0 交付物已落盘；GN-004 W0 审查 = 警示放行（P0=0/P1=6/P2=12）；v15 回修已落纸；未实现、未闭合；V1/V2 可提交但不可冻结/开工；W1 未开始。** W0 设计叶 actual id = `ses_e5047a37cffeAEhVxIOunklRFw`。
> **边界**：本目录只承载设计/草案/验证输入；不写 `public/`、`cherry-studio-v1.9/`、`opencode/`、`current-note.md`、S5。

---

## 文件清单

| 文件 | 内容 |
|---|---|
| `README.md` | 本索引 / 交付清单 / 剩余门。 |
| `CONTRACT_DRAFT.md` | 契约草案总览：版本建议、字段关系、affected/affectedRuns、minItems、kernel-only、node 退役、root 2.0.0、state 1.2.0、tree 1.0.0、diff 摘要、s0601 清单。 |
| `CHANGELOG.draft.md` | 四个契约的 CHANGELOG 草案（版本/内容/原因/影响/回退）+ 必须登记项。 |
| `subagent_cluster_actions.draft.schema.json` | cluster_actions 2.0.0-draft（JSON Schema draft-07）。 |
| `root_terminal_record.draft.schema.json` | root_terminal_record 2.0.0-draft。 |
| `subagent_state.draft.schema.json` | subagent_state 1.2.0-draft（run incarnation + nodeActivity 只读投影）。 |
| `subagent_tree.draft.schema.json` | subagent_tree 1.0.0（结构零改动）。 |
| `W0-K1_kernel_design.md` | `K_target`、`cancelBackgroundJobs` parent-tree 闭包 + resolver、`/children` 兜底、传输链、runId 冻结。 |
| `W0-C3_projection_design.md` | `subtreeActivity`（cherry/核 id 空间 + blocked merge + BFS deadline）、`deriveNodeActivity`、`data-node-activity`、usageInstances、terminalFacts run-aware、record store、P2-10 无 record 路径。 |
| `CONSUMER_PROJECTION_MATRIX.md` | 消费方 TS / ajv / zod 投影测试矩阵（P2-8；W0 只给清单）。 |

## 证据（`test_reports/f39/w0/`）

| 文件 | 内容 |
|---|---|
| `validate_schemas.py` / `.json` / `.log` | meta + fixture 正反 + 4 个红先证变异（34 checks）。 |
| `root2/reverify_root2_draft.py` / `contract_reverify.json` / `.log` | root 2.0.0-draft **38/38**。 |
| `root2/check_oneof.py` / `oneof.json` / `.log` | `ClusterTerminateResult.record` oneOf 判别（root/child/omitted/empty，4/4）。 |
| `check_invariants.py` / `invariants.json` / `.log` | 状态机/转移/派生投影/tree 结构不漂移（4/4）。 |
| `check_activity_oracle.py` / `activity_oracle.json` / `.log` | activity 设计 oracle：blocked-only / cherry↔核 id 空间 / unknown / grace / K=∅ 无 record（11/11，含红先证）。 |
| `check_abort_truthiness.py` / `abort_truthiness.json` / `.log` | P1-5 truthiness oracle：旧 `if(await)` 对 accepted=false 为真（RED），`.accepted` 正确拒绝（GREEN）。 |
| `check_semantic_invariants.py` / `semantic_invariants.json` / `.log` | 运行期语义不变量：targetRunId 成员、target cause≠cascade、affected 投影、cascade 覆盖、root 例外（20/20，含单规则红先证）。 |
| `diff_vs_public.py` / `diff_vs_public.json` / `.md` | 草案 vs public 现状逐路径 diff（区分 doc-only / semantic）。 |
| `fixtures/**` | cluster/root/state/tree 合法与非法 fixture。 |
| `red_first/GREEN.log` / `RED_expected.log` | 红先证两跑记录。 |
| `SUMMARY.md` | W0 逐项完成/未完成/阻塞 + 命令 + 剩余门。 |

## W0 命令

```powershell
python test_reports/f39/w0/validate_schemas.py
python test_reports/f39/w0/root2/reverify_root2_draft.py
python test_reports/f39/w0/root2/check_oneof.py
python test_reports/f39/w0/check_invariants.py
python test_reports/f39/w0/check_activity_oracle.py
python test_reports/f39/w0/check_abort_truthiness.py
python test_reports/f39/w0/check_semantic_invariants.py
python test_reports/f39/w0/diff_vs_public.py
```

## 剩余门（W0 不代签）

- **V1 契约冻结**：cluster/root 条件式版本 + state/tree；s0601 + Geass + 人类批准。
- **V2 核授权**：`opencode/**` abort K + `cancelBackgroundJobs` parent-tree 递归 + SDK generate。
- **V3 guard 落地**：f34 owner ack + JOINT-F34 + T3-5/C-f34-3 四覆盖重算 + root guard/human 统一。
- **V5 UI 冻结面变更**：f27 F3/V10.3 + run/turn + nodeActivity + usage 实例 + 无 occurrence。
- 另：AUTH-CH/AUTH-UI/AUTH-TEST 区段令牌；§4.2.1 主线程补列；f27/f34 四锚 ERRATA；f14/F19 owner ack；G2 主线程 closeout。
- **口径**：V1/V2 可提交评审，但**暂不能冻结/开工**；W1 **不可开始**。

## 红线

- 草案**不是**已落位契约；不得据草案改 `public/`。
- 不得把 T1/W0 写成“通过”；W0 只交证据。
- 未获 V1/V2/V3/V5 前，不得进入 W1/W2/W3/W4/W5/W6/W7。
