# E15 / W86 台账与自检（中层）

> 写面：`execution/E15/**`。claim 上限 `model-conditional`；不宣称产品可用 / 已闭合。
> 角色：W86 中层（终版报告更新）。读者 = 产品负责人（最终验收）。

## 1. 委派台账（rules-7-a §四）

| 角色 | subagent_type | actual_agent_id（逐字） | 交付物 | 状态 |
|---|---|---|---|---|
| 中层 W86（本会话） | — | 当前不可判定（本会话为被拉起方，未见自身 `task` 工具返回 `ses_…`；由拉起方捕获回填） | 组级数据基线 + 两叶调度 + 整合/自检 + 本台账 | 不宣称整体收口 |
| 叶1（图） | `general` | `ses_dccc97673ffeYdo4Zx52jfq7m6` | `assets_w86/fig1..fig10.png`、`make_figures_w86.py`、`FIGURES_PROVENANCE_W86.md` | 已完成（10/10） |
| 叶2（HTML） | `general` | `ses_dccbc2d8dffePccq7s9490f209` | `FINAL_REPORT_W86.html`、`build_report_w86.py` | 已完成（10 图内嵌） |

## 2. 产物自检（中层独立复核）

- 图：10 个 PNG 均存在且字节 > 0；DPI≈160；字体命中 Microsoft YaHei；无 emoji。
- HTML：单文件；字节 1,750,980；`data:image/png;base64,` = 10；10 个 base64 均可解码为合法 PNG；外部 `http(s)` 引用 = 0；`<h2 id="sec0..sec10">` 齐全，TOC 锚点集合相等。
- fig2：逐轮 p99 五个值 [0.8433, 1.3508, 1.0000, 1.0814, 1.2158] 全部出现；2/5 轮 >1.2×；最高 1.3508；中位 1.0814。
- 禁用词计数（作为结论）：`产品可用`=0、`九成已达成`=0、`causal`=0、`已闭合`=0；emoji=0。
- 结构：九项验收 1..9 齐全（8 PASS + 1 WARN）；真 bug 5 条各带「不修会怎样」；GN-004 H1/H2/H3 齐全；`@media print` 在位。

## 3. 未复算数字（均标 [取自报表]/[来源]）

O5 全项（+51.4/+62.0、+52.2/+69.9、N*≈1.9×10³、60–65%、1e7 82%、E[L]≈20%）、E[p] 七项与固定点密度四组、性能 micro 四臂 p50/p99/p999/吞吐、逐轮 p99 比值、learner CPU/RSS、IPC、e2e 三臂、通道 A/红队/MDLT 计数与证据路径。

## 4. 已知残余（承 W84/W85，不压扁）

- UI/Cherry 全链路 = `BLOCKED`（未起 electron 渲染层）。
- 跨会话密度 / 人类回合起点固定点 = `UNDECIDABLE`（`session.idle` 未转发 / 单会话外推未证）。
- 弱内存序不可移植（x86-64 TSO 依赖）；`STALE_MAX` 默认 60s 未长周期标定；真实回合样本少（1 会话）；共享核/桥既有 flapping；`verified/counted` 盘上 null 须经 `attestation_for()` join（None ≠ 已验证）。
