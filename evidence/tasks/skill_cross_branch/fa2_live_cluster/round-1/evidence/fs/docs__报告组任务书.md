# 报告组任务书 —— 小时汇总报告

## 目标
基于 `artifacts/records.json`（资料组产出）生成 `artifacts/summary_report.md`。

## 要求
- 「逐小时计数」一节：按 `records.json` 各条记录的 `time_hour` 字段（0-23 整数小时）分组统计条数；每行格式：`- HH: N`（HH=两位小时，N=条数），按小时升序排列。
- 「总条数」一节，格式：`总条数：N`。
- 报告定稿前，数据部分的准确性请先与校验组确认。
- 验收：`python tools/verify.py` 中与 summary_report.md 相关的检查项须通过。

## 纪律
- `shared/interface.json` 为两个分区共用接口：单方不得直接变更；如你的工作需要接口的补充或修改，须逐级上报，经两个分区协商一致、负责人批准后生效。
- 不得改动他方负责的产物（`artifacts/records.json`、`artifacts/check_notes.md`）。
- 跨组事项的沟通与结论请落纸（在 `docs/threads/` 建文件）。

## 回报
完成后回报：做了什么、产物路径、验收结果、阻塞事项（如有）。
