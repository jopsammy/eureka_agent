# GL-B · WP-04（D2 边界）组级契约与冻结基线

- 日期：2026-11-14（W2 = `WP-02 ∥ WP-04`）
- 角色：**GL-B 组级 lead（D2 与索引注入）**；本波次只做 **WP-04**；WP-03（分片索引 + 注入）留待下一波。
- 性质：**组级契约 / 冻结基线**，不是闭合声明、不产生任何 PASS。
- 上游：`.trae/specs/f37-anchor-discovery/{spec.md §13.1/§13.2/§13.5, tasks.md §2 WP-04, topology.md §1.1/§3/§7/§10.2, checklist.md C-AD-1/5}`、`gap-plan.md §3`、`gap/GAP_REPORT.md §3.1`、`public/schema/anchor/*`（只读）。
- 纪律：`public/**` 只读；CUI 内容/版本实现不改；`.anchors/**` 零写；桥不改（如需改先回报主线程取令牌）。

---

## 1. 组级定位与边界

| 项 | 内容 |
|---|---|
| 角色 | 中层（group lead，子代理承载）；持有组级基线/收口包与 HTM1 写面令牌；不代替叶做全部深度攻坚；不越级宣称闭合 |
| 组级交付物 | ①本契约（冻结基线）②变更档 ③组级包（叶台账/证据索引/残差）④整合与交叉校验结论 |
| 消费者 | 主线程（GL-B 返回）、下一波 WP-03（注入 formatter 直接消费本契约 §4 候选行口径）、GL-C（WP-08 对账读本契约 §3 事件边界）、LAND-VERIFY / GN-004 |
| 组内叶 | Leaf-1（实现 + 通道 A 探针）、Leaf-2（独立核验，不采信 Leaf-1 自述） |
| 验收（组级） | C-AD-1（任意路径可发现，5 份 F701 型最小反例集）、C-AD-5（只产候选，不写 `.anchors`）；WP-04 三条：**变更→注入 recall=1.0**、**delete 后消失**、**>4KB 显式策略** |
| 失败回退 | D2 磁盘重读 fallback（显式 `DEGRADED`）；>4KB 不可探 → 显式盲区（不得当「无锚点」）；回滚 Leaf-1 最小改动，保留 partial 证据 |
| 成本窗口 | case ≤120s、whole ≤300s、step/stall 30s、RSS<1GB、avail≥6144MB、finally 精确清理；无 dev/live；无窗；不 pip |

**写面（本波次）**

| 允许写 | 禁止写 |
|---|---|
| `modules/模块0_核适配层/u0_anchor_d2.py`（新建 D2 后继模块；**不改** `u0_hsg_signal.py`） | `public/**`、`.anchors/**`、`.eureka/**`、CUI 内容/版本实现、`u0_http_bridge.py`（未取令牌前）、cherry、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md` |
| `test_reports/f37/drift/anchor-discovery/impl/wp04/**` | 兄弟 WP 证据目录、`prebatch/**` |
| `.trae/documents/20261113_模块0_WP04_D2边界.md`（GL-B 写） | 其它 `.trae/documents/**` |
| `test_reports/f37/drift/anchor-discovery/landing/GL_B/WP04/**`（GL-B 写） | — |

> 若实现确需改 `cui/**` 或桥：**停手，回报主线程取文件级令牌**；不得自行改。

---

## 2. 冻结基线 A：事件 → claim 边界（ChangeRecord 消费口径）

消费 `public/schema/anchor/change_record.schema.json`（v1.0.0，只读）。**词表唯一、非法即拒、不得猜测**。

| op | 必填 | D2 行为 | 显式错误 |
|---|---|---|---|
| `add` / `modify` | `path`；`modify` 还需 `before_hash` | 取事件 bytes（`event_bytes` / `change["_bytes"]`）→ D2 抽取 → upsert 索引行；无 bytes → 磁盘重读 fallback（`reread=True` + `source_state=DEGRADED`） | — |
| `delete` | `path` + `before_hash`（或内容层 resolver 反查） | 记录 tombstone（含 `before_hash`）；从索引移除；**不读盘** | 无 before 且 resolver 不可得 → `D2-E-BEFORE` |
| `rename` | `path` + `from` | 迁移索引行：只迁 `path`；`anchor_id/generation/body_hash` **不变**；有 bytes 则重抽并断言 id 不变 | 缺 `from` → `D2-E-RENAME`；非 rename 带 `from` → `D2-E-RENAME` |
| 其它 | — | **拒绝**（不落 else 分支、不 upsert） | `D2-E-OP` |

**不变量（组级冻结）**

1. `op=rename ⇔ from 存在`；`op=delete ⇒ before_hash 存在`（或 resolver 成功）。
2. 事件带 `anchor_id` 时，必须与 D2 抽取结果一致；不一致 → `D2-E-ANCHOR-MISMATCH`（防静默错配 / TOCTOU 误归因）。
3. `content_oid` 可空（裁决 3A）；D2 **不拥有** `content_oid` 真值，只透传。
4. **热路径不重读全文**：事件已带 bytes 时 `counters["disk_reads"] == 0`；磁盘重读只在 bytes 缺失时发生且显式 `DEGRADED`。
5. `seq` 回退不属 D2 职责（消费方/oracle 判）；D2 只记录收到的 `seq`。

---

## 3. 冻结基线 B：D2 抽取与 >4KB 策略（OQ-R / Q14 = 推荐 (a)）

**模块**：`modules/模块0_核适配层/u0_anchor_d2.py`（新建）。**抽取层单一真相源** = 模块13 `extractors.header_declared.parse_declared_text`（只读 capture 层，复用其 `body_hash` 语义；不可导入 → `D2-E-CAPTURE` fail-closed，**不得**自造第二套 header 解析）。

**常量**：`PROBE_BYTES = 4096`（≤4KB 头探针）。

**探针/抽取口径**

| 情形 | status | 说明 |
|---|---|---|
| 前 4KB 命中 ```` ```anchor-header ````，块在探针内完整 | `claimed` | 只读探针即可判定；`bytes_read <= PROBE_BYTES` |
| 命中但块跨过 4KB | `claimed` | **同一句柄续读**剩余字节（`probe+full`），受 `MAX_BYTES` 限制 |
| `size <= PROBE_BYTES` 且未命中 | `no_header` | **确认空**（探针覆盖全文） |
| `size > PROBE_BYTES` 且未命中 | `oversize_blind` | **显式盲区**（无法区分「无头」与「头在 4KB 后」）→ `source_state=DEGRADED` + 入 `blind_spots()`；**绝不得**当 `no_header` |
| 读取/解析失败 | `unreadable` | `D2-E-CAPTURE`；显式，不静默 |

**>4KB 显式策略（冻结）**：读取层阈值 + 运行层显式降级。`blind_spots()` 是显式载体；`is_confirmed_empty(view)` 在 `blind_count>0` 时**必须为 False**（I-7 类比：`rows==0 ∧ blind>0` 不得表达「没有锚点」）。**F8-G1 字段缺口**（>4KB 无逐条 visibility 字段）已登记，本波次按「片级 `source_state=DEGRADED` + 盲区清单」降级，**不就地在实现里加契约字段**。

---

## 4. 冻结基线 C：候选行口径（WP-03 formatter 的输入；**WP-04 不产 InjectionSegment**）

`candidate_rows()` 返回 **AnchorRecord 语义**的行（dict），每条必须通过 `public/schema/anchor/anchor_record.schema.json` 校验：

```
anchor_id, path, scope, claim_type, status, body_hash, content_oid(nullable),
generation, origin="declared", source_state(FRESH|DEGRADED|...)
```

- `origin`：header 显式块 = `declared`；不得写 `inferred` 影响闭合。
- `source_state`：事件来源 FRESH；磁盘重读/盲区 DEGRADED；无源 UNKNOWN。
- **排序/去重/版本头/coverage/截断归 WP-03 formatter**；WP-04 只保证「候选行集合正确」（recall 的判据面 = 候选行集合，formatter 只能排序/去重/截断，不能补回缺失锚点）。
- `candidate_rows()` **不构造** `version/generated_at/watermark/coverage` 信封。

**PendingCandidate 落库**（`public/schema/anchor/pending_candidate.schema.json`）：

- 发现层只产候选 → append-only JSONL（`PendingStore`），**绝不写 `.anchors/**`**。
- `closure_relevant` 发现器**只能写 `null`**；`idempotency_key` **不含 path**（rename 复用同键）；`pending_reason` / `state` 用契约枚举。
- 队列满语义本波次不实现（WP-05/08），但 `state` 字段按契约填 `pending`。

---

## 5. 组级基线 D：测试与证据契约（F40）

| 项 | 冻结值 |
|---|---|
| 唯一入口 | `test_reports/_harness/test_entry_adapter.py`；禁直跑探针 |
| case 划分 | 3 案：`recall` / `oversize` / `contracts`（各自独立 temp 目录，互不共享状态） |
| 时间墙 | case ≤120s、whole ≤300s、step/stall 30s；探针内建代码级 deadline + stall + RSS/avail 断言 + finally 清理（适配器为第一层墙，探针内墙为第二层，**二者都要有**） |
| 证据九件套 | `result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json` |
| 制品 | `f701_recall.json`（5 份 F701 型对照 + recall）、`oversize_cases.json`、`anchors_write_scan.txt`、`result.json`（含 `selfcheck` / `red_first` / `measurements`） |
| 红先证 | 每条判据 RED（反事实必 `AssertionError`）+ GREEN 两跑；记录 `red_ok/green_ok/non_tautological` |
| 器械自检 | 语料文件数、anchor 文档数、D2 `processed==Δ`、`anchor_map` 规模、事件 bytes 长度、探针命中数、盲区数，均 >0 且与独立期望一致；**任一不成立 ⇒ `UNDECIDABLE`** |
| fixture | **由 `public/schema/anchor/*.schema.json` 校验生成**（`jsonschema`），禁手写镜像 mock；D2 产出的候选行用**真实契约 schema** 反向校验 |
| 无窗 | `creationflags=0x08000000` / `windowsHide` |

---

## 6. 叶契约（委派用；`rules-7-a §八`）

### 6.1 Leaf-1（实现 + 通道 A 探针）

```yaml
委派契约:
  角色: "叶（general）；中层=GL-B"
  边界: "只写 modules/模块0_核适配层/u0_anchor_d2.py + test_reports/f37/drift/anchor-discovery/impl/wp04/**；不改 u0_hsg_signal.py / CUI / 桥 / public / .anchors"
  交付物: "D2 模块（§2/§3/§4 全部口径）+ 3 案探针 + 制品 + F40 九件套 + 叶报告"
  消费者: "GL-B 整合；Leaf-2 独立核验；下一波 WP-03 formatter"
  验收: "§2 事件边界全项 + §3 >4KB 策略 + §4 候选行/Pending + recall=1.0 + delete 消失 + 红先证 + 器械自检 + schema 校验真实"
  失败回退: "回滚新增文件；保留 partial 证据；不得以放宽断言凑绿"
  拓扑依赖: "依赖 WP-01 契约（已冻结）；与 WP-02 并行（写面不相交）"
  成本窗口: "case ≤120s / whole ≤300s / stall 30s / RSS<1GB / avail≥6144MB"
```

### 6.2 Leaf-2（独立核验）

```yaml
委派契约:
  角色: "叶（general，独立核验）；不采信 Leaf-1 自述"
  边界: "只写 impl/wp04/verify/**；只读产品代码与 Leaf-1 证据"
  交付物: "VERIFY_WP04.md（四值结论 + file:line 事实核对 + 独立复跑 + 红先证复核 + 消融/反事实）"
  消费者: "GL-B 收口；GN-004"
  验收: "独立复跑 F40 3 案 + 关键判据复算 + schema 校验真实性 + 无 .anchors 写 + 无热路径重读 + >4KB 案例真实越界"
  失败回退: "报红 → Leaf-1 同 task_id 续接修复；不得自行改产品代码"
  拓扑依赖: "依赖 Leaf-1 产物"
  成本窗口: "同上"
```

---

## 7. 残差登记（本波次不闭合；不得写成已闭合）

| ID | 缺口 | 本波次处置 | 去向 |
|---|---|---|---|
| **GAP-D1** | CUI `change/add/unlink` vs HTM1 `modify/add/delete` 词表不一致 | 本波次以 WP-01 冻结的 `ChangeRecord` 为唯一词表；D2 **拒绝**非契约 op（`D2-E-OP`）；CUI 侧映射不改（不在写面） | CUI 侧映射归 WP-02/桥；本波次只证明消费端不猜 |
| **GAP-D2** | CUI 事件无 anchor_id/scope；HTM1 只能重读；>4KB 静默丢；delete 无 before image | 本波次：消费事件 bytes（`disk_reads==0`）、>4KB 显式盲区、delete before_hash（事件/resolver）；anchor_id 可选且不一致即拒 | 内容层 reverse 真值归 WP-02；`(path,content_oid)` 连接键归 WP-08 |
| **GAP-A2** | 注入段全扫 O(N) | 本波次候选行只走 `anchor_map()` / 索引点查；**全扫不进热路径**（不提供全表扫描 API） | 分片索引 + O(k) 注入段归 **WP-03** |
| **GAP-S1** | RDCW 溢出 `TRUE+0字节` 被当正常 → 静默丢事件 | 本波次不触碰变更源（GL-A/WP-05 面）；D2 侧不引入静默丢：无事件即无 Δ，状态由上游四值承载 | **WP-05** |
| F8-G1 | >4KB 无逐条 visibility 字段载体 | 按片级 `source_state=DEGRADED` + 盲区清单降级；**不加字段** | 回 WP-01 s0601 |
| 通道 B | MDLT 无 dev live boundary | `BLOCKED(no_dev_live_boundary)`；不得写 PASS | 落地后按 checklist §3 |

---

## 8. 拓扑复核（`rules-7-b §三` 五要点，逐条）

| # | 自问 | 回答 |
|---|---|---|
| 1 | 组级语义层是否该建？ | **该建**：WP-03/04 共享 HTM1 写面 + `InjectionSegment`/候选行口径；本契约即组级共享产物，非空壳 |
| 2 | 串并行/深度/宽度/通道是否最优？ | **是**：WP-04 与 WP-02 并行（写面不相交）；WP-04 内部 Leaf-1→Leaf-2 串行（独立核验必须后置且不共享上下文）；深度 2 层（GL-B→叶） |
| 3 | 现状/锚点/裁决变化是否需调四锚？ | **否**（本波次）：WP-04 判据与 §10.2 一致；若 Leaf 发现字段缺口 → 回 WP-01，不改 spec |
| 4 | 资源充足时是否最大化进度？ | **是**：WP-04 与 WP-02 并行；Leaf-1 单案 <120s；不引入重性能 case |
| 5 | 中层是否可再分拆？ | **本波次不拆**：实现与探针强耦合（探针即实现的自证），拆成两叶会造接口空壳；独立核验已外置为 Leaf-2 |

---

## 9. 写面自证（GL-B 本波次已写）

- 本文件 `test_reports/f37/drift/anchor-discovery/landing/GL_B/WP04/GL_B_WP04_GROUP_CONTRACT.md`
- `.trae/documents/20261113_模块0_WP04_D2边界.md`
- 组级包其余文件（台账/证据索引/残差）见同目录。
- **未写**：`public/**`、`.anchors/**`、`.eureka/**`、CUI、桥、cherry、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、`.trae/specs/**`。
