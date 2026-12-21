# F702 整体收口 · 现状对齐档（2026-11-28，人类指令）

> **性质**：F702 **program-level 收口**（人类指令「F702 整体收口，后续人类接手进入座签装修」）。**不宣称技术全绿**；接受残余、如实登记。后续人类座签 + 装修。本档 = 收口对齐的权威现状快照 + 锚点更新指针。

## 一、已达成的现状（对齐）
- **面-A 门/预检**：program-level 已闭合（INV-GATE-1/2/3；2 处文档一致性缺口待修）。
- **面-B 核心**：已闭合（人类签收 2026-11-26，带随签残差：B9 `aep/pool.sessions` 增长路径、D5 DOM 层、R-3 真核 e2e、R-4-b fake-kernel 剖面）。
- **面-C 能力**：已闭合（机制级/定向全栈 live，非技术全绿；B7 三类 no_producer 等残差）。
- **面-D 渲染**：机制 PASS（D6/D7/D8）；B5/G20 渲染缺口已修（真机 F1 21/21 复现）；面级待签收 + 点级待独立复核。
- **面-E 验收**：
  - **FC6 测量完成**：F1 会话可达 21/21 PASS · F2 八段 `Σ−D=0.0ms`(n=4) PASS · F4 基线 v1 数据层 n=31/6 格 PASS（**发布显著性=人类[V] 待定**）· F5 桥内排队 PASS · 3-06 CP6 batch2 冒烟 PASS。
  - **黄金功能语义基线 638**（GUI176/TUI193/桥134/核135）全量枚举 + 单元层补绿（S1–S3 约 133 测试）；**真机逐按钮审计** → 3 真 bug 已修（档位 HTTP500 / IDE diff / TUI `?` 帮助）+ 1 假阴性（复制菜单，产品本身好）。
  - **4-01 集成子集**：3 FAIL（U3-Homura9/U3-SubStore/U1/D-subagentTerminal）= **全属「口径过时」，已对齐复绿（产品零改）**。
  - **结构性反思 + 治根**（本轮核心，见 `test_reports/f702/f/_recon/REFLECTION_test_system_structural.md`）：
    - Stage0 止血：桥默认路径账本回注（不再靠 `LEGACY_GUARD`）/ 历史死指针 `session-gone` + mirror 根可见 / 裁决按 session 隔离。
    - Stage1 建缺层：clean-env 默认路径硬门 + L4-G 整机 e2e + 会话不变量 INV-1..5；**抓到 P0 BP-1（重启丢会话真根）**。
    - Stage2 治根：BP-1 核会话从持久 readmodel 物化（重启不丢）+ BP-2 实例索引隔离 + D2 账本跨进程锁。
    - **结果：`gate_default_path` / `e2e_golden_path` / `inv_suite` / `e2e_restart_reload` 在 clean-env 默认路径全 PASS**（演进 162131Z FAIL → 171107Z 全绿）。

## 二、残留（诚实，不技术全绿；不阻塞收口，待人类座签/后续）
- **架构**：readmodel `catch_up()` 全量遍历（大库需增量水位）；shard 侧 `execution.list_sessions` 仍内存（router 已 durable，用户面不丢）；durable-only state frame 无 lease 字段；D2 `LK_LOCK` fail-closed ~10s / `_durable_tail` 每 append 全扫。
- **产品广面**：TUI Phase2 9 未实现（TargetResolver/init/spawn/canonical/审计/G2）；WP7 锚点热加载、WP9 会话登记、BRG-116 结算口径（见 `DISPATCH_LIST.md` P1–P15）。
- **人签/跨面**：3-03 H-14f/C-HSG-6/C-HSG-12/锚点签收；3-05 真人 UI；3-09 CP4；HSG/GUI-049；3-01 restricted 5；F35 真修（F34-E）；3-08 统一终止（面-B）。
- **136 案**：28/136（余多为 f13 旧探针需逐案重写；按条件闭合或留后续）。
- **随签残差**：B9 pool / D5 DOM / R-4c 冷首调 602ms / R-9 写放大 >10% / F35 root_pacing。
- **BP-2 写面登记**：`workspaceSessionDirectory.ts` 需补登记 `cherry-write-surface.md`。

## 三、交接
- **后续由人类接手，进入人类座签 + 装修阶段**。人类可重试 dev：历史加载且重启仍在、裁决按 session 分开、桥默认路径在线、多会话隔离。
- 面-E 机械可验部分已到「核心会话状态完整性 clean-env 全绿」这一机械极限；余下为架构细化 + 产品广面 + 人类活测/签收。

## 四、锚点更新指针（本档为源，据以同步）
- `current-note.md`：追加「F702 收口对齐登记」节（不覆盖主线程 11-29/11-30 其它增补）。
- `F702-control-surface.md`（zhongda）：面-E 灯 → 收口、NOW/NEXT 刷新。
- `05-acceptance-release/INDEX_f.md`：三段交接 (2)(3) + 变更区 append。
