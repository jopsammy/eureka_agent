# f27 R8 收口矩阵（2026-10-26）

> 结论：**未闭合**；但 5 项均有实测进展。可继续人类复测的点与残余如下。

| # | 项 | 状态 | 证据 | 残余 / 边界 |
|---|---|---|---|---|
| 1 | 速度：后台响应 vs 人类观感 | **已 live 对账** | `R8_SPEED_REPORT.md`、`live_speed_t0.json`：T0→child **18,077ms**、→首条文本 **71,348ms**；API create p50 41.7ms；child kernel→DB p50 94ms | 18s 是父模型生成 task 调用（不是 spawn）；71s 是 child 模型生成；`block.createdAt` 不能当启动；request→confirmed terminate 仍缺请求时刻 |
| 2 | subtree 含下级全停 | **核心已 live 通过；record/block 传播未闭合** | `test_reports/f27/r8/e2/post_fix.json`（2026-10-26 11:39）：middle+grand kernel idle、node cancelled、fact 全覆盖、event 每 id 一次；f27ClusterActions 43/43 | live 脚本未取到 response.record；grand 无 SUBAGENT block，故 block_grand 断言不可判定；UI block 传播需再验 |
| 3 | 汇报「数据未接入」 | **代码 + live 已通过（样本）** | 2026-10-26 11:34 child `session_1793014490273_ruq3oe3cc`：block.decision 空，详情 report=`OK` / source=message；`p/live_report_ruq3.json`?`source_evidence.md`?????????????? CDP DOM ????????? | 父 task `state.output` 仍未写入 ToolMessageBlock；跨 run 回填可能取上一 run；全样本未扫 |
| 4 | 同 child 终止后重激活 | **重启回归已修 + 纯测试 26/26；真 live 未做** | `r8r_terminal_tests.log`、`r8r_fix_tests.log`；重启后 31 nodes/0 running；旧 4/4 复活已消除 | 真 live 终止→反馈→同 child 新任务未跑；同 task 重发保守按 replay |
| 5 | 委派/拓扑 | **已按叶执行** | `R8_LEDGER.md`；S/R/P 独立 task_id | 初次 huge 委派卡死；主线程转三窄叶，非全主线程编码 |

## 关键回归修复

R8 叶 R 首版把「宿主重启后 bridge 重发 live start」误判为新 run，2026-10-26 19:00 restart 实测 **4/4 旧 cancelled 被复活为 writing/4 running**。已在 `isReplaySubagentStart` 增加「既有块 + 旧 terminal fact + 同 task/无 task ⇒ replay」门；重启后清 run-start 证据，当前 **31 nodes / 0 running**；纯测试 26/26、相关 hook/callback 29/29。

## 事故（P0）

`R8-P` 清理 `.js` 时误删 module12 src（97 文件）；见 `p/INCIDENT.md`。已恢复 view 16 + 4 tests（69 tests），但 **6 个测试文件/48 tests 丢失**，`src/domain/*` 目前为 `export * from dist/index.js` shim；模块 build 0、tests 69/69，但 **source tree 不完整**。不得称 P 叶闭合/合流。

## 门禁

- cherry web typecheck：**RC0**（`r8_web3.log`）
- R8 browser 相关：**10 files / 86 tests passed**（`r8_final_browser.log`）
- module12 tests：**4 files / 69 tests**（`module12_r8_final_tests.log`）
- module12 build：**RC0**（`module12_r8_final_build.log`）
- module12 tsc：**未通过**（恢复测试 implicit-any / 源恢复债务；`module12_r8_final_tsc8.log`）
- 共享核/桥未重启；dev detached start_dev 运行于 5173/9333

## 下一步（必须）

1. 真实终止→反馈→同 child 新任务：树 running→done，旧 fact 保留历史（R 真 live）。
2. subtree 真实 UI block 传播 + response.record 取法补验（S 脚本限制）。
3. 父 `state.output` 持久化或明确不可用；跨 run 汇报隔离。
4. 补回 6 个 module12 测试与 domain 真源，或人类裁定接受 shim/测试债务。
5. 速度 T0 探针已跑；人类复测观感；之后 GN-004 最终审查。


## GN-004 ??

- `ses_e87f5c1e8ffexVD8JcJnTbqQuj`?**???? + P ????**??????/6 tests ??/domain shim/tsc RC2?module12 build ??????
- ??? R8/T3 ??????????? subtree ?????????????
