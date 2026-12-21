# f37-anchor-discovery · GL-GAP 整体方案（最终架构 + 工作包 + 呈裁输入）

- 日期：2026-11-13
- 角色：GL-GAP（缺口刺探组中层 lead）
- 性质：**方案与呈裁输入**；不写产品代码，不自行裁决开放问题，不宣称闭合
- 证据：`test_reports/f37/drift/anchor-discovery/gap/GAP_REPORT.md` + 六 WP + 独立核验
- 关联：`spec.md`（定形面）、`decision.md`（选择题）、`exp3-results.md`（三方实验）

---

## 1. 最终架构（建议基线）

```
┌──────────────────── 契约层（public/schema，s0601）────────────────────┐
│ ChangeRecord { op: add|modify|delete|rename, path, from?, anchor_id?,   │
│                content_oid?, before_hash?, version }                  │
│ AnchorRecord { anchor_id, path, scope, claim_type, status, body_hash,  │
│                content_oid, generation }                              │
│ InjectionSegment { version, generated_at, items[], watermark }        │
└───────────────┬───────────────────────────────────────────────────────┘
                │ 单一 change schema（CUI 事件与 HTM1 共用）
┌───────────────▼──────────── CUI DJCT（D1/D3 + 持久基座）──────────────┐
│ D1 变更源适配：RDCW watcher（非管理员主）/ USN（提权可选）/ 周期对账  │
│ D3 四值：FRESH / STALE(rebaseline_required) / DEGRADED / UNKNOWN       │
│ 持久：journal + CAS + tree + checkpoint + rollback                     │
│   - WAL + synchronous=NORMAL + 批提交（500/事务）+ 缓存 seq/offset     │
│   - reverse 分段 <1MB（建议 256KB）+ 段清单原子发布 + 流式 reverse     │
│   - 基线分片 + per-shard manifest + 后台 worker + 断点续跑             │
│   - 单写者 + BEGIN IMMEDIATE/busy_timeout（或版本号）                  │
└───────────────┬───────────────────────────────────────────────────────┘
                │ 事件（path/content_oid/anchor_id/before_hash）+ 水位
┌───────────────▼──────────── HTM1（D2 + anchor 索引 + 注入）───────────┐
│ D2：同一句柄读 ≤4KB header 探针；命中才续读全文；claim 抽取           │
│      >4KB header 显式策略（阈值/降级/契约禁止）                       │
│ 索引：sharded SQLite（hash(anchor_id)%S 或 scope），单片 ≤1e6~2e6 行  │
│      memory 仅 ≤1e5 LRU 缓存；MMR/位图增量                            │
│ 注入：版本头 + path 排序 + anchor_id 去重 + 字段集；O(k)，永不整表捞  │
│ 对账：记录 last_cui_seq/root；与 CUI 投影水位比对                      │
└───────────────────────────────────────────────────────────────────────┘
```

### 1.1 角色边界（建议）

| 层 | 拥有 | 不拥有 | 关键约束 |
|---|---|---|---|
| **CUI DJCT** | 变更源 D1、陈旧 D3、内容/版本（CAS/tree/journal/checkpoint/rollback）、四值、基线分片 | anchor 语义/抽取/注入段 | 不把 anchor 索引塞进 tree；不反向依赖 HTM1 |
| **HTM1** | D2 头探针/claim 抽取、anchor 元数据索引、查询、注入段格式化 | 内容真值/版本历史/回滚 | 不重读全文做热路径；不拥有 content_oid 真值 |
| **桥接** | ChangeRecord 映射、`(path, content_oid)` 连接键、水位对账 | 语义裁决 | 单一 change schema；字段缺失显式失败 |

### 1.2 变更源策略

- **主**：RDCW watcher（非管理员可用；1e3/1e4 捕获 100%/0 漏检）。
- **溢出修复**：`ReadDirectoryChangesW` 返回 `TRUE + lpBytesReturned=0` 必须计 overflow + 强制 rebaseline（当前被当正常读取 → 静默丢 2999/3000）。
- **停机期**：watcher 不持久 → 周期 O(N) 对账/低频 rebaseline；四值显式 `STALE/DEGRADED`，**watcher-only 永不 FRESH**。
- **可选**：USN 提权回放（当前 `BLOCKED(WinError 5)`）；非 Windows 后续 inotify/FSEvents。

### 1.3 持久化策略

- CUI sqlite：WAL + `synchronous=NORMAL` + 批提交 + 缓存 last_seq/last_offset（现状 `FULL`+每对象 commit → 1e4 87.4s）。
- reverse delta：按字节预算分段 <1MB（建议 256KB）+ 段清单原子发布 + 流式 reverse/undo（现状单帧 1e4 3.94MB → `CUI-E-204`）。
- fs 适配器：批 append + 延迟 fsync，或从热路径退役（1e4 外推 166s）。
- memory：仅 ≤1e5 LRU 缓存（1GB 交叉点 ≈2.15e6）。
- 索引：分片 SQLite；1e7 ≈2GB、1e8 ≈20GB；1e7 需约 80 片（每片 125k 行）保持 1e6/8 片同量级。

### 1.4 四值语义（冻结）

| 值 | 条件 | 允许影响闭合？ |
|---|---|---|
| `FRESH` | 持久源 + 对账覆盖 + watermark/根哈希一致 | 是 |
| `STALE(rebaseline_required)` | 停机窗口有变更 / lag>阈值 / watermark 落后 | **否**（须 rebaseline） |
| `DEGRADED` | 仅 watcher、无持久账本（停机期可能漏） | 否（显式标注盲区） |
| `UNKNOWN` | 无 watcher / 未 armed / 无法观测 | 否 |

### 1.5 冷启动

- 分片基线（1e4 4 片 / 1e5 10 片 / 1e7 80 片）；每片 manifest `{shard_id,rows,max_anchor,status,root_hash}` + fsync；`.tmp` + rename 原子发布。
- 后台 worker + 断点续跑；reader 只认 `status=complete` 的片，否则显式 `not_ready`。
- 实测：1e4 索引 0.044s（语料 6.49s）、1e5 1.192s、构建期注入 p95 1.08× 空闲、resume final/unique=10000/10000。

---

## 2. 规模化结论表（承 §GAP_REPORT §2）

| N | 实测/外推/不可达 | 基线（构建） | 热路径（query/segment/Δ） | 存储 | 结论 |
|---:|---|---|---|---|---|
| 1e4 | **实测** | 0.113s（合成）/ 1.87–3.69s（HTM1 真实 D2） | 8.2µs / 0.70ms / 0.33ms | 2.0MB | 可用 |
| 1e5 | **实测** | 0.883s / 分片 1.192s | 24.6µs / 1.56ms / 0.41ms | 20.1MB | 可用 |
| 1e6 | **实测** | 12.01s | 28.2µs / 2.33ms / 0.60ms | 200.9MB | 可用（热） |
| 1e7 | **实测热 / 分块构建** | 141.27s（fresh est；219.10s 分块和） | 39.0µs / 2.41ms / 0.33ms | 2049.8MB | 热可用；构建需后台/分片 |
| 1e8 | **外推 / 本机不可达** | ≈1412.7s（23.5min 下界） | ≈46.8µs | ≈20.5GB | 真实文件全量基线不可达；仅外推/外部语料 |

**热路径 vs 基线**：热路径随 N 近似平坦（1e4→1e7：query 4.8×、segment 3.5×、Δ 持平）；基线 Ω(N)（1e6 12s、1e7 141s、1e8 23.5min 下界）。

---

## 3. 工作包 / 顺序 / 依赖 / 验收 / 回退

| WP | 优先级 | 内容 | 依赖 | 验收判据 | 回退 |
|---|---|---|---|---|---|
| **WP-01 契约冻结** | P0 | `ChangeRecord` / `AnchorRecord` / `InjectionSegment` 落 `public/schema`（s0601 MINOR）；CUI/HTM1 共用 | 无 | 合法/非法载荷双通过/双拒绝；同一 fixture 双喂等价 | 版本 pin 旧契约 |
| **WP-02 CUI 持久核** | P0 | WAL+NORMAL+批提交+缓存 seq/offset；reverse 分段 256KB+清单+流式 undo | WP-01 | 1e4 baseline ≤30s、Δ≤50ms、无 `CUI-E-204`、读回 N/N、崩溃恢复 | `CUI_DURABLE_MODE=legacy` |
| **WP-03 分片索引+注入** | P0 | hash/scope 分片 SQLite；O(k) 注入段（版本头/path 排序/anchor_id 去重）；memory ≤1e5 缓存 | WP-01 | 1e6 query ≤100µs、segment k100 ≤5ms、Δ100 ≤5ms、RSS <200MB；1e7 ≤2× 1e6 | `single-shard` 开关 |
| **WP-04 D2 边界** | P0 | 事件带 anchor_id/content_oid 或消费 bytes；delete before；>4KB header 策略 | WP-01 | 变更→注入 recall=1.0；delete 消失；>4KB 按策略可见/降级 | D2 磁盘重读 fallback |
| **WP-05 变更源四值** | P0 | count==0→overflow+rebaseline；目录事件分类；周期对账；四值状态机 | WP-02/03 | 1e4 捕获 100%；overflow 显式；停机 STALE/DEGRADED；无静默 FRESH | 仅轮询（UNKNOWN/DEGRADED） |
| **WP-06 冷启动分片** | P1 | per-shard manifest、后台、resume、reader not_ready | WP-02/03 | 1e5 baseline ≤5s；resume final/unique=N；构建期注入 <5× 空闲 | 同步基线 |
| **WP-07 多写者策略** | P1 | 单写者 + `BEGIN IMMEDIATE`/busy_timeout 或版本号 | WP-03 | 无静默丢写；争用显式 busy；kill 后 integrity=ok | 仅单进程 |
| **WP-08 对账/边界** | P2 | last_cui_seq/root 水位；rename；>4KB；crc32c；fs 退役 | 全部 | 双投影可对账；rename 语义；>4KB 策略；性能回归 | 逐项 feature flag |

**关键路径**：WP-01 → WP-02 → WP-06（冷启动）；WP-01 → WP-03 → WP-05/07。
**并行**：WP-02/03/04 可在 WP-01 后并行；WP-05/06/07 在 WP-02/03 后并行。
**回退点**：每个 WP 验收后为一个回退检查点；所有 P0 改动带 feature flag；`public/` 变更必须 s0601。

---

## 4. 总体验收（建议）

1. **1e4**：CUI baseline ≤30s、Δ≤50ms；change→injectable ≤100ms；recall=1.0；delete 消失。
2. **1e6**：query ≤100µs、segment k100 ≤5ms、Δ100 ≤5ms、RSS <200MB、storage ≈200MB；无全扫热路径。
3. **1e7**：热路径 ≤2× 1e6；基线后台/分片可完成；storage ≈2GB；无 `CUI-E-204`。
4. **1e8**：明确「本机真实文件全量基线不可达」；只允许外推/外部语料/分布式基线，不得宣称实测。
5. **一致性**：四值显式，无静默 FRESH；停机窗口必须 STALE/DEGRADED。
6. **并发**：单写者无静默丢写；争用显式 busy/lock；崩溃 `integrity_check=ok`。
7. **冷启动**：可后台、可恢复、不阻塞注入；半片不得当完整。

---

## 5. 需人类裁决（选择题，详见 decision.md §E）

- **OQ-J 持久化路线**：(a) 修 CUI sqlite（WAL+NORMAL+批+分段）【推荐】；(b) CUI 只做 journal，索引交给 HTM1 SQLite；(c) 维持 fs。
- **OQ-K 规模目标**：(a) 1e6 硬目标、1e7 best-effort【推荐】；(b) 1e7 硬目标；(c) 1e8 硬目标（需外部/分布式）。
- **OQ-L 变更源**：(a) RDCW 主 + 周期对账 + 四值【推荐】；(b) 要求提权 USN；(c) 仅轮询。
- **OQ-M D2/change schema**：(a) 单一 change schema + 事件带 anchor_id/content_oid【推荐】；(b) HTM1 重读 corpus；(c) CUI 拥有 anchor 索引。
- **OQ-N 注入段归属**：(a) 发现层统一 formatter（版本头/path 排序/anchor_id 去重）【推荐】；(b) 注入层各自实现。
- **OQ-O 多写者**：(a) 单写者 + 显式 busy/lock【推荐】；(b) 多写者 CRDT；(c) 只读副本。
- **OQ-P 冷启动**：(a) 后台分片+manifest+resume【推荐】；(b) 同步首跑；(c) 预构建索引随包发布。
- **OQ-Q 1e8**：(a) 声明本机不可达，外部/分布式【推荐】；(b) 本机投入 1e8（~20GB+、>23min）；(c) 封顶 1e7。
- **OQ-R >4KB header**：(a) 同句柄探针 + 文档大小阈值 + 显式盲区/DEGRADED【推荐】；(b) 全量读所有文档；(c) 契约禁止 >4KB header。

---

## 6. 风险与回退（总）

| 风险 | 缓解 | 回退 |
|---|---|---|
| CUI 持久化改动破坏回滚语义 | 先落分段 reverse + 双读校验；保留 legacy 模式 | `CUI_DURABLE_MODE=legacy` |
| 分片索引跨片查询复杂 | 先 hash 路由 + 范围表；补跨片 case | 单 shard（≤1e6） |
| RDCW overflow 修复引入误报 | count==0 只在 `TRUE` 且零字节时计 overflow；用 sentinel 自检 | 保留旧读取路径 + 周期对账兜底 |
| 四值状态被误用为 FRESH | 状态机硬编码：watcher-only=DEGRADED | 提高对账频率 |
| 1e7/1e8 资源爆炸 | 分片 + 后台 + 资源门（RSS<1GB/avail≥6GB） | 封顶 1e6/1e7 |
| 契约变更影响下游 | s0601 + 版本化 + 消费方 schema 测试 | 版本 pin |
