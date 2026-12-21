# B2-P4 器械准备 STATUS —— R6-B2 批 · [P] 并行支持轮（器械预置）

> 2026-10-07 · F17 R6-B2-P4 器械准备轮（**不碰产品码、不改共享脚本、不 commit**）
> 产物域 = `test_reports/f17_r4/d/r6/b2/p4/**`（自包含；复用经由 import/包装/复制，未就地修改共享资产）
> 状态：**六件器械全落 + 静态验证全过 + 既有真实数据复算 0 差异 + 红先证 13/13 & GREEN 10 组**；
> **live 冒烟因 P3 live 在飞（同机竞争）按纪律推迟 → P4 首日补**（登记见 §6）。

---

## 1. 做到哪了（七字段精简）

- **器械六件 + 配套工具全落盘**（14 个文件，清单见 §2）；全部自包含于 `p4/`，零产品码 / 零 `public/**` / 零 `.trae/rules/**` / 零核桥改动；未 commit。
- **静态验证**：`py_compile` 全过；7 个 CLI `--help` 解析全过；双槽端口构造器实测「无重叠 + 全避共享栈」；`p4_run_one` 对共享模块**兼容面断言**实测通过（缺属性即 fail-loud，防他批重构静默漂移）。
- **真实数据复算（干跑）**：ZB30 / ZB31OFF / ZB32 三卷宗以本器械分析器复算，frozen v3 判定 vs 历史 `analysis_*.json` **0 mismatch**（verdict/p95/n 逐字段）；死轮判定与轮首窗剥离在真实数据上首次跑通（细节 §4.3）。
- **红先证两跑制**：`p4_redfirst.py red` = 13/13 反事实断言如预期失败（判据能红）；`green` = 10 组正向断言全过（含「剥离 filter 径 ≡ manual 起点过滤径」逐元素等价）。`p4_selfcheck.py --selftest` 过。
- **竞争门实测**：`p4_smoke.py --check-only` 在 P3 live 在飞时正确判 `competing=true`（rc=3：12 个编排/dev 进程 + 候选口 5175/9334/23335/8776 占用）⇒ **live 冒烟按纪律推迟**（宁可推迟不抢机器）。
- **P3 联动登记**：读取 P3 在飞改动（`d_d_seq.py`/`d_d_run_arm.py` 2026-10-07 22:29 版）——F2/A 退役后默认 OFF、`=on` 可回开；据此消融矩阵已落已知键，**仅 `smooth` 插槽留空**等 P3 卷宗。
- 触「停止条件」：**无**。

---

## 2. 器械清单（六件 → 文件 → 状态）

| # | 器械（任务项） | 文件 | 状态 | 验证证据 |
|---|---|---|---|---|
| 1 | **长轮运行器 + 轮首窗辨析** | `p4_seq.py`（单实例编排）/ `p4_run_one.py`（arm 包装）/ `p4_analyze.py`（v3 冻结 + 轮首剥离 + 死轮/滞后/单调）/ `p4_judges.py`（轮首指标/剥离/分类） | **就绪** | 三卷宗复算 0 差异；红先证 G1~G4；OFF 臂累积逻辑（`--off --min-valid`，`classify_validity`） |
| 2 | **双实例并行洪峰 harness** | `p4_dual.py`（solo/parallel 双模 + 重叠/互扰对照 + 守卫）/ `p4_lib.py`（端口/环境/生命周期） | **就绪** | 双槽端口无重叠实测；重叠度量红先证 R5/G6；守卫 `guard_diff` R10/G8；任务要求 `EUREKA_SUBMISSION_LEDGER_PATH` 隔离已入 env（实例+桥） |
| 3 | **自然舒适探针** | `p4_comfort.py`（输入回声/滚动跟随/抗回拉/长任务对照；真实 CDP 字符注入双径 + 撤销） | **就绪（live 待 P4 首日）** | 判据红先证 R6/R7/G7；自检项（注入回声/流式发生/滚动动作）就位；长任务对照须单实例基线（`--base-json`） |
| 4 | **对账 7 条用例矩阵** | `p4_recon_probe.py`（complete/structure/lag/lane/reload/persist/generation/disconnect 八案实现）+ `p4_recon_matrix.json`（7 条 → 脚本/判据/预期红绿） | **就绪（live 待 P4 首日）** | 内容关系判据 R12/G8；reload/注入自检 `p4_selfcheck`；generation 案含「新代流发生」自检与差异条件强判 |
| 5 | **消融矩阵** | `p4_ablation.py` + `p4_abl_matrix.json`（7 组合：default/lane_off/退役回开×3/显式 off/全回退；`smooth` 插槽留空） | **就绪（插槽待 P3）** | `flags` 构造与「未落位插槽拒绝」实测；flag 生效判据 R9/G8；回开键名= P3 产品码实证（`deltaForceCommit`/`burstReveal`，`=on`） |
| 6 | **红先证冒烟 + 器械自检** | `p4_redfirst.py`（13 反事实 + 10 正向组）/ `p4_selfcheck.py`（reload/DOM/注入/进程四类 + selftest）/ `p4_smoke.py`（轻量 live 冒烟 + 竞争门） | **就绪** | RED 13/13 + GREEN 10 组全过；selfcheck selftest 过；竞争门实测 rc=3（P3 在飞） |
| 附 | 共享栈守卫 | `p4_guard`（内嵌于 `p4_lib.shared_snapshot/guard_diff` + seq/dual 收尾自动跑） | 就绪 | 共享名单 5173/9333/8770/8771/23334/4096；四时点 PID 比对写 `guard.json` |
| 附 | 运行台账 | `P4_RUNS_STATUS.md`（append 行） | 就绪 | 已登记 smoke 推迟 |

---

## 3. 对账 7 条 → script 映射表（checklist §十 条目对照）

### 3.1 对账 7 条（机判判据 = 等值/计数/结构，禁开放描述）

| # | 用例 | 触发路径 | 探针（脚本 + case） | 机判判据（纯函数） | 预期红/绿 |
|---|---|---|---|---|---|
| 1 | **完成（终态）** | 长轮跑完后收尾 | `p4_recon_probe.py --cases complete` | `store_dom_relation(store, dom)`：归一 store 全文 ⊆ 归一 DOM；store/DOM 空 ⇒ UNOBSERVABLE | 绿=收敛到终态内容；红=缺内容（带分歧点上下文） |
| 2 | **结构变化** | 长轮含 `###`/列表 | `--cases structure` | case1 + 计数 `Σ fasttail.syncs > 0`；=0 ⇒ UNOBSERVABLE | 绿；未行使=不可判定 |
| 3 | **断线中断** | `p4_seq --inject-round k --down-s 30`（自管桥 kill/respawn，手法3） | `--cases disconnect` + run json | 注入在场（down_actual_s/healthz_after）+ R5 归因（D_* 计数）+ 收尾对账 | 绿=自愈收口；红=悬挂 |
| 4 | **reload** | `Page.reload` | `--cases reload` | `reload_occurred`（timeOrigin 变 + nav=reload）+ `store_dom_relation(pre_store, post_dom)` | 绿；reload 未发生 ⇒ 不可判定 |
| 5 | **代际切换** | 点「重新生成」（三连点击） | `--cases generation` | 自检 changed_after_click + 显示↔store 等值 +（新旧差异时）旧代缺席强判 | 绿；入口不可达 ⇒ 不可判定 |
| 6 | **持久化** | `Page.reload`（DB 重放） | `--cases persist` | `equality_normalized(pre_store, post_store)` | 绿=完整；红=丢内容 |
| 7 | **状态滞后界** | 长轮全过程 | `p4_analyze`（lag samples）+ `--cases lag` | `judge_store_lag(p95 ≤ 1500ms)` + `judge_lane_jumps(≤1/活跃轮)` | 绿=有界；红=无界 |

### 3.2 checklist §十 11 条 → 器械覆盖对照

| §十 条目 | 覆盖器械 / 脚本 | 就绪度 |
|---|---|---|
| ①主判据（五条 v3；合成洪峰 + live） | 通道A=主链 P1/P2 单测族 + `p4_redfirst`（合成序列/洪峰判据）+ live=`p4_seq`+`p4_analyze(frozen)`+`p4_dual` | 器械就绪；live 待 P4 |
| ②显示道性质（即上屏 ≤1更新/帧/块；不回退） | `p4_judges.judge_monotonic`（负字符差=0）+ `p4_analyze` lane totals（coalesced/deliveries/budgetExceeded/degraded）+ recon `lane` | 就绪 |
| ③结构重同步（帧预算/局部替换/平仓/等价护栏） | recon `structure` + `judge_lane_jumps` + lane `laneJumps/lastJumpLagMs` + 主链等价护栏单测 | 就绪 |
| ④React 共治（无回退/闪烁；收敛点一致） | recon `complete`/`generation` + `judge_monotonic` + P1 Markdown×lane 集成单测 | 就绪 |
| ⑤对账 7 条逐条用例 | §3.1 + `p4_recon_matrix.json` | 就绪 |
| ⑥多实例（2 实例各自 p95；互扰对照；竞争降级） | `p4_dual.py`（solo/parallel、`overlap_ms/fraction`、interference 对照、guard） | 就绪 |
| ⑦自然舒适（输入/滚动/longtask；对照基线） | `p4_comfort.py`（`judge_input_echo/judge_scroll_follow/judge_scroll_no_yank/judge_longtask_compare`） | 就绪（live 待 P4） |
| ⑧不反压（核事件密度；无背压） | `p4_judges.judge_source_density`（ON vs OFF 速率对照，±15% 底噪带）+ lane `degradedFrames/budgetExceeded` 计数 + 消融矩阵 | 就绪 |
| ⑨退役消融（F2/A/smooth；lane off 红证） | `p4_abl_matrix.json` + `p4_ablation.py`（flags/verify/fill）+ `judge_flag_effect` | 就绪（smooth 插槽待 P3） |
| ⑩全量回归 + 红先证/器械自检 | 主链回归（P1/P2/P3）+ 本轮 `p4_redfirst`（13+10）+ `p4_selfcheck` | 就绪 |
| ⑪人类体感终验 | F16 场（非机器；登记不覆盖） | — |

---

## 4. 红先证与器械自检记录

### 4.1 合成红先证（两跑制，`p4_redfirst.py`）

- **RED**：`RED-ALL-CONFIRMED: 13/13`（R1 轮首冻结误判 / R2 稳态剥离误判 / R3 分类误判 / R4 死轮误判 / R5 重叠归零 / R6 回声超线判绿 / R7 跟随超线判绿 / R8 滞后超界判绿 / R9 flag 失效判绿 / R10 守卫改判 / R11 负字符差判绿 / R12 内容缺失判绿 / R13 反压判绿）。
- **GREEN**：10 组全过——含 **G1 三型**（ART：frozen FAIL_RHYTHM p95=1522 / stripped PASS p95=10 / class=FAIL_ROUNDFIRST_ARTIFACT；STEADY 双红；CLEAN 双绿）、**G4 剥离等价**（filter 径 ≡ manual 起点过滤径，逐元素相等）、G5 死轮累积、G6 重叠、G7 舒适、G8 全分支、G9 端口防线、G10 不反压。
- 复算命令：`python p4_redfirst.py red|green`（工作目录 `p4/`）。

### 4.2 器械自检（观测发生性；C-2-1 项目内实例化）

- 库：`p4_selfcheck.py`（reload 类 / DOM 类 / 注入类 / 进程类 + bundle 聚合 + selftest）。
- 已接入探针：`p4_recon_probe`（每案先自检，不成立 ⇒ UNOBSERVABLE）、`p4_comfort`（注入回声/流式发生/滚动动作）、`p4_smoke`（竞争门=资源出现性）、`p4_dual/seq`（CDP 归属校验 + guard 四时点）。
- 纪律落实：**锚点命中为 0 / 注入未发生 / reload 未发生 → 该案只能「当前不可判定」**（不报红绿）。

### 4.3 真实数据干跑复算（stored==recalc；零 live 资源）

| 卷宗 | 数据源 | frozen 复算 vs 历史 analysis | 死轮判定 | 轮首剥离（示例） |
|---|---|---|---|---|
| ZB30（P1 ON） | `p1/run_ZB30.json` + `p1/dumps/` | **0 mismatch**（5 有效轮 verdict/p95/n 全同） | r1 = DEAD（deltas=0） | r2 1643.87→81.33；r6 1613.66→279.82；r4 1755.08→290.5 |
| ZB31OFF（P1 消融） | `p1/run_ZB31OFF.json` + `st1/dumps/` | **0 mismatch** | r1~r3 DEAD（deltas=0）、r5 dump-missing ⇒ **valid=1/5**（印证「≥3 有效轮需累积」） | r4 359.9→359.9（无轮首污染） |
| ZB32（P2 长轮） | `p2/run_ZB32.json` + `p2/dumps/` | **0 mismatch** | r1/r3/r5/r6 DEAD（SSE 仅 4 帧、零 delta ⇒ 空回合）；valid=2/6 | r4 长轮 206.43→206.43（无剥离量，长轮自稀释） |

> 复算命令：`python p4_analyze.py --run-json <...> --dump-dir <...> --consistency <analysis_*.json>`。

### 4.4 竞争门实测（live 冒烟推迟的证据）

- `python p4_smoke.py --check-only` → `rc=3`，reasons =「同机编排/dev 进程 x12」「候选口被占 [5175, 9334, 23335, 8776]」（P3 `d_d_seq ZBAON/ZB33AON` live 在飞）。
- 处置：**live 冒烟不跑，登记推迟**；P4 首日先跑 `--check-only`，过门再跑 `p4_smoke.py`（轻量 stock 2 轮 + comfort 15s）。

---

## 5. 端口 / 隔离纪律与共享栈零触碰

| 项 | 纪律 | 落实 |
|---|---|---|
| 共享栈 | **5173 / 9333 / 8770 / 8771 / 23334 / 4096 零触碰** | 自管候选口全避（`SHARED_PORTS` 结构断言 + 选取复检）；kill 只按自有口 owner；guard 四时点 PID 比对（`guard.json`） |
| 自管段 | vite 5175+ / cdp 9334+ / api 23335+ / kernel 4100+ / bridge 8772~8779 | 实测双槽无重叠（slot0 `{5176,9335,23336,4100,8772}` / slot1 `{5177,9336,23337,4110,8773}`；含 P3 占口避让） |
| CDP 单点 | 因 `EUREKA_CDP_PORT`（E59 env 化）可持多口 | 每实例 pin 独立 CDP + 归属校验（`port_owned_by`） |
| 核口 | 每实例 pin `EUREKA_KERNEL_PORT`（4100+），**不碰 4096**；桥 `EUREKA_KERNEL_BASE_URL` 同源对齐 | `build_env` 同源注入实例 + 桥 |
| 账本 | `EUREKA_SUBMISSION_LEDGER_PATH` 隔离（防 F20 污染）；另设 `EUREKA_BRIDGE_SIDECAR_PATH` 独立 | 实例 + 桥 env 双侧注入（run 目录内） |
| 运行隔离 | 每实例独立 userData（受控种子 `f17_r4c_userdata` 链）+ 每 run `Data/` 复原 + api cache 对齐 | `prep_seed/reset_data/align_api_port_cache` |
| 锁 | 同槽禁止双开编排 | `SlotLock`（O_EXCL） |

> 共享脚本时点指纹（prep 时点，仅登记不改）：`d_d_run_arm.py` SHA256 `0D197335…9311A27`（2026-10-07 22:29 版）、`d_d_seq.py` `D3F37A65…9CF395`、`st1_judge.py` `B06BAC84…630EC8`、`runtime_ports.py` `5EF5593B…C9CE8`。`p4_run_one` 内置**兼容面断言**（22 属性），共享模块后续重构若破面 ⇒ fail-loud。

---

## 6. 未闭合与竞争登记

| # | 项 | 状态 | 说明 / 补跑入口 |
|---|---|---|---|
| 1 | **live 冒烟（端到端实机）** | **推迟 → P4 首日补** | P3 live 在飞（22:31~ 多轮 ZBAON/ZB33AON）；竞争门 rc=3 有据。P4 首日：`p4_smoke.py --check-only` → 过门 → `p4_smoke.py` |
| 2 | 消融 `smooth` 插槽 | 留空（接口位） | `p4_ablation.py fill --slot smooth --key <键名>`（P3 卷宗/产品码落位后） |
| 3 | 死轮现象与阈值 | 已登记 | 实测 ZB31OFF/ZB32 大量「空回合」（SSE 仅 4 帧零 delta）⇒ OFF 臂 ≥3 有效轮必须加轮+重跑（`--off --min-valid 3 --max-attempts 3` 已内置）；若 P4 首日仍不足，可调 `DEAD_MIN_DELTAS`（现 20，注释含标定） |
| 4 | `generation` 案 | 就绪但标注风险 | 依赖「重新生成」按钮可达；不可达 ⇒ UNOBSERVABLE（登记缺口，不强判） |
| 5 | 长轮有效产出的先验 | 待 live 估计 | 「1000 字长文」守卫能否稳定产出长回合未实证（P4 首日看首跑；必要时换 `--mode prose` 或调守卫文案） |
| 6 | comfort 长任务对照 | 待单实例基线 | `--base-json` 需先跑一臂 solo comfort（P4 计划内） |
| 7 | 核真值对照（对账①加固） | 可选升级项 | 现主判据=显示↔store 关系 + 产品终端校验；如需核侧全文对照，P4 可加（核口在自有实例内，可直接读） |

---

## 7. 接续入口（P4 首日操作序列）

```powershell
# 0) 工作目录
cd D:\eureka_agent\test_reports\f17_r4\d\r6\b2\p4

# 1) 竞争门 + 红先证复跑（先证器械健康）
python -X utf8 p4_smoke.py --check-only            # rc=0 才继续（rc=3=竞争，错峰重试）
python -X utf8 p4_redfirst.py red ; python -X utf8 p4_redfirst.py green

# 2) 单实例长轮（canonical；默认 recon=complete,structure,lag,lane）
python -X utf8 p4_seq.py --tag P4A1 --slot 0 --arm A --mode long --rounds 4
#   → runs/P4A1/{run_P4A1.json, analysis_P4A1.json, recon_probe.json, guard.json}

# 3) OFF 消融臂（≥3 有效轮自动累积）
python -X utf8 p4_seq.py --tag P4O1 --slot 0 --arm A --mode long --off --min-valid 3

# 4) 双实例：先 solo 基线、再 parallel（互扰对照自动比对）
python -X utf8 p4_dual.py --tagbase P4D --mode solo     --rounds 4
python -X utf8 p4_dual.py --tagbase P4D --mode parallel --rounds 4

# 5) 自然舒适（或在 p4_seq 加 --comfort 自动）
python -X utf8 p4_comfort.py --runtime-file runs/<T>/runtime_ports.json --out runs/<T>/comfort.json --dur 25

# 6) 消融矩阵（P3 卷宗落位后 fill smooth；verify 读 run 目录）
python -X utf8 p4_ablation.py list
python -X utf8 p4_ablation.py flags  --combo lane_off
python -X utf8 p4_ablation.py verify --combo lane_off --run-dir runs/<T> [--baseline runs/<T2>]

# 7) 轻量 live 冒烟（可选，整链一次）
python -X utf8 p4_smoke.py --slot 0 --tag P4SMK --rounds 2
```

- **回退点** = 本轮完成点：删 `p4/` 目录即完全回退（零外部依赖；不动任何共享资产）。
- **唯一进度源** = 本档 + `P4_RUNS_STATUS.md`（运行台账 append）。

---

## 附 A：文件清单（14 件）

| 文件 | 定位 |
|---|---|
| `p4_lib.py` | 端口/环境/种子/生命周期管道（共享栈避让 + 账本隔离 + SlotLock） |
| `p4_judges.py` | 全部 P4 新增判据（纯函数；阈值常量含标定注释） |
| `p4_run_one.py` | arm 包装器（import 复用 + 兼容面断言 + 崩溃落盘） |
| `p4_seq.py` | 单实例长轮编排（OFF 累积 / recon / comfort / guard） |
| `p4_dual.py` | 双实例 solo/parallel harness（重叠/互扰/守卫） |
| `p4_analyze.py` | v3 冻结 + 轮首剥离 + 死轮/滞后/单调 + 一致性复算 |
| `p4_comfort.py` | 自然舒适探针（输入回声/滚动跟随/抗回拉/longtask） |
| `p4_recon_probe.py` | 对账 8 案 live 探针 |
| `p4_recon_matrix.json` | 对账 7 条映射表（判据/自检/预期红绿） |
| `p4_ablation.py` | 消融矩阵工具（flags/verify/fill） |
| `p4_abl_matrix.json` | 组合表（含 `smooth` 插槽） |
| `p4_redfirst.py` | 红先证两跑（13 反事实 + 10 正向组） |
| `p4_selfcheck.py` | 观测发生性自检库 + selftest |
| `p4_smoke.py` | 轻量 live 冒烟 + 竞争门 |

## 附 B：任务边界合规声明

- 零产品码改动、零 `public/**`、零 `.trae/rules/**`、零核/桥改动、零 `.trae/specs/**` 与 `.trae/documents/**` 写入；未 commit。
- 共享脚本只读（import 复用 + 兼容面断言）；所有落盘均在 `b2/p4/**`。
- 与主链 P3 并行纪律：live 冒烟触发前先过竞争门；本次实测竞争 ⇒ 推迟登记（§4.4/§6-1）。
