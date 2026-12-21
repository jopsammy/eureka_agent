# Q1 V2 校准记录（CALIBRATION）

> 校准时间：2026-12-05｜执行：Q1 组长（重构单闭合，未 spawn 下级）｜依据：人类 7 条校准反馈 + `highlights_final.json`（31 条）
> 纪律：只读产品；唯一写面 = `test_reports/promo_research/q1_highlights/`；保留旧文件。
> 结果：原 31 → **V2 30 条**（合并 1 / 删除 1 / 改写 3 / 新增 1）；每条打 `type` T1–T4；改动证据全部重新核验（文件存在 + 行号在范围内，`ALL_VALID`）。

---

## 一、逐条回应 7 条反馈

### 反馈 1｜Prokaryon 是关键核心，但不能写成"从 opencode 核切换"

- **采纳**：是。
- **如何改**：**H07 改写为「双原核四平面运行时架构」**（`change=rewrite`）。
  - 四平面：①执行面（Prokaryon 技术核）session-affine，调模型/工具、**只发事实，不写裁决/终态/闭合**，租约内执行（lease/fencing）；②真相热面 append-only 单写账本（per-session seq / event_id 去重 / fencing / ack / outbox）；③真相冷面（**Eukaryon 对账/裁决**）异步消费日志做对账/闭合/锚点/GN-004/K2C/审计，可并行可重放、不阻塞执行；④读模型只读可重建、不作权威。
  - 双核 = **能力核 Prokaryon + 治理核 Eukaryon**。
  - **显式标注：四平面是工程推论，不是论文四层。**
  - **守护进程 / Job Object 仅鲁棒性细节，不作亮点主体**（从 H07 正文降级，仅保留 AEP 作为执行面实现）。
- **证据**：
  - `.eureka/specs/eureka-prokaryon/spec.md:134`（§七 架构基线：双原核四平面，L134-149）
  - `.eureka/specs/eureka-prokaryon/spec.md:136`（"四平面是工程推论，不是论文四层"）
  - `modules/模块i_EurekaProkaryon/A0_ARCH_PACKAGE.md:25`（四平面最小切片表 L25-30）
  - `modules/模块i_EurekaProkaryon/contracts/architecture_contract@0.md:10`（四平面一句话定义 L10-15）
  - `modules/模块i_EurekaProkaryon/aep/pool.py:546`（执行面 AEP 并发分片）
  - `modules/模块i_EurekaProkaryon/event/store.py:66` + `event/ddl.sql:8`（热面 fencing / fencing_token NOT NULL）

### 反馈 2｜原 #8「事件账本 + lease/fencing」疑似旧物 → 并入 Prokaryon，不单列

- **采纳**：是。
- **如何改**：**H08 合并进 H07**（`changes_log.merged`，`change=merge`）。事件账本/lease/fencing 作为「真相热面 + 执行面」的实现细节保留在 H07 证据中（`event/store.py:66`、`event/ddl.sql:8`、`aep/pool.py:546`），**不再作为独立亮点**。
- **说明**：它不是旧物，而是四平面中热面/执行面的机制；并入后不再割裂表述。
- **证据**：同反馈 1 的后三条。

### 反馈 3｜原 #28「本地模型运行时」不算亮点 → 移除

- **采纳**：是。
- **如何改**：**S04 移除**（`changes_log.removed`，`change=remove`），降为 **附录 A · 工程细节**（"不让人一拿到就被告知阻断"的小巧思）。不作为亮点参与矩阵/详表。
- **证据（保留在附录，供追溯）**：`current-note.md:4` / `:434` / `:437`（Q3_K_M 本地降级、三后端、eureka-local、降级横幅、CPU 53.14 t/s）。

### 反馈 4｜原 #12「Cherry 1.9.13 定向改造」本末倒置 → 改为「用户交互友好」

- **采纳**：是。
- **如何改**：**H12 改写为「用户交互友好：成熟聊天客户端形态」**（`change=rewrite`）。价值 = 成熟客户端形态、低迁移成本、低操作摩擦；Cherry 仅为**载体**，不是价值本身。
- **证据**：
  - `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md:888`（运行时绑定 ~240 行；流适配零改动）
  - `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md:897`（EC-7 结构化请示复用现成卡片）
  - `README.md:3`（表现层基于 Cherry 1.9.13 定向改造）

### 反馈 5｜原 #5「锚点星轨」不应只说可视化 → 改为「让人类以合理方式感知全局」

- **采纳**：是。
- **如何改**：**H17 改写为「长程状态的全局感知（锚点星轨）」**（`change=rewrite`）。强调可见性/可理解性（"现在走到哪、哪些还悬着、哪些已闭合"），而非"画了张图"；只读投影、不写状态。
- **证据**：
  - `modules/模块13_Homura-s-gun锚点契约/ui/README.md:1`（全局进展锚点星轨图；只读、不写公共契约/锚点状态）
  - `modules/模块13_Homura-s-gun锚点契约/views/constellation.py:1`（Constellation projection：clusters=stars / anchors=gems）
  - `current-note.md:100`（星轨 chatbox 托管修复：HSG 服务链路入口）

### 反馈 6｜崔判官（cui-panguan）应单独列出

- **采纳**：是。
- **如何改**：从原 H17 拆出，**新增 C01「崔判官系统（CUI）：后台机械化治理与受守卫回滚」**（`change=add`），与锚点星轨分离。定位：写入观测→检查点生产→校验→保留→受守卫回滚；F1-v2 稀疏信号 + 固定时点不可减 + fail-closed S0；GUI/TUI 撤销统一走 CUI。
- **证据**：
  - `modules/模块14_崔判官系统/README.md:10`（默认运行 u0_cui_producer --arm F1-v2 --f1-arch b4；fail-closed S0 / 可观测文件）
  - `EVALUATION.md:70`（CUI 围绕写入观测/检查点/校验/保留/受守卫回滚；五固定时点不可减）
  - `current-note.md:597`（F1-v2 默认开、有界 H=3；GUI/TUI 撤销统一走 cui）

### 反馈 7｜追加正交维度：T1–T4 亮点类型 + 4×5 矩阵

- **采纳**：是。
- **如何改**：
  - 每条新增 `type`：**T1 理论级/架构级 / T2 产品性能 / T3 功能/智能 / T4 交互友好/降低摩擦**。
  - `highlights_v2.json` 增加 `type`、`change`、`change_reason`；`changes_log` 记录 merge/remove/rewrite/add。
  - `REPORT_V2.md §一` 产出 **4 类型 × 5 层** 矩阵。
- **类型分布**：T1=13｜T2=4｜T3=8｜T4=5（合计 30）。
- **矩阵要点**：T1 集中在 L1/L4（治理理论 + 方法论）；T2 集中在 L5（性能/恢复）；T3 集中在 L2/L3（核与表现面功能）；T4 分布在 L1/L3/L4（档位、信号、交互、控制面）。

---

## 二、改动证据重核验

- **改写/新增条目（H07/H12/H17/C01）证据**：全部文件存在、行号在范围内（脚本 `ALL_VALID`）。
- **合并条目（H08）**：其证据（`event/store.py:66`、`event/ddl.sql:8`）已迁入 H07 证据列表。
- **删除条目（S04）**：证据保留在附录 A，不参与亮点判定。
- **未发现 `UNSUPPORTED`**：无需要降级或替换的无法支撑证据。

---

## 三、存疑（随 V2 保留）

- **QV1** 四平面是**工程推论**，不是三篇论文已论证的四层；宣发不得写成论文结论。
- **QV2** 真相冷面首轮 A0 为 **N/A**（只定义异步消费界面）；"异步对账/裁决"的完整实现属后续，四平面是架构基线而非全绿事实。
- **QV3** S04 本地模型运行时降为工程细节；若需作能力亮点，须另证目标安装版可用性（F44-E defer）。
- **QV4** 锚点星轨/CUI 均为只读/后台投影；其"人类观感验收"仍未签收（HSG/H-14f）。

---

## 四、自检

- [x] 原 31 → V2 30：合并 1（H08）、删除 1（S04）、改写 3（H07/H12/H17）、新增 1（C01）。
- [x] Prokaryon 条目已体现「双原核四平面」，无「从 opencode 切换」表述；guardian/Job Object 不作主体。
- [x] CUI 独立成条（C01）。
- [x] 每条有 `type`（T1–T4）与 `change`；4×5 矩阵已产出。
- [x] 改动后证据重新核验（`ALL_VALID`）；无捏造。
- [x] `highlights_v2.json` 合法 JSON；无重复标题；每条 ≥1 证据。
