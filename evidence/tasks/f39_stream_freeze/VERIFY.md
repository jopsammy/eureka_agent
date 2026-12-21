# F39 流冻结独立复核 · 阶段二 VERIFY（终版收口门）

> 角色：同一独立复核叶（波普尔之剑）。终版对象独立取证，不采信修复叶/主线程自述。
> 时间：2026-12-07 20:23 前后。纪律：不 spawn dev/核/桥/浏览器；只写 `test_reports/f39_stream_freeze/**`；脚本内建 deadline。

## 0. 终版对象钉死（sha/size/mtime）

| 文件 | size | sha256 | mtime |
|---|---|---|---|
| `execution.py` | 217880 | `A5C6353736986E06C563C95A36D30572A9450A0BF7391659A30B4AE0EC68F8DF` | 2026/12/7 20:12:45 |
| `test_delta_stream_continuity.py`（新增） | 6373 | `FD303EC7B422FFD9C42F73E629E9C4FCA5FD151C3048E1594D8F5EC9C0F5F3E1` | 2026/12/7 20:11:43 |
| `test_a1_model.py` | 60956 | `F130D443FBFD6B6F8374E2F459A3CA96ECF1B25D742D6804964962E3C9441E2B` | 2026/12/7 20:13:41 |
| `model_runner.py`（应无改） | 41658 | `21955AA1615C0B58EE9445FD74FFE779166E8963566303848C5DDB1A4DB6B165` | 2026/12/3 20:38:48 |
| 改前冻结 `execution.py` | 216148 | `AFC3FC180409EEC7E8449B9E5486A692ACD23FC95C5F3ACF06A31F7236C011A7` | 2026/12/7 18:08:30 |

### 0.1 改动面核验（会话目录全量 .py 比对：改前瞬时快照 vs 终版活动树）

```
ADDED(live not in snapshot): ['test_delta_stream_continuity.py']
REMOVED: []
CHANGED: ['execution.py', 'test_a1_model.py']
```

- 全 `session/*.py` 中仅 `execution.py`、`test_a1_model.py` 变更 + 新增测试；**`model_runner.py` / `http_api.py` 与改前快照 sha 完全相同**（`model_runner 21955A…`、`http_api 365D93…`）。
- app 侧文件 mtime 均早于修复窗口（20:11–20:14）：`AiSdkToChunkAdapter.ts` 2026-12-04、`burstRevealScheduler.ts` 2026-10-07、`featureFlags.ts` 2026-10-07、`u0_http_bridge.py` 2026-12-05、`sse_mapper.py` 2026-10-15 ⇒ **app 无改动**。

### 0.2 execution.py 改前→终版 diff（全文，+27/−4）

仅四处，与声明一致：
1. 新增 `ENV_DELTA_MAX_FLUSH_MS`（L167）+ `DEFAULT_DELTA_MAX_FLUSH_MS = 250`（L180）；
2. cfg 增 `max_flush_ms`（L916）；
3. `_feed` 阈值放宽（L2737-2743）；
4. `_feed_reasoning` 阈值放宽（L2769-2772）。

核心替换（text）：
```python
-            if state["chunks"] >= cfg["max_delta_rows"]:
-                # 行数预算已满——停止流中 flush，剩余缓冲 finalize 一次落账。
-                return
+            max_rows = cfg["max_delta_rows"]
+            if max_rows > 0 and state["chunks"] >= max_rows:
+                k = state["chunks"] // max_rows
+                interval_ms = min(cfg["flush_ms"] * (2 ** min(k, 8)), cfg["max_flush_ms"])
+                since = now - (state["last_flush_mono"] or state["first_mono"])
+                if since * 1000.0 >= interval_ms:
+                    self._delta_flush(sess, message_id, state, now)
+                return
```
reasoning 同形（L2769-2772），且 `last is None` 时直接 flush（安全）。

## 1. 终版探针（同假 runner 口径，导入活动树终版 execution `A5C6…`）

脚本 `probe_terminal.py`；产物 `probe_terminal_main.json`（sha `0761C652…3835`）、`probe_terminal_slow.json`（sha `EB330DFB…5903`）。有效配置含 `max_delta_rows=8, max_flush_ms=250`。

### 1.1 主变体（300 片 × 10ms = 2400 字符，与阶段一同口径）

```
exec_sha256=a5c6353736986e06c563c95a36d30572a9450a0bf7391659a30b4ae0ec68f8df
cfg={'start_ms':180,'start_chars':48,'flush_ms':120,'flush_chars':0,'flush_bytes':256,'max_delta_rows':8,'max_flush_ms':250}
pieces=300 chars=2400 interval_ms=10.0 wall_s=3.198
PART kind=text n=17
  lens=[48,96,96,96,96,96,96,96, 192,192,192,192,192,192,192,192, 144]
  gaps=[122,125,125,124,123,125,122, 248,246,248,248,247,248,246,250,187]
  maxgap=250  lastlen=144  ended_chunks=17  ended=2400  sum=2400  eq=True
```

### 1.2 更长/更慢变体（300 片 × 20ms = 3000 字符 ≈ 6s，考察速率上限）

```
cfg={...,'flush_ms':120,'max_flush_ms':250} pieces=300 chars=3000 interval_ms=20.0 wall_s=6.207
PART kind=text n=29
  lens=[50,60,60,60,60,60,60,60, 120×8, 130×12, 10]
  gaps=[120,121,122,122,122,122,122, 245,244,243,243,243,245,244,244, 263,263,266,265,263,265,265,263,265,265,263,264,21]
  maxgap=266  lastlen=10  ended_chunks=29  ended=3000  sum=3000  eq=True
```

### 1.3 判读

| 断言 | 终版实测 | 结论 |
|---|---|---|
| 第 9 条起是否停流 | 否；n=17/29，持续落账 | ✅ 永不停流 |
| 最大相邻落账间隔 | 250ms（主）/ **266ms**（慢） | ✅ ≤ `max_flush_ms(250)` + 一个输入间隔（10/20ms） |
| 末条是否吞掉大部分内容 | 144/2400=6%、10/3000=0.3% | ✅ 不再出现巨块 |
| `ended == Σdelta` | 2400==2400 / 3000==3000 | ✅ 无丢字/重复 |
| 行数符合速率上限（非旧 ≤9） | 17 / 29（随生成时长增长，≤ 时长/max_flush_ms） | ✅ 速率上限语义成立 |

> 对照阶段一改前（同 300×10ms）：`n=9`、`gap8_9=2164ms`、`lastlen=1680`（占 70%）。终版把"2.16s 停写 + 1680 巨块"变为"≤250ms 连续、末块 144"。

## 2. pytest 计数（终版，分片 ≤5min）

| 命令 | 结果 |
|---|---|
| `pytest test_delta_stream_continuity.py test_a1_model.py test_model_retry.py -q` | **56 passed in 13.10s** |
| `pytest test_execution.py test_cancel.py test_execution_system_hint.py test_execution_agent_bind.py -q` | **45 passed in 5.33s** |
| 合计 | **101 passed / 0 failed** |

（与变更档第六章"合计 101 passed"一致。）

## 3. `test_a1_model.py` 两处改动逐行审查（是否放宽产品断言）

diff（仅 2 处配置 + docstring，无断言改动）：

**① `test_delta_sink_row_budget_caps_delta_rows`**
```diff
-        delta_cfg={"...","flush_ms": 0, ... "max_delta_rows": 3})
+        delta_cfg={"...","flush_ms": 20, ... "max_delta_rows": 3})
         deltas = ...
-    assert len(deltas) <= 4, len(deltas)  # max_delta_rows(3) + finalize 1
+    assert len(deltas) <= 4, len(deltas)  # 突发合并：max_delta_rows(3) + finalize 1
     ended = ...
     assert ended["data"]["text"] == "xy" * 30
```
- 新语义下 `flush_ms=0 ⇒ interval=0 ⇒ 每片落账(30 行)`，旧 `<=4` 编码的是**旧停流语义**；改 `flush_ms=20`（阈值后 `interval=min(20*2,250)=40ms`）令零间隔突发被时间节奏合并，`<=4` 仍是**有效**断言（突发合并），`ended.text=="xy"*30` 全文断言**原样保留**。
- **结论：未放宽产品断言**，仅把测试配置从"编码旧停流"改为"编码突发合并"，并保留全文完整性断言。

**② `test_reasoning_before_text_tail_full_budget`**
```diff
-                                      "flush_ms": 0, "flush_chars": 1,
+                                      "flush_ms": 30, "flush_chars": 1,
                                       "max_delta_rows": 2})
```
- 断言（`ended` 索引先于 `text.started`、`ended.text=="R"*20`）**完全未动**。改 `flush_ms=30`（阈值后 `interval=60ms`）使"阈值后确有尾部缓冲、再由首条 text 前收口"这一前提成立——旧 `flush_ms=0` 在新语义下会每片即时落账，该前提消失。
- **结论：未放宽产品断言**，仅调整触发节奏的测试配置。

> 未发现任何断言被删除/放宽/改为恒真。两处均为 `flush_ms` 配置从 0 改为 20/30（理由正当：新语义下 0 会退化为逐片落账，使原用例失去被测前提）。

## 4. 变更档核对（`.trae/documents/20261207_模块i_流式增量行预算停流修复.md`）

与终版代码一致项：根因（停流 return）、方案（`k=chunks//max_rows`、`interval=min(flush_ms*2^min(k,8), max_flush_ms)`）与代码逐字一致；口径替代（行数硬上限→≤1 行/max_flush_ms 速率上限）与代码一致；残余风险（行数增长 60s≈≤240 行/通道、真实 UI 未活测、时间断言 100ms 抖动裕量）合理；回归 101 passed 与本复核合计一致。

**F 类问题（文档事实/算术错误，须修文，非代码缺陷）**：

| # | 位置 | 文档表述 | 实际（本叶复算） | 性质 |
|---|---|---|---|---|
| F1 | §一章·根因 `L46-47` | `execution.py:1730` / `:1753`（修复前） | 改前实际为 **`:2730` / `:2753`**（差 ~1000 行） | 事实错误（行号） |
| F2 | §一章·表 `L33` | 子会话 reasoning 大块"4916 字 / **14.8s**" | `prt_zlhdt6gs3p2c`：4916 字对应 **9042ms（9.0s）**；无 14.8s 的对应 part | 事实错误（ms 错配） |
| F3 | §一章·表 `L34` | text 大块"10618 字 / **24117ms**" | `prt_igrtw352cs6x`：delta7→delta8 = **23744ms**（delta7→ended = 23747ms）；24117 在本 DB 不可复算（差 373ms） | 口径/数字不符（疑取自另一时刻快照或转录误差） |
| F4 | §一章·表 `L30` | "小 delta 数 8（**idx 0..8**）" | 8 条小 delta 的 idx 为 **0..7**；idx 8 是第 9 条巨块 | 表述自相矛盾（轻微） |
| F5 | frontmatter `L2` | `timestamp: "2026-12-07 00:00:00"` | 占位时间（非实际创建时刻） | 元数据占位（轻微） |

- 其余算术正确：`60s/0.25s=240` 行、`1/0.01=100` 行/s、红先证 `756.4>160` / `752.8>350`、`124 字`（前 8 条小 delta 之和）、`共 9 条 = 8 预算+1 finalize` 均核对无误。
- 上述 F1/F2/F3/F4 均为**文档层面**错误，不影响代码正确性；建议修复叶更正行号与两个时间值（以本报告复算为准）。

## 5. 三值结论（收口四项）

| # | 命题 | 判定 | 依据 |
|---|---|---|---|
| ① | 改前冻结可复现 | **已证实** | 阶段一 REPORT：改前探针 `n=9 / gap 2164ms / last 1680`；DB 67/71 part n=9、gap 达 26.8s |
| ② | 终版无秒级空档且不丢字/不重复 | **已证实** | 终版探针 max gap 250/266ms（≤max_flush_ms+输入间隔）、`ended==Σdelta`（2400/3000）；pytest 101 passed |
| ③ | 子会话同构 | **已证实** | DB `ses_yecuh…` = agent=`GN-004` 子会话，改前同形 9 条冻结；终版 `_model_chat/_feed*` 无 agent 分支，fix 对主/子统一生效 |
| ④ | 无回归（限定套件） | **已证实** | 目标 7 套件 101 passed / 0 failed；会话目录仅 3 文件改动，`model_runner/app` 未动 |

## 6. 新实质缺陷

- **代码：未发现新的实质缺陷**。终版 `_feed`/`_feed_reasoning` 放宽分支对 `max_rows<=0`（落回原触发）、`max_flush_ms=0`（逐片落账）、`flush_ms=0`（interval=0）等边界均安全；`ended==Σdelta` 与 `chunks` 语义保持。
- **文档：** 仅 §4 所列 F1–F5（事实/算术/占位），非代码缺陷，只登记不修。
- 语义精化（非缺陷，供文档措辞）：保证是"相邻落账 ≤ `max_flush_ms` + **一个输入间隔**"（flush 仅在收到下一片时评估），文档"（+调度抖动）"表述略粗，建议写"（+一个 token 输入间隔）"。

## 7. Skill 加载

已显式加载并执行 `G0-zero-mask-meta-discipline-ritual`（叶角色，`references/leaf.md`）与 `popper-sword-coding`；全程独立取证、未采信修复叶自述、未改产品代码/测试/文档。

## 附件
- `probe_terminal.py` / `probe_terminal_main.json` / `probe_terminal_slow.json`
- 阶段一 `REPORT.md` / `db_analysis.json` / `probe_prefix.py` / `execution_prefix_frozen.py` / `prefix_tree/`
