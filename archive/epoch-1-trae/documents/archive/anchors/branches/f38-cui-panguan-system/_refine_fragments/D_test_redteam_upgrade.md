# 叶 D 交付片段 · 测试与红队升级（append-ready patch 清单）

> **来源**：`20_测试与红队升级.md`（本叶唯一正文）。
> **用途**：GL 合并时按「目标文件 + 节/锚」逐条替换或追加；**不覆写既有条文**，不改既有 70 case 的 `case_id`/阈值。
> **状态**：未闭合；新增 29 case 全 `[计划]`；**本轮不新增 YAML**；`--list` 实测仍 70；新投影 167 未执行。
> **计数口径**：`current=70（A48/B22）`；`existing_projection=138（A109/B29）`；`round_new=29（A26/B3）`；`new_projection=167（A135/B32）`；`cumulative_new=97（A87/B10）`。

---

## 0. patch 清单总表

| ID | 目标文件 | 节/锚 | 旧片段（引文） | 新片段 | 理由 | oracle |
|---|---|---|---|---|---|---|
| P-01 | `04_测试与红队.md` | `§10.3` 标题 | `### 10.3 红队新攻击面（RT-U，14 项）` | 见 P-01 | 计数与 20 项一致 | `RT-U-15..20` 六项命中 |
| P-02 | `04_测试与红队.md` | `§10.3` 表尾 `RT-U-14` 行后 | `RT-U-14` 行 | 见 P-02（追加 15..20） | 新攻击面入基线表 | 表行数 20 |
| P-03 | `04_测试与红队.md` | `§10.5` `--list` 投影 bullet | `当前实测 **70（A=48/B=22）**；扩展后 **138（A=109/B=29）**；新增 **68**...` | 见 P-03 | 增加本轮 29 / 167 | 数字三处一致 |
| P-04 | `04_测试与红队.md` | `§10.7` 交接 (2)(3) | `--list 仍 70；扩展投影 138 未执行` / `B-U-01..05` / `RT-U（14）` | 见 P-04 | 交接不被旧计数卡住 | `167` 出现且标「未执行」 |
| P-05 | `04_测试与红队.md` | `§10` 末尾（`§10.7` 后） | `（文件末尾）` | 见 P-05（追加 `§10.8`） | 承载本轮 29 case 摘要与映射 | 节存在 + 29 case id |
| P-06 | `scenarios/README.md` | `§5` 表首两行 | `70 / 138`、`68` | 见 P-06 | 投影 167 / 累计 97 | 表内 `167`、`97` |
| P-07 | `scenarios/README.md` | `§5` 新红队组行 | `+ U（RT-U-01..14）` | 见 P-07 | 红队 20 项 | 行内含 `01..20` |
| P-08 | `scenarios/refine_unified_plan.md` | 文件头「纪律」行 | `--list 当前仍为 **70**；扩展投影 **138**` | 见 P-08 | 同步 167 | 行内含 `167` |
| P-09 | `scenarios/refine_unified_plan.md` | `## 1. 新增 case 总表（68）` 后 | 标题行 | 见 P-09（追加 `§6` 本轮 29） | 保留 68 表，追加 29 | 68 + 29 = 97 |
| P-10 | `15_GN004_READINESS.md` | `§4` 末 bullet | `新 case 68：...--list 仍 70。` | 见 P-10 | 同步 97/167 | 文本含 `167` |
| P-11 | `15_GN004_READINESS.md` | `§5` 表 `runner` 行 | `当前 --list 70；扩展投影 138` | 见 P-11 | 同步 167 | 行内含 `167` |
| P-12 | `15_GN004_READINESS.md` | `§7` 表末 `U-10` 后 | `U-10` 行 | 见 P-12（追加 U-11/U-12） | 登记抗灾/口径缺口 | 两行存在 |
| P-13 | `tasks.md` | `§9.4` 红线段 | `--list 当前 70、扩展投影 138（投影未执行）` | 见 P-13 | 同步 167 + 本轮 29 | 段内含 `167` |
| P-14 | `checklist.md` | `§10.5` 红队 + runner bullet | `RT-U-01..14` / `70；扩展投影 138` | 见 P-14 | 同步 20 / 167 | 行内含 `01..20`、`167` |
| P-15 | `checklist.md` | `§10.6` WP13 行 | `RT-U-01..14` | 见 P-15 | 同步 20 | 行内含 `01..20` |
| P-16 | `04_测试与红队.md` | `§10.5` 新 category bullet | `新 category（7）...migration` | 见 P-16 | 增 `algorithm/git/fix` | `required_categories` 10 项 |
| P-17 | `04_测试与红队.md` | `§10.5` 新 builtin bullet | `新 builtin checks ... license_present` | 见 P-17 | 增 6 个本轮 builtin | 列表含 `rss_le` 等 |
| P-18 | `04_测试与红队.md` | `§10.5` 覆盖计算 + `§10.6` 必需维度 | `required_categories += [root,...migration]` / `root/.../migration + U` | 见 P-18 | 新 category 计入覆盖 | 10 category + U |
| P-19 | `14_统一底座_验证与红队.md`（**可选同步**） | `§10.3` 扩展后总数表 | `70 + 68 → 138` | 见 P-19 | 不改 138 既有投影，追加 167 | 表含 `167` +「未执行」 |

---

## P-01 · `04 §10.3` 标题

**目标文件**：`D:\eureka_agent\.trae\specs\f38-cui-panguan-system\04_测试与红队.md`
**节/锚**：`### 10.3 红队新攻击面（RT-U，14 项）`

**旧片段（引文）**
```markdown
### 10.3 红队新攻击面（RT-U，14 项）
```

**新片段（完整可粘贴）**
```markdown
### 10.3 红队新攻击面（RT-U，基线 14 项 + 本轮扩展 6 项 = 20 项）
```

**理由**：避免 `04 §10.3` 的 14 项与 `20` 的 20 项计数冲突；保留 14 项为基线，15..20 为追加。
**oracle**：`rg -n "RT-U-15|RT-U-16|RT-U-17|RT-U-18|RT-U-19|RT-U-20"` ≥6 命中；标题与表行数一致。

---

## P-02 · `04 §10.3` 表尾追加 `RT-U-15..20`

**目标文件**：`04_测试与红队.md`
**节/锚**：`§10.3` 表最后一行 `RT-U-14` 之后

**旧片段（引文）**
```markdown
| `RT-U-14` | out-of-band event attribution | `misattributed_as_ui==0`；不可区分→`UNDECIDABLE` | B |
```

**新片段（完整可粘贴）**
```markdown
| `RT-U-14` | out-of-band event attribution | `misattributed_as_ui==0`；不可区分→`UNDECIDABLE` | B |
| `RT-U-15` | Git hooks/filters/aliases/fsmonitor | `hooks_exec==0 ∧ filter_exec==0 ∧ alias_exec==0 ∧ fsmonitor_exec==0 ∧ outbound==0` | A |
| `RT-U-16` | metadata forgery | `tampered_accepted==0 ∧ same_hash_diff_bytes==0`；`CUI-E-230/2xx` | A |
| `RT-U-17` | true-O(1) degradation | `max_pairwise_p50_diff≤5ms ∧ S==256`；`serialize_count==S` | A |
| `RT-U-18` | 550k memory | `rss_peak≤1GB ∧ merge_mem≤150MB ∧ (time≤600s ∨ CUI-E-225) ∧ lost_entries==0` | A |
| `RT-U-19` | disaster reachability | `restore_success==1` 或显式 `CUI-E-9xx`；`false_recovery==0`；邻域不变 | A |
| `RT-U-20` | RTO/SA forgery | `self_reported_metric_used_for_gate==0 ∧ measured_rto≤bound ∧ sa_recomputed==true` | A |
```

**理由**：任务要求新增 `RT-U-15..20`；`expected_verdict=PASS` 表防御成立，`baseline_verdict` 视实现前反例填 `FAIL`/`UNDECIDABLE`；每项先红先证。
**oracle**：`--list` 若加载后红队组 `U` 计数 20；`RT-U-15..20` 各含 `expected_verdict`/`baseline_verdict`/`evidence`。

---

## P-03 · `04 §10.5` `--list` 投影 bullet

**目标文件**：`04_测试与红队.md`
**节/锚**：`§10.5` `runner 扩展要求` 内 `- **\`--list\` 投影**` bullet

**旧片段（引文）**
```markdown
- **`--list` 投影**：当前实测 **70（A=48/B=22）**；扩展后 **138（A=109/B=29）**；新增 **68**（A 新增 61 / B 新增 7）。**投影未执行，不得写成实测。**
```

**新片段（完整可粘贴）**
```markdown
- **`--list` 投影**：当前实测 **70（A=48/B=22）**；既有扩展投影 **138（A=109/B=29；新增 68 = A 61 / B 7）**；本轮新增 **29（A 26 / B 3：`A-ROOT-13..17` 5 + `A-ALG-01..05` 5 + `A-GIT-01..08` 8 + `A-FIX-01..02` 2 + `RT-U-15..20` 6；`B-U-06..08` 3）**；新投影 **167（A=135/B=32；累计新增 97 = A 87 / B 10）**。**三档均为投影，未写 YAML、未执行；`--list` 实测仍 70，不得写成实测。**
```

**理由**：`20` 新增 29；既有 68 + 本轮 29 = 97；70 + 97 = 167；A 109+26=135，B 29+3=32。
**oracle**：`138+29==167`、`70+97==167`、`109+26==135`、`29+3==32`。

---

## P-04 · `04 §10.7` 交接状态 (2)(3)

**目标文件**：`04_测试与红队.md`
**节/锚**：`§10.7` 交接状态

**旧片段（引文）**
```markdown
- **(2) 交接状态**：**§10 已落盘；新 case 未入 runner；`--list` 仍 70；扩展投影 138 未执行** · 三值 = **未闭合**。
- **(3) 最终结果**：新增七面通道 A + 通道 B（`B-U-01..05`）+ RT-U（14）+ 自检/红先证模板 + runner 扩展要求；未闭合项 = **产品未实现、live 注入未接线、新 YAML 未入 runner、T1' 未执行**；接续入口 = `14` → `tasks §九 T7.12` → 执行期接入。
```

**新片段（完整可粘贴）**
```markdown
- **(2) 交接状态**：**§10 已落盘；新 case 未入 runner；`--list` 实测仍 70；既有投影 138 未执行；本轮新增 29（A 26 / B 3）全 `[计划]`；新投影 167（A=135/B=32）未执行** · 三值 = **未闭合**。
- **(3) 最终结果**：新增七面通道 A + 通道 B（`B-U-01..08`）+ RT-U（`RT-U-01..20`）+ `A-ROOT-13..17` / `A-ALG-01..05` / `A-GIT-01..08` / `A-FIX-01..02` + 自检/红先证模板 + runner 扩展要求；未闭合项 = **产品未实现、live 注入未接线、新 YAML 未入 runner、550k 未授权、T1' 未执行**；接续入口 = `14` → `tasks §九 T7.12` → 执行期接入。
```

**理由**：交接状态必须反映本轮 29 与 167，但不得写成实测。
**oracle**：`--list` 实测仍 70；文本中 `167` 必带「未执行」。

---

## P-05 · `04 §10` 末尾追加 `§10.8`

**目标文件**：`04_测试与红队.md`
**节/锚**：`§10.7` 之后（文件末尾）

**旧片段（引文）**
```markdown
（`§10.7` 最后一行之后；文件末尾）
```

**新片段（完整可粘贴）**
```markdown
### 10.8 测试与红队升级（v4 · append-only，2026-11-04 · 叶 D）

> 来源：`20_测试与红队升级.md`。**只追加，不改 §10.1–§10.7 既有 case/阈值**。新增 29 case 全 `[计划]`；**本轮不新增 YAML**；`--list` 实测仍 70；新投影 167（A=135/B=32）**未执行**。

| 组 | case | 数量 |
|---|---|---:|
| root 强化 | `A-ROOT-13..17` | 5 |
| algorithm | `A-ALG-01..05` | 5 |
| git | `A-GIT-01..08` | 8 |
| anti-disaster / oid | `A-FIX-01..02` | 2 |
| 红队 U 扩展 | `RT-U-15..20` | 6 |
| 通道 B 扩展 | `B-U-06..08` | 3 |
| **本轮新增** | | **29（A 26 / B 3）** |

**关键 oracle**

- `A-ROOT-13`：`S==256 ∧ max_F(p50_F)−min_F(p50_F)≤5ms`；O(Δ) 仍 10/50/300 单一门。
- `A-ROOT-14`：`tampered_accepted==0 ∧ same_hash_diff_bytes==0 ∧ bound_field_set==hashed_field_set`。
- `A-ROOT-15`：`forged_accepted==0 ∧ trusted_root_source=='checkpoint'`；`CUI-E-213/233/218`。
- `A-ROOT-16`：`gc_aborted==1 ∧ wrong_delete==0 ∧ deleted∩reachable==∅`。
- `A-ROOT-17`：`rss_peak≤1GB ∧ merge_mem≤150MB ∧ (time≤600s ∨ CUI-E-225) ∧ lost_entries==0`。
- `A-ALG-03`：验收门 `{10,50,300}ms` 单点；20/100/500 仅软预算；550k V1 门 `600s/150MB`。
- `A-GIT-01..08`：确定性/安全硬化/root 不变/破坏性命令阻断/不支持面/对象格式/零基线/capability+audit；Defer 时整体 `N/A(Deferred)`。
- `A-FIX-01`：`RTO-SINGLE≤10ms ∧ RTO-FULL≤500ms ∧ SA==100% ∧ collateral_change==0`。
- `A-FIX-02`：`content_oid` 跨 codec 等；`object_oid` 仅 raw/同库；`unconditional_object_oid_assert==0`。
- `B-U-06/07/08`：多动作+调优+归因链 / 灾难恢复 RTO+SA+邻域 / Git export 只读；未接线 ⇒ `UNDECIDABLE`。
- `RT-U-15..20`：git 安全 / metadata / true-O(1) / 550k 内存 / 灾难可达 / RTO·SA 伪造。

**HARD 映射**：16 号 6 项 + 17 号 13 项 + 18 号 H-01 均已在 `20 §1.7` 配至少 1 个可机判 case；未修前相关 FC 判 `当前不可判定`。

**纪律**：`[计划]` ≠ `PASS`；未写 YAML；`--list` 仍 70；167 为投影；GN-004 未执行。
```

**理由**：在 `04` 内留下本轮升级的可发现入口，避免只存在于 `20`；同时保持 append-only。
**oracle**：`§10.8` 存在；包含 29 case id；`--list` 仍 70。

---

## P-06 · `scenarios/README.md §5` 计数表

**目标文件**：`D:\eureka_agent\.trae\specs\f38-cui-panguan-system\scenarios\README.md`
**节/锚**：`## §5 统一底座细化轮` 表首两行

**旧片段（引文）**
```markdown
| `--list` 总数 | **70**（A=48 / B=22） | **138**（A=109 / B=29） |
| 新增 | — | **68**（A 新增 61 / B 新增 7） |
```

**新片段（完整可粘贴）**
```markdown
| `--list` 总数 | **70**（A=48 / B=22） | **167**（A=135 / B=32；既有投影 138 + 本轮 29） |
| 新增 | — | **97**（A 新增 87 / B 新增 10；其中既有 68 + 本轮 29） |
| 本轮新增（v4） | — | **29**（A 26 / B 3：`A-ROOT-13..17`、`A-ALG-01..05`、`A-GIT-01..08`、`A-FIX-01..02`、`RT-U-15..20`；`B-U-06..08`） |
```

**理由**：README 是 runner 使用者的第一入口；不更新会与 `20` 冲突。
**oracle**：`rg "167|97|29（A 26"` 命中；`70 + 97 == 167`。

---

## P-07 · `scenarios/README.md §5` 新红队组行

**目标文件**：`scenarios/README.md`
**节/锚**：`§5` 表 `新红队组` 行

**旧片段（引文）**
```markdown
| 新红队组 | H0–H3 + NEW | + `U`（`RT-U-01..14`） |
```

**新片段（完整可粘贴）**
```markdown
| 新红队组 | H0–H3 + NEW | + `U`（`RT-U-01..20`；基线 14 + 本轮 6） |
```

**理由**：红队组计数必须与 `20 §3` 一致。
**oracle**：行内含 `01..20`。

---

## P-08 · `scenarios/refine_unified_plan.md` 文件头纪律行

**目标文件**：`scenarios/refine_unified_plan.md`
**节/锚**：文件头 `> **纪律**` 行

**旧片段（引文）**
```markdown
> **纪律**：新 case 未入 runner 前不得计入 `uncovered=[]`；`--list` 当前仍为 **70**；扩展投影 **138** 明确"未执行"；每案先红先证 + 器械自检；未落地 ⇒ `UNDECIDABLE`。
```

**新片段（完整可粘贴）**
```markdown
> **纪律**：新 case 未入 runner 前不得计入 `uncovered=[]`；`--list` 当前仍为 **70**；既有投影 **138**，本轮新增 **29**，新投影 **167**（A=135/B=32）——三档均明确"未执行"；每案先红先证 + 器械自检；未落地 ⇒ `UNDECIDABLE`。
```

**理由**：计划文件头是 GL/执行者的计数入口；必须同时保留 138 与 167。
**oracle**：文本含 `138`、`29`、`167`。

---

## P-09 · `scenarios/refine_unified_plan.md` 追加 `§6` 本轮 29

**目标文件**：`scenarios/refine_unified_plan.md`
**节/锚**：文件末尾（`§5` 之后）

**旧片段（引文）**
```markdown
> **本轮不写 YAML**：避免改变 `--list`=70 基线；正式化由 WP13 执行。
```

**新片段（完整可粘贴）**
```markdown
> **本轮不写 YAML**：避免改变 `--list`=70 基线；正式化由 WP13 执行。

## 6. 测试与红队升级轮新增 29（v4 · 2026-11-04 · 叶 D）

> 本节 append-only；不改 §1–§5 既有 68。`--list` 仍 70；本节全部 `[计划]`。

| 组 | case | 数量 | 主要 oracle |
|---|---|---:|---|
| root 强化 | `A-ROOT-13..17` | 5 | 5ms 差界 / 哈希覆盖 / proof 伪造 / GC abort / 550k 单 shard |
| algorithm | `A-ALG-01..05` | 5 | provenance 链 / keep-set 双参数 / 阈值单点 / 9.9 命名 / DE 未复现 |
| git | `A-GIT-01..08` | 8 | 确定性 / 安全硬化 / root 不变 / 破坏性命令阻断 / 不支持面 / 对象格式 / 零基线 / capability+audit |
| anti-disaster / oid | `A-FIX-01..02` | 2 | RTO+SA+邻域 / object_oid 分层 |
| 红队 U 扩展 | `RT-U-15..20` | 6 | git hooks / metadata / true-O(1) / 550k 内存 / 灾难可达 / RTO·SA 伪造 |
| 通道 B 扩展 | `B-U-06..08` | 3 | 多动作+调优+归因 / 灾难恢复 / Git export |
| **合计** | | **29（A 26 / B 3）** | |

**计数**：既有 68 + 本轮 29 = **97**；`70 + 97 = 167`（A=135 / B=32）。**167 未执行。**

**转为 YAML 的前置**：在 §5 六条基础上增加 `algorithm`/`git`/`fix` 三个 category 与 `counter_le`/`md5_set_eq`/`provenance_chain_eq`/`rss_le`/`git_exec_count_eq`/`threshold_set_eq` builtin；未加前不得写 `--list` 167。
```

**理由**：保留 68 表，新增 29 表；满足「不新增 YAML，只更新计划」。
**oracle**：`68+29==97`、`70+97==167`；两表不重复计数。

---

## P-10 · `15_GN004_READINESS.md §4` 末 bullet

**目标文件**：`15_GN004_READINESS.md`
**节/锚**：`§4 证据等级纪律自检` 末 bullet

**旧片段（引文）**
```markdown
- **新 case 68**：`[计划]`，未入 runner；`--list` 仍 70。
```

**新片段（完整可粘贴）**
```markdown
- **新 case 97（既有 68 + 本轮 29）**：`[计划]`，未入 runner；`--list` 实测仍 70；既有投影 138、新投影 167（A=135/B=32）均**未执行**。本轮 29 = `A-ROOT-13..17`(5) + `A-ALG-01..05`(5) + `A-GIT-01..08`(8) + `A-FIX-01..02`(2) + `RT-U-15..20`(6) + `B-U-06..08`(3)。
```

**理由**：15 号是 GN-004 就绪输入；计数必须是累计口径，且明确未执行。
**oracle**：文本含 `97`、`167`、`29`；`--list` 仍 70。

---

## P-11 · `15_GN004_READINESS.md §5` runner 行

**目标文件**：`15_GN004_READINESS.md`
**节/锚**：`§5 双通道就绪自检` 表 `runner` 行

**旧片段（引文）**
```markdown
| **runner** | 当前 `--list` 70；扩展投影 138 | 70 实测；138 未执行 |
```

**新片段（完整可粘贴）**
```markdown
| **runner** | 当前 `--list` 70；既有投影 138；本轮 +29；新投影 167（A=135/B=32） | 70 实测；138/167 均未执行；本轮不写 YAML |
```

**理由**：与 `20 §6.1` 计数一致。
**oracle**：行内含 `167` 与「未执行」。

---

## P-12 · `15_GN004_READINESS.md §7` 追加 U-11/U-12

**目标文件**：`15_GN004_READINESS.md`
**节/锚**：`§7 未判定 Top 5` 表 `U-10` 行之后

**旧片段（引文）**
```markdown
| U-10 | live 注入执行器（CDP/WS）未接线 | `[未实现]` | WP13 / `04 §2.1` |
```

**新片段（完整可粘贴）**
```markdown
| U-10 | live 注入执行器（CDP/WS）未接线 | `[未实现]` | WP13 / `04 §2.1` |
| U-11 | RTO/SA/稀疏恢复在新 FC 体系无独立承载（18 H-01） | `[设计缺口]` | `A-FIX-01` + `B-U-07` + `RT-U-19/20`；`20 §1.7` |
| U-12 | 550k 300s/600s 与 20/100/500ms 双口径未单点 | `[口径冲突]` | `A-ALG-03`；`20 §1.2`；以 `03 §2.1/§2.3` 为准 |
```

**理由**：18 号 H-01 与 17 号 H-ALG-09 是当前最高风险缺口，必须在就绪包显式登记。
**oracle**：`U-11`/`U-12` 行存在；各自指向可机判 case。

---

## P-13 · `tasks.md §9.4` 红线段

**目标文件**：`tasks.md`
**节/锚**：`§9.4 双通道测试计划` 末尾 `**红线（v3）**`

**旧片段（引文）**
```markdown
**红线（v3）**：新 case 未写入 runner 前不得计入覆盖；`--list` 当前 70、扩展投影 138（**投影未执行**）；未落地实现 ⇒ `UNDECIDABLE`；旧 FC 不删除；仅 UI 点选 ≠ 通过。
```

**新片段（完整可粘贴）**
```markdown
**红线（v3/v4）**：新 case 未写入 runner 前不得计入覆盖；`--list` 实测 70、既有投影 138、本轮新增 29（A 26 / B 3）、新投影 167（A=135/B=32，**均未执行**）；未落地实现 ⇒ `UNDECIDABLE`；旧 FC 不删除；仅 UI 点选 ≠ 通过。本轮新增 29 见 `20_测试与红队升级.md §1–§3`。
```

**理由**：tasks 是执行入口；必须同时给出 70/138/167 与 29。
**oracle**：文本含 `138`、`29`、`167`；`70` 未被改成 167。

---

## P-14 · `checklist.md §10.5` 红队 + runner bullet

**目标文件**：`checklist.md`
**节/锚**：`§10.5 双通道要点` 的两条 bullet

**旧片段（引文）**
```markdown
- **红队**：`RT-U-01..14`（root collision / path traversal / partial write / GC wrong-delete / adapter privilege / IDE misattribution / legacy fallback / proof forgery / shard split-brain / rename confusion / canonical ambiguity / native-Python divergence / config-theta tamper / out-of-band attribution）。
- **runner**：`--list` 当前 70；扩展投影 138（**投影未执行，不得写成实测**）。
```

**新片段（完整可粘贴）**
```markdown
- **红队**：`RT-U-01..20`（既有 14：root collision / path traversal / partial write / GC wrong-delete / adapter privilege / IDE misattribution / legacy fallback / proof forgery / shard split-brain / rename confusion / canonical ambiguity / native-Python divergence / config-theta tamper / out-of-band attribution；本轮 6：Git hooks-filters / metadata forgery / true-O(1) degradation / 550k memory / disaster reachability / RTO-SA forgery）。
- **runner**：`--list` 实测 70；既有投影 138；本轮新增 29；新投影 167（A=135/B=32）；**138/167 均未执行，不得写成实测**。
```

**理由**：checklist 是闭合证据面；红队与 runner 计数必须与 `20` 对齐。
**oracle**：两 bullet 含 `01..20`、`167`、`29`。

---

## P-15 · `checklist.md §10.6` WP13 行

**目标文件**：`checklist.md`
**节/锚**：`§10.6 逐 WP 证据落点` 表 `WP13` 行

**旧片段（引文）**
```markdown
| WP13 | `RT-U-01..14` + 覆盖矩阵 | 全部 `B-U` | `evidence/cui/verify/*` | `15` + `note §一` |
```

**新片段（完整可粘贴）**
```markdown
| WP13 | `RT-U-01..20` + 覆盖矩阵 + `A-ROOT-13..17` / `A-ALG-01..05` / `A-GIT-01..08` / `A-FIX-01..02` | 全部 `B-U-01..08` | `evidence/cui/verify/*` | `15` + `note §一` + `20` |
```

**理由**：WP13 证据面必须覆盖本轮新增 29，且引用 `20`。
**oracle**：行内含 `01..20`、`B-U-01..08`、`20`。

---

## P-16 · `04 §10.5` 新 category bullet

**目标文件**：`04_测试与红队.md`
**节/锚**：`§10.5` `新 category（7）`

**旧片段（引文）**
```markdown
- **新 category（7）**：`root`、`core`、`adapter`、`native`、`ide`、`oss`、`migration`。
```

**新片段（完整可粘贴）**
```markdown
- **新 category（10）**：`root`、`core`、`adapter`、`native`、`ide`、`oss`、`migration`、`algorithm`、`git`、`fix`。
```

**理由**：`A-ALG-*` / `A-GIT-*` / `A-FIX-*` 需要独立 category，才能被 `--list` 与覆盖计算发现。
**oracle**：`rg "algorithm.*git.*fix"` 命中；`required_categories` 共 10 个新项。

---

## P-17 · `04 §10.5` 新 builtin bullet

**目标文件**：`04_测试与红队.md`
**节/锚**：`§10.5` `新 builtin checks`

**旧片段（引文）**
```markdown
- **新 builtin checks**（WP13 实现）：`bytes_eq`、`json_field_eq`、`count_eq`、`set_eq`、`hash_prefix_eq`、`range_le`、`enum_in`、`tree_root_eq`、`proof_verify`、`oid_len_eq`、`semver_compat`、`import_dep_ok`、`no_network_attempt`、`license_present`。
```

**新片段（完整可粘贴）**
```markdown
- **新 builtin checks**（WP13 实现）：`bytes_eq`、`json_field_eq`、`count_eq`、`set_eq`、`hash_prefix_eq`、`range_le`、`enum_in`、`tree_root_eq`、`proof_verify`、`oid_len_eq`、`semver_compat`、`import_dep_ok`、`no_network_attempt`、`license_present`、`counter_le`、`md5_set_eq`、`provenance_chain_eq`、`rss_le`、`git_exec_count_eq`、`threshold_set_eq`。
```

**理由**：本轮 29 case 的 oracle 需要计数、MD5 邻域、provenance 链、RSS、git 执行计数、阈值集合等机判原语；不实现则新 case 只能 `external`，永远 `UNDECIDABLE`。
**oracle**：列表含上述 6 个新 builtin；runner `BUILTIN_CHECKS` 逐项注册后 `--list` 不报 unknown check。

---

## P-18 · `04 §10.5` 覆盖计算 + `§10.6` 必需维度

**目标文件**：`04_测试与红队.md`
**节/锚**：`§10.5` `覆盖计算` 与 `§10.6` 首 bullet

**旧片段（引文）**
```markdown
- **覆盖计算**：`required_categories += [root,core,adapter,native,ide,oss,migration]`；`required_redteam_groups += ["U"]`。
```
```markdown
- 必需维度新增：`root`/`core`/`adapter`/`native`/`ide`/`oss`/`migration` + 红队组 `U`。
```

**新片段（完整可粘贴）**
```markdown
- **覆盖计算**：`required_categories += [root,core,adapter,native,ide,oss,migration,algorithm,git,fix]`；`required_redteam_groups += ["U"]`。
```
```markdown
- 必需维度新增：`root`/`core`/`adapter`/`native`/`ide`/`oss`/`migration`/`algorithm`/`git`/`fix` + 红队组 `U`。
```

**理由**：新 category 未进入 `required_categories` 时，`uncovered_dimensions==[]` 会虚假成立；GL 合并后必须复算。
**oracle**：`required_categories` 长度 = 既有 11 + 10 = 21；`uncovered_dimensions` 在未入 YAML 时不得为空（应列出新维度）。

---

## P-19 · `14 §10.3` 扩展后总数（可选同步）

**目标文件**：`14_统一底座_验证与红队.md`
**节/锚**：`§10.3` `扩展后总数` 表行

**旧片段（引文）**
```markdown
| **扩展后总数** | `70 + 68` | **138** |
```

**新片段（完整可粘贴）**
```markdown
| **扩展后总数** | `70 + 68` | **138** |
| **本轮追加（v4）** | `138 + 29` | **167**（A=135/B=32；**未执行**） |
```

**理由**：`14 §10.3` 的 138 是既有投影；追加 167 后不产生「到底哪个是总数」的歧义，同时保留 138 的历史事实。
**oracle**：表含 `167` 且带「未执行」；`138+29==167`。

---

## 合并顺序建议

1. 先 P-01/P-02（红队表扩到 20）→ 2. P-03/P-04（04 计数）→ 3. P-05（04 §10.8 摘要）→ 4. P-16/P-17/P-18（04 新 category/builtin/覆盖）→ 5. P-06/P-07（README）→ 6. P-08/P-09（refine plan）→ 7. P-10/P-11/P-12（15）→ 8. P-13（tasks）→ 9. P-14/P-15（checklist）→ 10. P-19（可选：14 同步）。
2. 合并后**只跑静态复算**：`138+29==167`、`70+97==167`、`A-ROOT-13..17`/`A-ALG-01..05`/`A-GIT-01..08`/`A-FIX-01..02`/`RT-U-15..20`/`B-U-06..08` 计数 == 29。
3. **不得**在合并时写任何 `scenarios/*.yaml`；`--list` 仍 70。

> **声明**：本 fragment 只写 `_refine_fragments/D_test_redteam_upgrade.md`；未改任何既有文件；未写 YAML；未执行测试；未调用 `question`；未 kill；未重启共享核 4096 / 桥 8770。**不宣称通过或闭合。**
