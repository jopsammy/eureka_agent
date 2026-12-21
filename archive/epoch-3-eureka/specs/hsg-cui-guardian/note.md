# hsg-cui-guardian · note（三段交接）

## 一、工程过程
1. 读输入：`AGENTS.md`、`rules-5/6/7-a/7-b`、`guardian_config.py`、`kernel_guardian.py`、`u0_kernel_standalone.py`、`u0_cui_producer.py`、`u0_cui_producer_watchdog.py`、HSG `ui/serve.py`、`start_dev.py`（HSG/CUI/清理段）、`u0_gb2_endpoints.py`、`u0_bridge_standalone.py`。
2. 判定：组级契约=通用守护引擎接口；两 ward 为独立叶（文件/测试不相交），引擎冻结后并行。
3. 产出：变更档 + 四锚；WP1 配置；WP2 引擎；派两眼；WP4 集成；WP5 测试。

## 二、交接状态
- 当前断面：组级交付完成（引擎 + 两叶 + 集成 + 测试 + 真实冒烟）。
- 三值：
  - 单元 hsg-cui-guardian（组级交付）= **已闭合**（本层自检证据齐备）
  - 整体/最终验收 = **未闭合**（待主线程/人类；本层不越级宣称闭合）
  - WP1/WP2/WP3/WP4/WP5 = 已闭合（组级）
- 未闭合项：
  1. 已运行共享桥 CUI env 不即时收敛（accepted residual；需协同重启桥）。
  2. f48 close-all 协同点：本任务保证核死→守护死；close-all 必须最终杀核（f48 负责）。
  3. 真实全栈（Cherry/electron）活测未跑（资源/窗口；本层只做隔离真实进程冒烟）。
- 未决风险：Job Object 在特殊宿主 job 下可能 Assign 失败 → 已降级 parent-pid 并显式事件。

## 三、最终结果
- 产出物：
  - `modules/模块0_核适配层/u0_aux_guardian.py`（引擎）
  - `modules/模块0_核适配层/u0_hsg_standalone.py` / `u0_cui_standalone.py`（两叶）
  - `modules/模块0_核适配层/u0_parent_watchdog.py`（ward 侧无孤儿兜底）
  - `guardian_config.py` / `serve.py` / `u0_cui_producer.py` / `u0_gb2_endpoints.py` / `u0_bridge_standalone.py` / `start_dev.py`（集成）
  - 测试 4 个文件 + 红先证 + 真实冒烟脚本（`test_reports/hsg_cui_guardian/`）
- 验证结论：
  - 单测 43 passed（引擎 14 + HSG 14 + CUI 15）+ 集成 7 passed；
  - 受影响回归：gb2/config/bridge standalone/kernel guardian/bridge files/CUI 共全绿；
  - 红先证 FC1/FC2 RED+GREEN 成立；
  - 真实进程冒烟：A 随核退出 PASS、B 无孤儿 PASS（orphan=job_object）。
- 接续入口：主线程验收；f48 收口时确认「close-all 最终杀核」；共享桥合法重启时收敛 CUI env。

## 四、认知分区
- 阅读记录：见过程。
- 诊断草稿：引擎接口先冻结，叶按接口适配；start_dev 保留旧函数 + legacy 开关降风险。
- 审查记录：待 GN-004。
- 终态处理：未到终态。

## 五、降级声明
- 无（未降级）。

## 六、失败回退点
| 触发 | 回退点 |
|---|---|
| 叶与引擎接口不兼容 | WP2 冻结接口 |
| 集成异常 | `EUREKA_HSG_LEGACY_SPAWN=1` / `EUREKA_CUI_LEGACY_SPAWN=1` |

## 七、证据落点
| 内容 | 主落点 | 第二落点 |
|---|---|---|
| 单测 | `test_u0_aux_guardian.py` 等 | 本 note |
| 两跑记录 | 本 note §八 | 变更档 |

## 八、两跑记录 / 冒烟证据
| 判据 | RED（反事实） | GREEN（正向） | 产物 |
|---|---|---|---|
| FC1 核死→杀 ward+退 | 禁用 `_kernel_dead` → AssertionError | 真实行为通过 | `red_first_probe.py` |
| FC2 预算耗尽→restart_exhausted | 禁用 `_exhaust` → AssertionError | 真实行为通过 | `red_first_probe.py` |
| 回归：CUI 三参数（baseline/seed/report） | 篡改 seed/report 值 → AssertionError | 真实行为通过 | `red_first_cui_params.py` |
| 加固 #1 CUI 孙进程 reap | `reap_orphan_children` 置空 → AssertionError | 真实行为通过 | `red_first_hardening.py` |
| 加固 #2 suspend→assign→resume | `_bind_job` 强制 False → AssertionError | 真实行为通过 | `red_first_hardening.py` |
| 加固 #3 stop_flow ward 身份 | `looks_like_ward` 强制 True → AssertionError | 真实行为通过 | `red_first_hardening.py` |
| 加固 #4 核身份 fail-closed | `kernel_identity_ok` 强制 True → AssertionError | 真实行为通过 | `red_first_hardening.py` |
| 红队 S5 lease 换口 | 禁用 lease 复读（`if True`）→ repro_5 VULNERABLE | 恢复 → SAFE | `red_first_redteam.py` |
| 红队 S8 孙进程孤儿 | 禁用 `_kill_descendants` → repro_8 VULNERABLE | 恢复 → SAFE | `red_first_redteam.py` |
| 红队 S9 POSIX detached | 移除 `start_new_session` → static False | 恢复 → static True | `red_first_redteam.py` |
| 红队 S1b 产品层 learner | 禁用 `start_learner_parent_watchdog()` → repro VULNERABLE | 恢复 → SAFE(learner_watchdog) | `red_first_redteam.py` |

真实进程冒烟（隔离端口/临时目录，未触共享核/桥）：
```
=== smoke results (4.5s) ===
A(follow-kernel): PASS | case A: kernel_dead -> guard exit + ward dead (20752)
B(no-orphan):     PASS | case B: guardian killed -> ward dead (orphan=job_object)
```
脚本：`test_reports/hsg_cui_guardian/smoke_live.py`（fake kernel + 真实 AuxGuardian + 真实 Job Object + 真实子进程 ward）。

### 测试计数（组级自检）
- 引擎 14 + HSG 14 + CUI 15 + 集成 7 = 50 passed（新增）。
- 受影响回归：gb2/config/bridge standalone(+detach)/kernel guardian/bridge files/CUI watchdog/W76/W81 全绿（分开跑）。
- 预存非回归：`test_bridge_guardian_config`（reload）与 `test_u0_bridge_standalone_detach` 同会话的 import-identity 断言失败，属既有测试隔离脆性，与本次改动无关（两者分开跑均绿）。

## 2026-12-10 · program-level 闭合（人类授权；残余视作通过）

> 依据：人类 2026-12-10「锚点净化；除黄金基线/宣发外全部支线闭合；进入人类活测座签」。
> 原三值：`组级已闭合（待主线程/人类最终验收）`；残余：见 `note.md` / `checklist.md`（原残余原值保留，不删除）。
> 活动态不再；复开 = 新立小 task，不续旧锚。

## 2026-12-19 闭合对齐（人类指令）

> 人类指令（2026-12-19）：「至今所有支线只剩下打包编译，以及黄金基线两条支线未完成，余已经全部完成。令所有除了这两个以外的支线都闭合。包括人类活测座签装修也已经完成」。
> 状态对齐：旧三值 `组级已闭合（待主线程/人类最终验收）` → `已闭合`；残余按人类 2026-12-10/2026-12-19 口径视为 accepted，不再作为活动支线。
