# f27 R8 tasks（含叶闭合判据、第二落点、task_id 回填）

> 状态三值：已闭合 / 未闭合 / 当前不可判定。task_id 由拉起方从 task 工具结果逐字捕获。

## 组级（G）

| ID | 任务 | 闭合判据 | 第二落点 | task_id | 状态 |
|---|---|---|---|---|---|
| G1 | R8 变更档 + topology/tasks/checklist/ledger | 文件存在且内容完整 | `.trae/documents/20261026_模块0_R8速度子树汇报重激活.md` | —（组级） | 进行中 |
| G2 | GROUP_CONTRACT 冻结（run identity/有效性门/汇报三态/证据格式） | 文件存在且 4 叶引用 | 本目录 `GROUP_CONTRACT.md` | —（组级） | 已闭合 |
| G3 | 共享 CDP page-websocket harness + 器械自检 | `harness.py` 可 evaluate；`timeOrigin`/store 可读；自检证据落盘 | 本目录 `live/harness.py` + `live/selfcheck.json` | —（组级） | 进行中 |
| G4 | 四叶派发与 task_id 回填 | ledger 每行有真实 `ses_...` | 本目录 `ledger.md` | 待回填 | 进行中 |
| G5 | 组级集成 + 回归（R7 24/205、module12 96、typecheck/build） | 数字记录；无回退 | 本目录 `regression.md` | —（组级） | 未开始 |
| G6 | 组内 GN-004 独立审查 + closure matrix | 结论/残余写回；矩阵逐条三值 | `R8_CLOSURE_MATRIX.md` | 待回填 | 未开始 |

## E1 speed

| ID | 任务 | 闭合判据 | 第二落点 | task_id | 状态 |
|---|---|---|---|---|---|
| E1.1 | 定义并采集 T0–T6（同轮真实交互，3 轮） | 每轮 ≤5min；原始 JSON；p50/max 表 | `test_reports/f27/r8/speed/` | 待回填 | 未开始 |
| E1.2 | UI 卡顿（longtask/input delay）与 API 耗时分离 | 同轮时间戳可对齐；不可判定显式 | 同上 | 待回填 | 未开始 |
| E1.3 | 日志洪泛/2.16GB/IO/CPU 归因 | 行数/字节/增长速率/CPU 实测；若产品级副作用→修复+前后对照，否则明确为噪声 | 同上 + 变更档引用 | 待回填 | 未开始 |

## E2 subtree

| ID | 任务 | 闭合判据 | 第二落点 | task_id | 状态 |
|---|---|---|---|---|---|
| E2.1 | 真实构造 root→child→grandchild，terminate middle `subtree` | 树/映射/证据落盘；pre-fix 红（file:line/日志/状态快照） | `test_reports/f27/r8/e2/` | 待回填 | 未开始 |
| E2.2 | 主进程修复（冻结后代对/级联顺序/actor 保持） | 目标+全后代核 busy=false；affected 全集 | 变更档 + 测试 | 待回填 | 未开始 |
| E2.3 | 渲染层修复（record/affected→facts/块/图例） | UI 状态 cancelled + terminal facts 覆盖全部 | 测试 + live JSON | 待回填 | 未开始 |

## E3 report

| ID | 任务 | 闭合判据 | 第二落点 | task_id | 状态 |
|---|---|---|---|---|---|
| E3.1 | 真实有信息节点复现 `数据未接入` | 定位来源链断点（file:line + 运行时快照） | `test_reports/f27/r8/e3/` | 待回填 | 未开始 |
| E3.2 | 来源选择/解析修复（三态） | live 三态各 ≥1；契约/解析测试红先证+绿 | 变更档 + 测试 | 待回填 | 未开始 |
| E3.3 | 禁止编造/假成功 | 来源标注可见；读取失败显式 | 测试 + live | 待回填 | 未开始 |

## E4 reactivate

| ID | 任务 | 闭合判据 | 第二落点 | task_id | 状态 |
|---|---|---|---|---|---|
| E4.1 | `TerminalFact` run 维度 + 有效性门 | 单元测试：新 run 不受旧 fact 压制；未知时间 fail-closed | `test_reports/f27/r8/e4/` | 待回填 | 未开始 |
| E4.2 | live start 作废旧 fact / 合法 reopen | 同 child 块回 WRITING；registry running 经合法路径 | 测试 + live JSON | 待回填 | 未开始 |
| E4.3 | restored running 时间/证据门 | 旧 restored 帧不复活已终止 run（红先证） | 测试 + live JSON | 待回填 | 未开始 |
| E4.4 | 真 live：终止→反馈→再委派→运行/成功；图例/详情/主会话条同步 | 树图例 running、block writing/done、详情非旧终止 | live JSON | 待回填 | 未开始 |
