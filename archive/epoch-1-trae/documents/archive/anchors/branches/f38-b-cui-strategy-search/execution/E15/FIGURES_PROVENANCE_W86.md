# E15 / W86 图表来源清单（fig1–fig10）

> 全部数字逐字取自 W86 任务卡给定值，**未从原始 JSON 复算**。字体命中：Microsoft YaHei；DPI=160；Agg 后端；白底、`bbox_inches='tight'`；无 emoji。复跑脚本：`make_figures_w86.py`（输出目录 `assets_w86/`）。

| 图 | 文件 | 来源 |
|---|---|---|
| fig1 | `assets_w86/fig1_arch_b4.png` | [取自报表] 任务卡 B4 架构描述（producer/模块0、cui learner/模块14、SharedRing SPSC、QSnapshot 双缓冲、max_restarts=3、S0 fail-closed） |
| fig2 | `assets_w86/fig2_perf.png` | [取自报表] 任务卡性能冻结值（native/inline/b3/b4 的 p50/p99/p999 与吞吐；B4/native p99 五轮比值） |
| fig3 | `assets_w86/fig3_ca.png` | [取自报表] 任务卡通道 A 矩阵（L0 6/6、L1 10/10、L2 3/3、L3 1/1、L4 1/1、L5 7/7，合计 28/28） |
| fig4 | `assets_w86/fig4_rt.png` | [取自报表] 任务卡红队 24 案 A–H × 案1–3 全 PASS；dev 26/26 说明 |
| fig5 | `assets_w86/fig5_gn004.png` | [取自报表] 任务卡 GN-004 H1/H2/H3 的发现、修复与证据描述 |
| fig6 | `assets_w86/fig6_timeline.png` | [取自报表] 任务卡 W1→W85 关键转折事件清单 |
| fig7 | `assets_w86/fig7_acceptance.png` | [取自报表] 任务卡手记 §117–130 九项验收（8 PASS + 1 WARN） |
| fig8 | `assets_w86/fig8_sparsity.png` | [取自报表] 任务卡 E[p] 七项与固定点密度四组理论/实测值 |
| fig9 | `assets_w86/fig9_o5.png` | [取自报表] 任务卡 O5 主曲线、W74 v2-anom 两点、N*≈1.9×10³ 与 E[L] 优势 |
| fig10 | `assets_w86/fig10_failclosed.png` | [取自报表] 任务卡 fail-closed 状态、迁移触发条件与 F1-v2 默认语义 |

## 自检记录

- 10 个 PNG 均存在且字节 > 0，可用 PIL 读回像素尺寸与 DPI。
- 全部 DPI = 160；字体命中 Microsoft YaHei（字形覆盖完整，含中文标注所需字符）。
- 未使用 emoji；图内无「产品可用 / 九成已达成 / causal / 已闭合」等结论词。
