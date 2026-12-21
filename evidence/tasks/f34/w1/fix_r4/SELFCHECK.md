# f34 fix_r4 · 器械自检（SELFCHECK）

- 日期：2026-11-03
- 范围：离线判定（旧 artifact 复算 + 构造样本 + 单测）；**无新 live 观测**。
- 依据：`AGENTS.md §4.13` 器械自检纪律 / 红先证全案强制纪律。

## 1. 观测动作是否发生（反 artifact 侧）

`red_first.py` 在产出红绿结论前先做自检；任一项失败 ⇒ `SELF-CHECK FAILED` 且非零退出（不产出结论）。

| 检查 | 期望 | 实测（`red_first.json.selfcheck`） |
|---|---|---|
| artifact 可加载 | true | **true** |
| case | `t3` | **t3** |
| status | `observed` | **observed** |
| target id = `ses_e61ea0e5…` | true | **true** |
| 目标深度 | 2 | **2** |
| 兄弟 `ses_e61e9b8c6…` 已终止 | true | **true** |
| 兄弟与 target 同父 | true（`parentSessionId` 相同） | **true**（`ses_e61ea1842…`） |
| 终止事件总数 | 2 | **2** |

> 结论：观测对象确实存在且形态匹配（target depth2 + 同父兄弟各 1 条终止），本轮的「不成立」不是锚点未命中导致的器械假红。

## 2. 判据区分力（红先证两跑制）

| 判据 | RED（反事实，期望 `AssertionError`） | GREEN（正向） |
|---|---|---|
| T3-1 新口径 vs 旧 artifact | **raised**（`subtree_terminated_layers=1 < required_min=2`） | 旧 artifact 如实不成立 ✔ / 构造样本成立 ✔ |
| 旧口径同 artifact | — | tree-wide=2 `ok=true`（证明反事实前提成立，不是本来就红） |
| T3-2 新口径 | **raised**（delivered=2/2 + delta=0/0 + calls=0） | `ok=true`，`skipped` 仅记录 |
| T3-4 | **raised**（guard/failed/arbitrated + mismatch=false） | `ok=true` |

两跑同时成立 ⇒ 判据非恒真、非恒假。

## 3. 单测（pytest）

| 文件 | 结果 | 日志 |
|---|---|---|
| `test_f34_eureka_guard.py` | **31 passed** | `pytest_test_f34_eureka_guard.log` |
| `test_f34_hang_guard_logic.py` | **29 passed** | `pytest_test_f34_hang_guard_logic.log` |
| `test_f34_hang_guard_integration.py` | **8 passed** | `pytest_test_f34_hang_guard_integration.log` |
| `test_f34_session_mapping.py` | **20 passed** | `pytest_test_f34_session_mapping.log` |
| 合计（一次跑） | **88 passed** | `pytest_all_f34.log` |

新增/更新用例均走 `red_green()` 两跑制（RED 反事实写入 `test_reports/f34/f34e/main_action/red_green.jsonl`，GREEN 通过）。

## 4. 资源与写面

| 项 | 结果 |
|---|---|
| 起 dev / 连 CDP | **否** |
| 触碰共享核 4096 / 桥 8770 | **否**（未发起任何连接） |
| 单次命令墙钟 | pytest 全量 **59.07s**（<5min）；red/green 脚本 <1s |
| 无窗旗标 | 本轮不 spawn 子进程 |
| 写面 | `modules/模块0_核适配层/**`（判据模块 + 测试）、`test_reports/f34/**`、`.trae/specs/f34-subagent-hang-guard/**`（append）、`.trae/documents/**` |
| git 写 | **否** |
| 产品 runtime 行为改动 | **无**（`f34_eureka_guard.py` 未改；只新增判定模块 + 夹具） |

## 5. 三值声明（本轮）

| 项 | 三值 | 依据 |
|---|---|---|
| T3-1 判据实现 + 夹具（离线） | **已闭合** | 红先证 + GREEN + 88 passed |
| T3-1 对 `fix_r3_live` artifact | **未闭合** | 目标子树仅 1 层终止 < depth2（如实；不改阈值） |
| T3-2 新口径（离线） | **已闭合** | 旧 artifact 2/2 delivered + 零 delta + 零 parent message |
| T3-4（离线） | **已闭合（不回退）** | `guard/failed/arbitrated` + `mismatch=false` |
| T3-5 | 按 N6/N7 既有口径，未改变 | — |
| 产品 live 结论（新样本） | **当前不可判定** | 本轮无新 live 观测；待 GL 合窗单目标 depth2 复跑 |
