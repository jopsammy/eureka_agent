# F702-kernel-potential-release · 逐条追打表（FOLLOWUP）

> **用途**：把审计 v1.3 的 29 条产品缺口逐条钉到 F702 的点、组、串并行、前置、验收、证据、回退、负责人与契约/裁决门。
> **口径**：29 条 = P0 4 / P1 10 / P2 15；**G18 为 29 外单列 UNDECIDABLE**，不计入、不设工作点。器械假象 3 条（X1/X2/X3）不计入。
> **判据**：本表每行必须非空；`checklist.md FC7` 以本表做 29/29 计数断言。

## 〇、计数与覆盖

| 项 | 值 |
|---|---|
| 产品缺口总数 | **29**（P0 4 / P1 10 / P2 15） |
| 已映射到工作点 | **29/29** |
| 未覆盖 | **0** |
| 29 外单列 | **G18**（桥建会话残差 ≈46ms，UNDECIDABLE）——仅观察，不设点、不报红 |
| 多缺口共用点 | G13→C1+D8（双消费者拆分）；G20→A3+D5（桥/主进程拆分） |

## 一、29 条逐条追打

| # | ID | 点 | 组 | 串/并行 | 前置 | 验收判据 | 证据落点 | 回退点 | 负责人 | s0601 / [V] |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **G01** | A1 | G1 事件/文本 | **串行**（W2 单车道） | 门；R15 E9/E10 | 单流端口速率≈0、无 10048；21/21 terminal 投递；`ledger_but_not_live=0` | `test_reports/f702/a/a1/**` | 50ms 轮询开关 | G1 lead + 叶 A1 | — |
| 2 | **G02** | B1 | G2 能力/策略 | **串行**（W3-P1；与 A2 同 `T-exec`） | 门；A2 释放 T-exec；D1 安全阀口径 | 5 步任务 5/5 完成（账本 0%→≈100%）；无轮次硬上限；四类安全阀注入通过 | `test_reports/f702/b/b1/**` | 恢复原上限 | G2 lead + 叶 B1 | —（D1 已裁） |
| 3 | **G03** | A2 | G1 事件/文本 | **串行**（W2；A1 后） | A1；**V1=A 已裁**；s0601（若动 public）；R15 E1/E6 | 桥 `/state` 4/4=**200+≤5ms+TX4 14/14 字段**（两条终态写路归一） | `test_reports/f702/a/a2/**` | 事故临时保留旧读路并标 compat（需人类确认） | G1 lead + 叶 A2 | **s0601（条件）** |
| 4 | **G04** | A5 | G1 事件/文本 | **串行**（W2；A1 后） | A1（同 router） | S=50 上游 O(1)（非 220.92/s）；1.49s 断连消失 | `test_reports/f702/a/a5/**` | 保留 fan-out | G1 lead + 叶 A5 | — |
| 5 | **G05** | **C4a + C4b** | G3 读面/消费 | **并行**（C4a：P-W1；C4b：W2 串行） | C4a 无（参数不占 R15）；C4b 依赖 C4a + A1（`http_api` 属 R15 E9） | 参数单点；达预算 503+Retry-After；无 10048；A1 复用/游标不回归 | `test_reports/f702/c/c4a/**`、`c4b/**` | 放宽预算/移除入口护栏 | G3 lead + 叶 C4a / 叶 C4b | C4b 属 R15 E9（非 s0601） |
| 6 | **G06** | E2 | G1 事件/文本 | **串行**（W3-P4；E1 后；T-exec） | **E1 严格**；B9 释放 T-exec | 工具轮首可见提前 p50 424.5ms；短回复≈0；无写放大/fencing | `test_reports/f702/e/e2/**` | delta_sink=None | G1 lead + 叶 E2 | 依赖 G07 |
| 7 | **G07** | E1 | G1 事件/文本 | **并行**（P-W1，契约令牌） | **V2 已批（2026-11-24，待 s0601 执行）**；s0601；R15 E7b 冻结 | 契约允许 delta/显式双形；测试同步；字面漂移消除；版本/CHANGELOG | `test_reports/f702/e/e1/**` | 契约版本回滚 | G1 lead + 叶 E1 | **s0601（V2 已批）** |
| 8 | **G08** | B2 | G2 能力/策略 | **串行**（W3-P2；B1 后；T-builtin） | B1（安全阀）；**V3 已裁**；D3 | **任意命令可执行且无审批门** + **`public/` 写尝试在 OS 层被拒**（ACL/只读挂载/受限令牌） | `test_reports/f702/b/b2/**` | 事故暂停 shell（需人类确认） | G2 lead + 叶 B2 | **V3 已裁（完整开放 shell+public OS 只读）** |
| 9 | **G09** | B3 | G2 能力/策略 | **串行**（W3-P2；B1 后；T-exec） | B1；R15 E12 | 终态 lease active→released；无 FENCING_STALE | `test_reports/f702/b/b3/**` | 仅保留 E12 | G2 lead + 叶 B3 | — |
| 10 | **G11** | B4 | G2 能力/策略 | **串行**（W3-P3；B2 后；T-builtin） | B2；B3（组合） | 异常分支 child 被 interrupt；孤儿=0 | `test_reports/f702/b/b4/**` | 移除 interrupt | G2 lead + 叶 B4 | — |
| 11 | **G19** | B8 | G2 能力/策略 | **串行**（W3-P5；E2 后；T-exec） | E2；**V5 已裁=A** | 按 V5=A「默认给工具，除非明显不需要」落地（默认可见工具）；5 步任务 `tools=None`=0 | `test_reports/f702/b/b8/**` | 维持硬门（仅异常） | G2 lead + 叶 B8 | **V5 已裁=A** |
| 12 | **G14** | C2 | G3 读面/消费 | **串行**（W3-P4；A1 后；T-router） | A1 | catch_up ≤350ms（非 3617.6ms）；热读 ≤1ms；无回压 | `test_reports/f702/c/c2/**` | 账本读路径 | G3 lead + 叶 C2 | — |
| 13 | **G10** | B9 | G2 能力/策略 | **串行**（W3-P3；B3 后；T-exec） | B3 | `_sessions` 有界；读面回落账本；长跑无增长 | `test_reports/f702/b/b9/**` | 不淘汰 | G2 lead + 叶 B9 | — |
| 14 | **G12** | C3 | G3 读面/消费 | **并行**（P-W3-1；bridge） | A 车道；A2 | 采信 `run_start_seq`；终态无预读；12/12 非 null | `test_reports/f702/c/c3/**` | additive s0601 | G3 lead + 叶 C3 | 根治需 s0601（additive） |
| 15 | **G13** | **C1 + D8** | G3 读面/消费 | **串行**（C1：W3-P5；D8：W3-P6） | C2（router）；C1→D8 | N=103：1.739ms/374B 量级；哨兵单会话/订阅；无假终态 | `test_reports/f702/c/c1/**`、`d/d8/**` | 回退全表 busy | G3 lead + 叶 C1 / 叶 D8 | — |
| 16 | **G15** | A6 | G1 事件/文本 | **串行**（W2；A2 后） | A2（同 event_port/http_api）；s0601 MINOR | 错误码不误标 SHARD_DOWN；EOF 前显式 error 帧 | `test_reports/f702/a/a6/**` | 旧错误码 | G1 lead + 叶 A6 | **s0601 MINOR** |
| 17 | **G16** | A4 | G1 事件/文本 | **串行**（W3-P5；E2/A3 后；bridge） | E2（delta 存在）；A3 | 新核 delta 名可丢分类覆盖/直通；G06 后无文本丢弃 | `test_reports/f702/a/a4/**` | 旧分类 | G1 lead + 叶 A4 | — |
| 18 | **G17** | B5 | G2 能力/策略 | **串行**（W3-P4；B4 后；T-builtin） | B4（G09/G11 已修） | 实际嵌套深度=契约；maxDepth 漂移消除 | `test_reports/f702/b/b5/**` | 默认值 | G2 lead + 叶 B5 | 若改 public limits → s0601 |
| 19 | **W4-01** | D2 | G3 读面/消费 | **串行**（W3-P2；D1 后；T-cherry-main） | D1 | 无 1 req/s 热扫；200 行首屏→订阅/since 增量 | `test_reports/f702/d/d2/**` | 低频兜底 | G3 lead + 叶 D2 | — |
| 20 | **W4-02** | D3 | G3 读面/消费 | **串行**（W3-P3；D2 后） | D2 | 看门狗改 `/state`/canonical；不重放 `/message`；失败关闭保留 | `test_reports/f702/d/d3/**` | 保留失败关闭 | G3 lead + 叶 D3 | — |
| 21 | **W4-04** | D4 | G3 读面/消费 | **串行**（W3-P4；D3 后） | D3 | 1200ms 语义澄清；不改值；1820ms 最坏陈旧文档化 | `test_reports/f702/d/d4/**` | 仅文档 | G3 lead + 叶 D4 | — |
| 22 | **W4-05** | C5 | G3 读面/消费 | **串行**（W3-P6；A4/D5 后） | A4；D5 | 停止链消费 fresh=1；500ms 缓存保留；非停止读者不强制 | `test_reports/f702/c/c5/**` | 保留 500ms | G3 lead + 叶 C5 | — |
| 23 | **W4-06** | D6 | G3 读面/消费 | **串行**（W3-P6；A2/A3 后） | A2/A3（canonical 形状） | 注入 canonical → terminal（非 settling）；runId 门；生产 caller 存在；`fast_terminal>0` | `test_reports/f702/d/d6/**` | legacy 分支 | G3 lead + 叶 D6 | 接线点越界 → 闸门包 |
| 24 | **W4-07** | D1 | G3 读面/消费 | **并行**（P-W3-1；T-cherry-main+OCM） | R15 E2/E3/E11 冻结 | env 未设无 4096；空值 fail-closed；≥5 点统一；计数器可见 | `test_reports/f702/d/d1/**` | 旧 resolve（仅紧急） | G3 lead + 叶 D1 | — |
| 25 | **W4-08** | B7 | G2 能力/策略 | **串行**（W3-P6；B6 后；T-builtin+synth） | B6 | parentID 结构化；fork/branch/compact/spawn 入账；title 正则降兜底 | `test_reports/f702/b/b7/**` | title 正则 | G2 lead + 叶 B7 | — |
| 26 | **W4-10** | B6 | G2 能力/策略 | **串行**（W3-P5；B5 后；T-builtin） | B5；**V4=B 已裁** | **默认臂**父 worker 释放/fan-out>1/无 ≤600s 阻塞；**同步开关臂**与现状一致；迁移/回滚证据 | `test_reports/f702/b/b6/**` | 切同步开关 | G2 lead + 叶 B6 | **V4=B 已裁** |
| 27 | **W4-11** | D7 | G3 读面/消费 | **并行**（P-W4；renderer） | 无；子树契约 s0601 | 深树批量/增量；无 256/2s 截断；事件不触发全扫 | `test_reports/f702/d/d7/**` | 256 BFS | G3 lead + 叶 D7 | **s0601（subtree）** |
| 28 | **W4-12** | F5 | G4 人类轴心 | **并行**（P-W4；RO-BR） | R15 冻结（若需埋点） | 四值判据：loop lag p95≤50ms / executor≤50ms / admission≤100ms / dropped=0；无 profile→UNDECIDABLE | `test_reports/f702/f/f5/**` | 标 `当前不可判定` | G4 lead + 叶 F5 | —（只读） |
| 29 | **G20** | **A3 + D5** | G1 事件/文本 + G3 消费 | **串行**（A3：W2；D5：W3-P5） | A2（A3 同 bridge）；A3（D5）；s0601 | `.message-assistant>0`；store block≠unknown；S2 H1/H2 n=21 可采 | `test_reports/f702/a/a3/**`、`d/d5/**` | 旧 mapper + GetHistory | G1 lead + 叶 A3 / G3 lead + 叶 D5 | **s0601 + 契约测试** |

## 二、29 外单列（不计入）

| ID | 性质 | 处理 |
|---|---|---|
| **G18** | 桥建会话残差 ≈46ms；UNDECIDABLE（报告 §4/§7.3） | **不设工作点、不计入 29**；F5 若做只读 profile 可顺带观察；无证据不报红/绿 |

## 三、器械假象（不计入缺陷，禁止误修）

| ID | 现象 | 真相 |
|---|---|---|
| X1 | 新核「首 token == 终态」 | 旧核首帧=delta，新核首帧=终值；同字段跨核语义不同 |
| X2 | 「44/53 无 terminal」 | 账本 53/53 有 terminal；是流侧 16s 单证据判决；但不得放过 G01 |
| X3 | `after_seq=-1` 当快照 | 它是长连 SSE；`read()` 会挂到断流 |

## 四、分组统计（与拓扑核对）

| 组 | 点数 | 缺口数（唯一，G20 单列计） | 备注 |
|---|---|---|---|
| G1 事件/文本 | A1–A6 + E1/E2（8） | G01,G03,G04,G06,G07,G15,G16 = **7** | G20 桥侧不在此计；G02 在 G2 |
| G2 能力/策略 | B1–B9（9） | G02,G08,G09,G11,G10,G17,G19,W4-08,W4-10 = **9** |  |
| G3 读面/消费 | C1–C3 + C4a + C4b + C5 + D1–D8（14） | G05,G12,G13,G14,W4-01/02/04/05/06/07/11 = **11** | G13 双点算 1；G20 主侧不在此计 |
| G4 人类轴心 | F1–F5（5） | W4-12 = **1** + 4 个测量项（非缺口） |  |
| **合计** | **36** | **29**（7+9+11+1+**G20 横切 1**） | G20 在 G1/G3 各有一侧，唯一缺口只计一次 |

> **计数口径**：gaps.json `meta.note` 仍写「18+10=28」（v1.1 生成器未更新），但 `meta.counts.product_gaps_total=29`、`gaps[] len=29`、REPORT v1.3 = 29。**以 v1.3 与 gaps[] 为准**；`current-note status_20261119` 已为 29（旧 `status_20261118` 的 28 为历史）；G2 只核实并保持 29。

## 五、v2.0 增强后的覆盖指针（本表 29/29 不变）

> **本表职责不变**：29 条产品缺口（P0 4 / P1 10 / P2 15）逐条追打 **29/29 / 0 未覆盖**，G18 单列不计入，器械假象 3 条不计入。**v2.0 增强不增删本表任何一行**（29/29 映射与计数不变）。

> **增强新增的「非 29 缺陷」工程面**（打包 / 残差 V1 / 人类门批处理 / 执行门前置 / 发行座签 / 迭代阶段化）**不在本表**——它们是 v2.0 的外挂扩展，权威落在：
> - `spec.md §十三`（覆盖扩展与增强总纲 · 三口径计数 **v2.0=52/21/26 → v2.1=54/23/28（误）→ v2.2=54/23/26（M2 修正，标注 ID 按表实际行数）**；§十三-10 C4a 容量哲学）
> - `topology.md §十六`（分层 DAG / [P] 8→9 / RF-pre / 宽度 / 关键路径 / 内部时间线 / F34 爆炸判据）
> - `tasks.md §九`（B0–B9 批次 / P-EF-1 / 外层台账含 3-08 F39·3-09 F29 / 迭代 P0–P4 模板）
> - `checklist.md §十二`（FC10–FC14 / 迭代检查点 / 覆盖完备性核对）
>
> **三值**：本表 29/29（`已证实`，**v2.2 不增删本表任何一行**）；增强外挂计数 v2.2 = **54/23/26**（`推断`，待父层/独立审查复算；标注 ID 由 v2.1 之 28 修正为 26）；**V8 已裁**：F39/F29 全量纳入 V1（F39 未实现/实质大工程，M3 展开子点）、F35 accepted residual 闭合（原值保留）、F38/Rb+ 非本包；**V7 已裁**：m13 移除 V1、F36 守护进程单列。**D7/D8 为 36 核心点（非暂缓、命名撞车已追溯）。**
