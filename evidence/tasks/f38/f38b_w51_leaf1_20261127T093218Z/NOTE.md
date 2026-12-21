# W51 叶1 独立验证 NOTE — crash_model_v3 解耦崩溃模型

- **run_id**: `f38b_w51_leaf1_20261127T093218Z`
- **角色**: W51 叶1（独立验证器 / verifier；只读基线 + 仅写自有证据目录）
- **证据目录（绝对路径）**: `D:\eureka_agent\test_reports\f38\f38b_w51_leaf1_20261127T093218Z\`
- **被测模型（只读，未修改）**: `D:\eureka_agent\modules\模块14_崔判官系统\bench\f38b\v2\crash_model_v3.py`
  - sha256 = `7c6f653dd2cd0925df2ab5c27abfb5adacec90cb3e8963370ee253da1702329c`
- **参照 v2**: `...\v2\crash_model.py`（sha256 记录于 verify_v3.json）
- **对照组级 JSON（仅取 `n` 字段用于 check4 对账）**: `test_reports\f38\f38b_w51_group_20261127T092923Z\w51_results.json`
- **task_id 自报**: **当前不可判定**（进程环境未暴露 `ses_...`；须由拉起方从 task 工具结果逐字捕获 `ses_...` 后回填台账）

---

## 一、工程过程（已完成哪些 check，以什么顺序）

所有检查均**从真实 S3 trace 重算**（`trace_source.load_w40b(base,'S3')` → `Session.features()`），未读组级 JSON 的结论；唯一读组级 JSON 之处 = check4 的 `n` 字段。

1. **基线载入**：S3 = 3 sessions / 10 working windows / **19 features**；对模型与 v2 文件做 sha256 只读指纹。
2. **C1 ρ=1 精确复现 v2**：
   - 全 19 features × tier∈{low,medium,high} = 57 个 (feature,tier) 对，`max|hazard_v3(f,tier,1.0) − crash_model.hazard(f,tier)|`；
   - 相同 seed 抽样（seed 0..9，3 sessions × 3 tiers × 10 seeds = 90 对），比对 `generate_crashes_v3(ρ=1)` 与 v2 `generate_crashes` 的 `y_phys` seq 列表。
3. **C2 ρ=0 解耦**：池化 S3 的 `q=hazard_v3(f,'high',0)` 与 `v=bytes 归一值`（bytes-arm `v_at`，即 bytes/会话均值；并附 `bytes_norm` 次口径），算 Pearson 与置换检验（n_perm=5000，固定 seed=20261127，双侧 p）。
4. **C3 稀疏 / Y 分离**：对每个 (tier,ρ)（3×5=15）报每步平均 hazard、抽样后的灾点步数/总步数经验崩溃率、以及 Y_phys 与 Y_proxy 的对称差大小（含 seed0 与全 60 seeds 聚合）。
5. **C4 事件数对账**：以组级相同采样法（n_seeds=60，`risk_conditioned`，`generate_crashes_v3`）重算每个 (S3,tier,ρ) 的 `y_phys` 事件总数，与组级 JSON 对应 cell `n` 比对（diff）。
6. **落盘**：`verify_v3.json`（结构完整），并本 NOTE。

代码级时间墙：worker daemon 线程 + `join(timeout=DEADLINE_S=120s)`；固定种子；实测 elapsed ≈ **0.38s**，wall_ok=True。

---

## 二、交接状态（三值）

- **C1 ρ=1 精确复现**：**已闭合**（PASS）
- **C2 ρ=0 解耦（不显著）**：**已闭合**（PASS）
- **C3 事件稀疏 / Y 分离**：**已闭合**（PASS）
- **C4 事件数对账**：**已闭合**（PASS）
- **整体**：**已闭合（全 PASS，器械自检成立，无未闭合项）**

> 未闭合项：无（本叶范围）。四锚读取：本叶任务未下发任务级四锚（spec/topology/tasks/checklist 由 W51 group lead 持有）；输入基线 = 被测模型文件 + 参照 v2 + trace loader + 组级 JSON `n` 字段，均已按上文读取。

---

## 三、最终结果（关键数字；结论仅 PASS/FAIL/UNDECIDABLE）

| Check | 结论 | 关键数字 |
|---|---|---|
| **C1** ρ=1 复现 v2 | **PASS** | `max\|Δhazard\| = 0.0`（tol 1e-12，57 对）；90 对 crash 抽样 `y_phys` seq 列表全等，`crash_draw_equal=True` |
| **C2** ρ=0 解耦 | **PASS** | Pearson(q,v_bytes) = **0.107184**（n=19；次口径 bytes_norm r=0.118962）；置换 p = **0.6757**（n_perm=5000, seed=20261127）→ **NOT_SIGNIFICANT**（p>0.05） |
| **C3** 稀疏 / Y 分离 | **PASS** | 全部 15 (tier,ρ) 经验崩溃率 ∈ [0.228, 0.356]（均 <1 且远小于 1），与 mean hazard 同量级；全 seeds 聚合对称差 `\|Y_phys Δ Y_proxy\|` ∈ [260, 488]，**均 >0**（二者不同）。注：个别 cell 的 seed0 单跑对称差可为 0（小样本巧合），聚合后恒 >0 |
| **C4** 事件数对账 | **PASS** | 15/15 cell `diff = my_n − group_n = 0`；组内各 (tier,ρ) 的 `n` 跨 arm/k/d 一致 |

**全 15 (tier,ρ) 事件数（my_n = group_n，diff=0）**：
low ρ=0/.25/.5/.75/1 → 406/363/335/295/260；medium → 376/361/344/328/319；high → 282/289/288/298/298。

**整体结论：PASS**（四项全 PASS；器械自检成立；未触发模型 bug 判定）。

### 诚实边界
- 该验证为**模型内（model-conditional）器械复算**，不推真实世界、不构成产品可用/causal 结论、不写产品红绿。
- C2 的 `v` 归一采用与组级 leakage 一致的 bytes-arm（bytes/会话均值）；`bytes_norm` 次口径亦不显著（r=0.119），结论稳健。
- C3 的对称差为「Y_phys（Bernoulli 抽样）与 Y_proxy（risk_score≥阈值）两集合之差」；聚合 >0 即证明二者结构不同。

### 复算命令
```
cd D:\eureka_agent; $env:PYTHONIOENCODING="utf-8"; python "D:\eureka_agent\test_reports\f38\f38b_w51_leaf1_20261127T093218Z\verify_v3.py"
```

---

## 四、三项纪律召回记录（本节点）

- **① 翁法罗斯之环 M4-ringofamphoreus**：我是 W51 **叶1**，节点=执行/验证，执行「叶最小可验收单元：只读基线 + 自有证据目录」，产物=`verify_v3.py`/`verify_v3.json`/本 NOTE，证据落点=上述证据目录。
- **② 石心十人 TSL cross-branch-coordination**：角色=叶/受影响面（只读共享面）；未触发跨线协商（不改编对方设计/计划/数据、不产生共享面约束、不碰 shared 核/桥/Cherry/端口）；产物=本只读验证，证据同上。
- **③ lelouch G0-zero-mask-meta-discipline-ritual**：角色=叶（上级指定），按 `references/leaf.md` 执行闭合与自建产物独立核对；产物=独立验证结论，证据同上。

> 写面声明：仅在本 run 证据目录内写 `verify_v3.py` / `verify_v3.json` / `NOTE.md`；未修改 bench 代码、未写 execution/、未碰 shared 核/桥/Cherry/端口。
