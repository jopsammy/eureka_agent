# VERIFY3 · exp3 三方归一化实验 · 独立只读核验（V 叶）

- 角色：exp3 独立只读核验叶 V（不采信实验叶自述；只读全部实验产物，复跑写本目录）
- 日期：2026-11-13
- 写面：`exp3/e5_verify/**`、`exp3/tmp/**`（本文件与 `result.json`、`out/**`、`runs/**`、`rerun_*.py`、`recompute.py`、`structure_check.py`）
- 只读使用：`exp3/_harness/{runner3,corpus3,common3}.py`、`exp3/adapters/*`、`exp3/e1_original|e2_htm1|e3_cui|e4_source/**`、`modules/模块0_核适配层/u0_hsg_signal.py`、`modules/模块13_*/extractors/header_declared.py`、`modules/模块14_崔判官系统/cui/**`
- 未改：共享基线、adapters、e1–e4 任何产物、CUI 源码
- 唯一测试入口：`test_reports/_harness/test_entry_adapter.py`（F40），全部复跑带 `--approved-overrun --approval-ref "V exp3 independent rerun (verify3)"`，证据 `exp3/e5_verify/runs/**`（每案 9 件齐全，`wall_violation=false`、`orphans=[]`、`natural_exit`）
- task_id：**未看到**（本叶由 GL 拉起，未收到 task 工具返回的 `task_id`；不自造，登记为「当前不可判定」）

---

## 0. 四值结论

**核验本身 = PASS**（可核验项全部独立复核完成；4 项计时类 MISMATCH 已归因为跨会话负载差与计划口径，非造假、非数据结构错误；确定性字段全部逐位一致）。

- PASS 30 / MISMATCH 4 / GAP 15（共 49 项，逐项见 §1；C1/C1b 为同条件两次独立复跑，分列计数）
- MISMATCH 明细：C1/C1b（htm1 1e3 baseline 跨会话 −51.5%）、C5（uncapped 1e3 baseline −30.4% 边缘）、D3（计划文本「O(N) 全扫」与实测不符）
- 不可判定：无（USN 的 `BLOCKED` 属被测事实，不计本核验失败）
- 本文件**不宣称** exp3 报告闭合、不裁决架构方向

---

## 1. 核验项表（PASS / MISMATCH / GAP + 证据）

### 1.1 装置忠实性

| # | 核验项 | 结论 | 证据（原始值 → 复核值） |
|---|---|---|---|
| A1 | `adapters/original.py` 真实调用模块0 | **PASS** | `original.py:26` `import u0_hsg_signal as H`；`:80` `H.enumerate_scope_documents(...)`；`:92` `H.capture_declared_docs(...)`。非手写替代 |
| A2 | cap/scope/`.md`/depth 语义与源码一致 | **PASS** | 源码 `u0_hsg_signal.py:281-282` `HEADER_SCAN_MAX_FILES=64`、`HEADER_SCAN_MAX_DEPTH=6`；`:401-406` 仅 registry `allowed_path_prefixes`；`:417-418` `len(relative.parts)>=6` 剪枝；`:422-424` 仅 `.md`。adapter 取 `MAX_FILES=int(H.HEADER_SCAN_MAX_FILES)`（`original.py:41`），并按 `("s/a","s/b")` 分别枚举后取并集（`:79-91`，`max_files=MAX_FILES`）。**独立结构性复算**（`e5_verify/structure_check.py`）与实测一致：候选 65/128/128，found 40/74/74，recall 0.666667/0.14425/0.014762 |
| A3 | H-T-M-1 稳态确实不 walk、只处理 changes | **PASS** | `adapters/htm1.py:293-352` `apply_changes` 只遍历 `changes`，唯一 I/O 是 `_parse_file(self.root/rel)`（`:322`）；`os.walk` 仅出现在 `build_baseline` 的 `corpus3.enumerate_all_files`（`:241`）。实测 `processed_files=1/10/100` 与 Δ 一致，`samples.processed_files=[10,10,10]` |
| A4 | H-T-M-1 SQLite/MMR 真实存在；未把 Δ 当 processed 造假 | **PASS** | 真实 `sqlite3`（`:212-217` DDL、`:264` executemany、`:325-332` upsert）；真实分层 MMR（`:156-200`）；`apply_info.order_check.mmr_root_before` 与 `apply_info.mmr_root` 每 Δ 均变（10000：`73990bdd…` → `63b3eaf4…`/`0b88f2ab…`/`ba1c7d89…`）。`processed` 逐条 `+=1`（`:347`），非 `len(changes)` 直接赋值 |
| A5 | H-T-M-1 「roaring」表述 | **GAP** | 实为 **Python int 位图**（`:221-237` `_bit_set/_bit_clear` + `1<<idx`），不是 RoaringBitmap 库/格式。且每个置位需复制 `O(N/64)` 字长的大整数 ⇒ 该实现并非严格 O(Δ)（见 §3.3） |
| A6 | CUI 真调 `create_runtime` + `ingest` + `checkpoint` | **PASS** | `e3_cui/cui_impl.py:52-53` `from cui.api import create_runtime` / `from cui.types import HostEvent`；`:127-132` `create_runtime(..., backend=self.BACKEND, enable_write_lock=False)`；`:173` `self.rt.ingest(ev)`；`:259/274/385` `self.rt.checkpoint(...)`。真实函数位置：`cui/api.py:1392`、`cui/core/runtime.py:778`（ingest）、`:858`（checkpoint）。实测产出 CUI 特有字段：`root`/`seq`/`tree_written_nodes`（1e3 Δ10：root 变化、170 节点、`seq=2`） |
| A7 | CUI memory/sqlite 后端如实 | **PASS** | `CUIMemory BACKEND="memory"` → `storage_bytes()=0`（`cui_impl.py:428-431`，实测 0）+ RSS 标注；`CUISqlite BACKEND="sqlite"` → `dir_size_bytes`（实测 100：5,623,336 B；1e3：17,632,904 B）。sqlite `PRAGMA synchronous=FULL` 确有（`cui/adapters/sqlite/storage.py:107`） |
| A8 | CUI D2 claim 抽取明确标注为适配层 | **PASS** | `cui_impl.py:5-7`、`:14`、`:412-421` 明示 `anchor_map/query_anchor` 是 D2 内存 dict、非 CUI 本体；`query_path` 才走 `rt.tree.get`（`:423-426`）。findings §1.1/§8.6 同口径 |
| A9 | `runner3.py` 顺序：baseline 必须在 changes 之前；`baseline_info/apply_info` 可证基线干净 | **PASS** | `runner3.py:176` `build_baseline()` → `:179` `make_changes` → `:182` 起计时 `apply_changes`；`:227-228` 透传 `baseline_info/apply_info`。实测 e2 `baseline_info.entries=513`（=corpus anchors）、`adds_present_at_baseline=[]`；e3 `order_selfcheck.violations=[]`、`baseline_anchors=513`、add 锚点/路径均「基线前不存在」 |
| A10 | 原系统「逐文件全文解析」的边界 | **GAP** | 真实链路为 `extract_declared` → `read_bytes()` 全文，但**有 4MB 上限**（`extractors/header_declared.py:45 MAX_BYTES=4*1024*1024`，`:345-357`），超限抛 `HeaderCaptureError` 被计 `capture_errors` 并跳过。主语料最大文件 7,859 B（实测），不影响本次数字，但「全文解析」应加「≤4MB」限定 |

### 1.2 原始数据抽检（3 个 result JSON，逐字段）

| # | 抽检对象 | 结论 | 对照结果 |
|---|---|---|---|
| B1 | `e1_original/result_1000.json` ↔ E1 findings §4 | **PASS** | Δ1/10/100：base 0.1278/0.1393/0.1525、steady 0.1493/0.1392/0.1422、proc 128、recall 0.14425/0.14425/0.14230、missing 439/439/440、precision 1.0、storage 0、RSS 31.51/33.07 ✓（逐字段一致） |
| B2 | `e2_htm1/result_10000.json` ↔ E2 findings v2-2 | **PASS** | base 3.9904/3.3723/3.0627、steady 0.004516/0.009403/0.049052、proc 1/10/100、recall 1.0、storage 1,818,624/1,818,624/1,822,720、qa 33/40/50 µs、RSS 41.63/51.30 ✓；MMR root 三例均变 ✓；ops 1、6+2+2、60+20+20 ✓ |
| B3 | `e3_cui/result_cui_1000.json` ↔ E3 findings §2.2/§2.3 | **PASS** | Δ1/10/100：steady 5.278/42.891/393.614 ms、proc 1/10/100、recall 1.0、tree nodes 24/170/1363、root_changed 全 true、order violations `[]` ✓ |
| B4 | 结构性数字独立复算（不经过 adapter） | **PASS** | `structure_check.py` 由 corpus3 规则推导：anchors 60/513/5013、capped found 40/74/74、uncapped found 40/335/3260、uncapped recall 0.666667/0.653021/0.650309 —— 与 E1/E2/E3 findings **逐个吻合** |

### 1.3 独立复跑（8 个 F40 case、10 行判定，全部经 F40，证据在 `e5_verify/runs/**`）

| # | 方 | N | Δ | repeat | leaf 值 → 我的值（baseline / steady / processed / recall） | 判定 |
|---|---|---|---|---|---|---|
| C1 | htm1 | 1000 | 10 | 3 | **0.3774 → 0.1831（0.485×）** / 0.0136 → 0.00830（0.610×，±5ms 内） / 10→10 / 1.0→1.0 | **MISMATCH**（baseline −51.5% > ±30%） |
| C1b | htm1（同条件第二次） | 1000 | 10 | 3 | 0.3774 → **0.1880（0.498×）**；steady 0.00678；proc 10；recall 1.0 | 同上（系统性、非偶发） |
| C2 | htm1 确定性字段 | — | — | — | processed 10=10、recall 1.0=1.0、missing/extra/path_mismatch 0=0、selfcheck/redfirst 全 true | **PASS** |
| C3 | cui_mem | 1000 | 10 | 3 | 1.5382 → 1.3430（0.873×） / **0.0429 → 0.0229（0.534×，±5ms 内）** / 10→10 / 1.0→1.0；tree nodes 170→170；root_changed true；order violations `[]` | **PASS** |
| C4 | original（cap=64） | 10000 | 10 | 3 | 0.2017 → 0.1919（0.951×） / 0.1771 → 0.1657（0.936×） / 128→128 / 0.014762→0.014762；per_scope 64/64→64/64 | **PASS** |
| C5 | original_uncapped | 1000 | 10 | 3 | **0.9122 → 0.6348（0.696×，−30.4%）** / 0.9701 → 0.6816（0.703×） / 651→651 / 0.654971→0.654971 | **MISMATCH（边缘，仅超 30% 线 0.4pp）** |
| C6 | original_uncapped 确定性字段 | — | — | — | processed 651=651、missing 177=177、recall 0.654971=0.654971、extra/path_mismatch 0=0 | **PASS** |
| C7 | CUI sqlite 基线 | 1000 | — | 1 | 26.03 → **22.87 s（0.879×）**；entries 513=513；tree_written_nodes 12,628=12,628；storage 17,637,000→**17,632,904 B（−0.02%）** | **PASS** |
| C8 | RDCW watcher | 1000 | K=10 | 1 | 计划 10/10、0 missing / 0 extra；raw 24（leaf 20）；p95 原始 0.105ms（leaf 0.289）；负延迟 16/18（leaf 9/10）；溢出 0；`canceled_io=true`、`thread_joined=true`、`aborted_normal_995=true` | **PASS** |
| C9 | USN 复核 | — | — | — | `CreateFileW(r"\\.\D:", GENERIC_READ)` → `opened=false`、`winerror=5` → `BLOCKED(WinError 5)`（与 leaf 完全一致） | **PASS** |
| C10 | original（cap=64）同会话对照 | 1000 | 10 | 3 | 0.1393 → 0.1640（1.177×） / 0.1392 → 0.1429（1.027×） / 128→128 / 0.14425→0.14425 | **PASS** |

**关键旁证（跨系统基线比值的会话敏感性）**：同一 N=1000 下 `htm1 / original` 的 baseline 比值——
leaf 同会话 = 0.3774 / 0.1393 = **2.71×**；我的会话 = 0.1831 / 0.1640 = **1.12×**。原系统（小规模有界扫描）两会话几乎不变（0.128→0.164），而 htm1（逐文件写 SQLite）在两会话差 ~2 倍 ⇒ **1e3 档的「基线倍数」不可作稳定结论**；1e4 档的 16.8×（htm1 3.37s vs 原系统 0.20s）由「原系统 cap 有界」+「htm1 O(N)」两个结构事实支撑，才可引用。

### 1.4 外推复算

| # | 核验项 | 结论 | 依据 |
|---|---|---|---|
| D1 | E3 外推算术 | **PASS** | `sqlite: 26.032ms/文件 ×10 = 260.32s（声称 260.3）`、`×100 = 2603.2s（声称 2603.2）`、`7×260.3 = 1822.1s（声称 1822.2，舍入）`、`17637 B×1e4 = 168.2MB（一致）`；`fs: 151.578ms×1000 = 151.6s（一致）`；`memory 1e5 = 15.01–24.3s ×10 = 150.1–243.0s（一致）` |
| D2 | 线性外推的乐观偏差 | **GAP** | 见 §3.3：逐文件常数法忽略超线性项（页缓存/AV 扫描、SQLite WAL/索引深度、NTFS 目录索引、GC/页错误），且 htm1 的位图更新本身含 `O(N/64)` 项 |
| D3 | 计划 §1 口径「原系统每次全扫（O(N)）」 | **MISMATCH** | 实测 cap=64×2 scope ⇒ 稳态候选恒 **128（N≥1000）**，与 N、Δ 均无关（1e3/1e4 皆 128；Δ=1/10/100 皆 128）。E1 findings §8.4 已自行更正为「有界盲区换常数时间」；**计划原文与报告不得再写 O(N) 全扫** |

### 1.5 E4 复核

| # | 核验项 | 结论 | 依据 |
|---|---|---|---|
| E1 | `rdcw_watcher.py` 纯 ctypes / 无 admin / 无窗口 | **PASS** | 仅 `ctypes/ctypes.wintypes/os/struct/threading/time/pathlib`（全文 import 段）；无 pywin32、无 `subprocess`、无 user32/ShowWindow；`CreateFileW` 用 `FILE_LIST_DIRECTORY + FILE_FLAG_BACKUP_SEMANTICS`（`:151-159`），未提权；USN 探针 `GENERIC_READ` 实测 WinError 5 |
| E2 | 取消 / 超时 | **PASS（带限定）** | `stop()` 走 `CancelIoEx` + `thread.join(timeout=5)`（`:274-296`），`wait_for_paths(..., timeout=10)`（`:253`）；实测 `canceled_io=true / thread_joined=true / join_timeout=false / aborted_normal_995=true`。**限定**：`ReadDirectoryChangesW` 为同步调用，`CancelIoEx` 对同步 I/O 非契约性保证；本实现只记录 `join_timeout`，不保证线程必退（见 G6） |
| E3 | watcher N=1000 K=10 独立复跑 | **PASS** | 10/10 路径、0 missing / 0 extra、raw 24、目录事件 6、溢出 0、errors `[]`；自检「观测确实发生」（planned=10、raw>0）成立 |
| E4 | USN 复核 | **PASS** | `opened=false`、`winerror=5`（与 leaf 一致） |

### 1.6 关键论断抽查（5 条）

| # | 论断 | 结论 | 原始证据 |
|---|---|---|---|
| F1 | 「CUI Δ1 写 24 节点」 | **PASS** | `result_cui_100/1000/10000_d1.json` 的 `apply_info.tree_written_nodes` 均 = 24；sqlite Δ1 亦 24；我的 Δ10 复跑 = 170（与 leaf Δ10 170 一致） |
| F2 | 「原系统 cap=128 是有界盲区」 | **PASS** | capped processed 恒 128（N=1e3/1e4，Δ 无关，`samples.processed_files=[128,128,128]`）；我的 1e4 复跑 128、per_scope 64/64；uncapped 同语料 650/6500；结构复算 42+32=74 |
| F3 | 「sqlite 1e3 基线 26s」 | **PASS** | `probe_sqlite_1000.json`: 24.66/26.03/26.24s；独立复跑 22.87s（−12%）；entries 513、nodes 12,628、storage 17.63MB 三项完全一致 |
| F4 | 「watcher 非管理员可用」 | **PASS** | `CreateFileW(directory)` `winerror=0`、`armed=true`；我的复跑同样 10/10、0 漏 |
| F5 | 「H-T-M-1 Δ 与 N 解耦」 | **PASS** | 三个 N 的 Δ1 steady 5.5→4.9/6.1/4.5ms（量级持平）、processed=Δ；我的 Δ10 复跑 processed=10、steady 6.8–8.3ms |

### 1.7 报告一致性 / 装置口径（GAP）

| # | 项 | 结论 | 说明 |
|---|---|---|---|
| G1 | `summary_triad.json` 版本混用 | **GAP** | `build_summary.py` 对 `original/original_uncapped` 读 `result_100{0}.json`（**v1**，D-T3 修复前）、对 htm1/cui 读 v2 产物。E1 findings §11 另有 v2 recheck（0.1558/0.1449…）。表内未标注版本 ⇒ 报告必须标注或重建 |
| G2 | `runner3` 通用 red-first 是自指判据 | **GAP** | `runner3.py:236-253` 用 `expected_after` vs `expected_after minus-one`，**完全不接触 adapter 输出**；`redfirst_all_non_tautological=true` 不能当作「系统判据能红」的证据，只有各 adapter 的 `red_first()` 才是系统级 |
| G3 | `summary_triad.json` 缺 repeat/n 字段 | **GAP** | `original_uncapped @1e4` 为 **n=1、deadline=118** 的补充口径（`result_uncapped_10000.json#protocol_deviation` 已披露、`samples` 长度=1），但汇总表看不出 n=1，易被当成 3 次中位数 |
| G4 | `probe_*` 的计时类 red-first 近恒真 | **GAP** | `probe_sqlite_1000.json` / `probe_fs_100.json` 的 `red_first.median_positive`（断言 median>0 必失败）是计时常识，不是系统判据；该两项 PASS 只证明「计时为正」，不证明基线数字正确（数字正确性由 entries/anchor map 自检支撑） |
| G5 | E4 「≈20 节点/文件，与 E3 一致」 | **GAP（措辞）** | E4 Δ10 202 nodes/10 文件 ≈20/文件；E3 对应值为 Δ1=24/变更、Δ10=17/变更。应写「202 节点/10 文件；E3 Δ1=24、Δ10=17」，避免「一致」造成 24≈20 的误读 |
| G6 | watcher 取消语义 | **GAP（限定）** | 同步 RDCW + `CancelIoEx`，实测一次成功（join 未超时），但非保证；且阻塞读无单次超时，只有调用方 `wait_*` 的 10s 截止与整案 F40 墙 |
| G7 | CUI 1e4 基线为分段 checkpoint | **GAP（口径）** | 1e4 按 `BASELINE_CHUNK=2000` 分 5 次 checkpoint（因 `MAX_FRAME_BYTES=1_048_576`，`probe_frame_limit.json` 复现 CUI-E-204）；1e3 为 1 次。1e4 与 1e3 的「单次基线」不完全同口径 |
| G8 | CUI `enable_write_lock=False` | **GAP（范围）** | 实验关闭跨进程写锁，未覆盖多写者；报告不得据此声称并发写安全 |
| G9 | 跨会话计时不稳 | **GAP（重要）** | 同一 htm1 1e3 基线：leaf 0.343–0.462（中位 0.377）vs 本叶 0.178–0.200（中位 0.183/0.188），**系统性 2× 差**；原系统同条件仅 0.128→0.164。⇒ 绝对毫秒数与「跨系统基线倍数」必须限定为**同会话**；跨会话只能引用量级与结构事实 |
| G10 | 1e5/1e6 的可测性 | **GAP（重要）** | 见 §3.4：1e5 memory 外推 RSS≈3.0GB（超 F40 1024MB）、sqlite 1e6≈7.2h/17.6GB、fs 1e6≈42h，均**结构性不可测**；只能作模型数字 |
| G11 | `original.py` 的 `MAX_DEPTH` 常量未使用 | **GAP（无害）** | `original.py:42` 定义但未传参；深度语义由真实函数内建常量承担。不影响结果，但属死代码 |
| G12 | E3/E4 的 D1 边界表述 | **GAP（措辞）** | watcher（E4）与 harness 事件（E3）都是 D1 事件源；报告须统一写「D1 来自事件源（harness/RDCW），D2 来自适配层」，不得写成 CUI 自带发现能力 |

---

## 2. 独立复跑数字表（本叶实测，非引用）

| 案 | 命令要点 | baseline 中位 | steady 中位 | processed | recall | 结构证据 |
|---|---|---|---|---|---|---|
| htm1 N=1000 Δ=10 r=3 | `runner3 --adapter htm1` | **0.1831s**（样本 0.199/0.183/0.178） | **8.30ms**（10.56/6.48/8.30） | 10（10/10/10） | 1.0 | MMR root 变化、sqlite 196KB |
| htm1 同条件第二次 | 同上 | **0.1880s**（0.200/0.180/0.188） | 6.78ms | 10 | 1.0 | 同上 |
| cui_mem N=1000 Δ=10 r=3 | `runner3 --adapter cui` | **1.3430s**（1.354/1.343/1.267） | **22.90ms**（22.90/26.71/22.89） | 10 | 1.0 | root_changed=true、nodes=170、violations=[] |
| original(cap) N=10000 Δ=10 r=3 | `runner3 --adapter original` | **0.1919s**（0.212/0.151/0.192） | **165.7ms**（165.7/170.3/162.5） | 128 | 0.014762 | per_scope 64/64 |
| original(cap) N=1000 Δ=10 r=3 | 同上 | **0.1640s**（0.180/0.138/0.164） | **142.9ms**（131.6/142.9/224.1） | 128 | 0.14425 | — |
| original_uncapped N=1000 Δ=10 r=3 | `runner3 --adapter original_uncapped` | **0.6348s**（0.740/0.635/0.622） | **681.6ms**（656.7/745.7/681.6） | 651 | 0.654971 | missing 177 |
| CUI sqlite N=1000 基线 r=1 | 自写 `rerun_cui_sqlite.py` | **22.87s**（engine 22.81：enum 0.033 + ingest 1.939 + checkpoint 20.874） | — | entries 513 | — | nodes 12,628、storage 17,632,904 B |
| RDCW N=1000 K=10 r=1 | 自写 `rerun_watcher.py` | — | 事件延迟 p95（clamp）0.105ms；计划→观测 10/10 | — | — | raw 24、dir 6、溢出 0、stop 正常 |
| USN | 同上 | — | — | — | — | `opened=false`、`winerror=5` |

F40 证据：`e5_verify/runs/{htm1_1000_d10, htm1_1000_d10_rep2, cui_mem_1000_d10, original_10000_d10, original_1000_d10, uncapped_1000_d10, cui_sqlite_1000_baseline, watcher_1000_k10}/01_*/{result,time_wall,preflight,cmd,stdout,stderr,progress,resources,orphans}.json|log`

容差判定口径（按任务书）：steady = ±50% 或 ±5ms 取大者；baseline = ±30%；正确性 = 完全一致。
- steady 全部 PASS（差值均 <5ms 或比值 ∈[0.53,1.03]）
- baseline：4 案 PASS（cui_mem / original 1e4 / original 1e3 / sqlite）、2 案 MISMATCH（htm1、uncapped；均由 §1.3 跨会话负载差解释，且我同会话内 3 次采样离散度 <±10%）
- 正确性（processed / recall / missing / extra / path_mismatch / tree nodes / storage）：**8 案全部逐位一致**（计时字段除外）

---

## 3. 外推复算（公式 + 假设 + 算术 + 乐观偏差）

### 3.1 公式与实测常数

线性外推基线：**B(N) = c · N**，`c = B(N₀)/N₀`（N₀ = 最外侧实测档）。稳态增量：**T(Δ) = a + b·Δ**（以三个 Δ 的最小二乘/两端点拟合）。

| 系统 | 基准 N₀ | 实测基线 | 每文件常数 c | 1e5 外推 | 1e6 外推 |
|---|---|---|---|---|---|
| 原系统（cap=64） | 1e4 | 0.186–0.208s | **不适用**（有界 ≤128 候选） | ≈0.19–0.21s（不变） | ≈0.19–0.21s（不变） |
| 原系统（cap 解除） | 1e4 | 9.2479s（n=1） | 0.925 ms/文件 | **92.5s** | **925s（15.4min）** |
| H-T-M-1 | 1e4 | 3.063–3.990s | 0.306–0.399 ms/文件 | **30.6–39.9s** | **306–399s（5.1–6.7min）** |
| CUI memory（engine） | 1e4 | 15.01–24.30s | 1.50–2.43 ms/文件 | **150–243s** | **1501–2430s（25–40min）** |
| CUI sqlite | 1e3 | 26.03s（leaf probe；复跑 22.87s） | 26.03（22.87）ms/文件 | **2603s（2287s）≈38–43min** | **26032s（22873s）≈6.4–7.2h** |
| CUI fs | 100 | 15.158s | 151.58 ms/文件 | **15158s ≈4.2h** | **151578s ≈42h** |

稳态（实测，不外推 N）：

| 系统 | a（ms） | b（ms/变更） | Δ=1 | Δ=10 | Δ=100 |
|---|---|---|---|---|---|
| H-T-M-1 @1e4 | 4.07 | 0.450 | 4.5ms | 9.4ms | 49.1ms |
| CUI memory @1e4 | 4.72 | 2.793 | 7.5ms | 34.6ms | 284.0ms |

### 3.2 与 E3 已声明外推的算术核对

- `260.3s`、`2603.2s`、`1822.2s`（7×基线）、`168.2MB`、`151.6s`、`150–243s` —— **全部算术正确**（见 D1）。
- 唯一措辞问题：`sqlite 1e4 单基线 ≈260s` 的依据是 **1e3 probe ×10**，属模型外推；报告不得写成「实测 260s」。

### 3.3 线性外推的乐观偏差（必须标注）

1. **逐文件常数法假设「每文件成本与 N 无关」**。实测已见方向性偏差：uncapped 原系统 per-file 0.912ms（1e3）→ 0.925ms（1e4，+1.4%）；htm1 0.377ms（1e3）→ 0.337ms（1e4，−10.6%，固定成本摊薄）。两种方向都存在 ⇒ 线性模型在 1e5 以上**误差方向不确定，不能宣称上下界**。
2. **htm1 的索引层不是纯 O(Δ)**：`_bit_set/_bit_clear` 用 `1 << idx` 的 Python 大整数，单次操作复制 `O(N/64)` 字。Δ=100 @1e6 时约 200 次位操作 × ~125KB ≈ 25MB 内存拷贝（数 ms~数十 ms），与实测 Δ=100 的 49ms 同量级 ⇒ 「稳态与 N 无关」只在 ≤1e4 实测成立。SQLite 页缓存未命中、B-tree 深度同样随 N 增长。
3. **CUI memory 的 1e5 首先撞资源**：1e4 RSS 296–321MB（基线峰值 296–310MB、稳态峰值至 320.7MB）→ 1e5 ≈3.0GB（线性），超 F40 默认 1024MB、逼近本机可用内存；实际会在测量前 OOM/抖动，所谓「1e5 基线 150–243s」不可能由本装置测得。
4. **sqlite/fs 的 1e5+ 是磁盘与目录规模主导**：sqlite 1e6 需 ~17.6GB DB、fs 1e6 需 ~42h；NTFS 目录项规模、WAL 检查点、Defender 扫描使 per-file 成本随规模上升 ⇒ 线性外推偏乐观。
5. **外推未计 harness 成本**：`runner3` 每个 steady repeat 都 `copytree` 整个语料；1e5 档仅复制就远超 300s whole 墙 ⇒ 1e5/1e6 对任何系统都属 `BLOCKED(cost)`，不是「慢但可跑」。
6. **Δ 外推**：Δ=1/10/100 的线性（a+bΔ）只在这三点成立；CUI 还有 `MAX_FRAME_BYTES` 帧上限（批量 Δ 的反向 Δ 整批一帧），Δ 增大到某阈值会直接 `CUI-E-204`，不是线性变慢。

### 3.4 结论口径

- 1e5/1e6 **只能**写作「线性模型外推（未实测，依据 N₀=…）」，并附公式与 N₀；
- 报告禁止出现无「外推」限定词的 1e5/1e6 秒数；
- 「O(Δ)」应写作「≤1e4 实测与 N 解耦；1e5+ 未验证，且 htm1 的位图实现含 O(N/64) 项」。

---

## 4. 对报告应如何表述的建议（必须加的限定）

1. **基线绝对时间**：全部标注「同会话 3 次中位数；跨会话可有 ~2× 差异（实测 htm1 1e3：0.377s vs 0.183/0.188s）」；跨系统倍数只在**同一 N、同一批**内引用。
2. **原系统**：不得写「每次全扫 O(N)」。正确表述 =「每次重新枚举，但受 cap=64/scope 约束，候选上界 128 ⇒ 时间近似常数；代价是永久性盲区（1e4 仅见 128/6500 ≈ 2%）」。`cap 解除` 的 1e4 数字必须标 **n=1、deadline=118、repeat=1**。
3. **H-T-M-1**：`roaring` → 改「位图倒排（Python int bitset，非 RoaringBitmap）」；O(Δ) 加「实测 ≤1e4」与「位图 O(N/64) 更新」限定；4KB 探针注明「主语料未埋盲区，盲区另证」。
4. **CUI**：每次都写「D1=事件源、D2=适配层 ≤4KB 探针、`query_anchor` 非 CUI 能力」；memory 的 `storage=0` 必须与 RSS（34/64/~300MB）并列；1e4 基线注明「5×2000 分段 checkpoint（CUI-E-204 帧上限）」；sqlite/fs 注明 `synchronous=FULL`/逐对象 fsync 是瓶颈来源；`enable_write_lock=False`。
5. **Δ 轴**：N=100 的 Δ=100 实际 60（clamp），图上按实际值标注，或改用「每变更 ms」。
6. **red-first**：不要用 `redfirst_all_non_tautological` 单独背书系统判据（runner 通用项是自指）；列出各 adapter 的系统级判据（原系统 2 条、htm1 3 条、CUI 3 条 + 顺序 1 条）。
7. **E4**：watcher 延迟写「亚毫秒、低于 Python 计时粒度；clamp 后 p95≈0.1–0.3ms」，**禁止写 0ms**；5.72× / 45.6× 标「单次采样」；watcher 不是持久账本，停机期事件会丢。
8. **外推**：所有 1e5/1e6 数字加「线性外推/未实测/N₀」；给出 §3.3 的乐观偏差；1e5+ 定性为 `BLOCKED(cost+resource)` 而非「性能差」。
9. **汇总表**：`summary_triad.json` 需补 `vintage`（v1/v2）与 `repeat/n` 两列（尤其 `original_uncapped@1e4` n=1）；或直接用 v2 recheck 重建 original 行。

---

## 5. 未闭合 / 不可判定

1. **task_id**：未看到（当前不可判定）；请 GL 从其 task 工具结果逐字回填 `exp3-plan.md §8`。
2. **1e5/1e6**：本机与 F40 均不可测（资源/时长/墙），仅有模型数字；未闭合。
3. **CUI 多写者 / 跨进程恢复 / attach 重放**：`enable_write_lock=False`，未覆盖；未闭合。
4. **watcher 高突发（缓冲区 122 溢出）**：未压测；`read` 无单次超时；取消只实测一次成功；未闭合。
5. **htm1 4KB 探针**：主语料 header 前置，盲区只在独立小语料证明；真实文档头部 >4KB 的覆盖率未量化；未闭合。
6. **原系统 >4MB 文档**：`MAX_BYTES` 上限导致 capture 跳过，本次语料未触发；未闭合。
7. **跨会话计时稳定性**：已量化 1e3 档 ~2× 波动，但未定位到具体元凶（AV/页缓存/CPU）；未闭合。
8. **E2/E3 v1 产物**：已保留留痕（`*_v1_fixture_defect.json`），本次只抽检 v2；v1 全量未逐案复核（其结论已由 v2 取代）。

---

## 6. 本叶写过的路径

- `exp3/e5_verify/VERIFY3.md`、`exp3/e5_verify/result.json`
- `exp3/e5_verify/rerun_htm1.py`、`rerun_cui_mem.py`、`rerun_original.py`、`rerun_original_1000.py`、`rerun_uncapped.py`、`rerun_cui_sqlite.py`、`rerun_watcher.py`
- `exp3/e5_verify/recompute.py`、`structure_check.py`、`dump_results.py`
- `exp3/e5_verify/out/**`（`rerun_*.json`、`recompute.json`、`structure_check.json`）
- `exp3/e5_verify/runs/**`（8 个 F40 case 的完整证据）
- `exp3/tmp/**`（语料/索引临时目录；F40 case 内按自身范围清理，本叶自建的 `tmp/v_e4`、`tmp/v_cui_sqlite` 已删除；`tmp/<adapter>/corpus_*` 为共享语料路径，由 runner3 重建/复用，未额外清理）

**未写**：`_harness/**`、`adapters/**`、`e1_*/**`、`e2_*/**`、`e3_*/**`、`e4_*/**`、CUI 源码、`public/**`、`.eureka/**`、`.trae/**`。
