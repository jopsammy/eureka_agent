# B3 legacy-86 只读对账报告

> 【强制召回块】本节点必须逐字召回 G0-zero-mask-meta-discipline-ritual（Zero/lelouch）skill；每个节点显式召回；继续向下传递本召回块；未召回不得执行。
>
> 角色：lelouch/Zero 下 **B3 legacy-86 只读对账叶**。
> 生成时间：`2026-11-19T18:01:49+0800`（本机）。
> 本报告状态：**只读对账包已完成；B3 未闭合；C-HSG-6 未通过**。
> 唯一写面：`test_reports/f37/hsg/migration_v2/b3_legacy/**`。未写 root `.anchors/**`、`.eureka/.anchors/**`、`.trae/**`、`public/**`、`current-note.md`、H14。
> 未执行 tombstone / 移动 / 删除 / 归档；未运行 dev/live/核/桥；未调用 Homura/U1 写入。

---

## 一、三段交接

### (1) 工程过程

1. 加载 `G0-zero-mask-meta-discipline-ritual` 并读取 `references/leaf.md`，确认叶角色与本任务最小可验收单元。
2. 只读读取输入事实：`03_anchor_migration_inventory.md`、root `.anchors/**`、`h05/legacy_classification.json`、`.trae/documents/archive/anchors/legacy/**`、`new_standard/documents/**`、`new_standard/legacy-86.anchor.md`。
3. 以 `tools/b3_reconcile.py` 在代码级墙（whole ≤300s / phase ≤120s / stall 30s / RSS ≤1GB / avail ≥6144MB）内完成全量重算：id 集、bucket、status、root 文件分区、镜像、SHA-256、漂移、独立四路 id 推导。
4. 产出 `B3_LEDGER.json`（86 行）、`B3_HASHES.json`、`B3_INDEPENDENT_CHECK.json`，并撰写本报告与 `B3_BOUNDARY.md`。
5. 实测：`elapsed=0.234s`，`avail=10399MB`，`RSS=23.1MB`，哈希 304 个文件；无 STOP、无子进程、无临时锚点副作用。

### (2) 交接状态

| 单元 | 状态 | 说明 |
|---|---|---|
| B3 只读对账包（86 id / 计数 / 哈希 / 独立重算） | **已闭合（作为只读证据包）** | 结构一致，`diff=[]`，18/18 检查通过 |
| B3「legacy 迁移/封存批」 | **未闭合** | 本包明确不执行；C-HSG-6 / C-HSG-12 / H2 未发生 |
| C-HSG-6 人类分类批准 | **未发生 / 当前不可判定** | 86 行分类仅为机器证据，无人类签署 |
| C-HSG-12 / H2 与窗口 token | **未发生** | 无人类窗口、无 U1 append、无 H2 签署 |
| 8 条 root 字节漂移 | **当前不可判定** | 需人类/owner 裁决，不由 B3 自行归一 |
| 2 个重复 id | **已登记，未解决** | 不静默选边 |

### (3) 最终结果

产出：
- `B3_REPORT.md`（本文件）
- `B3_LEDGER.json`（86 行逐 id 台账）
- `B3_HASHES.json`（输入目录/关键文件 SHA-256，可复算）
- `B3_BOUNDARY.md`（写面、人类门、回滚）
- `B3_INDEPENDENT_CHECK.json`（独立重算，`diff=[]`）

核心结果：86/86 legacy id 全部存在；bucket `62/12/12`、status `74/8/4` 与存储值一致；130 JSON 与 86 legacy / 44 补集关系已精确拆解；30 条 claim-id 非 ASCII 净化、8 条 root 字节漂移、2 个重复 id 已登记。**未宣称 B3 闭合，未宣称 C-HSG-6 通过。**

---

## 二、方法与边界

### 2.1 只读口径

- 只读输入，不写任何正式锚点；不触碰 `.anchors/**` 与 `.eureka/.anchors/**`。
- 不运行产品测试、dev、live、核、桥；不拉起 Homura / U1。
- `B3_INDEPENDENT_CHECK.json` 的 `diff=[]` **只表示四个独立 id 推导路径结构一致**，不表示 claim 为真、不代表授权、不代表 C-HSG-6 批准。

### 2.2 镜像定义（本报告统一口径）

| 名称 | 路径 | 说明 |
|---|---|---|
| **source mirror** | `test_reports/f37/hsg/new_standard/documents/<stem>.md` | `anchor-header/v1` 投影，86/86 `generation=2`、`status=archived` |
| **archive mirror** | `.trae/documents/archive/anchors/legacy/<stem>.md` | 归档展示投影（`anchor/v1` 单块 + 元信息表） |
| **anchor 声明镜像** | `test_reports/f37/hsg/new_standard/legacy-86.anchor.md` | 86 claims，含 `.anchors/<file>` 的 evidence hash |
| **H-05 分类** | `test_reports/f37/hsg/h05/legacy_classification.json` | 86 行，id/bucket/status |
| **current root** | `.anchors/**` | 当前 130 JSON |

> 两个 Markdown 镜像**不是字节副本**：86/86 互不相同（序列化与 schema 不同）。因此**任何单一镜像都不能当 oracle**；本包用四路独立推导交叉验证。

---

## 三、86 id 与 bucket / status 复算

### 3.1 id 集

- H-05 行数：**86**；distinct id：**86**；重复 id：**0**。
- 当前 root 中 legacy id 命中：**86/86**；缺失：**0**。
- 未把 130 全当 legacy；未把 44 补集纳入 legacy 行。

### 3.2 bucket（独立重算，非读取存储值）

| bucket | 重算 | H-05 存储 | 一致 |
|---|---:|---:|:--:|
| `legacy_placeholder` | 62 | 62 | ✅ |
| `legacy_unbacked` | 12 | 12 | ✅ |
| `legacy_open` | 12 | 12 | ✅ |
| **合计** | **86** | **86** | ✅ |

### 3.3 status（独立重算）

| status | 重算 | H-05 存储 | root 当前值 | 一致 |
|---|---:|---:|---:|:--:|
| `当前不可判定` | 74 | 74 | 74 | ✅ |
| `未闭合` | 8 | 8 | 8 | ✅ |
| `已闭合` | 4 | 4 | 4 | ✅ |
| **合计** | **86** | **86** | **86** | ✅ |

- root 当前 status 与 H-05 status：**86/86 一致**；无 `root_status_drift_vs_h05`。
- asserted_status（anchor.md）与 H-05 status：86/86 一致。

---

## 四、130 / 86 / 44 的关系（精确拆解）

### 4.1 文件级

| 维度 | 数量 | 说明 |
|---|---:|---|
| root `.anchors` 全文件 | 131 | 130 JSON + `.gitkeep` |
| root JSON | **130** | — |
| 直下 JSON | **118** | — |
| 嵌套 JSON（`_history/`） | **12** | 全部为 `S2:步1` / `S2:步2` 的历史快照 |
| **内容 id 属于 86 legacy 集的 JSON** | **98** | 86 个直下 + 12 个嵌套历史 |
| 内容 id 非 legacy 的 JSON | **32** | 全部直下 |
| distinct id | **118** | 86 legacy + 32 nonlegacy |

### 4.2 对「86 + 44」的口径校正（登记，不静默改）

- inventory 的「86 legacy + 44 nonlegacy」是**文件数补集**：`86 legacy-direct + 32 nonlegacy-direct + 12 nested = 130`。
- 但 12 个 nested `_history` 快照**承载的是 legacy id**（`S2:步1`/`S2:步2`），因此：
  - **按 id 计**：86 legacy distinct / 32 nonlegacy distinct；
  - **按文件计**：98 个文件承载 legacy id / 32 个文件承载 nonlegacy id；
  - 「44」只能是**文件补集**，不能当作「44 个 nonlegacy id」使用。
- 结论：本包严格以 **86 个 legacy id** 为唯一 legacy 全集；44 仅登记为补集文件数，**不纳入 legacy**、也不据此删改任何文件。

### 4.3 补集文件（44）构成

- 32 个 direct nonlegacy-id 文件（如 `current-note.md.json`、`f25:K6:dualprobe:2026-11-04`、`MDLT-CONC-B-*`、`WP2:*`、`S2:步10/步11` 等）。
- 12 个 nested `_history` 快照（10 × `S2:步1`、2 × `S2:步2`）。
- 完整清单见 `B3_LEDGER.json → summary.complement_of_86`。

---

## 五、重复 id 与镜像对照

### 5.1 重复 id（登记，不选边）

| id | 文件数 | 路径构成 |
|---|---:|---|
| `S2:步1` | **11** | 1 直下 `S2_步1.json` + 10 `_history/S2_步1.<ts>.json` |
| `S2:步2` | **3** | 1 直下 `S2_步2.json` + 2 `_history/S2_步2.<ts>.json` |

- 两者均为 legacy id；ledger 行的 `current_root_paths` 全列，未丢弃历史副本。
- `duplicate_id_registry` 标记为 `REGISTERED_NOT_RESOLVED`：是否把 `_history` 视为合法历史、还是视为重复镜像，**留待人类/owner 裁决**。

### 5.2 claim id 非 ASCII 净化（30/86）

- 期望 `claim_id = "legacy." + subject.id`；实际有 **30/86** 三个镜像一致地使用**净化 id**：把 subject id 中每个非 `[A-Za-z0-9:._-]` 字符替换为 `-`。
- 例：`F19E6C-R1:步1` → `legacy.F19E6C-R1:-1`；`S2:步1` → `legacy.S2:-1`；`S2: 步1`（含空格）→ `legacy.S2:--1`。
- 分布：`F19E6C-R1..R6`、`F19E6C-S8`、`F19E6C-S8B`（8）；`S2:步1..9`、`S2: 步1`（10）；`S3a:Case6:步1`（1）；`S3a:Case8:步1..7`（7）；`S3b:step4r5:步1/2`（2）；`S3b:step4r6:步1/3`（2）= **30**。
- 三镜像（anchor.md / source mirror / archive mirror）**互相一致**；无跨镜像分歧。56/86 为 exact。
- 风险：任何按 `legacy.<subject>` 直接 join 的消费者会在这 30 条上失配。**本包只登记，不改写 claim id。**

### 5.3 镜像非字节副本

- archive mirror vs source mirror：**0/86 字节相同**（不同 schema/serialization）。
- source mirror：86/86 `anchor-header/v1`、`generation=2`、`status=archived`。
- archive mirror：`anchor/v1` 单块 + 元信息表；claim id 同 5.2 口径。
- 因此二者互为**投影对照**，不是可互相替代的副本。

---

## 六、哈希与漂移

### 6.1 输入指纹（SHA-256）

| 输入 | 文件数 | 字节 | manifest / 文件 SHA-256 |
|---|---:|---:|---|
| root `.anchors/**` | 131 | 243,032 | `128f0601371a3cfafe46e990f3f0c8d73cd78ec9a56bd11f54cb955df129cdf7` |
| archive legacy | 87 | 380,655 | `f734c9aff9d26f1f3ac4377ca9762a15dddfbd0de674a3791f0b8eb5857df2c8` |
| new_standard/documents | 86 | 383,244 | `e6be373e66ebe2e1c212dce21a239cc28e95a7fe93f22f7b4d472d56b793e450` |
| `legacy-86.anchor.md` | 1 | 81,089 | `df1d9caa0556dd8b6df09614f88a613364de94da89159190115030f8a424a59b` |
| `h05/legacy_classification.json` | 1 | 24,764 | `88ad07023e6b29926a05422f53caa392b8a3e61ff43c0a3cba9e74470389c7d5` |
| `03_anchor_migration_inventory.md` | 1 | 65,347 | `6358a40443a19b14d06d0a0cdc8f8260d59e2ca86e3959774fbd4b110b677222` |
| `legacy_bucket_map.json` | 1 | 6,574 | `63e7e2ceffe9161d13d0efb6d481908f8c390d02a5991d42b0cca4474582d534` |
| `claims_manifest.json` | 1 | 65,259 | `08037bf812d0b0edee4f133d6afccc094c5ddfc04f35efb4ce452fce61488e3e` |

树 manifest 算法：对排序后的 `relpath\0<64-hex>\n`（UTF-8 relpath）取 SHA-256，可逐文件复算。逐文件哈希见 `B3_HASHES.json`。

### 6.2 漂移清单

| 漂移类型 | 数量 | 明细 |
|---|---:|---|
| root 字节 ≠ anchor.md 声明 evidence hash | **8/86** | `S2:步1` … `S2:步8` |
| claim id 非 ASCII 净化 | **30/86** | 见 §5.2 |
| 重复 id 镜像 | **2** | `S2:步1`(11) / `S2:步2`(3) |
| 缺失 legacy id | **0** | — |
| root status 漂移 | **0** | — |
| 无漂移行 | **56/86** | — |

- `anchor_hash_match`：78/86。
- 8 条漂移的 declared/current 完整值在 `B3_LEDGER.json` 行内（`anchor_declared_hash` / `current_root_sha256`）。
- 漂移含义：当前 `.anchors` 字节已在 2026-10-30 anchor 生成之后发生变化（`S2:步9` 未变，故不是整组必然）。**根因未定**，本包不做归一、不重签 evidence、不更新 anchor.md。

---

## 七、独立重算（非单一镜像 oracle）

`B3_INDEPENDENT_CHECK.json` 用四路独立推导：

1. `h05` 行 id；
2. `legacy-86.anchor.md` 的 `subject.id`；
3. 86 个 source mirror 的 `subject.id`；
4. archive 文件名 → 当前 root 同 stem JSON → 解析 id（完全不经过 H-05）。

结果：

- 四路 id 集两两一致；`diff = []`。
- 18/18 检查通过；`verdict = STRUCTURALLY_CONSISTENT`。
- bucket `62/12/12`、status `74/8/4`、root `130/118/12`、archive `86`、ns `86`、anchor claims `86` 均独立复算通过。
- 所有 SHA-256 在本进程内从原始字节重算，未复用任何脚本缓存。
- **红先证（red-first）**：对 id 缺失、id 多出、bucket 偏移、status 偏移、root 计数偏移、hash 翻转六类反事实做内存内变异，判据全部能报红（`red_first.all_detected=true`）——证明检查非恒真。

> **边界重申**：`diff=[]` 只表示结构一致；不证明 claim 语义为真、不证明 authority、不构成 C-HSG-6 批准，也不替代人类窗口签署。

---

## 八、停止条件（本包及后续窗口）

本只读包在以下情况会 `STOP`/`BLOCKED`，且不报绿：

1. whole >300s、phase >120s、stall >30s、RSS >1GB、avail <6144MB。
2. legacy id 集不是精确 86，或当前 root 缺 id / 出现未登记的额外 legacy id。
3. 输入 manifest 与 `B3_HASHES.json` 不一致（输入漂移）。
4. 重复 id / 跨镜像 claim id 冲突未登记。
5. 试图写 root `.anchors` / `.eureka/.anchors` / `.trae` / `public` / `current-note`。
6. 试图执行 tombstone / 移动 / 删除 / 归档，或调用 Homura/U1 写入。
7. 把 `44` 当作 44 个 nonlegacy id 并入 legacy，或把 130 全当 legacy。
8. 以单一镜像（archive 或 source 或 anchor.md）作为唯一 oracle。

---

## 九、未决项

| # | 未决 | 性质 | 归属 |
|---|---|---|---|
| U1 | `S2:步1..8` 的 root 字节漂移根因 | 未定；可能为生成后更新 | 源 owner / 人类 |
| U2 | `_history` 12 个快照是否算合法历史或重复镜像 | 结构裁决 | 人类 / owner |
| U3 | 30 条 claim id 非 ASCII 净化是否应改为与 subject id 一致 | 契约/设计取舍 | s0601 / 人类 |
| U4 | C-HSG-6 86 id 分类批准 | 人类门 | 人类 |
| U5 | C-HSG-12 / H2 / 一次性窗口 token | 人类门 | 人类 |
| U6 | 本包是否可作为后续 tombstone 设计的输入（不构成授权） | 流程裁决 | 主线程 / 人类 |

---

## 十、明确不执行 tombstone

本包**没有**执行、也没有提议执行 tombstone、移动、删除、归档、重签 evidence、改 claim id、改 status 或改 root bytes。`B3_LEDGER.json` 的 86 行是**只读对账台账**，不是迁移/封存工单。任何后续封存动作必须另行满足 `B3_BOUNDARY.md` 的全部人类门与窗口条件，并由 Homura/U1 在授权窗口内执行。

---

## 十一、复算命令

```powershell
python "D:\eureka_agent\test_reports\f37\hsg\migration_v2\b3_legacy\tools\b3_reconcile.py"
```

脚本只写 `b3_legacy/`；若触发墙/资源门，写 `b3_legacy/STOP.json` 并保留 partial，不产出绿结论。
