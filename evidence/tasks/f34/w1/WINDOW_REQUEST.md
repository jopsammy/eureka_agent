# f34 · T2/T3 真机窗口申请单（一页）

> **状态：未执行。** 本单由 GL-S5-W1-INFRA / f34 叶于 2026-11-02 全离线产出（未启 dev、未连 CDP、未连 4096/8770、未启停共享面、未 git 写）。**等待 D5 第二段授权**；执行责任人 = **GL-S5-W1-INFRA 派出的执行叶**。
> 判据正本：`LIVE_PREREQ.md §5/§6/§8/§9`；本单只组织取证，不加不改判据。

## 1. 申请对象与窗口类型

| 项 | 内容 |
|---|---|
| 申请对象 | **共享核 4096（只读 attach 消费）** + **共享桥 8770（只读观测）** + 1 个 offset dev 实例 |
| 明确不申请 | 核重启/替换、桥重启/替换、lease 切换、baseline 9333/5173/23333 |
| 窗口类型 | **只读观测 + 需 attach（offset 实例）**；无 lease 切换、无共享面启停 |
| 窗口内动作边界 | 仅：起/停**自有** offset 实例、起/停**自有** guard、发提示词、读库/读日志；越界 = 重新请示 |

## 2. 前置（缺一不开窗）

| # | 前置 | 机判 | 本叶实测（2026-11-02 20:1x） |
|---|---|---|---|
| P0 | **B7 稳定门结论或豁免**（跨窗依赖） | 若与 f27 R9 同窗 ⇒ B7 五判据结论在案或人类书面豁免；若错峰独窗 ⇒ 不适用（f34 不消费桥稳定性） | **未满足**（W0 记录 8770 五判据 0/5、③ CPU 峰值 43.7%>30%）⇒ **默认走「错峰独窗」** |
| P1 | 共享面协同（`cross-branch-coordination`） | 协同锚点在案 ∧ f27/f36 各一次显式 ack ∧ 窗区间交集 = ∅ | **未取得**（待 D5 第二段一并授权） |
| P2 | 核在运行且构建已定位 | 4096 LISTEN ∧ lease `state=ready`/`actualPort=4096` ∧ `pid==owner` | **满足**：owner 34132 / lease ready / 构建 `0.0.0-dev-202610240406` |
| P3 | M2/M3 部署态可判定 | 见 `KERNEL_M2M3_READONLY_METHOD.md` §2/§3 | **当前不可判定**（0 条运行期样本）→ 窗口内先造样（同档 §4） |
| P4 | offset 实例（非 baseline） | 三口实测 FREE ∧ 登记行在案 ∧ CDP ≠ 9333 | 建议 **offset 24**（5197/9357/23557 实测 FREE，未登记） |
| P5 | 短窗装置 | `heartbeat.config.windowMs == 8000` ∧ `--deadline-s`/`--max-iterations` 均非 0 | 参数已在位（`f34_hang_guard.py:2385-2402`） |
| P6 | 器械自检 + 红先证 | 8 项自检 `ok==true` ∧ 每案 RED 得 `AssertionError` + GREEN 通过 | 未跑（窗口内） |
| P7 | 资源门 | spawn 前 `avail ≥ 6144MB`；单进程 RSS < 1GB | **满足**：avail ≈ 10497MB |

## 3. 逐条命令（可复制；`<...>` 由执行叶填）

```powershell
$WS="D:\eureka_agent"; $N=24; $OUT="$WS\test_reports\f34\w1_live"
# C1 前置快照（只读）
foreach ($p in 4096,8770,(5173+$N),(9333+$N),(23333+$N)) { Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue | Select-Object @{n='port';e={$p}},OwningProcess }
Get-Content "$WS\modules\模块0_核适配层\data\logs\kernel_instance.json" -Raw
(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory
New-Item -ItemType Directory -Force -Path "$OUT\00_slot","$OUT\01_kernel","$OUT\02_selfcheck","$OUT\T2","$OUT\T3" | Out-Null

# C2 起 offset 实例（无窗旗标；本单不执行）
python "$WS\start_dev.py" --offset $N        # 按 STARTUP.md；串行；就绪后核对 runtime_ports_dev-24.json

# C3 M2/M3 造样 + 只读确认（先 M2 后 M3，frameId 同值）→ 方法档 §4
python "$env:TEMP\m2_probe.py" "<CHILD_SESSION_ID>"
python "$env:TEMP\m2_probe.py" "<PARENT_SESSION_ID>"

# C4 短窗口 guard（T2）
python "$WS\modules\模块0_核适配层\f34_eureka_guard.py" --window-ms 8000 --tick-ms 3000 `
  --grace-ms 500 --confirm-ms 2000 --deadline-s 120 --max-iterations 40 `
  --root-session-id <ROOT_SESSION_ID> --no-repacing `
  --events "$OUT\T2\events.jsonl" --heartbeat "$OUT\T2\heartbeat.json" `
  --pidfile "$OUT\T2\guard.pid" --log "$OUT\T2\guard.log"

# C5 T2 / T3 执行（只读引用 f27 探针，不改其源）
$env:R9_CDP_PORT="9357"; $env:R9_KERNEL_BASE="http://127.0.0.1:4096"
python "$WS\test_reports\f27\r9\t3t5\probes\v4_probe.py" --case f34_t2 --deadline 290 --case-window 30 --out-dir "$OUT\T2"
python "$WS\test_reports\f27\r9\t3t5\probes\v4_probe.py" --case f34_t3 --deadline 290 --case-window 45 --out-dir "$OUT\T3"

# C6 父会话零 user 增量（只读；脚本正文 = LIVE_PREREQ.md §9，执行叶先落盘为 $OUT\parent_user_delta.py）
python "$OUT\parent_user_delta.py" <PARENT_SESSION_ID> > "$OUT\T2\parent_user_delta.json"
```

## 4. 机判判据（等值/计数/结构，禁开放描述）

| 案 | 判据（全环成立才可判通过） |
|---|---|
| **M2/M3 门** | `terminal` 五字段齐 ∧ `actor=="human"` ∧ `state=="cancelled"` ∧ `cause=="human_terminated"` ∧ `frameId =~ ^trm_`；且 `metadata.taskResult===true` ∧ `metadata.frameId == terminal.frameId`（**字符串全等**） |
| **T2**（7 环） | `heartbeat.stats.activity_events>0`；`heartbeat.stream.mode=="stream"` ∧ `kernelSource!=null` ∧ `frames>0`；`events` 有 `kind=="arbitration" ∧ status=="terminated" ∧ result.confirmed==true`；`record.frameId == event.result.terminal.frameId`；快照 `nodes[i].bucket=="terminated"`；`parent.new_user_messages` 长度 == 0；`self_check_report.ok==true ∧ failed==[]` |
| **T3**（6 环） | `precondition_nested_parent.matched==true ∧ depth>=2 ∧ descendant_count>=2`；`count(arbitration/terminated) >= 层数`；`parent_notification_fallback==0 ∧ parent_notification_skipped>=1 ∧ 桥 /prompt 计数==0`；父 user delta == 0；`(actor,state,cause)` 命中闭集（UI 人点 = `human/cancelled/human_terminated`；guard = `guard/failed/arbitrated`）；`terminal_events` 覆盖子树差集 == ∅；自检 ok |
| **零父 user** | `after.user_count - before.user_count == 0` ∧ `set(after.ids)-set(before.ids)==∅` |
| **短窗/有界** | `heartbeat.config.windowMs==8000` ∧ `heartbeat.stopReason ∈ {deadline_s,max_iterations}` ∧ `Get-Process -Id <guardPid>` 为空 |

## 5. 回滚（窗口失败如何复原）

1. **只停自有**：`Stop-Process -Id <guardPid>` → 再按 `runtime_ports_dev-24.json` 的 owner 精确停自有实例（**禁按名/禁树杀/禁碰 4096·8770**）。
2. 共享面必须**前后不变**：4096 owner 与 8770 owner 与 C1 快照逐字一致；任一变化 ⇒ **立即停手上报**（跨线影响）。
3. 装置超时/无界风险：任何单轮 >5min ⇒ 中止该轮，判「当前不可判定」，留证后再决定是否续跑。
4. 锚点回滚：仅删本轮 `w1_live/**`（无资损）；不动 `w1/**` 与四锚既有结论。

## 6. 证据落点与时长

| 项 | 内容 |
|---|---|
| 证据根 | `test_reports/f34/w1_live/**`（`00_slot/` `01_kernel/` `02_selfcheck/` `T2/` `T3/` `99_closeout/`） |
| 时长 | preflight ≤3min；M2/M3 造样 ≤5min；T2 ≤5min；T3 ≤5min；自检/红先证 ≤3min ⇒ **单轮全部 ≤5min，总时长 ≈21min，申请 30min** |
| 单次上限 | 任何单轮 >5min 即中止（`AGENTS §4.16`） |

## 7. 协同要求

- **必须**走 `cross-branch-coordination`：先落协同锚点（涉争面 = 共享核 4096 + guard；桥 8770 **只观测**）→ 逐级请示 → 取得 **f27 R9 / f36 W6** 显式 ack → 错峰开窗（同窗只允许一方持有共享面）。
- 开窗前在 `test_reports/f36/pre/window.md`（f36 唯一窗口记录）或 f34 协同锚点记录**起止时间**（先写后做）；无记录的窗口 = 流程违规，结果不得采纳。
- 装置纪律：全部 spawn 带无窗旗标（`creationflags=0x08000000`）；脚本内建 deadline/迭代上限；单进程 RSS >1GB 或 `avail<6GB` ⇒ 停手上报。

## 8. 不执行声明

本单**未执行**任何窗口动作（未起 dev、未连 4096/8770、未起停 guard、未发提示词、未读运行期库以外的库、未改任何产品代码或四锚既有结论）。执行须**先获 D5 第二段授权**，由 **GL-S5-W1-INFRA 派出的执行叶**按 §3 逐条落地并在同一 `task_id` 链回填台账。

> 本单不宣称 T2/T3/root-auto 通过，不宣称 f34 闭合；root-auto 仍按 `checklist.md §七` 留在 S5 残余（fake 不代 = 当前不可判定）。
