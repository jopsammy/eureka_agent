# TX4-EXEC · W16 实际终止执行（execution slice 1）证据摘要

> 叶式交付（未自闭合）。变更档：`.trae/documents/20261116_模块i_TX4_actual_termination.md`。
> 组级契约：`20261116_模块0_F701a_W8组级接口与写面清单.md` §17.2。
> 全程 F40 唯一入口；无 dev、无共享核/桥重启、无 public/cherry/模块12/.eureka/current-note 写入。

## 红先证

| 阶段 | run_id | 结果 | 说明 |
|---|---|---|---|
| RED（执行器缺失） | `20261116T155609Z_10028` | FAIL 0/11 | executor module_missing；claim 缺失；expected 400；越权 202；daemon 停在 accepted |
| RED（shard 消融） | `20261116T160621Z_14272` | 2 failed | `_validate_interrupt_overrides` 还原旧行为 → interrupted/200 反事实 |
| GREEN | `20261116T160744Z_9984` | PASS 11/11 | 器械自检 8/8 true；wall 1.052s |

## 回归

| 套件 | run_id | 结果 |
|---|---|---|
| module i 全量（最终） | `20261116T160857Z_20440` | PASS 354 passed（55.19s） |
| TX4 聚焦 | `20261116T160809Z_32804` | PASS |
| adapter 终止 RED/GREEN | `20261116T160418Z_27392` | PASS（RED 30/30 + GREEN 33/33） |
| U0 核心 | `20261116T160426Z_18252` | PASS 77 + 14 subtests |
| shard interrupt 定向 | `20261116T160506Z_26932` | PASS |

## 覆盖

- node/subtree/set 实际 interrupt + terminal 验证；children_first depth 降序；set/independent 排序。
- idle/noop → missing（fail-closed，不得 confirmed）。
- 子失败 → 父不得 completed；父 terminal `failed` + `TX_CASCADE_CHILD_FAILED`；txn `failed(cascade_child_failed)`。
- 迟到子（父 interrupt 前纳入 / 父 terminal 后 late_targets 不重写 / report_only 仅报告）。
- expected_fencing_token → TX_FENCED；expected_state_seq → TX_CONFLICT_SCOPE(state_seq)；adapter 透传。
- actor_scope：user/system 全树；governance/subagent 自身子树；越权 TX_PERMISSION_DENIED（不部分执行）。

## 未接线 / 不可判定

- requester 缺失按 legacy 全树（待 owner）。
- expected_state_seq 依 meta 新鲜度（best-effort refresh）。
- 真实核/shard interrupt 语义、idle/noop 是否应视为已停 → owner + 通道 B。
- 迟到子/父 terminal 竞态窗口、跨进程 tree_version、N1 发现预算。
- 无 live / 无通道 B；`orphans=[]`。

## R2（复核 BLOCK 整改）

| 项 | 状态 | 红 run_id | 绿 run_id |
|---|---|---|---|
| HARD-1 completed 伪造 | 关闭 | `20261116T162328Z_13000` | `20261116T162533Z_14700` |
| HARD-2 failed⇔error_code(目录) | 关闭（interrupt 路径） | 同上 | 同上 |
| HARD-3 claim 后悬挂 | 关闭 | `20261116T162319Z_8056`（11/16） | `20261116T162524Z_34628`（16/16） |
| SOFT-1 requester 必填 | 关闭 | 同上 | 同上 |
| SOFT-2 children_first 无树 | 关闭 | 同上 | 同上 |
| SOFT-3 无执行池悬挂 | 关闭 | 同上 | 同上 |
| INFO-1 residual 文案 | 关闭 | — | module i 全量 `20261116T162802Z_27372` 355 passed |

加固后终态复跑：TX4 `20261116T162755Z_7748` 16/16；exec 契约 `20261116T162755Z_29092` PASS；
adapter `20261116T162803Z_34900`（30/33）；U0 `20261116T162803Z_14060`（77+14）。

残余：严格 error_code 目录仅 interrupt 路径（内部 model_* 命名空间未迁移，owner/s0601）；无 IPC 鉴权（仅收窄）；
恢复假设 control DB 单所有者（多实例共用需 per-instance DB/owner lease）；测试装置例外不得用于产品路径。

## R3-1（回放真实状态）

| 阶段 | run_id | 结果 |
|---|---|---|
| RED（消融旧回放，router） | `20261116T163829Z_27156` | FAIL（terminal_pending 回放 state=accepted） |
| RED（消融旧回放，adapter） | `20261116T163829Z_24340` | FAIL（RED 31/31，GREEN 33/34） |
| GREEN（router/TX4） | `20261116T163853Z_29248` | PASS 17/17 |
| GREEN（adapter） | `20261116T163854Z_21952` | PASS（31/31 + 34/34） |
| module i 全量 | `20261116T163900Z_23488` | PASS 355 passed（55.83s） |
| U0 核心 | `20261116T163901Z_24632` | PASS 77 + 14 subtests |

修复：router 回放 `state=view.state` + additive `cause`；adapter 回放按真实 state 分派
（accepted/terminal_pending→TX_IDEMPOTENT_REPLAY；failed/aborted→TX_UNAVAILABLE+cause；
confirmed→TX_CONFLICT_TERMINAL_CONFIRMED；缺失→TX_UNAVAILABLE）。
消融后字节快照还原校验通过（router `367bad5f…`；adapter 还原时 `03298964…`）；随后仅补 docstring。
