---
session_id: homura-fourth-call-stall
status: OPEN
created_at: 2026-08-20
symptom: Case 6 执行到第四次调用 Homura 时治理 agent 卡住，人类手动终止
---

# Homura 第四次调用卡住：运行时调试记录（已闭合归档）

> **归档注记（2026-09-04 根目录 md 归档）**：本文件自工程根目录移入。根因（anchor target 语义未设防，物理路径被双重编码为 `D__…json.json`）已按路线 B 修复（入口校验强制逻辑 checkpoint_ref）且 106 tests 全绿；「待人类以合法 checkpoint_ref 重跑 Case 6」已由 S3a Case 1-8 全部通过覆盖（见 20260821_模块3_S3aCase8通过_锚点对齐.md）。归档保真，原文如下。

## 1. 现象

Case 6 anchor submission 验证过程中，前 3 次 Homura 调用后，第 4 次调用治理 agent 卡住；人类手动终止。当前尚未判定卡点位于 dispatch、子会话终态观察、事件订阅、事务账本还是锚点效果验证。

## 2. 可证伪假设

- H1：重复触发或递归调度，submission/dispatch 幂等状态未收敛。
- H2：Homura 子会话已启动，但 prompt_async 后没有可观测终态，后台观察器持续等待。
- H3：前 3 次调用遗留 child session、pending submission 或 SSE 订阅，导致第 4 次资源/事件处理卡住。
- H4：锚点已写入或部分写入，但效果验证未返回，事务无法进入 execution_succeeded/execution_failed。

## 3. 调试约束

- Steps 1-4 只收集证据，不修改业务逻辑。
- 首次代码变更只能是运行时插桩。
- 调试服务器和本记录在用户确认前保留。

## 4. 运行证据

- `case6-anchor-test-20260820-01` 在 13:29:06 accepted/question，13:29:12 human_approved，13:29:12 dispatch_started，13:29:13 execution_started。
- 第一个事务的 `dispatch_started.payload.baseline.target` 已错误变为 `D:\\eureka_agent\\.anchors\\D__eureka_agent_.anchors_case6_anchor_test_20260820-01.json.json`。
- 13:29:23 又出现同一测试意图的第二个 submission `case6_anchor_test_20260820-01`，重新进入 `awaiting_human`，说明治理执行链未在首次执行期间收敛，触发了重复上交。
- 13:34:05 第一个事务最终进入 `execution_failed`，错误为：目标文件不存在：`D:\\eureka_agent\\.anchors\\D__eureka_agent_.anchors_case6_anchor_test_20260820-01.json.json`。
- `.anchors/` 中没有 `case6_anchor_test_20260820-01.json`，没有证据表明 Homura 成功写入了正确目标。

## 5. 假设判定

- H1：部分确认。存在重复上交，但当前证据不足以证明是账本 `dispatch_started` 幂等本身失效；更直接的触发因素是首次执行使用了错误目标。
- H2：部分确认。第一次 Homura 子会话在 13:29:13 启动，随后没有正常的成功终态；但最终失败原因是目标路径错误，不是单纯 SSE 无终态。
- H3：未确认。前 3 次历史调用未显示为本次失败的直接原因。
- H4：确认。效果验证读取了错误的双重路径，直到 13:34:05 才失败关闭，造成约 5 分钟表面卡住。

## 6. 根因定位（静态代码与运行时证据一致）

`modules/模块0_核适配层/u0_governance_consumer.py::_capture_execution_baseline()` 对所有 anchor submission 都执行：

`os.path.join(_STATE["anchors_dir"], _safe_ref(target) + ".json")`

但 Case 6 的 `target` 已经是绝对路径 `D:\\eureka_agent\\.anchors\\case6_anchor_test_20260820-01.json`。因此 `_safe_ref()` 把绝对路径替换成文件名，并再次拼接 `.json`，得到错误路径 `D__eureka_agent_.anchors_case6_anchor_test_20260820-01.json.json`。

## 7. 当前交接状态

- 状态：**修复已实施（路线 B），单测全绿，运行时已重启**；待人类以合法 checkpoint_ref 重跑 Case 6 验证后闭合。

## 8. 修复结论

- **根因**：anchor 上交的 target 语义未设防——模型填物理路径时被 `_safe_ref()+\".json\"` 二次编码成 `D__...json.json`。这导致 Homura 写错路径、效果验证读错路径、约 5 分钟表面卡住，并触发重复上交。
- **修复（路线 B）**：`madoka_orchestrator._validate_anchor_target` 入口校验强制 anchor target 为逻辑 checkpoint_ref，拒绝物理路径并返回可行动错误信息（指明应填 checkpoint_ref，统一写 `.anchors/<safe_ref>.json`）；同步收紧 `governance_submit.ts` 工具描述与 eureka 提示词。
- **验证**：test_madoka_orchestrator 21（含新增 6）+ 模块0 治理 34 + 模块3 S3a 51 = 106 passed；`madoka_orchestrator.py`/`OpenCodeKernelManager.ts` 诊断 0；桥接 8770 / 核 4096 / Cherry 5173+23334 已重启加载。
- **待办**：人类以合法 checkpoint_ref 重跑 Case 6（原失败事务保留为证据，不得复用）。变更文档 `.trae/documents/20260820_模块3_anchor上交目标校验.md` 已落盘。
