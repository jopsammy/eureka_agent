# G-HSG-W5 · r2 独立审查记录（W5 H-10/H-11）

> 审查会话 `task_id`：`ses_e737801bbffeZZOFa2S9StcNf9`
> 日期：2026-10-30
> 性质：GN-004 独立复审（r1 三项 P1 修复后）
> 范围：H-10 UI、H-11 通道 A/B、四锚/W5 记录、变更档、恒真项、错误态语义。

## 结论

**CAUTION-PASS（警示放行）；P0 = 0、P1 = 0、P2 = 6（观察项，不阻断）。**
**W5（H-10/H-11）机器闭环成立**；可进入 G-HSG-2 T3；**W5 不因此最终闭合，F37 不因此闭合**。

## 复核证据（独立复跑）

| 命令 | 结果 |
|---|---|
| `run_h10.py` | 56/56；node 27/27；red 27/27；exit 0 |
| `run_h11_a.py` | 67/67 + 2 declared-only（不计绿）；red 29/29；exit 0 |
| `run_h11_b.py` | 22/22；DOM 13/13；red 13/13；exit 0 |
| `merge_evidence.py` | 42/42 RED、42/42 GREEN；`instrument_ok=true`；`green_failures=[]` |
| 独立 Playwright 脚本 A/B | 16/16 + 9/9；错误态探针通过（—/不可判定、0 gem、无 pageerror、可恢复） |

## P1 清零

- P1-1 四锚/§14/W5_SUMMARY/checklist 同步：已修。
- P1-2 rules-6 变更档 `.trae/documents/20261030_模块13_宝石星座UI.md`：已建。
- P1-3 恒真项：已改为真实观测 + declared-only 不计绿（`counted_as_green=false`）。
- P2-2 错误态：`—/不可判定`，不显示 0/“全部展开”；B-10 PASS。

## 限定（不得代签）

- **C-HSG-16 live 未执行**：真实会话四边界/零上下文行动待人类活测；本地 harness ≠ 产品 live。
- C-HSG-10 产品面/观感未验收；C-HSG-6/12 未闭合；CH-HSG-1/2 未批。
- W5 机器闭环 ≠ W5 最终闭合 ≠ F37 闭合。

## 审查侧副作用

复跑由执行者 harness 自身重写证据（`h10/summary.json`、`h11/channel_*.json`、`red_first.json`、`verdict.json`、`ui/data/snapshot.json`、20 张截图）；判读数值不变。被审源码与受保护面零写入。
