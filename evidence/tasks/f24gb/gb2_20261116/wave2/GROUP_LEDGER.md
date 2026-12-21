# GB2 Wave2 · 组账（GROUP_LEDGER）

> 与 `GROUP_CONTRACT.md` 同批。append-only。六值原样；`BLOCKED/UNDECIDABLE` 不写 PASS。

## 1. task_id 链（主线程捕获，逐字）

| 节点 | subagent_type | actual_agent_id (task_id) | 用途 | 状态 | 第二落点 |
|---|---|---|---|---|---|
| L-A fixture/preflight | general | `ses_e125909bdffe307dThXz88c9bM` | 模型绑定 + 15 项前置门 + 红先证 | completed | `wave2/unlock/UNLOCK_REPORT.md` |
| L-B query probe | general | `ses_e1258ad7dffe9zi2OclkpUeRiQ` | prokaryon 查询面清单 | completed | `wave2/query/QUERY_REPORT.md` |
| L-C live 执行 | general | `ses_e121dbe23ffejFsXz4Lrd8RopS` | Wave2 重跑 | completed | `wave2/live/LIVE_REPORT.md` |

- 均无嵌套委派（叶自述「未再委派子代理」）。

## 2. 解锁结果（主线程只读核验）

| 项 | 结果 | 证据 |
|---|---|---|
| dev-45/46/47 `agents.model` | `deepseek:deepseek-flash`（仅 model 列变更，created_at/updated_at 保留） | `unlock/bind_audit.json`（AUDIT_OK ×3）、`model_bind_dev*.json`、备份 `agents.db.before_model_bind_dev*` |
| 前置门（post_bind, offset 45） | **15/15 PASS**（7.5s） | `unlock/preflight_runtime_45_post_bind.json` |
| 前置门（pre_bind） | 1–14 PASS，15 `instance_agent_model` FAIL → `BLOCKED(instance_agent_model_unbound)` | `unlock/preflight_runtime_45_pre_bind.json` |
| 前置门红先证 | RED×3 raised / GREEN×3 pass / 反例 6/6 rejected → pair_ok=true | `unlock/preflight_red_first.json` |
| live nonce 红先证 | **RED_NOT_CONFIRMED**（未绑定 nonce=1）；**GREEN_CONFIRMED**（绑定 nonce=1）→ `pair.ok=false` | `unlock/nonce_pair_dev45.json` |
| dev-45 释放 | 5218/9378/23378 无监听，pids_alive=[] | `unlock/stop_dev45.json` |

### 2.1 关键更正（主线程采纳）

- **Wave1「实例 agent `model=''` 阻断 agent turn」前提被证伪**：未绑定实例注入后内核 nonce 命中 1、assistant 回声成立。
- Wave1 B2/RT2 大面积 UND 的**真根因 = D-T2 器械缺陷**：`kernel_sessions()` 只接受裸数组，prokaryon 返回 `{"sessions":[...]}` → 静默解析为 0 会话。
- 附加器械事实：terminal 会话会 409 吞掉后续 prompt；注入前须真实指针点击「添加会话」取新会话（`element.click()` 无效）。
- 对 Wave2 的含义：B2/RT2 的 UND 应以**修好解析器后重跑**为准，不得沿用 Wave1「模型未绑定」归因。

## 3. 查询面清单（L-B）

| 族 | available | 端点 / 状态 | RT2 影响 |
|---|---|---|---|
| record | ✅ | `:8770/api/governance/session/{sid}/submissions` 200；另 `:23336/session`、`/session/{sid}/message` 200 | S5-01 可解锁 |
| undo | ❌ | `/api/session/{sid}/undo|recovery` 404；桥 revert/unrevert 502（核 404） | S5-03/04/07/08 仍阻塞 |
| HSG | ⚠️ 部分 | `/api/hsg/signal/latest|log`、`/api/hsg/header/context` 200；`/api/hsg/anchor` 404 | 部分可用 |
| idempotency | ❌ | `/api/idempotency`、`/api/capability/ledger` 404 | 相关案维持 UND |
| cluster-tree | ✅（派生） | `:23336/session?limit<=200` 行含 `parentID`（123 会话/58 根/65 边）；`/children` 双源 404 | S5-02/05/06 部分 |

- 器械红先证 `pair_ok=true`（kernel `/healthz` 200 vs `/__no_such__` 404；bridge 同）。
- PRODUCT_GAP：GAP-1…GAP-6（见 `query/PRODUCT_GAP.md`），含「URSL undo 内核已存在但 `u0_http_bridge._ROUTES` 未注册」——**产品面待人类裁决，本波不改**。

## 4. Wave2 逐案（L-C 回填）

| 组 | 计划 | PASS | FAIL | BLOCKED | UNDECIDABLE |
|---|---:|---:|---:|---:|---:|
| B2 抽样 | 10–20 点（7 案 / 10 点） | 4 | 0 | 0 | 3 |
| RT2 续跑 | 22 案逐案复核 | 1 | 0 | 1 | 20 |
| A2 资源类 | L3-b/L3-c/L5-b + L5-a 归因 | 0 | 4 | 0 | 1（L5-c） |

- B2 PASS：session-core / delegate（再裁定）/ cluster-tree / reload-reconcile；UND：todo-g2 / d10-delegate / multiturn。
- RT2：S5-01 达 2/3 子句；S5-03/04/07/08 = PRODUCT_GAP；S5-15 = BLOCKED(D-T5)。
- A2：4 FAIL 均为 D-T5 陈旧 oracle（`awaiting_human`）+ 1 D-T3；**产品红 0**；L5-c 维持 `si_not_provisioned`。

## 5. 资源（L-C 回填）

| 项 | 值 |
|---|---|
| avail_min | **5342MB** @17:23:19（双实例 boot，**2/100 采样 <6144**；清理后 11750MB） |
| child RSS max | **1058.3MB**（L3-c @2048 审批） |
| 实例树 RSS max | 1561MB（dev-47 boot 峰值）；两实例合计最大 2472MB |
| CPU max | **91%** @17:55:16（**5/100 采样 >80%**，非连续） |
| 内存 max | **81%**（**1/100 采样 >80%**，双实例 boot 瞬态） |
| 采样数 | 99 条（每 30s，17:20–18:19） |
| mem-cleaner | 手动 WinMemoryCleaner 1 次（5756→11750MB）；F40 `--mem-cleaner` 0 次 |
| 清理 | dev-46/47 自身 PID 树精确清理；端口全 FREE；孤儿 0；共享面 owner 不变 |

## 6. 残余（当前已知）

| # | 项 | 六值 | owner | 最小下一步 |
|---|---|---|---|---|
| W2-1 | undo / idempotency 端点缺席（GAP-1/2/3/5） | PRODUCT_GAP | 产品侧（人类裁决） | 接线 URSL undo 或登记为已知缺口 |
| W2-2 | `/session/:id/children` 404（GAP-6） | PRODUCT_GAP | f34 owner 确认 | 树可派生；不阻塞本波 |
| W2-3 | RT2 ledger 口径 19 vs 20 UND | 读数差（已校订：20） | L-C | 已统一为 20 UND / 1 BLOCKED / 1 PASS |
| W2-4 | Wave1 UND 归因需按 D-T2 更正 | 文档 | lead（本账 §2.1 已记） | 收口摘要引用本账 |
| W2-5 | 相邻 offset 不能并行（每实例还绑 api+1） | 环境/器械 | lead | 下一波选间隔 ≥2 的 offset |
| W2-6 | A2 5 处 `awaiting_human` 陈旧断言 | D-T5（非产品红） | A2 测试 owner | 按 GN-004 2.0.0 `decision=allow` 改判据后复跑（须重红先证） |
| W2-7 | undo / idempotency / HSG anchor / `/children` 404 | PRODUCT_GAP | 产品侧 / f34 | 人类裁决是否接线 |
