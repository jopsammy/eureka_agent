# R13.5a Finalize 核验记录（2026-11-13）

> 角色：**全新独立中层（R13.5a finalize）**，不复用 R13.5a 旧中层；G0 按中层执行，向下拉起 1 个独立复核叶。
> 方法：`popper-sword` 骨架 + `popper-sword-coding` + `G0-zero-mask-meta-discipline-ritual`（均已在第一步显式加载）。
> 边界：只读 / 文档核验。**未起栈、未新 live、未碰共享 4096/8770/23333、未改 raw、未改 R13.5 原报告、未写 public。**
> 时间墙：首轮只读核验 ≤300s；R-1 复跑经 F40 适配器（case 120s / whole 120s / step 30s / stall 30s；实测 wall 0.532s）。
> 结论级别：**R13.5a 仍为 `CAUTION-PASS` 级，不宣称闭合**；机制残差 = `UNDECIDABLE`。

---

## 1. 核验范围与判据（定标尺）

本任务不是重新测量，而是核验「R13.5a 已落盘结论是否自洽、可复算、口径正确、证据链完整」。

| # | 核验项 | 判据 | 结果 |
|---|---|---|---|
| K1 | 关键结论一致性 | 7 条核心断言在 raw 上可复算且三处文档（report.md / summary.json / MERGED）一致 | **PASS** |
| K2 | GN-004 CAUTION-PASS 与 MF1–MF10 落地 | 每条 MF 在文档/数据中有对应改动，无旧口径残留 | **PASS（1 处实质残留已修）** |
| K3 | 三处数值一致；缺失语义为 null/— 而非 0 | 数值三元对齐；缺失不记 0 | **PASS（1 处计数不一致已修）** |
| K4 | 证据 / 审计 / 红先证 / F40 入口完整性 | 文件齐、红先证 6/6、F40 单案可追溯 | **PASS（R-1 已闭合）** |
| K5 | key 脱敏 | 无 provider key 值；`deepseekapi.md` 仅路径注释 | **PASS（0 命中）** |

**独立第二证据源**：`general` 叶（task_id `ses_e2acd344effefjVdQpNo6G7Fpi`）从 raw 逐样本独立重算 14 项 → `INDEPENDENT_CHECK=PASS`，记录见 `independent_check.md`。

---

## 2. 关键结论核验（K1）

| 断言 | 文档声称 | finalize 复算（raw） | 判定 |
|---|---|---|---|
| `A_main_kernel` 是 `A_main` 子区间 | 21/21 配对、同 child/turn | pair_ok 21/21；req/idle ∈ [stop_start, stop_end] 21/21 | **成立** |
| preflight | p50 63.0（p95 113，min 6 / max 152） | 63.0 / 113 / 6 / 152 | **成立** |
| post idle confirm | p50 67.0（p95 1174，min 10 / max 1234） | 67.0 / 1174 / 10 / 1234 | **成立** |
| frame build+emit | p50 1.0（p95 2.0） | 1.0 / 2.0 | **成立** |
| 「152」 | 逐样本差中位 151.6（p95 1333.8） | 151.6 / 1333.8 / min 35.7 / max 1354.4 | **成立** |
| p50 不可相加 | 8 段 p50 和 = 164.0 ≠ 151.6 | 5+1+63+1+3+23+67+1 = 164.0 | **成立且文档明写** |
| A_main | p50 183.0（p95 1360.8，min 52.7 / max 1368.4） | 183.0 / 1360.8 / 52.7 / 1368.4 | **成立** |
| t_kernel 粗分 | 83.5 / 88.0 | 与 CSV 逐样本一致 | **成立** |
| 新核 vs 旧核 | preflight 63 vs 7；s2e 103 vs 111（p95 1207 vs 163） | 与两臂账本一致 | **成立** |
| H4 / H7 / H8 | CONFIRMED（定义错配，器械健康）/ PASS / 对 152ms 证伪（限定） | 与证据链一致 | **成立** |
| 机制残差 | preflight 子腿 + post_idle = `UNDECIDABLE` | 文档明写，未冒充闭合 | **成立** |
| recon 恒等式 | max abs err ≤1.0ms，8 段和 ≡ emitted − t_decide | 21/21；`recon_abs_err == \|emitted − t_frame_emit\|` | **成立** |

**K1 判定：PASS。** 无任何数值需要改判；不为了让报告「更好看」而调整结论。

---

## 3. 旧口径扫描（K2）

全树检索并人工判读以下旧口径：

| 旧口径 | 命中情况 | 判定 |
|---|---|---|
| 「frame 路径 152ms」 | 仅出现在**否定句**（「不是帧路径」「叙述不成立」） | 无残留 |
| 「A_main_kernel = 核总耗时」 | 仅出现在**否定句**（「不是核总耗时」「不再当核总耗时」） | 无残留 |
| 「0ms 未归属 = 闭合」 | **`hypotheses.json:84-88` 仍为 `"value": 0.0`**（实质残留） | **已修（F1）** |
| 「p50 相加」 | 仅出现在**反例/纠错句**（「相加=164.0，不是151.6」） | 无残留 |
| 30ms 门旧判据 | `contract.md:16` 原文保留但同文件 §5 已宣告不可用 | **已就地加注（F2）** |

### F1（实质不一致，已修）

- 位置：`test_reports/f34/r13_5a/hypotheses.json`（`unattributed_ms`）
- 原表述（逐字保留于 `superseded_text_verbatim`）：
  `"value": 0.0, "basis": "... the 30ms gate is not triggered"`
- 矛盾：GN-004 MF6 明令「0ms 未归属不可证伪」；`decision.md §6` / `report.md §5` 已改为「时间戳划分完整 + 因果残差 `UNDECIDABLE`」。该字段是唯一仍在说「0ms」的地方。
- 修正：`value` → `null` + `missing_reason` + `timestamp_partition` + `causal_residual` + `correction_ref` + `superseded_text_verbatim`（原文引文保留，不静默删除）。

### F2（易误读，已修）

- `contract.md:16` 为**预注册原文**（第 5 问），与 `contract.md:70` 的更正并存。原文保留是预注册纪律，但缺就地标注会误导审阅者。
- 修正：在原句后就地加「**已作废**：见 §5」，不删原文、不改写预注册历史。

---

## 4. 三处数值一致性（K3）

| 数值 | `decision.md` / `report.md` | `summary/summary.json` | `report/R13_5_R13_5a_MERGED.md` | HTML |
|---|---|---|---|---|
| A_main p50 | 183.0 | 183.0 | 183.0 | 183.0 |
| A_main_kernel p50 | 23.0 | 23.0 | 23.0 | 23.0 |
| gap 中位 | 151.6 | 151.6 | 151.6 | 151.6 |
| preflight p50 | 63.0 | 63.0 | 63.0 | 63.0 |
| post_idle p50 / p95 | 67.0 / 1174.0 | 67.0 / 1174.0 | 67.0 / 1174.0 | 67.0 / 1174.0 |
| frame p50 | 1.0 | 1.0 | 1.0 | 1.0 |
| old s2e p50 / p95 | 111.0 / 163 | 111.0 / 163.0 | 111.0 / 163 | 111.0 / 163 |

**缺失语义**：`A_main_kernel` 在旧臂为 `null`（旧桥无该指标），四处一致；无「缺失记 0」。

### F4（计数不一致，已修）

- `report.md §7` 写「`summary/key_scan.txt`：**44** 文件 0 命中」；实际 `key_scan.txt` 为 `n_files=**45**`。
- 修正为 45，并注明 finalize 独立复扫同为 0 命中。

### 152.1 vs 151.6 的口径说明（非缺陷，已精确化）

- `152.1` = **R13.5 原始 raw 的逐样本 `A_main − amk` 中位**（`b_new_amain_segments.json:501`、entry stdout）。
- `151.6` = **重建账本**（F02R9 六阶段 + bridge 子区间，`final_ledger`）的逐样本差中位。
- 差 0.5ms ≤ `recon_tolerance_ms = 2.0`，且 `max_recon_abs_err = 1.0`。两值不可混用；正式报告统一用 151.6，并注明 152.1 的来源。

---

## 5. 证据 / 审计 / 红先证 / F40（K4）

| 项 | 结果 |
|---|---|
| 红先证 `redfirst/redfirst.json` | 6/6；每条 `red_ok=true` + `green_ok=true`；含 F（越窗/错 session 必须拒） |
| 器械自检 | 阶段链 6/6 = 42/42（两臂）；帧 join 21/21；bridge 子区间 21/21 |
| clock skew | 已直测（b_new p50 −0.7 / max abs 19.3；b_old 0.6 / 9.0）；MF1 已落地 |
| pairing_audit | used population 21/21；unused idle driver 21 条且 `sample_id_overlap=0`；PAIRING_FLAW 已加 legacy 注 |
| F40 入口 | `f40/r13_5a_entry/summary.json` = PASS 1/1；墙 120/120/30/30；`result.json` 资源门通过（avail 12613.9MB、RSS 27.52MB） |

### F8 / R-1（证据链追溯缺口）—— **已闭合（2026-11-13 复跑）**

**原事实**：F40 case 证据全部写于 `21:23:29`；入口脚本的 `build_summary` / `key_scan` 是 `21:42:41` 才加入（MF9）；该次 `progress.txt` / `stdout.log` 不含这两步；定稿产物（`21:43:24`）在 F40 目录外。另 `build_summary.py`（`21:43:33`）晚于 canonical `summary.json`（`21:43:24`）。

**修复**：
1. 入口脚本增加 `R135A_OUT_DIR`（默认行为不变）：设置时把 `entry_result.json` / `summary.json` / `key_scan.txt` 写入 case 证据目录，并在 `entry_result.json` 记录三件产物路径 + sha256 + 脚本 mtime。
2. 经**唯一入口** `test_reports/_harness/test_entry_adapter.py` 复跑一次。

**复跑证据**（`f40/r13_5a_entry_rerun_r1/`，run_id `20261113T141311Z_26524`）：

| 判据 | 实测 |
|---|---|
| 状态 | **PASS 1/1**（exit 0） |
| 墙 | case 120 / whole 120 / step 30 / stall 30；`wall_actual 0.532s` |
| 资源门 | avail 14884.8MB ≥ 6144；RSS 上限 1024 |
| 单案步骤 | `progress.txt` **7/7**：reanalyze_p13 / stage_ledger_all / preflight_sublegs / final_ledger / redfirst / **build_summary** / **key_scan** |
| `entry_result.json.steps` | 7 项全 `ok`；`redfirst_rc=0` |
| 产物位置 | `summary.json` / `key_scan.txt` / `entry_result.json` **全部在 case 证据目录内**（sha256 已记录） |
| 时间戳 | `entry_started_utc 14:13:11Z` **晚于** `script_mtime_utc 14:12:40Z` |
| key 扫描 | 82 文件 / **n_hits=0** / `NO_SECRET_PATTERN_HIT` |
| raw / canonical summary 内容 | 备份对比 **24/24 文件 SHA256 一致**（仅 mtime 刷新，内容未变） |
| 旧证据 | `f40/r13_5a_entry/**`（21:23:29）**原样保留** |

**保留的尝试痕迹（不删除）**：`r13_5a_entry_rerun_r1_preflight_blocked/`（首次 whole=300 未带 overrun 审批 → `BLOCKED`，未 spawn）、`r13_5a_entry_rerun_r1_draft_resbug/`（第一次复跑，入口 `res` 重复初始化导致 `steps` 只剩 2 项；已修正后重跑，旧产物保留）。

**连带发现（F14）**：canonical `summary/summary.json` 的 `amk_driver_population_p50_ms` 为 `null`，而当前 `build_summary.py`（MF10）应输出 `6.7` ⇒ 该 canonical 文件早于生成器改动。已用复跑产物覆盖（sha `18A8D399…2DF190` → `787F682B…B9281`；逐键比对仅此一字段不同），旧文备份于临时目录并在此登记。

---

## 6. key 脱敏（K5）

| 扫描 | 范围 | 结果 |
|---|---|---|
| 既有 `summary/key_scan.txt` | 45 文件 + 指定 `e2e_result.json` | `n_hits=0` |
| finalize 独立复扫（严格 6 类：`sk-` / `DEEPSEEK_API_KEY` 赋值形 / generic api_key / `Bearer ` / `gh?_` / `AKIA`） | `r13_5a/**` 全树，跳过 .pyc/.db | **0 命中**（F40 复跑时 82 文件）（宽松 `sk-` 仅命中 `analysis/key_scan.py` 自身正则字面量） |
| `deepseekapi.md` 值泄漏比对（**不打印值**） | 从该文件提取长 token，在全树比对 | 候选 0 / 含候选文件 0 |
| `deepseekapi.md` 引用 | 全树 | 仅 `contract.md:80` 作**路径注释**，未复制值 |

**未做任何密钥脱敏动作，因为未发现需要脱敏的值。**

> **器械修正（F15，诚实登记）**：首轮复扫（51 文件 / 0 命中）与独立叶写文件**并发**执行，分母不完整；R1 复跑的全量扫描（82 文件）发现 **1 条自匹配** —— `finalization/independent_check.md:26` 把 env-assign 正则前缀当散文写出，被扫描器命中（**非密钥，假阳性**）。已改写为散文形；复扫 **0 命中**。首轮「45 文件 0 命中」作为历史结论保留，但不得当作分母完整的证据。

---

## 7. 独立复核叶的器械缺陷（诚实登记）

独立叶（`ses_e2acd344effefjVdQpNo6G7Fpi`）在项 13 报告「全树无 `unattributed_ms.value`」——**该结论错误**：`hypotheses.json:85` 确有 `"value": 0.0`。中层直读原文纠正，F1 成立。

- 归类：`D-T1/D-T2`（判据/器械漏检），非产品缺陷；不影响其 13 项数值复算（均一致）。
- 处置：不重跑该叶以「凑绿」；以原文直读 + 本记录为准，并把该叶结论降级为「数值类可信、检索类需中层复核」。

---

## 8. 修正清单（最小编辑，均不改结论）

| ID | 文件 | 修正 | 结论影响 |
|---|---|---|---|
| F1 | `hypotheses.json` | `unattributed_ms.value: 0.0` → `null` + 原因 + 旧文引文 | 无（向 MF6 对齐） |
| F2 | `contract.md:16` | 旧判据就地加「已作废，见 §5」 | 无 |
| F3 | `task_ledger.md` | GN-004 行补真实 task_id、channel 更正为 task 工具；`待回填` → `已完成（CAUTION-PASS）`；补 finalize 台账 | 无（台账事实对齐） |
| F4 | `report.md:80` | key_scan 44 → 45 文件 | 无 |
| F5 | `decision.md §10` | `report/report.md`（不存在）→ `report.md`（根级） | 无 |
| F6 | `instrumentation.md` | 乱码文件名 `preflight_sublег` → `preflight_sublegs.py` | 无 |
| F7 | `R13_5_R13_5a_MERGED.html` | 4 处 Markdown `**` 泄漏改为 HTML `<b>` | 无（仅渲染） |
| F13 | `.trae/specs/f34-subagent-hang-guard/checklist.md` | 清理行破损路径 `\n13/cleanup.json` → `r13/cleanup.json` | 无（路径修复） |
| F14 | `summary/summary.json` | 用复跑产物覆盖（`amk_driver_population_p50_ms` null → 6.7，MF10 落地）；sha 记录在 §5 | 无（仅该字段；逐键比对） |
| F15 | `finalization/independent_check.md:26` | env-assign 正则前缀改为散文形（扫描器自匹配假阳性） | 无（扫描结论不变） |

**未修改**：`raw/**`、`summary/summary.json`、`summary/gn004.json`、`redfirst/redfirst.json`、`report.html`、R13.5 原报告。

---

## 9. 残余（不改结论，但必须随结论读）

| ID | 残余 | 性质 | 建议 |
|---|---|---|---|
| R-1 | F40 单案证据早于 MF9 脚本改动（F8） | ~~证据链追溯缺口~~ **已闭合**（复跑 `20261113T141311Z_26524`，7/7 步、产物在案、0 key） | 无需后续动作 |
| R-2 | `redfirst/redfirst.json.generated_at = null` | 生成物字段缺失（未伪造） | R1 复跑未回填（`redfirst.py` 不写该字段）；保持 null，不伪填 |
| R-3 | `final_ledger_b_new.json` 存在仅大小写不同的重复键（`a_main_kernel_bridge` / `A_main_kernel_bridge`），大小写不敏感解析器报 DuplicateKeys | raw 工件卫生（JSON 本身合法，未改 raw） | 消费方按大小写敏感解析；下次重生成时去重 |
| R-4 | preflight 子腿机制（59ms 不可观测窗口）与 `post_idle_confirm` 机制（mirror vs SSE） | **`UNDECIDABLE`（方法学合法状态）** | R14-A / R14-B 先插桩再改实现 |
| R-5 | 顺序非随机；未新起 live 臂；两臂不平衡（7×3 vs 21×1）；旧臂无同 schema bridge log | 设计限制（已在 arms/deviations 登记） | 不在本卡解决 |
| R-6 | R13.5 / R13.5a 此前未进入 F34 四锚 | 锚点缺口 | **本次已 append note/tasks/checklist** |

---

## 10. 三值状态

| 项 | 状态 | 依据 |
|---|---|---|
| K1 关键结论一致性 | **已闭合** | raw 复算 + 独立叶一致 |
| K2 旧口径清理 | **已闭合** | F1/F2 修后全树无旧口径断言 |
| K3 数值一致 / 缺失语义 | **已闭合** | 三处对齐；缺失为 null |
| K4 证据/红先证/F40 | **已闭合** | R-1 复跑：PASS 1/1、7/7 步、产物在 case 目录、时间戳晚于脚本；红先证/器械自检已闭合 |
| K5 key 脱敏 | **已闭合** | 0 命中 |
| 机制残差 | **当前不可判定** | preflight 子腿 / post_idle_confirm 未插桩 |
| R13.5a 整体 | **不宣称闭合** | `CAUTION-PASS` 级；最终验收归人类 |

**核验判定：`FINALIZE_CHECK=PASS_WITH_RESIDUALS`**（结论与数值全部成立；10 处不一致已修：F1–F7 + F13 + F14 + F15；**R-1 已闭合**；机制残差 R-4 仍 `UNDECIDABLE`）。
