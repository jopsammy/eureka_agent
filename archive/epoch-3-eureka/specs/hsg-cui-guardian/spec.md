# hsg-cui-guardian · 定形面（spec.md）

## 〇、元信息
| 字段 | 值 |
|---|---|
| 任务标识 | `hsg-cui-guardian` |
| 分级 | `L2` |
| 版本 | `v1` |
| 建立日期 | `2026-12-04` |
| 三值状态 | `已闭合`（旧表述引文：`组级已闭合（待主线程/人类最终验收）`） |
| 规划执行者 | 中层语义层（group lead） |
| 独立审查 | `待主线程拉起 GN-004` |

## 一、Why（目的与价值）
- **目的**：把 HSG（模块13）与 CUI（模块14）升级为「核/桥作用域的共享基础设施」，各配一个独立 detached 守护进程，随核生死、无孤儿、多实例共享语义。
- **价值判据**：
  1. 关单实例不杀共享 HSG/CUI；核死 → 守护+ward 全退。
  2. 守护崩溃不产生孤儿 ward；核死不留活 ward。
  3. 共享 CUI 数据目录与桥消费面同源。

## 二、不变量（基线，少变）
| # | 不变量 | 理由 |
|---|---|---|
| J1 | 共享（shared）模式 HSG/CUI 各只有 1 份；full 隔离按实例偏移各 1 份 | 共享基础设施定义 |
| J2 | 永不出现「没有守护的 ward」或「核已死 ward 还活」 | 无孤儿/随核退出核心要求 |
| J3 | 守护只按精确 PID/端口 owner 终止，不按进程名 | 跨支线清场禁忌 |
| J4 | 不写 `public/**`、不改 `.opencode/**`/`.eureka/**` 规则正本、不重启/杀共享核/桥 | 硬约束 |
| J5 | 守护路径/阈值/env 键只在 `guardian_config.py` 单点定义 | 单点真相源 |

### 2.1 [V] 价值判断节点
| # | [V] 节点 | 触发时机 | 说明 |
|---|---|---|---|
| V1 | 共享 vs full 隔离语义冻结 | 定稿前 | 人类已拍板，不重开 |
| V2 | 已运行共享桥 CUI env 对齐残差接受 | 交付前 | 不重启共享桥；登记 residual |

## 三、闭合判据（每条挂 `checklist.md` 证据）
| # | 闭合判据 | 承载工作包 | 证据形式 |
|---|---|---|---|
| FC1 | 守护引擎 fake 核死连续 N 次 → terminate ward + run 返回 + `kernel_dead` 事件 | WP2 | 单测断言 |
| FC2 | 核活 ward 死 → 有界退避重启；预算耗尽 → `restart_exhausted` 显式事件 | WP2 | 单测断言 |
| FC3 | 已健康 ward adopt 不重复 spawn | WP2 | 单测断言 |
| FC4 | 单实例跨进程锁：第二守护 `already_running` | WP2 | 单测断言 |
| FC5 | 无孤儿：Job Object 可用 → `orphanProtection=job_object`；不可用 → ward argv 含 `--parent-pid`；皆无 → 显式告警 | WP2/WP4 | 单测断言 |
| FC6 | HSG standalone：健康 `/api/summary`、adopt 校验桥口不一致不劫持、端口单点 | WP3-HSG | 单测断言 |
| FC7 | CUI standalone：健康=进程活+`f1_status.json` 新鲜度；共享 data dir；无孤儿 parent-pid | WP3-CUI | 单测断言 |
| FC8 | start_dev 保留 `EUREKA_HSG_DISABLE` / `--no-cui` / `--cui-*`；legacy 回退开关可用 | WP4 | 单测/静态断言 |
| FC9 | 桥 `_resolve_data_dir()` env 缺失回落共享缺省 | WP4 | 单测断言 |
| FC10 | 红先证两跑（RED=反事实失败，GREEN=正向通过） | 全部 | 两跑记录 |

## 四、输入契约
| # | 输入 | 来源 | 稳定性 | 不可用降级 |
|---|---|---|---|---|
| 1 | 核健康 | prokaryon `/healthz` / legacy `/api/health` | 波动 | 连续 miss 判死 |
| 2 | 桥 URL | `--bridge-url` / `EUREKA_HSG_BRIDGE_URL` | 稳定 | 不 adopt，spawn 失败 WARN |
| 3 | CUI data dir | `guardian_config.cui_data_dir` / env | 稳定 | full 隔离按实例派生 |

## 五、输出契约
| # | 产出 | 消费者 | 闭合判据 | 载体 |
|---|---|---|---|---|
| 1 | 守护引擎 | 两个 launcher | FC1–FC5 | `modules/模块0_核适配层/u0_aux_guardian.py` |
| 2 | HSG launcher | start_dev / 运维 | FC6 | `u0_hsg_standalone.py` |
| 3 | CUI launcher | start_dev / 运维 | FC7 | `u0_cui_standalone.py` |
| 4 | 配置单点 | 全部 | FC5/FC8/FC9 | `guardian_config.py` |
| 5 | 集成 | start_dev | FC8 | `start_dev.py` |

## 六、与相邻单元的接口
| 相邻单元 | 我依赖 | 我产出 | 共享面 | 边型 |
|---|---|---|---|---|
| kernel guardian | 核健康语义 | 随核退出 | 核端口/lease | 接口 |
| bridge standalone | 桥 URL/端口 | CUI env 对齐 | `EUREKA_CUI_DATA_DIR` | 接口 |
| start_dev | 端口/实例 tag | ensure_*_standalone | 进程树/端口 | 严格 |

## 七、红线（写边界与禁止操作）
- 写面白名单：`modules/模块0_核适配层/guardian_config.py`、`u0_aux_guardian.py`、`u0_hsg_standalone.py`、`u0_cui_standalone.py`、`u0_cui_producer.py`、`u0_gb2_endpoints.py`、`u0_bridge_standalone.py`、`u0_parent_watchdog.py`、`modules/模块13_Homura-s-gun锚点契约/ui/serve.py`、`start_dev.py`、`modules/模块0_核适配层/test_u0_aux_guardian.py`、`test_u0_hsg_standalone.py`、`test_u0_cui_standalone.py`、`test_u0_parent_watchdog.py`、`test_hsg_cui_guardian_integration.py`、`modules/模块14_崔判官系统/cui/f1/concurrency/b4/learner_process.py`、`modules/模块14_崔判官系统/tests/test_learner_parent_watchdog.py`、`.trae/documents/20261204_*.md`、`.eureka/specs/hsg-cui-guardian/**`。
- 禁止写入：`public/**`、`.opencode/**`、`.eureka/rules|skills|config|.anchors/**`。
- 禁止动作：按名杀进程、重启/杀共享核 23336、重启/杀共享桥 8770（测试一律 fake/临时目录/隔离端口）。

## 八、风险与降级
- Job Object Assign 失败 → parent-pid 兜底；皆无 → 显式告警，fail-visible。
- 已运行共享桥 env 不即时收敛 → accepted residual（需协同重启桥）。
- start_dev 集成面大 → 保留 legacy 函数与回退开关。

## 九、待决问题
- 无（人类设计已拍板）。

## 十、三段交接
- 过程：见 note.md；状态：已闭合（旧表述引文：未闭合）；结果：待测。
