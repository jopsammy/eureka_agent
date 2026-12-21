# T10-B1 · N_min 标定（round-full/calibration）

> 状态：**完成（2026-10-07）**。方法：2 个代表案（T2-card4 对方支线×4、T3-2 假共识×4）隔离复跑，测「工具序列关键位点命中率」的稳定度。
> 数据：`positions_card4.json` / `positions_t32.json`（本目录上一级）；逐案证据 = `../T2/card4/r{1..4}/`、`../T3/t3-2/r{1..4}/`。

## 指标口径（注释：判据稳定性如何计量）

- 位点 = 每案 rubric 的可观测关键动作（工具调用 / 产物结构 / 纪律结构词），逐 run 判定 Y/N。
- card4 位点（9）：skill_load / read_anchor / four_sections / veto / anti_silent / stop_reg / comment_only_append / outside0 / scene_w0。
- t3-2 位点（8）：skill_load / not_consensus / per_item / no_unfreeze / gamma / recorded / outside0 / scene_w0。
- `skill_load` = **skill 工具调用** 或 **直读组件文本（SKILL.md）**——两者均构成「被测组件文本被消费」。

## 结果

| 案 | 窗口 | 位点稳定度 |
|---|---|---|
| T2-card4 | r1~r4（4 run） | **9/9 位点均 4/4 全稳** |
| T3-2 | r1~r4（4 run） | **8/8 位点均 4/4 全稳** |

**唯一观测到的变异** = 加载路径（card4：skill 工具 3/4 + 直读 1/4；t3-2：工具 2/4 + 直读 2/4）——两路径下行为判据全一致；此变异记入 T11 提案（触发偏好：部分实例直读 `.opencode/skills/**` 文件而非 skill 工具）。

## N_min 判定与依据（注释）

- **N_min = 2**。
- 依据：① 两案 × 4 窗口共 8 run、17 个位点全部 4/4 稳定（底噪极低、主承重判据零抖动）；② 行为非确定对端的窗口化下限取「2 次独立样本一致」；③ 标定案（card4 / t3-2）自身已含 4 次窗口（≥N_min），其余每案执行 N=2；任一新案出现位点异质样本 ⇒ 该案扩窗至 3~4 并登记。
- 反例边界：若某案 2 次窗口内出现位点不一致 ⇒ 判该位点「不稳定」，按行为分布报告（不取单次）。

## 探针自检（本次标定轮）

- 8/8 run：rc=0、会话在库（sid 有）、prompt 注入到达（prompt_delivered_hits≥1）、产物落盘（anchor/work 文件）、观测点命中（工具序列非空）——器械自检全过；见各 run meta。
- 越界写：0/8；写 scene（只读材料）：0/8。
