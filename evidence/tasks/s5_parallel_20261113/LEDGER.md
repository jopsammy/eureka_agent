# S5-PARALLEL · R13.5 live 窗口旁路静态收口批 · 组账（2026-11-13）

> **角色**：S5-PARALLEL group lead（中层；4 叶并行 + 组级整合）。
> **性质**：执行级证据 + 归因 + 候选登记 + 人类门材料。**不含任何闭合 / 签收 / 裁决声明**。
> **组契约**：`GROUP_CONTRACT.md`（2026-11-13 07:39:38 冻结）；环境快照：`environment.json`。
> **未宣称**：S5 / f38 / f24 / f31 / f36 / f29 / f39 / URSL / F701 / CP6 均**未闭合**。

---

## 〇、环境与硬约束（实测）

| 项 | 实测（2026-11-13 07:39:38） |
|---|---|
| avail | 15588MB（≥6144 硬门） |
| 核 4096 | LISTEN pid=29028（只读，未触碰） |
| 桥 8770 | LISTEN pid=17960（只读，未触碰；较 11-12 审计的 DOWN 已恢复） |
| Cherry 23333 | LISTEN pid=32184（未触碰） |
| 5173 / 4097 / 9333 | FREE |
| offset-51 段（5224/9384/23384） | FREE（R13.5 窗口保留，本批**未领用**） |

- 本批**未启 dev、未跑 live/CDP、未跑 550k、未碰共享核/桥/23333、未改 F34 / `r12_equiv3` / `_freeze`**。
- `public/**` 零写入（V2 五件仍 `awaiting_human`；`public/schema/prokaryon/` 不存在）。
- 全部可执行测试经 `test_reports/_harness/test_entry_adapter.py`；代码级时间墙全部生效。

---

## 一、task_id 链（拉起方逐字捕获）

| 节点 | subagent_type | task_id（逐字） | 用途 | 状态 |
|---|---|---|---|---|
| S5-PARALLEL group lead | —（本会话，中层） | 由上级拉起方捕获回填；本文件不编造 | 组级调度 / 整合 / note append | 执行级完成 |
| E1 f38 扩张分析 | general | `ses_e2ddc5782ffenQWnFpOWKmBHrP` | 84 全量分类 + 28→可扩张项 | 执行级完成 |
| E2 f24 归因 | general | `ses_e2ddc27d1ffe8Vzng7uXr6ILhE` | 2 FAIL / 4 BLOCKED 独立盲复算 | 执行级完成 |
| E3 f31 收口材料 | general | `ses_e2dd209afffe5eG1cJzuD1vFa2` | 53 candidate_static 逐项处置 | 执行级完成 |
| E4 人类门 + V2 | general | `ses_e2dd1df57ffes07hE6Lo1WLo1V` | 44 项材料刷新 + V2 只读复核 | 执行级完成 |

> 四叶 prompt 均逐字含 popper-sword / popper-sword-coding / lelouch 召回块；四叶均未再建下级（无链式 task_id）。
> 组级产物与回退点：删除 `test_reports/s5_parallel_20261113/**` 不影响任何支线四锚；note append 为组 lead 单独步骤。

---

## 二、E1 · f38 fixtures 28→可扩张项（结论：本批 0 条可静态扩张）

| 项 | 独立复算 | 与上游 |
|---|---|---|
| registry 84 | O-1 19 / O-2 29 / O-2b 6 / O-3 30 | 一致 |
| fixture-ready 28 | O-1 15 / O-2 11 / O-2b 2 / O-3 0（28 id 逐字一致） | 一致 |
| 非 ready 56 | 26 probe（O-1 4 / O-2 18 / O-2b 4）+ 30 O-3 | 一致 |
| 产品 verdict | 27 pass / 1 fail / 56 undecidable / 0 blocked | 一致 |
| RT-H0-04 | **仍 FAIL（`external_failed`，corr 未报告）**，未改判 | 一致 |
| `static_now` | **0** | — |

**可扩张项分类（`expandable.json` 56 条逐条）**：

| 类别 | 条数 | 解锁条件 | 本批能否做 |
|---|---:|---|---|
| `static_now` | **0** | — | — |
| `impl_needed` | 20 | 模块14 owner 补产品/报告面（two-sided、p*·rho 网格、p95/order、drift、measured RTO/SA、XD-ECE 35×13、CUI-E-208 落点、tau_a/lambda 等） | 否（禁改产品码） |
| `human_needed` | 3 | A-CON-02 healthz.version 规格漂移 / RT-H2-10 A6 口径 / RT-U-19 2xx vs 9xx 错误码类 | 否（人类选择题） |
| `live_needed` | 33 | live 注入执行器落地 + 窗口授权；A-PERF-02 / RT-U-17 / RT-U-18 另需 550k 逐轮授权 | 否（本批禁 live/550k） |

**特别标注**：
1. **RT-H2-02** 补报告面后预期 **FAIL 而非 PASS**（两个子句实测 false：always-PROTECT=1.0、random-25%=0.25 未被拒）——补面 ≠ 修门，需 owner 显式裁决。
2. **RT-U-19** 测量完整，缺 2xx/9xx 口径裁决，保持 `UNDECIDABLE`。
3. 上游 `s5_global_20261113/f38_w6/GROUP_CONTRACT.md:4` 基线路径写 `fixtures5_20261212`（疑 `20261112` 笔误）——D-T5，已登记、不影响数字。

**证据**：`f38_expansion/{REPORT.md,SELFCHECK.md,registry_matrix.json,expandable.json,verify_report.json,verify.log,f40_final_20261113/**,f40_verify_20261113/E1_expandable_RED2/**}`。

---

## 三、E2 · f24 31 条中的 2 FAIL / 4 BLOCKED 归因（独立盲复算）

| id | 独立四值 | 归因 | 产品红 | 终态说明 |
|---|---|---|---|---|
| `case20` | FAIL（脚本 aggregate） | **D-T1 + D-T2** | 否 | matrix 按轮次文本聚合恒 5 键 → `len(matrix)>=6` 结构性不可满足（`f13_b4_case20_recalc.py:52-56/70`）；判据级独立复算 **5/5 PASS**；9 轮 UI 注入丢失属器械层 |
| `CS-15` | FAIL（8P/8F） | **D-T5** | 否 | 8 失败同一 `AttributeError`：fake host 缺 `_reject_if_madoka_off`（`test_u0_timing.py:297/373`）；产品 handler `u0_http_bridge.py:4126`（def `:3289`）已在调用 |
| `OB-31` | BLOCKED(src_drift) | **D-T5** | 否 | 行号漂移 **且原缺陷已被 E25/E49 修复**（`IdeFileTree.tsx:140/167-170/186`）→ 登记过期 |
| `OB-32` | BLOCKED | **D-T5** | 否 | **E26 已修**（`U6AdjudicationCenter.tsx:361/371/380/393` + `AgentChat.tsx:1035`） |
| `OB-33` | BLOCKED | **D-T5 + D-T1** | 否 | **E27/E30 已修**（`.opencode/tool/governance_submit.ts:97/50-54/115`）；判据仍指向已删除的仓外文件 |
| `CS-14` | BLOCKED | **D-T4** | 否 | 默认 1024MB 门实测 child RSS **1106.527MB** → `BLOCKED(resource_rss_high)`；2.441s 被杀，orphans=[] |

**汇总**：产品红 **0/6**；四值 FAIL 2 / BLOCKED 4；归因 D-T1×2、D-T2×1、D-T4×1、D-T5×4（可多类）。

**与上游声明的差异（独立发现，已登记）**：
1. `case20` chain 原因部分不成立：4 个 direct 轮全部相等；不等的是 3 个 prompt 轮 `rejected` vs `human_rejected`（词表未归一），且该字段不参与 verdict。
2. `OB-33` 上游证据不完整：未覆盖仓内工具 enum 已含 advisory。
3. `OB-31` 上游只判「行号漂移」，未判「缺陷已修复」。
4. 上游 `redfirst.json` pair#5 无真 GREEN（FAIL）、pair#4 GREEN=BLOCKED；本叶补齐 6 对真 RED/GREEN。
5. 四值口径：适配器 `result.json` 记 FAIL(nonzero_exit) 而脚本 payload 记 BLOCKED(src_drift)；应取脚本语义并说明。

**CS-14 处置**：维持 `BLOCKED` + `当前不可判定`。唯一复跑路径 = **人类逐轮批准**后 `--rss-limit-mb 1536 --approval-ref <ref>`（§4.13 重载运行器例外）；本批未申请、未使用、未放宽。

**证据**：`f24_attribution/{REPORT.md,blind_rederive.json,compare_upstream.json,attribution.json,redfirst.json,WALL.json,f40_facts/**,f40_redfirst/**,f40_cs14/**,f40_guard/**}`。

---

## 四、E3 · f31 CP6 53 条 `candidate_static` 收口材料

| 项 | 值 |
|---|---|
| 53 条可寻址 | **53/53**（file:line 或路径存在；0 不可判定） |
| 53 条位于 `opencode/**` 禁写面 | **53/53**（逐路径独立核验，0 例外） |
| 处置 | `register_no_action` **53** / `needs_human` 0 / `void` 0 |
| 计数三源 | **一致**：59=53+5+1；54 核侧+5 渲染侧；brief 43+11=54；53=54−1 |
| 本叶写 `opencode/**` | **0**（53 对象 mtime + 递归指纹 + git status 摘要 T0→T1 无变化） |
| 已修对象实体 | **0**（不伪造） |

**口径（写死）**：**技术可关 = 可静态确认该条无需继续动作（保留/无动作）**；**技术可关 ≠ CP6 已关**；**≠ G1/G2 已签收**；**接受 ≠ 闭合**。

**53 条分组**：`build_input` 4（不可删）/ `no_exposure` 16（保留）/ `baseline` 33（保留登记、无动作）。
**3 处口径差异（不改数）**：D1 路径简写（`script/build.ts` 实际在 `opencode/packages/opencode/script/`）；D2 brief「保留 58」≠ static 数；D3 `CodeToolsService.ts` 1499 vs 1500 为末行换行口径。

**人类门（范围外，不代签）**：A-020 / B-086 / B-089 / B-098（保留 vs 授权删除）；B-091（SD-2 A/B/C/D，B 为上游推荐**非裁决**）；B-082 void 仅需确认是否记「已消解」；53 项 = CP6 G2 **一次性聚合接受 / 要求重审**。

**证据**：`f31_closeout/{REPORT.md,disposition.json,counts_check.json,human_items.md,selfcheck.md,verify_closeout.py,f40_red/**,f40_t0/**,f40_green/**,f40_final/**}`。

---

## 五、E4 · 人类门材料 + V2 只读状态

### 5.1 人类门

| 分支 | 项 | 选项 |
|---|---:|---:|
| f36 | 8 | 25 |
| f29 | 12 | 32 |
| f38 V1.1 + 550k | 15 | 45 |
| f39 | 5 | 15 |
| URSL | 4 | 12 |
| **合计** | **44** | **129** |

- 每项 2–4 互斥选项；证据 140 条引用 / 64 唯一路径，存在率 **100%**（missing=0）；`verify.status=PASS`；红先证 4/4。
- **stale 校正 10 条**（SC-01～SC-10）：f38 V1 已于 2026-11-03 批准（待裁 = V1.1）；f39 V1/V2 已由 D-PL-2 确认；URSL V-URSL-1/3 + H-1~H-6 已裁；f36 W6 已在 D-PL-4 下执行 R1–R8。
- **现在禁止开启**：f36 共享核停机窗口；f38 550k；f29 WP8 live；f39 WP3/4/5 写 cherry / f34 交错段；URSL public PATCH / P2c·P5 live；共享核/桥/Cherry 重启停换。任何新窗口须新授权 + 协同 ack + 资源门 + 先写 `pre/window.md`。

### 5.2 F701 V2（只读，5 次 `governance_query`，0 `submit`，0 重试）

| id | 状态 | version | public 目标 |
|---|---|---|---|
| `f701-a0-compat-v2-001` | `awaiting_human` | 2 | 不存在 |
| `-002` | `awaiting_human` | 2 | 不存在 |
| `-003` | `awaiting_human` | 2 | 不存在 |
| `-004` | `awaiting_human` | 2 | 不存在 |
| `-005` | `awaiting_human` | 2 | 不存在 |

- **治理状态无变化**（updated_at 仍 2026-11-11）；候选 5 文件 sha256 与上游 `pre_validate.json` 逐一一致；`public/schema/prokaryon/` 不存在。
- **可达性变化**：`current-note.md:60`（11-11）记「治理服务不可达」；本轮 5/5 `ok=true`。**仅报告，未改写任何状态锚点**（current-note 写权归主线程）。
- 未调用 `governance_submit`、未重试、未写 public。

**证据**：`human_gates/{DECISION_SHEET.md,manifest.json,verify.json,STALE_CORRECTIONS.md,WALL.json,verify.py,f40_verify_*/**}`；`v2_state/{v2_state.json,query.log,REPORT.md}`。

---

## 六、可立即推进项（本批已产出材料，执行需对应 owner / 人类）

| # | 项 | 需要谁 | 依据 | 是否本批已做 |
|---|---|---|---|---|
| 1 | OB-31/32/33 改判 fixed / 重锚（证据已给 file:line） | f24 锚点 owner + GN-004 | `f24_attribution/attribution.json` | 否（只读材料） |
| 2 | `case20` recalc oracle 修 matrix 键 + `rejected→human_rejected` 词表 | f13 脚本 owner / 主线程 | 同上 | 否 |
| 3 | CS-15 两个 fake host 补 `_reject_if_madoka_off` | 模块0 owner | 同上 | 否 |
| 4 | f31 53 项 CP6 G2 聚合接受 / 要求重审 | 人类 | `f31_closeout/human_items.md` | 否（不代签） |
| 5 | f31 5 human + 1 void 逐项选择 | 人类 | 同上 | 否 |
| 6 | 人类门 44 项批量裁决 | 人类 | `human_gates/DECISION_SHEET.md` | 否（材料已备） |
| 7 | V2 五件治理批准 → Geass 落盘 | 人类 → Geass | `v2_state/v2_state.json` | 否（awaiting_human） |
| 8 | f38 20 条 impl 钩子补齐后另批静态扩张 | 模块14 owner | `f38_expansion/expandable.json` | 否（禁改产品码） |

---

## 七、残余（显式）

1. **f38**：28/84；RT-H0-04 仍 FAIL；26 probe + 30 O-3 未扩张；20 impl / 3 human / 33 live 待解锁；550k 未授权。
2. **f24**：31 条静态已执行（25P/2F/4B）；**72 live + 5 restricted 未执行**；CS-14 待人类 1536 审批；OB-31/32/33 待改判/重锚；case20 oracle、CS-15 fake host 待 owner 修。
3. **f31**：53 候选仅登记；CP6 G1/G2 未发生；5 human + 1 void 待裁；batch2 运行期冒烟（非 59 项）未做。
4. **人类门**：44 项 / 129 选项材料已备；裁决未开始；10 条 stale 校正待采用。
5. **F701 V2**：5/5 `awaiting_human`；public 未写；G-6 deferred；治理可达性已恢复但状态未推进。
6. **本批未做**：任何 live / dev / 550k / 共享核桥操作；任何闭合 / 签收 / 裁决宣称。

---

## 八、三值

| 对象 | 三值 |
|---|---|
| 本批（S5-PARALLEL 静态收口） | **执行级完成**（证据落盘；≠ 产品闭合） |
| E1 / E2 / E3 / E4 叶交付 | **执行级完成**（各自任务包完整） |
| f38 / V1.1 / CP5 | **未闭合** |
| f24 B-07b / f24 | **未闭合** |
| CS-14 | **当前不可判定**（BLOCKED resource，需人类审批） |
| f31 CP6 / f31 | **未闭合**（不签收） |
| f36 / f29 / f39 / URSL | **未闭合**（材料刷新不改变状态） |
| F701 V2 | **BLOCKED(governance_human_approval)**（public 未写） |
| **S5** | **未闭合** |

---

## 九、time_wall（实测）

| 叶 | 适配器轮次 | 最大整轮 | 最大单案 | 峰值 RSS | 最小 avail | orphans |
|---|---|---:|---:|---:|---:|---:|
| E1 | 终轮 3 案 + RED | 1.654s | 0.551s | 27.5MB | 12404MB | 0 |
| E2 | 4 轮（facts/redfirst/cs14/guard） | 6.612s | 2.441s（CS-14） | 1106.527MB（CS-14，按设计 BLOCKED） | 11638.6MB | 0 |
| E3 | 4 轮（red/t0/green/final） | 1.063s | 0.551s | 27.5MB | ≈9.8GB | 0 |
| E4 | 5 轮 verify/redfirst | 0.551s | 0.551s | 未触发 | 10617MB | 0 |

- 全部满足：单案 ≤120s / 整轮 ≤300s / step ≤30s / stall ≤30s / avail ≥6144MB；零 STALL / TIMEOUT。
- CS-14 是唯一触达 1024MB 门者，按纪律写 `BLOCKED`，未改写为 PASS/FAIL、未使用 1536 覆盖。
- finally 仅按自身 PID 树清理；未按名 / 端口模糊杀；未触共享面。
- 整批墙（含读取与分析）≈ 07:39–08:10；测试执行墙全部远低于上限。

---

## 十、审计声明

- 唯一写入：`test_reports/s5_parallel_20261113/**` + 各支线 `note.md` append（组 lead）。
- 未写：`public/**`、`modules/**`、`opencode/**`、`cherry-studio-v1.9/**`、`.trae/specs/**` 四锚正文、`current-note.md`、`.eureka/**`、rules、根 `AGENTS.md`、F34 / `r12_equiv3` / `_freeze`。
- 未启 dev / live / CDP / 550k；未碰共享核 4096 / 桥 8770 / Cherry 23333。
- **不宣称任何支线 / 检查点 / S5 闭合；不代人类签收；不构成任何删除或写权授权。**
