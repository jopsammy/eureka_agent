# f25 K6 runtime · EV-PLAN-LANDED → GN-004 条件加载（2026-11-04）

> **目标**：把 f25 T1 触发契约里的 `EV-PLAN-LANDED` 从离线判定器落成**运行期自动触发**：
> 计划落盘（`.eureka/specs/<task>/` 五锚齐备）→ 复用**既有** `governance_submit(GN-004)` 通道
> → 真实 GN-004 子会话 → 条件加载 `gn004-eurekaspec-review`。
> **边界**：未改 `public/**` / `.eureka/agents/**` / `.eureka/skills/**` / cherry；未重启共享核 4096
> 或共享桥 8770；未触人类 Cherry 23333；无 git 提交；单轮 ≤5min。

---

## 一、现有链路定位（file:line）

| 环节 | 位置 | 现状 |
|---|---|---|
| 核事件归一（tool part） | `modules/模块0_核适配层/u0_kernel_adapter.py:1626` `_map_tool_part` | `session.next.tool.called/success/failed`，含 `sessionID/tool/input.filePath` |
| 治理消费入口 | `modules/模块0_核适配层/u0_governance_consumer.py:2729` `feed_kernel_event` | 原仅 `permission.v2.asked` + B2 文本声明 + 回合终态；**无 EV-PLAN-LANDED** |
| 既有 GN-004 派发 | `modules/模块3_控制面闸门/madoka_orchestrator.py:49` `_DISPATCH_AGENT_BY_TYPE`；`u0_governance_consumer.py:1678` `submit_governance`；`:2113` `_dispatch_gn004_for_submission`；`:1245` `_spawn_gn004` | `submission_type=GN-004` → 校验/账本/路由 → 拉起 GN-004 |
| GN-004 指令 | `u0_governance_consumer.py:1209` `_gn004_verification_prompt` | 只传 `target/what/evidence_refs`，无 T1/T2/T3 标签 |
| 条件加载提示词 | `.trae/documents/AC核文件/words.md` §6.1（L151） | 已由人类裁决落码（审查对象 = eureka spec 规划 ⇒ 加载仪器） |

**根因**：`EV-PLAN-LANDED` 无任何运行期观测/分型代码；条件加载停留在提示词面，无事件驱动触发。

---

## 二、本次实现

| 文件 | 内容 |
|---|---|
| `modules/模块2_状态投影引擎/u2_plan_landed.py`（新） | 纯 U2 判定：`session.next.tool.success` + `write/edit/multiedit/apply_patch/patch`；只认 `.eureka/specs/<task>/`（排除 `_template/`）；C2 五锚 / C3 结构代理 / C5 指纹去重；分型 `TR-T1-FULL / TR-T1-LITE / TR-NONE / TR-BLOCKED` |
| `modules/模块2_状态投影引擎/__init__.py` | 导出 `PlanLandedDetector` / `evaluate_plan_landed` / 触发常量 |
| `modules/模块0_核适配层/u0_governance_consumer.py` | `feed_kernel_event` 增加 `_observe_plan_landed`；仅在 FULL/LITE 时 `_auto_submit_plan_landed` → **复用** `submit_governance(GN-004, skip_human_review=true)`；排除治理子会话（`_SPAWN_TOKEN_BY_CHILD`）；kill-switch `EUREKA_F25_PLAN_LANDED_AUTOTRIGGER=0`；U1 留痕 |
| `modules/模块2_状态投影引擎/test_u2_plan_landed.py`（新） | 11 单测（含红先证） |
| `modules/模块0_核适配层/test_u0_plan_landed_trigger.py`（新） | 8 单测（含普通任务/治理子会话/kill-switch/默认线程路径/schema 校验） |

**分型口径补充（避免 L2 中间态误触发 LITE）**：只有 `spec.md` **显式声明分级 L1** 且 spec+tasks 齐备才判 LITE；L2/L0/未声明分级的中间态不触发，等五锚齐备后判 FULL。

---

## 三、通道 A（离线单测 + 红先证）

命令（本机 Python 直跑）：

```powershell
$env:PYTHONUTF8="1"; $env:PYTHONIOENCODING="utf-8"
python -m pytest "modules/模块2_状态投影引擎/test_u2_plan_landed.py" "modules/模块0_核适配层/test_u0_plan_landed_trigger.py" --junitxml="test_reports/f25/runtime_20261104/channelA_junit.xml"
python "test_reports/f25/runtime_20261104/redfirst_selfcheck.py"
```

| 判据 | 结果 | 三值 |
|---|---|---|
| U2/U0 单测 | **19 passed**（11 + 8） | `已闭合` |
| 计划落盘 → 触发 | 五锚齐备 → `TR-T1-FULL` → dispatch（含默认后台线程路径） | `已闭合` |
| 普通代码写 → 不触发 | `src/app.py` → `None` | `已闭合` |
| `_template/` / 越界 → 不触发 | 路径解析拒绝 | `已闭合` |
| 治理子会话写 → 不触发 | `_SPAWN_TOKEN_BY_CHILD` 排除 | `已闭合` |
| L2 中间态 → 不提前 LITE | spec 显式 L2 + spec/tasks → `None` | `已闭合` |
| C3 缺结构 → `TR-BLOCKED` 不派发 | topology 缺「独立集」→ BLOCKED + U1 登记 | `已闭合` |
| 同指纹去重 / 内容变化再触发 | 同 session + 同指纹 → 1 次；改内容 → 再触发 | `已闭合` |
| 红先证（两跑） | GREEN 1/1 + RED 3/3 `AssertionError`；`detector_non_tautological=true` | `已闭合` |
| 既有回归 | `test_u0_governance_consumer.py` 28 passed；`test_u0_governance_submission.py` 57 passed；U2 主测 48 passed | `已闭合` |

证据：`channelA_junit.xml`、`channelA_pytest.txt`、`redfirst_selfcheck.json`。

---

## 四、通道 B（半 live：真实核 + 真实 GN-004）

> **诚实边界**：共享桥 8770 运行的是**旧进程代码**且按环境约束**禁止重启**，因此
> 「dev 渲染层 → 桥消费者」环**本批未覆盖**（`当前不可判定`）。本批用独立进程把
> **与桥完全相同的核事件形状**（`session.next.tool.success`）喂给**新代码**
> `feed_kernel_event`，走**生产同一条** `submit_governance(GN-004)` 通道拉起真实 GN-004；
> 不是 dev/renderer MDLT。

| 跑次 | 触发分型 | skill 加载 | 三件仪器 | terminal | 读件数 | SP/PR | 墙钟 |
|---|---|---|---|---|---|---|---|
| r5（生产 payload） | `TR-T1-FULL` | ✅ | ✅ SKILL.md + 判据执行卡 + 探针协议卡 | `stop` | 12 | ✅ | 105.2s |
| r6（生产 payload） | `TR-T1-FULL` | ✅ | ✅ | `stop` | 10 | ✅ | 80.5s |
| r7（生产 payload） | `TR-T1-FULL` | ✅ | ✅ | `stop` | 11 | ✅ | 68.4s |
| r8（**生产缺省后台线程路径** + 真实父会话） | `TR-T1-FULL` | ✅ | SKILL.md ✅ / references 0 | `stop` | 11 | ✅ | 87.4s |

> r5–r7 使用 `_build_plan_landed_payload` 的**生产 payload**（未附加 `--bound` 探针限界）；
> r8 额外走 `_auto_submit_plan_landed` 的**生产缺省后台线程路径**（不是注入 `dispatch_fn`），
> 并创建真实父会话（`ses_e5cbd0a8…`）。全部 68.4–105.2s，在 §4.16 单轮 ≤5min 内。
> r3/r4 的 `--bound` 试跑因不存在的 `parentID` 器械缺陷失败，已归档，不作为产品结论。
> **口径**：任务要求「自动拉起 GN-004 并加载 skill」= skill 加载（r8 1/1，r5–r7 3/3）；
> **full_instrument（三件）** 是 K6 的更强仪器口径：r5–r7 3/3，r8 0/1（模型只读 SKILL.md 后直接出结论）。

**逐环机判**：

1. 计划落盘写入 `note.md` → `EV-PLAN-LANDED` `TR-T1-FULL`（指纹 `sha256:2da1b7…`）；
2. 自动提交 `submission_type=GN-004`（`skip_human_review=true`）→ `submit_ok=true`；
3. 核侧新增 `agent=GN-004` 子会话；4. 读取 SKILL.md + 判据执行卡 + 探针协议卡；
5. 读五锚原文；6. assistant 输出含 `SP-` / `PR-`；7. 最新 assistant `finish=stop`。

**器械修正登记（不计产品红）**：

- 初版把 `step-finish:tool-calls` 误判为终态 → 提前中断；已改为只认 `stop/error/abort/cancel`；
- 初版把不存在的 `parentID` 传给 GN-004 → 子会话停在首个 tool step；半 live 改为无父会话
  （生产路径父会话真实存在，无此问题）；
- 首两次失败样本归档 `archive_instrument_premature/`，不作为产品结论。

证据：`channelB_half_live_r{5,6,7,8}_*.json`、`submission_events.jsonl`、`plan_landed_events.jsonl`。

---

## 五、三值

| 项 | 三值 | 说明 |
|---|---|---|
| 现有链路定位 | `已闭合` | §一 file:line |
| U2 检测 / 分型 | `已闭合` | 通道 A 19 tests + 红先证 |
| U0 装配点接线 | `已闭合` | 复用既有 GN-004 通道；未新建第二通道 |
| 通道 A | `已闭合` | 19 passed + 红先证 |
| **通道 B（半 live，真实核 + 真实 GN-004）** | **`已闭合`** | 3/3 full instrument + terminal stop |
| 通道 B（dev 渲染层 → 桥） | `当前不可判定` | 共享桥 8770 为旧代码且禁止重启；未起 dev |
| 现行共享桥加载新代码 | `未闭合` | 需在下一次协同重启窗口加载；**本批未重启** |
| **K6 runtime（实现面）** | **`已闭合`** | 代码 + 通道 A + 半 live |
| **K6 整体 / V4 / f25 整体** | **`未闭合`** | 桥加载窗口 + 人类 V4 未签 |
| 部署生效 | `未闭合` | 新代码需桥重启后在生产消费链生效 |

---

## 六、残余（显式）

1. **共享桥未加载新代码**：当前 8770 进程为旧代码；不得单方重启（AGENTS §4.15 协同）。
2. **dev/renderer 环未覆盖**：通道 B 为半 live，非完整 MDLT。
3. **观测面边界**：仅 `write/edit/multiedit/apply_patch/patch`；`bash` 内写文件不观测（C4 部分覆盖）。
4. **C5 去重为进程内内存**：桥重启后同内容可再触发一次；持久化归 f29/runtime。
5. **C3 为结构代理**：不替代 GN-004 语义审查；「结构齐但内容空」仍可能漏过。
6. **LITE 需 spec 显式声明分级 L1**；未声明分级按 FULL-only，避免 L2 中间态误触发。
7. **GN-004 结论质量不在本叶判据内**：r5/r6/r7 输出为 `HARD_BLOCK`（probe fixture 本身组织不全），本叶只判「自动拉起 + 仪器加载 + 终态」。

---

## 七、复算入口

```powershell
$env:PYTHONUTF8="1"; $env:PYTHONIOENCODING="utf-8"
python -m pytest "modules/模块2_状态投影引擎/test_u2_plan_landed.py" "modules/模块0_核适配层/test_u0_plan_landed_trigger.py"
python "test_reports/f25/runtime_20261104/redfirst_selfcheck.py"
python "test_reports/f25/runtime_20261104/channelB_half_live.py" --execute --tag recheck
```
