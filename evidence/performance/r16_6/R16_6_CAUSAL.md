# R16.6 · CAUSAL

> **状态：** §A（C2 哪条 notify 唤醒 root）与 §B（paint / post-MO）都 **未取得 paired 证据** ⇒ `UNDECIDABLE`。
> 只记录已成立的器械事实、micro pilot 观察与下一步判读规则；不把候选解释写成结论。

## §A C2：哪条 notify 唤醒 app root

| 项 | 状态 |
|---|---|
| C2 实现（H-2，default OFF） | 就绪：`readR166C2()` / `subscribePerNode()` / `notifyCoalesced()`；`__eureka_r16_6_c2` default OFF；逐行回滚登记 |
| C0 vs C2 7 对 pilot | **0 对**（`NOT_RUN`：代表树测量链未闭） |
| C0 vs C2 21 对 clean | **0 对** |
| 门 | `D_total ≥90ms`、`D_DOM_MO ≥45ms`、paint 不劣化 >15ms、不变量 |
| 结论 | **UNDECIDABLE** |

**必须区分**：C2 的"零差异"不能由「未跑」推出。当前没有任何 C0/C2 同栈 paired 数据。

## §B paint / post-MO 224.7ms

| 假设 | 判据 | 状态 |
|---|---|---|
| **H-A 真实 post-MO 阻塞** | 独立画面也迟约 200ms；`--synthetic-postmo 200` 使独立画面后移 ~200ms | **未测**（PAINT-IND 0 样本） |
| **H-B 观测模式差** | 独立画面及时、rAF/标记迟；C0/C4 同 observer 下 gap 收敛 | **未测** |
| 否则 | `UNDECIDABLE` | **当前 = UNDECIDABLE** |

micro pilot 的间接事实（仅供器械校核，不构成 H-A/H-B 判定）：
- C0-ON：`D_DOM_paint 408.7` vs `D_DOM_MO 181.1` ⇒ gap ≈ **227.6ms**（与 R16.5 C0 224.7ms 同量级）。
- 器械已备：`t_paint_ind`（CDP clip 截图 + 字节哈希变化，上界+`uncertainty_ms`）、`paint_ind.selfcheck`、`--synthetic-postmo`。
- 需要 B1d 的「独立画面 vs mark ≤15ms 或 ≤5%，≥90%」才能判 paint 可信。

## §C 50–65ms 残差

未取得代表树分解 ⇒ 无法归因。micro 2-node 的 `D_commit ~178ms` 与 `D_DOM_MO ~181–260ms` 只说明 2-node 下两者的量级，不足以外推 12-node。

## 附：本轮已排除/未排除（沿用 R16.5，不重开）

- 已排除（R16.5）：核慢、终态事件词汇（候选级）、SVG/Canvas 绘制为主因、树规模为主因、单一 DOM 写/重复翻转。
- 未闭合：U1（哪条 notify）、U2（post-MO 224.7）、U3（50–65ms 残差）、U4（代表树/observer/invalid）。
- 本轮新增未闭合：U5「既有代表树 root 上注入后，新 child 的集群节点在 UI 中的出现时延/可见性」——`c954` 在 15s 内 anchor=0，但 kernel child 已 busy；需查明是镜像登记、回合场景过滤还是 fullscreen 场景切换。

## 判定规则（续跑直接套用）

1. 先过 B1d paint 自检门；FAIL ⇒ paint 永久标 `UNDECIDABLE`，不得用于产品验收。
2. B1e 先跑 7 对：`D_total` 改善 ≥90ms 且 `D_DOM_MO` ≥45ms → root 唤醒是主因；只降 D_DOM 不降 D_total → D_DOM 不是产品瓶颈；都不降 → 不是 root 订阅。
3. 语义不变量失败 → `FAIL(semantic)`，性能数字不算。


## ?D U5?????? root ??? child ? UI ????H-U5=A ?????

**?? = ????? fixture root ? kernel ??**???????`ses_e6335def?` ?????? ? kernel ?? `ses_5pgi4v2fphzdhu5xzk5fl6o4`?DB ???? `GET :23341/session` ?? **2** ??? ? ????????? **2**?root + ?? child??? header ?? agents.db ? 13/10?

- ???????child ????parent=root????????45s ??? 2?reload ? 2?????????????? root ????
- ????????????probe ????? root kernel id ? child??? provisional cherry id??? agents.db `parent_session_id` ????? child?`child_id_source=agents_db_parent_row`??
- ???????**G1 ???????**?fixture ?????????? **G2 ???????**???????
- ?????????`test_reports/r16_6/U5_DIAGNOSIS.md`?`R16_6_GATE.json:u5_diagnosis/gate_package`?

> ?A/?B ?? `UNDECIDABLE`?U5 ?????C2 ? paint ??????? paired ???
