# F17-R2 红先证全案记录（f17_r2_redfirst.md）

> 规则依据：AGENTS.md §4.13「红先证全案强制纪律」（2026-09-24 人类指令）——任何新增/修改判据，用于判绿之前必须先证明其能红（两跑制：RED=反事实断言期望全假 / GREEN=正向断言期望通过）。
> 执行日期：2026-10-05（R2 轮）。全部两跑制结果如下，可复算命令逐条给出。

## 一、两跑制结果总表

| # | 脚本 | 判据族 | RED | GREEN | 复算命令 |
|---|------|--------|-----|-------|---------|
| 1 | `f17_r2_pair.py` v2 | G2 配对器 10 判据（终态锚选择/子会话 idle 干扰排除/轮后污染排除/lag 派生/never-started 识别/分叉窗量化） | **OK 10/10 反事实全假** | **OK 10/10 通过** | `python f17_r2_pair.py --redfirst RED` / `--redfirst GREEN` |
| 2 | `f17_r2_segc.py` | 段C 4 判据（surge 突变点/连续桶窗/饱和隙/首帧对齐） | **OK 4/4** | **OK 4/4** | `python f17_r2_segc.py --redfirst RED` / `GREEN` |
| 3 | `f17_r2_jank.py` | 相位归属 + 突发对齐 7 判据（P0/P1/P2 归属、m33/m100 档、fps、突发窗 fire 基对齐） | **OK 7/7** | **OK 7/7** | `python f17_r2_jank.py --redfirst RED` / `GREEN` |

## 二、器械缺陷（红先证过程中暴露并修复）

| 缺陷 | 症状 | 根因 | 修复 | 复发防护 |
|------|------|------|------|---------|
| **burst 窗基准错位**（v1 burst_align） | 突发内帧密度 11fps/突发外 87fps 的反直觉倒置 | `parse_bursts` 返回相对 `win_lo`（=fire+p1_lo）偏移，与相对 fire 的帧偏移比较 ⇒ 系统性错位 3~6.6s | 改为 fire 基（`parse_bursts(evs, lo, hi, fire_ms)`） | 红先证新增 `burst_win_fire_based` / `burst_out_zero` 两判据（合成：窗 [3000,4000) 内 10 帧 10 deltas ⇒ fpd=1.0；win_lo 基错位复现值 fpd=0.5/span=4000 判 RED） |
| v1 终态锚跨会话歧义 | B5-r7 委派中段 idle ×2 后父回合仍续 42s；「窗口内最后 idle」错配 | merged timeline 的 idle 事件混合父/子会话 | 终态锚改 `finish=stop` 的 step.ended（`k_turn_end`），idle 降为补充口径 | 红先证 `r1_idle_skips_child_idle` 判据（合成含子会话干扰 idle@+5500，须选中 +6100） |
| v1 末轮窗口无界 | B5-r8 lag=−19537ms（轮后自发委派污染） | 末轮 win_hi=fire+600s，捕获轮后非脚本回合 | hi = min(next_fire, fire+wall+15s)；且 turn_end 取 render_done+500ms 界内最后 stop | 红先证 `r2_postturn_stop_excluded`（合成 +8200 污染 stop 须排除，post_turn_stop_n=1） |
| 合成时间基 1970 | Windows naive datetime.timestamp() OSError | t0=1000s 太早 | t0=1.7e9 | 不适用（环境事实） |

## 三、判据非恒真论证（每族抽核心一条）

- **G2-lag**：合成 r1 lag=2000ms（kernel turn_end@+6000 / render_done@+8000）。RED 断言 lag==5000 / ==−1 ⇒ 均假；GREEN ==2000 ⇒ 真。判据能红（区分力实证）。
- **segc-surge**：合成基线 4-5 帧/桶 + 饱和段 30 帧/桶自 40.0s 起。RED 断言 onset==250ms / is None ⇒ 假；GREEN onset==40000ms ⇒ 真。v1 版稀疏键滑窗把相隔 10s 的两段误连（onset=29750 假信号）——连续桶窗修复后被 RED 判据钉死。
- **jank-相位**：合成 P1 内 508ms+1008ms 两宏观隙。RED 断言 m100 P1 n==0 / n==7 ⇒ 假；GREEN n==2 ⇒ 真。gap 起点归属边界（7992 起点跨 P1/P2）以起点为凭，已在注释声明。

## 四、I7 器械自检（观测动作发生性，类同 R1）

| 自检项 | 结果 |
|--------|------|
| 时钟桥（fire_epoch 重建） | A1 全 8 轮 kernel−fire = 2626~3213ms 一致正域；全批 bridge n=77，p50=3.55s，仅 A5-r3 59.6s 越带（真实核受理延迟，非桥错） |
| 事件配到率 | 77/77 完成轮全部配到 k_first_text + k_turn_end；B5-r1/r2 = kernel_data_missing（桥时间线起点晚于 fire，如实标注不判读） |
| 帧序列有序性 | 10 run 全部 frames_ordered=True（含 A5-r4 6315 帧） |
| trace dataLoss | A5-r3（零帧）/B5-r7（帧尾早止 16.7s）标 `trace_dataloss`，帧侧判读弃用不判红 |
| 手验抽查 | 极端轮（A5-r1/r5 低 fpd、B4-r3/B5-r3 高 fpd）突发窗与帧对齐逐窗人工复算（`_explore6.py`），修复后窗口归属正确 |
| 器械假红教训登记 | burst 基准错位（本文件 §二第 1 行）= §4.13「器械自检纪律」新增实证案例：修复前结论方向完全颠倒（in/out 密度互换）——不手验极端轮则假结论入库 |
