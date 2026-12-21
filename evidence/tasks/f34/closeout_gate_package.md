# f34 · 收口闸门包（closeout_gate_package）

> **性质**：闸门包（证据 + 选项 + 待决问题），**不自宣闭合**。
> **日期**：2026-11-03。**支线**：`f34-subagent-hang-guard`。
> **触发**：GN-004 首轮 `ses_e5e4eeed4ffeaj2Xievgwqkya6` = **阻断（BLOCKED）**，且 `C-f34-3 / C-f34-4` 未达成、`T3-5` 待人类裁决。
> **边界**：只读汇总；未起 dev、未连 CDP、未启停共享核 4096 / 桥 8770、未碰 cherry / public、未 git 写。

---

## 一、闸门事实（一句话）

**f34 的 W1 同窗技术面可呈签「T2 + T3-1/T3-2/T3-4」子集；f34 支线总闭合不成立**——C-f34-3（根策略真实样本 + case 0）/ C-f34-4（case 0 复刻）未达成，T3-5（N6/N7/N13）待裁，C-f34-2 附 G-5 契约未闭合项。

---

## 二、证据（可复算）

| 项 | 三值 | 证据 |
|---|---|---|
| T2 | 已闭合（附披露） | `test_reports/f34/w1_live/fix_r3_live/SUMMARY.md §4` + `T2/result.json` |
| T3-1 | 已闭合（同一样本） | `test_reports/f34/w1/t3_record_20261103/T3R/result.json.criteria.T3_1_layered_strict` |
| T3-2 | 已闭合（同一样本） | 同上 `criteria.T3_2_parent_notification` |
| T3-4 | 已闭合（同一样本） | `test_reports/f34/w1/t3_record_20261103/terminalAttribution_records.json` |
| T3-0 / T3-3 / T3-6 | 已闭合 | 同上 criteria（T3-3 由 T6/T3-2 承载，无独立键） |
| T3-5 | 当前不可判定 | 两后代 failed/terminated；artifact 无 `terminal_events`；N6/N7/N13 待裁 |
| T1 / T8 | 当前不可判定（W1 同窗） | 历史 2026-10-21/22 旧代码证据；未在 `fix_r1~r4` 后重跑 |
| C-f34-1 | 已闭合 | spec §九（GN-004 十三审 + 人类 2026-10-20 批准） |
| C-f34-2 | 已闭合（附 G-5） | `DEFAULT_WINDOW_MS=900_000` + `hangWindow`/N7；`subagent_limits` 无 `graceMs/confirmMs` |
| C-f34-3 | **未达成** | 根策略真实样本缺失（fake 不代）+ case 0 无证据 |
| C-f34-4 | **未达成** | 全证据树无 case 0（start_dev/bash 管道持有）复刻；`f34d/REPORT.md:154` 明示未执行 |
| C-f34-5 | 已闭合（四锚 append） | `checklist.md §十九` / `note.md` 新段 / `topology.md §十一` / `spec.md` 证据指针 |
| CP-f34-2 / CP-f34-final | **未闭合** | 同 C-f34-3 |
| root-auto | 当前不可判定（fake 不代） | 人类批#2 裁决 #5 |

**总包**：`test_reports/f34/closeout_package.md`；**GN-004 回执**：`test_reports/f34/gn004_closeout_result.md`。

---

## 三、待决问题（选择题）

### Q1. W1 同窗签收范围

- **A（推荐）**：签收 **T2 + T3-1/T3-2/T3-4** 子集；T1/T8 单列历史 B2，T3-5 留待裁，C-f34-3/4/5 与 CP-f34-2/final 留 S5 残余。
- **B**：先补 T1/T8 当前代码复跑 + T3-5 裁定 + case 0 复刻，再整体签收 W1。
- **C**：暂停签收，等支线总闭合。

### Q2. 支线总闭合路线

- **A（推荐）**：保持 `f34 = 未闭合`，进入 S5 残余清单；后续窗口补 **case 0 复刻** + **root-auto 真实样本**。
- **B**：把 C-f34-3/C-f34-4 降级为「非阻断」（需人类显式裁；不建议——会弱化双通道判据）。
- **C**：将 case 0 复刻并入 f36/f27 的可用性支线，f34 只保留仲裁语义。

### Q3. T3-5（N6/N7/N13）

- **1a**：T3 统一 guard 驱动 + subtree（与 T3-1/T3-2 自洽；`t3_record` 已证明可行）。
- **1b**：保留 UI node 驱动，后代改判「核执行终止」（不要求 renderer `terminal_events` 覆盖）。
- **2**：node 终止后为核已 abort 的后代补终态投影（转 f27/cherry，另立变更档）。
- **3**：E-1 非递归 abort 透传（核 V2 授权）。

### Q4. C-f34-2 的 I5 契约项（G-5）

- **A**：走 s0601 补 `subagent_limits`（`graceMs/confirmMs`）。
- **B**：记可接受偏差（现为 guard CLI 参数），不阻断。

---

## 四、不宣称事项

- ❌ 不宣称 f34 已闭合 / C-f34-3 / C-f34-4 / CP-f34-2 / CP-f34-final 已闭合。
- ❌ 不宣称 T1/T8 属于 W1 同窗。
- ❌ 不宣称 T3-5 已闭合。
- ❌ 不宣称 root-auto 真实路径成立（fake 不代）。

---

## 五、接续入口

1. 人类按 §三 Q1~Q4 裁决。
2. 若选 Q1-A：出签收单（仅 T2 + T3-1/T3-2/T3-4），残余登记进 `current-note` 七字段④。
3. 若推进支线总闭合：按 `closeout_package §四` G-1/G-2 补证（case 0 复刻 + root-auto 真实样本），再送 GN-004。
