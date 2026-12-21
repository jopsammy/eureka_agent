# F701-a-IS · IS-1 可复算判据与红先证（P0 v0）

> **性质**：`IS-P0` 证据索引（桩级）。**不是**产品验收。
> **判据实现**：`modules/模块12_集群树可视化/src/__tests__/isObjectModel.test.ts`（参考桩，**不进生产 import**）。
> **执行器**：`test_reports/f701a/is/model/run_is_stub_tests.py`（F40 case 脚本；正式执行经唯一入口）。
> **状态**：桩级 `PASS`（规格自洽 + 判据可红）；产品态 `未证明`。

## 1. 判据表（M-1..M-13）

| # | 判据 | 复算方式 | 对应 FC-IS-1 子判据 |
|---|---|---|---|
| M-1 | 纯函数：同输入同输出、不改输入、不抛、空输入 `∅`、缺节点不跳过 | 输入快照对比 + `not.toThrow()` + 键包含 `ghost\|∅` | 1.b |
| M-2 | `structuralKey` 不随 state/terminated/displayName/arbitration/origin 变化 | 逐字段变异后键字符串相等 | 1.b/1.d |
| M-3 | `structuralKey` 随 parent/children/depth/order/rootId 变化 | 逐字段变异后键不等 | 1.b |
| M-4 | `stateKey` 只覆盖 state/terminated/displayName | 结构变异不变；状态变异必变 | 1.b |
| M-5 | `labelPlacementKey` **不含** node.state | 状态变异后键相等 | 1.b/1.d |
| M-6 | `labelPlacementKey` 随 camera/viewport/成员/名称/选中/points/overlay/cap 变化 | 逐成分变异后键不等 | 1.b |
| M-7 | **拼接型键**分隔符安全（K-5 边几何；`; \| , = %`） | 构造碰撞对（`from='a\|b'` vs `to='b\|c'`），键必须不同 | 1.b（G-1/KINV-7a） |
| M-8 | 数值规范化（2 位小数） | `30.0000001` 与 `30` 同键 | 1.b（G-2） |
| M-9 | `cameraV` 仅实际变化递增；同值不递增 | 连续 apply 同值 → 版本不变 | 1.b（K-9） |
| M-10 | `terminalV` 仅 `confirmed+verified+kernel` 且 `terminalId` 幂等 | pending/failed/compat/unverified 均不递增；同 id 重放不递增 | 1.b（K-11） |
| M-11 | `selectionV` 值键；`statsKey` 值键；6 桶和 = total | 引号内的值变化与顺序无关 | 1.b（K-10/K-12） |
| M-12 | 边几何键与边状态键正交 | 交叉变异：几何键看不见状态；状态键看不见 `d` | 1.b（K-5/K-6） |
| M-13 | `stateKey` 不足以判语义等价：incarnation/arbitration 由 `clusterTreeValueEqual` 捕获 | 结构键同、状态键同，但值比较为 false | 1.b/1.d（K-13 必要性） |
| M-14 | bucket 映射与产品 `bucketOfState` 单一口径一致（`spawning → running`） | 9 态逐一断言 bucket | 1.a（D-IS-7） |

> **K-1 分隔符碰撞：`未证明`**。已尝试 `id` 含 `\|`、`children` 含 `.`、`order` 含 `,` 等构造，均因组成中的 `n=` / `o=` digest 不同而可区分 ⇒ 不给 K-1 发"已防碰撞"的合格证；G-1 仍为防御性要求（`keys_spec.md` KINV-7b）。

## 2. 红先证（两跑制，实际结果）

- **RED 机制**：`IS_IMPL=bad` 时参考桩切换到 7 类错误实现（state 混入结构键 / placement 键混入 bucket / 不转义 / 不规范化 / 相机每次递增 / 终止每次递增 / …）；期望 `AssertionError`（进程 exit=1）。
- **GREEN 机制**：`IS_IMPL=good`（默认）→ 必须 exit=0、0 失败。

| 判据 | RED 期望失败 | 实际（RED） | 实际（GREEN） |
|---|---|---|---|
| M-2 | 是 | 命中 | 通过 |
| M-5 | 是 | 命中 | 通过 |
| M-7 | 是 | 命中 | 通过 |
| M-8 | 是 | 命中 | 通过 |
| M-9 | 是 | 命中 | 通过 |
| M-10 | 是 | 命中 | 通过 |

> **判据非恒真**：同一套断言在 `bad` 下失败、在 `good` 下通过 ⇒ 有区分力。

## 3. 执行证据（F40 九件套）

- **命令（唯一入口）**：
  ```text
  python test_reports/_harness/test_entry_adapter.py \
    --script test_reports/f701a/is/model/run_is_stub_tests.py \
    --script-arg --out --script-arg test_reports/f701a/is/model/runs/<utc>_is_p0_stub \
    --case-id is_p0_stub \
    --evidence-dir test_reports/f701a/is/model/runs/<utc>_is_p0_stub/f40 \
    --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30
  ```
- **实测（2026-11-15，最终代码）**：`run_id=20261115T075127Z_12452`；`status=PASS`；`total_wall=17.502s`；五文件全绿；峰值 RSS ≤ 223.2MB。
  - 前一次 `run_id=20261115T073540Z_28940` 的同类证据保留（`runs/20261115_is_p0_stub/`），对应**改前**代码（仅类型标注差异），不作为最终证据。
- **证据目录**：`test_reports/f701a/is/model/runs/20261115_is_p0_stub_r3/`
  - `f40/is_p0_stub/` 九件套齐（`result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json`）；
  - `summary_is_p0.json`（逐文件 green/red 判读 + 峰值 RSS ≤ 223.2MB）；
  - `vitest_<file>_{green,red}.json`（原始报告，可复算）。
- **器械自检**：① 报告 `numTotalTests=14（isObjectModel）/13（isDelta）/6+6+6`（>0）证明用例确实执行（非空跑）；② `IS_IMPL` 翻转导致 red/green 结果不同，证明开关确实生效；③ 每 run `wall_actual ≈1.7s`（非 0）；④ 峰值 RSS 223.2MB < 1024MB、无 orphan；⑤ `tsc --noEmit`（module12，经 Python→node）`rc=0`（桩类型洁净）。

## 4. 覆盖与盲区

| 覆盖 | 值 |
|---|---|
| 键函数 | K-1..K-13 全 |
| 反例 | C-1/C-2/C-4/C-5/C-6a/C-7（C-3 由 M-13 正向覆盖；C-6b = `未证明`） |
| 未覆盖 | K-7 的 `overlay` 与 `points` 交互只覆盖"变化即键变"；未覆盖真实 `LabelLayer` 集成（P1）；`animV` 未建桩（V4 后再定） |

**红先证覆盖度（诚实口径）**：RED 跑只对 **6/13** 用例注入错误实现（M-2/M-5/M-7/M-8/M-9/M-10）。这是**有意**的：只有这些判据存在明确的"错误实现变体"。
⇒ **M-1/M-3/M-4/M-6/M-11/M-12/M-13/M-14 的"可红"未证明**（它们只做过正向断言）。后续若要闭合，须为每条补反事实变体（例如：把 `structuralKey` 改成忽略 `parentId`、把 `selectionV` 改成每次递增），否则这些判据只能算"规格断言"，不能算"已证非恒真"。

**器械自检（本条案的诚实边界）**：桩内 `domMutations` / `isoNodeRenders` 是**参考实现自报的常量**，不是观测值 ⇒ 任何以它们为上界的判据（如 R8/R9）在桩层面**不能**证明"真实 DOM/渲染受控"；只能证明"判据形式可复算"。真实观测留给 IS-P1/IS-6。

## 5. 边界（不得越界主张）

- 本文件只证明 **规格自洽 + 判据可红**；**不证明**产品已增量、`FC-IS-1` 已 PASS、对象模型已冻结。
- 对象模型冻结需 V4 + GN-004；见 `test_reports/f701a/is/v4/v4_decision_materials.md`。

## 6. 交接（三段）

- **(1) 工程过程**：从 `keys_spec.md` 的 K-1..K-13 推导 M-1..M-13；以 `IS_IMPL` 双实现跑两跑制；经 F40 唯一入口落九件套。
- **(2) 交接状态**：桩级判据 `PASS`（2026-11-15）；产品态 `未证明`；V4 `未开始`。
- **(3) 最终结果**：判据表 + 红先证实际结果 + 证据路径；下一步 = V4 冻结 → P1 键实现并入。
