# P1.9 VERDICT — spawned TUI 标记 + 裁决通道关闭（语义修正：不做多标签）

- 判据：**FC8**（多实例 + GUI 一键；本轮语义修正为「非人类拉起标记 + 关闭裁决通道」）
- 三值：**未闭合**（TUI 侧标记 + 裁决通道关闭已落并活测；**GUI 一键拉起 = cherry 侧 [V3] 未授权**）
- 日期：2026-11-26
- 通道 B：TUI 侧 **PASS**（标记/通道关闭实拍）/ cherry 一键 **BLOCKED(token)**

## 1. 人类裁决承接（语义修正）
- 人类明示**从未提出"多标签"**；原意 = 「如果这不是人类拉起的 TUI，应做标记，并关闭其人类裁决通道路径」。
- 有裁决通道的仅两种起源：**GUI 发起** / **命令行发起**；**经命令信号（机器）拉起的一律不是人类拉起**。
- ⇒ spawned 必须**常驻可见标记 + 裁决通道关闭（不注册/不装配，非隐藏）**；**不做多标签**。

## 2. TUI 侧实现（已落，承接 T1 / 起源模型）
- 常驻标记：状态栏 `SPAWNED · 无裁决通道（裁决请到 root 面）` vs `ROOT · 可裁决` / `ROOT · 可裁决 (GUI)`；启动横幅 `[banner] …`。
- 状态导出：后端口 `surface.state.payload` 含 `surface_mode ∈ {root,root_gui,spawned}` + `origin ∈ {terminal,gui,machine}`。
- 裁决通道关闭（spawned）：`layout::decision_keys_registered(mode)==false`（不注册 a/d/r/1/2）、`submit_decision` 拒绝（不装配 reply）、tick 清 pending。
- 起源判定（spec 顺序）：`--surface-parent` 一律 spawned（即使带 human 令牌）；否则 `--surface-origin human:*` → root_gui；否则 stdin 控制台 → root；否则 spawned。

## 3. 证据
- ConPTY：`_LIVE/evidence/t1_spawned.*`（SPAWNED+banner）、`t1_root.*`（ROOT+banner）、`origin_parent_human.*`（parent+human 仍 SPAWNED）。
- 单测：`ui::layout::spawned_has_no_decision_keys_red_first`（RED `F42_P1R_RED` rc=101 / GREEN rc=0，`p1_4/keys_{red,green}.log`）。

## 4. 未闭合 / 阻塞
- **GUI 一键拉起 TUI**：cherry 侧，需 [V3] 逐文件 token；未做、未写 cherry。
- **多标签**：按新语义**不做**（非缺陷）。
- 诚实：不宣称 FC8 闭合；TUI 侧行为已证据，cherry 消费面在 `_CHERRY/INTERFACE.md` 待回填。

## FINAL closure-package block (2026-11-26)
- judgement: FC8
- three_value: CLOSED (preview/spawn alive>=5s; args correct; kill by pid; root_gui no bind by design) [per closure facts]
- key_command: conpty spawn probes (S5/L3/L2b)
- red_first: see _CHERRY/E1E5_red_run.log (cherry-side)
- evidence: p1_9/VERDICT.md ; _LIVE/evidence/S5_spawn_gui.json ; _LIVE/evidence/L3_spawn.json ; _LIVE/evidence/L2b_second_instance.json ; _CHERRY/E1E5_VERDICT.md ; _CHERRY/E1E5_E5_spawn.json
- residual/unproven: none per closure facts
- NOTE: closure = human ruling + G2; NOT a closure declaration. (Supersedes earlier status lines above.)
