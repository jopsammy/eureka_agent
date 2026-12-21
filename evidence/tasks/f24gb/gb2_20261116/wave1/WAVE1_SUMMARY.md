# GB2 Wave1 收口摘要（WAVE1_SUMMARY）

> 组：f24-golden-baseline / GB2 全量 live / Wave1（2026-11-18）。
> Lead：主线程。叶：L-A2B2（offset 45）、L-RT2（offset 46，未 fallback）。
> 状态：**未宣称** B2 / RT2 / GB1 / CP-GB-* / 136 / 基线可信闭合。六值原样；`BLOCKED` / `UNDECIDABLE` 未写成 PASS。

## 1. 拓扑与窗口

| 叶 | offset | 端口 | task_id | 结果 |
|---|---:|---|---|---|
| L-A2B2（A2 + B2 抽样） | 45 | 5218 / 9378 / 23378 | `ses_e12995556ffe07jtUNflFNtgWD` | 完成（含仪器修复；多项 BLOCKED） |
| L-RT2（RT2 前批） | 46 | 5219 / 9379 / 23379 | `ses_e12990815ffeI4vGdMVOblStYB` | 完成（22 案：1 PASS / 19 UND / 1 BLOCKED / 0 FAIL） |

- 两叶并行，各自独立 dev 实例；单窗口内 chunk 串行。
- 共享面只读：核 **23336 = 9712**（prokaryon；4096 未在听）、桥 **8770 = 28480**、人类 Cherry **23333 = 19856** —— 前后 owner 不变，未重启/未 kill/未替换。
- 他路 dev-58（5231/9391/23391）未触碰。
- 两实例端口已释放：5218/5219/9378/9379/23378/23379 全 FREE（5218 短暂 TIME_WAIT）。

## 2. A2（L3–L5）逐片六值

| 片 | 六值 | 关键读数 | 证据 |
|---|---|---|---|
| L3-a | **PASS** | pytest `tests/integration/test_session_semantics.py` 1 passed（私有核 4044/4054）；21.6s | `a2/a2_evidence/L3/` |
| L3-b | **BLOCKED(resource_rss_high)** | child RSS 1001.7/1013.6MB > 1024 上限 | `a2/adapter_runs/L3-b_r3|r4` |
| L3-c | **BLOCKED(resource_rss_high)** | child RSS 1094.6MB @87s | `a2/adapter_runs/L3-c_r3` |
| L4-g1/g2/g3 | **BLOCKED(D-T5)** | 探针 `locate_session` 假设 `/session` = list；prokaryon 返回 dict → AttributeError | `a2/a2_evidence/L4/` |
| L5-a | **FAIL(caveated)** | kernel kill/restart PASSED；bridge 投影重建 FAILED；基线断言形态不符（需归因，不判产品红） | `a2/a2_evidence/L5/L5-a.txt` |
| L5-b | **BLOCKED(resource_rss_high)** | child 1006.5MB @82s | `a2/adapter_runs/L5-b` |
| L5-c | **BLOCKED(si_not_provisioned)** | 共享 23336/8770 禁杀；SI 24096/28770 未配给 | `a2/ledger.json` |

- A2 汇总：**PASS 1 / FAIL 1(caveated) / BLOCKED 5 / UND 0**。无 runner 的层未被伪造 PASS。

## 3. B2 抽样（6 点；目标 10–20，缺口与原因见 §6）

| 点 | 路径 | 六值 | 关键读数 | 证据 |
|---|---|---|---|---|
| B2S-session-core | `run_b2_session.py --offset 45` | **UNDECIDABLE(D-T3)** | 注入 ok；核侧 nonce 缺失 | `a2/b2_sample/b2_session_core/**` |
| B2S-todo-g2（R3） | `run_b2_todo.py --offset 45` | **UNDECIDABLE(D-T3)** | 同上；面板未观测 | `a2/b2_sample/b2_todo_g2/**` |
| B2S-d10-delegate | `d10_recheck_offset.py --offset 45` | **FAIL(caveated)** | t_decide 95.4s；LIVE1/2/3=false；与 11-16 最终字节 4/4 PASS **冲突**，需复跑归因 | `a2/b2_sample/d10_delegate/**` |
| B2S-e12 | `b05_e12_big_file_probe.py --selfcheck` | **PASS（器械）** | pair_ok；live 未跑 | `a2/b2_sample/e12/**` |
| B2S-e13 | `b05_e13_ledger_burst_probe.py --selfcheck` | **PASS（器械）** | pair_ok；live 未跑 | `a2/b2_sample/e13/**` |
| B2S-e15 | `b05_e15_disposition_probe.py` | **UNDECIDABLE（设计）** | exit 2 NOT_EXECUTED | `a2/b2_sample/e15/**` |

- 五段链骨架：`a2/b2_sample/INDEX.md`。

## 4. RT2 逐案六值（22 案 + 1 replay 套件）

| 组 | 案数 | PASS | FAIL | BLOCKED | UNDECIDABLE |
|---|---:|---:|---:|---:|---:|
| RT-S5（01–14、16；15 未执行） | 15 | 1 | 0 | 1 | 13 |
| RT-F13（B6 C45/C54/C55 + B7 X1/X2/X5） | 6 | 0 | 0 | 0 | 6 |
| RT-F38 replay（套件级） | 1 | 1 | 0 | 0 | 0 |
| **本波单案合计** | **22** | **1** | **0** | **1** | **19** |

- RT-S5-16 = **PASS**（forged_green 拒绝 / missing selfcheck → UND / valid ACCEPT；fake_green_accepted=0）。
- RT-F38 replay = **PASS（套件级真实 RED/GREEN）**：registry 53 案记 45 PASS + 8 UND（历史基线复验，**不计逐案 live PASS**）。
- 19 案 UNDECIDABLE 的共同根因：prokaryon 查询面（record / undo / HSG / idempotency / cluster tree）在 4096+23336 双源均 404 ABSENT，或安全夹具/双 offset 窗口不可得 → **观测未发生**，不得判红/绿。
- RT-S5-15 = **BLOCKED(D-T5)**（三源 oracle 前提失效：cherry 117 行 vs legacy kernel DB 8483 行；prokaryon mirror payload shape invalid fail-closed）。
- RT-S5-14 = **UNDECIDABLE(D-T4)**：真实 UI 双向切换，→chatbox 成功，→eureka 15s 未恢复；pair_ok=false。

## 5. 资源峰值 / 墙

| 项 | A2（45） | RT2（46） |
|---|---|---|
| avail_min（采样） | **6120.1MB**（L5-a 首跑 BLOCKED） | **5659.3MB**（并发 boot 瞬态；run 期 adapter `avail_mb_min=10875MB`） |
| child RSS max | **1094.6MB**（>1024 → BLOCKED） | 50.6MB |
| adapter RSS max | 28.6MB | 29.2MB |
| 实例 RSS | 401MB（preflight） | 151.5MB |
| CPU max | 观测 ~96%（他支线并发，非持续） | 59.7% |
| 单案 wall max | ≤120s（审批 `--approved-overrun --approval-ref f24gb-w1-20261118`） | 22.027s |
| 采样条数 | 22 adapter case + 人工采样 | 10 |

- **资源门实际触及项**：A2 5 次 `BLOCKED(resource_rss_high)`（child >1024）；RT2 窗口采样 1 次 5659.3MB < 6144（boot 瞬态，未在该时刻 spawn case）。均如实登记，未改写为 PASS。

## 6. 未执行 / 阻塞（逐条）

| # | 项 | 值 | owner | 消除尝试 | 最小下一步 |
|---|---|---|---|---|---|
| W1-1 | A2 L3-b/L3-c/L5-b | BLOCKED(resource_rss_high) | GB-A lead / 人类 | fixture 隔离后仍 >1GB | 资源门类别裁定（1536/2048 现只限 renderer/web）或再拆分 |
| W1-2 | A2 L4 g1–g3 | BLOCKED(D-T5) | GB-A lead | 已定位 `/session` list vs dict | 探针兼容 prokaryon dict（须重红先证） |
| W1-3 | A2 L5-a | FAIL(caveated) | GB-A lead + L5 owner | 2 跑（1 BLOCKED avail / 1 FAIL 断言形态） | 干净 madoka 态复跑 + 断言归因 |
| W1-4 | A2 L5-c | BLOCKED(si_not_provisioned) | GB-LIVE lead | 检查 SI 未配给 | 配给 24096/28770 |
| W1-5 | B2 抽样仅 6 点（目标 10–20） | 未执行 | GB-B lead | 11 个候选点均依赖 agent 回合，实例 agent `model=''` 阻断 | 正确 model 绑定 or 显式 model 会话复用；之后补 6–14 点 |
| W1-6 | B2 d10-delegate FAIL 与 11-16 PASS 冲突 | FAIL(caveated) | f39/f27 + GB-B | 首次 25s 静默早退；二次 90s 完成 | 绑模型 + 干净窗口复跑；未复跑前不得判产品红 |
| W1-7 | RT2 19 案 UND | UNDECIDABLE | 模块0/2/3/5 + f13/f39 + GB-RT | 双源 404 探针 + 文件探针 + CDP 在场证明 | 查询面/安全夹具/≥2 owned offset；oracle 适配 prokaryon 镜像 |
| W1-8 | RT-S5-15 | BLOCKED(D-T5) | GB-RT lead | 计数探针证伪 oracle 前提 | 适配 prokaryon 镜像源后重跑 |
| W1-9 | RT-F38 8 案 | UNDECIDABLE | f38 CUI | registry 声明不可机判 | 重型器械（git/550k/重启/CDP 注入窗口） |
| W1-10 | 前置门解析器 stale（kernel 期望 4096，实际 23336） | D-T5 器械 | GB-LIVE lead | 两叶各自建 runtime-derived shim（判据不变，red-first pair_ok） | 把 23336/prokaryon 方言并入 `preflight_offset.py`（测试变更，须重红先证） |
| W1-11 | **证据覆写事故 I-1**：`channelB/live/evidence/b2-session-core/{probe_result.json,progress_local.txt}` 被 15:20 首跑覆盖（11-07 round-1 内容丢失） | 事故（D-T2/流程） | GB-B lead | 后续全部显式 `--out-dir`；旧文件无备份 | 登记为 append-only 违规；不得把该目录旧内容当未污染基线 |

## 7. 主线程独立核验（器械自检口径）

- 证据计数：wave1 下 **45 个 case 目录**，`result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans` **9/9 齐，incomplete=0**；`summary.json` 37 份。
- 证据体量：a2 = 309 files；rt2 = 457 files。
- `orphans.json`：run 级与 case 级均 `orphans: []`；实例按 launcher PID 树精确清理。
- 端口/owner：见 §1；无误杀、无共享面重启。
- 声明：以上为**主线程对文件与端口的只读核验**，不替代叶自身 oracle；数值以叶证据文件为准。

## 8. 下一波建议（速度优先）

1. **先清 fixture（最高杠杆）**：修实例 agent `model=''`（或统一用显式 model 会话）——它是 B2 抽样短fall、D10 冲突、13+ 案 UND 的共同瓶颈。
2. **RT2 主阻塞是 oracle 查询面**：优先给 prokaryon 内核补/适配 record / undo / HSG / idempotency / cluster-tree 查询面（或其 oracle 适配层），否则 RT2 会持续大面积 UND。
3. **前置门解析器升级**：把 `preflight_offset.py` 的 kernel 期望改为 runtime 派生（含 23336/prokaryon 方言）；改后重红先证。
4. **A2 资源类别**：L3-b/c、L5-b 为 child RSS 1.0–1.1GB，建议在 L3 集成层做 **1536 例外申请**（非产品红，不升 2G）。
5. **补 B2 抽样到 10–20 点** + 复跑 D10；B2 全量留后续波次。
6. 保持 2 offset 并行；若 avail 稳定 >8GB 可开第 3 个窗口（47）跑 RT2 续批。
