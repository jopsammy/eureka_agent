# hsg-cui-guardian · 证据面（checklist.md）

## 一、闭合判据 ↔ 工作包 ↔ 独立证据映射
| 判据 | 承载工作包 | 独立证据 | 复算命令/方式 |
|---|---|---|---|
| FC1 | WP2 | `test_u0_aux_guardian.py` 核死断言 | `pytest test_u0_aux_guardian.py -k kernel_dead` |
| FC2 | WP2 | 重启/熔断断言 | `pytest ... -k restart` |
| FC3 | WP2 | adopt 断言 | `pytest ... -k adopt` |
| FC4 | WP2 | 单实例锁断言 | `pytest ... -k lock` |
| FC5 | WP2/WP4 | 无孤儿路径断言 | `pytest ... -k orphan` |
| FC6 | WP3-HSG | HSG 单测 | `pytest test_u0_hsg_standalone.py` |
| FC7 | WP3-CUI | CUI 单测（含 baseline/seed/report 三参数 + 缺省 sandbox） | `pytest test_u0_cui_standalone.py` |
| FC7b | WP3-CUI | 旧 `_spawn_cui_producer` 全参对齐（11 参数）+ `EUREKA_CUI_BASELINE_PREFIXES=a;b` 透传 | `test_u0_cui_standalone.py` + `test_hsg_cui_guardian_integration.py` + `red_first_cui_params.py` |
| FC8 | WP4 | start_dev 断言 | 静态断言/回归 |
| FC9 | WP4 | gb2 回落断言 | `pytest test_u0_gb2_endpoints.py -k data_dir` |
| FC10 | 全部 | 红先证两跑记录 | note.md §两跑记录 |
| FC11 | Cherry aux | EurekaAuxServices 委托守护（launcher argv / 共享 data dir / dispose no-kill / madoka 门控 / `--kernel-url`） | `EurekaAuxServices.test.ts`（vitest 10 passed + RED 5 failed 变异） |
| FC12 | 加固#1 | CUI 孙进程无孤儿（ward 重启 / guardian 被杀 / 核死三路） | `test_h1_*` + `smoke_cui_grandchild.py` 三路 PASS |
| FC13 | 加固#2 | CREATE_SUSPENDED → assign → resume；失败降级 parent-pid | `test_h2_*`（3） |
| FC14 | 加固#3 | stop_flow ward 身份校验不匹配不杀 | `test_h3_*` |
| FC15 | 加固#4 | 核身份 fail-closed（外部 200 → 不健康） | `test_h4_*`（3） |
| FC16 | 加固#5 | legacy lease 口变更刷新 base | `test_h5_*` |
| FC17 | 加固#6 | wait_ready 未就绪 → already_running | `test_h6_*` |
| FC18 | 红队S5 | legacy lease 换口误杀（每 poll + 首次 miss 强制复读） | `test_s5_*` + `repro_5` SAFE + `red_first_redteam.py` |
| FC19 | 红队S8 | Job 不可用孙进程无孤儿（watchdog cleanup + 递归子进程 kill） | `test_u0_parent_watchdog.py` + `repro_8` SAFE + `smoke_cui_grandchild` no-job PASS |
| FC20 | 红队S9 | POSIX detached `start_new_session=True` | `test_s9_*` + `static_audit` uses_setsid=true（runtime UNDECIDABLE） |
| FC21 | 红队S1b | **产品层** learner 侧父死看门狗（真实 `ProcessLearner` 硬杀父后退出）；**语言层**裸 mp daemon 为事实性 VULNERABLE | `test_learner_parent_watchdog.py` + `repro_1b_learner_real.py` SAFE(learner_watchdog) + `red_first_redteam.py` S1b_real |
| FC22 | F44-E 桥守护 | packaged 桥有界退避重启（1/2/4/8s、1h≤5、稳定 60s 归零、stop/外部/运行时缺失不重启、耗尽显式 ERROR）；**will-quit 先 `bridgeProcessManager.stop()` 取消重启循环（防孤儿桥）** | `BridgeProcessManager.test.ts` 9 passed + `red_first_bridge_supervisor.py` RED+GREEN |
| FC23 | F44-E 同源 | 桥 `EUREKA_CUI_DATA_DIR` 同源（显式 > packaged userData > dev modules/data/cui）；`index.ts` userData 根对齐 | `BridgeProcessManager.test.ts` CUI env 三例 |
| FC24 | packaged_live | 安装包真机活测 **BLOCKED(packaged_live)**（win32 dev 主机无法验证；不假绿） | 变更档明确登记 |

**双向覆盖核对**：FC1–FC10 各至少 1 工作包；WP1–WP5 各至少 1 判据；无跨点遗漏。

## 二、逐工作包闭合信号（三值）
| 工作包 | 闭合信号 | 三值 | 证据路径 |
|---|---|---|---|
| WP1 | 新符号存在 + import 成功 | 已闭合 | 集成测试 |
| WP2 | FC1–FC5 单测绿 + 红先证 | 已闭合 | test_u0_aux_guardian.py |
| WP3-HSG | FC6 绿 | 已闭合 | test_u0_hsg_standalone.py |
| WP3-CUI | FC7 绿 | 已闭合 | test_u0_cui_standalone.py |
| WP4 | FC8/FC9 绿 | 已闭合 | test_hsg_cui_guardian_integration.py |
| WP5 | FC10 两跑 + 真实冒烟 | 已闭合 | note.md §八 |

> 组级自检 = 已闭合；整体/最终验收 = 未闭合（待主线程/人类）。

> 证据缺失或器械自检不成立 → `当前不可判定`。

## 三、检查点（三值）
| 检查点 | 判据 | 状态 |
|---|---|---|
| CP0 | 四锚齐备 | 已闭合 |
| CP0b | 人类 [V] + Homura 固定 | N/A（本任务为子集成，写 `.eureka/specs`） |
| CP1 | 引擎+两叶单测绿 | 已闭合 |
| CP2 | 集成 + 全测绿 | 已闭合（组级；最终验收待主线程） |

## 四、重开条件
| 触发 | 动作 |
|---|---|
| Job Object/parent-pid 两路皆失效 | 重评无孤儿策略 |
| 桥 env 无法对齐 | 保持 residual + 呈裁 |

## 五、对照物清单
- [x] spec.md
- [x] topology.md
- [x] tasks.md
- [x] checklist.md（本文件）
- [x] note.md
- [x] 双通道测试计划
- [ ] 两跑记录（WP5）

## 六、双通道测试要点
- 通道 A：fake 单测 + 红先证两跑。
- 通道 B：隔离端口/临时目录的 detached 冒烟（不触共享核/桥）；无法执行 → `当前不可判定`。

## 七、交付前校验清单
- [ ] 全部 FC 闭合信号满足
- [ ] note.md 终态标注
- [ ] 变更档填最终结果
- [ ] 三段交接完整
- [ ] 未闭合项显式标记
- [ ] [V] 节点记录

## 八、证据落点
| 判据 | 主落点 | 第二落点 |
|---|---|---|
| FC1–FC5 | test_u0_aux_guardian.py | note.md |
| FC6 | test_u0_hsg_standalone.py | note.md |
| FC7 | test_u0_cui_standalone.py | note.md |
| FC8/FC9 | test/静态 | note.md |
| FC10 | note.md | 变更档 |
