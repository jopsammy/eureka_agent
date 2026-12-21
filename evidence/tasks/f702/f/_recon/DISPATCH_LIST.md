# 产品/人签/跨面 · 精确派单清单（面-E 汇总，2026-11-27）

> 用途：把「非面-E 可机械自解」的项精确派单，供人类/他面并行处理。面-E 只做可机验部分并如实登记。

## 一、产品实现/修复（属他面/产品，面-E 只报不改）
| # | 项 | 位置/证据 | 需谁 |
|---|---|---|---|
| P1 | TUI Phase2 stub（canonical/target_resolver/init/spawn_tool/审计/G2）9 项未实现 | module16 `bridge/canonical.rs`/`glue/*`/`tasks.md` | TUI/面 |
| P2 | WP7 锚点热加载核侧未实现（build_manifest 不消费 anchor_hotload） | `u0_eureka_settings`/核 | 面-B/产品 |
| P3 | WP9 会话未登记（Cherry agents.db 46→46 无新行 → 命名写入者无行可更） | bridge/registration | 产品 |
| P4 | BRG-116 `_handle_child_interrupt` 核不可达异常**不结算人类中止**（与文档不符） | `u0_http_bridge.py:7783-7828` | 面-B/桥 |
| P5 | MessageMenubar 深耦合难测（建议抽 `buildMenubarItems(ctx)`） | renderer MessageMenubar | 面/产品 |
| P6 | ClusterTree `useClusterUsageInstances` 空/畸形数据 `trimmed.startsWith` 抛错（应 null-safe） | `useClusterUsageInstances` | 面/产品 |
| P7 | `SurfaceMode::detect()`/`parse_origin` 直读 argv/stdin/env（建议抽纯入口）、`app::run` 内联 env、`--version` 内联、surface/server 大帧无 seam | module16 | TUI |
| P8 | F2 `bridge-recv` 仅 interrupt 一端点接线（prompt/state/message 主路径无打点） | `u0_http_bridge.py` | 面-B/桥 |
| P9 | `queueProfile.dropped` 多源聚合可能双计口径 | `_BridgeServerMetrics` | 桥 |
| P10 | `EurekaProbeButton` 头注释过期（写"未挂载"实已挂载）；`ProkaryonSettings` i18n key 需生产资源 | renderer | 面/产品 |
| **P11** | **档位切换按钮无效**：GUI-003 设置页 EurekaToggle / GUI-004 输入栏三态 → `eureka:apply-tier` IPC **HTTP 500** 回滚，档位 sage→sage 不生效 | 主进程 apply-tier 处理器（真机日志 3× HTTP 500） | 面/产品（高） |
| **P12** | **IDE「会话改动」diff 无效**：GUI-116 点得动但 `diffNodes=0`、无弹层 | 模块8 idepanel diff 链路 | 面/产品 |
| **P13** | **消息复制菜单不显形**：GUI-082 MessageMenubar hover 菜单未出现（UNDECIDABLE，需真 hover） | renderer MessageMenubar | 面/产品 |
| **P14** | **TUI `?` 帮助别名意图不符**：TUI-001b `?`+Enter 被当普通提示词发给模型（拉起真 streaming），未弹帮助 | module16 `ui/command.rs` alias 分发 | TUI |
| P15 | GUI 113 条真机 BLOCKED：需真模型回合/待决事件卡/工具消息/委派集群数据/故障态/窗口外/未挂载空态才能驱 | 状态装置（audit harness 需更富状态） | 面-E 续（可机验，需状态富化） |

## 二、人类签收（面-E 机器面已过，待人签）
| # | 项 | 现状 |
|---|---|---|
| H1 | 3-03：H-14f / C-HSG-6 / C-HSG-12 / 锚点签收 | 机器面 PASS，待人签 |
| H2 | 3-09 CP4 收口 | BLOCKED(human) |
| H3 | 3-05 f26 模式切换真人 UI 活测 | human-in-loop |
| H4 | HSG / GUI-049 签收 | program 未闭合 |
| H5 | 3-01 restricted 5（涉核/桥杀灭） | 需人类+SI 私有实例 |
| H6 | F4 基线**发布显著性** [V] | 基线数据已出，判据待 [V] |

## 三、跨面
| # | 项 | 归属 |
|---|---|---|
| X1 | 3-08 统一终止（会话卡死/中止统一处理，未实现） | 面-B |
| X2 | F35 根起搏真修（F34-E 守护常驻 + live） | F34-E/治理 |

## 四、真机 live（不可单测，需机器活测/人类活测覆盖）
- TUI：OS 深链（Ctrl+O）、真机 IME、loopback 大帧（MAX_PEER_BUFFER）、`--version`、全局 env 兜底、question POST/REST-SSE（通道B）。
- 面板：ProkaryonSettings iframe/端口漂移真实可达。
- **GUI/TUI 逐按钮真机审计**（面-E 本轮起）：见待办。

## 三段交接
- (1) 工程过程：从 S1/S2/S3 + A–D 审计 + 残差 live 汇出。
- (2) 交接状态：各项待对应方处置；面-E 只做机验 + 登记。
- (3) 最终结果：P1–P10 / H1–H6 / X1–X2 / live 全列。
