# F702-kernel-potential-release · 证据面（checklist.md）

> **锚位**：四锚点之「证据面」（定形 = `spec.md` / 结构 = `topology.md` / 执行 = `tasks.md` / 证据 = 本文件）。
> **定位**：闭合判据 → 独立证据映射 / 逐点闭合信号（三值）/ 检查点 / 重开条件 / 对照物清单 / 双通道要点 / G2 / SP 自检。
> **纪律**：**判据无独立证据 = 未定义**；勾选至多表示动作完成，**闭合须证据**。
> **版本/日期/三值**：`v2.2` / 2026-11-24 / `未闭合`（F702 整体；门已 OPEN 2026-11-25；5 面进度见面锚点包：**面-B 已闭合（人类签收 2026-11-26）+ 收口后补丁 B5/G20（F1 21/21）** / 面-C 已收口·全栈 live PASS / **面-D A+B 双通道 PASS（D6/D7/D8，待终裁）** / 面-E BLOCKED）。

## 一、闭合判据 → 工作包 → 独立证据映射（双向覆盖）

| 判据 | 承载工作包 / 点 | 独立证据（可复算） | 复算命令 / 方式 |
|---|---|---|---|
| FC0 | 规划层 | 6 文件存在 + 交叉引用完整 | `Test-Path .eureka/specs/F702-kernel-potential-release/{spec,topology,tasks,checklist,note,FOLLOWUP}.md` + 逐文件引用核对 |
| FC1 | A1–A6、D5 | 端口速率 / 投递对账 / 契约测试 / S2 H1/H2 | 经 F40 执行 `test_reports/f702/a/**`、`d/d5/**`；命令模板见 §六 |
| FC2 | B1–B9 | 5 步账本 / 拒绝归零 / lease 对账 / 故障注入 | 经 F40 执行 `test_reports/f702/b/**` |
| FC3 | C1–C3、C4a、C4b、C5、D8 | N=103 读写对比 / catch_up 计时 / 饱和 / 桥 trace | 经 F40 执行 `test_reports/f702/c/**`、`d/d8/**` |
| FC4 | D1–D7 | 静态解析 / renderer 测试 / canonical 注入 / live | 经 F40 执行 `test_reports/f702/d/**` |
| FC5 | E1–E2 | 契约测试 / probe4 / 回归 | 经 F40 执行 `test_reports/f702/e/**` |
| FC6 | F1–F5 | MDLT 证据包 / 分段表 / 基线报告 | 经 F40 执行 `test_reports/f702/f/**` |
| FC7 | 全部 36 点 | `FOLLOWUP.md` 29/29 行 | `python -c` 计数断言（29 行、P0 4 行、无空列） |
| FC8 | 全部点 | gate 记录 + token 台账 + 差异清单 | `tasks.md §四` 令牌字段 + `git`/文件 mtime 核对 |
| FC9 | G2 | `current-note.md` 七字段差异 | 主线程 closeout 记录 |
| FC10 | 1-01a–h（PKG） | 安装产物 sha256 + 干净机验收记录 + 签名/AV/卸载升级 | 经 F40 执行 `test_reports/f702/pkg/**` + `DEV-CLEAN` 记录 |
| FC11 | 3-01/3-03/3-05/3-06/3-08/3-09 | 各 V1 残差支线四锚证据 + 排除项留痕 | `test_reports/f702/residual/**` + 对应支线 |
| FC12 | 1-05 H-GATE + 门批 | 决策包（选择题）+ 逐项裁决记录 | `f702_enhance_20261119/05_hgate/**` |
| FC13 | 4-01/4-02/4-03 | 跨面回归绿 + 安装包 + 座签（含 2 天装修/逃逸） | `test_reports/f702/release/**` |
| FC14 | 10 迭代点（+F39 大工程阶段化单列） | 每点 `prereg.json`（先于采样）+ `p0..p4/**` + 四值 verdict + 红先证 | `test_reports/f702/<组>/<点>/prereg.*` |

**双向覆盖核对**：
- **判据 → 工作包**：FC1→A1–A6/D5；FC2→B1–B9；FC3→C1–C3/C4a/C4b/C5/D8；FC4→D1–D7；FC5→E1–E2；FC6→F1–F5；FC7→36 点；FC8→36 点；FC9→G2；**FC10→1-01a–h；FC11→3-01/03/05/06/08/09；FC12→1-05+门批；FC13→4-01/02/03；FC14→10 迭代点** —— **无漏**。
- **工作包 → 判据**：A1–A6→FC1；B1–B9→FC2；C1–C3→FC3；C4a/C4b/C5→FC3；D1–D7→FC4；D8→FC3；E1–E2→FC5；F1–F5→FC6；**1-01→FC10；3-01/03/05/06/08/09→FC11；1-05→FC12；4-01/02/03→FC13；迭代 10 点→FC14**；全点→FC7/FC8 —— **无余**。
- **跨点判据**：FC1 横切 A3/D5（G20 端到端）；FC3 横切 C1/D8（G13 双消费者）；FC7 横切全部；FC8 横切全部。无隐藏跨点。

## 二、逐工作包闭合信号（点级三值）

> 全部点为**点级三值 `未闭合`**（规划期）；**批次/动作态 `未开始` 见 `tasks.md §四` 状态列——动作态不是闭合态，不得用于二值化**。证据路径为执行期主落点；未产出前不得标 `已闭合`。

| 工作包 | 闭合信号（可机判 / 可复算） | 三值 | 证据路径 |
|---|---|---|---|
| **A1** | 单流端口新建速率≈0；无 10048；21/21 terminal 投递；`ledger_but_not_live=0`；**轮次不设硬上限、>5 轮强制汇报（V11）** | `未闭合` | `test_reports/f702/a/a1/**` |
| **A2** | 桥 `/state` 4/4=**200 + ≤5ms + TX4 14/14 字段**（两条写路归一） | `未闭合` | `test_reports/f702/a/a2/**` |
| **A3** | `part.text`/`message.assistant` → `session.next.text.*` 三态；无重复 | `未闭合` | `test_reports/f702/a/a3/**` |
| **A4** | 新核 delta 名可丢分类覆盖/直通；G06 后无文本丢弃 | `未闭合` | `test_reports/f702/a/a4/**` |
| **A5** | S=50 上游 O(1)；1.49s 断连消失 | `未闭合` | `test_reports/f702/a/a5/**` |
| **A6** | 错误码不误标 SHARD_DOWN；EOF 前显式 error 帧 | `未闭合` | `test_reports/f702/a/a6/**` |
| **B1** | 5 步任务 5/5 完成；无固定轮次上限；四类安全阀注入通过 | `未闭合` | `test_reports/f702/b/b1/**` |
| **B2** | **任意命令可执行且无审批门** + **`public/` 写尝试在 OS 层被拒**（ACL/只读挂载/受限令牌） | `未闭合` | `test_reports/f702/b/b2/**` |
| **B3** | 终态 lease active→released；无 FENCING_STALE | `未闭合` | `test_reports/f702/b/b3/**` |
| **B4** | 异常分支 child 被 interrupt；孤儿=0 | `未闭合` | `test_reports/f702/b/b4/**` |
| **B5** | 实际嵌套深度=契约；maxDepth 漂移消除 | `未闭合` | `test_reports/f702/b/b5/**` |
| **B6** | **默认臂**：父 worker 释放、fan-out>1、无 ≤600s 同步阻塞；**同步开关臂**：行为与现状一致；迁移/回滚证据 | `未闭合` | `test_reports/f702/b/b6/**` |
| **B7** | parentID 结构化识别；fork/branch/compact/spawn 入账 | `未闭合` | `test_reports/f702/b/b7/**` |
| **B8** | V5 已裁=A（默认给工具）策略落地；5 步任务 `tools=None`=0 | `未闭合` | `test_reports/f702/b/b8/**` |
| **B9** | `_sessions` 有界；读面回落账本 | `未闭合` | `test_reports/f702/b/b9/**` |
| **C1** | N=103 busy 定向：1.739ms/374B 量级 | `未闭合` | `test_reports/f702/c/c1/**` |
| **C2** | catch_up ≤350ms；热读 ≤1ms 量级；无回压 | `未闭合` | `test_reports/f702/c/c2/**` |
| **C3** | 采信 `run_start_seq`；终态无预读；12/12 非 null | `未闭合` | `test_reports/f702/c/c3/**` |
| **C4a** | **容量哲学（§spec 十三-10）**：①有效利用（复用/多路/用足容量）；②不机械约束 LLM·人类（不限 depth 并行/多实例）；③优雅回收；④优雅墙（真饱和才 503+Retry-After，墙贴近实测容量）；预算单点；**门前提早跑** | `未闭合` | `test_reports/f702/c/c4a/**` |
| **C4b** | `http_api` 入口护栏；A1 复用/游标不回归 | `未闭合` | `test_reports/f702/c/c4b/**` |
| **C5** | 停止链消费 fresh=1；500ms 缓存保留 | `未闭合` | `test_reports/f702/c/c5/**` |
| **D1** | env 未设无 4096；空值 fail-closed；≥5 点统一；计数器可见 | `未闭合` | `test_reports/f702/d/d1/**` |
| **D2** | 无 1 req/s；200 行首屏→增量 | `未闭合` | `test_reports/f702/d/d2/**` |
| **D3** | 看门狗不重放 `/message`；失败关闭保留 | `未闭合` | `test_reports/f702/d/d3/**` |
| **D4** | 1200ms 语义澄清；不改值；1820ms 最坏陈旧文档化 | `未闭合` | `test_reports/f702/d/d4/**` |
| **D5** | TYPE_MAPPERS 识别；`.message-assistant>0`；store≠unknown；H1/H2 可采 | `未闭合`（B5/G20 补丁后 F1 21/21 PASS，见 `f/f1fix/**`；待终裁） | `test_reports/f702/d/d5/**` |
| **D6** | 注入 canonical → terminal（非 settling）；runId 门；生产 caller 存在 | `未闭合`（通道 A+B PASS：`d/d6/run-20261126T120259Z` + `d/d6/live/run-20261126T141152Z__d6_live`；待终裁） | `test_reports/f702/d/d6/**` |
| **D7** | 深树批量/增量；无 256/2s 截断；事件不触发全扫 | `未闭合`（通道 A+B PASS：`d/d7/20261126T092948Z_27980__d7` + `d/d7/live/run-20261126T233348Z__d7_live`；待终裁） | `test_reports/f702/d/d7/**` |
| **D8** | 哨兵单会话/订阅；N=103 成本 ≤374B〔经人类 2026-11-26 U-2=A 裁定：按 renderer 消费层 + N 无关判满足；395B 为核原生裸帧、752B 为 bridge V2 视图；口径见面-D face-spec §六bis〕；无假终态 | `未闭合`（通道 A+B PASS：`d/d8/run-20261126T091932Z` + `d/d8/live/run-20261126T154853Z__d8_live`；待终裁） | `test_reports/f702/d/d8/**` |
| **E1** | 契约允许 delta；测试同步；字面漂移消除；版本/CHANGELOG | `未闭合` | `test_reports/f702/e/e1/**` |
| **E2** | 首可见提前 p50 424.5ms；短回复≈0；无写放大/fencing | `未闭合` | `test_reports/f702/e/e2/**` |
| **F1** | S2 H1/H2 n=21；非 BLOCKED；与 S1 对照 | `未闭合`（机测 21/21 PASS：B5/G20 修复后 `f/f1fix/run-20261126T171856Z/full21/`；待人类活测/面-E 终验） | `test_reports/f702/f/f1/**` + `f/f1fix/**` |
| **F2** | 八段计时和≈D_total；与 F34 差异归因 | `未闭合` | `test_reports/f702/f/f2/**` |
| **F3** | Madoka OFF 对照表；不判缺陷 | `未闭合` | `test_reports/f702/f/f3/**` |
| **F4** | **n=31**；4 核心格 BC1–BC4 + BC5/BC6；污染检查；发布判据=显著性达标（非 p95×1.10） | `未闭合` | `test_reports/f702/f/f4/**` |
| **F5** | 四值判据；无 profile → UNDECIDABLE | `未闭合` | `test_reports/f702/f/f5/**` |
| **G2** | current-note **核实并保持 29** + F702 状态/P0/Baseline/未闭合（W6，主线程） | `未闭合` | `current-note.md` + closeout 记录 |

> 任一点证据缺失或器械自检不成立 → 该点判 `当前不可判定`（不得降级为「默认完成」）。同一检查点连续 2 次仍不可判定 → 升级请示。

## 三、检查点（三值）

| 检查点 | 判据 | 状态 |
|---|---|---|
| **CP0** 规划产物齐备 | 四锚 + note + FOLLOWUP 齐；点矩阵/冲突图/MIS/调度/台账/双通道计划齐；SP-01..09 自检通过；29/29 追打覆盖 | `未闭合`（文件已落；GN-004 CAUTION 已处置，待主线程复核） |
| **CP0b** 人类 `[V]` + Homura 固定 | **V1/V3/V4 已裁（2026-11-19）**；**V7/V8/V9/V10/V11 已裁、V12 取消**；**V2=批准 / V5=A 已裁（v2.2, 2026-11-24）**；V6 预注册；**无待裁项**（仅人类终审 + Homura 固定）；+ `.eureka/.anchors/specs/F702-kernel-potential-release/` 固定指纹 | `未闭合` |
| **CP1** P0 首战（D5 前移）+ 契约/容量准备 | E1、C4a、C4b、A1、**A2（V1=A/TX4）**、A3、B1、D5 达判据；F1 可采 | `未闭合` |
| **CP2** 交付 | FC1–FC8 + G2(FC9) 全满足；29/29 闭合；Baseline v1 产出；G2 完成 | `未闭合` |

> CP0 与 CP0b 都过才进入执行（X4 第 9 步：GN-004 观察 → 人类 [V] → Homura 固定）。CP0 的 GN-004 已 CAUTION 处置；本中层不自评通过，主线程可再观察。

## 四、重开条件

| 触发 | 动作 |
|---|---|
| F701-a 或 R15 写面冻结范围变化 | 重评 `topology §四` 令牌与 W1–W3 波次 |
| G01 根因确定为「订阅时序」或「写帧」 | 重评 A1 修形、A2 证据门与 F2 分段 |
| V1=A 实现受阻（TX4 不可用） | 回退方案②须人类重裁；重评 A2 契约；F2 增事务段 |
| V2/V5 裁决不同，或 V1/V3/V4 被人类重裁 | 重评对应点写面与回退；更新 FOLLOWUP |
| Baseline v1 的 4 核心格（V6）变化 | 重评 F4 证据与回归门 |
| 29 条口径变化（新增/合并/降级） | 更新 FOLLOWUP + 矩阵 + FC7；追加批入场 |
| 共享面冲突/资源不足 | 按 §4.15 协同；停手、保留 partial、不私了 |
| 观测到新共享写面（如治理三族配置） | 补令牌与接口表；重评 [P] 组 |

## 五、对照物清单（独立审查必备输入）

- [x] `spec.md`（定形面）
- [x] `topology.md`（结构面）
- [x] `tasks.md`（执行面）
- [x] `checklist.md`（证据面，本文件）
- [x] 点级矩阵（36 点 × 6 列）
- [x] 冲突图 + 最大独立集（结构 12 / 首批 3 / 实际 3）
- [x] 调度设计（25 个令牌 + DEV-SI/RO-BR）
- [x] 逐次委派台账（核心 38 行 + 预置/外围 18 行 = 56 行，含规划期叶与 G2）
- [x] 双通道测试计划（A/B 均写）
- [x] 假设清单（已验证 10 / 推断 7）
- [x] 回退点清单（逐点 + 单元级）
- [x] 逐点委派就绪 brief（36 行）
- [x] `note.md`（三段交接）
- [x] `FOLLOWUP.md`（29/29 + G18 单列）
- [x] 审计报告 v1.3 / gaps.json / metrics.json（外部对照物）

> 缺任一 → 审查不可进行，判 `当前不可判定`（组织不可评定）。

## 六、双通道测试要点

- 通道 A（过饱和机械化）+ 通道 B（提示词注入 → 端到端逐环机判），**两通道全绿才进人类活测**。
- **器械自检**：报红/绿前提交「观测动作确实发生」证据；不成立 → `当前不可判定`。
- **红先证（两跑制）**：RED = 反事实断言期望 `AssertionError`；GREEN = 正向断言通过；两跑都成立方判「非恒真」。
- **行为系统必须走提示词注入范式**，不得以 UI 点选代替。
- **唯一入口**：`test_reports/_harness/test_entry_adapter.py`；参数模板：
  ```powershell
  python test_reports/_harness/test_entry_adapter.py `
    --script <f702 探针> --script-arg ... `
    --case-timeout-s 120 --whole-timeout-s 295 --stall-s 30
  ```
  超 120s 须 `--approved-overrun --approval-ref`；超 300s 须 `--human-approved`；>5min 单轮另需人类跑前授权。
- 本计划无法执行时（门未过/无装置窗口）→ `BLOCKED(execution_gate)` / `当前不可判定` + 理由，**禁止用静态断言冒充实测**。

## 七、交付前校验清单

- [ ] 全部闭合判据的闭合信号已满足
- [ ] 判据镜像 / 跨点判据对账差异清单为空
- [ ] `note.md` 终态处理已标注
- [ ] 变更档已填最终结果（若产生 `.trae/documents/`）
- [ ] 三段交接结构完整（过程 + 状态 + 结果）
- [ ] 未闭合项已显式标记（非沉默）
- [ ] 锚点更新含 `topology.md`
- [ ] `[V]` 节点记录在案（独立审查 + 人类裁决）
- [ ] 29/29 追打行无空列；G18 单列未混入
- [ ] G2 closeout 已由主线程执行

## 八、证据落点

| 判据 / 工作包 | 主落点（证据文件） | 第二落点（台账 / note） |
|---|---|---|
| FC0 | `.eureka/specs/F702-kernel-potential-release/**` | `note.md` |
| FC1 | `test_reports/f702/a/**` | `tasks.md §四` |
| FC2 | `test_reports/f702/b/**` | 同上 |
| FC3 | `test_reports/f702/c/**` | 同上 |
| FC4 | `test_reports/f702/d/**` | 同上 |
| FC5 | `test_reports/f702/e/**` | 同上 |
| FC6 | `test_reports/f702/f/**` | 同上 |
| FC7 | `FOLLOWUP.md` | 本文件 §一 |
| FC8 | `tasks.md §四` 令牌字段 + 文件差异 | `note.md` |
| FC9 | `current-note.md`（主线程） | `note.md` |

## 九、G2 全局锚点同步（强制）

| 落点 | 内容 |
|---|---|
| `tasks.md` | W6/G2 行（主线程） |
| `checklist.md` | 本节 + FC9 判据 |
| `topology.md` | G2 节点（W6；依赖 FC1–FC8（FC9 即 G2）） |
| `current-note.md` | 主线程 closeout 时**核实并保持 29**（status_20261119 已为 29）+ 写 F702/P0/Baseline/未闭合项 |

**G2 判据**：`current-note.md` 的 `status_20261119` 已为 29；G2 = **核实并保持 29** + 写入「F702 状态 + P0 四条 + Baseline v1 + 未闭合项」；子代理不写 `current-note`；`note.md` 不替代 `current-note`。W6/G2 节点依赖 FC1–FC8（FC9 即 G2，不自含）。

## 十、SP-01..09 自检（本中层自跑；不替代 GN-004）

| 判据 | 结果 | 证据/位置 |
|---|---|---|
| **SP-01** 判据↔节点双向覆盖 | **通过** | FC1–FC8 + G2(FC9) ↔ 36 点映射见 §一；无漏无余；无知识黑洞 |
| **SP-02** 每点可独立判定、粒度在界内 | **通过** | §二 36 条闭合信号均可机判/复算；六列无待定（D6 用 Q-1 集合封闭、F5 用四值封闭） |
| **SP-03** 判据/任务/节点三向一致 | **通过** | `spec §三` FC ↔ `topology §三` 点 ↔ `tasks §二` 任务逐点对齐；无错位 |
| **SP-04** 新上下文可恢复三段 | **通过（抽样）** | `note.md §一–§三`；抽样 A2：过程=W2 第二点、点级=未闭合/动作=未开始、接续=`execution.py+bridge` 与 TX4（V1=A）；抽样 D6：依赖 A2/A3、证据 `d6/**`、回退 legacy |
| **SP-05** 每条判据挂独立可复算证据与命令 | **通过（规划级）** | §一/§二 均列证据路径与命令模板；执行期须产出实际 `result.json/time_wall.json` 等；未产出前不判闭合 |
| **SP-06** 假设分已验证/推断，重开条件在案 | **通过** | `topology §十二`（已验证 10 / 推断 7）；`§十三` 重开条件；推断未用于合并/拆分 |
| **SP-07** 每层收敛交接与三值在案，[V] 双闸门 | **通过** | 四分支准入证据（`topology §七`）；三值逐点（§二）；V1/V3/V4 已裁 + V2=批准/V5=A 已裁（v2.2） + V6 预注册（`spec §2.1`）；无待裁项 |
| **SP-08** 共享面登记接口并配调度 | **通过** | `topology §六` 25 令牌 + `§九` 接口表；无「减路回避」 |
| **SP-09** 治理密度随完备性/漂移风险滑动 | **通过** | L2 + 5 个 [V]（+V6 知悉）+ GN-004 建议 ≥3 次（软）；高风险点（A2/B2/B6/E1/D6）加独立复核；低风险 P2 不越配 |

> **v1.4 复核**：人类 V1=A / V3=完整开放 shell+public OS 只读 / V4=B 已落；**v2.2：V2=批准 / V5=A 已裁（无待裁项）**；36/36、29/29、MIS=12、令牌=25 不变；SP-01..09 仍通过。
>
> 自检不通过不得提交；自检通过也不等于 GN-004 通过。**GN-004 CAUTION 10 条已处置（v1.2）；本中层不宣称闭合，主线程可另行复核。**

## 十一、交接（三段，强制）

- **(1) 工程过程**：读输入 → 定档 → 35 点 → 只读叶复算修正为 36 点 → 证据映射 → 逐点三值 → 检查点/重开 → 对照物 → SP-01..09。
- **(2) 交接状态**：证据面 `未闭合`；CP0/CP0b/CP1/CP2 均 `未闭合`；36 点 `未闭合`。
- **(3) 最终结果**：判据→证据映射完整；SP 自检通过；未闭合项见 `note.md §二`；接续入口 = 主线程 GN-004 → 人类 [V] → Homura 固定。

## 十二、v2.0 增强证据面（FC10–FC14 / 迭代检查点 / 覆盖完备 / SP 复核）

> **定位**：v1.4 的 FC0–FC9 证据映射与 36 行三值（§一/§二）**原样保留**。本节补 v2.0 新增证据面与检查点。三值：核心证据引用 v1.4（`已证实`）；PKG/发行证据 `推断`（规划级，未产出）。

### 12.1 FC10–FC14 逐项证据（可机判）

| 判据 | 点 | 闭合信号 | 证据路径 | 三值 |
|---|---|---|---|---|
| **FC10** | 1-01a–h | 安装产物可复现 + 干净机安装→启动→配→发→流式→停止→会话树全通 + 签名/证书链 + ≥2 AV 不误报 + 卸载残留 0/升级保留配置 | `test_reports/f702/pkg/**`、`DEV-CLEAN` 记录 | `未闭合` |
| **FC11** | 3-01/3-03/3-05/3-06/3-08/3-09 | F24(+β) 再冻结 + F37 残差 + F3-A human UI live + F31 live 门 + **F39（全量纳入 A；未实现，实质大工程，M3 展开子点）** + **F29 迁移**各达判据；**F35 = accepted residual 闭合（原值保留）；F38/Rb+ 非本包**显式留可见 | `test_reports/f702/residual/**` + 各支线四锚 | `未闭合` |
| **FC12** | 1-05 + 门批 | 门批 1–4 决策包齐（选择题）；V7–V12 各有裁决记录；无「该呈未呈」 | `f702_enhance_20261119/05_hgate/**` | `未闭合` |
| **FC13** | 4-01/4-02/4-03 | 跨面回归绿 + 发行包签名/干净机/AV 通过 + 座签（含 2 天装修 + 逃逸登记）完成 | `test_reports/f702/release/**` + 座签记录 | `未闭合` |
| **FC14** | 10 迭代点（+F39 大工程阶段化单列） | 每点 prereg（先于采样）+ p0..p4 + 四值 verdict + red_first 两跑；F4 用 BC1–BC6 且预注册先于基线；F39 执行期展开子点并遵 P0–P4（M3） | `test_reports/f702/<组>/<点>/prereg.*` | `未闭合` |

### 12.2 迭代阶段检查点（轴2，逐点 gate）

| 检查点 | 判据（可机判） | 失败 |
|---|---|---|
| CP-iter-G1 | `prereg.mtime < P1 首次采样 start` | 违反 = 该轮 invalid → `BLOCKED(prereg_invalid)` |
| CP-iter-thr | 仅当 `thresholds=UNMEASURED`：`P1.end < threshold_manifest.mtime < P3.start` | 违反 = invalid |
| CP-iter-P2 | P2 分析只改实现、不改阈值/判据；fail 走新 `round` | 改判据凑绿 = invalid |
| CP-iter-red | 每 metric 有 RED+GREEN 两跑落盘 | 缺 = UNDECIDABLE |
| CP-iter-P4 | 四值之一；证据齐；判定 owner ≠ 实现者 | 缺证 = UNDECIDABLE；不得 PASS |
| CP-iter-F4 | 4 格 `BC1..BC6` 消歧；预注册先于基线；**n=31**；发布判据=显著性达标（非 p95×1.10） | 同名异义/预注册晚/用硬门 = F4 invalid |

### 12.3 覆盖完备性核对（轴1，最高验收判据）

> **要求**：对「到座签+装修前」的每个工程面，要么纳入、要么显式列「排除+理由」，**不许沉默遗漏**。

| 工程面 | 处置 | 落点 |
|---|---|---|
| 29 缺陷 + F1–F5 + Baseline v1 + G2 | 保留（2 层 36 点） | spec §十三-2 / FOLLOWUP |
| 打包分发（PKG 8 子点） | 纳入 | spec §十三-4 / tasks §9 |
| 残差（F24/F31/F37/F3-A/F39/F29 纳入；F35 accepted residual；F38/Rb+ 非本包；m13 移除 V1；F36 单列） | V8/V7 已裁（逐条见 §十三-3） | spec §十三-3 |
| 人类门（F36 44 项 / R15 写权 / V2/V5） | 门事件（准备+批处理） | spec §十三-5 |
| 执行门前置（R15/F701-a） | 依赖+排序 | spec §十三-5 / topology §16 |
| UI 装修微调（2 天） | 不入工程点、纳入终点 | spec §十三-5 / J19 |
| 排除项（F27/F38·Rb+ 非本包/多机/极值/N=200/R18 产品修） | 显式排除+理由（**D7-D8 不属排除，为 36 核心点**） | spec §十三-8 |

> **闭合动作**：核对表每行非空；缺失一份 → `当前不可判定`（覆盖不完备）。

### 12.4 SP-01..09 v2.0 复核（本中层自跑；不替代 GN-004）

| 判据 | v2.0 复核 | 证据/位置 |
|---|---|---|
| SP-01 双向覆盖 | 通过（FC1–FC14 ↔ 点） | §一 + §12.1；FC10–14 新增映射无漏 |
| SP-02 每点独立可判 | 通过（迭代点为点内子步，仍可独立判） | §12.2；F4 BC* 消歧 |
| SP-03 判据/任务/节点一致 | 通过（spec §十三 ↔ topology §16 ↔ tasks §9） | 三锚同步 |
| SP-04 可恢复三段 | 通过（note §二.5 + 三锚 v2.0 交接段） | — |
| SP-05 判据挂证据+命令 | 规划级通过（执行期须产出 result/prereg） | §12.1/§12.2 |
| SP-06 假设分已验证/推断 | 通过（新增 §十三-3 三值 + topology §16 三值） | — |
| SP-07 收敛交接/三值/[V] | 通过（V6 升级；V7/V8/V9/V10/V11 已裁、V12 取消；V2=批准/V5=A 已裁；无待裁项） | spec §2.1 |
| SP-08 共享面登记+调度 | 通过（[P] 8→9、P-EF-1、DEV-CLEAN 独立） | topology §16.2/16.6 |
| SP-09 治理密度滑动 | 通过（高风险 A2/B2/B6/E1/D6/PKG 加独立复核；低风险 P2 不越配） | node 明细 |

> **v2.0 复核结论**：核心 36 点 / 29/29 / MIS 12 / 令牌 25 不变；新增 FC10–FC14 映射完整；SP-01..09 仍通过。**自检不替代 GN-004**；本中层不宣称闭合；v1.4 固定指纹对 v2.0 失效，须人类 [V] 后 Homura 重新固定。

### 12.5 交接（v2.0 追加三段）

- **(1) 工程过程**：v1.4 FC0–FC9 保留 → 追加 FC10–FC14（PKG/V1残差/门批/发行/迭代）→ 迭代检查点 CP-iter-* → 覆盖完备核对 → SP 复核。
- **(2) 交接状态**：证据面 `未闭合`；FC10–FC14 均 `未闭合`（未产出）；CP-iter-* 全部待执行。
- **(3) 最终结果**：FC1–FC14 映射无漏无余；SP 复核通过（自检）；未闭合项见 `note.md §二.5 / §二.6 / §二.7`；接续入口 = 主线程 GN-004 再观察 → 人类终审 [V]（**无待裁项**）→ Homura 重新固定 v2.2。


## 十三、（P7 回灌）面证据承接表（append-only，2026-11-24，zhongda v2 = 5 面）

| 面 | 承载（上游层/点） |
|---|---|
| 面-A 门与预置 | 0 层(0-01/0-02) + 1 层(1-01..1-05) + C4a + F3 |
| 面-B 核心执行与事件链 | 2-01 E1 / 2-02 A-ch / 2-03 的 execution 段(B1/B3/B8/B9) / 2-04 C-ch / 2-05 D1–D5 / 2-06 E2 |
| 面-C 能力内建与子代理 | 2-03 的 builtin 段(B2/B4/B5/B6/B7) |
| 面-D 渲染消费与集群树 | 2-05 D6–D8（从原面-B 拆出） |
| 面-E 验收·残差·发行 | 2-07 F(F1–F5) + 3 层残差 + 4 层发行 |
| 主线程（非面） | FC9 / G2（current-note closeout，F702 只交差异输入） |

> zhongda 5 面产出见 `.eureka/specs/F702-kernel-potential-release/zhongda/`（INDEX.md + 5×5 面锚点包 + process/）。**面数=5、文件级写面两两不相交（V2 严格 PASS）**；execution.py 全段归面-B。本节为 append-only 回灌；如与 v2.2 正文 §十三-11（4 面旧表述）不一致，以本节 5 面为准（待人类终审 + Homura 重固时统一）。

## 十四、（P7 回灌·续）面-B 闭合登记（append-only，2026-11-26；人类签收）

- **事件**：人类 2026-11-26「签收。面B收口」→ **面-B = `已闭合`**。
- **判据证据**：FC1（`test_reports/f702/a/**`、`d/d5/**`）、FC3（`c/**`）、FC4 主线（`d/**`）、FC5（`e/**`）、FC2 B1/B3/B8/B9（`b/b1,b3,b8,b9/**`）均落盘；22 点「机制级 + live/live 等效」全覆盖。
- **检查点**：面-B 的 CP-B-CP1 / CP-B-core / CP-B-B9 = `已闭合`（见 `zhongda/02-core-delivery/face-checklist.md §二`）。
- **质量**：三轮 GN-004 全 CAUTION（HARD 0 / SOFT_BLOCK 0）；盲复算差值全 0。
- **随签残差**：R-9 纯长写放大（按工作负载判据、纯长单列）、R-4-c 真核冷首调 ≈602ms、R-14 移交面-E F1、资源门偏离、C1 drift 机制级注入、A6 断连帧时延属性。
- **不宣称**：FC6/FC11/FC13（面-E）未达；F702 整体 `未闭合`。

## 十四bis、面-B 收口后补丁 B5/G20 登记（append-only，2026-11-27）

- **事件**：面-D 越面修（人类授权 A）——B5/G20（新会话 assistant 文本可见 + completion settle）实测根因在**面-B**（非 renderer；renderer 物化正确、W 组零改动）。
- **补丁**：① D5 `EurekaAgentService.ts isTurnComplete` 认 durable `session.terminal` / 无 `legacy` 的 compat terminal-bearing `session.idle`（排除 native-pump 合成投影，防早 settle 丢文本）；② A3 `u0_http_bridge.py _resolve_run_start_seq` 改 kernel/BP-4 **monotonic max**（防陈旧 `/state` 把新 run 文本判旧 run post-terminal）。
- **证据**：红先证 H1 RED→GREEN 5 passed / H2 RED→GREEN 13 passed；回归 30 tests 全绿；**F1（S2 H1/H2）通道 B 全量 21/21 PASS**（`test_reports/f702/f/f1fix/run-20261126T171856Z/full21/`：visible 21 / settled 21 / skipped 0；first p50 1544.7 / p95 3064.0ms）。
- **不改变**：面-B `已闭合` 结论（人类签收 2026-11-26）；F702 整体仍 `未闭合`（面-E/F1 人类终验 + D6/D7/D8 待终裁）。
