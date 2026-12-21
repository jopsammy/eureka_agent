# B2 残余与人类需知悉项

> 仅登记未决 / 语义冲突 / 需人类知悉项；**不写开放问题**（需裁决的都以「项 + 选项」形式给出）。本文件不是签收。

## R1 [BLOCKED-for-scope] 目录数前提漂移：59 → 62，12 → 15

- 事实：用户 2026-11-19 前提为「59 个直接任务目录、12 个新增」；实测 `62` 个目录、15 个 48 外目录。
- 差异来源（可核）：`f38-rc-turn-axis`、`r16_6-dtotal-ddom-causal`、`r17-dtotal-under-300` 均创建于 inventory（09:36）之后；且本任务期间观测到集合变动（上一遍 61 → 本遍 62），本遍扫描窗口内 `source_set_stable=true`。
- 已按「不静默丢弃」处理：3 行单列 `NEW-unlisted`，无 claim、待人类界定。
- 需裁决（选择题）：
  1. 维持 48 冻结口径 → 这些目录**不入 B2**，等下一批；
  2. 扩为实测全量 → 需人类显式扩 scope，并指定这些目录的 owner 与是否建 claim；
  3. 维持 48 冻结 + 未列名单列观察 → 只登记不映射，等 owner 明确。
- 影响：任何「48/59 全量已对账」表述都不成立；当前只能表述为「48 冻结行 + 62 实测目录，其中 15 个 48 外」。

## R2 [UNDECIDABLE-for-freshness] `h14.task.f37-homura-s-gun` 源哈希漂移

- 事实：已发布 v2 头声明的证据 hash 与当前源字节不一致：
  - `.trae/specs/f37-homura-s-gun/spec.md`：声明 `sha256:ff5d414c…`，当前 `sha256:2be96757…`
  - `.trae/specs/f37-homura-s-gun/tasks.md`：声明 `sha256:727efce6…`，当前 `sha256:6c92256a…`
- 时序：H-14 文档 16:25 发布；两份源文件本日 17:20 / 17:21 修改。
- 性质：这是**控制面任务自身**的锚点被后续编辑 → B1 的该 claim 证据陈旧；不是 B2 写入造成。
- 需裁决：① 由 B1 侧做一次定向证据刷新（推荐，需 owner 确认语义未变）；② 暂记为已知陈旧，随下一批统一刷新；③ 回退源文件（不建议，会丢新内容）。
- 影响：该 claim 不能声称「证据 hash 与源一致」；B2 其余 43 个 claim 证据均与当前源一致。

## R3 [需知悉] 冻结行命名简写

- inventory §2.1 字面写 `f23-rules`；磁盘无此目录，实际为 `f23-rules-reconciliation`。
- 处理：按唯一前缀候选解析为 `f23-rules-reconciliation`，并在独立检查中记录 `inventory_shorthand_aliases_applied`。若人类认为应新增独立 `f23-rules` 行，则 48 口径需重述。

## R4 [需知悉] inventory 计数自洽性

- inventory「27 full / 26 missing / 1 spec-only / 5 empty = 59」与其 §2.1（f35 = `1010`）冲突；实测 `{"0000": 5, "1000": 1, "1011": 26, "1111": 30, "MISSING": 1}`（其中 `MISSING` 为缺失冻结行，不是当前目录）。
- 不影响 48 行名单与 44 claim 映射；仅提示后续引用该 inventory 的计数时以本包实测为准。

## R5 [需知悉] 冻结行源目录缺失（前提已声明）

- `f26-s-cluster-generalization` 不存在。用户前提已明示。该行标 `source_dir_absent` / `frozen_row_source_missing`，**排除、不造 claim、不推断内容**。

## R6 [需知悉] 形态变化：`f35-ux-soundscape` 补 topology

- inventory 记 `1010`；现为 `1111`。B2 按当前实测记录，不追溯旧 mask。若 B1 的 f35 claim 证据包含 `topology.md` 以外假设，需 B1 侧确认（当前该 claim 证据为 `note.md`，不受影响）。

## R7 [需知悉] 无 owner 记录

- 全部 15 个 48 外目录的 owner 在源侧**无记录**；B2 记为 `unrecorded_source_owner`，未做任何推断。人类若要扩 scope，需同时指定 owner 与写面，否则无法安全建立 claim。

## R8 [需知悉] 本包不覆盖项（明确边界）

- 不覆盖 `.trae/documents/**` 的证据刷新（除已被 claim 引用的 `.trae/specs/**` 文件）。
- 不覆盖 B3 legacy-86 / 根 `.anchors`。
- 不覆盖 H-14f / C-HSG-6 / C-HSG-12 的任何人签要素。

## R2 状态更新（2026-11-19）

> 追加段；上文 R1–R8 原样保留不改写。

- **R2 状态：`UNDECIDABLE-for-freshness` → `RESOLVED`**（仅此一条残余）。
- 依据（只读核验，`B2_R2_CHECK.json` / `B2_R2_RESOLVED.md`）：
  - `.trae/specs/f37-homura-s-gun/spec.md`：header 声明 `sha256:2be967571715fe919b407ef8634ad23fc906f9fdec40eceb8dba832a8051b933` == 当前源 `sha256:2be967571715fe919b407ef8634ad23fc906f9fdec40eceb8dba832a8051b933`（B2 观测期旧声明 `sha256:ff5d414ca70bff66652422a47701bae81426f4c8af40a9f71393b65f4a483ac7`）。
  - `.trae/specs/f37-homura-s-gun/tasks.md`：header 声明 `sha256:6c92256a49a95669b69ba3753d7b8d39f8a354e4d98448506a3a0acf86518fa8` == 当前源 `sha256:6c92256a49a95669b69ba3753d7b8d39f8a354e4d98448506a3a0acf86518fa8`（旧声明 `sha256:727efce67e2d3f7f24d1cb63094775830376a0c0652fffeff16a8858813157a2`）。
  - H14 f37 文档 SHA `sha256:37c4df2a8716c5c2fdf5cb7e5d579f64f24958915f4db1b5da1844578b499b55`（B1.1 记录 `sha256:37c4df2a8716c5c2fdf5cb7e5d579f64f24958915f4db1b5da1844578b499b55`；B1 旧值 `sha256:b98573a7c09e76e201fb4c56e0bcfcd1bef7538a4478bfb87ff8081b1648cbec`）；B1.1 root `sha256:6db48b4e3e1c42fceda1559592b8fd216f897d14707de27e054b4ba2524fc793`。
  - f37 源目录树 hash 与 B2 观测一致 → **源字节未变，漂移原在 header 声明侧**，B1.1 刷新后消除。
- **不变量未变**：59 scope / 44 映射 / 12 列名新增 / 3 空目录 / 裁决点名 3 个 out-of-scope；status 30/13/1；relations 3。
- 附注（不属 R2）：核验时 `.trae/specs` 又新增非 B2 目录 `['f41-mdlt-acceleration']`，按同口径登记 out-of-scope、不并入 59；`B2_OUT_OF_SCOPE.json` 的裁决时 3 行原样保留。
- 处理口径：本条按用户 2026-11-19 裁决「已知控制面自身更新、本轮不修 H14」由 B1.1 侧修正，B2 仅**登记 resolved**，不重做、不改 H14 / 源 / current-note / f37 四锚。
- 仍然未决：R1（3 个 out-of-scope 归属/owner）、R3–R8。`B2_SCOPE59 = CONDITIONAL_PASS` 不变；**不主张 B2 迁移闭合**。
