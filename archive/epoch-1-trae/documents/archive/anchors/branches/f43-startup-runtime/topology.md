# `f43-startup-runtime` · 结构面（topology.md）— program-level closed (B scope)

> **状态**：`program-level closed (B scope)`（2026-12-03）。§一–§十五 为规划结构（保留原文）；**§十六 = 实际执行拓扑（as-run）与残差**，闭合结论见 `spec.md §十四` / `checklist.md §一`。
> **锚位**：四锚之「结构面」（定形 = `spec.md` / 结构 = 本文件 / 执行 = `tasks.md` / 证据 = `checklist.md`）。
> **影响面**：承载工作图 / 点级矩阵 / 冲突图 / 最大独立集 / 委派结构 / 调度 / 逐点 brief / 回退 / 证据落点。读者 = 调度者、独立审查方。
> **生命周期**：滚动（高频变）；追加不覆写。

## 〇、单元定位

f43 是**一条开发侧启动运行时支线**：把「鲁棒性 / 极速 / 演出」三件事收敛到**同一个 bringup 事件底座（BES）**上——没有单一真相源，测速无阶段边界、演出无真实来源、诊断无证据链。故本单元是一个整体方案，而非三个可独立拼装的散件。

## 一、工作图总览

- **根**：`f43-startup-runtime`
- **分支（闭包单元）**：`BES`（bringup 事件底座，组级语义层）/ `R`（鲁棒性）/ `S`（极速启动）/ `U`（启动演出）
- **当前工作包层（单点工作包）**：**16 个**（BES1-3 / R1-3 / S1-6 / U1-4；U4 为 defer 点）
- **可选叶层**：S4 可按「重复构建 / openapi 生成 / vite warmup」再下钻；不改变 16 计数。

```mermaid
flowchart TD
  ROOT["f43-startup-runtime"]
  BES["BES 事件底座（组级契约）"]
  R["R 鲁棒性"]
  S["S 极速启动"]
  U["U 启动演出"]

  ROOT --> BES
  ROOT --> R
  ROOT --> S
  ROOT --> U

  BES --> BES1["BES1 阶段taxonomy+schema(草案)"]
  BES --> BES2["BES2 start_dev 缝合点 emitter"]
  BES --> BES3["BES3 消费/读取契约+有界环"]

  R --> R1["R1 fail-fast 前置+端口对账"]
  R --> R2["R2 起始状态矩阵+自愈"]
  R --> R3["R3 可行动诊断+三源对账"]

  S --> S1["S1 统计基线 harness"]
  S --> S2["S2 baselines 解耦(30s)"]
  S --> S3["S3 核/桥/dev 并行化"]
  S --> S4["S4 构建/生成去重"]
  S --> S5["S5 日志轮转/有界(168MB)"]
  S --> S6["S6 目标[V]+回归守卫"]

  U --> U1["U1 演出载体(V1 OPEN)"]
  U --> U2["U2 播报真相映射"]
  U --> U3["U3 端到端真实验证器"]
  U --> U4["U4 打包exe启动屏(defer)"]

  BES1 -.-> S1
  BES1 -.-> U2
  BES2 -.-> R1
  BES3 -.-> U1
  BES3 -.-> U3
  U1 -.-> U2
  S1 -.-> S6
```

**图例**：实线 = 严格依赖（分支内叶序）；虚线 = 接口/协同边（跨分支消费）。

**拟委派树清单**：

```
f43-startup-runtime（主线程 = 集群根）
 ├─ BES 组级语义层（组级契约：事件 schema + emitter + 读取契约）
 │    ├─ BES1（schema 草案）
 │    ├─ BES2（start_dev 缝合点 emitter）      [start_dev.py 单写者]
 │    └─ BES3（消费契约 + 有界环/JSONL）
 ├─ R 分支（鲁棒性；写面 start_dev.py）
 │    ├─ R1（fail-fast 前置 + 端口对账）        [start_dev.py 单写者]
 │    ├─ R2（起始状态矩阵 + 自愈）
 │    └─ R3（可行动诊断 + 三源对账）
 ├─ S 分支（极速；写面 start_dev.py + 新脚本）
 │    ├─ S1（基线 harness，新脚本，可并行）
 │    ├─ S2..S5（start_dev.py 单写者，串行）
 │    └─ S6（目标 + 回归守卫）
 └─ U 分支（演出；写面视 V1）
      ├─ U1（载体，V1 OPEN）
      ├─ U2（播报真相映射，同载体文件→串 U1 后）
      ├─ U3（验证器，新脚本，可并行）
      └─ U4（打包 exe，defer）
```

## 二、从交付物反推拆点

**第 1 步 列交付物**：

| 交付物 | 候选点 |
|---|---|
| bringup 事件 schema 草案 + emitter + 读取契约 | BES1/BES2/BES3 |
| fail-fast 前置 + 起始状态矩阵 + 可行动诊断 | R1/R2/R3 |
| 统计基线报告 + 阻塞点消除前后表 + 目标/守卫 | S1/S2/S3/S4/S5/S6 |
| 启动演出（载体）+ 真实播报 + 端到端验证器 | U1/U2/U3/U4 |

**第 2 步 闭合检验**：每点均可写出独立闭合判据（见 §三）；写不出者合并（如 S4 若无法独立测则不单列，下钻或并入 S3）。

**第 3 步 粒度双界（E1）**：`L_min` = 能独立机判的最小语义单元（如「事件样例过 schema 校验」）；`S` = 单上下文可稳定完成量（如「start_dev.py 一处控制流改造 + 单测」）。各点落在 [L_min, S]。

**第 4 步 冲突面标注**：→ §三/§四。

**良构点五标准核对**：16 点均 ①有独立闭合判据 ②产出可交付 ③写面单一或已声明（`start_dev.py` 多点共享已声明为串行） ④上下文可隔离（brief 可写） ⑤粒度在界内。

## 三、点级矩阵（六列）

| 点 | 写面（文件 / 函数 / 区段） | 装置 | 依赖 | 验证批次 | 上下文 | **独立闭合判据** |
|---|---|---|---|---|---|---|
| **BES1** | `test_reports/f43/bringup/schema_draft.json` + 本文档；未来若冻结→s0601 `public/schema/`（本 DRAFT 不写） | 无（设计） | F-11 缝合点、F-8 参照 | VB-0 | 可隔离 | 当产出事件 schema 草案，应含必填字段集 `{seq,ts,phase,status,since_start_ms,detail}` 且样例事件经 jsonschema 校验通过，以便复算 |
| **BES2** | `start_dev.py`：main 阶段转换处（`:4156/4632/4668/4743/4762/4770`）+ `log` 缝合 | dev 实例 | BES1 | VB-1 | 单写者 | 当 `start_dev` 跑到 `ports_ready`，事件 JSONL 应按序含 `preflight→provider→kernel→bridge→dev→hsg→ports_ready→interactive`（以真实到达为准），`seq` 单调、无伪造阶段，以便复算对账 |
| **BES3** | `start_dev.py`（有界环写）+ 新读取模块/契约文档 | 单测 | BES1/BES2 | VB-1 | 单写者 | 当写入 >环容量事件，读取器返回 FIFO 有界列表且与 JSONL 全量一致；两消费者读到同一有序序列 |
| **R1** | `start_dev.py`：前置顺序（端口/state/provider/owner 判定移到任意 spawn 前）；`:4494-4534` | dev + 注入 | BES2（发失败事件） | VB-2 | 单写者 | 当外部占 api 期望口/state 陈旧/provider 缺失，启动在**任意 spawn 前**失败或安全回退，并给可行动理由；若未到 spawn，核/桥进程数前后不变 |
| **R2** | `start_dev.py` + 矩阵文档（`test_reports/f43/robustness/matrix.md`） | dev + 注入（哑监听/offset/absent） | R1 | VB-2 | 单写者 | 当遍历起始状态矩阵每项，应有定义行为（成功/降级/失败）且注入案例判 PASS/合法 BLOCKED；不许无声崩溃 |
| **R3** | `start_dev.py`（失败消息 + 三源对账：port owner vs runtime_ports vs state） | dev + 注入 | R1 | VB-2 | 单写者 | 当发生失败，消息应含占用方身份（pid/名）+ 建议动作 + 日志指针；三源对账差异可复算 |
| **S1** | 新脚本 `test_reports/f43/speed/measure_startup.py` | dev（冷/热） | BES1（阶段边界；可先以日志时间戳兜底并标注） | VB-3 | 可隔离 | 当跑 n≥21 冷 + n≥21 热，应产出分阶段 p50/p95 与到 `ports_ready`/`interactive` 两口径 JSON，复算脚本可重跑同结论 |
| **S2** | `start_dev.py`：`reclaim_userdata_baselines_on_start` 调用（`:897-947` 及调用点） | dev | BES2 | VB-3 | 单写者 | 当启动，`baselines` 不再在前台关键路径阻塞（改异步/后台/子时限），日志无 30s 同步阻塞；到 `ports_ready` 时间较基线下降 |
| **S3** | `start_dev.py`：kernel/bridge/dev 串行段 | dev | S2 | VB-3 | 单写者 | 当启动，串行关键路径被缩短（并行化/流水化），改前/改后分阶段表可复算 |
| **S4** | `start_dev.py` + 构建/生成调用（openapi/vite/重复构建） | dev | S3 | VB-3 | 单写者 | 当启动，重复构建/生成按 mtime/hash 命中复用，改前后调用次数/耗时下降 |
| **S5** | `start_dev.py` 日志写入（`_append_dev_log_line` / LOG_FILE） | dev | — | VB-3 | 单写者 | 当跑多次 run，日志按 run 轮转或滚动分片，单文件不超上限，旧日志按保留策略清理；168MB 不再出现 |
| **S6** | 阈值配置 + 回归守卫（新脚本/配置） | dev | S1 rerun + V2 裁决 | VB-4 | 可隔离 | 当设定目标值（人类 [V] 记录），回归守卫在超阈时失败（红先证两跑），正常时不误报 |
| **U1** | 视 V1：A=新独立窗口文件 / B=`启动Eureka座签活测.bat` / C=cherry（受 §4.2.1） | dev UI + CDP | BES3 | VB-5 | 视 V1 | 当启动，载体实时消费事件流并显示，无预设脚本动画；事件到达即反映，未到达不前进 |
| **U2** | 载体内容文件（依赖 U1 载体） | dev UI | U1 + BES1 | VB-5 | 串行 U1 后 | 当显示每条播报/动画，应绑定事件 `seq`；无对应事件不得显示（无假进度） |
| **U3** | 新脚本 `test_reports/f43/show/verify_truth.py` | dev + CDP | U1/U2 + BES2 | VB-5 | 可隔离 | 当运行验证器，显示序列 == 事件序列（seq 对账）；两跑：RED（去掉一事件→报不一致）/ GREEN（正常→一致） |
| **U4** | 打包启动屏（package/electron，defer） | packaged build | U1-U3 | VB-6 | 可隔离 | 当打包后启动，启动屏消费同一事件流且验证器通过；若未落地 → 显式 `未闭合/当前不可判定`，不得沉默 |

## 四、冲突图（边型四分类）

### 4.1 边分类

| 关系 | 点对 | 边型 | 处理 |
|---|---|---|---|
| 共享写面（同文件 `start_dev.py`） | BES2/BES3/R1/R2/R3/S2/S3/S4/S5 两两 | **串行边** | 单写者令牌，按 §六 顺序逐个落 |
| 共享写面（载体文件） | U1 → U2 | **串行边** | U2 在 U1 定稿后改同一文件 |
| 共享写面（cherry，若 V1=C） | U1(若C) / U4 | **串行边 + §4.2.1 逐文件列名** | 先争 V1 裁决再排 |
| 严格依赖（契约先产） | BES1 → BES2 → BES3；BES2 → R1；BES3 → U1/U3 | **串行边** | 阻断性门禁 |
| 严格依赖（测量先产） | S1(baseline) → S6 | **串行边** | 先基线后目标 |
| 严格依赖（生命序） | R1 → R2/R3；S2 → S3 → S4 | **串行边** | 控制流序 |
| 非严格依赖 | BES1 ⇢ S1、BES1 ⇢ U2 | **并行边 + 风险** | 可并行起草，正式收口时对齐 schema |
| 无关系 | S1 ∥ U3 ∥ 各设计文档 | **并行边** | 进独立集 |

### 4.2 冲突图（文字）

```
start_dev.py（单文件）: BES2 ══ BES3 ══ R1 ══ R2 ══ R3 ══ S2 ══ S3 ══ S4 ══ S5   （全部串行，宽度 1）
BES1 ──(严格)──> BES2 ──(严格)──> BES3
BES2 ──(严格)──> R1 ──(严格)──> {R2, R3}
S1(baseline) ──(严格)──> S6
U1 ══(同文件·串行)══> U2
U1/U2/U3 ──(接口)──> U4（defer）
{S1} ∥ {U3} ∥ {BES1设计} ∥ {R2矩阵文档} ∥ {R3诊断设计}   （独立集，互不碰同一新文件）
```

## 五、最大独立集（MIS）+ 宽度声明

```
MIS-0（设计/起草波，互不碰同一新文件） = { BES1, S1(harness 起草), U3(验证器起草), R2(matrix 起草), R3(诊断设计) }
MIS-1（start_dev.py 单写者波）          = 宽度 1，串行序：BES2 → BES3 → R1 → R2 → R3 → S2 → S3 → S4 → S5
MIS-2（演出层，载体已定后）              = { U1, U3(定稿) } 可并行；U2 串行于 U1 之后
MIS-3（收口波）                          = { S1(rerun), S6 } 串行（先基线后目标/守卫）
```

- **逐对复算（MIS-0）**：BES1 写 `test_reports/f43/bringup/`；S1 写 `test_reports/f43/speed/`；U3 写 `test_reports/f43/show/`；R2 写 `test_reports/f43/robustness/`；R3 主要改 `start_dev.py`（其设计文档可与实现分离）——**新文件两两不相交**；BES1 与 S1/U2 为软依赖（接口边，不阻断起草）；装置均为只读/无 → 可并行。
- **逐对复算（MIS-2）**：U1（载体文件）与 U3（验证器脚本）文件不相交 → 并行；U2 与 U1 同文件 → 串行。
- **B4 取最大核对**：未人为缩宽——`start_dev.py` 的 9 点是**真实同文件冲突**（非策略缩宽）；设计/脚本层已尽量拉入 MIS-0/2 并行。

> **宽度声明**：结构可并行宽 = **3**（MIS-0 最大独立集在资源充足时最多可同时 3-5 个起草，但受主线程注意力/资源门收窄）；**实际宽度 = min(结构机会, 主线程注意力, 失效隔离, 资源护栏)**。**关键路径（`start_dev.py`）= 宽度 1**，这是本支线最大结构约束。

## 六、调度设计（共享装置 / 共享写面）

| 共享面 / 装置 | 调度设计 |
|---|---|
| `start_dev.py`（单文件） | **单写者令牌**：MIS-1 顺序队列，一次只允许一个工作包落该文件；每点落盘后跑其单测再交下一令牌。**可选加法**（登记为 OPEN-refactor）：将 BES emitter / preflight / perf 抽到独立 helper 模块可放宽宽度——但本身是大改动，非首版范围。 |
| dev 实例（冷/热基线） | 分时窗：S1 基线独占跑；他路 dev 在场不阻塞（AGENTS §4.15），但基线用本实例 offset 与独立证据目录，避免串扰 |
| 共享核/桥 | 只读 attach/复用，**永不重启、永不杀**；若基线需冷启，冷启指「本实例 dev/缓存冷」，不重启共享核/桥 |
| 测试装置（§4.13 入口） | 所有正式通道 A/B 经 `test_entry_adapter.py`，run-scoped 证据目录；`cdp_run.lock` 仅 baseline 目标测试持有 |
| cherry（若 V1=C） | 先争 V1 裁决；按 `.trae/specs/s5-finalization/cherry-write-surface.md` 逐文件列名；未列名不可写 |

> **不靠减路回避**：`start_dev.py` 的串行是真实冲突，靠**令牌排程**，不靠砍点。

## 七、委派结构与深度

**中层准入三问（每分支带证据）**：

| 分支 | ① 闭包证据 | ② 接口证据 | ③ 净收益 | 结论 |
|---|---|---|---|---|
| **BES（组级语义层）** | 有独立闭合判据（FC5） | 事件契约入 §九 接口表；被 S1/R3/U 消费（≥2 叶共享组级产物） | 统一真相源省去三处各自造阶段口径，避免漂移 | **建层（组级契约 owner）** |
| **R** | 有 FC1/FC2 判据 | 写面 start_dev.py、消费 BES 事件入接口表 | 集中鲁棒性决策 > 分散改 | 建层 |
| **S** | 有 FC3/FC4 判据 | 消费 BES 阶段边界；写 start_dev.py | 集中测速与优化 > 分散 | 建层 |
| **U** | 有 FC6 判据 | 消费 BES；写载体（视 V1） | 集中演出与验证 > 分散 | 建层 |

**深度自定**：根 → 4 分支 → 叶 = **2 层嵌套（3 级）**。BES 作为组级上游先落；S4 需时可下钻叶（重复构建/openapi/vite），不改变主结构。不设固定上限，按结构自然涌现。

## 八、逐点委派就绪 brief

**BES1**：边界=只写 schema 草案目录与本文档；接口=字段集供 BES2/S1/U2；判据=FC5；禁区=不写 `public/`。
**BES2**：边界=只改 `start_dev.py` 阶段缝合点（单写者）；接口=发 BES1 事件；判据=FC5；禁区=不改启动语义（仅观察埋点）。
**BES3**：边界=`start_dev.py` 有界环 + 新读取模块；接口=给 S/U/R 读；判据=FC5；禁区=不写产品契约。
**R1**：边界=`start_dev.py` 前置顺序；接口=BES2 事件、端口谱；判据=FC1；禁区=不按名杀、不碰共享核/桥/外部 Cherry。
**R2**：边界=`start_dev.py` + matrix 文档；接口=R1；判据=FC2；禁区=不复活陈旧 state。
**R3**：边界=`start_dev.py` 失败消息/三源对账；接口=R1；判据=FC1；禁区=不打印 key。
**S1**：边界=新 harness 脚本；接口=BES1 阶段边界；判据=FC3；禁区=不碰共享面。
**S2-S5**：边界=`start_dev.py`（单写者，逐点）；接口=BES2；判据=FC4；禁区=不引入无界等待。
**S6**：边界=阈值/守卫脚本；接口=S1 rerun + V2；判据=FC4；禁区=目标未 [V] 不得硬编码。
**U1**：边界=载体（视 V1）；接口=BES3；判据=FC6；禁区=不预设动画。
**U2**：边界=载体内容（U1 后）；接口=U1+BES1；判据=FC6；禁区=无事件不显示。
**U3**：边界=新验证器脚本；接口=U1/U2+BES2；判据=FC6；禁区=不改口径掩盖不一致。
**U4**：边界=打包（defer）；接口=U1-U3；判据=FC6；禁区=不得沉默降级。

**证据落点（双落点）**：

| 点 | 主落点 | 第二落点 | 台账行 |
|---|---|---|---|
| BES1-3 | `test_reports/f43/bringup/` | `note.md` | tasks §四 |
| R1-3 | `test_reports/f43/robustness/` | `note.md` | tasks §四 |
| S1-6 | `test_reports/f43/speed/` | `note.md` | tasks §四 |
| U1-4 | `test_reports/f43/show/` | `note.md` | tasks §四 |

## 九、接口表（跨界边）

| 相邻单元 | 我产出 | 我依赖 | 共享面 |
|---|---|---|---|
| `start_dev.py` | 事件 emitter / fail-fast 前置 / perf 改造 | 现有阶段缝合点 / detached 模型 / 端口谱 | 同文件写面（最高冲突） |
| 根级 `启动Eureka座签活测.bat` | 演出消费（若 B）/ 触发（若 A/C） | 现有薄封装 | 同文件（视 V1） |
| `cherry-studio-v1.9` | 启动屏（若 C）/ 读取 | API server 顺延 / 启动挂点 | 写面（受 §4.2.1） |
| 共享核(23336/4096)/共享桥(8770) | 复用/attach | lease/sidecar/healthz | 只读（永不杀） |
| `public/schema/` | 事件帧草案（V4 冻结则 s0601） | 契约规矩 | 弱接口（经 Geass，本 DRAFT 不写） |
| `test_entry_adapter.py` | 通道 A/B run | 唯一入口 | 装置 |
| `blackbox` BringupRecorder | 无（参照） | 参考语义 | 参考 |

## 十、失败回退锚点

| 点 | 回退锚点 |
|---|---|
| BES1 | schema 草案上一版（append 区保留） |
| BES2/BES3 | `start_dev.py` 改前快照（每点前留） |
| R1-R3 | 启动控制流改前快照 |
| S2-S5 | 每项优化前「改前基线」点 |
| U1-U3 | 载体/内容/验证器改前快照 |
| **单元级** | 删除新增脚本与草案；`start_dev.py` 回退到 f43 起始快照；不回滚共享核/桥 |

## 十一、树级自检（A-E + F）

- **A 结构完整**：A1 判据↔节点双向覆盖（见 `checklist.md §一`，FC1-8↔16 点）✔；A2 六列填满（U1 写面随 V1，已声明为「视 V1」非待定）✔；A3 边标型（§四）✔。
- **B 并行合理性**：B1 MIS-0/2 逐对复算（§五）✔；B2 串行边=`start_dev.py` 同文件 + 生命序，已归因 ✔；B3 前置真需（BES 契约先产、R1 先于 R2/R3、S1 先于 S6）✔；B4 未缩宽（start_dev.py 串行是真实冲突）✔。
- **C 调度**：C1 每共享面有调度（§六）✔；C2 验证批次合并（VB-0..VB-6，避免每点全量）✔。
- **D 可复算**：D1 矩阵→冲突图→独立集→调度重算一致（§三-§六 自洽）✔；D2 假设清单（§十二）✔。
- **E 风险**：E1 逐点回退（§十）✔；E2 重开条件（§十三）✔。
- **F 树级**：F1 各分支准入证据在案（§七）✔；F2 接口表完整（§九）✔；F3 叶=单点工作包 ✔；F4 无空壳层（BES 为真组级契约 owner，非转发）✔；F5 每层有净收益 ✔；F6 跨簇共享面有调度（§六）✔。

> 通过标准：A-F 全过 + 无「未归因项」→ 拓扑可提交审查。**本 DRAFT 自检为规划期自查（通过 ≠ 独立审查通过）。**

## 十二、假设清单（推断项不得用于合并 / 拆分）

**已验证（现场证据）**：F-1..F-11（`spec.md §3.1`）——bat 失败、23333 外部占用、+48s 非 fail-fast、30s baselines、168MB 日志、真实缝合点行号、端口谱、黑盒参照、STARTUP ~+32-36s。

**推断（不得用于合并 / 拆分，需后续测证）**：
1. 「核/桥/dev 可并行化缩短关键路径」——**推断**；实际收益须 S3 测量（S3 的存在本身基于此推断，若测证无可回收空间，S3 应登记为「无净收益」并合入 S2）。
2. 「外部占 23333 时安全自动顺延可行」——**推断**；须 R2 矩阵 + V3 确认（Cherry 原生 +1 顺延是否在 start_dev 监控口径下安全复用）。
3. 「BringupRecorder 语义可作参照」——**用户断言**，未独立复核；仅作参考，不作依赖。
4. 「baselines 30s 可异步化且不破坏保护语义」——**推断**；须 S2 测证（异步化后仍须 `--protect-active` 有效）。

## 十三、重开条件

| 触发 | 动作 |
|---|---|
| V1 裁定载体（A/B/C） | 重评 U1 写面、cherry 写面、U2/U3 依赖，重排 MIS-2 |
| V2 裁定目标口径 | 重评 S6 阈值与 S1 测量点 |
| V3 裁定端口策略 | 重评 R1/R2 判据与注入用例 |
| V4 裁定是否冻结契约 | 重评 BES1 落位（dev 草案 vs public/schema via s0601） |
| S3 测证无净收益 | 合并 S3 入 S2，缩减点数与批次 |
| recon R1/R2 到位且与事实冲突 | 重审 F-1..F-11 与相关点 |
| 外部环境变化（外部 Cherry 卸载 / 端口释放） | 重评起始状态矩阵与高频路径 |

## 十四、变更区（append-only）

> v1-draft（`2026-12-02`）：初版 DRAFT——16 点、2 层嵌套、BES 组级底座；登记 start_dev.py 单写者串行约束；V1-V4 开放分叉。后续追加不覆写。

## 十五、交接（三段，强制）

- **(1) 工程过程**：读 X4-D1/D2 + 模板 → 核 `start_dev.py`/日志/STARTUP/port_spectrum/blackbox/bat → 反推交付物 → 拆 16 点 → 冲突图 → MIS → 调度。
- **(2) 交接状态**：拓扑 DRAFT 完成待审 · 三值 = **未闭合**；16 点均 `未开始`。
- **(3) 最终结果**：结构面 DRAFT（§三 矩阵 + §四 冲突 + §五 MIS + §六 调度 + §七 委派）；未闭合项 = 全部点 + V1-V4 + recon；接续入口 = 主线程发起 GN-004 → 波次 0（MIS-0 起草）。

## 十六、实际执行拓扑（as-run）与残差（append-only，2026-12-03）

> 本节记录**实际如何执行**，不改 §一–§十五 规划结构。证据见 `tasks.md §九–§二十`、`note.md §十八`、`test_reports/f43/**`。

### 16.1 实际波次与串并行

| 阶段 | 实际执行形态 | 并行宽度 | 依据 |
|---|---|---|---|
| W0 起草 / recon | spec/R1/R2/R3/U0 均以 `general` 子代理或主线程起草 | 3–5 起草 | `note.md §十/§十一` task_id |
| W1（start_dev 单写者） | 单写者串行：端口分类 + spawn 前 fail-fast + owner 闸门 + baselines 异步 + 日志 20MB×5 + bringup 发射器；U1 启动窗口（新文件）并行 | 2（start_dev ∥ startup_ui） | `note.md §十二` |
| W2 集成 | PID 复用保护 + 真实 E2E（脏现场等价双击） | 1（集成） | `robustness/W2_evidence.md` |
| S1/S0 | 基线测量 ∥ 瓶颈分析（2 子代理） | 2 | `note.md §十三` |
| S2/S3/S4/S5 | 主线程内联串行（start_dev/cherry 同写面约束） | 1；局部叶 A/B 并行取证 | `tasks.md §十二–§十五` |
| P0→P1→P2a/P2b→P3/P4→P5→P5b | P0/P1 串行；**P2a ∥ P2b**（不同文件）；P3 ∥ P4（不同写面）；P5/P5b 串行收口 | 2（P2a∥P2b、P3∥P4） | `EXECUTION_GUIDE §10.2`；各报告 |
| 闭合证据（n=100 / E2E / HMR） | 主线程内联；E2E/HMR 经适配器 | 1（单栈串行，避免共享面争用） | `closure/N100_REPORT.md §一` |

### 16.2 关键路径

- **结构关键路径 = `start_dev.py` 单文件写面（宽度 1）**——规划判断与执行一致；BES2/BES3/R1/R2/R3/S2–S5 均串行落该文件（§六 令牌排程）。
- **实测启动关键路径**（首批 W2 单次）：`renderer_interactive`（ports_ready→interactive ≈16.0s）> `vite` ≈6.5s > `api` ≈4.2s > `bridge` ≈4.4s > `kernel` ≈3.4s > `disk_gate` ≈3.0s（`W2_evidence.md §3.2`）。
- **后续优化**：首屏诚实探针 + lazy（S3）后 renderer 从 21.9s 降到低负载初测 ≈17.2s；再经 prebuilt 通道，Step1 p50 落到 5.5–6.7s（P3/P5），端到端 p50 7.7–9.7s（CLICK n=100 / P5b n=21）。

### 16.3 残差（as-run，与 §十三 规划重开条件对齐）

1. **cold 目标未达**：自有核/桥/api 冷启 ≈14.5s+13.7s，cold p50 49073/p95 62500（`speed/FINAL.md §二`）——基建面。
2. **packaged 拓扑未执行**：J7 走 provider 同一路径设计，但打包运行时未进包 → `blocked/deferred`（人类不碰打包）。
3. **FC2 单一聚合矩阵表未成文**：关键状态以分散用例覆盖（`checklist.md §一.2`）。
4. **R3 三源对账未接**：诊断增强，非 FC1 核心阻断。
5. **S6 回归守卫未成阈值门**：V2 目标只测不设门；cold 未达。
6. **GN-004 / G2**：GN-004 已发起（task_id `ses_dc44dac73ffegY5bGdUbmXT2k4`；无 HARD / 警示放行；反馈仅输入）；**G2 已闭合（主线程，2026-12-03；`current-note.md` f43 段 + 七字段已写 → FC8=已闭合）**。
7. **`#/agents` 持久首屏冷缺陷**：`当前不可判定`（暖缓存未稳定复现），另案。

## 十七、as-run 启动面 UI / 鲁棒性波次与残差（append-only，2026-12-04）

> 人类 2026-12-04 指令：「启动的问题收口。杀干净，对齐现状，更新锚点。」本节记录签收 B scope 后追加的「启动面」实际执行拓扑，不改 §一–§十六 规划/历史结构。

### 17.1 实际波次与串并行

| 波次 | 实际形态 | 并行宽度 | 证据 |
|---|---|---|---|
| 启动 UI 重构（ui2–ui6） | ui2 事件源/阶段/强制终止 → ui3 构思 → ui4 splash/关闭点/呼吸灯组件 → ui5 单行居中 → ui6 读秒/crossfade/交接；ui4 内 splash 与呼吸灯组件并行，ui5/ui6 串行收口 | 1–2 | `test_reports/f43/ui2..ui6/**` |
| 呼吸灯真机 live | ui4/lamp_live：offset 231 prebuilt live（发现并绕过 R1 userData 冲突） | 1（单实例） | `test_reports/f43/ui4/lamp_live/**` |
| 鲁棒性补丁（robustness2–4） | robustness2 prebuilt 自动构建/降级 → robustness3 冷机 kernel/bridge 冷启 → robustness4 陈旧 bridge sidecar；各含通道 A + 红先证 + 冷机 E2E，主线程串行收口 | 1（共享面单栈） | `test_reports/f43/robustness{2,3,4}/**` |

### 17.2 关键路径与共享面

- **关键路径 = 真实冷机启动链**（prebuilt 自动构建 → chatbox_ready → prewarm 冷启 kernel/bridge → api/models/agent → eureka_ready）；robustness3/4 的 E2E 均经 `test_entry_adapter.py`，冷启核 guard 脱离进程树需显式 `u0_kernel_standalone --stop`。
- **共享面纪律**：E2E/live 只停自身 owned spawn / 自有冷启 guard；未杀共享核 23336 / 桥 8770 / 他实例（每份 EVIDENCE / README 收尾段）。

### 17.3 残差（as-run）

1. **packaged / J7**：`blocked/deferred`（F44 未进包）。
2. **V2 cold 目标**：`未闭合（测量口径单列）`（cold ≤24/≤31s 未达）。
3. **灯真实 bbox / 动画帧**：`未独立复跑（单次 live）`（`ui4/lamp_live/`）。
4. **reduced-motion**：`当前不可判定（未取证）`（live 脚本 `reduced_motion=False`，无截图）。
5. **强制终止真实点击**：`未闭合（真实 GUI 点击未独立复现；单测/实测清理有证据）`。
6. **`SetForegroundWindow`**：`best-effort`（`startup_ui/app.py:670-690` try/except）。
7. **R1 full-isolation userData 冲突**：`未修（受控绕过）`（prebuilt+full 与在跑实例争单例锁 → exit 0；live 用 self-iteration 绕过）。

> 启动面整体 = `已闭合（program-level, human instruction 2026-12-04）`；残差显式；**不宣称产品全绿/打包完成**。判据↔证据见 `spec.md §十五` / `checklist.md §十` / `tasks.md §二十二`。
