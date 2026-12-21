# W53 叶1（画布放大 · 独立复现）— NOTE

> 召回：`G0-zero-mask-meta-discipline-ritual`（角色=叶）· `M4-ringofamphoreus`（单支线写面）· `cross-branch-coordination`（共享面只读、不起实例）。
> claim cap：**model-conditional**（v3 声明式 latent-risk 崩溃模型）；不推真实世界 / 产品 / causal / **不宣称闭合**。
> 器械：`run_leaf1.py` / `canvas_scale.py` 只读、语义零改；本支线仅新增 `leaf1/merge_leaf1.py` 与证据目录。

## 1. 工程过程（已完成）

- 用**新鲜独立 canvas 种子 11,12,13**（n=1600 用 11,12）逐档分批跑 n∈{19,100,400,1600}，每档独立进程 + 独立 `--out`。
- 四档 `instrument_check.ok=True` 全绿（真实 n=19 legacy 复现 **5.319 / 7.092 pp**，与 W51 逐位一致）。
- 写 `leaf1/merge_leaf1.py`（只读四份 `w53_leaf1_results.json`）→ `leaf1_aggregate.json` + `SUMMARY.md`。

## 2. 命令 / 种子 / 耗时 / RSS（全部实测）

基准目录（base）：`D:\eureka_agent\modules\模块14_崔判官系统\tests\fixtures\f38b\f38b_w53_leaf1_indep_20261127T103526Z`

| 档 | 命令（`workdir=D:\eureka_agent`） | canvas 种子 | crash / null / boot | status | elapsed_s | RSS(MB) | inst.ok |
|---|---|---|---:|---|---:|---:|---|
| n=19 | `python "modules\模块14_崔判官系统\bench\f38b\v2\w53\run_leaf1.py" --ns 19 --canvas-seeds 11,12,13 --crash-seeds 40 --null 500 --boot 500 --out "<base>\n0019"` | 11,12,13 | 40/500/500 | completed | 3.44 | 40.3 | True |
| n=100 | 同上 `--ns 100 … --out "<base>\n0100"` | 11,12,13 | 40/500/500 | completed | 16.98 | 41.1 | True |
| n=400 | 同上 `--ns 400 … --out "<base>\n0400"` | 11,12,13 | 40/500/500 | completed | 65.59 | 41.9 | True |
| n=1600 | 同上 `--ns 1600 --canvas-seeds 11,12 --crash-seeds 30 --null 500 --boot 500 --out "<base>\n1600"` | 11,12 | 30/500/500 | completed | 184.25 | 43.9 | True |

- 端到端串行合计 ≈ **270.3s**；峰值 RSS **43.9MB**（≪1GB 门）；每档 `wall_ok=True`（单档 ≤300s 代码级 deadline）。
- 对照组 group lead 用种子 1,2,3；本叶全程未复用其种子（独立复现约束满足）。

## 3. 结果（三值结论）

### 已证实（本器械内直算，model-conditional）

主表（rho=0, tier=high, k=1, d=1）：

| n | arm | Δclean(mean) | boot95 | null_p95 | null_p99 | detect |
|---:|---|---:|---|---:|---:|---:|
| 19 | bytes | +4.17 | [+0.75,+7.87] | 5.14 | 5.14 | 0/3 |
| 19 | graded | +5.60 | [+0.33,+10.53] | 6.38 | 6.57 | 0/3 |
| 100 | bytes | +2.14 | [+0.20,+4.12] | 1.64 | 2.11 | 3/3 |
| 100 | graded | +2.53 | [+0.43,+4.58] | 2.10 | 2.53 | 2/3 |
| 400 | bytes | +1.75 | [+0.69,+2.80] | 0.94 | 1.25 | 3/3 |
| 400 | graded | +1.83 | [+0.84,+2.89] | 0.68 | 0.99 | 3/3 |
| 1600 | bytes | +1.51 | [+1.00,+2.06] | 0.17 | 0.30 | 2/2 |
| 1600 | graded | +1.64 | [+1.05,+2.25] | 0.10 | 0.27 | 2/2 |

- **MDE 曲线 null_p95(n)**（bytes/graded）：19→5.14/6.38；100→1.64/2.10；400→0.94/0.68；1600→0.17/0.10。null 带随 n 单调收窄。
- **n=19 时 Δ 未越过 null_p95（detect 0/3）**：小画布 null 带宽 5–6pp，效应不可辨识 —— 与 W52「观测落 27.5 百分位、不可归因」一致方向。
- **n≥100 时 Δ 稳定越过 null_p95（3/3、3/3、2/2）**：效应在大画布上**可检测**。
- **效应量随 n 收缩**：rho=0 下 bytes 4.17→2.14→1.75→1.51，graded 5.60→2.53→1.83→1.64。n=1600 真实水平 ≈ **+1.5–1.6pp**，不是 W51 的 +5.3/+7.1pp。
- **rho 扫描 @ n=1600**（Δclean / null_p95）：bytes rho0/0.5/1 = +1.51/+1.61/+2.74（null 0.17/0.22/0.41）；graded = +1.64/+1.80/+2.94（null 0.10/0.14/0.03）。全部 detect 2/2。

### 红先证（n=1600 会话内置换 hazard）——『置换后效应消失』= 是

- bytes：true Δ（红先证同批 crash）=+1.21pp；置换 perm_mean∈[-0.30,-0.04]pp、perm_p95_max=+0.31pp → 落回 null 带且 < 半数真效应，**all_ok=True**。
- graded：true Δ=+1.19pp；置换 perm_mean∈[-0.20,-0.15]pp、perm_p95_max=+0.20pp → **all_ok=True**。
- 判读：效应来自 hazard 的**空间对齐**（session 内置换即消失），非随机权重/画布结构伪影。

### 冻结规则判决（n=1600, rho=0）——**中间态（真但小）**

| arm | Δclean | null_p95 | null_p99 | branch | 中间态 |
|---|---:|---:|---:|---|---|
| bytes | +1.51 | 0.17 | 0.30 | **middle_true_small_below_3pp** | 是：>p95 且 >p99，但 <+3pp（距 +3pp 尚 +1.49） |
| graded | +1.64 | 0.10 | 0.27 | **middle_true_small_below_3pp** | 是：>p95 且 >p99，但 <+3pp（距 +3pp 尚 +1.36） |

> 依契约 §2：real=Δclean>null_p99 且 ≥+3pp；noise=Δclean≤null_p95；『能压过 null 但 <+3pp』必须如实登记为『**真但小、越过 null 带、未达 +3pp 实用阈**』，**不得**压进 noise 或 real 任一伪分支。

### 推断（机理，非直算）

- W51 的 +5.32/+7.09pp 含**小画布 null 带宽膨胀**成分；画布放大后真实空间对齐效应约 +1.5–1.6pp（rho=0），且随 n 增大继续收缩（未见随 n 增长，故 +3pp 实用阈**不能靠加 n 达成**——需换估计器/特征，交叶2 估计器轴）。

### 当前不可判定

- +3pp 实用阈在更大 n 是否能达成：Δ 随 n **下降**而非上升，单靠放大 n 不可达；需叶2（风险特征/估计器轴）与叶3（规模-代价）合判。
- 红先证 `all_ok` 的跨叶一致性：group lead n=1600（种子 1,2,3）报 `all_ok=False`，本叶（种子 11,12）报 `all_ok=True` —— 差异**未归因**（疑某 canvas 的 `cond_half`/`cond_null` 边界；属 group lead 产物，本叶不修改）。

## 4. 未闭合项

1. **n=1600 仅 2 个 canvas 种子**（契约控时长要求），detect 分母=2（非 3）；比 n≤400 的 3 种子统计力弱。
2. **红先证真 Δ 与主表 Δ 不同源**：红先证用独立 crash tag（`rc_n…`）重抽，true Δ=1.21/1.19 与主表 1.51/1.64 同量级但非同一批 crash（MC 波动；判据用同批 crash 的相对比较，故 all_ok 结论不受影响）——已在 `red_first_n_max` 明列 `true_delta_clean_mean_pp`。
3. **红先证 all_ok 与 group lead 不一致**（见上）——跨叶对账待 group lead 收口。
4. 本叶结论**未做第三方盲复算**（自建聚合脚本自算）；按叶纪律，需独立方以最小上下文盲复算 `leaf1_aggregate.json` 关键数字后再采信。
5. 器械未见 bug，`canvas_scale.py` / `run_leaf1.py` 语义零改、未触发闸门。

## 5. 接续入口

- 聚合产物：`<base>\leaf1_aggregate.json`、`<base>\SUMMARY.md`（本文件 `<base>` = `D:\eureka_agent\modules\模块14_崔判官系统\tests\fixtures\f38b\f38b_w53_leaf1_indep_20261127T103526Z`）。
- 复算入口：`python "modules\模块14_崔判官系统\bench\f38b\v2\w53\leaf1\merge_leaf1.py" --base "<base>" --out "<base>"`。
- 向 group lead 交回：n 表 / MDE 曲线 / rho 扫描 / 红先证 / 冻结判决「真但小」中间态，供三叶合判（与叶2 估计器轴、叶3 规模-代价对账）。
- **不越级宣称闭合**；本叶交付为最小可验收单元（画布放大独立复现）。

## 6. 证据绝对路径

- base：`D:\eureka_agent\modules\模块14_崔判官系统\tests\fixtures\f38b\f38b_w53_leaf1_indep_20261127T103526Z`
- 每档：`…\n0019\`、`…\n0100\`、`…\n0400\`、`…\n1600\`（各含 `w53_leaf1_results.json` + `w53_leaf1_partial.json` + `SUMMARY.md`）
- 聚合：`…\leaf1_aggregate.json`、`…\SUMMARY.md`
- 脚本：`D:\eureka_agent\modules\模块14_崔判官系统\bench\f38b\v2\w53\leaf1\merge_leaf1.py`
