# wp5_d2 · CUI D1/D3 → HTM1 D2（≤4KB 头探针 + claim 抽取 + anchor 索引 + 注入）端到端刺探

- 角色：GL-GAP 组 · 叶 **L-G5**（本 WP 最小可验收单元；**不越级宣称军闭合**，不写产品代码）
- 日期：2026-11-13
- 组级契约：`gap/_baseline/GROUP_CONTRACT.md`（冻结 v1，只读）
- 共享基线：`gap/_harness/gap_common.py`（只读）
- 只读依赖：`modules/模块14_崔判官系统/cui/**`（只读 import）、
  `exp3/adapters/htm1.py`（只读 import，**原文件未改**）、`exp3/_harness/corpus3.py`（只读）
- 写面（仅这些）：`gap/wp5_d2/{probe.py,bridge.py,result.json,findings.md,runs/**,tmp/**}`
- 全部正式执行**只经 F40 唯一入口** `test_reports/_harness/test_entry_adapter.py`
- 本文件只交付本 WP 的最小可验收单元；不宣称 GL-GAP 组或 f37 整体闭合。

---

## 0. 结论摘要（TL;DR）

| 项 | 结果 | 证据 |
|---|---|---|
| **1e4 基线（HTM1 D2）** | 10000 文件 → **5013 entries**（探针命中 5013 次即全文抽取 5013 次）；build **1.87–3.69s**；读 40.33 MB；**storage 1.82 MB**；MMR root `73990b…02d4` | `runs/baseline/result.json` |
| **1e4 基线（CUI D1/D3 memory）** | engine（ingest+checkpoint）**11.0–19.0s**（ingest 3.7–6.6s + checkpoint 7.3–12.4s）；**5 段 checkpoint**（2000/段）；tree.get 中位 0.92–1.92ms；storage=0（内存常驻）；RSS 314–339MB | 同上 + 3 个 e2e |
| **Δ=1 全链路** | `change_to_injectable` **9.2ms**（CUI 3.4 + D2 3.7 + 段 0.3）；段 3784B / 21 条；**recall 1.0** | `runs/e2e_d1/result.json` |
| **Δ=10 全链路** | **37.6ms**（CUI 26.0 + D2 8.0 + 段 0.2）；段 4996B / 28 条；**recall 1.0**；2 个删除锚点全部消失 | `runs/e2e_d10/result.json` |
| **Δ=100 全链路** | **248.6ms**（CUI 201.0 + D2 32.7 + 段 0.5）；段 17893B / 100 条；**recall 1.0**；20 个删除锚点全部消失 | `runs/e2e_d100/result.json` |
| **跨源删除核对** | CUI tree 中删除路径 **20/20 消失**；modify 的 content_oid 前后不同（三臂均 true） | selfcheck `cui_delete_path_gone` / `cui_modify_content_oid_changed` |
| **变更→可注入的瓶颈** | Δ 侧稳定亚秒；**成本在基线**（CUI memory 11–19s / 1e4），不在热路径 | §2 |
| **接口/字段/所有权缺口** | **8 条（2×P0 / 3×P1 / 3×P2）**，全部带 `file:line` | §4 |
| **先红 / 自检** | 14 条 red-first **全部 `non_tautological=true`**；聚合 33 项 selfcheck **全部 passed** | §5 / §6 |
| **WP 状态** | **PASS**（4 个 phase 全 PASS） | `result.json` |

**一句话**：CUI D1/D3 到 HTM1 D2 的**热路径成本很低**（Δ=100 端到端 0.25s，注入段 17.9KB，变更/删除回召 100%），
真正的结构性缺口不在性能，而在**归属与字段**——op 词表、anchor_id 归属、delete 的 before image、
注入段格式化/去重键、以及 CUI 与 HTM1 两套投影无对账（下详）。

---

## 1. 方法：观测面 / 参照通道 / 结构性触发（波普尔之剑骨架 ①–⑥）

| 步 | 落法 |
|---|---|
| **① 定标尺（不变量）** | 「同一 Δ 经 CUI ingest+checkpoint 与 HTM1 apply 后，注入段必须满足：① 全部变更锚点出现；② 全部删除锚点消失；③ D2 只处理 k 条；④ 重复候选折叠为唯一；⑤ 事件载荷不含 anchor_id 且 D2 可重抽」。静默失败（变更锚点缺失/删除锚点残留/processed=N 仍报成功）= FAIL |
| **② 布探针（观测面）** | ① HTM1 sqlite（files/anchor_id/body_hash）+ **序列化后的注入段字节**（`parse_segment_ids`，不用内存列表自证）；② CUI tree `get(root, rel)` 的 content_oid/存在性；③ CUI checkpoint `root/seq`；④ `RssSampler` 进程 RSS |
| **② 参照通道（基线来源）** | ① `corpus3.make_changes` 返回的 `changes[].anchor_id`（manifest 侧 oracle）；② HTM1 `anchor_map()` 独立索引；③ exp3 `e3_cui` 实测（1e4 engine 17.059s）作跨轮参照；④ 同一 Δ 的 payload 字节解析 vs 磁盘重读（变因对照） |
| **③ 证据勘察** | 逐行读 `runtime.py:778-930`（ingest/checkpoint）、`root/tree.py:776-923`（apply/get）、`htm1.py:112-352`（探测/apply）、`cui_impl.py:114-431`；所有缺口带 `file:line` |
| **④ 结构性触发（非 sleep）** | Δ 规模梯度 1/10/100 为触发条件；delete 用 **corpus3 确定性 op 混合**（j%5: 0-2 modify / 3 add / 4 delete）；重复候选**显式注入**（变更项重复一遍 + 同 anchor 旧 body）；CUI 内容层用 content_oid 前后对照 |
| **⑤ 先红 + 红归因锚** | 每条判据 RED=反事实断言必须 `AssertionError`、GREEN=正向通过；R2 同时在「段」与「HTM1 索引」两处断言删除消失 |
| **⑥ 收口** | 本 WP 为**刺探实验**（只产异常候选与实测数字），不做产品修复；回归资产 = 本 probe 的 5 个 phase（可复跑） |

**变因对照（手法 7，消融）**：同一 Δ 的 D2 解析分别走 ① 事件 payload 字节（`d2_probe_from_payload_ms`）
与 ② 磁盘重读（`d2_probe_from_disk_reread_ms`，调用 HTM1 的 `_parse_file`）。
两者 anchor_id 结果完全一致（selfcheck `ablation_same_anchor_ids=true`），差值即**无谓磁盘 I/O**：

| Δ（非删除变更数） | payload 解析 | 磁盘重读 | 冗余 |
|---|---|---|---|
| 1 | 0.064 ms | 0.502 ms | **0.437 ms** |
| 8 | 0.110 ms | 1.436 ms | **1.325 ms** |
| 80 | 0.666 ms | 10.744 ms | **10.077 ms** |

> 这说明 GAP-W5-02 不是理论洁癖：CUI 事件**已经携带全文 bytes**（`probe.py:_apply_cui_delta` 构造），
> 但 HTM1 D2 仍按 corpus root 重读磁盘；Δ 越大冗余越显著。

---

## 2. A 项：1e4 基线

### 2.1 HTM1 D2（本 WP 实测）

| 项 | 值 |
|---|---|
| 文件数 / anchor 文档 | 10000 / 5013 |
| entries（anchor_id 非空） | **5013** |
| probe_hits / full_parses | **5013 / 5013**（corpus3 的 header 都在文首 ≤4KB） |
| bytes_read | 40,329,726 B（≈40.3 MB） |
| build_s | 1.87 – 3.69 s（跨轮 2 次；D-T4） |
| storage_bytes | 1,818,624 B（≈1.82 MB，sqlite） |
| MMR root | `73990bdd05b01f2e350acde980f2a2a4e6af0f1984374c2fc7423551cddc02d4` |
| RSS 峰值（含 CUI） | 314–339 MB |

### 2.2 CUI D1/D3（memory 后端，实测；非 reference）

| 项 | 值 |
|---|---|
| enum | 走 `corpus3.enumerate_all_files`（不计入 engine） |
| ingest_s | 3.67 – 6.58 s |
| checkpoint_s | 7.35 – 12.38 s |
| **engine_s（ingest+checkpoint）** | **11.01 – 18.97 s** |
| checkpoint 次数 | **5**（`CUI_BASELINE_CHUNK=2000`，因 1MB 反向帧上限） |
| checkpoint seq | 5 |
| tree.get 中位 | 0.92 – 1.92 ms（20 次采样） |
| storage_bytes | 0（memory 后端；RSS 314–339MB 才是真实占用） |

> exp3 实测（reference，未重跑）：memory 1e4 engine_s **17.059s**（ingest 6.000 + checkpoint 10.957），
> 与本 WP 的 11.0–19.0s **同量级**（D-T4 跨会话差 ~2×）。1e5 起属 `BLOCKED(cost+resource)`（exp3 §4）。
>
> **口径**：CUI 本体不建 anchor 索引；exp3/e3 的 `anchor_map` 是**适配层内存 dict**，
> 本 WP 按契约把 D2 唯一所有权放在 HTM1（CUI 侧 baseline 只测 D1/D3 成本）。

---

## 3. B 项：Δ=1/10/100 全链路

> 时间单位 ms；`chain = CUI(ingest+checkpoint) + D2 apply + 段格式化`；段由 `bridge.format_segment` 序列化后用
> `parse_segment_ids` 从**字节**解析（非内存列表）。

| Δ | ops（add/mod/del） | CUI ingest | CUI ckpt | **CUI 小计** | D2 apply | 段 | **chain** | 段字节 | 段条数 | 变更锚点 | 删除锚点 | recall | 删除消失 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 0/1/0 | 0.51 | 2.89 | 3.40 | 3.68 | 0.26 | **9.16** | 3,784 | 21 | 1 | 0 | **1.0** | n/a |
| 10 | 2/6/2 | 3.20 | 22.78 | 25.98 | 7.96 | 0.19 | **37.65** | 4,996 | 28 | 8 | 2 | **1.0** | ✅ 2/2 |
| 100 | 20/60/20 | 34.11 | 166.86 | 200.97 | 32.71 | 0.50 | **248.63** | 17,893 | 100 | 80 | 20 | **1.0** | ✅ 20/20 |

**跨轮方差（D-T4，诚实边界）**：同一 phase 的前一轮实测为 10.80 / 89.78（d2_apply 60.26）/ 256.84 ms。
绝对值只作同会话比较；`d2_apply` 受 sqlite commit 抖动影响最大（8.0 → 60.3ms，~7.5×），
**趋势（Δ 线性）稳定，绝对值需复跑取中位**。

**增量结构**：
- CUI Δ 成本近似 **1.7–2.0 ms/次变更**（d10 25.98/10=2.6；d100 200.97/100=2.0；d1 3.4 为固定开销）；
  与 exp3「memory 每变更 2.8–4.3ms」同量级（本 WP 的 modify 不带 before image，reverse 更小）。
- D2 apply 近似 **0.33–0.80 ms/变更**（d100 32.7/100），但受 sqlite commit 抖动。
- 段格式化 **<0.5ms**、段体量 **≈180B/条**（17893/100，含 JSON 字段）——注入段不是瓶颈。

**去重键差异（同一候选集，四种键）**：

| Δ | anchor_id | path | body_hash | (anchor_id, body_hash) |
|---|---|---|---|---|
| 1 | 21 | 21 | **22** | **22** |
| 10 | 28 | 28 | **34** | **34** |
| 100 | 100 | 100 | **160** | **160** |

> 候选集 = 变更项 + 同 anchor 的**旧 body** + 变更项**显式重复一遍** + 20 个无关锚点。
> 按 anchor_id/path 去重得到 21/28/100；按 body_hash 或 (anchor_id,body_hash) 会把「同一 anchor 的旧版本」
> 算成第二条（22/34/160）。**产品侧没有定义该选哪个键**（GAP-W5-04）。

**回召 / 删除（跨源）**：
- 变更锚点 100% 出现在段中（三臂 missing=[]）；
- 删除锚点在段、HTM1 anchor_map、CUI tree 三处均消失（d10 2/2；d100 20/20）；
- modify 的 CUI content_oid 前后不同（三臂 true）→ CUI 内容层确实写入了新版本。

---

## 4. C 项：接口/字段/所有权缺口（8 条，全部 `file:line`）

> 优先级 P0 = 会导致静默错误/假闭合；P1 = 需要契约/归属裁决；P2 = 已知边界或协议扩展。

### GAP-W5-01 · **P0** · op 词表不一致，无单一 change schema

- **证据**：`cui/core/runtime.py:892`（`kind = payload.get("op") or "change"`）、
  `cui/root/tree.py:788-824`（只接受 add/change/unlink/symlink）、
  `exp3/adapters/htm1.py:301-322`（只认 delete / add / 其余=upsert）、
  `exp3/_harness/corpus3.py:179-225`（生成 modify/add/delete）。
- **为什么是缺口**：CUI 说 `change/unlink`，HTM1 要 `modify/delete`，中间映射只能由集成层自建
  （本 WP 的 `bridge.CUI_OP/HTM1_OP`）。一旦一侧新增 op（rename/copy），另一侧静默落入 else →
  **假 upsert 或漏删**，且没有编译期/契约期告警。
- **修复方向**：在 `public/schema` 定义唯一 change schema（op 枚举 + 版本）；CUI 事件 payload 与 HTM1 输入共用；新增 op 走 s0601 MINOR。
- **验证方式**：契约测试——同一 change fixture 经 schema 校验后分别喂 `tree.apply` 与 `apply_changes`，断言语义等价。

### GAP-W5-02 · **P0** · 事件不携带 anchor_id；D2 重抽依赖 corpus root 磁盘重读；delete 无 before image

- **证据**：`cui/types.py:129`（payload 自由 Mapping，无 anchor 字段）、
  `cui/core/runtime.py:97-102`（journal 里 bytes 被替换为 sha256+len → 正文不可回放）、
  `cui/core/runtime.py:929-930`（checkpoint 后清空 `_dirty_payloads`）、
  `exp3/adapters/htm1.py:206-207,322`（`self.root=corpus_root`；apply 时 `_parse_file(self.root/rel)`）、
  实测 `d2_reread_redundant_ms`（Δ=100 为 **10.08ms**）、
  `cui/core/runtime.py:1028-1058`（reverse 需要 before）。
- **为什么是缺口**：CUI 已持有全文 bytes，D2 却要再读盘（冗余 + TOCTOU）；header 在 >4KB 处会静默丢 anchor
  （`htm1.py:117-134`）；真实 watcher 的 delete 事件只有 path、**无 before image**（wp4 GAP-W4-07 同源），
  本 WP 的 before 来自变更前快照（`probe.py:_apply_cui_delta`），产品链路没有该来源。
- **修复方向**：事件侧加 anchor_id（HTM1 A1 写路径自注册已具备）或让 D2 消费事件 bytes；delete 的 before 由内容层反查；
  若保留重抽则用事件 hash 钉版本并登记 >4KB 盲区。
- **验证方式**：复跑 e2e，`d2_reread_redundant_ms→0`；事件与重抽之间注入文件替换，断言 hash 不一致被检出。

### GAP-W5-03 · **P1** · CUI `tree.get` 与 HTM1 `anchor_id→path` 所有权冲突

- **证据**：`cui/root/tree.py:918-921`（返回内容条目）、`cui/root/tree.py:801-822`（只写 content_oid/size）、
  `exp3/adapters/htm1.py:56-67`（独立 files 表）、`htm1.py:355-375`（query 全走 HTM1 sqlite）、
  `probe.py:_segment_candidates`（段候选只能从 HTM1 查，`tree.get` 拿不到 anchor）。
- **为什么是缺口**：同一 path 的「内容」与「anchor 身份」分属两个所有者；rename/delete 时可能各自为政，
  无人对账（见 GAP-W5-05）。
- **修复方向**：明确所有权（CUI=内容/版本，HTM1=anchor 元数据），以 `(path, content_oid)` 作连接键并让 HTM1 记录 content_oid；
  或把 anchor_id 纳入 CUI tree entry（契约变更）。
- **验证方式**：对账用例——HTM1 行 body_hash 可由 CUI content_oid 对应 blob 复算一致；rename 用例断言两侧同步迁移。

### GAP-W5-04 · **P1** · 注入段格式化/去重键无归属

- **证据**：`exp3/e3_cui/cui_impl.py:409-426`（只有 anchor_map/query，无段格式化）、
  `exp3/adapters/htm1.py:355-357`（只有 anchor_map）、本 WP `dedup_unique_by_*`（21/22、28/34、100/160 的差异）。
- **为什么是缺口**：无契约 ⇒ 不同消费者生成的段不一致（旧/新 body 是否算两条？重复候选如何折叠？），
  直接影响 token 预算与回召判定。
- **修复方向**：定义注入段契约（版本头 + 排序键 path + 去重键 anchor_id + 保留字段），由一个 formatter 实现供发现层/注入层共用。
- **验证方式**：段契约测试——同一候选集给重复/旧 body，断言输出字节稳定（sha256）且 unique 计数符合契约。

### GAP-W5-05 · **P1** · CUI/HTM1 双投影无水位对账，body_hash 口径不同

- **证据**：`cui/core/checkpoint.py:364-394`（checkpoint 记 root/seq/manifest_oid）、
  `exp3/adapters/htm1.py:124-134`（body_hash=sha256(去 header 正文)）、
  `cui/root/tree.py:813-821`（content_oid 来自 blob 原文）、
  `probe.py` 同时记录 cui root/seq 与 htm1 mmr_root（两者无对账等式）。
- **为什么是缺口**：CUI 成功而 HTM1 失败（或反之）时两套状态各自自洽；「锚点可注入」与「内容已持久化」可能指向不同版本，
  且 body_hash 与 content_oid 域不同，无法直接互验。
- **修复方向**：单向投影（HTM1 从 CUI journal/checkpoint 派生 anchor 元数据）或双向水位对账（HTM1 记 last_cui_seq/root）。
- **验证方式**：故障注入——CUI checkpoint 成功后中断 HTM1 apply，断言对账检测到 lag（不得静默一致）。

### GAP-W5-06 · **P2** · CUI 1MB 反向帧上限迫使基线分段（2000 文件/段）

- **证据**：`cui/adapters/memory/storage.py:26`（MAX_FRAME_BYTES=1_048_576）、`cui/core/journal.py:25`、
  `exp3/e3_cui/cui_impl.py:118-121`、`exp3/e3_cui/probe_frame_limit.json`（CUI-E-204 结构性证据，reference）、
  本 WP `CUI_BASELINE_CHUNK=2000`（5 段实测不触发）。
- **为什么是缺口**：1e4 全量单次 checkpoint 会 CUI-E-204；基线必须分段 ⇒ 多段 root 推进与额外 checkpoint 成本。
- **修复方向**：协议级增量 reverse/分片 journal（非产品 bug）。
- **验证方式**：重跑 frame_limit 结构探针；本 WP 以 chunk=2000 实测通过。

### GAP-W5-07 · **P2** · 首轮可达性由「基线」决定，不由 Δ 热路径决定

- **证据**：`baseline.cui_baseline_engine_s`（11.0–19.0s）vs `e2e_dN.change_to_injectable_ms`（9.2–248.6ms）；
  `baseline.htm1_build_s`（1.87–3.69s）。
- **为什么是缺口**：若把 1e4 基线放在交互路径，首轮注入不可用；必须明确基线 = 后台/分片/断点续跑，与热路径口径分离。
- **修复方向**：基线走后台分片 + 断点续跑（HTM1 A4 有界基线已具备）；交互路径只走 Δ。
- **验证方式**：复跑 baseline 记录 engine_s，并与 Δ 分离报告。

### GAP-W5-08 · **P2** · rename 无一等语义（CUI/HTM1 双侧）

- **证据**：`cui/root/tree.py:791-824`（kind 白名单）、`exp3/adapters/htm1.py:300-346`（三分支）、
  `exp3/_harness/corpus3.py:169-226`（无 rename 场景）、`exp3/e4_source/findings.md` GAP-W4-07（变更源侧亦未验证）。
- **为什么是缺口**：rename 若按 delete+add 处理，anchor_id 变化 ⇒ 注入段把同一知识当两个锚点或旧 anchor 消失（假删除）；
  若误当 upsert，旧路径行残留（路径漂移）。
- **修复方向**：在 change schema 定义 rename(from,to) 并规定 anchor 身份归属；CUI/HTM1 各自实现；走 s0601。
- **验证方式**：rename 专项——断言 anchor_id 归属稳定、旧路径行不残留、段不出现重影。

---

## 5. 先红 / 器械自检（两跑制，全部 non_tautological）

| # | 判据 | RED（必须抛 `AssertionError`） | GREEN（必须通过） | 适用 | 结果 |
|---|---|---|---|---|---|
| **R1** 变更→可注入 | `assert changed_id not in segment` | `assert changed_id in segment` | d1/d10/d100 | ✅ ×3 |
| **R2** delete 生效 | `assert deleted_id in segment` | `assert deleted_id not in segment and not in anchor_map` | d10/d100 | ✅ ×2 |
| **R3** D2 只处理 Δ | `assert processed == N_files` | `assert processed == k` | d1/d10/d100 | ✅ ×3 |
| **R4** 段去重 | `assert n_unique == len(raw_candidates)` | `assert n_unique == unique_expected and dup_count>0` | d1/d10/d100 | ✅ ×3 |
| **R5** 接口字段真实 | `assert "anchor_id" in payload` | `assert "anchor_id" not in payload and keys⊆{op,path,data} and D2 重抽 == manifest oracle` | d1/d10/d100 | ✅ ×3 |

- 聚合 `redfirst_all_non_tautological = true`（14 条）；单 phase 的 `redfirst_all_non_tautological` 在
  `baseline` 为 `false` 仅因**该 phase 无红先证条目**，不是「判据恒真」（见 GROUP_CONTRACT §3 口径）。
- **R5 的非恒真说明**：RED 断言 payload **有** anchor_id（实测没有 → 必失败）；GREEN 用
  **manifest 侧 anchor_id 作 oracle** 与 payload 重抽结果比对（两个独立来源，不是同源自证）。

**器械自检（聚合 33 项，全部 passed）**：
- `*.htm1_observation`：files=10000、entries=5013、probe_hits=5013（观测确实发生）；
- `*.cui_baseline_observation`：files=10000、seq=5、checkpoints=5、tree_get_n=20；
- `*.cui_delta_observed`：root_before≠root_after 且 seq 5→6；
- `*.cui_modify_content_oid_changed`：modify 的 content_oid 前后不同（×3）；
- `*.cui_delete_path_gone`：删除路径在 CUI tree 中消失（d10 2/2、d100 20/20）；
- `*.d2_processed_is_k`：processed == k；
- `*.ablation_same_anchor_ids`：payload 与磁盘重读结果一致；
- `*.measurement_positive` / `*.changed_anchors_in_segment` / `*.recall_complete` / `*.delete_absent`；
- `redfirst_all_non_tautological`。

---

## 6. 时间墙 / 资源 / 无窗（合规自证）

- 每个 phase 经 **F40 单 case**：`--case-timeout-s 120 --whole-timeout-s 120 --stall-s 30 --step-timeout-s 30`
  （**120/120**，严于契约 300s 上限；无需 overrun 审批）。
- probe 内 `gap_common.Deadline(110s)`（硬定时器 + 10s heartbeat）+ 每步 `dl.check()`（含 RSS<1024MB / avail≥6144MB 断言）
  + `finally` 清理 `tmp/<phase>_<pid>`；实测 `tmp/` 已清空。
- 资源实测：RSS 峰值 314–340MB；avail 10.0–12.6GB（均远优于门限）。
- 子进程无窗由 F40 `CREATE_NO_WINDOW` 保证；未启动 dev/live、未重启共享核/桥、未 pip 安装。
- 实际 wall：baseline 35.4s；e2e_d1 22.4s；e2e_d10 20.9s；e2e_d100 21.9s；aggregate 0.55s。

---

## 7. 诚实边界（不得外推）

1. **c3 语料全为真实文件**（1e4，seed 固定），但 header 全在文首 ≤4KB → 未覆盖 >4KB header 盲区（GAP-W5-02 引用 htm1.py 代码为证）。
2. **CUI 只测 memory 后端**；sqlite/fs 的 D1/D3 成本由 exp3 实测（sqlite 1e4 `BLOCKED(cost)`），本 WP 未重跑。
3. **Δ 侧 before image 来自变更前快照**（本 WP 器械），不是真实 watcher 事件；真实 delete 事件无 before（GAP-W5-02）。
4. **rename 未测**（corpus3 无该场景；GAP-W5-08）。
5. **注入段由本 WP 自定义**（`bridge.format_segment`），不是产品实现；去重键差异正是缺口证据本身。
6. **跨会话绝对毫秒可差 ~2×**（D-T4，已登记）；d10 的 d2_apply 波动 8.0→60.3ms，趋势稳定但绝对值需复跑取中位。
7. **未做独立复核**：本 WP 全部数字为自产；按元纪律应外置独立核对（GL-GAP 的 verify 叶），**本轮未执行**，故结论只到「本叶可复算」层级。
8. **本 WP 不闭合任何产品缺口**：只交付异常候选、实测数字与修复方向。

---

## 8. 复算（唯一入口 F40）

```powershell
cd D:\eureka_agent
$probe = "test_reports\f37\drift\anchor-discovery\gap\wp5_d2\probe.py"
$wp    = "test_reports\f37\drift\anchor-discovery\gap\wp5_d2\runs"
$common = @("--script",$probe,"--cwd","D:\eureka_agent",
            "--case-timeout-s","120","--whole-timeout-s","120",
            "--stall-s","30","--step-timeout-s","30")

python test_reports\_harness\test_entry_adapter.py @common `
  --script-arg --phase --script-arg baseline   --evidence-dir "$wp\f40_baseline"
python test_reports\_harness\test_entry_adapter.py @common `
  --script-arg --phase --script-arg e2e_d1     --evidence-dir "$wp\f40_e2e_d1_r3"
python test_reports\_harness\test_entry_adapter.py @common `
  --script-arg --phase --script-arg e2e_d10    --evidence-dir "$wp\f40_e2e_d10_r3"
python test_reports\_harness\test_entry_adapter.py @common `
  --script-arg --phase --script-arg e2e_d100   --evidence-dir "$wp\f40_e2e_d100_r3"
python test_reports\_harness\test_entry_adapter.py @common `
  --script-arg --phase --script-arg aggregate  --evidence-dir "$wp\f40_aggregate_r4"
```

| 证据 | 路径 |
|---|---|
| WP 汇总 | `gap/wp5_d2/result.json` |
| 逐 phase | `gap/wp5_d2/runs/{baseline,e2e_d1,e2e_d10,e2e_d100}/result.json` |
| F40（最终） | `runs/f40_baseline`、`runs/f40_e2e_d1_r3`、`runs/f40_e2e_d10_r3`、`runs/f40_e2e_d100_r3`、`runs/f40_aggregate_r4` |
| F40（前轮 / 器械缺陷留痕） | `runs/f40_e2e_d1`（首次 AttributeError）、`runs/f40_e2e_d1_r2`、`runs/f40_e2e_d10`、`runs/f40_e2e_d100`、`runs/f40_aggregate`、`runs/f40_aggregate_r3` |
| 代码 | `gap/wp5_d2/{bridge.py,probe.py}` |
| 临时语料 | `gap/wp5_d2/tmp/`（运行期创建，`finally` 清理；当前不存在） |

---

## 9. 测试缺陷登记（D-T 分类，不转写为产品红/绿）

| 类 | 事件 | 处置 |
|---|---|---|
| **D-T2 器械缺陷** | 首轮 `e2e_d1` 抛 `AttributeError: 'HTM1' object has no attribute '_parse_file'`（`_parse_file` 是 htm1 模块级函数，不是方法） | 改为 `from htm1 import _parse_file`；**不构成产品 FAIL**；留痕 `runs/f40_e2e_d1/01_probe.py/stderr.log` |
| **D-T4** | 跨会话/冷热抖动：d10 chain 89.8→37.6ms（d2_apply 60.3→8.0ms）、baseline engine 19.0→11.0s | 已登记；主张趋势与量级，绝对值需复跑取中位 |

---

## 10. 返回 GL-GAP（逐字要点）

- **四值**：本 WP **PASS**（baseline + e2e_d1/d10/d100 全 PASS；`selfcheck_all_passed=true`、`redfirst_all_non_tautological=true`）。
- **task_id**：**未嵌套**（本叶无下级 task_id；未收到 GL 下发的 task_id）。
- **1e4 基线**：HTM1 entries=5013 / probe_hits=5013 / build 1.87–3.69s / storage 1.82MB / MMR `73990b…02d4`；
  CUI memory engine 11.0–19.0s / 5 段 checkpoint / tree.get 0.92–1.92ms（exp3 reference 17.059s 同量级）。
- **全链路**：Δ=1 → 9.2ms / 3784B / recall 1.0；Δ=10 → 37.6ms / 4996B / recall 1.0 / 删除 2/2 消失；
  Δ=100 → 248.6ms / 17893B / recall 1.0 / 删除 20/20 消失。跨轮方差已登记（D-T4）。
- **缺口**：8 条（2×P0：op 词表、anchor_id/重抽/before image；3×P1：所有权、段格式化/去重键、双投影对账；
  3×P2：1MB 帧、基线主导、rename），均带 `file:line` + 修复方向 + 验证方式。
- **先红/自检**：14 条红先证全部 non_tautological；聚合 33 项 selfcheck 全 passed；变因对照证明 payload 解析与磁盘重读同结果、冗余 0.44–10.08ms。
