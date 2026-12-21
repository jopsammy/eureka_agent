# F17-R1 Verdict——送显真值化 A/B 复测（首轮）

> 复算入口：`python f17_r1_verdict.py`（判定数据全部可独立复算）+ `python _stratified.py`（逐 run 刷新率分层）
> 批跑窗口：2026-10-05 19:55:43 → 21:36:07（detached 序列器 pid 29148，A/B 交错 A1..B5 共 10 run）
> 判据红先证：`f17_r1_redfirst.md`（六判据两跑制全过，T3-③ 16:35）+ 本轮新判据（topic 重锚 / provider 门）以实战红证代偿（A0x4~A0x10 案卷见 STATUS.md）

## 一、样本与器械完整性

| run | 轮完成 | I7 四项 | raf | 备注 |
|---|---|---|---|---|
| A1~A4 | 8/8 ×4 | 全绿 ×4 | True | 标准两异常（new_session 首试 heal / 刷新率复跑弱收敛——非阻塞登记） |
| A5 | 7/8 | 全绿 | True | r4 writing 悬挂超时（一次性，end_snap n=8 processing；与 mt4/mt5 器械修复前的悬挂同类，**本批唯一**） |
| B1~B5 | 8/8 ×5 | 全绿 ×5 | True | B5 r1/r3 = topic 重锚实战实录（修⑤生效）；B1~B5 r3 起 sub_seen=True + subBlocks≥1（**explore 委派真实发生**） |

- 器械：I7 四项（baseline/final pack、presented 有序、stored==recalc）10/10 全绿；raf 10/10 全 True（120Hz）。
- 逐 run 实测刷新率全部 120Hz ⇒ budget=8.33ms 标定全程适用（60Hz 漂移仅出现在 pilot 期两 run，未进批）。

## 二、三值判定：**绿（可分离）——分离载体 = 送显帧量（翻涌），非逐帧节奏质量**

| 判据 | A 带（min/med/max, n=5） | B 带 | 交叠比 | 分离结论 |
|---|---|---|---|---|
| **T1' frames_n（送显帧量）** | 259/276/299 | 429/**1001**/1699 | **0.0** | **完全分离**；B>A 方向符合预期（委派渲染翻涌） |
| T1' wall_s（轮墙钟） | 13.2/17.5/29.9 | 21.0/28.0/52.3 | 0.285 | 近分离（B 更长——含委派轮语义时间） |
| T1' gap_p99_ms | 351/377/594 | 206/344/397 | 0.189 | 带分离但**方向反直觉**（B 略低；A5 拉高 A 带），不采信为 B 恶化证据 |
| **主判据 T1' jank_ratio**（gap>8.33ms 占比） | 0.56/0.58/0.66 | 0.53/0.56/0.69 | 0.625 | **不可分离**——两臂逐帧节奏质量无差异 |
| T4' t_first_present_ms | 434/472/883 | 463/566/856 | 0.875 | 不可分离（B 中位略高、带大幅交叠） |

**判定逻辑**：主未知量「送显帧口径下 A/B 是否可分离」——frames_n 为送显口径原生量且 overlap=0.0、方向符合预期、n=5/5 ⇒ **绿（可分离）**；但必须同时记录：**分离仅体现在「量」（翻涌），「质」（jank_ratio / p99 / t_first_present）两臂无差**——本 corpus（轻回复 47-151 字符 × 8 轮 + 单次 explore 委派）未足压出逐帧节奏分化。

**绝对值发现（两臂共有，F17「慢」基线材料）**：jank_ratio 0.53~0.69 @120Hz = 过半帧间隔超 8.33ms 预算——真实高 jank（非标定伪影，见分层复算）；其时间线归属（长任务 vs 渲染管线 vs 合成器）归 R2。

## 三、收窄边界（不外推）

1. 仅覆盖本 A/B 形态（等长不拉 vs 轮 3 拉 1 explore）与本 corpus；**不得**外推「慢的全因/渲染归属」（需 R2 分段 + E3 段C）。
2. E3 段A/B 结论仍只覆盖 2026-10-04 单导出包（n=7）；本批不改变其边界。
3. t_first_present 的 fire→mut→present 链为**事件级**（trace 时钟域，无 0.6s 分箱）；mut=「fire 后 #messages 首次 DOM 突变」（含用户消息入列）——口径以本定义为准。

## 四、R2 输入

1. **送显帧序列全量可用**：10 run × 79 完成轮 × Draw::DrawAndSwap（`run_*.json → rounds[].present.sequence_ts_ms`）。
2. **两臂差异定位线索 = 翻涌量**：B2-r3 单轮 4821 帧（vs A 臂单轮 ~270）——委派轮渲染翻涌的定位样本已在手。
3. **jank 基线两臂同高** → R2 找「哪段时间线贡献 gap>8.33」（候选：主线程长任务〔T5 已记 round_lt〕/ 渲染管线 / 合成器）。
4. **候选分叉证据（观测登记，未定性）**：mt4 期核 session.error 后渲染侧 processing 悬挂 ≥6min（本批 A5-r4 writing 悬挂为同类弱形态，一次性）——R2 以核↔渲染终态配对器（G2 缺口）正式分析。
5. 器械资产（全部可复用）：OBS/FIRE 门控观察器、fresh-auto-create 净态、provider 启用门、桥单例纪律、detached 序列器 + STATUS 协议。

## 五、口径三修新标定值

- **T4'（事件级首呈现）**：`t_first_present_ms = fire_mark → 首个 DrawAndSwap`（本批实测 A 臂中位 472ms / B 臂 566ms；链内分解 fire→mut ≈ 170-330ms、mut→present ≈ 100-200ms）。
- **T5'（内容配对）**：`reply_len`（main_text 块字符和）全批非空（A: 69-95 / B: 47-151）；`round_lt`（长任务）逐轮入账。
- **T1'（送显口径）**：`jank_ratio`（>8.33ms 占比）+ `frame_gap_p99` + `frames_n` 三件套逐轮可复算（本表即标定基线）。
