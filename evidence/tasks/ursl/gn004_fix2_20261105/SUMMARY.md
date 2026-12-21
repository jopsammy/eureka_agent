# URSL GN-004 复审残余修补 · 证据摘要（2026-11-05）

> **性质**：回修执行证据；**不宣称 URSL 整体闭合**；不代 GN-004 / 人类签收。
> **承接**：`test_reports/ursl/gn004_fix_20261105/SUMMARY.md`、`.trae/documents/20261105_模块0_URSLGN004回修.md`。
> **变更档**：`.trae/documents/20261105_模块0_URSLGN004回修.md`「残余修补批」。
> **边界**：只修文本与台账；未改产品代码、`public/`、cherry、`current-note.md`、S5 四锚；未 git / 起 dev / 碰共享核桥。

## 一、逐项结果

| 项 | 处置 | 状态 | 证据 |
|---|---|---|---|
| **P1-1 台账计数 stale** | `tasks.md §十九 P2C-5`、`spec.md §十五`、`checklist.md §二十`、`note.md` P2c 段：`10 passed / RED 4 failed` → `12 passed / RED 6 failed`；原值标注「P1-4 前历史快照」 | **完成** | 四处行（见 §二）；证据源 `p2c_ui_20261105/green_after_move.txt` / `red_first.json` / `self_check.json` |
| **P2-A note 缺回修批记录** | `note.md` 末尾追加「GN-004 回修批记录（append-only，2026-11-05）」，含 rules-5 §3.1 五字段（做到哪了 / 为什么 / 未闭合项 / 接续入口 / 四锚读取） | **完成** | `note.md` L765 起 |
| **P2-B 人类裁决留痕** | `.trae/documents/20261105_模块0_S5收尾待裁事项.md §七` 补 P3.2 runtime.py = A 追认并留痕 / P2c cherry 测试 = A 移出；保留 f37 UI 授权行 | **完成** | 决策文档 L347–L349 |
| **P2-C FC27-B 条件值 caveat** | `test_reports/ursl/p3_2_dr_20261105/SUMMARY.md` RTO/SA 段补「F38 summary 对 FC27-B 标注 `[条件值] a/b are fixture-conditional, not the 9.91 engineering sample`；本处不把条件值写成无条件工程样本 PASS」 | **完成** | 该 SUMMARY L22 |
| **P1-2 权威层漂移（不改 public）** | `checklist.md` / `note.md` 追加残余登记：public schema `sa` description 仍写「当前执行器取 0.0/1.0」，行为已按 null/未实测，描述需 s0601 PATCH；本批未改 public | **完成** | `checklist.md` L674；`note.md` L781 / L798 |
| **更新回修档结果段** | 追加「残余修补批（append-only，2026-11-05）」表 | **完成** | `.trae/documents/20261105_模块0_URSLGN004回修.md` |

**本叶无 `BLOCKED` 项。** P2c live MDLT 仍 `BLOCKED(no_bridge_route)`，不在本批范围；未报假绿。

## 二、关键命令与输出

### 2.1 计数 grep（更正后）

```text
tasks.md L505: | P2C-5 | ... | 12 passed；RED 6 failed（P1-4 补齐真实菜单用例后当前计数；原 10/4 = P1-4 前历史快照）；自检 PASS | 已完成（执行态） |
spec.md  L922: - **证据**：...（browser 12 passed；红先证 RED 6 failed / GREEN 12 passed；自检 PASS；P1-4 补齐真实菜单用例后当前计数，原 10/4 = P1-4 前历史快照）。
checklist.md L588: | browser 通道 A | 12 passed（green.txt / green_after_move.txt）；红先证 RED 6 failed / GREEN 12 passed（red_first.json）；自检 PASS（self_check.json）；...原 10/4 = P1-4 前历史快照 | 已完成（执行态） |
note.md  L695: - 证据：...（browser 12 passed；红先证 RED 6 failed / GREEN 12 passed；自检 PASS；...原 10/4 = P1-4 前历史快照）。
```

> 残余的 `10 passed` / `RED 4 failed` 字样仅出现在「原值历史快照」引用与本批记录中，属有意保留的溯源，不是未更正的 stale 台账。

### 2.2 note 回修批段 / 决策文档行 / caveat

```text
note.md L765: ## GN-004 回修批记录（append-only，2026-11-05）
决策文档 L348: | **P3.2 runtime.py 写面** | **已裁 = A 追认并留痕**（2026-11-05） | 本文 §一；... |
决策文档 L349: | **P2c cherry 测试落点** | **已裁 = A 移出 cherry**（2026-11-05） | 本文 §二；... |
p3_2 SUMMARY L22: ...F38 summary 对 FC27-B 标注 `[条件值] a/b are fixture-conditional, not the 9.91 engineering sample`；本处不把条件值写成无条件工程样本 PASS。
```

### 2.3 public 未改证明

```text
recovery_receipt.schema.json MD5=22faed42f2f6609554fdd5c8570508a3
expected(self_check 20261105)=22faed42f2f6609554fdd5c8570508a3
PUBLIC_UNCHANGED=true
SA_DESC_STILL_OLD=true (未改 public)
```

> `sa` description 仍为旧文「当前执行器取 0.0/1.0」，恰好证明本批**未编辑 public**；该漂移已登记为残余，待 s0601 PATCH。

## 三、写边界与越界声明

- **允许面内写入**：
  - `.trae/specs/ursl-undo-semantics/{tasks.md,spec.md,checklist.md,note.md}`
  - `.trae/documents/20261105_模块0_URSLGN004回修.md`
  - `.trae/documents/20261105_模块0_S5收尾待裁事项.md`
  - `test_reports/ursl/p3_2_dr_20261105/SUMMARY.md`
  - `test_reports/ursl/gn004_fix2_20261105/**`
- **未写**：`public/**`、产品代码、cherry、`current-note.md`、S5 四锚。
- **未做**：git、起 dev、碰共享核/桥。
- **越界写入**：无。

## 四、未完成 / 残余（不属本叶可闭合）

1. URSL 整体 / P3.2 / FC27 仍 **未闭合**；需主线程 GN-004 + G2 + FC27 实测。
2. P2c live MDLT 仍 `BLOCKED(no_bridge_route)`。
3. `public/schema/undo/recovery_receipt.schema.json` 的 `sa` description 需 s0601 PATCH 对齐 null/未实测行为。

## 五、下一步建议

1. 主线程查本 SUMMARY 与本目录 `checks.txt`，再拉 GN-004 复审。
2. 放行后处理 URSL 桥端点与 live MDLT；public schema 描述走 s0601 PATCH。
3. `current-note.md` 由主线程 G2 closeout 更新（本叶只读）。
