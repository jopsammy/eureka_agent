# f37 漂移修复 · 结构面（topology.md）

> **状态**：规划（L2）。只登记结构、写面、串并行、委派、资源、门与回退；不重复 spec 的规范内容。
> **本批未执行任何 WP（除 WP0 规划本身）。**

---

## 〇、三段交接

### (1) 工程过程

1. 从 spec §二~§八 导出工作包（WP1–WP8）。
2. 按**写面互斥**拆叶；识别组级共享产物（`anchor-header/v1` 契约口径、AH 码表、策略开关语义、迁移不变式）。
3. 排串并行：契约/策略 → 捕获+校验 → 模板/Homura → 迁移 → 注入 → public 落位 → 独立核验 → 收口。
4. 标资源门、人类门、GN-004 时点、失败回退。

### (2) 交接状态

- **WP0（规划）已完成**；WP1–WP8 + WP4-G **全部未启动**（待人类 `[V]`）。
- 本批实际拉起的子代理 = 3 个只读叶（A/B/C）+ 1 个 GN-004 审查叶；`task_id` 见 `tasks.md §一`。**GL-DR（组级 lead）的 `task_id` = 缺失（系统崩溃中断，未捕获）**（P1-13 如实登记，不写"本会话自身"）。

### (3) 最终结果

- 工作图 DAG、WP 表（写面/owner/依赖/串并行/回退）、组级语义层、门与停止条件。

---

## 一、工作图（DAG）

```text
GL-DR 组级语义层（子代理承载；主线程不兼任）
  持有：spec/topology/tasks/checklist + anchor-header/v1 契约口径 + AH 码表 + 迁移不变式
  │
  ├─ WP0 规划（本批，已完成）
  │    四锚 + note + 变更档 + 只读证据 A/B/C + GN-004 审四锚
  │    ▲ 人类 [V] 门
  │
  ├─ WP1 契约与策略层（串行首项）
  │    anchor_header schema 草案 + core/header_policy.py（EUREKA_HSG_HEADER 单点）+ AH 码表常量
  │    ├── WP2 捕获 + 校验（依赖 WP1）
  │    ├── WP2b 活跃过滤（依赖 WP2；P1-G：RETIRED_CARRIERS 排除 @v2）
  │    └── WP3 模板 + Homura 双落点（依赖 WP1；与 WP2 并行，写面不交叠）
  │
  ├─ WP4-G 生成器对齐（依赖 WP2；先于 WP4 apply；P1-7）
  │    build_documents_v2 / build_new_standard / h14 gen_documents 改为顶部 header；
  │    验收 = 重生成后 enforcer AH-* 域 0 block（L-03 残留 24 不计入）；未对齐前 M1/M2 语料冻结
  │
  ├─ WP4 迁移（依赖 WP2 + WP4-G；与 WP5 并行）
  │    dry-run → M1 86 → M2 44 → M3 F701@v3（Homura 门）→ 守恒复算（219 = 131 + 87 + 1）
  │
  ├─ WP5 注入层（依赖 WP1+WP2；与 WP4 并行）
  │    捕获→拼接→预算/去重 + 桥最小接线 + 空转修复
  │
  ├─ WP6 public 契约落位（依赖 WP1；独立 s0601+Geass+人类队列，不阻塞 WP4/5）
  │
  ├─ WP7 独立核验与双通道（依赖 WP2/4/5 全绿）
  │    独立只读核验叶 + 通道 A（适配器入口）+ 通道 B（MDLT）
  │
  └─ WP8 收口（依赖 WP7；含 enforce 切换 + 四锚同步）
```

---

## 二、组级语义层（GL-DR）

- **组级语义层存在**：WP1–WP8 + WP4-G 共享"契约口径 / AH 码表 / 策略语义 / 迁移不变式"这一组级产物，且共享 `.trae/specs/f37-drift-repair/**` 写面。**承载要求（规范原文不弱化）**：组级语义层**必须由子代理承载**（主线程不兼任）。**未满足事实（P1-13）**：本批前身 GL-DR 的 `task_id` 因系统崩溃丢失（未捕获），**无法证明其为独立子代理**——故本批**不宣称"已满足必须子代理承载"**，只登记"组级职责已履行、承载证据缺失"。修复批 GL-FIX 由主线程派发；GL-FIX 自身 `task_id` 由**主线程**捕获回填（子代理不得自报）。
- GL-DR / GL-FIX 职责：持有四锚与契约口径；维护组内判据一致；调度叶；集成残差；向人类/上级返回闸门包。
- 可在自身委派范围内再拆叶（`general`，可嵌套）；**不得越级宣称闭合**；人类裁决点返回闸门包（证据 + 选项 + 待决 + `parent_task_id`）。
- **本批实际写面**（自证）：`.trae/specs/f37-drift-repair/**` + `.trae/documents/20261110_模块13_f37机械头部漂移修复.md` + `test_reports/f37/drift/wp0/**`（修复批取证）；`test_reports/f37/drift/{A,B,C}/**` 由前身叶 A/B/C 各写各自子目录。

---

## 三、写面互斥（每文件一个 owner）

| 写面 | owner | WP | 说明 |
|---|---|---|---|
| `modules/模块13.../core/header_policy.py`（新） | 叶 P1 | WP1 | `EUREKA_HSG_HEADER` 唯一读取点；禁止他处写死 |
| `modules/模块13.../core/retired_carriers.py`（新） | 叶 P1 | WP1 | **`RETIRED_CARRIERS` 唯一写入点**；WP2b/WP4 只读（P2-3） |
| `test_reports/f37/drift/schema/**`（schema 草案） | 叶 P1 | WP1 | `anchor_header.schema.json` 草案 + 正反 fixture |
| `modules/模块13.../extractors/**` | 叶 P2 | WP2 | 捕获（`extract_declared`）+ AH-POS 判定 |
| `modules/模块13.../validators/**` | 叶 P2 | WP2 | AH-SCHEMA/POSITION/MISSING/DUAL/RETIRED/MULTI + `--carrier` |
| `modules/模块13.../core/state_vector.py` | 叶 P2b | WP2b | `RETIRED_CARRIERS` 显式排除 `@v2`（P1-G） |
| `modules/模块13.../core/fold.py` | 叶 P2b | WP2b | 同口径活跃过滤（P1-G） |
| `modules/模块13.../ui/live_snapshot.py` | 叶 P2b（如需要） | WP2b | UI 活跃路径同步（P1-G） |
| `modules/模块13.../templates/**` | 叶 P3 | WP3 | 头部模板 + 迁移注记 |
| `modules/模块2.../agent_config/Homura/Homura_prompt.md` | 叶 P3 | WP3 | rule 1/10 增补 + 小节头 |
| `.opencode/agents/Homura/prompt.md` | **外部/需显式授权（非本支线写面）** | WP3 同步项 | **必须与上者逐字节同文**；未获授权时**不写**，登记为未闭合前置（P2-14） |
| `test_reports/f37/hsg/new_standard/tools/build_documents_v2.py` | 叶 P4G | WP4-G | 块写入位置改顶部（`:204`） |
| `test_reports/f37/hsg/new_standard/tools/build_new_standard.py` | 叶 P4G | WP4-G | 块写入位置改顶部（`:134`） |
| `test_reports/f37/hsg/h14/c/tools/gen_documents.py` | 叶 P4G | WP4-G | 块写入位置改顶部（`:230/:288-290`） |
| `test_reports/f37/hsg/new_standard/documents/**`（86） | 叶 P4a | WP4 | M1 重定位（body_hash 不变） |
| `test_reports/f37/hsg/h14/documents/**`（44） | 叶 P4b | WP4 | M2 重定位 |
| `.eureka/.anchors/specs/F701_eureka-prokaryon@v3/**`（新建） | **Homura（治理面）+ 人类单点授权** | WP4-M3 | **`.eureka/.anchors/**` 默认只读**（AGENTS §4.1.1）；写入须人类逐路径授权，且不得就地改 `@v2` |
| `.trae/documents/archive/anchors/legacy/**` | **禁写** | — | archive 豁免，字节冻结（I-MIG-3） |
| `modules/模块0.../u0_hsg_signal.py` | 叶 P5 | WP5 | 声明头捕获/格式化/预算/去重 |
| `modules/模块0.../u0_http_bridge.py` | 叶 P5 | WP5 | 仅最小接线（调用点 + 端点），不做无关改动 |
| `public/schema/anchor/**` | **Geass** | WP6 | 仅 CH-DRIFT-1/2/3 获批后；s0601 + 人类（CH-DRIFT-3 = adapter `input_kind` 新枚举） |
| `test_reports/f37/drift/{wp1..wp5,verify}/**` | 对应叶 | — | 证据与红先证 |
| `.trae/specs/f37-drift-repair/**` | **GL-DR** | — | 叶只读或提案，不得直改四锚 |

> 同一文件不得双 owner；需要并行的写面必须拆文件（WP2 与 WP3 已按目录/文件拆开）。

---

## 四、WP 表（含串并行 / 依赖 / 回退）

| WP | 内容 | owner | 依赖 | 并行 | 回退 |
|---|---|---|---|---|---|
| **WP1** | schema 草案 + `header_policy.py` + AH 码表 | 叶 P1 | WP0 `[V]` | 首项，串行 | 删两个新文件即回退（无既有面改动） |
| **WP2** | 捕获 + 校验（AH 七码 + 2 信息级 + `--carrier`） | 叶 P2 | WP1 | 与 WP3 并行 | 恢复 `l0_declared.py`/`anchor_validate.py` 原文件（备份 sha256） |
| **WP2b** | 活跃过滤（`RETIRED_CARRIERS` 排除 @v2） | 叶 P2b | WP2 | 与 WP3 并行 | 还原 `state_vector.py`/`fold.py` 备份；不改 `.anchors` |
| **WP3** | 模板 + Homura 双落点 prompt | 叶 P3 | WP1 | 与 WP2 并行 | 恢复模板与两处 prompt（sha256 `50617F1A…` 基线） |
| **WP4-G** | 生成器对齐（顶部 header + 散文口径；**沙箱副本重生成，不覆盖 M1/M2**） | 叶 P4G | WP2 | 与 WP5 并行；**先于 WP4 apply** | 还原三份生成器（备份 sha256）；语料保持冻结 |
| **WP4** | 迁移 M1/M2/M3 + 守恒 | 叶 P4a/P4b + Homura(M3) | WP2 + WP4-G | 与 WP5 并行 | 按 `backup/<sha256>.md` 逐文件还原；archive 不动故无回退需要 |
| **WP5** | 注入层（捕获→拼接→预算/去重 + 空转修复） | 叶 P5 | WP1、WP2 | 与 WP4 并行 | `EUREKA_HSG_HEADER=off` + 删除声明头段路径 |
| **WP6** | `public/schema/anchor/anchor_header.schema.json` 落位 | **Geass** | WP1 | 独立队列 | 需单独 public 授权删除；未批前用内置 schema |
| **WP7** | 独立核验 + 通道 A + 通道 B | 叶 V1（独立只读）+ 叶 V2（B/MDLT）+ GN-004 | WP2/4/5 | V1 与 V2 可并行（写面分开） | 不全绿 = 不进入 WP8；登记残余 |
| **WP8** | 收口：`warn→enforce` 切换 + 四锚同步 + 变更档终稿 | GL-DR | WP7 + 人类 | 串行 | 不切 `enforce` 即保持 `warn`；四锚可回滚到本规划版 |

### 4.0 冲突图与最大独立集（P2-6，可复算）

- **节点**：WP1 / WP2 / WP2b / WP3 / WP4-G / WP4 / WP5 / WP6 / WP7 / WP8。
- **冲突边定义**：两节点写同一文件或同一目录，或一节点依赖另一节点产物（依赖边）。按 §三 写面表逐文件比对。
- **冲突边**：WP1—WP2（retired_carriers 由 WP1 写、WP2 读）、WP1—WP2b（同）、WP1—WP3（无共享写面，仅依赖）、WP1—WP6（schema 草案→落位）、WP2—WP2b（读取捕获/校验）、WP2—WP4（迁移需新校验）、WP2—WP5（注入需捕获）、WP4-G—WP4（生成器→语料，硬串行）、WP7—WP8（收口依赖）。
- **无冲突（可并行）**：WP2∥WP3；WP2b∥WP3；WP4∥WP5；WP4-G∥WP6；WP6 与 WP4/5 无共享写面。
- **每波最大独立集（按依赖序）**：
  - W1：`{WP1}`（首项串行）；W1b：`{WP2, WP3}` 或 `{WP2b, WP3}`（WP2b 依赖 WP2）。
  - W2：`{WP4-G, WP6}` → `{WP4, WP5, WP6}`。
  - W3：`{WP7}`（其内部 V1/V2 写面分离，可并行）。
  - W4：`{WP8}`。
- **复算口径**：独立集 = 两两之间无写面交叠且无依赖边；本表由 §三 写面表逐文件比对得出，不依赖"感觉并行"。

### 4.1 每轮拓扑复核（§4.17 五要点）

- 批次开始/结束、检查点、阻塞解除、资源变化时，**必须显式回答**：串并行 / 嵌套深度 / 并行宽度 / 装置通道是否仍最优。
- 本轮复核结论：WP2∥WP3（写面不交叠，可并行）；WP4-G → WP4 为**硬前置**（否则重生成会退回中部/尾部）；WP4∥WP5（语料写面 vs 模块0 写面，可并行）；WP6 独立队列不阻塞；WP7 必须**独立叶**（不得由实现叶自审）。
- 资源充足时最大化宽度；资源紧张时减宽度/串行化，**不删语义层**（组级口径仍由 GL-DR 持有）。

### 4.2 委派契约七项（每叶必带）

每叶 prompt 必须含：角色/边界（可写面 + 禁写面）、交付物（路径 + 格式）、消费者（谁读、读什么字段）、验收（机判判据 + 检查方式）、失败回退（回到哪个检查点/谁接管）、拓扑依赖（上游产物 + 并行/串行 + 共享窗口）、成本窗口（工作量 + 时限 + 是否需独立复核）。**缺一项 = 委派无效。**

---

## 五、串并行与波次

| 波 | 内容 | 串行门 |
|---|---|---|
| **W0** | WP0 规划 + GN-004 审四锚 + 人类 `[V]` | 无实现 |
| **W1** | WP1 →（WP2 ∥ WP3）→ WP2b | 契约口径 + 策略单点 + 活跃过滤正反测试 |
| **W2** | WP4-G → WP4；WP5 ∥ WP4；WP6 独立推进 | 捕获/校验绿 + 生成器重生成 AH-* 域 0 block（L-03 残留 24 不计入） |
| **W3** | WP7（独立核验 + A/B 双通道） | 迁移守恒 + 注入可见 |
| **W4** | WP8 收口（enforce 切换 + 签收） | 双通道全绿 + GN-004 + 人类 |

- **硬串行**：策略单点 → 捕获/校验 → 迁移 → 注入验收 → 双通道 → enforce。
- **可并行**：模板/Homura 与 捕获/校验；迁移与注入；通道 A 的两组用例族。
- **不可并行**：同一文件双写；`warn→enforce` 与迁移同窗口；B 通道与其他 dev 实例共用同一 offset。

---

## 六、资源、时间与协同纪律

- 单命令 ≤120s；单次执行/复跑 ≤5min（未获批不得超）；**代码级时间墙**（watchdog + hard deadline + stall 判定 + finally 清理）。
- 一切正式测试执行经 `test_reports/_harness/test_entry_adapter.py` 唯一入口（§4.13 F40）。
- spawn 前 `avail ≥ 6144MB`；单进程 RSS > 1GB 停手。
- **WP1–WP6 全部为静态作业**（文件/单测/contract），**不需 dev/live**。
- **仅 WP7-B（MDLT）需要 dev 实例**：offset 领用登记（`test_reports/instances/OFFSET_REGISTRY.md`）+ MDLT v2 前置门 + 单案 ≤120s；**不重启共享核 4096 / 桥 8770**；不弹可见窗。
- 跨支线：`.eureka/.anchors/**` 与 `public/**` 属共享/受保护面 → 走人类授权窗口，必要时按 `cross-branch-coordination`。

---

## 七、GN-004 / 人类门时点

| 门 | 时点 | 内容 |
|---|---|---|
| **G-DRIFT-0** | 本批（已拉） | 审四锚：漂移证据、契约定稿、迁移计划、验收与回退 |
| **人类 [V]-1** | WP0 后 | 批准四锚 + 裁 §九 **六项（V-DRIFT-1..6）**；其中 V-DRIFT-5（P1-6 正文散文）与 V-DRIFT-6（P2-15 push/pull）**只给选项与推荐，不代裁** |
| **G-DRIFT-W1** | WP1+WP2+WP2b 后 | 审契约/策略/捕获/校验（AH 七码 + 2 信息级 + 位置矩阵 + 红先证）+ 活跃过滤（`@v2` 排除 / `@v3` 在 / uniqueness=0） |
| **人类 [V]-2** | WP4 dry-run 后、apply 前 | 审 131 份预览 + 守恒口径 + 例外清单 |
| **G-DRIFT-W1b** | WP4-G 后 | 审三份生成器重生成结果：顶部 header + 散文一致 + `enforce` 下 AH-* 域 0 block（L-03 既有残留 24 不计入）（P1-7） |
| **G-DRIFT-W2** | WP3+WP4 后 | 审模板/Homura 同文（若 `.opencode` 未授权则登记为未闭合）+ 迁移不变式 131/131 |
| **人类 [V]-3** | WP8 enforce 切换前 | 批准 `warn→enforce` |
| **G-DRIFT-T3** | WP7 后 | 全量收口审查（P0/P1/P2） |
| **人类 [V]-4** | 最终 | 签收 |

- **子代理可在自身委派范围内自行发起并闭环 GN-004**；**不得越级宣称闭合**；越级/人类裁决点返回闸门包。

---

## 八、停止条件（任一命中即停手）

1. 迁移 `body_hash` 漂移 / archive 字节漂移 / 双载体出现。
2. `enforce` 下 131 份 AH-* 域非 0 block，或 L-03 数 ≠ 24（131+87 验证集）或 retired @v2 单列 ≠ 5 或 L-06 重复基线 ≠ 172。
3. 单次执行 >5min（未获批）或代码级时间墙缺失。
4. `avail < 6144MB` 或单进程 RSS > 1GB。
5. 需写 `public/**`/`.eureka/.anchors/**` 而未获人类授权。
6. 红先证失败或器械自检不成立 → 该案 `UNDECIDABLE`。
7. 共享核/桥异常或需重启（须协同，不得单方）。
8. 发现 spec 口径与既存契约冲突 → 返回闸门包，不静默选边。

---

## 九、失败回退与恢复点

| 阶段 | 回退点 |
|---|---|
| WP1 | 删 `header_policy.py` + schema 草案（无既有面改动） |
| WP2 | 还原 `extractors/**`、`validators/**` 备份（sha256 对照） |
| WP3 | 还原模板 + 两处 prompt（基线 sha256 已登记） |
| WP4 | `backup/<sha256>.md` 逐文件还原；archive 从未改动 |
| WP5 | `EUREKA_HSG_HEADER=off`；删声明头段路径 |
| WP6 | 未落 public 前用内置 schema；已落位删除需单独 public 授权 |
| WP7/WP8 | 保持 `warn`；四锚可回滚到本规划版；不宣称闭合 |

---

## 十、修订记录（append-only）

- **v1（2026-11-11）**：结构面首版。DAG、GL-DR、写面互斥、WP1–WP8、串并行、资源与门、停止与回退。**未执行任何 WP（WP0 规划除外）。**
- **v2（2026-11-11，修复批 GL-FIX）**：P1-7 新增 WP4-G（生成器对齐，先于 WP4 apply）+ G-DRIFT-W1b；P1-13 GL-DR `task_id` 缺失如实登记、组级承载口径改写；P2-14 `.opencode/agents` 标为外部/需显式授权；写面补 WP4-G 三文件与 `wp0/**`；W2 门加"生成器重生成 AH-* 域 0 block（L-03 残留 24 不计入）"。**仍未执行任何 WP。**
- **v3（2026-11-11，复审 #2/#3 修复）**：P1-G 新增 **WP2b**（`core/state_vector.py` / `core/fold.py` / 必要时 `ui/live_snapshot.py`：`RETIRED_CARRIERS` 显式排除 @v2）+ W1 门；P1-F 所有 `enforce 0 violations` 改 AH-* 域 0 block + L-03 24 独立判据；P1-E 议程 1..6。**仍未执行任何 WP。**
- **v4（2026-11-12，M3 人类裁决 · append-only）**：人类裁决**删除 `FIXATION.md`、删除 `@v2`、F701 五份固定文档就地各加 `anchor-header`、不建 `@v3`**。据此校正本文件：§一 DAG 的「M3 `F701@v3`」与「守恒复算 219 = 131 + 87 + 1」→ **M3 = 五份固定文档就地加头 + 删除 FIXATION/@v2（无 @v3）**、**守恒 222 = 135 + 87 + 0**；§三写面 `@v3/**` → `F701_eureka-prokaryon/**`（五份就地加头 + 两处删除，Homura + 人类逐路径授权）；§五门 G-DRIFT-W1/W2 的 `@v3` 断言作废；§八停止条件 `retired @v2 ≠ 5` 作废。**原行保留作历史，不作验收值。** 本批只准备 payload 与草稿同步；**未执行任何 WP**。
