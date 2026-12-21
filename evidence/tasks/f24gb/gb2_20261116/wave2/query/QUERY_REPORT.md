# QUERY_REPORT · prokaryon 查询面只读探测（GB2 Wave2 · 叶 L-B）

> 生成：2026-11-18 · 叶 L-B（不建下级、不越级宣称闭合）
> 目标：`http://127.0.0.1:23336`（prokaryon，owner PID 9712）+ `http://127.0.0.1:8770`（共享桥，owner PID 28480）
> 证据根：`test_reports/f24gb/gb2_20261116/wave2/query/`；本轮 run tag = `r3`（`probe_inventory.json` 指向 r3 文件；r2/r1 同标签文件保留）
> 唯一执行入口说明：本叶为**纯只读一次性探测**（无实例、无 spawn、无产品码改动），按委派契约自跑并留原始证据；未产生 RT2/GB1 闭合证据。

---

## 1. 五族可用性（结论表）

| 族 | available | 首选端点 | status | shape | 判定 | 证据 |
|---|---|---|---|---|---|---|
| **record** | ✅ true | `GET :8770/api/governance/session/{sid}/submissions` | 200 | `dict{data:{ok,submissions[]}}` | AVAILABLE | `probe_raw/record_bridge_session_submissions_r3.json` |
| **undo** | ❌ false | （无可用只读面）`POST :8770/api/session/{sid}/undo` → 404 | 404 | `dict{error}` | PRODUCT_GAP（GAP-1/2/3） | `probe_raw/undo_bridge_ursl_undo_r3.json` |
| **HSG** | ✅ true（**信号面**） | `GET :8770/api/hsg/signal/latest?session_id=`、`/log?limit=`、`/header/context` | 200 | `dict{data:{card,...}}` / `dict{data:{entries[]}}` | AVAILABLE（anchor/fold 面仍缺，GAP-4） | `probe_raw/hsg_bridge_signal_latest_r3.json` |
| **idempotency** | ❌ false | 仅 `GET :8770/api/capability/semantics`（策略投影，非键存储） | 200 | `dict{capabilities[],count,keySource,...}` | PRODUCT_GAP（GAP-5） | `probe_raw/idem_bridge_capability_semantics_r3.json` |
| **cluster-tree** | ✅ true（**派生**） | `GET :23336/session?limit<=200`（行含 `parentID`，`next_cursor` 分页） | 200 | `dict{sessions[],next_cursor}` | AVAILABLE(derived)；专用 `/children` 缺（GAP-6） | `probe_raw/tree_kernel_session_list_for_derivation_r3.json` |

候选实测计数（每族 ≥2，实际 5–10）：record 7 present / 1 absent；undo 3 present / 7 absent；HSG 3 / 2；idempotency 2 / 3；cluster-tree 2 / 3。

### record 的可用子面（全部 200 实测）

| 端点 | 语义 | 实测 sample |
|---|---|---|
| `GET /api/governance/session/{sid}/submissions` | 按发起会话列出上交投影 | `{"ok":true,"submissions":[]}` |
| `GET /api/governance/submission/{submission_id}/status` | 按上交 id 查事务终态（**未知 id 也 200，返回 `status:"unknown"` + 「未找到上交记录」**） | 见 `record_bridge_submission_status_absent_id_r3.json` |
| `GET /api/governance/child/{sid}/status` | 按治理子会话反查（召回入口） | 200 |
| `GET /api/blackbox/ledger-tail?limit=` | 治理账本尾部 | 200 |
| `GET /api/governance/cross-section` | U2「做到哪了」断面快照 | 200 |
| `GET :23336/session?limit=`、`/session/{sid}/message?after_seq=&limit=` | prokaryon 会话/消息记录（方言：`{sessions,next_cursor}`，非数组） | 200 |

---

## 2. 器械红先证（instrument red-first）

`selfcheck.json`（同一进程、同一分类器）：

| 探针 | 期望 | 实测 | 读数 |
|---|---|---|---|
| `GET :23336/healthz` | 已知存在 → present | **200 / ROUTE_PRESENT** | `selfcheck_kernel_known_present_r3.json` |
| `GET :23336/__no_such__` | 已知不存在 → absent | **404 / ROUTE_ABSENT**（`未知路径`） | `selfcheck_kernel_known_absent_r3.json` |
| `GET :8770/healthz` | 已知存在 → present | **200 / ROUTE_PRESENT** | `selfcheck_bridge_known_present_r3.json` |
| `GET :8770/api/__no_such__` | 已知不存在 → absent | **404 / ROUTE_ABSENT**（`桥接未暴露端点`） | `selfcheck_bridge_known_absent_r3.json` |

**`pair_ok = true`**：分类器在「存在/不存在」两侧都给出区分（恒真或恒假都会使 pair 失败）→ 5 族结论可下。若 `pair_ok=false`，脚本会把全部族写成 `UNDECIDABLE(器械未通过自检)`（本次未触发）。

`adapter.py --selfcheck` 复算同一对：`{"known_present_200":true,"known_absent_404":true,"pair_ok":true}`。

---

## 3. 可用端点清单 + adapter 调用方式

`query/adapter.py`（只读；整轮 60s 墙 / 单请求 10s / 资源门 avail≥6144MB 且 RSS<1024MB / 分页上限 20 页或 5000 会话）：

```powershell
# 单族
python test_reports/f24gb/gb2_20261116/wave2/query/adapter.py --family record --session-id ses_xxx
python test_reports/f24gb/gb2_20261116/wave2/query/adapter.py --family record --submission-id sub_xxx
python test_reports/f24gb/gb2_20261116/wave2/query/adapter.py --family HSG --session-id ses_xxx --limit 10
python test_reports/f24gb/gb2_20261116/wave2/query/adapter.py --family cluster-tree --root ses_xxx
python test_reports/f24gb/gb2_20261116/wave2/query/adapter.py --family undo          # 诚实返回 available=false
python test_reports/f24gb/gb2_20261116/wave2/query/adapter.py --family idempotency   # 同上（附策略投影）
# 全量 + 器械自检
python test_reports/f24gb/gb2_20261116/wave2/query/adapter.py --family all --session-id ses_xxx
python test_reports/f24gb/gb2_20261116/wave2/query/adapter.py --selfcheck
```

输出契约：`{family, available, status, shape, sample, source[], verdict, reason}`；不可用族**不伪装成功**（`available:false` + `PRODUCT_GAP` 原因），超时族为 `TIMEOUT`，绝不与「确证不存在」同形。

`cluster-tree` 派生读数（本机实测）：123 会话 / 1 页 / 58 根 / 65 条父子边；`--root` 可取出单棵子树。

---

## 4. 对 RT2 UND 案的影响面

口径说明（先纠一个读数差）：`wave1/rt2/rt2_ledger.json` 的 **product_verdict** 计数是 **20 UNDECIDABLE / 1 BLOCKED / 1 PASS（22 案）**；委派文字里的「19 案」与之一案之差。`wave1/rt2/ledger.json` 的「22 PASS」是 **adapter status**，不是产品结论——两者不可混用。

### 4.1 由查询面阻塞的 8 案

| 案 | Wave1 阻塞原因 | 本轮查询面 | 判定 |
|---|---|---|---|
| **RT-S5-01** | f39 record/submission query API absent | record **全可用**：会话→上交列表、上交 id→status（未知 id 也给 `status:"unknown"`）、账本尾、断面 | **可解锁**（L-C 可按上述端点重写机判；无「API absent」理由） |
| **RT-S5-02** | multi-run tree not built（cluster nodes=0 / M13 record window absent） | tree **可派生**（parentID 归约）；record 面可用 | **部分可解锁**：树输入已具备；「M13 record window」具体口径需 L-C/owner 确认，仍可能因该窗口定义受阻 |
| **RT-S5-03** | URSL undo/restore API absent | `/undo`、`/recovery` 404（内核存在但未注册）；核无 revert | **仍阻塞**（GAP-1/2/3） |
| **RT-S5-04** | 同上（含 recovery-profile） | 同上；无 recovery-profile 只读面 | **仍阻塞**（GAP-1/2/3） |
| **RT-S5-05** | cluster-tree store/UI nodes absent | 查询面可用（派生树） | **仍阻塞但性质变更**：缺的是 **UI/store 节点**而非查询面；L-C 需重判 |
| **RT-S5-06** | 同上 | 同上 | 同上 |
| **RT-S5-07** | HSG anchor/fold API absent | 信号面可用；`/api/hsg/anchor` 404 | **仍阻塞**（GAP-4）；若案可改判「notary-fold bypass 只依赖 signal log」则由 owner 重定判据，本叶不自决 |
| **RT-S5-08** | idempotency store / IDEM-CAP-01 absent | 无键存储；仅策略投影 | **仍阻塞**（GAP-5）；策略面可作「语义声明」证据，不能替代去重台账 |

### 4.2 与查询面无关的 12 UND + 1 BLOCKED（不变）

`RT-F13-B6-C45`、`C54`、`C55`、`RT-F13-B7-X1`、`X2`、`X5`（器械/fixture）；`RT-S5-09/10`（受保护路径 deny 行 fixture）；`RT-S5-11`（offset 触达范围）；`RT-S5-12`（locale/typecheck 基线）；`RT-S5-13`（冻结 SHA 基线）；`RT-S5-14`（madoka/mode store handle）；`RT-S5-15` = **BLOCKED(test_precondition)**（三源 stale 前提，D-T5）。→ 本轮查询面无助于这些案，**不得**把它们记成「已解锁」。

---

## 5. 时间墙 / 资源 / 无副作用

| 项 | 实测 |
|---|---|
| 整轮实际 | 0.48–0.53 s（墙 = 240 s） |
| 单请求 | 全部 ≤0.03 s（墙 = 10 s） |
| 资源门 | avail 8147.7 MB（floor 6144），本进程 RSS 首次采样修正后 24.5 MB（limit 1024） |
| 无界循环 | 无（36 次单发请求 + 1 次列表复读；adapter 分页硬上限） |
| 子进程 spawn | **0**（无可见窗风险） |
| 无副作用证明 | 会话数 **123 → 123**；伪造 sid `ses_wave2queryprobe_nonexistent` 前后均不存在；所有 POST 均打向不存在会话且核侧无该路由（`run_meta.json.no_side_effect.ok = true`） |
| 共享面 | 23336 / 8770 / 23333 owner 未变；未重启/未 kill；未触碰 dev-58 / dev-64 |

---

## 6. 残余 / 闸门包

1. **Q-1（需裁决）**：GAP-1 的 `/undo|/recovery` 是否在 Wave2 内接线（URSL 内核已存在，只差注册）。本叶不自决。
2. **Q-2（需 owner 确认）**：GAP-6 的 `/session/:id/children` 消费方 `f34_hang_guard` 是否锚定 prokaryon；若是则其终止前树复核恒 fail-closed。当前 `UNDECIDABLE`，不判红。
3. **读数差**：「19 UND」vs ledger 的「20 UND + 1 BLOCKED」——以 ledger 为准，已在 §4 标明，供 lead 校订。
4. **四锚读取**：本叶**未读四锚全文**（叶级只读探测；输入 = 组级契约 + Wave1 证据 + 源码路由表，判据自含）。不声称「四锚已读」。

---

## 7. 状态声明与 task_id

- `task_id`：**本叶不可见**（叶自身无法读取自己的会话 id；按 rules-7-a §四 如实记 `缺失`，由 GB2 lead 从其 `task` 工具结果回填）。
- **未宣称**：RT2 / GB1 / B2 / A2 / 136 / 基线可信闭合；本轮仅产出只读查询面清单与适配探针。
- 六值语义未混用：可用 = `AVAILABLE`；确证不存在 = `ABSENT(404 + 已知签名)`；消费方影响面 = `UNDECIDABLE`；未出现 `PASS` 断言。
