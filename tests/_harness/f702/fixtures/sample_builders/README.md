# sample_builders（构造器说明骨架 · authoring only）

> **只建骨架与说明**：本文件**不生成本波样本数据**、不含密钥、不触网、不写产品路径。
> 实际样本在 run 期由执行者按下列说明生成，并经唯一入口适配器执行。

## F1（21 样本发送→首字/完成可见，S2 H1/H2）

- 样本数：**n=21**；每样本一次提示词注入。
- 逐样本采集：发送时刻、首字可见时刻、完成可见时刻。
- 逐环机判：`prompt → agent → tool/terminal → 首字可见 → 完成可见`。
- 骨架字段（run 期填充，此处仅声明）：`{sample_id, prompt_ref, t_send, t_first_char, t_done}`。

## F4（Baseline v1，n=31；BC1–BC4 + BC5 长任务 / BC6 嵌套，V10）

- 样本数：**n=31**；**预注册必须先于基线采样**（防 F701 E1「预注册晚于采集=invalid」）。
- 六格：
  - `BC1..BC4`（4 核心格）；
  - `BC5` 长任务；
  - `BC6` 嵌套；
  - 消歧同名异义（BC5 长任务 ≠ BC 核心格）。
- 显著性口径：先做基线，再优化到**相对基线具统计学显著性**作为 V1 发布标准（非 p95×1.10 硬门）。
- 骨架字段（run 期填充，此处仅声明）：`{sample_id, bc, prereg_ref, metrics, verdict}`。

## 纪律

- 提示词注入范式；不得 UI 点选代替行为链。
- 不含密钥；不触网；不写产品路径。
- >120s 单案 / >300s 整轮 / >5min 单轮按 README §2.3 超墙口径。

---

## 补全（2026-11-25 · F1 叶 · 构造器契约细化，仍不生成本波样本数据）

### F1 构造器（n=21）

- **入口**：`prompt_sets/F1.prompts.jsonl` 的 `F1-S1` / `F1-S2` 模板按样本序号展开，`needle` 唯一（`F702FIX-F1-<nn>`），逐样本注入。
- **产物（run 期）**：`<evidence_root>/<UTCstamp>_<pid>__F1/samples.jsonl`，每行
  `{sample_id, prompt_ref, needle, t_send, t_first_char, t_done}`；`sample_id = F1-01..F1-21`，`prompt_ref ∈ {F1-S1, F1-S2}`。
- **采样纪律**：串行（DEV-SI）；每样本等到 `terminal` 可见或达单案时间墙上界即登记；**超时记 `UNDECIDABLE`，禁止补样造绿**；`t_first_char` 未观测到不得写 0/空值冒充。
- **自检**：`samples.jsonl` 行数 == 21 且 `sample_id` 无重复；`needle` 在核侧可检索。
- **禁止**：预先生成"看起来像"的时间戳；不触网、不含密钥、不写产品路径。

### F4 构造器（n=31，BC1–BC6）

- **预注册先于采样（硬）**：先写 `prereg.json`（`{n: 31, bc_distribution, metric_defs, frozen_at}`），再开始采样；**`prereg.json` 缺失或晚于首个样本 → 本轮 invalid**（对齐 F701 E1 教训）。
- **格定义（冻结）**：`BC1–BC4` = 4 核心格；`BC5` = 长任务（单轮长时执行，不等同核心格）；`BC6` = 嵌套（多层委派）。同名异义须在 `bc_distribution` 显式消歧。
- **产物（run 期）**：`<evidence_root>/<UTCstamp>_<pid>__F4/samples.jsonl`，每行
  `{sample_id, bc, prereg_ref, metrics, verdict}`；`bc ∈ {BC1..BC6}`，`prereg_ref` 指向本轮 `prereg.json` 的 hash/路径。
- **显著性口径**：以**先基线后优化、相对基线具统计学显著性**为 V1 发布标准（非 p95×1.10 硬门）；verdict 仅取四值 `PASS/FAIL/BLOCKED/UNDECIDABLE`。
- **自检**：`samples.jsonl` 行数 == 31；`bc` 覆盖 BC1–BC6；`prereg_ref` 全非空；`verdict` 无第五值。
- **禁止**：事后改 `bc_distribution` 迁就已采数据；不触网、不含密钥、不写产品路径。
