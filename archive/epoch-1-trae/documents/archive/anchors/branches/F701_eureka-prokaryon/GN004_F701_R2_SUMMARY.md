# GN-004 F701 全量重审 R2 摘要

- **审查器 task_id**：`ses_e3c697143ffe9Tt5cS9I0i0xtJ`
- **结论**：**阻断**（2 新 HARD；30 SOFT；不可提呈）。
- **R1 的 3 HARD**：已实质关闭（prereg/manifest 分离、唯一边表/MIS、M2 全程超越）。
- **完整重审**：修正后全量重审（不得只审修正点）。

## HARD（2）

### HARD-1 M1/M4 两臂共同端点未定义
- M1 定义用「durable 终态事实」（`spec.md:187`）；基线臂 = 冻结 opencode，interrupt 只置内存 idle、不写 durable 终态（`run-state.ts:163-171`、`runner.ts:171-202`）⇒ 基线 M1 **不可测**。
- 一旦 `当前不可判定`，按 `spec.md:213` 不得宣称超越；但 FC-21 要求 M1 必须超越 ⇒ **GN 永远无法合法通过**。
- M4 以「executor 分片」为注入对象（`spec.md:190`），基线臂没有 AEP/分片 ⇒ 注入对象不存在。
- **必须改**：在 `spec §5.1` 定义**两臂共同端点**（例：`interrupt → 外部可观测静止`：≥W ms 无新增 durable 事件 且 外部状态帧 idle/非 busy；处理臂**附加** durable 终态一次 + 无 post-terminal 事件，作为附加正确性断言）；M4 基线注入对象写死（基线 = kill 唯一 opencode executor 进程；处理 = kill N 分片之一；两臂比较受影响 session 比例/fail-closed/恢复）。
- 或人类显式改 `spec.md:213` 允许单臂 + 附加断言（价值裁决）。

### HARD-2 逐轮判定 owner 缺失且文本冲突
- `spec.md:88/170`、`tasks.md:216`、`checklist.md:141` 说 E_n 会判定；`topology.md:111/345`、`tasks.md:67` 说 ANALYSIS 只产草稿、判定权在 GN；`GN-METRIC` 只在全部 E/F 之后（`topology.md:132`）⇒ **逐轮「未达标→F_n」没有合法签字人**。
- **必须改**：指定逐轮判定 owner（推荐新增 `E{n}-VERDICT` 附属步骤，owner 独立于 A 与 ANALYSIS，产 `run_<n>/verdict.json` + manifest 回链 + 红绿并排）；或 F owner（异手）在归因前依 manifest 出 verdict；同步 spec/topology/tasks/checklist。

## SOFT（30，关键项）
- S-15 AEP 五不变量在 `spec.md:308` 漂移（缺「无 split-brain」）；以 FC-26/checklist/人类五项为准。
- S-16 J11「100 会话必须 in-process」与 AEP 多进程冲突；改为「禁 process-per-agent；多会话共享 executor；session 身份不绑定进程」。
- S-17 MIS-2 含 BASE 与 E3 装置冲突；MIS 定义统一（依赖独立集 vs 可并发集），宽度仍 5。
- S-18 manifest 时序门未入边表；S-19 BASE/PREREG 闭合含未来谓词（SP-02 不成立）。
- S-20 红先证与指标非 1:1（缺 OOM/扩缩）；S-21 `N_declared >= 1` 类型错误；S-22 scale_events 阈值 manifest 枚举不含；S-23 指纹时序措辞；S-24 G-M 标签；S-25 诚实映射退化；S-26 路径省略；S-27 AEP 多进程资源口径；S-28 fixed 模式入口；S-29 样本下限；S-30 tasks 变更区。
- 其余见 GN-004 报告原文。

## 待人类裁（2）
1. **M1/M4 共同端点**：A 两臂共同端点 + 附加断言（推荐）；B 允许单臂 + 附加断言（改 spec.md:213）；C 基线代理端点。
2. **逐轮判定 owner**：A 新增 `E{n}-VERDICT` 独立步骤（推荐）；B F owner（异手）出 verdict；C ANALYSIS 自判（与自审禁令冲突，不推荐）。

## 完整重审
修正 2 HARD + SOFT 后，全量重读五件 + note；重新验证：共同端点可机判、逐轮 verdict owner 四处一致、AEP 五不变量唯一、MIS/E3 一致、红先证 1:1、样本下限、SP-02 更正；无 HARD 才提呈。
