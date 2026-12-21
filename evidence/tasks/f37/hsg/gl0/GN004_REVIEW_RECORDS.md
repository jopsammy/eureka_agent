# f37 · GN-004 审查记录索引（第二落点）

> 目的：为四锚/C-HSG-1「架构经 GN-004」提供可检索的审查记录索引；原始审查输出在各会话 `task_id` 中，本文件为组级留痕入口。
> 不替代人类裁决；不宣称 F37 闭合。

| 审查 | task_id | 结论 | 范围 |
|---|---|---|---|
| G-HSG-0 r4 | `ses_e7612d663ffeQGgaHQlobyzP2b` | CAUTION-PASS（P0=0） | 四锚设计审查 |
| G-HSG-W1 r2 | `ses_e75cc75d8ffeSn6oazaLmQ1y1p` | W1 闭合（CAUTION-PASS；P0=0、P1=0） | H-00/H-01/H-04/H-05 |
| G-HSG-W2 r2 | `ses_e7530160dffev3yebArrVRqZDH` | W2 闭合（CAUTION-PASS；P0=0、P1=0） | P2 清障 + H-02/H-06 |
| G-HSG-1 终审 | `ses_e74b38780ffe7vIZzPWxgRaYbo` | W3 H-03 闭合（CAUTION-PASS；P0=0、P1=0） | H-03a/H-03b |
| G-HSG-W3-H07 r2 | `ses_e74b3789bffeMrlA55x32TAFsr` | H-07 闭合（CAUTION-PASS；P0=0、P1=0） | H-07a/H-07b |
| G-HSG-W4 r4 | `ses_e742919aaffevgDuAyKXPAdVYK` | W4 闭合（CAUTION-PASS；P0=0、P1=0） | H-08/H-09 |
| G-HSG-W5 r2 | `ses_e737801bbffeZZOFa2S9StcNf9` | W5 机器闭环（CAUTION-PASS；P0=0、P1=0） | H-10/H-11；详见 `G-HSG-W5_r2.md` |
| G-HSG-2 T3 | `ses_e734bc5eeffe0V0OkBTnhh4Dk1` | 首轮 BLOCKED（P0-1）；修复后待复审 | H-12/全证据 |
| G-HSG-2 T3 r2 | 待复审后回填 | 待定 | H-12/全证据 |

## 说明

- 各审查均独立读取原文、复跑/核对证据；详见各会话任务记录与 `gl0/W*_SUMMARY.md`。
- G-HSG-W5 r2 详细记录 = `test_reports/f37/hsg/gl0/G-HSG-W5_r2.md`。
- G-HSG-2 最终结论在本轮复审后追加；F37 最终闭合仍待人类签收/活测。
