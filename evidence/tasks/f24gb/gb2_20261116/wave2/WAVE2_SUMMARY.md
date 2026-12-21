# GB2 Wave2 收口摘要（WAVE2_SUMMARY）

> 组：f24-golden-baseline / GB2 全量 live / **Wave2（解锁后重跑）**。日期：2026-11-18。
> Lead：主线程。叶：L-A（fixture/preflight）、L-B（query 面）、L-C（live 执行）。
> 状态：**未宣称** B2 / RT2 / A2 / GB1 / CP-GB-* / 136 / 基线可信闭合。六值原样；`BLOCKED` / `UNDECIDABLE` 未写成 PASS。

## 1. 一句话结论

**Wave1 的大面积 UND 主因不是「实例 agent 未绑定模型」，而是器械 D-T2（读层只吃裸数组，prokaryon 返回 `{sessions:[…]}`）**。修好解析器后，B2 取得 **4 PASS / 3 UNDECIDABLE**；RT2 仍 **20 UND + 1 BLOCKED + 1 PASS**（查询面缺口是真实产品缺口，不是测试阻塞）；A2 由 `BLOCKED(resource)` 变为 **FAIL(D-T5 陈旧 oracle)**——**产品红 0**。

## 2. 拓扑与 task_id

| 叶 | 范围 | task_id | 结果 |
|---|---|---|---|
| L-A | 模型绑定 + 15 项前置门 + 红先证 | `ses_e125909bdffe307dThXz88c9bM` | 完成（含一项**前提证伪**） |
| L-B | prokaryon 查询面只读探测 | `ses_e1258ad7dffezi2OclkpUeRiQ` | 完成（5 族清单 + 6 条 PRODUCT_GAP） |
| L-C | B2 + RT2 + A2 live 重跑 | `ses_e121dbe23ffejFsXz4Lrd8RopS` | 完成（六值齐、清理 PASS） |

- 均无嵌套委派。

## 3. 解锁结果（fixture / preflight）

| 项 | 结果 |
|---|---|
| DB 绑定 | dev-45/46/47 `agents.model='deepseek:deepseek-flash'`；**仅 model 列变更**，created_at/updated_at 保留；`bind_audit.json` AUDIT_OK ×3；备份在 `wave2/unlock/agents.db.before_model_bind_dev*` |
| 前置门 | 新增 `preflight_runtime.py`（runtime 派生 + 实际 LISTEN owner，**14 判据不变 + 第 15 项 `instance_agent_model`**）；post_bind **15/15 PASS**（7.5s），pre_bind → `BLOCKED(instance_agent_model_unbound)` |
| 前置门红先证 | RED×3 raised / GREEN×3 pass / 反例 6/6 rejected → `pair_ok=true` |
| live nonce 红先证 | **RED_NOT_CONFIRMED**（未绑定 nonce=1）、GREEN_CONFIRMED（绑定 nonce=1）→ `pair.ok=false` |

### 3.1 关键更正（本波正式采纳）

1. **U-1 前提证伪**：空 `agents.model` 不阻断 agent turn（未绑定实例同样产生 nonce 命中与 assistant 回声）。Wave1 的「模型未绑定 → 13+ 案 UND」归因**错误**。
2. **真根因 = D-T2**：`kernel_sessions()` 只接受裸数组；prokaryon `/session` 返回 `{"sessions":[…]}`、`/session/:id/message` 返回 `{"messages":[…]}` → 静默解析为 0。同一端点实测 **legacy=0 / patched=50**，红先证 C1–C7 `pair_ok=true`（`wave2/live/dialect.py`）。
3. **附加器械事实**：terminal 会话会 409 吞掉 prompt；注入必须真实指针点击「添加会话」（`element.click()` 无效）。
4. **端口事实**：每个 dev 实例额外绑定 `api+1`，故 **相邻 offset 不能并行**（46↔47 = 23379/23380 冲撞；45↔46 = 23378/23379）。下一波须选 **间隔 ≥2** 的 offset。

## 4. 查询面（L-B）

| 族 | available | 证据 / 缺口 |
|---|---|---|
| record | ✅ | 桥 `GET :8770/api/governance/session/{sid}/submissions` 200；`/submission/{id}/status`、`/child/{sid}/status`、`/api/blackbox/ledger-tail`、`:23336/session` 200 |
| undo | ❌ | `/api/session/{sid}/undo|recovery` 404；桥 revert/unrevert 502（核 404）→ **GAP-1/2/3**（URSL 内核已存在，`u0_http_bridge._ROUTES` 未注册） |
| HSG | ⚠️ 部分 | `signal/latest|log`、`header/context` 200；`/api/hsg/anchor` 404 → **GAP-4** |
| idempotency | ❌ | `/api/idempotency`、`/api/capability/ledger` 404 → **GAP-5** |
| cluster-tree | ✅（派生） | `:23336/session?limit<=200` 行含 `parentID`；`/children` 双源 404 → **GAP-6**（`f34_hang_guard` 消费方需确认） |

- 器械红先证 `pair_ok=true`（kernel `/healthz` 200 vs `/__no_such__` 404；bridge 同）。
- 本波**未新增任何产品端点**；缺口逐条登记，未伪造可用性。

## 5. 逐组结果

### 5.1 B2 抽样（7 案 / 10 registry 点）

| case | 六值 | wall | 关键读数 |
|---|---|---:|---|
| B2S-session-core | **PASS** | 26.0s | 8/8 环；nonce 进核 + DOM；镜像行 1.6s 落地 |
| B2S-delegate | **PASS（再裁定）** | 10.7s | 子会话 `parentID==根`；子 nonce + 父回复回带根 nonce |
| B2S-cluster-tree | **PASS** | 3.8s | 50 行 / 15 边 / 34 根；反查 == 核真值 |
| B2S-reload-reconcile | **PASS** | 34.8s | reload 自检成立（timeOrigin 变 + nav_type=reload）；核真值 2→2 |
| B2S-todo-g2 | **UNDECIDABLE** | 7.0s | eureka 工具集无 `todowrite`（L6/agent-config 缺口）；`6_ui_render` 为 D-T1 假阳性，判据已短路 |
| B2S-d10-delegate | **UNDECIDABLE** | 109.1s | 主 assistant 空回复；D10 oracle 三通道 false；但核内含 Homura 子会话并写锚点 → 「回合结束 ≠ 已尝试委派」 |
| B2S-multiturn | **UNDECIDABLE** | 65.5s | 4 次尝试均未建立多轮链（terminal 吞 prompt / 上交面板吞 Enter / 核侧无会话） |

- 覆盖 10 点（目标下限 10–20 达成）；未执行点：case8、case11/12/13、case18–21、case33–35。
- 产品红 0；PASS 均为各自 oracle 下成立，**不等于 B2 全量闭合**。

### 5.2 RT2（22 案逐案复核）

| 六值 | 计数 |
|---|---:|
| PASS | 1（RT-S5-16 静态器械审计） |
| FAIL | 0 |
| BLOCKED | 1（RT-S5-15，D-T5 三源前提失效） |
| UNDECIDABLE | **20** |

- **口径差已校订**：权威 `wave1/rt2/rt2_ledger.json` = 20 UND / 1 BLOCKED / 1 PASS；委派文本「19 UND」少 1；`wave1/rt2/ledger.json` 的「22 PASS」是 adapter status，不是产品六值。
- **可解锁**：RT-S5-01 达 **2/3 子句**（a: 200 条事件对 `governance_event_log` 2.0.0 零违规；b: status/closure 词表不相交；c 无夹具未执行）。
- **仍阻塞**：S5-03/04/07/08 = PRODUCT_GAP（undo/anchor/idempotency 404）；S5-09/10 无安全夹具；S5-11 单 offset；S5-12/13/14 无基线/store；S5-02/05/06 缺受控窗口；F13 六案同前。
- 结论：RT2 的 UND 主要由**真实产品缺口**与**夹具窗口**构成，不是本波器械问题。

### 5.3 A2（@2048 永久审批）

| 片 | 六值 | wall | child RSS | 归因 |
|---|---|---:|---:|---|
| L3-b | **FAIL** | 45.2s | 1057.0MB | D-T5（`awaiting_human` 陈旧） |
| L3-c | **FAIL** | 192.2s | 1058.3MB | 2 通过 / 1 D-T5 |
| L5-b | **FAIL** | 83.0s | 522.4MB | 3 通过 / 2 D-T5 / 1 D-T3（私有核 :12462 启动超时） |
| L5-a | **FAIL** | 43.3s | 506.2MB | 杀核恢复 PASS；桥投影重建 FAIL（D-T5 断言 + D-T2 桥锚定死 4096） |
| L5-c | **UNDECIDABLE** | — | — | `si_not_provisioned` 维持 |

- 审批引用：`f24-GB2-2048-PERMANENT-20261116`；均未超 2048。
- **产品红 0**：真实响应为 `decision=allow, rationale="GN-004 观察入口：无授权语义，无需人类裁决"`，而断言仍在等 `awaiting_human`（5 处）。
- 重要变化：A2 从 Wave1 的 `BLOCKED(resource)` 推进到**可判定**——2048 口径确实解锁了资源门，暴露的是 oracle 陈旧。

## 6. 资源 / 清理

| 项 | 值 |
|---|---|
| avail_min | **5342MB** @17:23:19（双实例 boot 瞬态，**2/100 采样 <6144**：17:22:41=5687、17:23:19=5342）；清理后 11750MB；18:28 二次踩门 5149MB **被门拦下未 spawn** |
| CPU max | **91%** @17:55:16（**5/100 采样 >80%**：17:45:59/17:47:51/17:55:16/17:55:54/17:58:22；非连续，含他路负载与模型回合） |
| 内存 max | **81%**（**1/100 采样 >80%**，即 17:23:19 双实例 boot 瞬态） |
| 实例树 RSS max | dev-47 **1561MB**（boot 峰值）、dev-46 1302MB |
| child RSS max | **1058.3MB**（L3-c） |
| adapter RSS max | 29.2MB |
| 采样 | 99 条（17:20–18:19，每 30s） |
| mem-cleaner | 手动 WinMemoryCleaner 1 次（5756→11750MB）；F40 `--mem-cleaner` 0 次（`relieved=false` 路径未采用） |

- 共享面 owner 前后：核 23336 `9712→9712`、桥 8770 `28480→28480`、人类 Cherry 23333 `19856→19856`（未重启/未替换/未触碰）。
- 清理：dev-46/47 按自身 launcher PID 树 `taskkill /T /F`；5219/9379/23379 与 5220/9380/23380 全 FREE；dev-45 未 boot；`pids_still_alive=[]`；本叶孤儿 0。
- 未触碰：dev-58（5231/9391/23391）、产品源码、`public/**`。

## 7. 资源门违规/踩线登记

1. 双实例 boot 瞬态 avail 5342MB < 6144（**2/100 采样**：17:22:41=5687、17:23:19=5342；未在该时刻 spawn 新 case）。
2. CPU **5/100 采样 >80%**（max 91%，非连续；含他路负载与模型回合），内存 **1/100 采样 >80%**（max 81%，双实例 boot 瞬态）——**超过 80% 目标**；随后回落到 <80% 才继续加宽。
3. 均已如实登记，未改写为 PASS；后续按 R-9（boot 前先清理、串行启动）缓解。

## 8. 残余（逐条）

| # | 项 | 六值 | owner | 最小下一步 |
|---|---|---|---|---|
| R-1 | A2 5 处 `awaiting_human` 断言（GN-004 已 2.0.0 无授权语义） | D-T5 | A2 测试 owner | 改判据后复跑（须重红先证） |
| R-2 | B2 multiturn 多轮链未建立 | UNDECIDABLE | L-C 后续 | 用 fresh composer + 非相邻 offset |
| R-3 | D10 判定层把「空回合」当「已尝试」+ 子会话镜像行缺失 | D-T2/D-T5 | f39/f27 + D10 owner | 修判定层后复跑 |
| R-4 | eureka 工具集无 `todowrite` | L6/agent-config | agent 配置 owner | 确认是否为设计（如为设计则 B2 todo 点标 N/A） |
| R-5 | `6_ui_render` 面板判据假阳性（D-T1） | D-T1 | B2 测试 owner | 修判据（本波已短路，无假绿） |
| R-6 | undo / idempotency / HSG anchor 端点缺席 | PRODUCT_GAP | 产品侧（人类裁决） | 接线 URSL undo 或登记已知缺口 |
| R-7 | `/session/:id/children` 404 | PRODUCT_GAP | f34 owner | 树可派生，不阻塞本波 |
| R-8 | 相邻 offset 不能并行（api+1 冲撞） | 器械/环境 | lead | 下一波选间隔 ≥2 offset（如 46/48 或 45/47） |
| R-9 | boot 峰值踩资源门 | 环境 | lead | boot 前先清理、串行启动 |
| R-10 | B2 未执行点（case8/11/12/13/18–21/33–35） | 未执行 | L-C 后续 | 下一波补点 |

## 9. 下一波建议（速度优先）

1. **A2 改判据（最高杠杆）**：5 处 `awaiting_human` → GN-004 2.0.0 的 `decision=allow` 语义；改完可把 4 个 FAIL 转成真判定（可能变 PASS，也可能暴露真红）。
2. **选非相邻 offset 并行**（46/48 或 45/47），避免 api+1 冲撞；起实例前先清内存。
3. **B2 补到 18–20 点**：优先 case8/11/12/13/18–21/33–35；multiturn 用 fresh composer 重试。
4. **RT2 不再指望查询面自愈**：20 UND 中 4 案是 PRODUCT_GAP，需人类裁决是否接线 URSL undo；其余是夹具窗口（S5-09/10/11/12/13/14）与 D-T5（S5-15）。
5. **d10 判定层**修正后再判；未修前维持 UNDECIDABLE，不判产品红。
