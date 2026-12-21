# R15.5c · A_clean 逐样本汇总（先定位，不改产品）

> 冻结：offset 65 / vite 5239 / cdp 9398 / api 23398 / 核 23335 / 桥 8775 / tag dev-65；`EUREKA_F02R9B_INSTRUMENT=0`（A_clean）。F40 唯一入口；单案 ≤120s；无 retry 同一 case。

## 1. 判读

- **D_DOM p50 = 415.5 ms**（p95=483.9，min=50.8，max=491.9，n=6 valid / 11 attempted）⇒ **PRODUCT_PATH**。
- 判据（CONTRACT §2）：clean `[36,100]` ⇒ 污染/仪器；`≥300` ⇒ 产品；中间 ⇒ UNDECIDABLE。
- 分布是**双峰**而非单常数：c01=50.8（≈R13.5 量级）vs 其余 5 例 411–492。⇒ 360–490 不是不可动的常数，但**在 clean 臂仍是主态**（5/6）。

## 2. 逐样本（valid）

| case | D_total | A_main | B_render | D_commit | **D_DOM** | post_idle | path | longtask n/max/sum | sessions@decide |
|---|---:|---:|---:|---:|---:|---|---|---|---:|
| c01 | 741.2 | 406.2 | 335.0 | 216.9 | **50.8** | null(f02r9b_instrument_off) | iso | 29/1066/7175 | 2 |
| c02 | 879.7 | 194.4 | 685.3 | 183.9 | **491.9** | null(f02r9b_instrument_off) | iso | 27/866/6134 | 4 |
| c07 | 1188.7 | 607.9 | 580.8 | 162.6 | **411.3** | null(f02r9b_instrument_off) | iso | 28/673/5859 | 10 |
| c08 | 810.5 | 206.6 | 603.9 | 183.0 | **418.6** | null(f02r9b_instrument_off) | iso | 22/878/5420 | 12 |
| c10 | 854.7 | 231.9 | 622.8 | 160.8 | **460.0** | null(f02r9b_instrument_off) | iso | 27/675/5849 | 16 |
| c11 | 961.0 | 394.7 | 566.3 | 148.0 | **412.4** | null(f02r9b_instrument_off) | iso | 22/715/4848 | 18 |

## 3. 无效样本（不重试同一 case；如实列出）

| case | status | reason | f40 |
|---|---|---|---|
| c03 | None | None | STALL |
| c04 | None | None | STALL |
| c05 | UNDECIDABLE | ui_anchor_zero_no_render_defect_claim | PASS |
| c06 | TIMEOUT | sample_wall_55.0s | PASS |
| c09 | UNDECIDABLE | route_mismatch:None!=chunk | PASS |

## 4. 器械自检矩阵（每案 4 项）

| case | DOM hits>0 | 注入核侧可检索 | 端口 owner ∈ 自起树 | raw/stages 非空 | valid |
|---|---|---|---|---|---|
| c01 | True | True (2) | True | True (raw=284342, stages=0) | True |
| c02 | True | True (2) | True | True (raw=399584, stages=0) | True |
| c03 | False | False (None) | True | False (raw=449616, stages=0) | False |
| c04 | False | False (None) | True | False (raw=480039, stages=0) | False |
| c05 | False | True (2) | True | False (raw=478502, stages=0) | False |
| c06 | False | False (None) | True | False (raw=1020111, stages=0) | False |
| c07 | True | True (2) | True | True (raw=937319, stages=0) | True |
| c08 | True | True (2) | True | True (raw=1149621, stages=0) | True |
| c09 | True | True (2) | True | False (raw=1141478, stages=0) | False |
| c10 | True | True (2) | True | True (raw=1462355, stages=0) | True |
| c11 | True | True (2) | True | True (raw=1649243, stages=0) | True |

> `stages_n=0` 是 A_clean 的设计结果（`EUREKA_F02R9B_INSTRUMENT=0`）；观测有效性改由 raw>0 + 七分量完整判定（见 README 执行记录）。

## 5. 长任务相关性（候选，不写结论）

- D_DOM ~ longtask_max: **r=-0.749**；~ sum: **r=-0.72**；~ n: **r=-0.414**（n=6）。
- “覆盖 t_ui 的那一个 longtask”**无法精确对齐**：`entries[].start` 是相对 timeOrigin，而 timeOrigin 未持久化 ⇒ 该问题登记为 `UNDECIDABLE(D-T2)`，上述 r 只是样本窗统计的粗相关。

## 6. 与 E14 / R14.5 / R13.5 同分量对照（只作方向，不跨轮相减当结论）

| 分量 | R13.5c | R14.5 | R15 E14 (storm) | **本轮 A_clean** |
|---|---:|---:|---:|---:|
| D_DOM p50 | 36.0 | 260.0 | 359.5 | **415.5** |
| D_commit p50 | 132.2 | 99.4 | 129.6 | **172.8** |
| A_main p50 | 118.9 | 887.3 | 141.2 | **313.3** |

## 7. 会话数增长（同实例）

| 时点 | agents.db sessions |
|---|---:|
| provision | 0 |
| 本轮结束（c11 后） | 43 |

> 每案起点的会话数见 §2 `sessions@decide`（truth DB `session.created` 计数）。c01≈1–3 即出现 50.8，c02 同为早期却 491.9 ⇒ **高 D_DOM 不由会话数单调驱动**（候选）。

## 8. 残余

- same-instance run: agents.db sessions grew from 0 (provision) to 43 (after c11)
- sessions_at_decide is read from truth DB (session.created <= t_decide)
- post_idle is null by design (EUREKA_F02R9B_INSTRUMENT=0); see null_reason
- path=iso for all valid samples (DOM node anchors still resolve: dom_hits=1)
- `seq` 全为 null（`__f02seq` 未捕获）⇒ 二次 commit 假设仍 `UNDECIDABLE`，需 R16 的 seq/trace。
- clean 臂同实例累计到 43 sessions，已偏离“1–2 会话”的严格定义；
  但早期样本（c01/c02）已横跨两态，本轮结论不依赖后期高会话数（候选，待分臂复核）。
