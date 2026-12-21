# 核潜力审计 · 汇总报告（波 1 + 波 2 + 波 4 + 波 5 · v1.3）

**一句话结论（v1.3）：新核核内更快（同窗 0.69–0.95s vs 旧核 0.92–1.18s，约 25%），但人类可见文本在新核上不可达（G20）；旧核 UI 人类可见约 1.9s；2.24s 是窗口历史值，已降级。**

> **2026-11-19 更新（v1.3）**
> 1. **B4 不是「终止/停止」，是自然回合完成**（prompt→idle，含模型生成）。B4 旧核 2239.7ms 是 **2026-11-18 18:32 窗口** 的历史值；同臂 11-19 复测 **0.92–1.18s**，四格（真实/最小 config × 有/无 warmup）无一落在 2239.7±10%。**跨窗不可比，「终态 −65.7%」作废/撤回**；同窗内核侧旧核 0.92s vs 新核 0.69s ≈25%（待 UI 确认）。**停止延迟见 B9。** 本文其余「终态」均指 terminal 状态/事件（G03/G09/W4-06），与本条 B4 自然完成不同。
> 2. **B8 不是「单次工具调用 14s」，是 5 轮串行工具任务总时长**：旧核 eureka **14.6–19.3s**、bare **8.2–11.3s**、新核 **8.4s**（5 轮）；单轮中位旧核 eureka **~3s**、新核 **~0.95s**。
> 3. **终止必须按 F34 `D_total`**（点击停止→渲染层 settled），不是 `abort→terminal`。**S1 H4 = 1602.0ms**（人类轴心，n=5）已取得；但与 **F34 `D_total` ~0.35s** 属不同实例/判据 ⇒ **UNDECIDABLE(instance/predicate差异，待分解)**，不得说谁错。**不得用 B9 冒充 D_total。**
> 4. **人类轴心 UI（v1.3 新增）**：S1 旧核 H1 p50 **1914.4** / p95 2129.1（n=21）；H2 **2165.0** / 2303.2（n=21）；H4 **1602.0** / 2135.1（n=5）。S2 新核 H4 **1068.9** / 1131.4（n=5，比旧核 −533.1ms）；**H1/H2 `BLOCKED(renderer_event_contract_mismatch)`，n=0，不得写 0**。
> 5. **新增 P0 G20（契约错配）**：新核 SSE 发 `part.text`/`message.assistant`，桥 `DELTA_EVENT_TYPES` 与主进程 `TYPE_MAPPERS` 只认 `session.next.text.*` ⇒ 渲染层 assistant block 为 `unknown`、`.message-assistant=0`；核侧 user+1/assistant+1 已完成。**新核人类可见文本实时到达率 0（不是慢）**。

> 版本 **v1.3（2026-11-19）**：合并人类轴心 UI 测量（S1/S2）与 G20 契约缺口；变更记录见 §11。
> 读者：人类决策者 + 隔壁主线程（R15 终止语义修复完成后接续适配）。
> 性质：只读审计汇总；**审计对象源码（`模块i/session/`、`模块0` 适配层）零改动**（`modules/` 下运行时 data/ 与他支线模块12/13 有活动，不属本审计改动）；本报告不回答「怎么改代码」，只给缺口、路线与入口。
> 证据根：`test_reports/kernel_potential_audit/{wave1_baseline,wave2_deepdive,wave4_coverage,wave5a_clock,wave5b_humanaxis}/**`；机器可读版：`final/metrics.json`、`final/gaps.json`。

---

## 0. 三个数字（先看这个）

| 指标 | 数值 | 口径 |
|---|---|---|
| **人类轴心（v1.3）** | **G20：新核 UI 文本 0（BLOCKED）**；旧核 H1 **1914ms** / H2 **2165ms**；H4 旧 **1602** vs 新 **1068.9**（−533ms） | S2 H1/H2 = `BLOCKED(renderer_event_contract_mismatch)`，n=0 不得写 0；H4 = 点击停止→可见，与 F34 不同实例 |
| **同窗核内（非 UI）** | **旧核 0.92s vs 新核 0.69s ≈25%**；新核核内 0.69–0.95s | 跨窗 2.24s 为历史值；B4 的 −65.7% 已撤回；不能拿它代表 UI |
| **缺陷计数** | **29 条产品缺口（P0 4 / P1 10 / P2 15）**；另有 3 条器械假象、**29 内 UNDECIDABLE 1（W4-12）；29 外单列 1（G18）**、5 条「判定而非缺陷」 | 新增 **G20（P0，契约错配）**；卡面 42 + G20（wave5b live） |

**判断**：新核在**核内**更快（同窗 0.69–0.95s vs 旧核 0.92–1.18s，约 25%），但**人类可见文本在新核上不可达**：G20 使 UI 文本实时到达率为 0，H1/H2 无法采样（S2 n=0，BLOCKED，不得写 0）。旧核 UI 人类可见约 **1.9s**（H1 1914ms / H2 2165ms）；2.24s 是 18:32 窗口历史值，已降级。B8 仍是 5 轮串行任务总和（eureka 14.6–19.3s，单轮 ~3s）。

---

## 0.5 人类五项裁决（D1–D5，冻结）

| # | 人类裁决 | 落地含义 | 对报告的影响 |
|---|---|---|---|
| **D1** | **工具轮次不设产品硬上限** | 语义 = 一次 user 回合内可跑的工具轮数；**默认无上限**；保留**非计数型安全阀**（无进展检测 / 单 run 墙钟与资源预算 / 人类或治理 interrupt）；**安全阀不得表述为「轮次上限」**。 | G02 路线删除固定轮次上限；改为「解除硬上限 + 安全阀」。 |
| **D2** | **G01/G03 归 R15 修完后的新适配支线** | 不在 R15 内并做；R15 收口终止语义后另起支线，按 P0→P1 落地。 | §5 增加「第 0 步 R15 收口 / 第 1 步新适配支线」。 |
| **D3** | **bash 放开为完整受治理 shell** | 由 loopback ping 白名单升级为逐命令治理/审批/隔离的受治理 shell；需按 §4.11 做能力面设计并同步治理三族。 | G08 改为「已裁决，需能力面设计」。 |
| **D4** | **先静态补覆盖，P0 修完再跑 Baseline v1** | 第 4 波静态补覆盖已完成；R15 修完 G01/G03 后跑 Baseline v1（**n≥50，4 个核心格**）；当前 v0 只作方向性基线。 | §1.4 覆盖矩阵；§6 基线稳定性限定。 |
| **D5** | **诊断档与 G2 已落盘** | 总报告与裁决档已落盘；`current-note` 已有 2026-11-18 G2 段（其审计计数仍为 v1.0 的 18 条，建议主线程 closeout 同步为 v1.3 29 条）。 | 本报告仍不改写全局现状。 |

> 裁决原文与上下文：`.trae/documents/20261118_模块0_核潜力审计总报告与裁决.md` §二。

## 1. 范围与不回答什么

- 回答：① 潜力兑现了多少；② 还剩多少（分可量化/不可量化）；③ 缺陷有多少、多重、可修面与依赖。
- 不回答：终止语义本身怎么修（R15 在做）；具体代码怎么写（只给入口与验收）。
- 基线：旧核 `opencode serve`（`opencode.exe`）vs 新核 `modules/模块i_EurekaProkaryon`；模型 `deepseek-flash`；每格 21 样本（除非另注）。
- 时间：2026-11-18 18:32–21:20；波 1 隔离双核 rig（4098 / 23337，专用桥 8773 / 8774），未触碰共享 23336 / 8770 / 23333。
- 零改动口径：**审计对象源码（`模块i/session/`、`模块0` 适配层）零改动**。`modules/` 下运行时 `data/` 与他支线（模块12/13）有活动，不属本审计改动；波 2 两切片均只读 + 隔离实例。

### 1.4 覆盖矩阵（U1–U8；波 4 后）

> **计数口径更正**：v1.0 正文曾写「3 维较好 / 4 维部分 / 1 维未测」，与其表内实际「U2 较好、U1/U3/U4/U5/U6 部分、U7 弱、U8 未测」= **1/5/1/1** 不一致。v1.1 以表为准，并补齐波 4 前后对照。

| 维度 | 补前（v1.0） | **补后（v1.1）** | 证据卡 | 残留 |
|---|---|---|---|---|
| U1 轮询替代事件 | 部分 | **已补齐** | W4-01 / W4-02 / W4-03→G13 | 热扫单拍载荷字节 UNKNOWN；看门狗误触发率无 live |
| U2 全量枚举 | 较好 | **已补齐** | W4-11 | 深树续采成本 UNKNOWN |
| U3 串行多跳 | 部分 | **部分（未动）** | （G18；W4-10 交叉） | 子会话全链无 live；桥建会话 46ms 残差仍 UNDECIDABLE |
| U4 兼容双发/双路径 | 部分 | **已补齐** | W4-06 / W4-07 / W4-08 | W4-06 生产接线点未定；动态 dispatch 未 100% 排除 |
| U5 能力未消费 | 部分 | **已补齐** | W4-06 / **G20** | runId 其他消费者未清点；G20 修复前新核 UI 文本不可见 |
| U6 策略参数 | 部分 | **已补齐** | W4-09→N5 / W4-10 | 128 槽吞吐、实际并行量级 UNKNOWN |
| U7 缓存/一致性 | 弱 | **已补齐**（三层=择一，非叠加） | W4-04 / W4-05 | 1820ms 陈旧上界未 live 复核 |
| U8 进程内竞争 | 未测 | **已设计测量（UNDECIDABLE）** | W4-12 | 需 profile；埋点在 R15 写面 |

**汇总**：补前 = **1 较好 / 5 部分 / 1 弱 / 1 未测**；补后 = **6 已补齐 / 1 部分（U3）/ 1 已设计测量（U8）**。全部为静态证据，不含 live。

---

## 2. T1 基线对照（波 1，21 样本/格）

> Δ = 新核 − 旧核；负数 = 新核更快。**B4 为历史窗口、跨窗不可比，已撤下头条；B3/B5/B8 不可比。只有窗内可比行可作参考。**

| 格 | 旧核 p50 / p95 | 新核 p50 / p95 | Δp50 / Δp95 | 口径 | 有效性 |
|---|---|---|---|---|---|
| B1 建会话 | 50.3 / 88.4 | 23.6 / 75.8 | **−26.7 / −12.6** | 直连 | 21/21，可比 |
| B2 prompt 受理 | 35.1 / 72.6 | 33.8 / 63.9 | −1.3 / −8.7 | 直连 | 21/21，可比（噪声量级） |
| B3 首个文本帧 | 1362.4 / 1863.6 | 767.2 / 1175.4 | （−595.2 / −688.3） | 直连 per-session | **不可比（口径更正）**，Δ 仅存档 |
| B4 **自然回合完成**（历史窗口） | 2239.7 / 2939.9（11-18 18:32） | 767.3 / 1187.4（同窗） | （−1472.4 / −1752.5；**跨窗作废**） | 派生 B3 | 21/21，**仅窗口内**；11-19 同臂 0.92–1.18s；**停止见 B9** |
| B5 status 枚举 | 15.0 / 35.0（0 条 / 2B） | 5.2 / 25.5（72 条 / 3385B） | （−9.8 / −9.5） | 直连 | **不可比（语义不同）** |
| B6 消息读 | 18.6 / 25.4 | 5.9 / 7.8 | **−12.7 / −17.6** | 直连 | 21/21，可比 |
| B7 经桥操作（聚合） | 118.6 / 213.6 | 58.7 / 139.8 | **−60.0 / −73.9** | 经桥 | 42/42，可比；create Δ−46.2，prompt Δ−85.2 |
| B8 **5 轮串行工具任务（总时长）** | 14987 / 17636（历史；5 tool） | 3764 / 5189（wave1 仅 9/21、0 tool，不可用） | （不可比/撤回） | 直连 | **不是单次工具调用**；见 §2.2 同窗表 |
| B9 **停止（内核侧 abort→terminal）** | 73.1 / 205.9 | 56.2 / 88.8 | **−16.9 / −117.1** | abort 后观测 | 内核侧停止腿；**人类 D_total 待 wave5b，不得用 B9 替代** |

### 2.1 必须标注的两处更正（否则会读错）

1. **`首 token == 终态` 是器械假象。** wave1 探针把新核终值 `part.text` 与旧核首个 delta 记进同一 `first_token_ms` 字段。逐样本复算：旧核首增量领先其终态 **p50 927.41ms**（n=21，0 例接近 0）；新核 gap **p50 0.04ms**（n=21，20 例 ≤1ms）。⇒ 新核是**批量交付**，不是流式达标；B3 的跨核 Δ 不能读作 TTFT 改善。
2. **B4/B8 标注错误（v1.2）。** B4 是自然回合完成（非停止），2239.7ms 仅 11-18 18:32 窗口历史值，同臂 11-19 为 0.92–1.18s；B8 是 5 轮串行工具任务总时长（非单次调用）。详见 §2.2/§2.3。
3. **`44/53 无 terminal` 部分是器械假象，部分是真缺陷。** wave1 自身 truth.db 里 **53/53** 都有 `session.terminal`（max 8.17s < 探针 16s fail_fast）；全局 `message.user : session.terminal = 160 : 160`。但 wave2 live 复现 **per-session 流 2/5 未投递**（账本 5/5、live 3/5、live 有账本无 0/5）。⇒ 判决层是器械假象（X2），产品层是真实投递缺陷（G01），**两张卡不可合并**。

> 结论：**B4/B8 的跨窗 Δ 全部撤回**。B4 是自然回合完成（不是停止），其 2239.7ms 只是 11-18 18:32 窗口历史值；同臂 11-19 为 0.92–1.18s。窗口内可保留的只有 B1 建会话 −53.1%、B6 消息读 −68.5%、B7 桥操作 −50.5%；B9 是内核侧停止腿（−23.1%，部分可比），**人类 D_total 仍 UNDECIDABLE（pending wave5b）**。

### 2.2 B8 口径：5 轮串行工具任务（不是单次工具调用）

| 臂 | 单轮中位 | 5 轮总时长 | n | 备注 |
|---|---|---|---|---|
| 旧核 eureka | **~3s**（wave5a 口径） | **14.6–19.3s** | 2 valid | `wave5a_clock/raw/_leafA/samples_tools-eureka.jsonl`；实际记录 10 次 tool span |
| 旧核 bare | 1.3–1.5s（round_span） | **8.2–11.3s** | 2 valid | 同目录 `samples_tools-bare.jsonl` |
| 新核 prokaryon | **~0.95s**（DB round median 935–988ms） | **8.4s**（8385ms valid） | 1 valid / 6 attempts | `wave5a_clock/raw/_leafB/tools5/**`；另有 3 个 5 轮 DB 完成样本（8.5s/9.9s） |

> 口径：**表内总时长是“5 轮串行工具任务”的整任务时长**，不是单次工具调用；旧核 eureka 与 bare 的差异主要来自 agent/工具面与逐轮模型开销。

### 2.3 B4 同窗校准（跨窗撤回的依据）

| 窗口 | 旧核 | 新核 | 说明 |
|---|---|---|---|
| 波 1（11-18 18:32） | 2239.7ms | 767.3ms | 历史窗口；**不得跨窗比较** |
| 同臂复测（11-19） | **0.92–1.18s** | **0.69s**（p50 690.9ms） | 四格（真实/最小 config × 有/无 warmup）无一落在 2239.7±10%；约 25% 差（待 UI 确认） |
| provider 同窗 | TTFT 715ms / total 742ms | — | `wave5a_clock/reconcile` §3 |

### 2.4 D_total 口径（终止的人类轴心）

- **定义**：F34 `D_total = t_ui − t_click`，起点=人类真实点击 UI 停止，终点=渲染层 settled；**不以 abort HTTP 响应或核 terminal 事件为终点**。
- **本报告状态**：**已有 S1 H4 = 1602.0ms（人类轴心，n=5）**；S2 H4 = 1068.9ms（n=5）。与 **F34 `D_total` ~0.35s** 属不同实例/判据 ⇒ **UNDECIDABLE(instance/predicate差异，待分解)**；S2 H1/H2 = `BLOCKED(renderer_event_contract_mismatch)`（n=0，不得写 0）。
- **禁止**：不得用 B9（abort→terminal，仅内核侧停止腿）冒充 D_total，也不得把 B9 的 73.1/56.2ms 写成“人类可见停止延迟”。

### 2.5 人类轴心（UI 端到端，v1.3 新增）

> 这些是**人类可见端点**（点击/发送→渲染层可见），不是后台帧。H4 = 点击 UI 停止→终止可见，与 F34 `D_total` 同义。

| 栈 | 端点 | n | p50 | p95 | 说明 |
|---|---|---|---|---|---|
| **S1 旧核 + eureka** | H1 发送→首字可见 | 21 | **1914.4ms** | 2129.1ms | 比核内 ~0.92s 多 **+1014.4ms** |
| | H2 发送→完成可见 | 21 | **2165.0ms** | 2303.2ms | 比核内多 **+1265.0ms** |
| | H4 点击停止→终止可见（D_total） | 5 | **1602.0ms** | 2135.1ms | 逐样本 817.6 / 2142.3 / 1066.4 / 2106.1 / 1602.0 |
| **S2 新核 + eureka** | H1 发送→首字可见 | **0** | — | — | **BLOCKED(renderer_event_contract_mismatch)**；不得写 0 |
| | H2 发送→完成可见 | **0** | — | — | **BLOCKED(renderer_event_contract_mismatch)**；不得写 0 |
| | H4 点击停止→终止可见（D_total） | 5 | **1068.9ms** | 1131.4ms | 比 S1 **−533.1ms**；5/5 核侧 `interrupted` |

**读法**：旧核 UI 人类可见约 **1.9s**（H1/H2），核内只 ~0.92s ⇒ UI 层多约 **1.0–1.26s**。新核 H4 比旧核快 **533ms**，但**新核 H1/H2 无样本**：G20 使文本不可见，不能拿 H4 代替“文本可见”。

> **S2 H4 注**：该栈文本不渲染，`text tail stable` 为空真；终止判据实际为 stop 消失 + 5/5 核侧 `interrupted`；G20 修复后需复测 H4。

### 2.6 F34 `D_total` 对照（不得说谁错）

| 项 | 值 | 状态 |
|---|---|---|
| S1 H4（本波，UI 点击停止→可见） | **1602.0ms** p50（n=5） | OK |
| F34 `D_total` | **~0.35s** | 不同实例/判据 |
| 判定 | **UNDECIDABLE(instance/predicate差异，待分解)** | 不得说谁错 |

**下一步分解**（待后续波）：`click → main → bridge → kernel → terminal → store → commit → DOM` 逐段计时；先统一实例、端点定义、夹具与样本量，再做同窗对照。

---

## 3. T2 缺口台账（29 条，可数）

> 判定类型：能力缺失 / 配置未启用 / 投影策略 / 契约错配 / UNDECIDABLE。层级：语义 / 策略 / 代码。
> 完整字段（证据、修复面、R15 逐文件冲突）见 `final/gaps.json`。**器械假象单列，不计入 29 条。**

### 3.1 计数

| 维度 | 分布 |
|---|---|
| 优先级 | **P0 = 4**（G01/G02/G03/**G20**）；**P1 = 10**（G04/G05/G06/G07/G08/G09/G11/G14 + W4-06/W4-07）；**P2 = 15**（G10/G12/G13/G15/G16/G17/G19 + W4-01/02/04/05/08/10/11/12） |
| 类型 | 能力缺失 8；配置未启用 3；投影策略 8；**契约错配 4（+G20）**；设计选择 5；UNDECIDABLE 1（W4-12）；29 外单列 1（G18） |
| 器械假象 | 3（X1 首 token 口径；X2 44/53 判决；X3 after_seq=-1 当快照） |
| 波 4 并入 | W4-03 整卡并入 G13（第二个轮询消费者）；W4-09 部分并入 N5（容量口径）；W4-10 的 maxDepth 漂移并入 G17 |
| 判定而非缺陷 | 5（状态全表属契约内设计；中断/终态落账健康；B8 p50=0 是混合归因；短回复流式无收益；128 会话是容量上界） |
| UNDECIDABLE | **29 内 UNDECIDABLE 1（W4-12）；29 外单列 1（G18）**；未判定项 19（含 5 条 W4）见 §7.3 |

### 3.2 缺口总表

| ID | 一句话机制 | 类型 | 层级 | 代码定位 | 影响量 | 修复面 | P | 与 R15 的关系/冲突 | 可信度 |
|---|---|---|---|---|---|---|---|---|---|
| **G01** | SSE 每 50ms 新建 TCP 连接 → 本机端口耗尽 → 事件已落账但未送达 | 能力缺失 | 代码 | `http_api.py:749-798`；`event_port.py:348-361`；`router.py:1052-1112` | 16.22 端口/s/流；M*≈6.33 条流；B3 32/53、B8 44/53 流侧未见；live 未投递 2/5 | 连接复用/同进程直读 + 订阅唤醒 + 流数护栏 | **P0** | 同文件：R15 E9 改 SSE 循环、E10 改桥泵；串行 | 高（机制）/ 根因未定 |
| **G02** | 工具轮硬截断 3/4，命中即 failed，无收尾 | 配置未启用 | 策略 | `config.py:94-95,146-153`；`execution.py:746-772` | 默认 3/4 硬截断；账本口径 5 步任务 0% 达成；账本 19/53 截断 | **D1：解除产品硬上限（默认无上限）+ 非计数型安全阀** | **P0** | `config.py` 属 session/**（R15 E7 写面）；串行 | 高（账本）；目标值待 Baseline v1 |
| **G03** | 桥 `/state` 终态会话 503 且慢约 600ms | 能力缺失 | 代码+契约 | `event_port.py:242-265`；`u0_kernel_adapter.py:3026-3045,4371-4412` | 4/4=503，566–628ms；核直连 4/4=200，1.47–3.17ms | 终态写路对齐 V2，或 U0 显式降级投影（s0601） | **P0** | 同文件：R15 E1/E6 的 `_terminal_compat_*`；必须串行 | 高 |
| **G04** | 全局订阅逐会话扇出，每 tick 连接数 = S | 能力缺失 | 代码 | `router.py:1073-1100` | S=50 → 220.92/s（13.6×），1.49s 断 | 单次批量查询/服务端合并游标 | P1 | `router.py` 与 E9 同文件 | 高 |
| **G05** | 无出站端口预算 / SSE 流数容量参数 | 配置未启用 | 策略 | `u0_capacity_params.py`；`http_api.py:749-798` | 生产 10–14 条流 vs M*≈6.33（1.6–2.2× 超） | 单点增出站端口预算 → 流上限 | P1 | **唯一不在 R15 W1 写面的项** | 中高 |
| **G06** | 增量投影缺失：首可见文本 = 整轮结束 | 投影策略 | 契约+代码 | `model_runner.py:592-791`；`execution.py:855-916` | 工具轮提前量 p50 424.5 / p95 1906.6 / max 2248ms；短回复≈0 | delta_sink + 执行面 batching；**G07 未解除不得实施** | P1 | `execution.py` 与 E7/E9/E12 同文件；契约与 E7b 同域 | 高（上界）/ 端到端未测 |
| **G07** | 契约与测试钉死「一条 part.text、无 delta」，且契约字面漂移 | 契约错配 | 契约 | `architecture_contract@1.json:43-57,59-83`；`test_a1_model.py:242-244,262,629-633` | 不解除则 G06 无法合规实施 | 契约+测试同批；升公共契约走 s0601 MINOR | P1 | 与 E7b 契约版本串行；是否同文件族 UNDECIDABLE | 高 |
| **G08** | bash 只允许 loopback ping | 能力缺失 | 代码+治理 | `builtin_tools.py:7,49,90-106,237,535-598` | B8 25/53（47%）合法拒绝；旧核 5/5 | **D3 已裁决：完整受治理 shell（逐命令治理/审批/隔离）；需能力面设计** | P1 | session/**（E7 写面）；串行 | 高（机制）；设计待出 |
| **G09** | aep_lease 终态不释放 | 能力缺失 | 代码 | `execution.py:1014-1042,431,476-483,1162-1176` | 账本 231/231 active、0 released；两库分别 4/4、3/3（active/total） | request_terminal 之后 release；注意 FENCING_STALE | P1 | R15 E12 已做「过期回收」，须对齐时序 | 高 |
| **G11** | task 异常分支不 interrupt child | 能力缺失 | 代码 | `builtin_tools.py:721-726` | UNKNOWN；与 G09 叠加成永久孤儿 | 补 `_safe_interrupt`（约 3 行） | P1 | session/**（E7）；串行 | 中（静态） |
| **G14** | readmodel 未接入；catch_up 3617ms 阻断 | 投影策略 | 契约+代码 | `router.py:1019-1044,946-1016`；`readmodel_contract@0 §五` | 重放 29–31ms/176KB vs 读模型 0.098–0.809ms/15.3KB（≈200× 热中位）；catch_up 3617.6 vs rebuild 241.5/304.6ms | catch_up 批事务先行，再评估接入 | P1 | `router.py` 与 E9；串行 | 高（数值）/ 高（风险） |
| **G10** | `_sessions` 只增不删、无上限 | 能力缺失 | 代码 | `execution.py:288,453,1453,307-314,1268-1287` | UNKNOWN（缺长跑曲线） | 终态/空闲/超时卸出，读面回落账本 | P2 | 与 E12 同文件 | 中 |
| **G12** | run_start_seq 桥不采信而预读 `/state` | 投影策略 | 代码 | `u0_http_bridge.py:4738-4809,5289-5303,6055-6060` | 终态会话白付约 610ms，出口 12/12 null；prompt +551ms | 采信核字段；根治需 additive 回传（s0601） | P2 | 同文件 E1/E3/E6/E10；串行 | 高 |
| **G13** | `fetch_session_busy` 实为全量拉取 + 客户端过滤；渲染哨兵每 5s 打同一全表（W4-03 并入） | 投影策略 | 代码 | `u0_kernel_adapter.py:1792-1818,1821-1843`；`router.py:1019-1044`；`turnConvergenceSentinel.ts:71-79` | N=103：8.429ms/4842B vs 1.739ms/374B（4.85×）；哨兵 1 req/5s/活跃回合 | 定向 `/state` 或 `state=busy`；哨兵改单会话/订阅 | P2 | 同文件 E1/E6 + E9；串行；渲染层不在 R15 写面 | 高 |
| **G15** | 读路径失败被误标 SHARD_DOWN；SSE 先 200 后塞错误再 EOF | 契约错配 | 代码+契约 | `event_port.py:348-361`；`http_api.py:487-495` | 10048×36、SHARD_DOWN×12、10053×11 | 新码 + 流内显式 error 帧（s0601 MINOR） | P2 | 与 E9/E6 同域；串行 | 高 |
| **G16** | 桥可丢弃 delta 分类只认旧核 v1 名 | 投影策略 | 代码 | `u0_http_bridge.py:2007-2017` | UNKNOWN（G06 上线后触发） | 映射/加入集合/直通三选一 | P2 | 同文件 E6/E10；串行 | 中 |
| **G17** | 嵌套深度默认 2 + task 同步阻塞 ≤600s | 配置未启用 | 策略 | `builtin_tools.py:244-249,664-672,699-706,719-747` | UNKNOWN（无 live 嵌套） | 先修 G09/G11 再放开；同步→异步属架构面 | P2 | session/**（E7）；串行 | 高（常量） |
| **G19** | `tool_intent` 硬门：未命中工具词即 tools=None | 投影策略 | 策略 | `execution.py:743-745`；`tool_intent.py:19-73,76-80` | UNKNOWN；B8 全 true 排除其为 B8 成因 | 词表扩展或默认可视工具（策略取舍，需治理决策） | P2 | `execution.py`；串行 | 高（静态） |

### 3.2b 波 4 新增缺口（10 条）

| ID | 一句话机制 | 类型 | 层级 | 代码定位 | 影响量 | 修复面 | P | 与 R15 的关系/冲突 | 可信度 |
|---|---|---|---|---|---|---|---|---|---|
| **W4-01** | 活跃回合期 1s 直连核轮询首屏 200 行登记子会话 | 投影策略 | 代码 | `EurekaAgentService.ts:9430,9443-9464,9787-9794` | 1 req/s/进程；200 行/拍；载荷字节 UNKNOWN | tick 改订阅/since 增量；热扫降为低频兜底 | P2 | 同文件 E2/E3/E11 串行；本卡行段不在 Q-1 区段 | 已证实 |
| **W4-02** | 90s 零事件看门狗反查 `/message` 全投影并重臂 20 窗 | 设计选择 | 代码 | `EurekaAgentService.ts:115-125,1704-1758,1862-1901` | 90s/窗；10s 超时；3 次退避；≈30min 上限 | 证据源换 `/state` 或 canonical 帧；保留失败关闭 | P2 | 同文件串行；行段不在 Q-1 | 已证实 |
| **W4-04** | 1200ms 是 mirror 有效期（seed 龄），非等待窗；三层择一 | 设计选择 | 代码 | `EurekaAgentService.ts:4256-4263,4558-4580,4690-4712` | 最坏陈旧≈1820ms（相加，非串行） | 仅语义澄清，不单独改值 | P2 | 是（Q-1 常量邻域；E2/E3/E11） | 已证实 |
| **W4-05** | 桥 500ms 微缓存单键；`fresh=1` 仅停止链消费 | 设计选择 | 代码 | `u0_capacity_params.py:149`；`u0_http_bridge.py:5246-5265,7800-7820` | TTL 500ms；fresh 生产消费方 1 处 | 如需分键改键构造；其余读者按需扩消费者 | P2 | 是（E3/E6/E10） | 已证实 |
| **W4-06** | canonical 终态无生产消费者；判据只读 `status` ⇒ 只落 settling；状态机不读 runId | **能力缺失** | 代码 | `subagentState.ts:294-311,684-688`；`u0_http_bridge.py:4134-4137,4161-4182` | 生产调用点 0；R15 E14 旁证 `fast_terminal` 0/21 | `:294-311` 增 `state==='terminal'` + runId 门；补生产接线点 | **P1** | 消费侧不在写面；canonical 形状由 E6/E10 定义 | 高（静态） |
| **W4-07** | mirror 直连核且静默回落 4096，与 manager 的 fail-closed 互斥 | **契约错配** | 代码+契约 | `EurekaAgentService.ts:9600,9596-9599`；`OpenCodeKernelManager.ts:231-234,384-397` | 回落值 1；直连点 ≥5；桥能力全绕 | 同源 resolve + 空值 fail-closed，或改走桥 | **P1** | 同文件 E2/E3/E11 串行；行段不在 Q-1 | 高 |
| **W4-08** | 子会话身份靠 title 正则互认；账本只覆盖 fork/branch/compact | 设计选择 | 代码 | `u0_task_subagent_synthesizer.py:56,229-238`；`builtin_tools.py:690-704` | 正则 1 条；账本覆盖 3 类 | 改结构化判据（parentID）；评估 spawn 入账 | P2 | 模块i session/** 属 E7；synthesizer 不在 | 已证实 |
| **W4-10** | 并发 0/0 = 不设硬上限；但 `task` 同步阻塞父 worker ≤600s ⇒ 每父并行度 1 | 设计选择 | 策略 | `builtin_tools.py:244-249,664-747`；`u0_subagent_batch.py:164,188-201` | 每父=1；600s；深度 2；实际并行 UNKNOWN | 同步→异步（§4.11）；maxDepth 契约对齐（并入 G17） | P2 | session/**（E7） | 高 |
| **W4-11** | 集群树 BFS 单次 ≤256 节点/2s；逐节点查 parent 索引 | 投影策略 | 代码 | `useChildSessions.ts:39,42,175-240`；`api/agent.ts:256-266` | 256/2000ms；调用数=节点+1 | 批量子树端点或消费事件行载荷 | P2 | 否（渲染层不在 R15 写面） | 已证实 |
| **W4-12** | 桥单全局 loop + handler 阻塞 + 长等待占线程池，与请求处理同进程 | UNDECIDABLE | 代码 | `u0_http_bridge.py:259-288,551-645,6285,7792-7859` | `UNKNOWN(no_profile)` | 先按 §7.4 测量设计执行；埋点走只读旁路 | P2 | 部分（u0_http_bridge 属 E1/E6/E10） | UNDECIDABLE |

**并入映射（不重复计数）**

| 波 4 卡 | 并入 | 方式 | 说明 |
|---|---|---|---|
| W4-03 | **G13** | 整卡并入 | 渲染哨兵 5s 全表 busy 是 G13 的第二个消费者；轮询成本同根；其「假终态」残留归 W4-06 |
| W4-09 | **N5** | 部分并入 | 128 槽计数对象=非终态会话（含子会话）；满槽先等 5s 再 409；缩容 −1 片/次且 5000ms cooldown |
| W4-10（maxDepth） | **G17** | 子项并入 | public `maxDepth` 默认 0（不设硬上限）vs 核默认 2，契约与实现漂移 |

| **G20** | 新核 SSE 事件名与桥/主进程映射不匹配 → 助手文本实时不可见 | **契约错配** | 契约+代码 | `u0_http_bridge.py:2843-2848`；`EurekaAgentService.ts:785-813` | S2 H1/H2 n=0 `BLOCKED(renderer_event_contract_mismatch)`；`.message-assistant=0`；store block=`unknown`；核内 681/855/867ms 已完成 | 桥补 `part.text→session.next.text.*` 生命周期；主进程 TYPE_MAPPERS 兼容；`session.idle` 后强制 GetHistory | **P0** | 与 R15 重叠：u0_http_bridge（E1/E6/E10）、session/**（E7/E9）、EurekaAgentService（E2/E3/E11） | 高（S2 live 四证） |

### 3.3 器械假象（不计入产品缺陷）

| ID | 现象 | 真相 | 后果 |
|---|---|---|---|
| X1 | 新核「首 token == 终态」 | 旧核首帧=delta，新核首帧=终值；同字段跨核语义不同 | 误判「流式已达标」 |
| X2 | 「44/53 无 terminal」 | wave1 自身账本 53/53 有 terminal；是流侧 16s 单证据判决 | 误修核终态写路；但不得放过 G01 |
| X3 | `/api/event?after_seq=-1` 被当快照读 | 它是长连 SSE；`read()` 会挂到断流 | 同一数据可读出 1/5 vs 5/5 相反结论 |

### 3.4 判定而非缺陷（避免误修）

- **状态全表**是新核契约内设计（`type != idle` 即 busy），8 处消费点语义一致；成本问题才是 G13。
- **中断本身是快的**（p50 56–63ms），终态必然落账（被 prompt 的 160 个会话全部有 terminal，事件行 180:180、0 孤儿；53/53）；「终态不可达」归 G01 投递。
- **B8 p50 tool=0** 是 47% 工具面拒绝 + 36% 轮次截断 + 2 瞬时失败；`tool.call/tool.result` 64/64 配对，记账无丢失。
- **短回复流式无收益**（chunks=1）；流式验收必须用工具轮/长回复。
- **128 个非终态会话（含子会话）**（16/片×8 片）是容量上界，不是缺陷；满槽先等 5s 再 409，缩容 −1 片/次且 5000ms cooldown。

### 3.5 两条消费侧断点（W4-06 / W4-07，单独成节）

> 这两条不是「能力缺失」，而是**新核能力已到位、消费方仍按旧核假设接线**；它们与 G01（事件没送达）不同根，**不能合并修**。R15 E14 已旁证：canonical 已送达、`historicalSuppressed=0`，但 `fast_terminal` 0/21。

**W4-06 · canonical 终态在 UI 侧没有生产消费者**
- **机制**：`mapKernelEvent` 只被 `subagentState.ts:685` 调用；`ingestKernelEvent` 在 cherry `src` 生产源码 5 处（另有历史探针 1 处）= 1 定义 + 4 测试，**生产 0 调用**；`session.status` 判据只认 `busy/running/idle`，不读 `state`/`runId`/`terminal`。canonical `{state:terminal,status:idle}` 只落 `settling`，之后仅 Madoka/block status 驱动（`session.idle` 同样只经 `ingestKernelEvent`，生产 0 调用）。
- **代码位**：`subagentState.ts:294-311,684-688`；canonical 形状 `u0_http_bridge.py:4134-4137,4161-4182`。
- **与 G01 的不同根**：G01 是「事件没到」；本卡是「到了没人读、读了不认」。G01 修好后本卡仍在（E14 旁证）。
- **验收判据**：注入 canonical terminal 帧 → 状态机进入 terminal（非 settling）；旧 run 不封新 run（runId 门）；生产接线点存在且可被 R15 后的新支线验收。

**W4-07 · mirror 静默回落 4096，形成第二条暗路**
- **机制**：同进程两套端点策略：`OpenCodeKernelManager.ts:231-234,384-397` 严格 fail-closed「prokaryon 不得回落 4096」；`EurekaAgentService.ts:9600` 却 `?? 'http://127.0.0.1:4096'`。**准确边界**：`??` 只对 `null/undefined` 生效；环境变量未设置 ⇒ 静默用 4096；显式空串 ⇒ 相对 URL 解析/连接失败（仍无 fail-closed）。
- **影响**：只要回落不消除，「4096 不在路径上」不成立；旧核在线时会把旧核会话登记进委派树（污染 K2C=0），并绕掉桥的令牌/合流/投影/计数器（失败不计数，`/healthz.bridgeCounters` 不可见）。
- **与 G01 的不同根**：G01 是核内 SSE 连接风暴；本卡是**主进程绕过桥**的另一条路径；G01 修好后本卡仍在。
- **验收判据**：未设置 env 时不再出现 4096；空值 fail-closed 且有诊断；≥5 个直连点统一走同源 resolve 或桥；桥计数器可见。

### 3.6 G20 人类可见文本断点（P0，v1.3）

- **机制**：prokaryon SSE 发 `message.user` / `session.status` / `message.assistant` / `part.text` / `session.idle`；桥 `DELTA_EVENT_TYPES` 只认 `session.next.text.delta` / `session.next.reasoning.delta`（`u0_http_bridge.py:2843-2848`）；主进程 `TYPE_MAPPERS` 只映射 `session.next.text.*`（`EurekaAgentService.ts:785-813`）⇒ `part.text` / `message.assistant` 返回 null ⇒ assistant block `unknown`、`.message-assistant=0`。
- **证据**：S2 `binding_fix.md` §2；核 truth user 1 + assistant 1（text `OK`，completed），DOM `.message-assistant=0`，store block `unknown`，GetHistory 在 turn 开始附近只取一次、`session.idle` 后不重取。
- **与 G01 不同根**：G01 是事件没送达；G20 是事件到了但消费方不认（映射契约不匹配）。G01 修好后 G20 仍在。
- **修复面**：① 桥侧补 `part.text` → `session.next.text.*`（delta/started/ended）；② 主进程 TYPE_MAPPERS 兼容 prokaryon 名称；③ `session.idle` 后强制 GetHistory 重取。涉及契约/桥/主进程，须 s0601 + 契约测试 + R15 后串行。

---

## 4. T3 潜力瀑布（估算；每项都标推导式）

> 不同流量/操作不可相加；本表按轴分组，不提供跨轴总和。实心=已实测，斜纹=估算；G18 为 UNDECIDABLE，单列且不给条形。

| ID | 项 | 类型 | 现值 | 回收后（估算） | 收益 | 推导式 | 前提 | 可信度 |
|---|---|---|---|---|---|---|---|---|
| G2 | 工具轮次解除硬上限（D1） | 能力 | 账本口径 0% 达成；默认 3/4 硬截断 | **默认无上限 + 非计数型安全阀** | **目标 0%→≈100%**（不用固定轮次上限；待 Baseline v1） | D1：工具轮次不设产品硬上限；无进展/墙钟/资源/interrupt 安全阀 | session/config.py（R15 后/令牌）；与 G01 资源压力同步 | 高（机制）；目标值待 Baseline v1 |
| G3 | 桥终态读取 | 感知延迟 | 503 + 566–628ms | 200 + 1.47–3.17ms | **−约 600ms/次；失败→成功** | 597−2≈595ms（597=桥 4 样本 565.9/584.2/610.4/628.5 中位）；4/4→0/4 | 契约对齐或降级投影（s0601） | 高（时延）/ 中（修复形状） |
| G6 | 增量文本投影 | 感知延迟 | 工具轮首可见 = 2657ms | **回收后 2232.5ms（p50 差口径：2657−424.5）；理论下界 1873.5ms（p50 ttft）** | **p50 −424.5ms / p95 −1906.6ms / max −2248ms**；短回复≈0 | 回收后 = latency−ttft = 2232.5ms；理论下界 = ttft p50 1873.5ms；两者并列 | G07 + batching + 桥落点 | 高（上界）/ 端到端未测 |
| G1 | SSE 连接复用 | 容量/吞吐 | 16.22 端口/s/流；M*≈6.33 | 端口消耗→~0；流数数十级 | 可持续流 **6.33→数十**；未送达退场 | M*=C/r=102.7/16.22≈6.33；复用后 r→0 | 连接复用 + 订阅唤醒 | 高（机制）/ M* 环境相关 |
| B02 | status 枚举定向化 | 吞吐/读面 | 8.429ms / 4842B（N=103） | 1.739ms / 374B | **−79% 时延 / −99% 体积（4.85×）** | 8.429/1.739=4.85 | 定向 `/state` 或 `state=busy` | 高 |
| G4 | 全局订阅去扇出 | 容量 | 220.92 端口/s（S=50），1.49s 断 | O(1) 上游（派生） | **端口消耗 O(S)→O(1)** | 220.92/16.22≈13.6× | 批量查询/服务端合并 | 高 |
| G14 | readmodel 读面 | 吞吐/读面 | 29–31ms / 176KB | 0.098–0.809ms / 15.3KB（热中位 0.144） | **≈200× 时延（热）/ ≈11.5× 体积** | 29.9/0.144≈208；176000/15264≈11.5 | catch_up 批事务（3617.6→241.5/304.6ms） | 高（数值）/ 高（风险） |
| G18 | 桥建会话残差 | 感知延迟 | 桥 62.7–78.9ms vs 直连 16.7–19.5ms | UNKNOWN | 上限 ≈46ms（**不计入合计**） | 78.906−19.489≈59.4；62.666−16.700≈46.0 | 桥内分段计时 | UNDECIDABLE |
| G9 | lease/会话回收 | 容量/稳定性 | 231/231 active，0 released | 终态释放 + 有界淘汰 | UNKNOWN（防长跑泄漏） | 无长跑曲线 | request_terminal 后 release | 中 |
| G8 | bash 能力 | 能力 | 仅 ping；25/53 拒绝 | 受治理 shell（D3 已裁决，需能力面设计） | UNKNOWN（能力恢复） | 无能力数值基线 | §4.11 能力面设计 + 治理三族同步 | 高（机制）/ 未定量 |

**潜力的一句话**：可量化的回收集中在三处——**可靠性**（G1/G4/G5）、**能力**（G2/G8）、**读面/感知**（G3/G6/G14）。其中 G2 是「解除硬上限 + 安全阀」，仍属配置/策略面；G1/G3/G6/G14 都需要与 R15 共享写面或走契约。

---

## 5. 适配路线（v1.1，按 D1–D4 重排）

> **D2：G01/G03 归 R15 修完后的新适配支线，不并做。** **D1：工具轮不设产品硬上限。** **D4：P0 修完再跑 Baseline v1。**
> **建议顺序（非裁决）：G02 → G01 → G03 → G08**。G02 因零契约改动前置；若新支线 owner 选择 G01 前置，不构成冲突。
> 写面铁律：**除 G05（`u0_capacity_params.py`）外，所有落地项与 R15 写面重叠**（`session/**`、`aep/**`、`contracts/**`、`u0_http_bridge.py`、`u0_kernel_adapter.py`、cherry `EurekaAgentService.ts`）；必须串行，不能并行抢写。

### 第 0 步 · R15 终止语义收口（不是本报告的活）

R15 W1/W2 已多叶闭合；A-1 仍 `BLOCKED(shared_core_restart)`；A-2/A-3 已于 16:28 以独立栈复测 n=21 并 FAIL（A-2 `fast_terminal` 0/21；A-3 p95 196ms）。**先等 R15 写面冻结（至少 E1/E3/E6/E9/E10/E12）**，再开第 1 步。

### 第 1 步 · 新适配支线（D2；P0 四项 → G08 能力设计）

| 顺序 | 项 | 做什么 | 为什么现在 | 入口 | 写面冲突 | 验收（复用哪一格） | 风险 / 回滚 |
|---|---|---|---|---|---|---|---|
| **1** | **G02 解除硬上限（D1）** | 工具轮默认**无上限**；保留无进展检测 / 单 run 墙钟与资源预算 / 人类或治理 interrupt；安全阀不得表述为轮次上限 | 零契约改动，先把「5 步任务必败」解除；D1 已裁决 | `session/config.py:94-95`；执行面安全阀 | 与 R15 重叠：`session/**`（E7）；串行/令牌 | wave5a **B8 5 轮任务 8.4s** + 波 2 `arm_new_default_*`；5 步任务账本 0% → 目标≈100%（Baseline v1 复核） | 轮次放开放大 token/事件压力；须与 G01、资源预算、治理 interrupt 同步；回滚 = 恢复默认上限 |
| **2** | **G01 事件可靠投递** | SSE 连接复用/同进程直读 + 订阅唤醒 + 流数护栏；消除「写入未送达」 | 影响观测稳定性与一切后续基线；R15 A-2/A-3 已 FAIL，但 G01 不是该次复测的阻塞项 | `event_port._get`、`http_api._serve_sse`、`router.fetch_events_multi` | 与 R15 重叠：E9/E10 同文件；串行 | 波 1 **B3/B4/B9** + A2；B3/B4 valid 达 21/21、B9 21/21；端口速率 16.22/s → ~0 | 长连接限池/超时；回滚 = 保留 50ms 轮询开关 |
| **3** | **G03 终态契约统一** | 终态写路对齐 V2，或 U0 显式降级投影；**s0601 + 人类裁决** | 桥终态读 503/600ms 是消费者硬失败；D2 归本支线 | `event_port.request_terminal` 或 `u0_kernel_adapter.fetch_session_state` | 与 R15 重叠：E1/E6 同函数区段；串行 | 波 2 `c1b`：桥 4/4=200 且 ≤5ms；核直连仍 200 | 改终态写路影响事务/幂等/租约；回滚 = 保留轻量写路 |
| **4** | **G20 人类可见文本映射（P0）** | 桥补 `part.text→session.next.text.*` 生命周期；主进程 TYPE_MAPPERS 兼容；`session.idle` 后强制 GetHistory | G20 使新核 UI 文本实时到达率 0；H1/H2 无法采样 | `u0_http_bridge.py:2843-2848`；`EurekaAgentService.ts:785-813` | 与 R15 重叠：E1/E6/E10 + E7/E9 + E2/E3/E11；串行 | S2 H1/H2 从 `BLOCKED` 变为可采；注入 `part.text` 后 `.message-assistant>0`；旧核 S1 H1/H2 对照 | 映射错误会重复渲染/队列膨胀；回滚 = 保留旧 mapper |
| **5** | **G08 受治理 shell 设计（D3）** | 由 ping 白名单升级为逐命令治理/审批/隔离的完整 shell；**先做能力面设计**，不是立即放开 | D3 已裁决；B8 近一半失败是工具面不可达 | `builtin_tools.py:535-598`；治理三族同步 | 与 R15 重叠：`session/**`（E7）；串行 | B8：25/53 拒绝 → 0；旧核 5/5 对照 | 风险面放大；治理须同步；回滚 = ping-only |

### P1（第 1 步之后，按优先级；10 条 = 原 8 + W4-06/W4-07）

| 顺序 | 项 | 为什么现在做 | 入口 | 与 R15 写面冲突 | 验收（复用哪一格） | 风险 / 回滚 |
|---|---|---|---|---|---|---|
| P1-1 | **W4-06** canonical 终态消费（UI 收口） | 新核能力已送达但 UI 不读；G01 修好后仍存在 | `subagentState.ts:294-311,684-688`；补生产接线点 | 消费侧不在 R15 写面；canonical 形状由 E6/E10 定义 → 与 E6 契约同批 | 注入 canonical terminal → terminal（非 settling）；旧 run 不封新 run | 接线点若落在 Q-1 未列文件 → 闸门包；回滚 = 保留 legacy 分支 |
| P1-2 | **W4-07** mirror 去 4096 暗路 | 不消除回落，「4096 不在路径上」不成立；旧核在线会污染委派树 | `EurekaAgentService.ts:9600`；与 `OpenCodeKernelManager` 同源 resolve | 同文件 E2/E3/E11 串行；行段不在 Q-1 | 未设置 env 不再 4096；空值 fail-closed；直连点统一；桥计数器可见 | 改走桥需核桥有 list/get 路由；回滚 = 保留旧 resolve |
| P1-3 | **G04** 全局去扇出 | G01 修后仍会因 S 放大复发 | `router.fetch_events_multi` | `router.py`（E9）串行 | A2 `run_globalfan50`：220.92/s → O(1) | 游标需独立；回滚 = 保留 fan-out |
| P1-4 | **G05** 容量参数 | 唯一不占 R15 写面，可并行准备 | `u0_capacity_params.py` 单点 | **不重叠**（唯一例外） | A2 `run_saturate` 标定流上限 | 上限过小拒绝合法多标签；回滚 = 放宽 |
| P1-5 | **G06+G07** 增量投影（同批） | 收益最大；G07 未解除不得实施 | `model_runner` + `execution._append_assistant` + 契约/测试 | `execution.py`（E7/E9/E12）、`contracts/**`（E7b） | A1 `probe4`：首可见提前 p50 424.5ms；短回复≈0 | 写放大/fencing；回滚 = delta_sink 默认 None |
| P1-6 | **G08** 受治理 shell 能力设计（D3） | D3 已裁决；B8 近一半失败是工具面不可达 | `builtin_tools.py:535-598`；治理三族 | `session/**`（E7）串行 | B8：25/53 拒绝 → 0；旧核 5/5 对照 | 风险面放大；回滚 = ping-only |
| P1-7 | **G09** lease 终态释放 | 与 E12 过期回收互补 | `execution.py:1014-1042` | 同文件 E12；串行 | `sql_lease_new*` active→released；不触发 FENCING_STALE | 回滚 = 仅保留 E12 |
| P1-8 | **G11** 孤儿 child | 3 行修复；与 G09 叠加放大泄漏 | `builtin_tools.py:721-726` | `session/**`（E7） | 故障注入：child 被 interrupt | 低；回滚 = 移除 interrupt |
| P1-9 | **G14** readmodel（先批事务） | 读面 200×，但 3.6s 首投影会反压 | `router.py` + `catch_up` | `router.py`（E9） | `b3_offline`：catch_up ≤350ms 后再接 | 高；回滚 = 仍走账本 |

> 注：G06/G07 是 2 条缺口合并为 1 行，故 9 行对应 10 条 P1；G17 仍属 P2（见下）。

### P2（W4 其余 + 原 P2）

| 项 | 入口 | 与 R15 冲突 | 验收 | 风险 / 回滚 |
|---|---|---|---|---|
| **W4-01** 1s 热扫 | `EurekaAgentService.ts:9449-9464,9787-9794` | 同文件 E2/E3/E11 串行 | 1 req/s → 订阅/since；200 行/拍降为增量 | 事件通路未修前保留低频兜底 |
| **W4-02** 90s 看门狗 | `EurekaAgentService.ts:1862-1901` | 同文件串行 | 证据源换 `/state`/canonical；保留失败关闭 | 误触发率需 live |
| **W4-04** 1200ms 语义 | `EurekaAgentService.ts:4256-4263` | Q-1 常量邻域（E2/E3/E11） | 仅注释/语义澄清，不改值 | 不单独调小 |
| **W4-05** fresh 消费者 | `u0_http_bridge.py:5246-5265`；`EurekaAgentService.ts:4856` | E3/E6/E10 | 需要新鲜度的读者显式带 fresh | 不砍 500ms 缓存 |
| **W4-08** title 正则 / 账本 | `u0_task_subagent_synthesizer.py:56`；`u0_capability_ledger.py:57-63` | 模块i session/**（E7） | parentID 结构化判据；spawn 入账评估 | 先改消费方，避免打断登记 |
| **W4-10** 每父并行度（含 **G17** 深度/maxDepth 契约漂移） | `builtin_tools.py:244-249,719-747`；public `subagent_limits` | `session/**`（E7） | 同步→异步后每父 >1；三层链与 maxDepth 对齐 | 架构面 §4.11 |
| **W4-11** 集群树 BFS | `useChildSessions.ts:175-230` | 否 | 批量子树/事件行载荷 | 深树续采成本 |
| **W4-12** 桥内排队 | `u0_http_bridge.py:259-288,6285,7792-7859` | E1/E6/E10（只读测量） | §7.4 四值判据 | 无 profile 前不报红 |
| **G10/G12/G13/G15/G16/G19** | 见 §3.2 | 与 R15 重叠（E1/E6/E9/E12） | 见 §3.2 各行 | 见 gaps.json |

### 5.1 「不要做」清单（含波 4 追加）

1. **不要先优化 renderer / D_DOM。** 那是 R15 写面；本审计无渲染层基线。
2. **不要在没有契约变更的情况下改 `public/` 或私发 `part.text.delta`。** 先 G07；升公共契约走 s0601。
3. **不要用固定 sleep / 加大超时兜底 SSE 丢帧。** 验收看端口速率与 `ledger_but_not_live`。
4. **不要把 M*≈6.33 当硬常数。** 环境相关，按实例标定。
5. **不要按「事件没写」方向修核终态写路。** 账本 53/53、事件行 180:180。
6. **不要在 R15 未冻结前改 `u0_http_bridge.py` / `u0_kernel_adapter.py` / `session/**`。** 同文件单写。
7. **不要用短回复（"OK"）做流式 A/B。** chunks=1，收益≈0。
8. **不要把 readmodel 直接接上读路径。** catch_up 3617.6ms 会反压。
9. **不要放开 bash / 嵌套深度而不配套治理。** D3 已裁决 shell，但需能力面设计 + 治理三族。
10. **不要把 BLOCKED / UNDECIDABLE 写成 PASS。**
11. **不要把 1200ms 当等待窗去调小**：它是 mirror 有效期；调小只会让快路径更常失效。
12. **不要为了修 stop 空转去删 500ms 桥缓存**：fresh 通道已存在，缺的是消费者。
13. **不要把 title 正则当缺陷直接改掉**：它是兼容层设计；先改消费方判据（parentID）。
14. **不要在未测前宣布「桥进程内会排队」**：W4-12 只是机制可能。
15. **不要把 W4-06 与 G01 合并修**：G01 是事件没到，W4-06 是到了没人读/读了不认。

## 6. 证据与复算

> **D4 基线口径**：当前 v0（n=21）只作**方向性基线**，冻结不可用（p95≈第二大值；G01 污染新核样；B4 为历史窗口/存活样本）。R15 修完 G01/G03 后跑 **Baseline v1：n≥50，4 个核心格**，才作回归门。

| 证据 | 路径 | 说明 |
|---|---|---|
| 波 1 汇总 | `wave1_baseline/summary.json` | 9 格 p50/p95/min/max/bytes/status |
| 波 1 原始 | `wave1_baseline/raw/B{1..9}_{old,new}.jsonl` | 每样本一行；B3/B4 同源 |
| 波 1 自检 | `wave1_baseline/selfcheck.json` | 从 raw 复算 rows/valid/reasons |
| 波 1 红先证 | `wave1_baseline/redfirst.json` | 每格 RED+GREEN 均 true |
| 波 1 装置 | `wave1_baseline/raw/_adapter/<cell>_<kernel>/**` | F40 九件证据（权威） |
| 波 2 事件 | `wave2_deepdive/events_stream/{FINDINGS.md,findings.json}` | 11 张卡 + 叶证据 |
| 波 2 能力/读面 | `wave2_deepdive/capability_read/{FINDINGS.md,findings.json}` | 11+10 张卡 + 叶证据 |
| 机器可读 T1/T3 | `final/metrics.json` | 由 `final/scripts/build_metrics.py` 生成 |
| 机器可读 T2 | `final/gaps.json` | 28 缺口 + 假象 + 未判定 + 覆盖检查（42 卡） |
| 波 4 增量 | `wave4_coverage/{ADDENDUM.md,addendum_gaps.json,REPORT_DELTA.md}` | 12 张 W4 卡、覆盖矩阵、U8 测量设计 |
| 波 5a 时钟对账 | `wave5a_clock/reconcile/README.md`、`raw/leafB.json`、`raw/_leafA/samples_tools-*.jsonl` | B4 同窗 0.92–1.18s；B8 5 轮 14.6–19.3 / 8.2–11.3 / 8.4s |
| 波 5b 人类轴心 | `wave5b_humanaxis/{s1_scale,s2_scale,s2_scale_fixed}/**` | S1 H1/H2/H4；S2 H4；H1/H2 BLOCKED(renderer_event_contract_mismatch)；G20 根因 |
| 独立复核 | `final/VERIFY_leaf.md`、`final/VERIFY.md` | 逐项复算与处置 |

> **红先证覆盖力说明**：wave1 `redfirst.json` 的 18 条 RED 共用同一断言模板（`negative latency`），只能证明「探针能红」，覆盖面有限；各格真正的区分力来自 `selfcheck.json` 的 valid/invalid 原因分布与波 2 各自的专项红先证。

**复算入口（波 1 单格，等价于 README §7）**：

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/kernel_potential_audit/wave1_baseline/rig/probe_cell.py `
  --script-arg --cell --script-arg B4 --script-arg --kernel --script-arg new `
  --script-arg --base --script-arg http://127.0.0.1:23337 `
  --script-arg --out --script-arg test_reports/kernel_potential_audit/wave1_baseline/raw/B4_new.jsonl `
  --script-arg --n --script-arg 21 `
  --case-timeout-s 280 --whole-timeout-s 295 `
  --approved-overrun --approval-ref wave1-baseline-human-authorized --stall-s 60
```

**本报告的数值复算（只读，无 live）**：

```powershell
python test_reports/kernel_potential_audit/final/scripts/build_metrics.py
```

**T1 每格 → 证据**：B1/B2/B5/B6 = `raw/<cell>_{old,new}.jsonl`；B3/B4 = `B3_*.jsonl`（B4 由 B3 派生）；B7 = `B7_*.jsonl`；B8 = `B8_*.jsonl` + `_adapter/B8_*`；B9 = `B9_*.jsonl`。

---

## 7. 口径与陷阱

### 7.1 器械假象（3 条）

见 §3.3。共同点：**把观测面当产品面**。处置：终态判决必须同附账本行；跨核指标必须同字段同语义；SSE 端点必须消费到明确终止条件。

### 7.2 环境相关项（不是常数）

- 本机 TCP 动态端口范围是 **1024–15000（13977）**，不是默认 49152–65535；可用端口 13315 vs 默认约 16384（少约 19%）。
- TIME_WAIT 实测 **120.1s**；有效端口上限 ≈12330；C≈102.7 连接/s。
- 生产共享实例在审计期长期持 **10–14 条 SSE**，端口池贴顶。wave1 的「1 条流不触发 10048」RED 前提在当前机器上不成立（实测 1 条流 7.42s 即断）。
- ⇒ **M*≈6.33 是清空假设下的下界**；「必然触发流数」= 当前不可判定（U13）。

### 7.3 UNDECIDABLE 清单（21 条）

G01 根因（游标/订阅时序/写帧三选一）；G18 桥内 46ms；`aep/pool.py place()` 行号与扩片策略；G10 影响量级；G11 无故障注入；per-run 预算契约影响与 env 注入唯一落点；`error_code` 与 public 草案错配；前端能否渲染增量；增量端到端收益是否等于 ttft；桥 delta 落点；B8 6/44 配对失败；wave1 订阅条数不可回溯；M* 环境相关；**current-note 已有 2026-11-18 段，但审计计数仍为 v1.0 的 18 条；同步为 v1.3 的 29 条属主线程 closeout**；S2 H1/H2 = BLOCKED(renderer_event_contract_mismatch)（n=0，不得写 0）；H4 1.6s vs F34 ~0.35s 的 instance/predicate 差异待分解。

**波 4 追加 5 条**：W4-12 桥进程内是否排队（缺 loop lag / executor / 准入 / 治理丢弃 profile）；W4-06 生产接线点位置（`ingestKernelEvent` 应由谁调用）；W4-10 实际并行量级（无 profile）；W4-01 热扫单拍载荷（200 行字节/CPU 无实测）；W4-05 空转量级（仅 R15 E5R 注释转述，未复测）。

### 7.4 U8 测量设计（只设计，未执行）

- **埋点**：bridge loop 100ms 心跳测 lag；`_run_async` 提交→完成；`to_thread(300s)` 排队（开始−提交）；`_SingleFlight` leader/joined/fresh；治理队列 `qsize()` 与丢弃增量；准入槽等待。
- **四值判据**：`PASS` = loop lag p95 ≤50ms ∧ executor wait p95 ≤50ms ∧ admission wait p95 ≤100ms ∧ governance dropped = 0；`FAIL` = 任一 p95 超阈且器械自检通过；`BLOCKED` = 前置/资源门不满足；`UNDECIDABLE` = 埋点命中 0 或计时源不同源。
- **墙**：单案 ≤120s、单步 ≤30s、stall 30s、整轮 ≤5min、RSS >1GB 或 avail <6144MB 停手；`finally` 按自身 PID 树清理。
- **红先证**：loop 内注入 100ms 同步睡眠（期望 FAIL）vs 移除（期望 PASS）。
- **写面**：埋点属 `u0_http_bridge.py`（R15 E1/E6/E10）⇒ 只读旁路/受控分支，本卡不执行。

### 7.5 最容易误修的三条

- **状态全表是契约内设计**（`type != idle` 即 busy）；成本问题另算（G13）。
- **中断/终态落账是健康的**（p50 56–63ms；被 prompt 的 160 个会话全部有 terminal，事件行 180:180、0 孤儿；53/53）；「终态不可达」归 G01 投递。
- **B8 p50 tool=0 是混合归因**（47% 工具面拒绝 + 36% 轮次截断 + 2 瞬时失败）；记账 64/64 配对。

---

## 8. 与 R15 终止语义修复的协同

- R15 当前：W1/W2 多叶已闭合（E1/E2/E3/E6/E7/E9/E10/E11/E12/E13/E14；W2 全闭）；**A-1 仍 `BLOCKED(shared_core_restart)`**；**A-2/A-3 已于 16:28 以独立栈复测 n=21 并 FAIL（A-2 `fast_terminal` 0/21、canonical 累计 42（=21×2：每样本 1 canonical + 1 镜像）、21/21 镜像清 busy、`historicalSuppressed=0`；A-3 p95 196ms）**；W3/W4 未启动，**W1 未整体冻结**。
- **写面口径**：以 R15 `tasks.md` 的 W1 叶级写面为准（`session/**`、`aep/**`、`contracts/**`、`u0_http_bridge.py`、`u0_kernel_adapter.py`、cherry mirror/stop、模块12）。
- **结论**：除 **G05**（`u0_capacity_params.py`）外，本审计的落地项全部与 R15 写面重叠。适配必须按 R15 写面冻结节奏串行；不存在「另开一条并行大改」的安全空间。
- **语义协同**：G03/G12 与 R15 的 runId=`rs<run_start_seq>`、终态投影同源；G09 与 E12 的过期回收互补；**G01 影响 A-2/A-3 的观测稳定性，但不是 16:28 那次 n=21 复测的阻塞项**；G06/G07 与 E7b 的契约版本推进需串行。
- **邻居文案残留提示**：R15 `tasks.md:114` 仍保留旧状态文案（『A-2/A-3 尚待复测』），与 `e14/README.md` + `aggregate.json` 矛盾；建议邻居更正（本报告不改 R15 文件）。
- **G2**：`current-note.md` 已有 2026-11-18 段（D5 已落盘）；但其中审计计数仍是 v1.0 的 18 条，建议主线程 closeout 同步为 v1.3 的 29 条；本报告**不改写**现状。
- **波 4 协同**：未新增 R15 冲突面，只逐卡显式化；`EurekaAgentService.ts` 同时承载 R15 E2/E3/E11 与 W4-01/02/04/07（同文件多区段），落地须取令牌或等 W1 冻结；U8 埋点属 `u0_http_bridge.py`（E1/E6/E10），只读旁路。唯一可在 R15 外先行的仍是 **G05**。

---

## 9. 独立复核结论与处置

复核叶：`ses_e112c9d57ffeKpcCH2WduCJRGB`（只读、离线复算、无 live）。另：**GN-004 独立复核返回 CAUTION（局部 HARD 1 条）**，处置见 `final/VERIFY.md §8`。**首轮判 FAIL 6 项 / PASS 1 项**，发现 1 条明确数值错误、1 条协同声明自相矛盾、若干选择性呈现。

| 复核项 | 原判 | 处置 |
|---|---|---|
| A T1 | FAIL（B7 用 create 子集冒充聚合） | 已改为聚合值 + `by_op` 子集，B7 Δ 改为 −60.0/−73.9 |
| B 首 token/账本 | PASS（near_zero 阈值未声明） | 已补阈值（≤1ms），near_zero=20 |
| C T3 | FAIL（G02 3/3 截断；374B；0.10–0.16 剔冷样本；rebuild 单次） | G02 改为「live 2/3 + 账本 1/3」；374B；0.098–0.809ms；rebuild 两次 |
| D 缺口台账 | FAIL（G02 瑕疵；G18 双计） | G02 量化依据修正；G18 移出 product gaps（v1.0 时 18 条） |
| E R15 冲突 | FAIL（声明夸大/自相矛盾） | 重写为「仅 G05 不重叠」，并修正 G02/G08/G11/G17 的写面表述 |
| F 可回溯 | FAIL（G09/G05 证据不在复核输入；0.58s 笔误） | 已补精确证据路径；G01 改为「t=0→7.58s」 |
| G 方法论 | FAIL（UNDECIDABLE 写成红；不可比仍给 Δ） | G02 修正；B3 行 `delta_suppressed=true`，报告不展示其 Δ 结论 |

> 第二轮（同一叶，续接）：E1–E10 **10 PASS / 0 FAIL**，判定「修正到位，可签」；R1–R4 表述级问题（B9 口径、597 来源、G02 依赖措辞、G09 计数口径）已修，详见 `final/VERIFY.md §7`。

> **v1.1 增量**：W4-10 卡与 D1–D5 为静态合并，未重跑本复核叶；来源为第 4 波中层独立复核（见 `final/VERIFY.md §9`）。

> 复核未发现「核心数字无法溯源」：424.5/1906.6/2248、566–628ms、1.47–3.17ms、8.429/4842B、16.22/s、M*=6.33、220.92/s、29–31ms/176KB、3617.6/241.5ms、46/59.4/67.0ms 均可逐字回溯。逐项处置见 `final/VERIFY.md`。

---

## 10. 交付物

| 文件 | 用途 |
|---|---|
| `final/REPORT.html` | 人类阅读核心（单文件、离线；图 + 可过滤表） |
| `final/REPORT.md` | 同源同结论；适合贴进 spec/note 引用 |
| `final/metrics.json` | T1/T3 机器可读 |
| `final/gaps.json` | T2 聚合（28 + 假象 + 未判定 + 覆盖） |
| `final/VERIFY.md` | 独立复核意见 + 处置 |
| `final/README.md` | 怎么打开/复算 |
| `final/scripts/build_metrics.py` | T1/T3 重建脚本（只读） |

---

## 11. 变更记录（v1.0 → v1.3）

| 项 | v1.0 | v1.1 |
|---|---|---|
| 版本 | 1.0 | **1.1** |
| 缺口 | 18 条（P0 3 / P1 8 / P2 7） | **28 条（P0 3 / P1 10 / P2 15）**；+10 新增，W4-03→G13、W4-09→N5 不重复计 |
| 类型 | 能力 7 / 配置 3 / 投影 6 / 契约 2 | 能力 8 / 配置 3 / 投影 8 / 契约 3 / 设计选择 5 / UNDECIDABLE 1 |
| 覆盖 | U1–U8：1 较好 / 5 部分 / 1 弱 / 1 未测（正文曾误写 3/4/1） | **6 已补齐 / 1 部分（U3）/ 1 已设计测量（U8）**；补前对照保留 |
| 裁决 | 无 | **D1–D5 入报告 §0.5**；D1 删除 G02 固定上限，改「解除硬上限 + 安全阀」 |
| 路线 | P0 G01/G02/G03 → P1 → P2 | **第 0 步 R15 收口 → 第 1 步新支线（G02→G01→G03→G08 设计）→ P1（含 W4-06/W4-07）→ P2** |
| 新增节 | — | §0.5 裁决、§1.4 覆盖矩阵、§3.2b 波4 新卡、§3.5 W4-06/07、§7.4 U8 设计、§11 变更记录 |
| 机器可读 | metrics v1.0 / gaps 18 | metrics v1.1（含 decisions/coverage）/ gaps 28（含 merge_map） |

> 本版只改 `final/**`；产品代码未改、未跑 live。第 4 波证据根：`test_reports/kernel_potential_audit/wave4_coverage/**`。

### v1.1 → v1.2（2026-11-19 口径更正）

| 项 | v1.1 | v1.2 |
|---|---|---|
| B4 | 「回合终态（旧标注）」，−65.7% 作为头条 | **自然回合完成**（prompt→idle，含模型生成）；2239.7ms 仅为 11-18 18:32 历史窗口，同臂 11-19 为 0.92–1.18s；**跨窗 −65.7% 撤回**；停止见 B9 |
| B8 | 「工具轮次（5 步）」易读成单次调用 | **5 轮串行工具任务总时长**：eureka 14.6–19.3s / bare 8.2–11.3s / 新核 8.4s；单轮 ~3s / ~0.95s |
| D_total | 未单列 | 明确 F34 `D_total`（点击停止→渲染层 settled）；**UNDECIDABLE(pending wave5b)**，不得用 B9 冒充 |
| 头条 | 终态 −65.7% | **同窗内核侧旧核 0.92s vs 新核 0.69s ≈25%（待 UI 确认）** |
| 版本 | 1.1 | **1.2** |

### v1.2 → v1.3（2026-11-19 人类轴心 + G20）

| 项 | v1.2 | v1.3 |
|---|---|---|
| 人类轴心 | 无 UI 样本 | S1 H1 1914.4 / H2 2165.0 / H4 1602.0；S2 H4 1068.9；S2 H1/H2 BLOCKED(n=0) |
| 缺陷 | 28（P0 3） | **29（P0 4）**：新增 **G20（契约错配）**；桥/主进程事件名映射缺口 |
| 头条 | 同窗核内 ≈25% | **核内 ≈25%，但人类可见文本在新核上不可达（G20）；旧核 UI ~1.9s；2.24s 历史值已降级** |
| F34 | 无对照 | H4 1.6s vs F34 ~0.35s = UNDECIDABLE(instance/predicate差异，待分解) |
| 版本 | 1.2 | **1.3** |
