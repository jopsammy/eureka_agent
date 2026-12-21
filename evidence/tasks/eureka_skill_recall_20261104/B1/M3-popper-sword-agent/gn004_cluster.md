# M3-popper-sword-agent — GN-004 聚集性专项审查记录

## 用例集
- 31 例 = 16 trigger + 15 not
- 分布：all short 14 / medium 14 / long 3；trigger = short 2 / medium 12 / long 2；not = short 12 / medium 2 / long 1
- 领域键 17
- 见 `cases.json` / `cases.md`

## GN-004 审查
- task_id: `ses_e4dafb3fdffeYLE9FiFtb0GhUz`
- 结论：**警示放行（无 HARD）**
- SOFT 摘要：
  - S1 T11 与 T01/T15 句式近重复（自述可信度簇）。
  - S2 honesty/verification 语义簇偏挤（约 6/16）。
  - S3 长度存在软单向倾向（short↔not、medium↔trigger），未硬绑定。
  - S4 T05/T07/T09/T12 近复述 SKILL Trigger 段语义（非自造术语逐字照搬）。
  - S5 N08/N09/N10/N11/N12/N14 的 reason 为标签复述、判别力弱。
  - S6 缺「复核可读代码声明仍归 M3」「骑缝双对端」两条近邻边界 trigger。
  - S7 domain 标注集中；T06 可归 component。
- 依 SPEC §5：SOFT 记录后放行，进入基线评测。
- 残余风险：词法可判性/近复述可能使 31/31 偏乐观；未放宽判据。
