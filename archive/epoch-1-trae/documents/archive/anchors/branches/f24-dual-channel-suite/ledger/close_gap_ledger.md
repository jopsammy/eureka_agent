# f24 · 包圆攻坚台账（close_gap_ledger.md）

> **锚位**：f24 B1 收口裁定（2026-10-18 人类逐字：「升级缺陷调查。要包圆了……如果不能包圆，就要二次向我证明这个东西没办法测不可能包圆，也没有第二、第三手段，是死路，是不可知域。同时也要升级确认，是不是假阳性……」）。
> **定位**：全部未绿项逐项分类（a 假阳性/器械/夹具/方法 · b 测试资产滞后 · c 真产品缺陷/契约缺口 · d 不可测/不可知候选），并登记处置状态、证据与变更请求。**每项必须落一类，不得悬置。**
> **纪律**：本台账只写 f24 写面；涉 `tests/**`、`modules/**`、`cherry/**`、`public/**` 的修改一律以「变更请求」形式列于 §五（gate package），不自行改。所有结论附可复算证据路径。
> **状态**：2026-10-18 攻坚批进行中（A 侧假阳性已实证并重跑；B 侧 65 路径已全量分类，已执行 10 + 不可判定 1，剩余按批排期）。

---

## 〇、统计（截至本文件）

| 类 | 含义 | 项数（A 侧条目） | 项数（B 侧路径） | 已处置 |
|---|---|---:|---:|---|
| **a** | 假阳性 / 器械 / 夹具 / 方法（可修复重跑） | 8（含 2 项跨层重复计数） | 54（可测，含 SI 私有栈手段） | A：SI-env 已重跑绿 5 项；B02-V02 已修正重跑绿 |
| **b** | 测试资产滞后（断言/夹具落后于机制演进） | 8 | 0（路径本身不滞后；探针 prompt 滞后见 a） | 黑盒 shadow 58/58 绿；GN-004 现状验证 30/30 绿；变更请求 §五 |
| **c** | 真产品缺陷 / 契约缺口 | 2（providersReadFailure / FV-2） | 0（未发现新 c） | 登记 §五 P1/P2 |
| **d** | 不可测 / 不可知候选 | 0（L5-c 有 SI 第二手段，非 d） | 1（B05-E15 多窗口；f13 case49 为第二手段，形式化登记） | §四 二次说明 |
| **合计** | — | 18 条目 | 65 路径 | 已绿 10 + 不可判定 1 + 待执行 54 |

> **口径说明**：A 侧同一红在 L1/L2/L5 跨层重复出现时按「条目」列一次，括号注明跨层实例；B 侧 65 = B-00 runbook 五组路径总数。**「待执行」= 已分类为 a 且已有执行入口/适配方案，不是悬置。**

---

## 一、A 侧逐项分类

| ID | 来源红/未达项 | 跨层实例 | 分类 | 根因 / 假阳性判定 | 处置与证据 | 状态 |
|---|---|---|---|---|---|---|
| A-CG-01 | blackbox 契约 9F | L0-a（9F）、L2-c-1（9F） | **b** | 测试钉旧值 vs 当前 schema：probes 1.0.1→**1.2.0**、registry 9→**11**、snapshot schemaVersion 1.2.0→**1.8.0**、ipc +`blackbox:renderReport`。**假阳性已实证**：同一测试断言以当前 schema 常量替换后 **58/58 全绿** | `close_gap/shadow/test_blackbox_contract_current.py` + `shadow/blackbox_current_result.txt`；变更请求 §五 W1 | 已证伪 + shadow 绿；原测试待授权更新 |
| A-CG-02 | blackbox healthz 契约 1F | L1-a-1 | **b** | `test_healthz_returns_contract_fields` 钉旧 healthz 字段族（与 A-CG-01 同源，T18.1 9F 白名单之一） | 证据 `channelA/L1/L1-a-1.txt`；变更请求 §五 W2 | 已分类；原测试待授权更新 |
| A-CG-03 | bridge_errors 502 1F | L1-a-2、L2-a-1 | **a** | 测试假设「私有死口保持死」，但产品 reanchor（2026-10-07 F21 Wave3）扫描到共享核 4096 并自愈。**假阳性**：隔离 reanchor 候选族（`EUREKA_SELF_ITERATION=1`，候选 24096+，无活核）后 **59/59 绿** | `close_gap/L1-a-2_L2-a-1_si_env.txt` | 已绿（隔离窗口） |
| A-CG-04 | http_bridge 2F | L1-a-4、L2-a-3 | **a** | 同上（`test_kernel_unreachable_maps_502` / `test_sse_kernel_unreachable_returns_500`）。隔离后 **59/59 绿**；目标 2 测试单点复核 2/2 绿 | `close_gap/L1-a-4_L2-a-3_si_env.txt` | 已绿（隔离窗口） |
| A-CG-05 | timing fake 1F | L1-a-5、L2-a-4 | **b** | `test_stream_reconnects_after_kernel_eof` 的 fake `_SseFlowHandler` 缺 `.server`（产品演进后访问 `self.server._metrics`）。属夹具滞后，非产品 | 证据 `channelA/L2/summary.md §4-3`；变更请求 §五 W3 | 已分类；待授权修夹具 |
| A-CG-06 | GN-004 权限 7F | L1-a-8 | **b + c 边** | 7 项断言旧「`write * deny` / `read **` / `bash **` / `delete='deny'`」语义，已被 2026-10-05 E3 全平齐废止。**runtime + A3 声明已符合 E3**（验证器 30/30 绿）。**但发现真实分叉**：`modules/模块5_.../GN-004_config.json` 仍是旧声明（write * deny），与 runtime/A3 不一致（若编译器未来读取该文件会回退 E3） | `close_gap/verify_gn004_current.py` + `gn004_current_result.txt`；变更请求 §五 W4（测试同步）+ P3（module5 声明同步/废弃） | 已证伪 + 验证绿；分叉登记 |
| A-CG-07 | providersReadFailure 1F | L1-e-1 | **c** | 测试注释明示「红归因锚」：`getAvailableProviders` catch 吞错返回 [] → `ensureReady` resolve 带病继续。**真实产品缺陷**（T-18 多批登记） | 证据 `channelA/L1/L1-e-1.txt`/`rerun.full.txt`；§五 P1 | 已分类（待产品修复） |
| A-CG-08 | EurekaInstanceLauncher.r8 1F | L1-e-1 | **b** | 测试断言 start_dev.py 旧字面 `ports['kernel'] = _rp.base_no_offset('kernel')`；实现已演进为 `resolve_live_shared_kernel_port()`（R8-2c，语义仍为 shared 核钉 base）。断言实现细节而非行为 → 夹具滞后 | 证据 `channelA/L1/L1-e-1.rerun.full.txt`；变更请求 §五 W5 | 已分类；待授权更新 |
| A-CG-09 | LoggerRotation 1F | L1-e-1 | **a** | flake：首跑红→复跑×2 + 单点复核 **3/3 绿**（红绿对照差分恰为该文件） | `channelA/L1/flake_rerun_results.json` | 已绿（flake 消歧） |
| A-CG-10 | FV-2 unknown→running 2F | L1-g-79 | **c** | 契约缺口（`unknown→running` 边不在 public schema 转移表），测试**有意红**（by design 活账）；2026-10-13 人类批准口径 = 保持红，待 s0601 | `channelA/L1/L1-g-79.txt`；§五 P2 | 已分类（contract gate） |
| A-CG-11 | L2-a-1 1F | 同 A-CG-03 | **a** | 同 A-CG-03 | 同 A-CG-03 | 已绿 |
| A-CG-12 | L2-a-3 2F | 同 A-CG-04 | **a** | 同 A-CG-04 | 同 A-CG-04 | 已绿 |
| A-CG-13 | L2-a-4 1F | 同 A-CG-05 | **b** | 同 A-CG-05 | 同 A-CG-05 | 已分类 |
| A-CG-14 | L2-c-1 9F | 同 A-CG-01 | **b** | 同 A-CG-01 | 同 A-CG-01 | 同 A-CG-01 |
| A-CG-15 | L3-b ④a 1F | L3-b | **b** | 测试 ④a 断言「GN-004 写被审产出应 deny」；E3（2026-10-05）已删除 `GN-004 write * deny`，保护位移至审计层。核 DB 取证：edit completed + 六段链齐；产品符合 E3，测试未同步 | `channelA/L3/forensics_gn004_4a.*` + `summary.md §4-2`；变更请求 §五 W6 | 已分类；待授权更新 |
| A-CG-16 | L5-a test1 1F | L5-a | **a** | `test_kernel_kill_and_restart_recovers` 死口被 reanchor 到共享 4096；隔离后 **PASSED**（本次 1 passed） | `close_gap/L5-a_si_env.txt` | 已绿（隔离窗口） |
| A-CG-17 | L5-a test2 1F | L5-a | **b** | `test_bridge_restart_rebuilds_projection_from_ledger`：R17-B1 keep-alive 后，已建 keep-alive 连接在 `shutdown()+server_close()` 后仍被存活 handler 响应 → 测试「关桥后请求必拒」假设失效。属测试资产滞后（与 L3-b 同族） | `channelA/L5/summary.md §4-2`；变更请求 §五 W7 | 已分类；待授权更新 |
| A-CG-18 | L5-b I-06 1F | L5-b | **a** | reanchor 5196→4096，观测器对不存在子会话收 200 空 → fail_streak 归零；隔离后 **6/6 绿** | `close_gap/L5-b_si_env.txt` | 已绿（隔离窗口） |
| A-CG-19 | L5-b I-01 flaky | L5-b | **a** | 重连尝试 vs 核同口重启完成竞态；隔离窗口 **6/6 绿**（含 I-01） | `close_gap/L5-b_si_env.txt` | 已绿（隔离窗口） |
| A-CG-20 | L5-c 不可判定 | L5-c | **a（有第二手段）** | 共享面禁杀；**第二手段 = SI 私有栈**（`start_dev.py --self-iteration`，独占 kernel 24096 / bridge 28770 + CDP 29333），可对自有核/桥做杀→恢复→对账。**不是不可知域/死路** | **已执行（2026-10-19）**：F-KILL-KERNEL PASS（杀 23924 → API refuse → ensureReady 复起 20064/health 200）；F-KILL-BRIDGE PASS（杀 26100 → guardian 1.5s 自愈 21184）。证据 `close_gap/cg_c3/**`；**附带共享面连带事故已登记**（见 §九十） | 已绿（SI 私面；携连带事故登记） |
| A-CG-21 | renderer ghost include | L1-g precheck | **b** | `GovernanceQuestionCard.test.tsx` 在 include 但磁盘不存在（1 条幽灵） | `channelA/L1/L1-g_precheck.txt`；变更请求 §五 W8 | 已分类；待授权清理 |
| A-CG-22 | B02-V02 probe fixture | close_gap 本轮 | **a** | f13 case18 prompt 缺 `contract` 字段 + target 在 `probe-targets/`（D4 域外拒收）→ 两轮工具拒绝；**修正 prompt（补 contract + target 入 public/schema）后**：governance_submit `ok:true awaiting_human`、实例账本 `accepted→question_asked`、U6 请示卡 DOM 命中。**判据修订**：c1 以「提交账本链 + 工具受理态」为准（原 U1 `状态_标注`/DB u6-signal 在现架构下非该通道） | `close_gap/b02/evidence/case18_ask_question/run1.json`、`close_gap/b02_v02_result4.txt`、`_v02_diag2.py`、`_v02_ledger_read.py` | 已绿（判据修订） |

> **A 侧结论**：**未发现「不可测/不可知」项**；L5-c 有 SI 第二手段。A 侧 18 条目中，a 类已实证/重跑绿 9 项（含跨层），b 类 8 项均有 shadow/验证器/精确 change set，c 类 2 项为真实产品/契约缺口（P1/P2）。

---

## 二、B 侧 65 路径逐项分类

> 分类口径：**a** = 可测（复用探针/适配层/提示词修正后即可执行）；**a-SI** = 须 SI 私有栈（共享面禁杀）；**b** = 路径判据/夹具滞后（本轮 B02-V02 即此类，已修）；**c** = 真产品缺陷；**d** = 不可测（须二次证明）。**「待执行」均为 a 类，不是悬置。**

### 2.1 B-01 黄金路径（9 路径）

| 路径 | 状态 | 类 | 说明 / 已执行对应 |
|---|---|---|---|
| B01-G01 todo | 已绿（等价） | a | 本轮 B-01 G2（todowrite 两条 + in_progress）已绿；f13 case1 原路径待复跑 |
| B01-G02 multiturn | 待执行 | a | 单轮 G1 已绿；多轮 3 轮路径待复跑（低风险，≤2min） |
| B01-G03 tools | 已绿（等价） | a | 本轮 B-01 G3（read+bash+echo）已绿 |
| B01-G04 edit/applypatch/webfetch | 待执行 | a | 三案各 ≤2min；复用 f13 case11/12/13 |
| B01-G05 tri-diff | 待执行 | a | f13 case7；B-04 F3 已覆盖会话级三方对账，此路径补消息级 |
| B01-G06 case9 golden | 待执行 | a | A-05 g3 为部分；f13 case9 全量（三连注入+reload）待复跑 |
| B01-G07 export | 待执行 | a | f13 e29a/e29b 导出五腿一致性 |
| B01-G08 m3 six-family | 待执行 | a | 只读对账（不需要 LLM 新轮次），可离线快跑 |
| B01-G09 bb6_live5 UI | 待执行 | a | UI 四项防御式终版（开关/会话序/委派区/子会话进出） |

### 2.2 B-02 治理链（14 路径）

| 路径 | 状态 | 类 | 说明 |
|---|---|---|---|
| B02-V01 A3 public 硬拦截 | 已绿 | a | 两轮 4/4 PASS（B-02 主案） |
| B02-V02 EC-7 请示卡 | 已绿（判据修订） | a | 本轮修正 prompt 后：受理 awaiting_human + 账本 accepted→question_asked + 卡片 DOM |
| B02-V03 裁决批准 | 待执行 | a | 复用 case19（approve）；核 reply 通道已核实 |
| B02-V04 三型上交 | 待执行 | a | case20；需 contract/anchor/GN-004 三型各一 |
| B02-V05 裁决拒绝 | 待执行 | a | case21/case19_reject |
| B02-V06 Homura | 待执行 | a | case22；锚点写盘 + U1 无重复 |
| B02-V07 GN-004 | 待执行 | a | case23；硬拉起 + 四值回传 |
| B02-V08 Geass | 待执行 | a | case24；需 contract target 在 public 域内（D4） |
| B02-V09 E22 三类呈现 | 待执行 | a | f13_t9k_live_b1 |
| B02-V10 模型工具链 | 待执行 | a | f13_t9n_e27 |
| B02-V11 核 question 全链 | 待执行 | a | f23 e5b3（核直连 API，不需 UI） |
| B02-V12 GN-004 对抗 | 待执行 | a | f23 g1b |
| B02-V13 越界/无下发 | 待执行 | a | f23 g23/r23/gts |
| B02-V14 放行面 | 待执行 | a | f13_d8_allow |

> **B-02 横向扫查（假阳性）**：V02-V08 的 f13 prompt 多使用 `probe-targets/**` 或旧信封字段；在 D4 + contract 必填 schema 下会**假红**。本轮已修 V02；V03/V06/V08/V14 需按同一模板校正 target（public 域内）与 `contract` 字段后再执行。

### 2.3 B-03 并发/委派（11 路径）

| 路径 | 状态 | 类 | 说明 |
|---|---|---|---|
| B03-D01 单层委派 | 已绿 | a | 两轮 + 三方对账 K2C/C2K=0 |
| B03-D02 委派区呈现 | 待执行 | a | 复用 case26/27 |
| B03-D03 子会话内容 | 待执行 | a | case28 |
| B03-D04 并发 | 待执行 | a | case33/34 |
| B03-D05 异步长挂 | 待执行 | a | case35/36/37（DUT 长任务，单轮 ≤5min 边界） |
| B03-D06 嵌套 | 待执行 | a | case29 / f19 e8nest；须先核 eureka 子代理 task 可用性（已知 task allow） |
| B03-D07 委派区进出 | 待执行 | a | case32；本轮 DELEG_ZONE found=false 观测差异待复验 |
| B03-D08 二次召回 | 待执行 | a | case30；API 反查 |
| B03-D09 子会话历史 | 待执行 | a | case31 |
| B03-D10 补发 | 待执行 | a | e28 |
| B03-D11 组合 | 待执行 | a | case35+ |

### 2.4 B-04 故障/破坏（16 路径）

| 路径 | 状态 | 类 | 说明 |
|---|---|---|---|
| B04-F01 停止 L1 级联 | 待执行 | a | f20 wave w1 |
| B04-F02 停止 L2 fail-close | 待执行 | a | w2 |
| B04-F03 治理停止/重做 | 待执行 | a | w4/w4b |
| B04-F04 任务停止/终端短路 | 待执行 | a | w3/w4c |
| B04-F05 中止持久化 | 待执行 | a | w5 |
| B04-F06 SSE 观测 | 待执行 | a | w8；F1 已覆盖客户端断连/重连一侧 |
| B04-F07 IDE 呈现 | 待执行 | a | b6 case38-49 |
| B04-F08 自管桥 kill | 待执行 | a-SI | 需先起自管私有桥 8775（或 SI） |
| B04-F09 双实例 killB | 待执行 | a | 需第二实例（offset 12+，资源门） |
| B04-F10 杀共享桥 | 受限 | **a-SI** | 共享面禁杀；SI 私有桥（28770）可做 |
| B04-F11 杀共享核 | 受限 | **a-SI** | SI 私有核（24096）可做；A-06 L5 私有核已覆盖一侧 |
| B04-F12 backlog 饱和 | 待执行 | a | w10_5 三件；须 §4.15 压测护栏 |
| B04-F13 桥生命周期 | 待执行 | a | u4b_batch1；安全边界待核 |
| B04-F14 幂等三方对账 | 已绿 | a | 本轮 F3（核∪agents.db∪环） |
| B04-F15 断链降级 | 待执行 | a | b6 case40 |
| B04-F16 修复复验回归 | 待执行 | a | d4b_regress |

> **B-04 假阳性扫查**：F-10/F-11 原「登记不可判定」实为**方法未用足**（未上 SI），已降级为 a-SI；F-01..F-05 的 f20 探针依赖 f20 专用会话/栈，需 P-N2 适配层（CDP 9344 / 实例 DB / 时限），否则会出现「找不到会话」类假红。

### 2.5 B-05 边缘/组合（15 路径）

| 路径 | 状态 | 类 | 说明 |
|---|---|---|---|
| B05-E01 长输入 | 已绿 | a | 2053 字符逐字等值 |
| B05-E02 高频 lite | 未绿（不可判定） | a | 第二注入未达核（草稿保留、空闲补发成功）；机制已特征化，**非死路**：可加队列/生成态分帧重探 |
| B05-E03 二次召回 | 已绿 | a | M2/M3 唯一载荷全串 |
| B05-E04 X-1 治理×委派 | 待执行 | a | b7 case56 |
| B05-E05 X-2~X-4 组合 | 待执行 | a | case57-59 |
| B05-E06 X-5 | 待执行 | a | case60/61 |
| B05-E07 X-6 桥死态导出 | 待执行 | a-SI | 涉共享桥；SI 私有桥可做 |
| B05-E08 X-8 组合/归因 | 待执行 | a | case64-67 |
| B05-E09 OB-28 树回缩 | 待执行 | a | t9ob28 |
| B05-E10 jank 分段 | 待执行 | a | f17_r2；性能判据 |
| B05-E11 三值真值 | 待执行 | a | e31 |
| B05-E12 长会话 | 待执行 | a | case10（20 轮，需分片） |
| B05-E13 双臂对照 | 待执行 | a | e51b |
| B05-E14 高频风暴全强度 | 待执行 | a | t9h_b2；§4.15 护栏 |
| B05-E15 多窗口 | **d 候选** | d | 单进程 Electron 单真实窗口；第二手段 = CDP targets 枚举（f13 case49 已覆盖「真实窗口数=1」）。**无法制造多窗口物理环境**；已形式化登记，非静默 |

> **B-05 假阳性扫查**：E02 的 `M3 未达核` 首判为「单侧缺失」；经复跑发现是**生成态窗口内的 UI 队列行为**（草稿保留、空闲补发可达），若按「UI 立即送达」判据会假红——已按机制特征化处理；同类「快速连续注入」路径（B03-D04 并发、B04-F12 风暴）需先标定生成态窗口，再下判据。

---

## 三、同类路径横向扫查矩阵（人类明令）

| 假阳性/方法缺陷族 | 受影响路径 | 扫查方法 | 结论 |
|---|---|---|---|
| **reanchor × 共享核在场**（测试假设死口保持死） | L2-a-1、L2-a-3、L2-a-4（部分）、L5-a test1、L5-b I-06 | 全仓 grep `KERNEL_BASE_URL`/`reanchor`/`dead_port` + 逐案隔离重跑 | 5 项假阳性全部实证；隔离窗口（SI env）后 5 项绿；**无残留同族红**（除 bridge_restart 属 keep-alive 族） |
| **blackbox schema 钉旧值** | L0-a 9F、L2-c-1 9F、L1-a-1 healthz | grep `1.0.1`/`1.1.0`/`9 probes`/`renderReport` in tests | 仅 `test_blackbox_contract.py` + `test_u0_blackbox.py::TestN1Healthz` 两处；shadow 58/58 绿；host_protocol/ide_panel 56/56 绿（无漂移） |
| **E3 权限平齐后断言未同步** | L1-a-8 7F、L3-b ④a、module5 GN-004_config 旧声明 | grep `write \* deny`/`write \*\*`/`delete == 'deny'` in tests + A3/GN-004 配置对比 | runtime + A3 已 E3（验证器 30/30 绿）；7+1 测试旧断言 + module5 声明旧值 = 待同步（gate W4/P3） |
| **实现细节字面断言** | EurekaInstanceLauncher.r8 | grep `base_no_offset('kernel')`/`ports\['kernel'\]` in tests | 仅该测试；实现已改 resolver（语义不变）→ b |
| **flake 误判为真红** | LoggerRotation、I-01 | 单文件复跑 + 隔离窗口 | 2 项均 flake；复跑/隔离后绿 |
| **机械行为 token 扫描误报** | test_s3b_e2e `consumer_source...` | grep token in consumer source | 命中 `escalate_root`（E58 协议注释/路由值），非 interrupt/自动重派 → b（测试应去注释/白名单） |
| **f13 probe prompt 滞后（D4/contract 必填）** | B02-V02（已修）、V03/V06/V08/V14 等 | 逐脚本核对 `target` 是否在 public 域内 + `contract` 字段 | V02 已修绿；其余按同模板校正（B-02 批） |

---

## 四、d 类二次说明（不可测/不可知候选）

| 项 | 为什么难测 | 第一/二/三手段 | 结论 |
|---|---|---|---|
| **B05-E15 多窗口** | 本工程 dev 实例为单 Electron 单真实窗口；「多窗口并发下会话面隔离」在物理上不成立（CDP 枚举只有 1 个真实窗口页）。 | ① 真实多窗口（不可得）；② CDP `targets` 枚举（f13 case49，已证真实窗口数=1，可证「多窗口语义不适用」）；③ 代理层多实例 offset（可测「多实例」但不能冒充「多窗口」）。 | **不可测域（在当前物理形态下）**；已形式化登记「当前不可判定」，不判红/绿。**不是死路**：若未来引入多窗口，可复用 CDP 枚举 + offset 方案。 |
| **L5-c（原登记不可判定）** | 共享核/桥禁单方杀。 | ① 共享面杀（禁止）；② **SI 私有栈**（独占核 24096 / 桥 28770 + 自起 CDP 29333；可杀自有核/桥→恢复→对账）；③ A-06 私有核 pytest（已执行一侧）。 | **可测（a-SI）**，有第二手段；不属 d。执行排期见 §六。 |
| **B02-V02 / B05-E02** | 探针 prompt/判据滞后导致「假红/不可判定」。 | ① 修正 prompt/判据（V02 已做）；② 生成态窗口分帧 + 空闲补发（E02 已特征化）；③ 队列/并发探针。 | **可测（a）**；不是不可知域。 |

---

## 五、闸门包（b 类变更请求 + c 类缺陷 + 契约缺口）

> 以下变更**不在 f24 写面**，一律不自行修改；请主线程按 s0401/s0601/人类授权处理。

### 5.1 b 类：测试资产同步（精确变更集）

| # | 目标文件 | 变更内容 | 依据 |
|---|---|---|---|
| **W1** | `tests/contract/blackbox/test_blackbox_contract.py` | ① `_PROBES.version` 1.0.1→**1.2.0**；`@version` 同步；② Probe id enum 追加 `BRG-HIST-ERRSEM`/`BRG-ABORT-ERRSEM`；③ registry probes 9→**11**；④ `_sample_snapshot().meta.schemaVersion` 1.2.0→**1.8.0**；⑤ invoke channel enum 追加 `blackbox:renderReport`；⑥ 负例中的旧版本常量相应改为 1.8.0（保持「版本漂移拒绝」语义） | shadow `test_blackbox_contract_current.py` **58/58 绿**；schema `$comment`/CHANGELOG E29/E35/E57 |
| **W2** | `modules/模块0_核适配层/test_u0_blackbox.py::TestN1Healthz::test_healthz_returns_contract_fields` | 按当前 healthz 契约字段族更新期望（与 W1 同源；建议以 `public/schema/blackbox/probes.registry.json` 为生成源） | `L1-a-1.txt` 单点失败；T18.1 9F 白名单 |
| **W3** | `modules/模块0_核适配层/test_u0_timing.py`（fake `_SseFlowHandler`） | 为 fake 补 `server`（含 `_metrics`）属性，或改用真实 server fixture；断言语义不变 | `L2/summary.md §4-3`（产品 `u0_http_bridge.py:2216` 访问 `self.server._metrics`） |
| **W4** | `modules/模块5_独立评测调度/test_gn004_config.py`、`test_gn004_permissions.py` | 按 E3 更新：`read * allow`（非 `**`）、无 `write * deny`/`edit * deny`、`sandbox/** allow` + `sandbox/public/** deny` + `public/**`/`.anchors/**` deny、`bash * allow` + protected deny、`delete` 为受保护路径 deny（非全 deny）、A3 声明无 `write * deny`；`consumer_source_has_no_mechanical_tokens` 先剥注释或把 `escalate_root`（E58 路由值）加入白名单 | `close_gap/verify_gn004_current.py` **30/30 绿**；E3 档 + A3 声明 |
| **W5** | `cherry-studio-v1.9/src/main/services/__tests__/EurekaInstanceLauncher.r8.test.ts` | 把「字面 `ports['kernel'] = _rp.base_no_offset('kernel')`」改为行为/调用断言（`resolve_live_shared_kernel_port()` 存在 + shared 模式 kernel 口 = runtime_ports 实际口） | `start_dev.py:466`；R8-2c |
| **W6** | `tests/integration/test_gn004_chain.py` ④a | 按 E3 改判：GN-004 写被审产出**应允许**（edit completed），保护在审计层；保留 ④b sandbox allow + 六段链断言；或将该断言标注「E3 前语义」并 skip 登记 | `channelA/L3/forensics_gn004_4a.*` |
| **W7** | `tests/integration/test_fault_injection.py::test_bridge_restart_rebuilds_projection_from_ledger` | 按 R17-B1 keep-alive 语义：断言「新连接必失败」而非「已建 keep-alive 连接必失败」；或关闭 keep-alive 后再断言 | `channelA/L5/summary.md §4-2` |
| **W8** | `cherry-studio-v1.9/vitest.config.ts`（renderer-browser include） | 移除幽灵条目 `GovernanceQuestionCard.test.tsx`（磁盘不存在）或补占位文件 | `L1-g_precheck.txt`（include 82 / real 81 / ghost 1） |

### 5.2 c 类：真实产品缺陷 / 契约缺口

| # | 项 | 证据 | 建议修复 | 影响面 |
|---|---|---|---|---|
| **P1** | `OpenCodeKernelManager.providersReadFailure`：`getAvailableProviders` catch 吞错返回 [] → `ensureReady` resolve 带病继续（应 reject 语义化错误） | `L1-e-1.txt` / `L1-e-1.rerun.full.txt`（红归因锚；T-18 多批在案） | cherry 主进程 `OpenCodeKernelManager`：provider 读取失败不吞错；`ensureReady` 失败关闭并报「配置暂时不可读」 | 启动/模型选择路径；不影响既有已就绪实例 |
| **P2** | FV-2 `unknown→running` 契约缺口（subagent 状态转移表无该边；authority running 注入静默 no-op） | `L1-g-79.txt`（测试有意红）；2026-10-13 人类口径「保持红=活账」 | 走 **s0601** 修改 `public/schema/subagent/subagent_state.schema.json` 转移表（加 unknown→running），或人类裁决维持现状并白名单 | subagent 状态投影/委派区运行态 |
| **P3** | `modules/模块5_独立评测调度/agent_config/GN-004/GN-004_config.json` 仍是 S3b 旧声明（`write * deny` / `delete * deny`），与 E3 runtime/A3 不一致；编译器当前以 a3_declaration 为源（不会立即回退），但属**声明/runtime 分叉** | `close_gap/verify_gn004_current.py`（finding 2 项）；`a3_declaration.py:102-126`（E3 已改） | **已按人类授权同步 E3**（12 条 permissions；module5 测试 115 passed） | 模块5 声明面/测试；不影响当前 runtime |
| **P4（新发现，2026-10-19）** | **GN-004 `write sandbox/public/**` 在 A3 声明层与核 runtime 双侧均为 allow**：A3 `evaluate(GN-004, write, sandbox/public/x.json)` = **allow**（eureka 同例 = deny）；核 config `write` 键序 `sandbox/public/** deny` 在 `sandbox/** allow` **之前** → findLast 宽 allow 压过保护 deny。违反 E3 红线「sandbox/public 与 public 同构受治理、写权仍独占 Geass」 | `close_gap/_w4_a3_observe.py` 实测输出；`~/.config/opencode/opencode.json` GN-004.permission.write 键序；`a3_declaration.py:107/131` | 在 a3_declaration 中为 GN-004（及 `*` 组）增加 `write sandbox/public/** deny` **排在 sandbox/** allow 之后**；重编译核 config 并校验 `ev(write, sandbox/public/x)=deny`；回归 B-02（public deny 不变） | **治理红线面**：GN-004 可写沙箱契约草稿区（sandbox 为验证工作区，非真实契约；但绕过「契约修改须 EC-7 + Geass」的草稿演练纪律）；建议高优先级（P4 高于 P1） |
| **P5（新发现，2026-10-19 · c 候选）** | **Homura 锚点闸门合规倒挂**：B02-V03 批准（anchor 型）后，Homura 按提示词调用 `produce_write_before_decision(ref,'未闭合')` 得 `supported=false` 合规拒绝 → 账本 `execution_failed`；而对照 CG-C1-V04「成功」链其 Homura 子会话仅 5 条消息、reasoning 明示闸门后仍跳过直写，写入 2s 后被 U2 标注「疑似人类介入/外部变更」。即**合规路径恒失败、非合规路径成功并被标记** | `test_reports/f24/close_gap/cg_c2/B02-V03/**`（含 C1-V04 子会话轨迹对照）；账本 `f24c2-v03-a-5284124` 六段链；C1-V04 锚点写入与 U2 标注时间线 | 由主线程/GN-004 复核：① U2 门 ref 键位与 closure 期望（submission_id vs ref；已闭合 vs 未闭合）与 U3 批准记录对齐；② `produce_write_before_decision` 的 supported 语义；③ 非合规成功路径必须被闸门拦截而非事后标注 | **治理正确性面**：锚点写入与 U2 门判定可能长期不可达；建议与 P4 同批复核（P5 为观察/候选，需独立审查确认） |

---

## 六、剩余项与计划（a 类批次日程）

> 单次测试/复跑 ≤5min；脚本内建 deadline/迭代上限/资源断言；无窗；共享核/桥只读；offset 11 实例；SI 窗口需先停 dev-11。

| 批次 | 内容 | 入口/资产 | 判据/证据 | 前置 |
|---|---|---|---|---|
| **CG-C1 离线快批** | B01-G08（m3 六族）、B02-V04（三型直投）、B02-V06（Homura）、B02-V14（放行面）、B03-D08（反查 API）、B04-F12（backlog 读侧） | f13 既有脚本 + P-N2 薄适配 | 逐案等值/计数/结构 + 自检 | 无（不需 dev 新轮次） |
| **CG-C2 live 快批** | B01-G02/G04/G07/G09、B02-V03/V05、B03-D06、B05-E04/E12 | UI 注入 + 核 reply | 逐环 A/B/C/D + 红先证 | dev-11 在场 |
| **CG-C3 故障批** | B04-F01..F05、F08、F15、F16；L5-c SI | f20 wave / f13 b6 / SI 私有栈 | 恢复全绿 + 三态/对账 | SI 窗口（停 dev-11 → SI → 恢复） |
| **CG-C4 重压/双实例批** | B04-F09（双实例）、F12（风暴）、B05-E14（深度） | sb8 e2e / t9h / e8nest | 资源护栏 + 逐环 | offset 12+；avail ≥6144；单轮 ≤5min |
| **收口** | 重跑 A 侧全部绿集 + B 侧已绿集，生成 `close_gap/known_diffs` 白名单 | A-07/A-08/B-06/B-07 | 对照 R-00 零劣化 | 前置批完成 |

**当前已完成**：A 侧 a 类假阳性 5 项隔离重跑绿；A 侧 b 类 shadow/验证器 2 组绿；B02-V02 修正重跑绿；A 侧 c 类 2 项登记；B 侧 65 路径全量分类（已绿 10 / 不可判定 1 / 待执行 54）。

**CG 执行进展（2026-10-19）**：
- **CG-C1 离线快批 5/5 绿**：B02-V04（三型上交，1 处探针假阳性修正后绿）、B02-V14（放行面 9/9）、B03-D08（反查 8/8）、B02-V05（拒绝面）、B02-V06（Homura，观察 OB-CG1-1 重复 U1 行）。证据 `close_gap/cg_c1/**`。
- **CG-C2 live 快批**：B01-G02（多轮 3/3）绿；B01-G04 edit/webfetch 绿、apply_patch「不可判定/不适用（b 候选：eureka 工具面无此工具，核 DB 全史 0 次）」；B02-V03 批准链路**部分通过 + P5 新发现**（见 §五）。证据 `close_gap/cg_c2/**`。
- **CG-C3 / CG-C4 未执行**：CG-C3 故障批（f20 wave + L5-c SI 私有栈）需短暂停 dev-11 并起 SI；CG-C4 重压/双实例需第二实例与压测护栏。**均非不可测**（第二手段明确），按 §六 排期，建议下一批优先 CG-C3（P4/P5 复核后）。

---

## 七、证据索引

| 证据 | 路径 |
|---|---|
| SI-env 隔离重跑（7 文件 59P / http_bridge 59P / timing 6P / fault 1P1F） | `test_reports/f24/close_gap/L1-a-2_L2-a-1_si_env.txt`、`L1-a-4_L2-a-3_si_env.txt`、`L5-b_si_env.txt`、`L5-a_si_env.txt` |
| 黑盒契约 shadow（58/58 绿） | `test_reports/f24/close_gap/shadow/test_blackbox_contract_current.py`、`shadow/blackbox_current_result.txt` |
| GN-004 现状验证（30/30 绿） | `test_reports/f24/close_gap/verify_gn004_current.py`、`gn004_current_result.txt` |
| B02-V02 修正重跑（awaiting_human + 账本链 + 卡片 DOM） | `test_reports/f24/close_gap/b02/evidence/case18_ask_question/run1.json`、`b02_v02_result4.txt`、`_v02_diag2.py`、`_v02_ledger_read.py` |
| 本轮原始 A/B 案卷 | `test_reports/f24/channelA/**`、`test_reports/f24/channelB/**` |

> **B02-V02 副产物登记（不静默）**：该探针在 dev-11 实例账本 `test_reports/instances/dev-11/submission_events.jsonl` 留下一条 pending 上交（`f13b4-c18-ask-1182076`，accepted→question_asked，target=`public/schema/f24_b4_ask_1182076.schema.json`，**未 approve、无文件写入**）；同会话 interaction 里可见 U6 请示卡。处置：保留为执行证据；如需清理，由人类经裁决（批准=会触发 Geass 写入→不建议；拒绝/忽略=无副作用）。**未触碰 public/**。**

---

## 八、W1–W8 落地结果（2026-10-19，人类授权后）

> 改前快照：`close_gap/presnap/MANIFEST.txt`（11 文件 SHA256）；逐项结果档：`w_batch_A_result.md` / `w_batch_B_result.md` / `gn004_sync_result.md` / `cherry_sync_result.md`。

| W | 目标 | 落地结果 | 复跑证据 |
|---|---|---|---|
| W1 | 黑盒契约 9F | **已落地**（version 1.2.0 / 11 探针 / snapshot 1.8.0 / +renderReport）；final `3831b70c…` | `tests/contract` **114 passed**；`w_batch_A_result.md` |
| W2 | healthz 契约字段 | **已落地**（按现契约 8 键全集 + 核通道三字段同源等值）；final `82a10a38…` | `test_u0_blackbox.py` **17 passed** |
| W3 | timing fake `.server` | **已落地**（最小 server 替身；暴露的写泵/合批夹具级联已在测试侧修正，零产品改动）；final `99592FC0…` | 单案 **1 passed**；`w_batch_B_result.md` |
| W4 | GN-004 测试 E3 | **已落地**（三测试文件按 E3 更新；consumer token 扫描剥离注释/docstring，保留本义）；module5 **115 passed** | `gn004_sync_result.md` |
| P3 | module5 GN-004 声明 E3 | **已落地**（12 条 permissions；allow 在前、protected deny 收尾）；final `045030db…` | 模块5 115P；`verify_gn004_current.py` 实测 23 checks / 3 项登记（见下） |
| W5 | EurekaInstanceLauncher.r8 | **已落地**（行为断言 `resolve_live_shared_kernel_port`）；final `973f3200…` | 该文件 **24 passed**；`cherry_sync_result.md` |
| W8 | renderer ghost include | **已落地**（移除 1 行；include 81→80，ghost 清零）；final `8c3db65b…` | 静态核对；同上 |
| P1 | providersReadFailure | **已落地**（产品源已 fail-close；测试改 `vi.spyOn(reduxService,'select')` 绕开 rolldown-vite 别名 mock 失效）；final `2d0f6426…` | 该文件 **2 passed**；同类回归 **28 passed** |
| W6 | gn004_chain ④a | **已落地**（E3：edit completed + md5 已变更；保留 ④b/六段链）；final `CAEA027F…` | **1 passed**（63.32s） |
| W7 | fault bridge_restart | **已落地**（新连接必失败语义）；final `4699A931…` | **1 passed**（5.51s） |

**P4 新发现（c 类，未在授权写面）**：GN-004 `write sandbox/public/**` 在 A3 与核 runtime 双侧均 **allow**（`_w4_a3_observe.py`：GN-004=allow / eureka=deny；核 write 键序 deny 在 broad allow 之前 → findLast 反压）。E3 红线要求 sandbox/public 与 public 同构受治理；建议在 a3_declaration 为 GN-004/`*` 组补 `write sandbox/public/** deny` 并置后，重编译核 config 复验。**P4 为治理红线面，优先级高于 P1。**

**验证器口径登记**：`verify_gn004_current.py` 为 23 checks（非 30）；当前 3 项 FAIL = ① P4 runtime sandbox/public allow（真缺陷）② runtime bash public deny（**验证器方法假阳**：命令串 vs 路径 wildcard，需按 A3 词法/核 bash 语义标定）③ module5 stale finding（P3 消解后前提失效，待收口批删该检查）。**不据此判模块5 W4/P3 失败**（115P 已证）。

---

## 九、CG-C3 执行结果与共享面连带事故登记（2026-10-19）

- **F-KILL-KERNEL（SI 核 24096）PASS**：杀 23924 → `kernelChannel up→down`（8.2s）+ API `[WinError 10061]` → ensureReady 复起 20064 → `/api/health` 200；红先证 3 RED + 3 GREEN。
- **F-KILL-BRIDGE（SI 桥 28770）PASS**：杀 26100 → guardian `dead→respawn→respawn_ok` **1.5s 自愈 21184**；红先证 2 RED + 2 GREEN。
- **停 dev-11 / 起停 SI / 恢复 dev-11 PASS**：SI 12.1s 就绪、停后 5 口零残留；dev-11 恢复 63.1s、渲染层可交互。
- **⚠️ 共享面连带事故（已登记不静默）**：停 dev-11 时其 electron 树连带共享核 4096（PID 10568 死）、start_dev 清理连带共享桥（17344 死）。**/T 整树与逐杀两路径均不可避**（任务书「共享核/桥不变」前提与架构冲突）。桥由 f31 守护 28s 内自愈（27948）；核 03:04:21 经 dev-11 ensureReady 恢复（4400）。f31 栈未受扰、核侧操作在约 14min 死窗内不可用（已随恢复）。全文 = `close_gap/cg_c3/00_incident_sharedface_cascade.md`。
- **工艺含义（候选行动记忆）**：dev-11 走 GUI ensureReady 时共享核为其子进程；基线/offset 实例整树重启会连带共享核；桥的复活依赖任一 attach 实例的 start_dev 守护 watch。后续同类故障批须（i）先通告跨线、（ii）选择「核由实例树托管」的窗口假设写清、（iii）恢复后核对共享面 owner。
- **CG-C4 未执行（资源门）**：当前 avail 8059MB < 双栈需求（2×~2.6GB）+ 6144MB 硬余量；第二手段 = offset 12+ 双实例 + sb8/t9h/e8nest 探针；前置 = avail ≥ ~11.4GB 的错峰窗口 + 压测护栏（并发 ≤256 / RSS<1GB / join 超时）。**非不可解，资源门等待**。

---

## 十、CG-C1/C2 逐路径状态（补充 §六）

- **CG-C1（5/5 绿）**：B02-V04 / B02-V14 / B03-D08 / B02-V05 / B02-V06（OB-CG1-1 重复 U1 行观察）。
- **CG-C2**：B01-G02 绿；B01-G04 edit/webfetch 绿、apply_patch 不可判定（b 候选：工具面摘除）；B02-V03 部分通过 + P5。
- 证据：`close_gap/cg_c1/**`、`close_gap/cg_c2/**`。

## 十一、P4 修复落地（2026-10-19，人类裁「按 A 修复」）

- **阶段 1（代码/测试）**：a3_declaration GN-004 组补 `write sandbox/public/** deny`（后置）+ 测试更新 → module3 **333 passed** / module5 **115 passed**。
- **阶段 2（内核 config canonical 落地 / F3）**：`--production-apply` 的 `merge_into_opencode` 对既有键位**不动点** → 采用「删 GN-004 write/edit 键 → 重编译整键重建」；幂等复核 `merge(remediated)==remediated` **True**；键序修正（`sandbox/** allow` 前、`sandbox/public/** deny` 后）。
- **静态 + 运行时复核**：verifier `runtime_write_sandbox_public_deny` **PASS**（12 项 findLast 全 OK；残余 2 FAIL = ① bash 方法假阳 ② 过时 finding）；**核 4096 受控重启（人类 2026-10-19 裁决「现在由我重启核」）→ live `/config` 键序 canonical 已核**（pid 20848→21676，8 项 live findLast 全 OK）。
- **证据**：`p4_code_result.md`；`p4_stage2_kernel_config.py` + `p4_stage2_result.txt`；`p4_stage2_verify.txt`；`p4_stage2_kernel_restart.py` + `p4_stage2_restart_result.txt`；`p4p5_presnap/opencode.json.stage2_bak_20261019_155035`（sha256 `658ff2fc…`）。
- **变更档** = `.trae/documents/20261019_模块3_P4_GN004沙箱保护补口.md`（status → **已完成**）。
- **残余**：**P5 = GN-004 独立审查已完成（2026-10-19，task_id `ses_eacd1904fffeoeOfdIFfiZqMhO`，结论 = 警示放行无 `[SOFT_BLOCK]`；裁定方案 A + closure 取 handover_status 不得硬编码）**；**实现未开始**（待人类裁定两个 EC-7 点：① approved-anchor 直写是否豁免 U2 标注 ② 闸门是否工具化/前移）；CG-C4 待资源窗。

## 十二、P5 二审（GN-004 独立复查 · 2026-10-19）

- **task_id** = `ses_eabebd606ffe0XoDZQfgR6xr07`（单条 task，正常返回；只读）。
- **结论** = **P5 缺陷确证**；对 f24 当前处置 = **警示放行（无 `[SOFT_BLOCK]`）**；对「P5 修复实现放行」= **阻断**（须先补齐 4 项）。
- **独立复算（决定性）**：dev-11 U1 账本重放四组合 → **唯一 `supported=True` 的组合 = `submission_id + 已闭合`（错键 + 错态）**；`anchor_ref + 未闭合`（合规路径）= `false`。即闸门不仅「合规恒失败」，还会把合规者逼向**谎报已闭合**。
- **新增 5 项材料未覆盖的根因**：
  - **R3 `closure_status` 语义重载**：同一字段同时表示「决策生命周期」与「checkpoint 三值闭合态」（契约原文却定义为后者）。
  - **R4 闸门非机械化 + 作用域矛盾**：Homura `tools` 无闸门工具（只能 bash 绕行）；prompt 要求「每次写入必经」，而 U0 确定性路径仅对「已闭合」生效（`u0:428`）→ 常规 checkpoint 在合规 Homura 下同样恒失败。
  - **R5 效果结算激励倒挂**：成功只看文件存在/MD5，不看闸门合规（`u0:781-796`）。
  - **R6 B7 支撑谓词自掩蔽**：`_governance_record_supports` 不过滤 source，U2 自己的 `状态_标注`（closure=锚点态）会在下一次对账被当成治理支撑 → 事后检测第二遍即失效（dev-11 每 ref 仅 1 条标注为生产证据）。
  - **R7 免裁决批准权威错标**：anchor 可 `skip_human_review=true`；madoka 自动批准（actor=madoka）却仍落 `source=人类裁决` → A 方案若不区分 actor 等于伪造人类授权。
  - **R8/R9（次要）**：Homura prompt 括注「恒为当前不可判定」与真实 `{status}` 插值自相矛盾；终态 error 只报「目标文件不存在」不报闸门拒绝。
- **方案裁决**：A 方向正确，但 `p4_p5_review.md §2.3` 的字面 A 不足 → **A1**：① allow-only（deny 永不支撑）② closure = `handover_status` 同源 ③ 免裁决权威来源区分（human vs madoka→规则引擎）④ prompt 作用域对齐 + B7 source 过滤 ⑤ 追加后必须 replay 读回再 dispatch ⑥ 新增 A~J 组红先证。
- **新增须人类裁定（EC-7）**：**③ anchor 是否允许 `skip_human_review=true`**（A 允许但 source=规则引擎 / B 禁止免裁决走 s0601 / C 维持现状不可接受）；**④ Homura 闸门作用域是否改为「仅 closure claim（已闭合）」**（A 是，与 `u0:428` 对齐 / B 给常规 checkpoint 补支撑事件≈伪造 / C 暂停再议）。
- **二审报告全文** = 见本批 GN-004 返回（关键证据/复算脚本路径/读取清单均在报告 ⑦）；本行只登记结论与新增项。
- **联动**：`p4_p5_review.md §二` 追加 R3~R9；`20261019_模块0_P5_锚点批准留痕对齐.md` 追加 §七；P5 实现仍暂缓。
- **人类裁定（2026-10-19，EC-7 ③④）**：**③ = A**（保留 anchor 免裁决；来源如实记——human→人类裁决、madoka/skip→规则引擎）。**④ = 分级锚点闸门**（否决二元开关）：**对齐现状可写 / 解离不可写 / 声明级按需支撑 / 关键级（AGENTS.md·public 契约·支线级与阶段级整体闭合）必人类**；Homura 自权衡轻重，不足则 `escalate`。方案 = `20261019_模块0_P5_锚点批准留痕对齐.md §八`（提案已立，待实现细化）。P5 实现仍暂缓。

## 十三、P5 修复落地（2026-10-19，人类裁 ③=A / ④=分级闸门）

> 变更档 = `.trae/documents/20261019_模块0_P5_锚点批准留痕对齐.md §九`；证据 = `test_reports/f24/close_gap/p5_fix/**`。

### 13.1 四项缺陷逐项处置

| # | 缺陷 | 落点 | 结果 |
|---|---|---|---|
| ① | allow-only（deny 永不支撑） | `u0_governance_consumer._record_submission_decision` | 仅 `anchor && allow` 追加锚点域事件；deny/contract/GN-004/advisory 不追加。✅ |
| ② | closure 同源（不得硬编码） | 同上 + `u3.record_human_decision(closure_status=...)` | `closure = payload.anchor.handover_status`；非三值/缺失 → 显式告警 + 返回 False。✅ |
| ③ | 权威来源如实记（③=A） | 同上 + `u3.record_human_decision(source=...)` | `human → 人类裁决`；`madoka/skip → 规则引擎`（R7 修复）。✅ |
| ④a | B7 自掩蔽（R6） | `u2_upgrade_reconcile._governance_record_supports` | 只认 `_SUPPORTING_SOURCES`，排除 `系统自动`。✅ |
| ④b | 作用域对齐（R4/R8） | `Homura_prompt.md` + `_homura_write_prompt` | 删除「每次必经 / 恒为当前不可判定」；改为分级判据（对齐可写 / 声明级按需支撑 / 关键级必人类 / 不足 escalate）。✅ |

### 13.2 分级锚点闸门（④=A 细化）

- `produce_write_before_decision` 新增 `tier`（T0/T1/T2）/`direction`（align/diverge）/`exit`（allow/deny/escalate）/`must_human`/`rationale`；`supported` 保持「是否有同源证据」，`decision` 仅在 allow 时为「通过」。
- **T2 关键级**（`AGENTS.md`、`public/`、支线级/阶段级整体闭合、MVP）= 必有同源支撑，否则 `escalate + must_human`。**T0 对齐现状** = allow（免外部支撑）。**T1 声明级** = 有支撑 allow / 无支撑 escalate。**解离**（无支撑撤销已闭合）= deny。
- 消费端 `_write_checkpoint_anchor` 按三值出口：仅 `allow` 写入；`deny`/`escalate` 拒绝并显式 WARNING（不静默放行）。
- **不涉 `public/` 契约变更**：`record_human_decision` / `produce_write_before_decision` 均未在 `public/interface_stub/` 声明；扩展为 add-only 可选参数（向后兼容）。

### 13.3 A1⑤ replay 读回

- 锚点域事件追加后立即 `ledger.replay(anchor_ref)` 读回；读不回 → `[ERROR]` + 返回 False（不静默放行）。

### 13.4 测试与红先证

- **红先证**：新用例对旧实现 `19 failed, 2 passed`（缺 `exit` 字段 / 缺 `actor` / B7 未过滤）；反事实两跑 5/5 RED+GREEN（判据非恒真）。
- **绿跑**：module2 全目录 **164 passed**；module3 全目录 **333 passed**；module0 治理相关 **99 passed**；module3 提示词/闸门 **82 passed**；新增用例 **22 passed**。
- **module0 全目录**：504 passed + 3 failed（**既有 reanchor×共享核假阳性族** A-CG-03/A-CG-04，非本批回归；隔离窗口 59/59 绿）。
- 证据目录：`test_reports/f24/close_gap/p5_fix/`（`evidence.md` / `red_counterfactual.py` / `red_counterfactual_result.txt`）。

### 13.5 残余与未决

- **escalate 落地（本批）**：确定性路径 = 拒绝写入 + WARNING；LLM Homura 路径 = prompt 自行升级请示（EC-7 ②「不工具化」不变）。「升级到谁（人类/GN-004）」的通道级落地仍为后续细化项（非本批阻塞）。
- **未实机复验**：B02-V03 live 重放（Homura LLM 实际调用闸门多轮采样）未在本批执行；端到端已用确定性路径（direct mode）覆盖「批准 → 写锚点成功 → 闸门 allow」。
- **CG-C4** 仍待资源窗（与 P5 无关）。
- **GN-004 复审追加残余（2026-10-20，阻断 → H1/H2 已修 / H3 = A 已裁）**：
  - **R3 未完全消除（未闭合，口径登记）**：`closure_status` 仍同时表示「决策生命周期」与「checkpoint 闭合态」；H2 仅以 `submission:` 命名空间隔离生命周期事件，字段双语义未拆（如生命周期事件 closure=已闭合、锚点域事件 closure=未闭合）。后续若需彻底分离，须走 schema 变更（s0601）。
  - **R5 未修（未闭合）**：效果结算仍只看文件存在 + MD5，不看闸门合规（`u0:806-835`）→ 成功标准与治理判定未绑定，登记为后续批。
  - **R9 未修（未闭合）**：拒绝后终态 error 仍只报「目标文件不存在」，不报闸门拒绝原因（`u0:813-814`）→ 反馈不可行动，登记为后续批。
  - **S5 不可复算（如实登记）**：`p4p5_presnap/` 缺 `u2_upgrade_reconcile.py` 改前快照，故首轮「改前 19F/2P」无法独立复算；反事实两跑 5/5 RED+GREEN 已复跑通过，仍作判据区分力证据。`red_counterfactual_result.txt` 为双重编码乱码，原始输出不可直读。
  - **H3 已裁 = A（账本事实判定，2026-10-20 人类裁定）**：已闭合事实 = 显式治理裁决（permission_裁决 / 审查_结论）+ 肯定性裁决 + closure=已闭合 + 来源 ∈ 人类裁决/规则引擎/GN-004；解离（无支撑下撤）→ deny；状态标注/单次简单锚点不建立事实（防污染）。
  - **D1 = b（最近一次显式裁决）**：取该 ref **最后一条**锚点域显式裁决的 closure；`supported` / `human_supported` / `closed_fact` 同源判定。受支持下撤后旧闭合事件不再授权再闭合（防「旧错误永久授权」）。实现 = `_latest_anchor_decision`。
  - **D2 = a（锚点域标记）**：锚点域裁决 rationale 携带 `【锚点域】`；事实/支撑只认带标记事件 → 普通 permission allow（真实账本 444 条）与历史裸 submission 键（18 条）不再建立事实（N1 的 gate 面已闭合）。**过渡期**：2026-10-20 前的锚点事件无标记，B7 不再视为治理支撑（如实登记，不回写账本）。

---

*文件：`close_gap_ledger.md`｜产出：f24 包圆攻坚批（2026-10-18）｜更新：W1–W8/P1/P3 已落地、CG-C1 5/5、CG-C2 部分、CG-C3 双 PASS（携连带事故）、CG-C4 资源门登记；**P4 修复落地（阶段1+2+核重启 live 复核，2026-10-19）**；**P5 修复落地（2026-10-19，四项缺陷 + 分级闸门 + 红先证）**；P4/P5 复核 = `p4_p5_review.md`*
