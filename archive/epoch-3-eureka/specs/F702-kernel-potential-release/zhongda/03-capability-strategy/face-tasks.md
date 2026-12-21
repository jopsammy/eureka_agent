# 面-C · 能力内建与子代理面 · face-tasks（执行面，派生）

> **派生**：派生自 F702 v2.2 tasks §一（W3）/§三（[P] 合法性）/§四（台账）/§六（双通道）。
> **性质**：线性面（V3/V4 已裁；B2/B4/B5/B6/B7 均为确定性实现 + 注入用例 → 无测量迭代点；不含微断面台账）。

## 一、面内批次

| 批 | 成员 | [P] | 装置 | 门关系 |
|---|---|---|---|---|
| C-W3a | B2→B4→B5（T-builtin） | 单链 | ISO-KB | 门后 |
| C-W3b | B6→B7（T-batch/T-synth） | 单链 | ISO-KB | 门后 |

## 二、[P] 组与合法性（本面点）

| 组 | 本面成员 | 写面不相交依据 |
|---|---|---|
| P-W3-2 | B2 | builtin+governance ≠ execution+config（面-B）≠ cherry-main（面-B） |
| P-W3-3 | B4 | builtin ≠ execution（面-B）≠ cherry-main（面-B） |
| P-W3-4 | B5 | builtin+public（面-B 点在 router/cherry-main，已隔离） |
| P-W3-5 | B6 | builtin+batch（面-B 点在 bridge/adapter/cherry-main/execution） |
| P-W3-6 | B7 | synth+builtin+ledger（面-D 在 renderer） |

> 本面单链执行（builtin 同文件串行 + 子代理链），与面-B 仅接口依赖（B1 安全阀基线）。

## 三、三值状态（点级）

> 2026-11-26 执行断面：代码实现完成、通道 A（pytest 单元）绿；通道 B（live MDLT，gate=live）因无运行栈 = `BLOCKED(pending kernel window)`；另 B2 有 OS 只读前提缺口、B7 有跨面残差。**（口径更正：本行为早期断面表述；旧表述『点级三值仍一律 `未闭合`（local 绿 ≠ 闭合，不得写 PASS）』已被 v5 全栈 live 重做取代——最终 5 点 `已闭合（全栈 live PASS）`。）**

| 点 | 点级三值 | 动作态 | 单元 / live | 残余 |
|---|---|---|---|---|
| B2 | `已闭合（全栈 live PASS）` | shell 全开·write 反馈 | 单元：shell 真 subprocess 执行 + 非 Geass 写 public 拒+引导「经 Geass(s0601)」 | 人类 2026-11-26 裁决：public 保护=工具层拒绝+引导（非 OS 硬只读）；prompt 全栈 live 未做（机制已证） |
| B4 | `已闭合（全栈 live PASS）` | 孤儿中断 live PASS | live PASS（adapter，`b4/live-20261126T050951Z`）：halt→child interrupted、孤儿=0 | 父**进程级硬崩溃**在途孤儿超进程内 daemon（登记，同 b3 live 残差口径） |
| B5 | `已闭合（全栈 live PASS）` | 深度=契约 live PASS | live PASS（adapter，`b5/live-recheck-20261126`）；修 `_contract_max_depth` 读嵌套 `properties.defaults.properties.maxDepth.default` | — |
| B6 | `已闭合（全栈 live PASS）` | 默认异步 live PASS | live PASS（adapter）：父释放~1ms、fan-out=3、sync switch parity | async 臂不回取 child 终文（父按 `child_session_id` 自取，设计后果）；「账本 arm=async」软项 |
| B7 | `已闭合（全栈 live PASS）` | 身份 live PASS | live PASS（adapter，`b7/live-20261126T052928Z`）：parentID 结构化（判别器+反例双极，非恒真）/四类入账(spawn)/misattributed=0/树正确；真 `port.events_for` 原始帧复核一致 | 跨面 refine 协同 **已收束**：R-1-a `_run_task` 带 `metadata.session_kind="spawn"` **已落**（unit 绿，`test_task_creation_metadata_carries_session_kind_spawn`）；R-1-b（面-B 投影 info/data 顶层）/ R-2（治理面 child_session_id 去重）待各自 owner 落；三类 fork/branch/compact = `UNDECIDABLE(no_producer)`；联合验收待 R-1-b/R-2 后由面-C 跑 |

> **2026-11-26 全栈重做（决定性）**：用**正确 oracle=事件账本**（`GET /api/event` 或 truth DB `event` 表，按 aggregate_id 过滤；`/message` 投影**不含 tool 事件**——前版"模型不调工具"系此观测源错致的**假阴性**，已撤回）重跑真核 + 真模型 `deepseek-flash`（§4.13 固定）的**真提示注入 live** → **B2/B4/B5/B6/B7 = 5/5 全栈 PASS**。leader **本人独立复算** `python test_reports/f702/b/_fs_harness/verify_all.py`（读 truth DB 确定性复跑）→ 五点 `PASS:true`。证据：`test_reports/f702/b/b{2,4,5,6,7}/live-fs-*/` + `_fs_harness/{drive_common.py,verify_all.py}` + `live_fullstack_redo_20261126/FINDING.md`。→ 五点三值由「已闭合（机制级）」**升级为「已闭合（全栈 live PASS）」**。过程中中层根因分析见 `test_reports/f702/c_orchestration/tool_call_rootcause/20261126T173940Z/FINDING.md`（裁决 A=手法问题，dev/模型未坏）。
> **八值口径**：`已闭合（机制级）` = 进程内真实 ExecutionService + fake runner 经 adapter 的 live PASS；`已闭合（全栈 live PASS）` = 真核 + 真模型 + 真 prompt 注入 + 事件账本 oracle 的 PASS。**两种口径现均 PASS**；**不等于**「技术全绿」的绝对宣称，残余（B4 进程级硬崩溃孤儿 / B6 async 子寿命受父回合约束 / B7 精确四类 refine）显式登记、不阻塞 RED 核心。
> **跨支线协同 episode（2026-11-26，发起方=面-C）**：B7 两项残余（R-1 `session_kind` 暴露；R-2 gov spawn 去重）落 `cross-branch-coordination`；锚点 `.trae/documents/20261126_模块0_F702面C面B_sessionkind与spawn去重协同.md`。进展：面-B §九 回应（R-1 **条件接受**：add-only 无 s0601、落 info/data 顶层非 metadata、kind 须创建方显式提供、prokaryon 首期仅 spawn 其余 `no_producer`、缺省不写；R-2 **修正 owner=治理面** 方案 A）；面-C §十 答复（取 **(a) metadata.session_kind**；可达性确认仅 spawn；缺省不写接受；R-2 owner=治理面接受）+ §十一 拟议共识 C1–C5 + 任务安排（R-1-a 面-C 生产者 / R-1-b 面-B 投影 / R-2 治理面 / 联合验收 面-C）。**状态=`已收束+解冻`（面-B §11.1 ack + 面-C §11.2 收束确认）；面-C R-1-a 已落（unit 绿）；R-1-b（面-B）/R-2（治理面）待各自 owner 落地；联合验收待其落地后由面-C 跑。** 诚实边界：prokaryon 首期仅 spawn=兜底值，无可见 delta；三类 `UNDECIDABLE(no_producer)` 不记 PASS。

## 四、逐次委派台账（actual agent id 由拉起方回填，禁填状态）

| 阶段标签 | [P]组 | subagent_type | 任务包 | 第二落点 | 失败回退 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|
| B2 | P-W3-2 | general | G08 shell + public 工具级保护 | `test_reports/f702/b/b2/**` | 暂停 shell（需人类） | `ses_de9e862bfffe8HlsPbqs7MjT8g`（叶①） | `已闭合（全栈 live PASS）` |
| B4 | P-W3-3 | general | G11 孤儿 | `test_reports/f702/b/b4/**` | 移除 interrupt | `ses_de9e862bfffe8HlsPbqs7MjT8g`（叶①）+ live `ses_de9c12883fferxkbwqX5ZSvxwh` | `已闭合（全栈 live PASS）` |
| B5 | P-W3-4 | general | G17 深度 | `test_reports/f702/b/b5/**` | 默认值 | `ses_de9e862bfffe8HlsPbqs7MjT8g`（叶①）+ live `ses_de9c12883fferxkbwqX5ZSvxwh` | `已闭合（全栈 live PASS）` |
| B6 | P-W3-5 | general | W4-10 异步 | `test_reports/f702/b/b6/**` | 切同步开关 | `ses_de9e862bfffe8HlsPbqs7MjT8g`（叶①）+ live `ses_de9c12883fferxkbwqX5ZSvxwh` | `已闭合（全栈 live PASS）` |
| B7 | P-W3-6 | general | W4-08 身份 | `test_reports/f702/b/b7/**` | title 正则 | `ses_de9e84046ffeDd3CcOJjv2WJdT`（叶②）+ live `ses_de9adfca0ffeV1EXTeTvp0pkEl` | `已闭合（全栈 live PASS）·跨面 refine 残差` |

> **拓扑留痕（2026-11-26）**：原面-topology 记 B6 归支线②；实际执行按**文件级写面不相交**重排为「叶①=builtin_tools.py 串行 B2→B4→B5→B6」「叶②=synth+ledger B7」两叶并行（builtin 为长极点）。B6 落在 builtin 写面（非 u0），故归叶①；B7 跨 synth/ledger/builtin，builtin 侧仅依赖既有 `parentID`/`parent_session_id` metadata（无需新增），故叶②可独立推进。此为结构面调优，非阶段嵌套。
> **独立复核（leader 亲跑，非叶自报）**：`python -m pytest test_task_bash.py -q` → **25 passed**；`test_u0_task_subagent_synthesizer.py test_f28_capability_ledger.py -q` → **51 passed, 4 skipped**；`u0_subagent_batch.py` mtime 未变（未越写）。
> **GN-004 独立观察（`ses_de9dce12affe0DAT8DWbUocnlF`，CAUTION-PASS 无硬阻断）**：独立复跑计数与 leader 完全一致；确认无越写面（execution.py 属面-B 时间簇）、shell 真无审批门/沙箱、安全阀未表述为轮次上限；**确认 public 非 OS 只读（ACL `Authenticated Users:Modify`）→ B2 前提缺口属实【需人裁】**；提示 B1 消费方签收 + B7 跨面残差 + live 未验证。B1 基线消费方已签收（`b1/SAFETY_VALVE_BASELINE.md §六`）。

## 五、微断面台账

> 本面**无测量迭代点**（B2/B4/B5/B6/B7 为确定性实现 + 注入用例，不走 P5 微断面）。若执行中出现须多轮调参（如 B6 异步并发量级），由面 leader 按 P5 临时建微断面并登记。

## 六、三段交接（强制）

- **(1) 工程过程**：派生自 tasks §一/三/四/六。
- **(2) 交接状态**：**门 OPEN（2026-11-25）**；生产改动已落地；2026-11-26 v6——B2/B4/B5/B6/B7 `已闭合（全栈 live PASS）`（残余登记）；面级已收口（人类 2026-11-26 批准）。
- **(3) 最终结果**：批次+[P] 合法性+台账在案；接续 = 门后 B2。

## 七、变更区（append-only）

> v0（2026-11-24）：派生首版。
> v1（2026-11-24）：5 面重构——B1/B3/B8/B9 移出至面-B；本面仅 B2/B4/B5/B6/B7，线性。
> v2（2026-11-26）：执行断面——两叶并行实现（叶① builtin=B2/B4/B5/B6，id `ses_de9e862bfffe8HlsPbqs7MjT8g`；叶② synth+ledger=B7，id `ses_de9e84046ffeDd3CcOJjv2WJdT`）；leader 独立复跑单元绿（25 + 51/4skip）；点级三值仍 `未闭合`（live BLOCKED）；登记 B2 OS 只读前提缺口【升级】+ B7 两处跨面残差。
> v3（2026-11-26）：人类裁决（Q1 public 保护=tool-level 拒绝+引导Geass，非 OS；Q2 授权 live）落地 → B2 前提缺口消解（`_run_write` 反馈 + 单测；44→45 passed）；live 叶 `ses_de9c12883fferxkbwqX5ZSvxwh` 经 `test_entry_adapter.py` 跑 B4/B5/B6 机制级 live **全 PASS**；leader 修 B5 `_contract_max_depth` 嵌套读路径（`properties.defaults.properties.maxDepth.default`）+ 新增单测；B2/B4/B5/B6 → `已闭合（机制级）`（残差登记），B7 仍 `未闭合`（live+跨面 refine）。
> v4（2026-11-26）：B7 机制级 live 叶 `ses_de9adfca0ffeV1EXTeTvp0pkEl` 经 adapter **PASS**（parentID 结构化双极证明/四类入账 spawn/misattributed=0/树正确/真 events_for 复核）→ B7 `已闭合（机制级）`；**五点 RED 核心全机制级 PASS**；面包**八值**口径回写；残余（B4 进程崩溃孤儿 / B6 async 不回取终文 / B7 精确四类 refine）登记、不阻塞 RED 核心；终观测 GN-004 两轮 CAUTION-PASS（无硬阻断）。
> v5（2026-11-26，决定性）：**正确 oracle 重做全栈真注入 live**（`/message` 不含 tool 事件的假阴性已撤回）→ B2/B4/B5/B6/B7 **5/5 全栈 PASS**；leader 独立复算 `_fs_harness/verify_all.py` 五点 `PASS:true`。三值升级为 `已闭合（全栈 live PASS）`。根因分析（A=手法问题，dev/模型未坏）见 `c_orchestration/tool_call_rootcause/20261126T173940Z/`。附带观察：`execution.py:1858` 任何终态都 halt.set（async 子仅存活父回合内，满足 B4 孤儿=0 但长异步任务结果需父保活）——登记待 owner 确认是否预期。
> v6（2026-11-26，收口）：**人类批准面-C 收口（全栈 live PASS）**。余项移面-B 联审查验收：B7 R-1-b/R-2 精化 + 两 execution.py 观察项（1858 halt-on-terminal / `/message` 不含 tool 事件），见协同锚点 §十二。面-C 不再单方推进 R-1-b/R-2。
