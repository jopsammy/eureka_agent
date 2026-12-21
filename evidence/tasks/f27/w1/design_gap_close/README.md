# f27 Design 补齐批 · 证据索引（2026-11-02）

> 批次：S5 W1-INFRA · f27「Design 补齐批」叶（全离线）。
> 授权：人类 2026-11-02 D3 = R-1=① + R-2=①。
> **结论（2026-11-02 复审修正批后）**：① 判别式改写 **清**；② 帧级判据 **部分清（离线）**（设计与 5 项判据已实装并红先证；运行态未执行）；③ SUP 定态 **未清（≥2 子项：SUP-R9-01 呼吸未验证 + SUP-R9-05 淡入未实现）**。**CP-V-Design 未闭合**（待 GN-004 复审）。

## 阅读顺序

1. `DISCRIMINATOR_MAP.md` —— 现存锚点盘点 + old→new 选择器表 + 11 样例逐条改写。
2. `ANCHOR_INVENTORY_FULL.md` —— 173 token 全量去重清单（自动生成）。
3. `CP_V_SAMPLES_V2.json` —— V2 判据（11 样例 / 126 criteria / 48 red）；母本未覆盖。
4. `MACHINE_JUDGEABLE.md` —— 11 样例可机判性总表 + 三值口径。
5. `frame_probe_design.md` —— 页内 rAF/MutationObserver 采样设计与判据（P1-5）。
6. `SUP_R9_DISPOSITION.md` —— SUP-R9-01~08 八行定态。
7. `RED_FIRST.md` —— 红先证两跑记录（**唯一权威计数：40 case / 19 RED / 21 GREEN / 0 failed**；含 P0-1 五项判据 + P1-3 注入反向对照）。
8. `SELFCHECK.md` —— 器械自检（扫描量 / 锚点命中 / 未起实例 / hash）；锚点表由 `verify_selfcheck.py` 对账（`MATCH 27/27`）。
9. `BEFORE_AFTER.md` —— 前后对账（未实现依赖 30 → 0；**before=30 为人工分解，非脚本复算**）。
10. `run_probe.py` / `build_v2.py` / `verify_selfcheck.py` —— 复算脚本；`probe_output.json` / `probe_console.txt` —— 原始输出。
11. `FIX_LOG.md` —— 2026-11-02 复审修正批逐条对应 P0/P1 编号与证据。

## 一键复算

```powershell
python "D:\eureka_agent\test_reports\f27\w1\design_gap_close\build_v2.py"
python "D:\eureka_agent\test_reports\f27\w1\design_gap_close\run_probe.py"
python "D:\eureka_agent\test_reports\f27\w1\design_gap_close\verify_selfcheck.py"
# 期望：results total=40 red=19 green=21 ok=40 failed=0；verify_selfcheck = MATCH 27/27
```

## 红线执行情况

- 未写 `public/**` / `.eureka/**` / `AGENTS.md` / `cherry-studio-v1.9/**` / `opencode/**` / `s5-finalization/**` / f34/f36 锚点。
- 未写产品代码（`modules/模块12_集群树可视化` 与 `ClusterTreeTrigger.tsx` hash 见 `SELFCHECK.md §六`）。
- 未起实例、未写 `OFFSET_REGISTRY.md`、未连 4096/8770/baseline 9333；未跑 live；未 git 写。
- 未宣称 CP-V-Design 闭合；未代签 [V]；未改 GN-004 阻断结论。

## 2026-11-02 r3 后陈旧表述附注（append-only，不改原快照）

- `CP_V_SAMPLES_V2.json` 的 `summary.static_expected_red_criteria = ["S2-C15"]` **内容不改**（保持改前快照）。**说明**：r3 实现批后 S2-C15 已实现（`REAL_FADE_IN_MS=120` / 首帧 `opacity:0.6`，见 `r3/GREEN_run.log`），该「静态预期红」**已失效**；**运行态（`first_2_frames_after_swap`）仍待 live**，不得据离线证据判产品绿。
- `frame_probe_design.md:157/185/242` 的「不存在 `REAL_FADE_IN` / 当前产品预期红 / 现 700ms grow」为 r3 前状态；已就地追加 r3b 附注并保留原文。
- r3b 复审修正（P1-2/P1-3）证据目录：`r3b/`（`DESIGN_CONFLICT_GATE.md` / `cherry_tests.log` / `module12_vitest.log` / `guard_counterfactual.log`）。
