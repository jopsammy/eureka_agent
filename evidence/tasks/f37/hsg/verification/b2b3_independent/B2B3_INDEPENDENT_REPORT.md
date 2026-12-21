# B2 / B3 独立复核报告（READ-ONLY）

> **强制召回块**：G0-zero-mask-meta-discipline-ritual（Zero/lelouch）已逐字召回并加载；本节点显式召回并继续向下传递。角色 = B2/B3 独立复核叶。
>
> 性质：**独立复核**，不是签收、不是迁移结论、不是治理批准。
> 唯一写面：`test_reports/f37/hsg/verification/b2b3_independent/**`。
> 未写 `.trae/specs/**`、root `.anchors/**`、`.eureka/**`、`public/**`、`current-note.md`、H14、B2/B3 产物。未运行 dev/live/核/桥；未调用 Homura/U1。
> 生成时间：`2026-11-19T10:45:49Z`（本机 UTC，对应本机 +0800 18:45）。
> 运行入口：`test_reports/_harness/test_entry_adapter.py`（唯一测试入口）；run = `20261119T104549Z_27572`，2/2 PASS，exit 0。

---

## 0. 总判定

| 包 | 判定 | 依据 |
|---|---|---|
| **B2（scope 59）** | **PASS（结构/字节级独立复算一致）** | 31/31 mandatory 检查通过 |
| **B3（legacy 86）** | **PASS（结构/字节级独立复算一致）** | 42/42 mandatory 检查通过 |
| 红先证 | **PASS** | 5 个判据 × RED+GREEN 全部成立（`red_first_all_detected=true`） |

边界：PASS 只表示**两份包自身的计数、集合、哈希与边界声明可被独立复算并对上**；不表示 claim 语义为真、不表示迁移闭合、不表示人类签收、不表示 C-HSG-6/C-HSG-12/H2 通过。

---

## 1. B2 独立复算（59 / 62 / 3）

| 判据 | 包内声明 | 独立实测 | 一致 |
|---|---|---:|---:|
| 当前 `.trae/specs` direct 目录 | 62 | **62** | ✅ |
| out-of-scope | 3 | **3** | ✅ |
| expected59 = 62 − 3 | 59 | **59** | ✅ |
| `B2_ROWS_SCOPE59.json` 行数 | 59 | **59** | ✅ |
| 行集 == expected59 | true | **true** | ✅ |
| 3 个 out-of-scope 未入行 | true | **true** | ✅ |
| cohort 44 / 12 / 3 | 44/12/3 | **44/12/3** | ✅ |
| 映射 claim | 44 | **44** | ✅ |
| claim id 唯一 | 44 个不同 id | **44** | ✅ |
| status | 30/13/1 | **30/13/1** | ✅ |
| relations | 3（s3a→s1/s2-b/s2-continuity） | **3，且目标逐字一致** | ✅ |
| 48 冻结 | 48 | **48（44 文档 + 4 无文档）** | ✅ |
| 有当前源 | 47 | **47** | ✅ |
| 无当前源 | `f26-s-cluster-generalization` | **同** | ✅ |
| 12 列名新增 | 12 | **12** | ✅ |
| 3 空目录 present | 3 | **3**（file_count=0） | ✅ |

独立口径说明：

- 3 个未列名目录 `f38-rc-turn-axis` / `r16_6-dtotal-ddom-causal` / `r17-dtotal-under-300` 均**真实存在**，且 `mapped=false` / `claim_id=null` / `in_scope59=false`；**未被塞进 59**。
- 59 行逐目录从磁盘重算 `four_anchor_mask`、top-level `file_count`、四锚 SHA-256：**与 B2 行逐项一致**（59 行 none-mismatch）。
- 44 条 claim 由 `h14/documents/*.md` 的 `anchor-header` 块**独立解析**（不经 B2 生成器），claim id 集、status、relation targets、evidence count **逐行一致**。
- 48 冻结行由 `03_anchor_migration_inventory.md` §2.1 + §3 表独立解析；`f23-rules` → `f23-rules-reconciliation` 的别名与 B2 声明一致。
- inventory 正文列出的 **12 个 additional direct task folders** 与 B2 的 `declared_new_12` **逐 slug 相同**；且 3 个 out-of-scope 不在该 12 内。

### 1.1 B2 差异（1 项，informational，不影响 59 计数）

| 项 | inventory（as-of 09:45） | 当前磁盘 / B2 行 | 判定 |
|---|---|---|---|
| `f35-ux-soundscape` 四锚 mask | `1010` | `1111` | **inventory 过期**；当前目录确有 `topology.md`（38,145B）。B2 行取当前磁盘，正确；但 B2 未显式登记该 mask 变化 |

### 1.2 B2 源 hash 漂移（保留，未被吞掉）

独立重算 44 claim 全部 `.trae/specs/<slug>/*` evidence 的 hash：

- 唯一漂移主体 = **`f37-homura-s-gun`**，漂移文件 = `spec.md` + `tasks.md`。
- 声明值 vs 当前值：
  - `spec.md`: `sha256:ff5d414c…3ac7` → `2be96757…b933`
  - `tasks.md`: `sha256:727efce6…57a2` → `6c92256a…8fa8`
- B2 行 `evidence_hash_drift` 非空、`B2_SCOPE59_CHECK.json.drift_subjects=["f37-homura-s-gun"]`、`B2_SCOPE59_FINAL.md` 仍写「final G2 / B1 refresh 待办」——**漂移仍被登记，未被静默吞掉**。

### 1.3 B2 状态 30/13/1 的依赖链（复核发现，非缺陷）

- inventory（09:45）记录 header 分布为 **32/11/1**，并列 `f37-homura-s-gun`（源 open）与 `popper-sword`（源 partial）为「源桶 vs header closed」的 B0 blocker。
- 实测 `h14/documents/**` 44 篇的 mtime 全为 **16:25:29**，且 **44/44 与 `b1/staging/*.md` 字节相同** ⇒ 该目录由 **B1 publish** 覆盖。
- `B1_LEDGER.md` 明示：「两项 status 纠正导致 oracle 计数 **32/11/1 → 30/13/1**（预期）」。
- 因此 B2 依赖的 30/13/1 是 **B1 publish 之后的 header 集**，不是 inventory 的 32/11/1；该变化有上游留痕，**不构成 B2 的静默吞掉**。但 B2 本身未把「h14 文档被重写」写成 drift，读 B2 时需知道这一依赖。

---

## 2. B3 独立复算（86 / 62 / 12 / 12 / 74 / 8 / 4 / 130 / 32 / 44）

| 判据 | 包内声明 | 独立实测 | 一致 |
|---|---|---:|---:|
| H-05 legacy 行 / distinct id | 86 / 86 | **86 / 86** | ✅ |
| bucket `placeholder/unbacked/open` | 62/12/12 | **62/12/12**（由 `placeholder`+`has_event` 重推） | ✅ |
| status `不可判定/未闭合/已闭合` | 74/8/4 | **74/8/4**（由 `status_sub` 重推） | ✅ |
| root 全文件 / JSON | 131 / 130 | **131 / 130** | ✅ |
| 直下 / `_history` 嵌套 | 118 / 12 | **118 / 12** | ✅ |
| 承载 legacy id 的文件 | 98 | **98** | ✅ |
| 承载 nonlegacy id 的文件 | 32 | **32** | ✅ |
| distinct id | 118 | **118 = 86 + 32** | ✅ |
| distinct nonlegacy id | 32 | **32** | ✅ |
| 「44」文件补集 | 44 | **44 = 32 nonlegacy-id 文件 + 12 嵌套历史文件** | ✅ |
| 重复 id | `S2:步1`=11 / `S2:步2`=3 | **11 / 3，且仅此两个** | ✅ |
| root 字节漂移 | 8（`S2:步1..8`） | **8，逐 id 一致** | ✅ |
| claim id 非 ASCII 净化 | 30 | **30** | ✅ |
| legacy id 缺失 | 0 | **0（86/86 命中）** | ✅ |
| root status 漂移 | 0 | **0** | ✅ |
| root `.anchors` 未被本包改动 | 131 / 243,032 / `128f0601…cdf7` | **131 / 243,032 / `128f0601…cdf7`** | ✅ |

### 2.1 「130 / 86 / 44」口径精确拆解（复核确认 B3 口径正确）

- **130** = 130 个 JSON（+ `.gitkeep` = 131 文件）。
- **86** = legacy distinct id 数；86 个 id 全部在 root 直下命中。
- **98** = 承载 legacy id 的**文件**数（86 直下 + 12 嵌套历史）。
- **32** = 承载 nonlegacy id 的**文件**数，也正好是 **32 个 distinct nonlegacy id**。
- **44** = 130 − 86 = 移除 86 个 legacy **直下主文件**后的**文件补集** = 32 个 nonlegacy-id 直下文件 + 12 个 `_history` 嵌套文件（后者承载的是 **legacy id** `S2:步1/步2`）。
- ⇒ **「44 个 nonlegacy id」是错误读法**；正确是 **32 个 nonlegacy id / 44 个补集文件**。B3 的口径与本次独立复算一致，未掩盖。
  - 注：`03_anchor_migration_inventory.md` 第 326 行确有「current root `.anchors` has 44 nonlegacy ids」的措辞——按本复算该措辞不准确（应为 32 distinct nonlegacy id）；B3 已将其校正，未沿用错误口径。

### 2.2 root `.anchors` 前后对比（文件数 / manifest）

| 时点 | 文件数 | 字节 | manifest | 说明 |
|---|---:|---:|---|---|
| inventory（09:45） | 131 | — | `e532ed17…0f61` | 审计时快照 |
| B3（18:01） | 131 | 243,032 | `128f0601…cdf7` | 以 `/` 分隔 relpath 复现 |
| 本次复核（18:45） | 131 | 243,032 | `128f0601…cdf7` | 131/131 逐文件 SHA-256 与 B3 记录相同 |

- **文件数前后一致**（131 / 130 JSON + `.gitkeep`）。
- **manifest 在 inventory → B3 之间发生变化**（`e532ed17…` → `128f0601…`），与 B1 publish 对 root 的写入时间线一致；该变化**不由本复核或 B3 造成**。
- **B3 之后未再变化**（逐文件哈希全等）。B3 的「未被本包改动」声明只覆盖其运行之后，不覆盖 09:45→18:01 之间的上游变化。

### 2.3 哈希复算

- 86 行 `current_root_sha256` 与当前 root 文件字节**逐一相同**。
- `legacy-86.anchor.md` 声明的 evidence hash 与当前 root 字节比对：**8 条漂移**（`S2:步1..8`），与 B3 登记一致。
- root 树 manifest 复算：**注意分隔符口径**——B3 记录值 `128f0601…cdf7` 仅在 **relpath 使用 `/`** 时复现；若用 Windows 原生 `\` 得到 `ef329003…a41f`（文件数/字节数不变）。以**逐文件 131/131 SHA-256 与 B3 记录完全一致**为准，二者已互证 root 未被改动。此为**复算工具口径注记**，不是 B3 缺陷。

### 2.4 边界与人类门（复核确认）

- B3 的 86 行是**只读对账台账**，未执行 tombstone / 移动 / 删除 / 归档；`B3_REPORT.md` 明写未执行。
- C-HSG-6 / C-HSG-12 / H2 / 窗口 token：**未发生**；`B3_INDEPENDENT_CHECK.json` 自述 `claims_b3_closed=false` / `claims_c_hsg_6_passed=false`。
- 本复核同样不主张上述任一人类门。

---

## 3. 红先证（判据非恒真）

`B2B3_INDEPENDENT_REDFIRST.json`：`red_first_all_detected=true`。

| # | 判据 | RED（必须抛错） | GREEN |
|---|---|---|---|
| R1 | B2 62−3=59 | 断言 58 → `got 59` 抛错；断言「62 即 59」→ `got 62` 抛错 | 62/3/59/rows=59 通过 |
| R2 | B3 86 集完整 | 去掉 1 id → `present=85` 抛错；加伪 id → 缺失抛错 | 86 distinct 全命中 |
| R3 | B3 「44」≠ 44 ids | 断言 distinct nonlegacy=44 → `got 32` 抛错；断言补集=32 → `got 44` 抛错 | 32 + 12 = 44，distinct=32 |
| R4 | B2 claim 唯一 | 复制 1 个 claim id → `uniqueness=43` 抛错 | 44 唯一 |
| R5 | B3 root 字节漂移 | 断言漂移=0 → `got 8` 抛错 | 8 条 `S2:步1..8` |

---

## 4. 未闭合 / 残余

| # | 项 | 性质 | 归属 |
|---|---|---|---|
| U1 | `f37-homura-s-gun` 的 `spec.md`/`tasks.md` 源 hash 漂移 | 未修；B2 已登记 | final G2 / B1 refresh |
| U2 | 3 个 out-of-scope 目录（`f38-rc-turn-axis` / `r16_6-dtotal-ddom-causal` / `r17-dtotal-under-300`）归属 | 未认领 | 人类 / 并行臂 |
| U3 | `f35-ux-soundscape` 的四锚 mask 从 `1010` 变为 `1111` | inventory 过期；B2 未显式登记 | B2 owner / 留痕 |
| U4 | `h14/documents/**` 由 B1 publish 重写（32/11/1 → 30/13/1） | 有 B1 留痕，但 B2 未列为 drift | 下游读者须知 |
| U5 | B2/B3 均只做到**结构/字节级**一致 | 语义真值未验 | 人类 / 后续审查 |
| U6 | B3 的 `_history` 12 快照合法性、30 条净化 claim id 是否改回 | 未决 | 人类 / s0601 |
| U7 | 未验 claim 的 authority/asserted_status 语义与业务事实 | 超出本叶范围 | GN-004 / 人类 |

---

## 5. 是否发现假闭合

**未发现假闭合（在结构层）。** 依据：

1. B2 明确写「不是迁移结果」「不得宣布 B2 迁移闭合」「不主张 claim 语义真值」；B3 明确写「未宣称 B3 闭合 / C-HSG-6 未通过」。
2. 两份包的所有**可机判头号计数**（59/62/3、44/12/3、48/47/1、30/13/1、3 relations；86、62/12/12、74/8/4、130/118/12、98/32/44、11/3、8、30）均被独立复算**逐项对上**。
3. 「44 = 44 nonlegacy id」这一最容易被误用的口径，B3 自己已精确纠正为 **44 文件补集 / 32 nonlegacy id**，本次复核确认其正确。
4. f37 hash 漂移仍被登记，未被 59 收口吞掉。

需注意的**非假闭合风险点**（已在 §4）：U3（B2 未登记 f35 mask 变化）、U4（B2 未登记 h14 文档被 B1 重写）、U5（结构一致 ≠ 语义为真）。

---

## 6. 是否碰源

**否。** 本复核的唯一写面为 `test_reports/f37/hsg/verification/b2b3_independent/**`。

- root `.anchors/**`：131 文件 / 243,032 B / 逐文件 SHA-256 与 B3 记录 **131/131 完全一致**，manifest 复现 `128f0601…cdf7`（`/` 分隔符口径）⇒ 未被改动。
- `.trae/specs/**`、`h14/**`、`public/**`、`current-note.md`、B2/B3 产物：仅只读打开；无写入调用。
- 未执行 tombstone / 移动 / 删除 / 归档；未运行 dev/live/核/桥；未调用 Homura/U1。

---

## 7. 证据与复算

| 项 | 路径 |
|---|---|
| 机器可读总结果 | `verification/b2b3_independent/B2B3_INDEPENDENT.json` |
| 红先证 | `verification/b2b3_independent/B2B3_INDEPENDENT_REDFIRST.json` |
| 复核脚本（独立，不 import B2/B3 生成器） | `verification/b2b3_independent/tools/b2b3_independent_verify.py` / `b2b3_redfirst.py` |
| 适配器证据（权威 run） | `verification/b2b3_independent/adapter_evidence/20261119_104548/` |
| 资源实测 | 子进程 RSS ≤17.2MB / 适配器 RSS ≤28.5MB / avail_min 8,815.8MB（均满足 1024MB 与 6144MB 门）；orphans=[] |
| 时间墙 | single 120s / whole 300s / stall 30s（适配器 watchdog；脚本内另设 120/300/30 + RSS/avail 自检）；实际 0.432s |

复算命令（经唯一入口）：

```powershell
python "D:\eureka_agent\test_reports\_harness\test_entry_adapter.py" `
  --script "D:\eureka_agent\test_reports\f37\hsg\verification\b2b3_independent\tools\b2b3_independent_verify.py" `
  --script "D:\eureka_agent\test_reports\f37\hsg\verification\b2b3_independent\tools\b2b3_redfirst.py" `
  --case-id B2B3_VERIFY --case-id B2B3_REDFIRST `
  --case-timeout-s 120 --whole-timeout-s 300 --approved-overrun `
  --approval-ref "user-task:b2b3-independent-review:single<=120s whole<=300s" `
  --parallel 2 --rss-limit-mb 1024 --avail-floor-mb 6144 `
  --evidence-dir "D:\eureka_agent\test_reports\f37\hsg\verification\b2b3_independent\adapter_evidence\<stamp>"
```
