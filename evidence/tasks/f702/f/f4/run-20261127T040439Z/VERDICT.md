# 面-E · F4 Baseline v1 — VERDICT

> run-scoped: `test_reports/f702/f/f4/run-20261127T040439Z/`
> 判据：n=31、BC1–BC6、prereg 先于基线、污染检查；发布判据=相对基线显著性达标（本点只记录、不判绿）
> **四值：`BLOCKED`**（前置未满足：prereg 未冻结 / metric_defs 未定义；未进入采样路径）

## 一、为什么不进入采样（取证）

面-B/面-E 的**前置硬门** = prereg 先于基线采样，且 prereg 必含 `{n, bc_distribution, metric_defs}`。本断面核查如下锚点：

1. **V6 仅给定性场景，无 metric_defs**：`.eureka/specs/F702.../spec.md:66` = 4 核心格「B1 建会话 / B3 首文本 / B7 经桥 / B9 停止」+「长任务 5 轮」+「嵌套链」——只有**场景名**，没有任何一格「测什么指标」的定义。
2. **构造器仍为骨架**：`test_reports/_harness/f702/fixtures/sample_builders/README.md` 明示「只建骨架与说明，不生成本波样本数据」；骨架字段 `{sample_id, bc, prereg_ref, metrics, verdict}` 中 `metrics` 仅占位。
3. **manifest 为 SKELETON**：`references/manifests/f702_f4.md` 头部标注「SKELETON · authoring-only；登记 ≠ 正式证据成立」。
4. **唯一 prereg 为草案未冻结**：`test_reports/f702/f/_recon/prereg_draft.md`（状态徽标全篇「草案 · 未冻结 · 不采样」；§六-3/§六-4 明确 n_sweep / 显著性方法留待冻结 + 人类 [V]）。

⇒ `metric_defs` / `bc_distribution` 是**设计口径决策**，须由面-E leader + 人类 [V]/独立复核冻结；本测量叶**不得单方发明判据**（否则触「改判据凑绿」红线）。故本轮**不采样**，如实 `BLOCKED`。

## 二、四值归并

- 前置（prereg 冻结）**不满足** ⇒ 未进入被测路径 ⇒ **`BLOCKED`**（非 UNDECIDABLE、非 FAIL、非 PASS）。
- 不写 partial 伪数据：metric_defs 未定义时任何 n=31 采样不可解释，硬凑＝无效证据。

## 三、解锁路径（供后续轮）

1. leader/human 冻结 F4 prereg：`{n:31, bc_distribution（BC1–BC6 分布）, metric_defs（每格指标与统计口径）, frozen_at}`（对齐 sample_builders §F4 构造器）。
2. 拆多轮多案（每案 ≤120s / 整轮 ≤300s；BC5 长任务/BC6 嵌套单列）采样 n=31，落 `samples.jsonl`（`{sample_id, bc, prereg_ref, metrics, verdict}`）。
3. 污染检查 + 四值归并；发布显著性留后续轮/人类。

现成可冻结草案：`test_reports/f702/f/_recon/prereg_draft.md §三`（DRAFT，待 leader 定稿）。

## 四、三段交接

- **(1) 工程过程**：冻结前核查 spec V6 / sample_builders / f702_f4 manifest / prereg_draft 四源 → 确认 metric_defs 与 bc_distribution 未冻结 → 归 BLOCKED。
- **(2) 交接状态**：F4 = BLOCKED（prereg 未冻结）；未采样、未生成 samples.jsonl。
- **(3) 最终结果**：`prereg_status.json` 在案；解锁 = leader 冻结 metric_defs/bc_distribution 后重跑。
