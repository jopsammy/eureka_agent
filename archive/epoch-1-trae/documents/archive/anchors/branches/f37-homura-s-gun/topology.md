# f37 · Homura-s-gun System · 结构面（topology.md）

> **状态：设计对齐 v1 + W1/W2/W3/W4 已闭合（CAUTION-PASS）；W5 机器闭环 + T3 接受（警示放行）；W6/H-13 P0 产品 dev 验证通过（archive 86；待人类观感）；F37 未最终闭合。**
> 本文件定义工作图、组级语义层、写面互斥、串并行、委派、资源与协同；不重复 spec 的规范内容。

---

## 〇、三段交接

### (1) 工程过程

1. 从 spec §二不变量与 §五~§十导出工作流。
2. 按写面互斥拆叶；识别组级共享产物（声明契约、schema、口径、迁移分类）。
3. 排串并行：契约 → 校验 → 生成/迁移 → 公证/折叠 → API/UI → 集成。
4. 标资源、时间、协同、失败回退与人类门。

### (2) 交接状态

- 设计对齐；W1/W2/W3/W4 已闭合（CAUTION-PASS）；W5 机器闭环 + T3 接受（警示放行；H-10/H-11/H-12）。
- 下一接续：G-HSG-2 T3；人类签收/活测另定。

### (3) 最终结果

- 工作图 DAG、组级语义层、写面表、波次、委派台账、资源/停止条件。

---

## 一、工作图（DAG）

```text
GL-0 组级语义层（group lead，子代理承载）
  持有：spec/topology/tasks/checklist + 声明契约口径 + 迁移分类口径
  │
  ├─ W0 人类门
  │    GN-004 审四锚 + 人类批准（含 A/B/C 三裁）
  │
  ├─ W1 契约与只读基线（H-00 → H-01；H-04/H-05 并行）
  │    H-00 模块13 拓扑登记 → H-01 声明块 schema/示例
  │    H-04 scope 注册表 + 文档模板
  │    H-05 legacy 86 分类/隔离（只读）
  │
  ├─ W2 校验与提取（H-01 后）
  │    H-02 anchor_validate（8 规则/批量/必终止）
  │    H-06 提取适配器 L0/L1/L2/L3
  │
  ├─ W3 Homura 与公证（H-02 后）
  │    H-03a 规则文本 → H-03b 写面/权限迁移（GN-004+人类）
  │    H-07 notary/core（不含 fold）
  │
  ├─ W4 折叠与信号（H-07 后）
  │    H-08 星座折叠 → H-09 signal_api
  │
  └─ W5 视图与收口（串行）
       H-10 UI 宝石星座 + 四视图
       H-11 通道 A/B + 红先证 + 器械自检
       H-12 legacy 迁移演练 + GN-004 T3 + 人类签收
```

---

## 二、组级语义层（GL-0）

- **必须由子代理承载**（主线程不兼任）：W1–W5 共享“声明契约/schema/口径/迁移分类”组级产物，且共享 `.trae/specs/f37-homura-s-gun/**` 写面。
- GL-0 职责：持有四锚与契约草案；维护组内口径；调度叶；集成残差；向人类/上级返回闸门包。
- GL-0 可在自身委派范围内再拆叶；不得越级宣称闭合；人类裁决点返回闸门包。

---

## 三、写面互斥（每文件一个 owner）

| 写面 | owner | 说明 |
|---|---|---|
| `.trae/specs/f37-homura-s-gun/**` | GL-0 | 四锚；叶只读或提案 |
| `.trae/specs/工程目录拓扑.md`（追加） | H-00（GL-0 批准） | 模块13 登记 |
| `modules/模块13.../validators/**` | H-02 | 夹具与 fixture |
| `modules/模块13.../core/**`（排除 `core/fold*` 与 `core/scopes.yaml`） | H-07 | notary/承诺/状态向量 |
| `modules/模块13.../core/fold*` | H-08 | 星座折叠（唯一 owner） |
| `modules/模块13.../core/scopes.yaml` | H-04 | scope 注册表（唯一 owner） |
| `modules/模块13.../templates/**` | H-04 | 文档级 anchor 块模板（H-00 R-1 集成补登记，2026-10-30 GL-0 裁） |
| `modules/模块13.../extractors/**`、`adapters/**` | H-06 | L0–L3 与类型适配 |
| `modules/模块13.../views/**`、`signal_api/**` | H-09 | API 与投影 |
| `modules/模块13.../ui/**` | H-10 | 宝石星座/四视图 |
| `modules/模块13.../tests/**` | H-11 | 测试资产 |
| `modules/模块2.../agent_config/Homura/Homura_prompt.md` | H-03a | 11 条规则 |
| `modules/模块2.../agent_config/Homura/Homura_config.json` | H-03b | 治理族工具能力审计/恢复（完整权限） |
| `modules/模块3.../agent_config/Geass/Geass_config.json` | H-03b | 同上（Geass） |
| `modules/模块3.../agent_config/Geass/Geass_prompt.md` | H-03b | W3 P1 清障：去能力性禁令，保留 s0601/人类授权与角色边界（2026-10-30 人类授权扩展） |
| `modules/模块3.../test_geass_agent_config.py` | H-03b | W3 P1 清障：旧白名单断言按 A/I13/E3 更新（不削弱安全语义） |
| `modules/模块5.../agent_config/GN-004/**` | H-03b | 同上（GN-004） |
| `modules/模块3_控制面闸门/**`（仅 CH 项获批后） | 待派（CH-HSG-1） | `checkpoint_ref`/`per_*` 写侧收紧 |
| `public/schema/**`（仅 CH 项获批后） | 待派（CH-HSG-2） | anchor/v1 + signal + adapter 正式落位 |
| `.anchors/**`（只读封存；归档写仅人类授权窗口单次写） | H-05（分类/封存脚本）；人类窗口（单次写）；GL-0（批准） | 不删历史；tombstone + reopened |
| `test_reports/f37/hsg/h11/**` | H-11 | 通道 A/B 证据 |
| `test_reports/f37/hsg/h12/**` | H-12 | 收口证据（只追加） |

> 同一文件不得双 owner；需要并行的写面必须拆文件。H-03b 的目标是**恢复治理族完整工具能力**（已裁），不是削权；执行者仍不写锚点，GN-004 审锚点。

---

## 四、串并行与波次

| 波次 | 内容 | 串行门 |
|---|---|---|
| **W0** | GN-004 审四锚 + 人类批准 | 无实现 |
| **W1** | H-00 → H-01；H-04 + H-05（H-05 只读） | schema/scope 口径 |
| **W2** | H-02 + H-06 | 校验/提取基线 |
| **W3** | H-03a → H-03b + H-07 | Homura 规则/权限；notary 基线 |
| **W4** | H-08 → H-09 | fold/信号契约 |
| **W5** | H-10 + H-11 → H-12 | UI/双通道/收口 |

- **硬串行**：schema → validator → Homura 规则 → Homura 权限 → notary → API/UI → 集成。
- **可并行**：legacy 分类（只读）与 H1；UI 数据模型与 core API；四个视图内部。
- **不可并行**：同一文件双写；共享 8770/4096 重启；真实回合与迁移同窗口。

---

## 五、资源与时间纪律

- 单命令 ≤120s；单测 ≤5min；无界循环禁止；不弹可见窗（py `creationflags=0x08000000`，node `windowsHide`）。
- spawn 前 `avail ≥6144MB`（目标 8192）；单进程 RSS >1GB 停手；并发上限按 §4.16。
- 不碰共享 bridge/worker/核；不写 `.anchors`/共享 `b7`；迁移只在人类授权窗口。
- **通道 B/live 仅限 SI 私面或人类授权窗口**；共享面单窗口 + 人类在场；单次 ≤5min；共享面不跑“未授权真实回合”。

---

## 六、委派与续接（rules-7）

- GL-0：`general`，组级语义层；持有组级包；可再拆叶。
- 叶：`general`；只读/单写面；不得越级宣称闭合。
- GN-004：独立审查（W0/W3/W5）；不得由执行者自扮。
- 每个 `task_id` 由拉起方逐字捕获并回填 `tasks.md` + 第二落点。
- 人类裁决点：GL-0 返回闸门包（证据+选项+待决+parent_task_id）→ 上级/人类 → 同一 `task_id` 续接。

---

## 七、协同与冲突

- 共享面（核/桥/8770/4096）：不重启、不写；迁移/回滚需人类窗口 + 协同通告。
- 跨支线：按 §4.15 cross-branch-coordination；落协同锚点、逐级请示、涉争面冻结。
- 文件冲突：写面表优先；冲突时 GL-0 裁决，禁止覆盖他人面。
- 数据冲突：`conflicts_with` 显式；不静默选边。

---

## 八、停止条件（任一命中即停手上报）

1. 单次测试/复跑 >5min（未获豁免）。
2. 无界循环 / 无 deadline 装置 / 可见窗。
3. `avail <6144MB` 或单进程 RSS >1GB。
4. 双写/双活/账本指纹异常。
5. 契约未批先改 `public/` / 规则 / 锚点。
6. live 窗口内产品写面变动 / HMR / 重启。
7. 红先证失败或器械自检不成立 → 该案「当前不可判定」。
8. 校验器自身导致 LLM 死循环/超时 → 停手，修夹具。

---

## 九、失败回退

| 阶段 | 回退点 |
|---|---|
| W1 | 回到 schema 草案前（无产品改动） |
| W2 | 分类/提取只读，可撤销；`.anchors` 不动 |
| W3 | 删 notary 索引重建；不改账本 |
| W4 | 关闭 API/UI 开关；保留 core |
| W5 | 回上一绿；legacy 归档可恢复；共享面不动 |

---

## 十、每轮拓扑复核（§4.17）

- 批次开始/结束、检查点、阻塞解除、资源变化时，显式回答：串并行、嵌套深度、并行宽度、装置通道是否最优？
- 现状/锚点/裁决变化时，评估四锚是否调整；不得以“锚点没写”拒绝调优。
- 资源充足时最大化进度；资源紧张时减宽度/串行化，不删除语义层。
- 中层可自主再拆；越级/人类裁决点返回闸门包。

---

## 十一、修订记录（append-only）

- **v1（2026-10-30）**：Homura-s-gun System 结构面首版。工作图、GL-0、写面、波次、资源、委派、协同、停止、回退。**未实现。**
- **v2（2026-11-01）**：追加 H-14 真实 `.trae` 任务锚点映射拓扑；H-13 风格冻结；legacy 86 文档化写面。**未实现 H-14。**

## 十二、W6 / H-13 UI 产品化写面（2026-10-30 人类授权，add-only）

| 写面 | owner | 说明 |
|---|---|---|
| `modules/模块13.../ui/react/**`、`ui/package.json`、`ui/vite.config.ts`、`ui/tsconfig.json`、`ui/vitest.config.ts` | H-13a | `@eureka/hsg-ui` 库：trigger/overlay/HUD/五视图/真实指针/测试 |
| `cherry.../pages/agents/components/HsgEntry.tsx`、`hsgHost.ts`；`AgentNavbar.tsx`；`AgentContent.tsx`（移除旧入口）；`electron.vite.config.ts`、`tsconfig.web.json`、`vitest.config.ts`（alias/include） | H-13b | cherry 薄挂点 + alias；禁止 import 模块13 src。**（alias/AgentNavbar 写权见下方 2026-11-01 D6=A supersede 注；H-13b 只交片段/只读审计）** |
| `modules/模块13.../ui/live_snapshot.py`、`ui/snapshots/**` | H-13c | 真实 `hsg-ui-snapshot/v1` 生产者（只读 `.anchors`/账本/legacy） |
| `test_reports/f37/hsg/h13/**` | H-13d（各叶写 `h13/a|b|c|d`） | 组件/browser/真实指针/入口/数据/MDLT/红先证 |
| `test_reports/f37/hsg/h13/CONTRACT.md` | GL-0 | 产品化契约（预定义） |

> `.anchors`/public/共享核桥/b7 仍禁写；H-13c 只读 `.anchors`/账本；真实 dev 由主线程最后拉起。
>
> ⚠️ **2026-11-01 D6=A supersede**：`AgentNavbar.tsx`、`electron.vite.config.ts`、`tsconfig.web.json`、`vitest.config.ts` 的**写权归 S5 集成叶（cherry token）单写**；H-13b 自本日起**只提交片段/只读审计**，不再直接合并 alias/宿主。集成叶第一步 = 现状审计 + 哈希留痕 + 共存基线。

---

## 十三、H-14 真实 `.trae` 任务锚点映射拓扑（2026-11-01 登记；H-14a 盘点完成）

### 13.1 工作图

```text
H-14 lead（general，组级语义层）
├── H-14a 盘点（4 叶 × 12 task；只读）.trae/specs/**
├── H-14b 分类与可映射性（2 叶；state/craft/structural/other）
├── H-14c 文档生成（4 叶；按可映射 task 分组，写面互斥）
├── H-14d 独立校验（2 叶 + GN-004 抽样；H-01/H-02/证据/权威）
├── H-14e 真实实践 snapshot + UI（1 builder + 1 verifier）
└── H-14f 人类审阅（真实案例是否符合意图）
```

### 13.2 写面

| 写面 | owner | 说明 |
|---|---|---|
| `test_reports/f37/hsg/h14/a|b|c|d|e|f/**` | 对应叶 | 盘点/分类/文档/校验/UI/人类记录 |
| `test_reports/f37/hsg/h14/documents/**` | H-14c lead | 可映射 task 的锚点文档（先 staging；归档复制另批） |
| `test_reports/f37/hsg/h14/snapshot*.json/js` | H-14e | 真实实践 UI 快照 |
| `.trae/specs/f37-homura-s-gun/**` | GL-0 | 只由 GL-0 回写，不由叶直接改 |

- **只读**：`.trae/specs/**`、`.trae/documents/**`、`.anchors/**`、`public/**`、共享核/桥/b7。
- **禁止**：把 1,619 个 documents 全量逐文件变成 claim；把没有依据的 task 状态写成 closure；把 task 已闭合自动升为 human 权威。
- **数据单位**：48 个 task；不是 1,619 个文档。

### 13.3 串并行与门

- H-14a 4 叶并行 → lead 归并；H-14b 2 叶并行；H-14c 4 叶按写面互斥；H-14d 2 叶 + GN-004；H-14e 1 builder + 1 verifier；H-14f 人类。
- H-14a 未完成不得进 H-14c；H-14d 未过不得做 H-14e；H-14f 未过不得宣称 H-14 闭合。
- 资源门/单次 ≤5min/无可见窗/不写共享面按 AGENTS §4.15/§4.16。

---

## 十四、F37-SYS / F37-UI 拆分与 S5 软门检查点（2026-11-01 人类裁决 D5=A）

> 背景：F37 有两重含义——**系统级锚点系统是否运行正确**（F37-SYS）与 **UI 建设是否完成**（F37-UI）。前者当前不可判定（公共契约未落、真实 48 task 语料未产、真实快照未生成），不能与 UI 完成混同。

### 14.1 拆分

| 子车道 | 范围 | 判据 | 时点 |
|---|---|---|---|
| **F37-SYS** | CH-HSG-2（anchor/v1+signal+adapter → `public/`）+ H-14b/c/d + H-14e 的真实快照（机器部分） | **44 文档（30 closure + 13 evidence + 1 deferred）** / 0 violations / **coverage ≥43/44 且每 family ≥1** / 0 伪 SUPPORTED / 0 伪造 authority / fold==replay；**须含反事实红先证 + 器械自检** | **W3 第一项**（f24-β 与 S5 T3 之前） |
| **F37-UI** | HsgUI 产品化 + H-14e/f 的产品 UI + W6 人类观感 | 五视图可见、真实指针、样张一致、无假完成 | W2 并行批；不压 V6 |

### 14.2 S5 软门检查点

- **CP-F37-SYS（软门）**：在 S5 T3 / f24-β 之前给机判结论。
- 绿：C7/C8 可引用；红/不可判：S5 仍可闭，但 **C7/C8 必须显式登记“anchor 运行正确性当前不可判定”**，并作为分发前残余；**不得以 UI 完成代替系统正确**。
- `CH-HSG-2` 走自身 s0601 队列（Geass+人类），**不进入 S5 关键契约批**；`CH-HSG-1` 为次波。
- `G-3`（f23 三族 prompt 双落点漂移）登记为本车道对账叶，不阻塞 S5 W2。

---

## 十五、H-14 执行拓扑与落裁（2026-11-02，append-only）

### 15.1 实际执行拓扑

```text
GL-S5-W1-F37（组级 lead）
├── H-14c 文档生成：4 叶并行（g1/g2/g3/g4 = 12/12/8/12；写面互斥 = 各自 slug 的 .md）
├── H-14d 独立校验：2 叶并行（d1 机械+依据 / d2 对抗+fold；互不 import、不复用 c/tools）
├── H-14e 真实快照：builder → verifier 串行（数据依赖；verifier 不写 builder 产物）
└── 落裁轮：GL 直做（复算 + 落裁 + 审阅包 + 四锚回填）
```

- 写面：`test_reports/f37/hsg/h14/{c,d,e,f,documents}/**`；未写 `.eureka/**`、`.anchors/**`、`public/**`、产品代码、cherry；未启 dev/live/共享核桥；未 git。
- 落裁轮新增写面：f37 四锚 append-only 四节（本节即其一）。

### 15.2 人类裁决 D4=A（逐字）与拓扑影响

> **「D4=A：R-1/R-2 终态处置视同 closure 并补口径说明；R-3 authority 接受文件级」**

- 拓扑影响：**无**。裁决只改口径，不改数据、不改生成器、不改校验器、不改 CP 机器判据；无需重跑 H-14c 文档（本轮复算确认 44 篇零改动）。
- 未新增 scope、未新增 claim_type、未改 schema（H-01 仍 draft）。

### 15.3 复算与红先证（as-of `2026-11-02T20:13:46+08:00`）

- 44/44、drift 0、H-01 0、H-02 0、coverage 44/44、伪 0、伪造 0、fold A/B true、`verdict=PASS`。
- 红先证 RED-1（正文变异 → `H01-BODYHASH`）/ RED-2（证据哈希变异 → 漂移 1 条）均成立；器械自检 44 读入 / 44 block / 140 哈希重算 / fold 2 次。

### 15.4 残余与监测

- D-1 证据漂移：`.trae/specs/**` 并行写入（f25/f26/f27/f28/f29/f34/f36 在本集合内）→ **分发前复跑** `h14/d/tools/recheck_after_ruling.py --refresh-on-drift`，绑定 as-of。
- D-2：H-01 draft / CH-HSG-2 未落 `public/`。
- D-3：H-14f 人类审阅未发生。

---

## 十六、f37 MDLT 补齐批拓扑（2026-11-04，append-only）

```text
主线程（本叶，直做；未拆子代理）
├── 装置：offset 25 / dev-25（vite 5198 / cdp 9358 / api 23358）
├── H-13d live：CDP 附着 + 原生注入 + 核侧对账 + HSG overlay 断言
├── C-HSG-16：真实注册读取 → 四边界 push（真实输入）
│              ├── 非 OK 卡（真实锚点内容 + temp active 投影）
│              └── 零上下文模型：product task → general 子代理
└── 红先证 / 器械自检 / 精确清理
```

- **写面**：仅 `test_reports/f37/hsg/mdlt_20261103/**` + f37 四锚 append + s5 tasks / s5 registry / current-note；未写 `public/` / cherry / `.anchors` / `modules/`；未 git。
- **共享面**：核 4096(25096) / 桥 8770(14112) attach 只读，未重启；人类 Cherry 23333 未启动。
- **资源**：启动前 avail 12.71GB；运行最低 10.64GB（≥6144MB）；清理后 12.99GB。
- **清理**：按本实例端口 owner + `out-offset-25` 精确 PID 停止（未 /T、未按名）；5198/9358/23358 closed；4096/8770 owner 前后一致。
- **产品缺口**：S5 生产侧无 `push_boundary` / `SignalService` 调用方 → 需 cherry/模块0 接线（不在本叶写面）；这是机器缺口，不是人类活测。

---

## 十七、S5 模块0 四边界接线拓扑（2026-11-04，append-only）

```text
GL-0（本叶，直做）+ 1 只读查证叶（星座 UI）
├── 只读叶：模块13/module0/cherry 星座 UI 查证 → test_reports/f37/hsg/ui_audit/REPORT.md
│             task_id = ses_e5abf50a6ffeR1UxvGaQxA7Fo7
├── 模块0 写面：u0_hsg_signal.py（新）+ u0_http_bridge.py（5 处接线 + 2 只读路由）
├── 测试：test_u0_hsg_signal.py（11 项；含真实桥+mock 核集成）
├── 证据：test_reports/f37/hsg/s5_wiring/**（red-first / instrument / caller scan）
└── 回填：f37 四锚 append + 变更档 + current-note 残余
```

### 17.1 写面与边界

| 写面 | owner | 说明 |
|---|---|---|
| `modules/模块0_核适配层/u0_hsg_signal.py`（新） | GL-0 | 观察器/push/prompt 注入/端点数据面 |
| `modules/模块0_核适配层/u0_http_bridge.py` | GL-0 | 五处接线 + 两个只读路由 + 启动配置 |
| `modules/模块0_核适配层/test_u0_hsg_signal.py`（新） | GL-0 | 单元 + 契约 + 桥集成 + 红先证 |
| `test_reports/f37/hsg/s5_wiring/**` | GL-0 | 证据 |
| `test_reports/f37/hsg/ui_audit/**` | 只读查证叶 | UI 查证（唯一写面 REPORT.md） |
| `.trae/specs/f37-homura-s-gun/**` | GL-0 | 四锚 append |

- **未写**：cherry / `public/` / `.anchors/` / 共享核 4096 / 桥 8770 / `.eureka/**` / git。
- **未启**：dev/live（本批以单元 + 契约 + 真实桥+mock 核集成覆盖；live 需 offset 登记与 MDLT v2 前置门，未在本叶授权窗口）。

### 17.2 拓扑复核

- 只读 UI 查证与模块0 接线**可并行**（写面不交叠）→ 本轮并行。
- 模块0 接线与 f37 四锚回填**串行**（证据先于锚点）→ 本轮串行。
- cherry 写面**不满足**「模块0 无法满足 + §4.2.1 列名」双条件 → 不写，返回闸门包。

### 17.3 停止/回退

- `EUREKA_HSG_SIGNAL=0` 整体关闭观察器；删除 `u0_hsg_signal.py` + 接线行即回退。
- 未触碰数据面，回退无副作用。

---

## 十八、HSG live v2 叶拓扑与结果（2026-11-04，append-only）

- 装置：offset 35 领用后因并行 offset 36 的 api 候选段整段占用检查撞号 → 改 offset 37（vite 5210 / cdp 9370 / api 23370）；共享核 4096 / 桥 8770 / 人类 Cherry 23333 只 attach。
- 拓扑：前置门 → 真实产品回合（H-13d v2）→ 逐边界触发/读回 → 红先证 → 精确清理（串行）。
- 结果：四边界 delta=4；H-13d v2 机器面闭合；红先证 11/11 RED + 11/11 GREEN；清理 PASS（三口 FREE，共享 owner 不变，offset 36 未触）。
- 停止/回退：`EUREKA_HSG_SIGNAL=0`；删 `u0_hsg_signal.py` 与接线行；无数据面副作用。

---

## 十九、2026-11-08 W3-H 窗口与终闭排期（F37-3 / F37-4 / F37-7；append-only）

> **性质**：结构面登记；**不执行**任何窗口、不写 `.anchors`、不跑 live。口径定形见 `spec.md §二十`；逐项证据见 `ledger/w3h_f37f40_brief.md`。

### 19.1 三个窗口的独立集与顺序

| 窗口 | 内容 | owner | 独立集 / 依赖 | 本批状态 |
|---|---|---|---|---|
| **W-seal**（F37-4） | legacy 86 tombstone + 只读 ACL（不删/不移/不覆盖） | Homura（写）+ U1（账本单写）+ 人类（token） | 依赖 C-HSG-6 分类批准；与 W-active 分开或显式排序 | **只提案，未执行** |
| **W-active**（F37-7） | 真实活跃 `anchor/v1` 窗口 + 活性样例可靠性检验 | Homura（写）+ f37（场景/判据） | 依赖窗口 token + 基线快照；与 W-seal 分开/排序 | **只设计，未执行** |
| **W-t3**（F37-3） | 新 T3 覆盖后续证据 + H2 人类签收 | GN-004（审查）+ 人类（H2） | 依赖 W-seal 真实窗口（或证据冻结）+ C-HSG-6 + 后续证据清单 | **排 W7-1，未执行** |

- **并行性**：W-active 与 W-seal 均写 `.anchors`，**不得并行写**；必须由 Homura 以窗口 token 串行，或人类显式排序。
- **装置窗口**：三者均不占 dev/live 窗口；W-active 若含真实产品回合，另按 MDLT v2 前置门领取 offset（本批不做）。
- **资源门**：`avail ≥ 6144MB`；不重启共享核 4096 / 桥 8770。
- **as-of 漂移**：2026-11-08 本叶只读实测 `.anchors` = **99 JSON**（86 legacy + 13 非 legacy），裁决基线 94（+5）；**W-seal 前须重绑 as-of**，但不改变封存对象 = **86 legacy**。

### 19.2 F37-7 活跃集窗口设计（结构面）

```text
前置门（token / 基线快照 / 资源 / 与 W-seal 排序）
  → Homura 写 1–3 个真实语义 anchor/v1
  → anchor_validate + readback + fold==replay
  → 活性样例：≥1 真实信号（pre_closure / pre_high_risk）卡 meaning/action
  → （可选）1 个真实产品回合
  → UI 五视图 + 受保护面 digest
  → 精确清理 / 证据落盘
```

- **红先证**：每判据先证能红（空态→活跃数 0 失败；篡改→validate 失败；差异注入→fold≠replay），两跑制 RED/GREEN。
- **禁止**：空壳锚点、四卡空态冒充、dry-run 冒充、写 `public/`。

### 19.3 F37-3 W7-1 排期（前置逐条）

1. F37-4 W-seal 真实窗口执行（或证据面冻结 + 窗口 token）；
2. C-HSG-6 legacy 86 分类人类复核/批准；
3. T3 覆盖清单：C-HSG-16 live / S5 模块0 接线 / CH-HSG-1/2 / legacy 86 / `.anchors` 94 裁决基线（2026-11-08 实测 99，+5 漂移）− 86 = 8/13 非 legacy；
4. H2 人类签收（人类发生，agent 不代签）。

- **旧 T3 不得复用**；W7-1 产出 = 新 T3（P0/P1/P2）+ H2 记录。
- **停止/回退**：任一前置不满足 → 不进入 W-t3，登记「当前不可判定」，不压 V6。

### 19.4 写面

- 本批只写 `.trae/specs/f37-homura-s-gun/**`；**未写** `.anchors/**` / `public/**` / cherry / 核桥 / `current-note.md`。

---

## 二十、2026-11-19 B1 拓扑与依赖（append-only）

> **本条覆盖旧状态（仅追加）**：§十九 止于 W3-H（F37-3/4/7）排期；2026-11-19 实际批次为 `full_authorization`（`contract_v2` / `geass_landing` / `prompt_v2` / `w1` / `v2_chain`）与 `migration_v2`（`b0` / `b1`）。**无 W7/W8 批次名**——按证据原文记 `b0`/`b1`，不虚构编号。
> 写面：本 scribe 只写 `.trae/specs/f37-homura-s-gun/**`；`public/` 由 Geass 批写；`.anchors/**` 未写；`current-note.md` 未写。

### 20.1 批次与依赖（实际名）

```text
contract_v2 ──Geass──> geass_landing（public 3 件 v2 落盘）
       └──> w1（D2 双读 / prokaryon_tool 默认开）        ← 运行期已加载（post-restart）
prompt_v2（三份同文 6,328B/89 行）                        ← 运行时 v2 已确认（post-restart）
migration_v2/b0（确定性 writer，3 篇 pilot）
       └─ Homura 只读正式化审查（ACCEPT_FOR_PUBLISH 附条件）
             └─> migration_v2/b1（44 篇 v2 header 发布）
                   ├─ b1 发布组（中层）
                   ├─ 独立复核叶（diff=0）
                   ├─ state44 采用 → oracle 提案 → 独立 APPROVE → 显式 pin
                   └─ real_snapshot --selfcheck → F40
v2_chain（A/B/C/D 四叶 + lead 复算 + GN-004 CAUTION-PASS）  ← 证据齐备，待人类裁决
```

### 20.2 角色与并行

- **B1** = 发布组（中层）+ 独立复核叶；**B0** = 单叶 writer + Homura 只读审查；**W1** = 中层 + L1–L7 叶 + 独立验证叶；**v2_chain** = 中层 + A/B/C/D 叶 + GN-004 观察。
- **串行链**：contract v2 落盘 → W1 默认开；B0 → Homura 审 → B1 → 独立复核 → oracle pin → selfcheck。
- **并行面**：`prompt_v2` / `v2_chain` / `w1` / `b0` 在读面互不写同一文件；B1 仅在 B0 审查条件满足后启动。
- 组级契约：B1 冻结 44 篇头字段口径；B0 manifest/baseline 为源指纹基线。

### 20.3 回滚与停止

- **回滚源**：`b1/rollback/20261119_pre_publish/{docs,preimage,MANIFEST.json}`；只恢复 44 篇 + snapshot/oracle/state44 preimage，不触 `public/` / prompt / Cherry / `.eureka/` / `.anchors/`。
- **停止条件**：独立复核非 PASS / selfcheck 红 / body_hash 漂移 / 源 SHA 变化 → **不 pin、不发布**。
- **契约回滚**：`geass_landing/REPORT.md §六`（删两个新增 schema + `change_record` 恢复 1.0.0 + 撤 CHANGELOG 条目；v1 文件未改）。
- **`.anchors` 正式化**：B0 审查仅只读；**未写 `.anchors`**；正式化需 Homura 写权窗口。

### 20.4 未启 / 未闭合

- **B2**（`.trae/specs` 迁移）、**B3**（legacy 迁移）、生产 UI 数据源：**未启动**。
- **W1 生产加载**：**已加载**（post-restart 桥 PID 29264；`/api/hsg/snapshot` 200〔empty but wired〕/`/pending` 200、`anchorD2.prokaryon_tool.enabled=true`、`hsg.leaf_provider=wired`）；**live/model 三方对账未跑**。
- **prompt v2 运行时生效**：**已确认 v2**（Homura 本体报告九节结构）。
- **H-14f 签收**：未发生。

### 20.5 旧状态冲突登记（不删旧文，只登记）

- `w1/INDEPENDENT_VERIFY.md`（11:19–11:45）判「契约 gate 未解除（awaiting_human）」= **落盘前事实**；同日 Geass 落盘（`20261119T035752Z_29084`，60/60）后该结论被覆盖，**当时运行期仍未加载**；post-restart 已加载（见 §20.4）。
- `prompt_v2/LANDING_REPORT.md §9` 的「relations v2 未落 `public/`」同被 Geass 落盘覆盖；落盘后须重启方可作运行期判据（post-restart 已完成重启）。

## 补正（2026-11-19 post-restart）

> 仅修正 §20 中 W1/prompt 运行期陈旧句；B1 发布事实未改。
> 旧→新：W1 运行期「未加载 / `not_loaded`」 → **已加载**（桥 PID 29264；`kernel_backend` = prokaryon / `127.0.0.1:23336` / explicit / strict=true / up；`hsg.snapshot`·`pending` 200、`injection/segment` 503〔无 index〕、`anchorD2.prokaryon_tool.enabled=true`、`hsg.leaf_provider=wired`）；prompt「运行时生效待重启 / 未验证」 → **v2 已确认**（九节）。
> 未改历史段：§十九 之前各批（2026-11-03/04/08）「共享核/桥未重启」原文保留。
> 残余：W1 live/model 三方对账未跑。
