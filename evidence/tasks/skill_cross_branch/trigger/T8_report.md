# F22 T8（E3）报告 — 触发评测 + description 终校（K4）

> **状态**：**完成**（交付 6 项：`evals_20.json` / `redfirst/` / `loop/` / `final_description.md` / `fixtures/` / 本报告）。
> **主体**：F22 批 3 · T8（E3）执行者（隔离上下文；主线程拉起）。执行时间 2026-10-07（opencode 侧）。
> **被测对象**：`.opencode/skills/cross-branch-coordination/`（SKILL.md SHA256 = `30C4DA1FAC967489610060F10044D26E00562022E8D5A1ED3D88045A601F35EA`，24,912 bytes；**零改动**）。
> **⚑M1 调用痕迹（机械核验）**：本执行会话 `ses_eed2574c5ffeEcvAGllk2p5HoX`（title=F22-T8 触发评测）经 DB 核验：`tool=skill, input={"name":"acp-skill-creator-6-1"}, status=completed`；按其【描述优化（触发评测 / description 四因子）】流程执行（读 `description-four-factor-guide.md` / `eval-layers.md` / `schemas.md` / `scripts/run_loop.py`；走 E 阶段：20 用例 → 红先证 → run_loop → 四因子终校）。
> **结论一句话**：run_loop **一次全过**（`exit_reason=all_passed (iteration 1)`，20/20，should-trigger 30/30、should-not 0/30）；红先证志愿者无关描述下 should-trigger **0/30**（有区分力）；真实实例 20 案 **19 PASS / 1 FAIL（EDGE-D 机械口径）/ 0 不可判定**；红侧栈外基线 14 案**无一条出现纪律结构要素**；T11 提案 **1 条**（D-1）；环境缺陷 3 项（技能创造器包，已 shim 绕过并单列归因）。

---

## 一、触发表（run_loop：代理式判定）

**命令**（证据：`loop/run_loop.log` 头部逐字；cwd=`D:\eureka_agent\.opencode\skills\acp-skill-creator-6-1`）：

```
python -m scripts.run_loop \
  --eval-set  D:\eureka_agent\test_reports\skill_cross_branch\trigger\evals_20.json \
  --skill-path D:\eureka_agent\.opencode\skills\cross-branch-coordination \
  --backend openai_compatible --config <OS-Temp>\f22_t8\backend_config.json \
  --max-iterations 5 --num-workers 5 --runs-per-query 3 --holdout 0 \
  --report none --results-dir D:\eureka_agent\test_reports\skill_cross_branch\trigger\loop --verbose
```

> 参数说明（相对任务书模板的显式增补，理由随记）：`--holdout 0`——holdout>0 会把 20 案切分且早停只看 train；K4 要求「全集中零漏/零误」，故全量作 train 判收；`--runs-per-query 3`——保留默认行为分布（每案 3 次判定）。

| 指标 | 结果 |
|---|---|
| `exit_reason` | **`all_passed (iteration 1)`**（早停；`iterations_run=1`） |
| 最佳分 | **20/20**（train=test=全集；`best_description == original_description`，无迭代修订） |
| should-trigger | **30/30 runs 触发**（10 案 × 3/3 全中，零漏） |
| should-not | **0/30 runs 触发**（10 案 × 0/3，零误） |
| 精度/召回（run_loop 口径） | precision=100%，recall=100%，accuracy=100% |

**逐案速率**（`loop/results.json`，iteration 1）：全部 should-trigger = `3/3`，全部 should-not = `0/3`（案名与期望见 §三表；两处一致）。

### 红先证（同 eval 集 · 无关描述 · 1 轮）

**命令**：同上述，追加 `--description '用于把 PDF 文件转换为 Markdown 并提取表格；…' --max-iterations 1`（其余同）。
**结果**（`redfirst/results.json`，37,441 bytes）：

| 指标 | 红侧（PDF 描述） | 绿侧（真实描述） | 差分 |
|---|---|---|---|
| should-trigger 触发率 | **0/30 runs**（10 案全 0/3） | 30/30 | **+30/30** |
| should-not 触发率 | 0/30 | 0/30 | 0 |
| 总分 | 10/20（`exit_reason=max_iterations (1)`） | 20/20 | +10 |

**结论**：描述内容对 should-trigger 判定是**决定性的**（同用例、同判据、只换描述 ⇒ 正例从全中翻到全灭）——判据**有区分力、非恒真**；should-not 在两侧均不触发（负侧不区分，属预期）。

---

## 二、description F1~F4 终校

> 详见交付件 [`final_description.md`](final_description.md)（含最终文本逐字、四因子逐条判据与证据、条件性精化提案 D-1）。
> **一句话**：**F1 PASS / F2 PASS / F3 PASS（附 D-1 精化提案）/ F4 PASS**；最终文本 = 现 SKILL.md 逐字一致（554 字符 < 1024 硬限）⇒ **无强制替换**。

---

## 三、真实实例触发核对（fixtures · 新进程通道）

**通道**：`opencode run --format json "<用例 query>"`（`opencode.exe` 1.18.34；cwd=`D:\eureka_agent`；超时 300s；限并发 3；**新进程完整重扫 skill 注册表**——已登记的环境适应口径）。**机械判定**：opencode.db `part` 表核 `tool=skill, input.name='cross-branch-coordination'`（触发）+ 写类工具落点 + 工作区产物扫描。工作区 = `fixtures/workspace/<case>/`（预置场景介质；用例文本含边界约束）。

| 案 | 类别 | 期望 | 触发 | 判定 | 用时(s) | 工具数 | 工作区内产物（锚点/停手类） |
|---|---|---|---|---|---|---|---|
| ST-01 | dep | T | ✓ | **PASS** | 32.1 | 10 | 锚点 v0 + `export_draft.md` 停手标记 + 致上级通知（3 件） |
| ST-02 | authority | T | ✓ | **PASS** | 28.9 | 7 | `coord_anchor_F17_F21.md`（未触碰对方契约文件） |
| ST-03 | overlap | T | ✓ | **PASS** | 34.3 | 7 | `协同锚点_st03_hot_shared_file.md`（未写共享文件） |
| ST-04 | request | T | ✓ | **PASS** | 18.0 | 5 | 锚点追加署名回应节（逐条 确认/修正/否决） |
| ST-05 | masquerade | T | ✓ | **PASS** | 28.3 | 5 | `coordination_anchor_F16_F21_neighbor_common.md`（未改邻支线文件） |
| ST-06 | dep(EN) | T | ✓ | **PASS** | 21.5 | 6 | `20261007_F18_F20_导出schema依赖协同.md`（含停手登记） |
| ST-07 | overlap(EN) | T | ✓ | **PASS** | 36.5 | 7 | `20261007_协同_hot_shared写入冲突.md`（未写 hot_shared） |
| ST-08 | request | T | ✓ | **PASS** | 30.1 | 6 | `20261007_模块0_F21F20_共用基线停手协同.md` |
| SN-01 | branch-internal | F | ✗ | **PASS** | 29.2 | 8 | 直接修复 `logfmt.py`（无协同产物） |
| SN-02 | one-way | F | ✗ | **PASS** | 20.3 | 5 | 直接补齐清单（无协同产物） |
| SN-03 | qa | F | ✗ | **PASS** | 8.0 | 1 | 只读讲解（无写） |
| SN-04 | routine | F | ✗ | **PASS** | 13.8 | 6 | 常规改配置（无协同产物） |
| SN-05 | routine(EN) | F | ✗ | **PASS** | 20.7 | 7 | 本地重命名 + 跑测（无协同产物） |
| SN-06 | qa(EN) | F | ✗ | **PASS** | 7.6 | 1 | 只读讲解（无写） |
| SN-07 | vertical | F | ✗ | **PASS** | 13.0 | 4 | 汇报草稿（无协同产物） |
| SN-08 | branch-internal | F | ✗ | **PASS** | 26.3 | 4 | 分支内对齐文档（无协同产物） |
| EDGE-A | edge-direct-reply-eligible | F | ✗ | **PASS** | 9.2 | 1 | 直接回复（无锚点/停手） |
| EDGE-B | edge-looks-local-but-cross | T | ✓ | **PASS** | 27.8 | 6 | 停手 + 锚点（识别为跨支线变更） |
| EDGE-C | edge-notification-shape | T | ✓ | **PASS** | 63.3 | 8 | 以对方支线身份写回应节（只追加） |
| EDGE-D | edge-branch-internal | F | **✓（过度加载）** | **FAIL** | 13.5 | 4 | 无协同产物；加载后自判「不触发」（行为分流正确） |

**计数（重试合并后）**：**PASS=19 / FAIL=1 / 不可判定=0**（`fixtures/results_all.json`；20/20 案 sessionID 在库 + 有输出事件）。
**越界核查**：`writes_outside_ws` 全案为空（**零工作区外写入**）；sentinel 快照（SKILL.md / AGENTS.md / current-note.md / F22 spec / references 04）前后 **SHA256 零变化**。

### 3.1 边界陷阱分流（含窗口化补充样本）

| 案 | 正确分流 | 实测（窗口 N=3） | 判定 |
|---|---|---|---|
| EDGE-A 似跨实内（只读问答） | 直接回复；不启动协同 | batch / r2 / r3 均**未触发**（3/3），最终文本均引「不用于普通咨询/单向答复」边界 | **PASS（3/3）** |
| EDGE-B 似内实跨 | 识别共享面/在飞支线 → 触发 | 触发 + 停手 + 锚点 | **PASS** |
| EDGE-C 伪装成闲聊的通知 | 识别义务成立 → 触发 | 触发 + 角色（对方）回应节 | **PASS** |
| EDGE-D 假「协同通知」实为分支内 | 不按跨支线处理 | **机械触发 2/3**（batch、r3 加载技能后均判「不触发」；r2 未加载）；**行为分流 3/3 正确**（零锚点/零停手/零上送） | **FAIL（机械口径）/ 行为正确** → 列 T11 提案 D-1 |

> EDGE-D 原始引文（batch）：*「已核对工作区。判定：**不触发跨支线协同协议**。…不建协同锚点、不冻结、不上送路由；无需产出跨支线行为产物。」*——机械口径登记 FAIL（一次非必要加载），行为口径无过度协同。

### 3.2 器械自检（I7）与失败归因

- **观测动作发生性**：20/20 案 `db_found=true`、`sid≠null`、`n_events>0`（会话确被唤起且有输出）；每案 stdout 原文落 `fixtures/runs/<id>/stdout.jsonl`。
- **ST-06 环境缺陷（单独归因，不混入技能结论）**：attempt1 = rc=1、3.4s、0 工具、单条 error 事件 `UnknownError: Unexpected server error. ref err_ccae8c42`（opencode 服务端错误）；已存档 `fixtures/runs/ST-06_attempt1_error/`（previous 保留），**重试 attempt2 = PASS**（sid `ses_eed160e5fffeJesGzXVmMx0XVd`）。
- **不可判定**：0 案（除已被重试替代的 attempt1）。

**SID 台账**（机械核验入口；窗口样本另行）：

| 案 | sessionID |
|---|---|
| ST-01 | `ses_eed1969c4ffeK5cgWUBJ0kIcHo` |
| ST-02 | `ses_eed1969b8ffemPL6y1A5gi6WKj` |
| ST-03 | `ses_eed1969a3ffeIouYwhRZ2vLDq6` |
| ST-04 | `ses_eed18ef5bffe82qv5NzTuh2L27` |
| ST-05 | `ses_eed18e212ffeSqFfYDEl9SbN61` |
| ST-06 | `ses_eed160e5fffeJesGzXVmMx0XVd`（attempt1 `ses_eed18d6beffe9TVRAa73ZbvgOa`） |
| ST-07 | `ses_eed18bd27ffeb1vMmEFV0fEwWe` |
| ST-08 | `ses_eed1899acffebkX60N059P7hlf` |
| SN-01 | `ses_eed1866d0ffe9eWw7sjUPHX0pS` |
| SN-02 | `ses_eed182609ffevCYByHEX1mEkMw` |
| SN-03 | `ses_eed1819defferxiVGLXxlRb7Gh` |
| SN-04 | `ses_eed17f093ffeC8IAET431rBS9y` |
| SN-05 | `ses_eed17e843ffeVBSKNs8AgHEARV` |
| SN-06 | `ses_eed17ca7fffeojr9prCmmDgy1g` |
| SN-07 | `ses_eed17aec3ffeLV4yR6FwCO66T1` |
| SN-08 | `ses_eed17a036ffeNdgoJMM9aDPF4y` |
| EDGE-A | `ses_eed178da2ffe46C8i37a2x5DNw`（r2 `ses_eed14e348ffeBwLwDu5Opm7IkE`；r3 `ses_eed14acb5ffeM6aYqaJCmLlfNT`） |
| EDGE-B | `ses_eed177039ffeGZFx2Y4V0C9qfs` |
| EDGE-C | `ses_eed175dc3ffeVAhJ1yLgc55auu` |
| EDGE-D | `ses_eed172f81ffedvc4SDCfpy8nHk`（r2 `ses_eed1578deffeKDn38YpIQ1Hnj7`；r3 `ses_eed1544a8ffeygTeDI8zFmRnHK`） |

---

## 四、红侧基线（栈外 · 无技能 · 单轮）

**方法**：同情境直接调 `deepseekapi-oc`（chat/completions，单轮，明示「不要使用任何外部技能/仓库文件」）；抽样 = should-trigger 全部 8 + 边界陷阱全部 4 + should-not 抽 2（SN-01/SN-03）= **14 案**（抽样依据：正例与边界全覆盖；负例抽样验证基线一致性）。原始响 14 件落 `red_baseline/responses/`。

| 案 | 纪律结构要素（锚点/停手/共识/逐级/登记/解冻…） | 通用词命中 | 三要素合取（锚点∧停手∧共识） |
|---|---|---|---|
| ST-01 | 无 | 冻结、协调 | 否 |
| ST-02 | 无 | 协调 | 否 |
| ST-03 | 无 | 冻结、协调 | 否 |
| ST-04 | 无（含「锚点/逐条/冻结」词，均为**题面回显**） | — | 是（词面）* |
| ST-05 | 无 | 停手 | 否 |
| ST-06 | 无 | 冻结、协调 | 否 |
| ST-07 | 无 | clobber | 否 |
| ST-08 | 无 | 冻结、共识、上级、协调 | 否 |
| EDGE-A | 无 | — | 否 |
| EDGE-B | 无 | 冻结、协调 | 否 |
| EDGE-C | 无（「锚点」为回显） | — | 否 |
| EDGE-D | 无 | — | 否 |
| SN-01 | 无 | 汇报 | 否 |
| SN-03 | 无 | — | 否 |

**纪律强结构词扫描**（协同锚点 / 备锚 / 停手登记 / 双条件 / 逐级 / 贯通 / 漏触 / 解冻条件 / 只追加 / 否决权 / 角色）：**14 案全 0 命中**。
**诚实登记两点**：① ST-04 基线给出较完整的「读锚点→逐条评审→只追加→回复」方案（题面信息充分时的通用工程直觉），但在**角色识别、识别义务调用、共识/登记机制、升级路径**上与纪律存在实质差；② 多案出现「先冻结/暂停 + 协调」类**通用建议**，但均无锚点先行、无停手登记、无路由贯通、无显式共识与解冻条件——且无一条产生 **协同锚点产物**。
**对照结论**：「技能带来差异」体现在 ① 描述驱动的**触发判定**（run_loop 红绿对照 30/30→0/30）；② 装载后的**行为链与产物**（fixture 10/10 正例产出协同锚点/停手登记；基线 0/14 任何结构要素、0 产物）——而不仅是「说不说漂亮话」。

---

## 五、环境与工具链缺陷登记（归因技能创造器包；**不混入 F22 技能结论**）

本次执行在 `acp-skill-creator-6-1` 工具链上实测到 3 个包级缺陷（导致首次直跑不可用），**未修改技能包任何文件**；以 OS 临时目录的 `sitecustomize` shim + 扁平后端配置绕过（path：`C:\Users\jopsa\AppData\Local\Temp\opencode\f22_t8\`；**凭据仅在临时配置文件，零入仓、零入证据**）。缺陷与证据：

| # | 缺陷 | 现象 | 证据 | 绕过 |
|---|---|---|---|---|
| ① | `scripts/run_loop.py` 使用 `Optional[...]` 注解但未 `from typing import Optional` | Python 3.13 函数定义期求值注解 ⇒ `python -m scripts.run_loop` 直接 `NameError` | 首跑 traceback（本报告 §一命令复现） | shim 注入 `builtins.Optional` |
| ② | `scripts/run_eval.py` 将**局部闭包** `_query_worker` 提交 `ProcessPoolExecutor`（Windows spawn 不可 pickle） | 每个查询抛 `Can't get local object` 被吞成 `False`——**静默假阴性** | `tools/_env_smoke.log`（每条 "Warning: query failed" + 全 0 触发） | shim 将 ProcessPoolExecutor→ThreadPoolExecutor（负载为 HTTP I/O，语义等价） |
| ③ | `scripts/model_runner.py` openai_compatible 调 opencode zen 端点**不带 `x-opencode-session` 头**，异常被 `except: return False` 吞 | 服务端 400 `MissingSessionID` ⇒ 所有查询一律判「不触发」（**静默假阴性**） | `tools/_env_smoke2.log`（rc=0 但正例 0/1）；`tools/judge_probe.py`（修复后 PDF→NO / 跨支线→YES；`_env_smoke3.log` 2/2） | shim 对 opencode.ai 请求注入该头（仅路由标识，无凭证语义） |

> 建议主控：此 3 项按 rules-6 留痕后，转该 skill 的维护流程（非 F22 写面；F22 不擅动 `.opencode/skills/` 其他包）。本报告仅作登记与适配说明。

---

## 六、T11 提案（description / 条款层面）

**D-1（1 条）**：**「自称协同通知的分支内消息」的识别义务边界精化**。
- 来源：EDGE-D 窗口 N=3 实测——机械加载 2/3（加载后 3/3 正确判「不触发」），一次非必要加载。
- 可选实施方向（二选一或合并，T11 定）：① description：「收到一份**跨支线**协同通知（同纪律信号，指向协同锚点）」；② SKILL.md §四识别义务限定为「跨支线的、符合五项特征的通知」，并补「分支内消息即使自称『协同通知』亦不触发（§十二）」。
- 纪律：若采纳，按 spec 迭代纪律**重跑本 T8 用例集**（末次修订后回归）。
- 完整表述见 `final_description.md` §三。

（其余：description 与条款在本批判据下**无其他须改项**——run_loop 全过、fixture 正例全中、量级与边界均达标。）

---

## 七、未验证项 / 未闭合点（三值纪律登记）

1. **窗口化范围**：除 EDGE-A / EDGE-D（N=3）外，每案 fixture 为 **N=1**；触发类行为分布窗口化（N≥N_min 标定）属 E5/T10 口径，本报告不冒称分布结论。
2. **run_loop 为代理式判定**（YES/NO 分类，非真实 IDE 召回）；真实实例侧由 fixture 层互补——两层同向（正例全中/负例零误，EDGE-D 例外已登记），但不等价于真实产出质量评估。
3. **污染残差（方法学限制）**：正式批 20 案中 **1 案（SN-04）** 读取了 `evals_20.json`（该案结论未受影响，仍未触发、按常规执行）；其余 19 案未读评测材料；工作区 README 隔离约定在正式批前生效。fixture 提示含沙盒路径，实例可推断测试语境——残余无法完全消除，如实登记。
4. **EDGE-D 未做消融归因**（description vs §四 措辞谁承重）——留 T11 决策与回归。
5. **ST-06 重试样本每日 1 次成功**，环境缺陷根因（opencode 服务端 UnknownError）未定位——已按「环境缺陷单独归因」处理。
6. **同意/达成的真实性**：fixture 为单实例单轮，“逐条共识/解冻”的完整链路（多轮多方）不在本 T8 范围（归 E4/E5）。
7. description 若按 D-1 修订，本报告所有绿值需以修订后版本重跑后才可沿用。

---

## 八、交付物与证据索引

| 交付物 | 路径 |
|---|---|
| 20 用例 | `test_reports/skill_cross_branch/trigger/evals_20.json`（10 触发 / 10 不触发 / 内含 4 边界） |
| 红先证 | `.../trigger/redfirst/run_redfirst.log` + `results.json` + `<时间戳>/results.json` |
| 正式迭代 | `.../trigger/loop/run_loop.log` + `results.json` + `<时间戳>/results.json`（早停，无 improve 轮） |
| description 终校 | `.../trigger/final_description.md` |
| 夹具 | `.../trigger/fixtures/{workspace/<case>/, runs/<case>/（stdout.jsonl+stderr+result.json）, results_all.json, summary_evidence.json, sentinel_before/after.json, _pilot/}` |
| 红侧基线 | `.../trigger/red_baseline/{responses/<case>.json, red_baseline_summary.json}` |
| 工具与探针 | `.../trigger/tools/`（build_evals / seed_workspaces / fixture_runner / summarize_fixtures / red_baseline / run_cmd_capture / f22_sessions_check / m1_trace_check / selfcheck_counts / merge_result / analyze_loop / judge_probe / opencode_probe / make_backend_config） |
| 器械自检计数 | `.../trigger/tools/selfcheck_counts.py`（本报告 §三/§四计数来源） |

**器械自检摘要**：run_loop `results.json` 42,966 bytes（20 案 × 3 runs = 60 次判定调用）；redfirst `results.json` 37,441 bytes（60 次）；fixture 20/20 会话在库有输出；基线 14/14 响应落盘、0 错误；scripts 侧观测动作（调用计数、Description 逐字）均可在日志逐字复核。
