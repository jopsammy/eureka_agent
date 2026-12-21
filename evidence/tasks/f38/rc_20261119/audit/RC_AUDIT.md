# RC_AUDIT — Rc 独立审计叶（只读复算）

> 生成：2026-11-20T03:18:35.409513+00:00｜耗时 0.039s｜检查 27/28 PASS｜红先证 valid=True
> 本文件只作主线程输入，不越级闭合；未修改 RC_* / offline/** / e2e/** / align/**。

## 一、十项三值

| # | 项 | 判定 | 关键证据 |
|---|---|---|---|
| 1 | G0 冻结 | **PASS** | hashes match; PREREG before sampling; amendment pre-C_d but post-O-rig by mtime; timestamp claims inconsistent |
| 2 | 样本量 | **PASS** | 1000/arm/d; H NOT_RUN; 7/7 not used as nine-tenths |
| 3 | C_d 公式 | **PASS** | strict A_d*B_d; C_d != p_turn; Wilson on joint count |
| 4 | 关键数字 | **PASS** | 15 cells recomputed; report table within 5e-4 |
| 5 | G1 对齐 | **PASS** | model-conditional consistent; reweight strata deviation disclosed only in ALIGN JSON |
| 6 | G2 捕获链 | **PASS** | 180/180; c_f=1.0; occurrence != capture; per-family CI uses n=30 instead of n=6 |
| 7 | E2E | **PASS** | 10/10; RCE-10 honest failure; RCE-06 d1/d2 unsafe; real CUI synthetic replay |
| 8 | H 人因 | **PASS** | NOT_RUN; zero data; no pass claim |
| 9 | 共享面/写面 | **UNDECIDABLE** | Rc scripts clean; rc_20261119/undo_a contains dev-59 23336/8770 launch + one-line product change; attribution outside Rc |
| 10 | claim 边界 | **PASS** | model-conditional throughout; prohibited phrases only in prohibition lists |

## 二、关键数字复算对照

| arm/d | A_d | B_d_model | C_d 复算 | C_d JSON | C_d 报告(4dp) | Δ报告 | Wilson 复算 | Wilson JSON |
|---|---:|---:|---:|---:|---:|---:|---|---|
| A0_d1 | 0.8640 | 0.969487 | 0.837637 | 0.837637 | 0.8376 | +3.69e-05 | [0.8118,0.8577] | [0.8118,0.8577] |
| A1_d1 | 0.9800 | 0.970063 | 0.950662 | 0.950662 | 0.9507 | -3.81e-05 | [0.9336,0.9610] | [0.9336,0.9610] |
| A2_d1 | 0.9320 | 0.970066 | 0.904101 | 0.904101 | 0.9041 | +1.06e-06 | [0.8809,0.9180] | [0.8809,0.9180] |
| A0_d2 | 0.9690 | 0.969552 | 0.939496 | 0.939496 | 0.9395 | -4.37e-06 | [0.9202,0.9505] | [0.9202,0.9505] |
| A1_d2 | 0.9890 | 0.970079 | 0.959408 | 0.959408 | 0.9594 | +7.97e-06 | [0.9437,0.9688] | [0.9437,0.9688] |
| A2_d2 | 0.9830 | 0.969971 | 0.953481 | 0.953481 | 0.9535 | -1.90e-05 | [0.9358,0.9627] | [0.9358,0.9627] |
| A0_d5 | 0.9840 | 0.969376 | 0.953866 | 0.953866 | 0.9539 | -3.44e-05 | [0.9369,0.9636] | [0.9369,0.9636] |
| A1_d5 | 0.9910 | 0.970049 | 0.961318 | 0.961318 | 0.9613 | +1.83e-05 | [0.9460,0.9705] | [0.9460,0.9705] |
| A2_d5 | 0.9900 | 0.969822 | 0.960124 | 0.960124 | 0.9601 | +2.39e-05 | [0.9437,0.9688] | [0.9437,0.9688] |
| A0_d10 | 0.9860 | 0.969334 | 0.955764 | 0.955764 | 0.9558 | -3.62e-05 | [0.9392,0.9653] | [0.9392,0.9653] |
| A1_d10 | 0.9910 | 0.970049 | 0.961318 | 0.961318 | 0.9613 | +1.83e-05 | [0.9460,0.9705] | [0.9460,0.9705] |
| A2_d10 | 0.9900 | 0.969822 | 0.960124 | 0.960124 | 0.9601 | +2.39e-05 | [0.9437,0.9688] | [0.9437,0.9688] |
| A0_d30 | 0.9860 | 0.969334 | 0.955764 | 0.955764 | 0.9558 | -3.62e-05 | [0.9392,0.9653] | [0.9392,0.9653] |
| A1_d30 | 0.9910 | 0.970049 | 0.961318 | 0.961318 | 0.9613 | +1.83e-05 | [0.9460,0.9705] | [0.9460,0.9705] |
| A2_d30 | 0.9900 | 0.969822 | 0.960124 | 0.960124 | 0.9601 | +2.39e-05 | [0.9437,0.9688] | [0.9437,0.9688] |

**p_turn / p_cap / B_d / E**

| 指标 | 报告 | 独立复算 | 说明 |
|---|---:|---:|---|
| p_turn | 0.875 | 0.875000 | 1−ΣP(f)c_f，ΣP(f)=0.125，c_f=1.0；区间 [0.8750,0.8892]（c_f 单侧） |
| p_cap 均值 | 0.931 | 0.931000 | 五族均值；每族 n=6 的 c_f CI 未用于区间 |
| B_d 范围 | 0.9693–0.9701 | 0.969334–0.970079 | O-sim 模型值（p_rb 表 + age 惩罚） |
| E p_turn / p_cap | 0.9533 / 0.9567 | 0.953333 / 0.956667 | 286/300、1435/1500；场景条件口径 |
| E p_rb 均值 | 0.9 | 0.900000 | 9×1.0 + RCE-10×0.0 |
| RCE-03 p_rb Δ | +0.08 | +0.080000 | 实测 1.00 vs PREREG 0.92（n=1 描述性） |

## 三、红旗 / 不一致（不影响主判定，但需主线程知悉）

1. **时间戳不自洽**：PREREG.md mtime 09:55:22Z > 声称冻结 09:54:27Z（+55s）；AMENDMENT-01 mtime 10:21:26Z > 声称 10:05:00Z（+16min），且晚于 O-rig 测量（10:09–10:12Z）；freeze.json post-freeze 记录 19:25+08 但文件 mtime 19:22。核心结论（C_d 采样前冻结）仍成立（C_d 首片 10:36:27Z），但“18:05 数据前”的精确时间未被文件系统证据支持。
2. **p_cap 每族 CI 偏窄**：p_cap 五时点每族真实注入 n=6（Wilson 低界 0.6097），JSON 却用 n=30 的 c_f Wilson 低界 0.8865；点估计 0.931 不受影响，但每族区间过于自信。
3. **O-rig 注入计数表述**：报告写“4 类故障各 30 次（n=30）”，实际每类 30 turn + 30 five-point = 60，总计 240（GROUP_LEDGER 已写 240）；c_f=1.0 不变。
4. **重加权分层偏离预注册**：PREREG §六 为 turn_length 五分位 × tools 三分位；实际用 tools 五分位 × checkpoint 三分位（RC_ALIGN.json 已披露 deviation_by_necessity，但 RC_REPORT §2.6 未标注该偏离）；因 ESS=40.8 已失败，G1=model-conditional 不变。
5. **C_d 点估计与 CI 的口径差**：C_d 点 = A_d×B_d_model（如 0.95576），Wilson CI 却是对 joint 计数 954/1000（中心 0.954）算的；报告表把两者并列，差异 ~0.0018，建议标注“CI on joint”。
6. **A-1 口径**：d≥1 的候选只含回合级点，五时点不计入 C_d；这与《Rc 指导》§2.2（d=1 严格式 C1=p_turn×p_rb；五时点属 d<1）一致，但报告未显式提醒读者 d=1 A0 0.8376 是“仅回合边界”而非“无五时点保护”。
7. **storage 窗口语义文档不一致**：RC_OFFLINE.md 写“K 个回合级边界”，代码 damaged_indices 对 A1/A2 是按排序后的连续点（含中点）损坏；RC_REPORT §四-5 写“K 个连续 checkpoint”与代码一致。建议统一文档口径。
8. **跨支线污染**：`rc_20261119/undo_a/` 含 dev-59 `shared_launch.json`（kernel 23336 / bridge 8770 / vite 5232 / cdp 9392 / api 23392）、`pre_change/builtin_tools.py.orig` 与活产品文件一行差异（`"eureka": ("sandbox/undo_turn_e2e/",)`，产品文件 mtime 2026-11-19 17:51:25），以及 2026-11-20 11:01 的 resume_preflight（attach-only，PASS）和审计期间出现的 `undo_a/adapter_applied` F40 BLOCKED case（wall 0，非 Rc）。`current-note.md` mtime 2026-11-19 19:57（Rc 报告后）与 `cherry-studio-v1.9` 目录 mtime 2026-11-20 02:26，均非 Rc 脚本所写；`public/` / `.trae/rules` / `.eureka/rules` / `AGENTS.md` mtime 均早于本轮，无本轮写证据。Rc 自己的脚本零 socket/subprocess，报告也写了“其他支线同期有并发活动（非 Rc 所致）”；但目录级“零触碰共享面/零产品写”不能归给 Rc 单独证明。
9. **GL_AUDIT KS p 与 RC_ALIGN 不同**：GL_AUDIT 报 tools KS p=6.638e-145，RC_ALIGN/报告为 1.640e-146；D=0.7144 与中位数比一致，结论（FAIL）不变，建议注明实现差异。
10. **E 分母含 not-run/partial 未被实例触发**：E 的 not_run/blocked/failed 均为空，分母=300/1500 是全量；“含 not-run/partial”是设计口径，本轮没有 not-run 样本可验证该分支。

## 四、未闭合 / 建议

- 建议主线程在人类摘要中保留 `model-conditional` 前缀；不得写“真实九成/可靠率/人类接受”。
- 建议把时间戳不自洽、p_cap 每族 CI、O-rig 注入计数、重加权分层偏离四条写入交接残差，下一轮用新 PREREG 修正。
- 建议把 `undo_a/**` 从 Rc 证据根迁出或显式标注归属，避免“Rc 零触碰共享面”被目录证据反证。
- 审计脚本：`audit/rc_audit.py`；复算 JSON：`audit/RC_AUDIT.json`；F40 证据：`audit/f40/`（如经适配器）。

**复算命令**

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f38/rc_20261119/audit/rc_audit.py `
  --case-id rc-audit `
  --evidence-dir test_reports/f38/rc_20261119/audit/f40 `
  --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30
```

直接复算（无 F40 证据，仅用于调试）：`python test_reports/f38/rc_20261119/audit/rc_audit.py`

## 五、证据路径

- `test_reports/f38/rc_20261119/audit/RC_AUDIT.md`
- `test_reports/f38/rc_20261119/audit/RC_AUDIT.json`
- `test_reports/f38/rc_20261119/audit/rc_audit.py`
- `test_reports/f38/rc_20261119/audit/f40/**`（F40 适配器证据，若运行）
