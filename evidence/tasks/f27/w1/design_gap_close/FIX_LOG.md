# f27 · 复审修正批逐条证据（GN-004 P0/P1 · 2026-11-02）

> **上游复审**：GN-004 `ses_e639e2c2effeZIEbD6VxoJSoju` = **警示放行 + SOFT_BLOCK SB-B**，列 P0 4 项 / P1 8 项。
> **本叶**：GL-S5-W1-INFRA 组 · f27「GN-004 复审修正批」叶。**离线**：未起 dev、未跑 live、未连 CDP、未碰共享核 4096 / 桥 8770、未执行 git 写。
> **写面**：`test_reports/f27/w1/design_gap_close/**` + `.trae/specs/f27-agent-cluster-tree/**` + `.trae/documents/20261101_模块12_CPV拆分.md`；**产品代码零改动**。
> **不宣称闭合**：CP-V-Design 仍为**未闭合**；本叶不代签 [V]、不改写 GN-004 结论。

---

## 一、P0 逐条

| # | 修正 | 文件:行（证据） | 验证 |
|---|---|---|---|
| **P0-1** | ② 从「清（离线）」降为「**部分清（离线）**」；`run_probe.py` 实装 5 项判据：① gapMs 上限断言 ② 样本数下限（前/后 ≥10、窗口 ≥500ms）③ P95 高抖动标记 ④ S2-C15 首两帧 opacity ≥0.6 ⑤ S5 `no_removing` | `run_probe.py:262`（`judge_sample_sufficiency`）、`:274`（`judge_swap` + gapMs 上限）、`:301`（`judge_jitter`）、`:309`（`judge_fade_in`）、`:328`（`judge_restored_no_removing`）、`:341`（`swap_seq`）；RED/GREEN：`:443`~`:475` | `run_probe.py` → `total=40 red=19 green=21 failed=0`（两次复跑 rc=0，输出见 `probe_console.txt` 末段） |
| **P0-1（计数同步）** | 唯一权威值 **40 / 19 / 21** 同步至 5 处 + 四锚 | `README.md:15,27`；`MACHINE_JUDGEABLE.md:55`；`DISCRIMINATOR_MAP.md:118`；`frame_probe_design.md:232`；`SELFCHECK.md:14,123`；`RED_FIRST.md:90` | 逐处 grep 一致（见 §五） |
| **P0-2** | 「唯一剩余缺口 = 淡入」→ **≥3 项剩余**（③ 淡入 + ③ 呼吸 + ② 运行态证据） | `checklist.md:365`；`tasks.md:622`；`note.md:288-289,315-317,324`；`SUP_R9_DISPOSITION.md §四` | 无「唯一」残留（仅引文保留） |
| **P0-3** | SUP-R9-01 → **部分生效（文案 + elapsed 生效；呼吸未验证/未实现）**；附 `ClusterTreeTrigger.tsx:736,150,160` 证据 + `CP_V_DESIGN.md:138` 原文引文；③ 子项 **≥2** | `SUP_R9_DISPOSITION.md:13`（第 1 行裁定）、`:29`（计数 5/1/2）、`:43-44`（§三）；四锚：`checklist.md:347,353`、`tasks.md:609,615`、`topology.md:475,488`、`note.md:289,305`；`spec.md:191` | 五处「≥2 子项」口径一致 |
| **P0-4** | `SELFCHECK.md §二` 27 行按 `probe_output.json.anchors` 逐行重写；新增 `verify_selfcheck.py`；`data-cluster-replay` 精确 token=1；`DISCRIMINATOR_MAP` 口径统一；资源门单位 KiB/MiB/GiB/GB 显式 | `SELFCHECK.md:27-58`（表）、`:86-99`（资源门）、`verify_selfcheck.py`；`DISCRIMINATOR_MAP.md:13,44` | `verify_selfcheck.py` → **`MATCH 27/27`**（`rows=27`） |

---

## 二、P1 逐条

| # | 状态 | 修正 / 证据 |
|---|---|---|
| **P1-1** | **已修** | `checklist.md:84` 增加「① = 锚点/判别式（**不含 fade**）；fade = ③ SUP-R9-05」；`checklist.md:346/347` 同口径；`checklist.md:393` 登记 |
| **P1-2** | **已修（并实测）** | `MACHINE_JUDGEABLE.md §二` 由「清（11/11）」改为「**判据形态可机判（11/11；未执行）**」；**UNIT 类离线实跑**：S6 `usageInstances.r9.test.ts`(10) + `archiveGrouping.r9.test.ts`(5) + S11 `EurekaAgentService.R9Intent.test.ts`(13) = **28 tests 全过**；`DISCRIMINATOR_MAP.md:95,118` 同步。**未虚报**：DOM/FRAME 仍标未执行 |
| **P1-3** | **已修** | `run_probe.py:111-139` `static_injection_probe()`：复制 `ClusterIntentGhost.tsx` 到临时目录 → 注入 `data-r9-node-kind` → 扫描器命中并抛 `AssertionError`（`STATIC-RED-05`）；`RED_FIRST.md:40` 登记。**未改产品代码**，临时目录用后删除 |
| **P1-4** | **已修** | `BEFORE_AFTER.md:68` 显式声明「**before=30 为人工分解，非脚本复算**」；`build_v2.py:516-523` 新增 `..._basis` 与 `..._raw_token_occurrences`；`after=0` 覆盖范围（selector/assertion/red assertion，不含 desc/anchors_used）写明 |
| **P1-5** | **已修** | `build_v2.py:417` 将 `S10-C6` 从裸 `[data-r9-root-phase]` 改为 `[data-r9-entry-chip]` + `data-r9-entry-phase`（t=200ms）；`CP_V_SAMPLES_V2.json` 已重生成；`DISCRIMINATOR_MAP.md:36,92` 更新双宿主说明 |
| **P1-6** | **已修** | `spec.md:187-195` 追加 §四「2026-11-02 Design 补齐批 + 复审修正批结果」，含一行结论「① 清 / ② 部分清（离线）/ ③ 未清（≥2 子项）」 |
| **P1-7** | **已修** | `.trae/documents/20261101_模块12_CPV拆分.md:3`（issue_id 13→12）、`:6`（related_files 13→12）、`:26`（affected_modules 仅模块12）、`:228`（附录 C 元数据更正登记） |
| **P1-8** | **已修（登记，不恢复）** | `topology.md:345` 就地「编码损坏登记（2026-11-02，不改内容）」+ 来源档指针；`topology.md:493` 汇总。**原文 ASCII `?` 无法从文件自证恢复，未猜测重写** |

---

## 三、唯一权威计数（实测）

```text
files=1744 bytes=12776188 anchors=173
results total=40 red=19 green=21 ok=40 failed=0
```

- `RED` = 18 个 `AssertionError` + 1 个 `Undecidable`（`FRAME-RED-08` 采样不足，属合法第三值，非产品红）。
- 两跑：`rc1=0 rc2=0`（`probe_console.txt` 末段）。
- 一致性核对（5 处）：`README.md:27` / `MACHINE_JUDGEABLE.md:55` / `DISCRIMINATOR_MAP.md:118` / `frame_probe_design.md:232` / `SELFCHECK.md:14` 均为 **40/19/21**；`RED_FIRST.md:90` 同值。

---

## 四、器械自检对账

```text
$ python test_reports/f27/w1/design_gap_close/verify_selfcheck.py
rows=27
MATCH 27/27
```

- 观测动作发生性：实扫 1,744 个 `.ts/.tsx`、12,776,188 bytes、173 个唯一 token；`SELFCHECK.md §二` 27 行逐行可复算。
- 反向对照：`STATIC-RED-05` 注入旧锚点 → 捕获（证明扫描器非盲）。
- 未起实例：DOM / reload / 注入 / 进程类观测**均未发生**，产品运行态 = **当前不可判定**。

---

## 五、三值（修正后真实状态）

| 项 | 三值 | 依据 |
|---|---|---|
| ① 锚点/判别式改写 | **清** | `DISCRIMINATOR_MAP.md`；30 → 0（before=30 人工分解，已标注） |
| ② 帧级判据 | **部分清（离线）** | 5 项判据实装 + 红先证 40/19/21；DOM/FRAME 运行态未执行 |
| ③ SUP-R9-01~08 定态 | **未清（≥2 子项）** | SUP-R9-01 呼吸未验证/未实现；SUP-R9-05 淡入未实现 |
| **CP-V-Design** | **未闭合** | ②③ 未全清 + GN-004 待复审 |
| **CP-V-Value** | **未闭合（前置未满足）** | 不变（B7 0/5；live 未重取；人类 [V] 未取） |
| **CP-V 整体** | **未闭合** | 两门任一未闭合即未闭合 |

**仍未清项**：② 运行态证据（DOM/FRAME 11/11）、③-a SUP-R9-01 呼吸、③-b SUP-R9-05 淡入、GN-004 复审（新提交）。

---

## 六、送复审母本清单（与上轮差异）

| 文件 | 上轮 | 本轮差异 |
|---|---|---|
| `run_probe.py` | 29 case | +5 项判据（10 case）+ `STATIC-RED-05` → **40 case** |
| `probe_output.json` | counts 29/13/16 | 重生成 → **40/19/21** |
| `probe_console.txt` | 1 跑 | **追加**复审批两跑（不改历史） |
| `verify_selfcheck.py` | 无 | **新增**（MATCH 27/27） |
| `SELFCHECK.md` | 锚点表 9 行错 | 27 行按 `probe_output.json` 重写 + 单位修正 |
| `DISCRIMINATOR_MAP.md` | replay=8、26 条 | replay=1、40 条、S10 双宿主说明 |
| `frame_probe_design.md` | 10 RED/16 GREEN | 19 RED/21 GREEN + 新增 10 行用例 |
| `MACHINE_JUDGEABLE.md` | 26/10/16、11/11 清 | 40/19/21、「形态可机判（未执行）」+ UNIT 实跑 |
| `RED_FIRST.md` | 13/16 | 新增 5 组 RED+GREEN + 注入对照；权威值 19/21 |
| `BEFORE_AFTER.md` | 30→0 无口径 | +P1-4 人工分解声明 |
| `build_v2.py` | 硬编码 30/0 | +basis/raw occurrences；S10-C6 改 entry chip |
| `CP_V_SAMPLES_V2.json` | S10-C6 裸 root-phase | S10-C6 改 entry chip（126 criteria / 48 red 不变） |
| `.trae/specs/.../checklist.md` | 唯一剩余/1 子项 | +复审修正批节；≥3 项/≥2 子项 |
| `.trae/specs/.../tasks.md` | 同上 | +复审修正批节 |
| `.trae/specs/.../note.md` | 同上 | +复审修正批节 |
| `.trae/specs/.../topology.md` | 1 子项 | ≥2 子项 + 编码损坏登记 |
| `.trae/specs/.../spec.md` | 无本批结果 | +§四 一行结论 |
| `.trae/documents/20261101_模块12_CPV拆分.md` | issue_id 模块13 | 模块12 + 附录 C |

---

## 七、未宣称闭合声明

> **本叶不宣称 CP-V-Design / CP-V-Value / CP-V 整体闭合**；不代签人类 [V]；不改写 GN-004 结论（原阻断 `ses_e68d29ee2ffeYjgQ09LCcxAcMD` 与本轮复审 `ses_e639e2c2effeZIEbD6VxoJSoju` 均未被改写为通过）。产品代码零改动、未起实例、未跑 live、未 git 写。
