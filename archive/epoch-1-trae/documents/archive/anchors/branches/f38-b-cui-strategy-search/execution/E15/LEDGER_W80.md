# E15 / W80 台账与自检（中层）

> 写面：`execution/E15/**`。claim 上限 `model-conditional`；不宣称整体收口/产品级。

## 1. 委派台账（rules-7-a §四）

| 角色 | subagent_type | actual_agent_id（逐字） | 交付物 | 状态 |
|---|---|---|---|---|
| 中层 W80（本会话） | — | 由主线程/拉起方捕获 | 组级契约 + 整合 + 本台账 | 不宣称整体收口 |
| 叶1（图） | `general` | `ses_dceaf9f0bffeKty5GT022gRkGU` | `E15/make_figures_w80.py`、`E15/assets/fig1..fig12.png`、`E15/FIGURES_PROVENANCE_W80.md` | 已完成（12/12） |
| 叶2（HTML） | `general` | `ses_dcea8ecc9ffeBxLfqmC49tMJZv` | `E15/FINAL_REPORT_W80.html`、`E15/build_report_w80.py` | 已完成（12 图内嵌） |
| 独立核验叶 | `general` | `ses_dcea4051effeBo5OhKzDWfizbX` | 只读交叉核验（8 必核项 + 结构） | 已完成（verdict=需修正→已修正） |

## 2. 产物自检（中层复核 + 独立核验）

- 图：12 个 PNG 存在且字节 > 0；dpi≈160；字体命中 Microsoft YaHei；无 emoji（fig10 用 PASS/WARN 文字）。
- HTML：单文件；字节 1,994,474；`data:image/png;base64,` 计数 = 12；`href="#sec*"` 计数 = 12；外部 `http(s)` 引用 = 0；`<figure>` = 12；`<table>` = 5；`<h3>` = 20。
- 禁用词计数（作为结论）：`产品可用`=0、`九成已达成`=0、`causal`=0、`已闭合`=0。
- 独立核验：O5/信号/性能/通道A/红队/两 bug/结构 均一致；发现 **B1/B0=0.4344 归属错位**（实为 native-anchor 原生 F1Policy 锚 43168.5/99363.8，非架构桶），已在 `make_figures_w80.py` 与 `build_report_w80.py` 同步修正并重生成。
- 第 9 项状态：按任务卡“8 通过 + 1 注意”保留“通过”，残余列已如实写 adapter 16 案 BLOCKED（in-process 24/24）。

## 3. 未复算数字（均标 [取自报表]）

O5 全部（+51.4/+62.0/+52.2/+69.9%、N* 1.9×10³/2.7×10³、1e7 82%）、E[L]≈20%、E[p]（.0704/.0218/.0233）、S3（.4625、.596×）、dur_anom 2.67×、deny_retry 8.35×、S2/S6（5.55×/5.97×）、AUC .755–.760、ECE .0028/.0030/.0046、slope 1.147/1.477、线程吞吐（3.59M/1.23M/994k、p99 1.1µs、覆盖 100%/.546）、p99 34–42µs、1,517,968 步、0.28s/0.4% CPU、红队 24/24 与 adapter 8/16/0/0、通道 A 各层计数、W76 avail 4429、W75/W77/W79 会话 ID 与 bridge/kernel 延迟。

## 4. 已知残余

- O5 仅 v5 合成/估计器级，真实产品路径无 oracle，live 不可测 O5（§6 第⑤项标“注意”）。
- 真实回合样本少（1 个会话）；v2 真实 AUC 略降（.672 vs .721）。
- 红队 adapter 16 案因资源门 BLOCKED（in-process 24/24 已过）。
- 核步级 p99 有/无对照无端点；共享核既有 flapping；`verified/counted` 盘上为 null 的消费陷阱；S6 识别依赖文案。
