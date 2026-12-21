# GL-LIFE 组级契约（生命周期与鲁棒性架构组）

- 日期：2026-11-13
- 角色：GL-LIFE（生命周期与鲁棒性架构组中层 lead）
- 性质：**只做设计**；不写产品代码、不改 `public/**`、不触碰 `.eureka/**` / `.anchors/**` / `modules/**`（CUI 只读 import）、不启动 Homura's Gun 落地
- 上游：`.trae/specs/f37-anchor-discovery/{spec.md,decision.md,gap-plan.md,experiments.md}`；`test_reports/f37/drift/anchor-discovery/gap/GAP_REPORT.md`
- 下游：`lifecycle-plan.md`（GL-LIFE 整合）、`lifecycle/evidence/**`（故障注入）、`report_lifecycle/index.html`（人类报告）、`lifecycle/verify/**`（独立核验）

---

## 0. 组级交付物与消费者

| 交付物 | 路径 | 消费者 | 验收 |
|---|---|---|---|
| 完整方案 | `.trae/specs/f37-anchor-discovery/lifecycle-plan.md` | 人类裁决、后续执行批（不属本批） | 10 类场景逐条含状态/触发/机制/用户可见/恢复/验收/回退；开放问题选择题化 |
| 故障注入/红先证 | `test_reports/f37/drift/anchor-discovery/lifecycle/evidence/**` | 独立核验叶、人类 | 每灾难/降级场景 ≥1 条红先证 + 恢复证据 + 器械自检；不可测标 `BLOCKED/UNDECIDABLE` |
| HTML 报告 | `test_reports/f37/drift/anchor-discovery/report_lifecycle/index.html` | 人类 | 中文、离线自包含、状态机总览图 + 状态表 + 场景表 + 图表（matplotlib 中文） |
| 独立核验 | `lifecycle/verify/**` + 报告内结论 | GL-LIFE、人类 | 只读核验状态机/故障注入/红归因/关键断言；结论独立给出 |

---

## 1. 冻结基线（所有叶必须引用，不得自行改口径）

### 1.1 已认可算法方案

- **CUI DJCT** = D1/D3（发现源 + 陈旧检测）+ 持久基座（journal/CAS/tree/checkpoint/rollback/四值/基线分片）。
- **HTM1** = D2（≤4KB 头部探针 + claim 抽取）+ anchor 元数据索引 + 注入段格式化。
- **桥** = 单一 `ChangeRecord` schema + `(path, content_oid)` 连接键 + 水位对账。
- 角色边界：CUI 拥有内容/版本/回滚；HTM1 拥有 anchor 元数据/查询/注入；桥做映射，不做语义裁决。

### 1.2 CUI 现状事实（file:line 可查）

| 事实 | 证据 |
|---|---|
| 13 端口：Storage/Cas/Tree/Fs/Host/EventSource/Governance/Settings/Clock/Telemetry 等 | `modules/模块14_崔判官系统/cui/ports.py` |
| journal 为分帧 + crc32c + 链式 hash；`scan_frames`/`JournalRecovery`/`truncate` | `cui/core/journal.py` |
| checkpoint 发布 `{root, seq, manifest_oid, coverage}`，DAG 节点/heads | `cui/core/checkpoint.py` |
| runtime：写锁、watermark、ingest、checkpoint、reverse delta、recovery、rollback、verify、degrade | `cui/core/runtime.py` |
| tree：sharded HAMT + Merkle、apply/get/diff/verify、gc_mark_sweep、proof | `cui/root/tree.py` |
| 单写者文件锁 `WriteLock`（lease/renew/preempt/read_only） | `cui/lock.py` |
| sqlite 适配器当前 `journal_mode=WAL` + `synchronous=FULL` | `cui/adapters/sqlite/storage.py:106-107` |
| 常量：`SHARD_COUNT_FIXED=256`、`SHARD_MAX_ENTRIES=65536`、`MAX_PATH_BYTES=4096`、`MAX_SEGMENT_BYTES=255` | `cui/constants.py` |
| 四值现状：FRESH/STALE(rebaseline_required)/DEGRADED/UNKNOWN | `f37-anchor-discovery/spec.md §5.4`、`gap-plan.md §1.4` |
| 发现现状：逐 scope `os.walk` + 只收 `.md` + cap=64 + 逐文件解析 | `modules/模块0_核适配层/u0_hsg_signal.py:389-432` |
| 治理通道：`governance_submit`（anchor→Homura，contract→Geass，GN-004，advisory）；Homura 提示词明确「不得经 task 直拉」 | `u0_http_bridge.py:4146-4176`、`Homura_prompt.md` |

### 1.3 已冻结的规模/一致性口径（承 gap-plan/decision）

- 规模：**1e6 硬目标、1e7 best-effort、1e8 本机真实文件全量基线不可达**。
- 变更源：RDCW watcher 为主 + 周期 O(N) 对账 + 四值；USN 可选（当前 `BLOCKED(WinError 5)`）；watcher-only 永不 FRESH。
- 持久化：WAL + `synchronous=NORMAL` + 批提交（500/事务）+ 缓存 seq/offset；reverse 分段 256KB + 段清单原子发布 + 流式 undo。
- 冷启动：分片 + per-shard manifest + 后台 + 断点续跑 + reader `not_ready`。
- 多写者：单写者 + `BEGIN IMMEDIATE`/busy_timeout（或乐观版本号）；争用显式 busy。
- 词表：`ChangeRecord` 单一 schema（op 枚举含 rename），CUI/HTM1 共用。

### 1.4 设计分层纪律

1. **区分「现状事实」与「设计建议」**：引用代码必须给 file:line；建议必须标 `[设计建议]`。
2. **不得静默把陈旧/降级当 FRESH**：任何降级必须显式状态 + 用户可见文案 + 恢复路径。
3. **不得把超时当空/False**：四值/六值语义必须区分「确认空」与「当前不可判定」。
4. **热路径禁止 O(N)**：全量扫描只允许出现在基线/重建/对账窗口。
5. **Homura 降级 ≠ 直写**：降级时发现仍工作，正式化入队；**任何路径都不得由发现层直接写 `.anchors/**`**。

---

## 2. 拓扑与工作包（本批）

```
GL-LIFE（中层 lead：冻结基线 / 整合 / 验收 / 残差）
├─ P1 并行设计叶（各自草案，互不覆盖）
│  ├─ L1 lifecycle-core：状态机 + 初始化/冷启动 + 增量扳机点
│  ├─ L2 disaster-degrade：灾难恢复/重建 + 降级 Homura
│  ├─ L3 human-purify：人工/迁移锚点 + 净化协调 + 生命周期边界
│  └─ L4 reconcile-multi：对账/防爆/预算 + 集群/多写者 + 可观测性
├─ P1 并行证据叶
│  └─ L5 evidence：故障注入 + 红先证（popper-sword-coding；CUI 只读 import）
├─ GL-LIFE：整合 lifecycle-plan.md
├─ P2 L6 report：中文 HTML + matplotlib 图表
└─ P2 L7 verify：只读独立核验
```

### 写面隔离（硬）

| 叶 | 允许写 |
|---|---|
| L1 | `lifecycle/drafts/L1_lifecycle-core.md` |
| L2 | `lifecycle/drafts/L2_disaster-degrade.md` |
| L3 | `lifecycle/drafts/L3_human-purify.md` |
| L4 | `lifecycle/drafts/L4_reconcile-multi.md` |
| L5 | `lifecycle/evidence/**`、`lifecycle/drafts/L5_evidence-summary.md` |
| L6 | `report_lifecycle/**` |
| L7 | `lifecycle/verify/**` |
| GL-LIFE | `lifecycle/**`（整合/契约）、`.trae/specs/f37-anchor-discovery/lifecycle-plan.md` |

**禁写**：`public/**`、`.eureka/**`、`.anchors/**`、`modules/**`、cherry、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、`f37-drift-repair/**`、`f37-homura-s-gun/**`。

---

## 3. 统一草案格式（L1–L4）

每个场景逐条给：**状态 / 触发 / 机制 / 用户可见行为 / 恢复 / 验收 / 回退**。另加：

- `现状事实`（file:line）与 `[设计建议]` 分离；
- 失败与不可判定显式标 `BLOCKED(reason)` / `UNDECIDABLE(reason)`；
- 每条断言若无法机测，必须写清「为什么不可测 + 需要什么前置」。

---

## 4. 组级验收（GL-LIFE 收口前逐项）

- [ ] 10 类生命周期场景全覆盖，无缺项；
- [ ] 状态机无未定义迁移；扩展状态（INITIALIZING/REBUILDING/QUARANTINED）有进入/退出条件；
- [ ] 灾难路径均以「检测→隔离/重建→四值」闭环，且明确禁止静默 FRESH；
- [ ] 降级 Homura 不产生任何 `.anchors` 直写路径；
- [ ] 人工/迁移/净化场景均有 provenance/generation/supersedes/隔离区口径；
- [ ] 对账有预算（文件/字节/时间）、限速、可中断、断点；
- [ ] 多写者有显式 busy/lock 与幂等；
- [ ] 每条关键断言有证据或显式 `BLOCKED/UNDECIDABLE`；
- [ ] 开放问题均为选择题 + 推荐项；
- [ ] 独立核验叶结论已写入报告。

---

## 5. 风险与回退

| 风险 | 缓解 | 回退 |
|---|---|---|
| 叶越界写产品面 | 写面隔离 + 收口自证 | 丢弃越界产物，按契约重派 |
| 证据叶 import 触发副作用 | 只读 import + 临时 data_dir + 不碰共享核/桥 | 改为纯合成对象（journal/checkpoint/tree 单元级） |
| 设计过度膨胀 | 每场景固定七字段 + 选择题化开放问题 | 收敛为场景表 + 附录 |
| 报告图表字体缺失 | matplotlib 中文字体探测 + 失败降级为表 | 表替代图并注明 |
| 红先证恒真/器械假绿 | 两跑制 + 器械自检（命中数>0/动作发生） | 标 `UNDECIDABLE`，不报绿 |

---

## 6. task_id 台账（GL-LIFE 逐字回填）

| 叶 | subagent_type | task_id | 状态 |
|---|---|---|---|
| L1 | general | `ses_e2d3cfff0ffej5d5rk2w1CgNVm` | 已完成（草案） |
| L2 | general | `ses_e2d3cd139ffecpCANwOCMjPBPk` | 已完成（草案） |
| L3 | general | `ses_e2d3ca07effe0jCWpb2M2gEdx6` | 已完成（草案） |
| L4 | general | `ses_e2d3c72a0ffeMKEDU5oloW8MXS` | 已完成（草案） |
| L5 | general | `ses_e2d3c3b11ffe4cEh05PZaO7cS0` | 已完成（8 案证据） |
| L6 | general | `ses_e2d1f357affe37RtIYqmewB4ma` | 已完成（报告） |
| L7 | general | `ses_e2d1ef127ffeebC25cwGmSJJ36` | 已完成（独立核验） |
