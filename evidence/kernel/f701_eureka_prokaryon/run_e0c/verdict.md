# E0c-VERDICT（独立裁判 · 机械 M1–M4 · post-manifest 处理臂）

- **round**: E0c｜**owner**: E0C-VERDICT（非实现者 / 非 ANALYSIS / 非 METER）
- **manifest**: `run_e0c/threshold_manifest.json`（v2，`derived_from` = 仅 baseline）
- **inputs_judged**: M1 / M2 / M3 / M4｜**model_policy**: `deepseek-flash`
- **result**: **met**｜**primary_ok**: **true**

## 一、四指标

| 指标 | 原值 | 门限 | pass |
|---|---|---|---|
| **M1** | 31.5 / 409.0 ms = **0.0770171** | ≤0.9（≤368.1ms） | ✅ |
| **M2** | cps **22.4**（22.4/22.4）/ base **0.5**（0.6/0.4）= **44.8**；queue_max **20** | ≥1.2 且 cps ≥0.6 且 queue ≤40 | ✅ |
| **M3** | **2.6953 / 0.5480 / 0.0566** | 8.811 / 1.2777 / 1.1002 | ✅ |
| **M4** | affected **1.0 ≤ 1.0**；fc **true**；rb **true**（24ms/30000ms） | 同左 | ✅ |

`result = met`（M1–M4 的纯函数）。
**注意**：prereg `go_no_go` 还要求 SEM pass ∧ AEP pass；两者为 `partial` / `undecidable` ⇒ 整体 **NO-GO** 不变。

## 二、时序门（四项时间 + 余量）

| 时点 | 值 |
|---|---|
| baseline.end | `2026-11-10T16:09:23.103Z` (1794326963103) |
| manifest.mtime | `2026-11-10T16:22:59.095Z` (1794327779095) |
| post_fixed.start | `2026-11-10T16:22:59.404Z` (1794327779404) |
| post_adaptive.start | `2026-11-10T16:23:41.150Z` (1794327821150) |

- `baseline.end < manifest` → ✅
- `manifest < post_fixed.start` → ✅（余量 **309 ms**）
- `manifest < post_adaptive.start` → ✅（余量 **42.055 s**）
- **primary_ok = true**；certification：`timing_gate_ok=true / certifiable_as_preregistered=true`。

**分辨率限制（如实登记）**：`time_wall.json` 为**秒级**，manifest(16:22:59.095) 与 post_fixed_r1(16:22:59) 同秒并列，故固定臂的严格先后由 `case_meta.json` 的 **ms** 值确立；adaptive 臂在两个粒度上均无歧义。309 ms 余量偏薄，若审计只接受秒级证据，则仅 adaptive 臂可证 post-manifest。

## 三、model_policy 证据（上轮结论已撤回）

- **baseline log**：`real_base_r1/.../opencode/log/opencode.log`
  - `providerID=deepseek modelID=deepseek-flash`：**20** 行
  - `llm.provider=deepseek llm.model=deepseek-flash`：**20** 行
  - 全文件 `modelID` / `providerID` 仅出现 `deepseek-flash` / `deepseek`（无他模型）
- **A0 `message.assistant` 行**（`real_fixed_r1/events_dump.json`）：
  - assistant 行 **120**，含 `"model":"deepseek-flash"` **120**（120/120）
  - `post_real_fixed_r1` **123/123**；`post_real_fixed_r2` 120/120；`post_real_adaptive_r1` 121/121
  - 原文字典：`{"created_at_ms":…,"model":"deepseek-flash","role":"assistant","text":"OK",…}`
- **grep 口径**：原始字节里该字段被 JSON 转义（`\"model\":\"deepseek-flash\"`），对**未转义**字面量搜索原始文件得 **0**，对**转义形式**与 `data_head` 解码后均得 **120**。
  ⇒ 上轮「不可复现（0 命中）」为**假阴性**：既搜了转义字节，又查了 `real_base_r1`/`run_e0b m1m3/a0`/`m4_base` 这些**不含 assistant 行**的 dump（baseline 走 `.1` 封装事件类型）。本轮已复测并撤回该结论。

## 四、独立门（不并入 result）

- **semantic_gate = partial**：`text_equal` / `text_normalized_equal` / `tool_sequence_equal` / `seq_gapless_equal` 全 true；`terminal_equal`、`event_types_equal` 为 false，**方向有利 A0**（基线无持久终止；处理臂新增 durable `completed`，事件词表显式化）。
- **aep_gate = undecidable**：`undecidable_keys = [AEP-3, aep_oom, aep_scale_events, aep_split_brain]`；`AEP-1/2/4/5 + aep_migration` pass；适用 selfcheck 全 OK ⇒ 覆盖缺口而非器械失败（AEP 未在 post-manifest 重跑，仅作独立门登记）。

## 五、口径 / 登记

- **superseded（pre-manifest，不作判定输入）**：`real_fixed_r1`(23.0 cps)、`real_fixed_r2`(22.0)、`real_adaptive_r1`(21.4)、`m4_fixed`(recovery 22ms) —— 均标 `superseded_by_post_manifest`，sha256 冻结于 `superseded_evidence_sha256` 证其未被改写。
- **M3 基线**：E0b `M3.baseline.json` = `UNDECIDABLE`（`rss_readable_for_all_tree_pids`），仅作 baseline_mem 出处；M3 判定为对**绝对阈值**比较，结果不受影响。
- **M4 fixture_limited**：affected 各臂自归一（2/2 与 2/4 均 1.0），`≤base` 由等号满足；fc（409 `EUREKA_SHARD_DOWN`）与 rb（24ms，存活 shard-2 推两会话至 durable `completed`）为实测。
- **N 规模**：N=20 实测；N=50（E0b N≥50 完成 0）/ N=100（预计超墙，v47 禁静默降 N）未跑。**声明样本不足**：`samples_n=20 < samples_n_min=40`。
- **manifest 装饰性瑕疵**：`manifest_id` 仍为 `@1`（note 称 v2）；flat 镜像未随 v2 重生成（mtime 16:13:27.837Z）但数值完全一致 —— 均不影响阈值。

## 六、自检 / 取证

`verdict_selfcheck.py`：Decimal 独立重算四项 + 逐字段 + post 输入 sha256 + 时序门四项 + superseded 排除性 + 模型证据命中数 + 旧 verdict sha256。

- **旧 verdict 未动**：`run_0/verdict.json` `d75b7917…13d41c`（not_met）；`run_e0b/verdict.json` `19293563…6fd642`（met）。
- `evidence_unchanged=true`（post 输入 20 项 sha256 全匹配）。

## 七、与上轮差异 / 未决

1. 时序门 **FAIL → HOLD**（primary_ok false → true）：manifest 改为仅 baseline 派生，处理臂 post-manifest 重跑。
2. M2 判定值 22.5 → **22.4**（ratio 45 → 44.8），queue 仍 20；M4 recovery 22 → 24ms；**result 不变（met）**。
3. **model 证据结论撤回**：0 命中是假阴性；实测 120/120 与 123/123。
4. 未决：固定臂 309ms 薄余量 + 秒级 time_wall 并列；SEM partial 的等价定义；AEP 4 键 undecidable 且未 post 重跑；N=50/100 未测；M1/M3 为 E0b 复用；样本 20 < 40。
