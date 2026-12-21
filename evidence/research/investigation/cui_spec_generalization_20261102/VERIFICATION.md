# VERIFICATION · GL-SPEC-GEN 独立复算记录

> 归属：GL-SPEC-GEN｜性质：**复算证据，不构成闭合**｜日期：2026-11-02
> 目的：本 lead 在汇总前**亲自重跑**各层脚本，不采信 subagent 自报。以下为命令与关键输出。

---

## 1. M1 风险本体

```powershell
python -u _bench\a_features.py
python -u _bench\b_bash_parse.py
python -u _bench\c_degrade.py
```

| 脚本 | 输出 | 判定 |
|---|---|---|
| `a_features.py` | `OK`（含 RED/GREEN 与 iterations） | 复现 |
| `b_bash_parse.py` | `OK`；`samples=20 red=8 green=12 variants=10`；V1–V14 全命中 | 复现 |
| `c_degrade.py` | `OK`；缺失矩阵/三值有序 | 复现 |

---

## 2. M2 在线校准

```powershell
python -u _bench\cal_a.py
python -u _bench\drift_b.py
python -u _bench\decision_c.py
```

| 脚本 | 关键输出 | 判定 |
|---|---|---|
| `cal_a.py` | `status ok wall 23.956 iters 92000` | 复现 |
| `drift_b.py` | `status ok wall 111.605 iters 5277373 selfcheck True`；`red 6/6 green 6/6` | 复现 |
| `decision_c.py` | `p*=3.100000e-04`；`T*=957.963242s rel_err 5.934e-16`；`hawkes ratio 0.528067`；`cascade 0.349593`；RED 8/8、GREEN 8/8 | 复现 |

---

## 3. M3 泛化架构与跨域评估

```powershell
python -u _bench\gen_a.py
python -u _bench\gen_b.py
python -u _bench\gen_c.py
python -u _bench\gen_lead.py
```

| 脚本 | 关键输出 | 判定 |
|---|---|---|
| `gen_a.py` | `red=9 all_red_raised=True`；`green=14 all_green_passed=True`；`schema_fields=67/events=6/matrix_rows=24`；3 runtime 归一化 2/2/2 | 复现 |
| `gen_b.py` | `red=10 all_assert=True`；`green=14 all_pass=True`；`runs=500`；`IG violations={IG1..IG6:0}` | 复现 |
| `gen_c.py` | `samples=21000 cells=35`；`red=11 green=13`；域均 AUROC `{coding .7262, data .7241, ops .7247, writing .7275, unknown .6844}`；`acceptance pass A1–A12` | 复现 |
| `gen_lead.py` | `red=9 green=8`；8 个合并闸全 True | 复现 |

> **R1 修正提醒**：`gen_c` 的 A1–A12 全绿**不等于**泛化已证；R1 用 null 生成器证明 AUROC 0.6984→0.5060。必须按 `TEST_PLAN.md` §1.3 加 null 对照后才可作为验收。

---

## 4. R1 红队

```powershell
python -u _bench\red_lead_probe.py
python -u _bench\red_a.py
python -u _bench\red_b.py
```

| 脚本 | 关键输出 | 判定 |
|---|---|---|
| `red_lead_probe.py` | `selfcheck True`；`P2 mean_real=0.7680 mean_null=0.4970`；`P4 cusum_h4_literal arl0_steps=100.7726`；`cusum_anchored_k0.2p0 arl0=60000` | 复现 |
| `red_a.py` | `status=ok cases=6 red=6/6 green=6/6 self=True`；C1–C6 全过 | 复现 |
| `red_b.py` | `ok=True`；B1–B6 `red=1/1 green=1/1`；`full-cap dangerous SKIP 5`；`gen_b run_guarded calls suggest_density: False` | 复现 |

**关键复现（R1 的 P0 证据）**：
- 满能力宿主下 `E1_newline_abs / E2_newline_cd / E3_exec_builtin / E4_trap_handler / E5_source_noext` = **SKIP**。
- `echo hello` 默认 ctx = `ESCALATE conf=0.318182`（与真删同分）。
- `gen_b` 的 `run_guarded` **未调用** `suggest_density` ⇒ θ 越界路径未被原测试覆盖。
- literal CUSUM @p=3.1e-4 ARL0=**100.77 步**；anchored `k=0.2p0` ARL0=**60000**。

---

## 5. M4 550k

```powershell
python -c "import json; d=json.load(open('raw/m4/550k_build.json',encoding='utf-8')); ..."
```

| 字段 | 值 |
|---|---|
| `status` | `completed` |
| `files_processed` | `550000` |
| `node_rows` | `16657380` |
| `db_size_bytes` | `3277250560`（3.277GB） |
| `peak_rss_mb` | `122.3` |
| `wall_s` | `586.04` |
| `red_green.RED` | `raised_AssertionError=True` |
| `red_green.GREEN` | 全 True |
| `self_check` | 全 True |

---

## 6. 台账校验

- 16 个 `task_id` 均由拉起方从 `task` 工具结果逐字捕获，见 `REPORT.md` §2.3 / `M0_contract.md` §11。
- 未捕获/丢失：**无**。
- 误把 `visible_label` 当 `task_id`：**无**。

---

## 7. 复算结论

| 层 | 复现 | 备注 |
|---|---|---|
| M1 | ✅ | 计数/RED/GREEN 一致 |
| M2 | ✅ | 关键数值一致（p*、T*、Hawkes、cascade） |
| M3 | ✅ | 计数/矩阵一致；**A1 需加 null 对照** |
| R1 | ✅ | 12 新用例 + 4 观测块全复现；P0 缺口成立 |
| M4 | ✅ | 550k completed；**7.6GB 规模必然性被证伪** |

> 复算只证明「脚本可复现其自报数字」，**不证明产品实现满足这些判据**；产品级红先证须在施工期用同一断言重跑。
