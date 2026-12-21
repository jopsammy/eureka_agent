# M1-popper-sword — GN-004 聚集性专项审查记录

## 用例集
- 31 例 = 16 trigger + 15 not
- 分布：short 14 / medium 14 / long 3；trigger 桶 = short 4 / medium 10 / long 2；not 桶 = short 10 / medium 4 / long 1
- 领域键 25 个
- 见 `cases.json` / `cases.md`

## 第 1 轮 GN-004（改前）
- task_id: `ses_e4dc32cc3ffeuTJTSQ6uWJUIyM`
- 结论：**有 HARD**
  - H1 词法可判性过高（trigger 大量逐字复述 description 自造术语：先红后绿 / 过饱和覆盖审计 / 六步骨架 / 不变量窗口化 / 红归因 等）
  - H2 同模板换词（T01≈T04；T02≈T14/T16）
  - H3 长度与标签完全耦合（short 全 not、long 全 trigger、无 short trigger、无 long not）
- 处置：完整改写 trigger 为口语表达、去 jargon；拆分同模板场景；补 short trigger 与 long not；补「review / 验证正则 / 验证邮件」类强伪触发 not。

## 第 2 轮 GN-004（改后完整重审）
- task_id: `ses_e4dc13396ffe4JpfInBFWoUj3P`
- 结论：**警示放行（无 HARD）**，SOFT 8 项
  - 上轮 3 项 HARD 均已实质修正：无「仅差单 token」配对、无长度单向绑定、无 trigger/not 语义重叠
  - SOFT 摘要：S1 not 侧缺同词汇硬负例（词法残余）；S2 T01/T04 骨架仍偏同构；S3 T02 判别过浅；S4 T02 category/reason 口径冲突；S5 域标签不统一/长度含 ASCII；S6 fail-open 与「显式失败关闭」无专例；S7 M1↔M2/M3 分工边界零用例；S8 部分 reason 判别力不足
- 依 SPEC §5：SOFT 记录后放行，进入基线评测。
- 残余风险：S1/S6/S7 为覆盖有效性缺口（非结构缺陷），可能使 31/31 不能完全证明语义召回；已如实登记，未以放宽判据方式掩盖。
