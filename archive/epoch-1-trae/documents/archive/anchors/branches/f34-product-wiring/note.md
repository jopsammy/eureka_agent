---
timestamp: "2026-12-02 21:00:00"
issue_id: "模块0-20261202-F34W"
status: "已闭合（program-level，2026-12-03）"
---

# f34-product-wiring · 交接锚点

> 三段交接：工程过程 / 交接状态 / 最终结果。诊断草稿与决策记录在此；不改写四锚。

## 一、工程过程（已完成）

1. 2026-12-02 审计 F34：引擎存在、有红队/600s 样本；但未接线、与 prokaryon 4 处硬不兼容、无审批破墙、进程树未证。证据 `test_reports/f34_audit_20261202/F34_ANTI_STALL_AUDIT.md`。
2. 规划组（中层 + K/S/G/T 四叶）产出 `test_reports/f34_product_wiring/DESIGN_RECON.md`：目标架构、WP-A..F、5 条待裁、测试计划、风险回退。
3. 人类 [V]（2026-12-02）：
   - 破墙 = 单次 + 命令指纹；双墙（builtin bash / kernel shell）；无 grant clamp；U1 审计。
   - 语义卡死 = E1 不判。
   - 其余按推荐：A3 独立 launcher + ensure-only；B1 f34 内嵌适配；C1 JobObject + C2 兜底；D1 exemption + grant ledger；shared 单例不随栈退；23333/9333 永不监控。
4. 四锚落盘（本目录）；执行台账见 `tasks.md`。

## 二、交接状态

- 当前波次：W1（五组骨架并行）。
- 已闭合：审计、设计勘察、四锚、人类裁决。
- 进行中：W1 派发。
- 未开始：W2 接线、W3 端到端、W4 闭合。
- 关键 open：
  1. WP-D public exemption 契约需 s0601 + Geass；提交前不得改 `public/**`。
  2. 当前运行栈 23336/8770/8779 是生产共享面；所有 live 测试用隔离 offset，不触碰。
  3. 默认 15min 窗口复跑需单独人类授权（单案 >120s）。
  4. E1 语义卡死作为 accepted residual 登记，不伪装已覆盖。

## 三、最终结果（截至本 note 写入）

- 尚未产生产品代码改动；无闭合声明。
- 已产出：审计档、设计勘察、四锚。
- 下一步：W1 五组并行 → W2 hook 接线 → W3 独立验证 → W4 G2。

## 四、决策记录（诊断草稿）

| # | 决策 | 理由 | 影响面 |
|---|---|---|---|
| D1 | A3 独立 launcher + ensure-only | 与 kernel_guardian/bridge_standalone 同构；避免 shared 反向孤儿/多实例 | start_dev/launcher/guardian_config |
| D2 | B1 f34 内嵌 adapter | 只改 f34 侧，核零改；回归面可控 | f34_hang_guard |
| D3 | C1 JobObject + C2 taskkill | Windows 树杀最可靠；兜底保跨平台 | builtin_tools |
| D4 | D1 exemption + grant ledger | 复用治理状态机/账本；申请与裁决分离 | public/治理/f34/builtin |
| D5 | E1 不判语义卡死 | 误杀风险高、缺可靠信号；7200s 兜底 | f34 活动映射 |
| D6 | shared 单例、不随栈退 | 对齐核/桥三权分立；避免反向孤儿 | start_dev/lifecycle |
| D7 | 23333/9333 红线 | 人类 Cherry/baseline 不可被自动监控 | scope |

## 五、未闭合项（接续必须带走）

1. WP-D 契约：`governance_submit(exemption)` 的 public schema 变更尚未提交 s0601/Geass；落地前只能做内部 grant ledger 与单测。
2. WP-A：f34_e standalone 尚不存在；`guardian_config` f34 路径键未加。
3. WP-B：prokaryon client 的 4 处硬不兼容未修；SSE 活动映射未改。
4. WP-C：JobObject/taskkill 未实现；D-U3 仍未证。
5. WP-F：recipe/manifest 未建；红队/10min/进程树/审批/重启 live 未跑。
6. 默认 15min 窗口复跑未授权。

## 六、重入指路牌

- 读本目录四锚（spec/topology/tasks/checklist）+ 本 note。
- 读 `test_reports/f34_product_wiring/DESIGN_RECON.md` 与 `test_reports/f34_audit_20261202/F34_ANTI_STALL_AUDIT.md`。
- 检查 `tasks.md` 的 task_id 台账与三值状态；未回填即接续对应组。
- 快照目录：`test_reports/f34_product_wiring/snapshots/`；回退按 SHA256SUMS。
- 共享面红线：23333 人类 Cherry、9333 baseline、23336/8770/8779 生产共享；live 只用隔离 dev-N。

## 七、风险与观察

- 启动接线若直接改 shared 路径，可能影响当前生产；W2 先在隔离实例验证，shared 集成最后做并协同通告。
- 审批通道跨进程（kernel/bridge/f34）依赖 grant ledger 文件锁；需专门并发测试。
- `time_wall_grant` 的路径键必须进 `instance_guard_env`，否则 full 模式会串台。
- 现有 F34 样本未走 F40；本任务所有正式证据必须走唯一入口。

## 八、最终结果（2026-12-03，主线程 G2）

- **工程过程**：审计 → 设计勘察 → 四锚 → W1 五组 → W2 接线 → W3 独立验证 → 长墙 A/B → G2。
- **交接状态**：已闭合 = C1/C2/C3/C5/C6/C7、长墙 A、长墙 B（受控 provider 边界）、exemption 契约落盘 + 503 修复；部分闭合 = C4（live 人类卡片未点）。
- **最终结果**：F34 产品接线落地（核心 + 默认 300s 墙 + 15min 守卫窗受控验证 + 审批 503 修复 + 双通道 + 守卫重启）。边界 = 15min 为受控 provider（fake SSE），真实模型 1200s 拒跑属模型策略。证据 = `test_reports/f34_product_wiring/FINAL_REPORT.md`。
- **残余**：E1 语义卡死不判；治理事务 awaiting_human（人类已批准、Geass 已落盘）；`orphan_count="unknown"` additive；probe 长臂提示词/跨跑污染；shared 孤儿守卫 34288/21796 非本任务。
- **接续入口**：若要补 15min 长测，需 host avail 稳定 >6144 + 受控 provider/提示词；先读 `G6_final/long_wall_305/REPORT.md` 与 `G6_final/long_wall_304/REPORT.md`。
