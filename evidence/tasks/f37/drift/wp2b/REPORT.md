# f37 漂移修复 · WP2b（活跃过滤 / RETIRED_CARRIERS）执行报告

> 角色：WP2b 叶（活跃过滤）。`[V]-1` 已批；本批只做本 WP。
> 证据目录：`test_reports/f37/drift/wp2b/`（唯一证据落点）。
> 正式测试唯一入口：`test_reports/_harness/test_entry_adapter.py`（F40，§4.13）。

---

## 1. 交付物（写面内 3 个代码文件 + 证据）

| 文件 | 状态 | 大小 | sha256 |
|---|---|---:|---|
| `modules/模块13_Homura-s-gun锚点契约/core/retired_carriers.py` | 新增 | 7490 | `e576d62222022fd7d781b5d5f5110e1bd190bce942763647ab409ed4f1984226` |
| `modules/模块13_Homura-s-gun锚点契约/core/state_vector.py` | 最小改动 | 16271 | `91c430c390c00ed4ad2ffdb65748d2278e3a6f04a7402a8e2eea6820ccbe2b52`（改前 `1ae5a4ac…2dda396`） |
| `modules/模块13_Homura-s-gun锚点契约/core/fold.py` | 最小改动 | 29077 | `b1f97f1816afab41dc2a51e1a50a8a060de5d20933e2bc40909e3ea0b751a041`（改前 `5b1b2767…6c2fa0`） |

`core_diff.txt` 是改动全文（unified diff）：`state_vector.py` +13/−2、`fold.py` +11/−0，全部是「说明文字 + 一处 import + 一处过滤条件」，未改任何既有 fold/root/join/API 语义与签名。

### 1.1 `retired_carriers.py`（逐路径显式清单，非通配）

唯一一项（`RETIRED_CARRIERS`，`Final` 冻结元组）：

| 字段 | 值 |
|---|---|
| `path` | `.eureka/.anchors/specs/F701_eureka-prokaryon@v2/F701_ANCHOR.md` |
| `successor_path` | `.eureka/.anchors/specs/F701_eureka-prokaryon@v3/F701_ANCHOR.md` |
| `successor_generation` | `2` |
| `original_sha256` | `1657001b6f59729c63a9e2858dd4b912031aec555b5cd629a232328efd446af2`（本次实算） |
| `original_body_hash` | `sha256:9dbc2a0b3d9046d0c398e27da76360552632e23e0ab170079a36e11d15eecca5`（文档内声明值） |
| `identities` | `(F701.eureka-prokaryon.status.snapshot, 1)`、`(F701.eureka-prokaryon.anchor-block.v2, 1)` |
| `reason` / `as_of` | v2 被 @v3 取代、字节冻结不可就地改 status；`2026-11-11` |

**为什么除 path 还列 `identities`**：`core/api.py::AnchorLeaf` 是 GL-0 冻结契约、**无 path 字段**，WP2b 明令不得改 API 形状。故同一清单项附「该文档 claim 的精确 `(anchor_id, generation)`」作为**叶侧投影**（同源转录，逐条枚举、无通配）。匹配顺序：叶携带载体路径（`claim.carrier_path|document_path|source_path|path`，即校验器所见口径）→ 否则按上面精确 identity。两条分支都只查这**同一个清单项**，不存在第二份「退役」真相。

### 1.2 判定语义（只加一条排除，不改既有语义）

- `state_vector.active_leaves()`：在既有 `is_excluded` / `is_quarantined` / `INACTIVE_STATUSES` 之后追加 `and not is_retired_leaf(leaf)`。
- `fold.select_leaves()`：在 `is_excluded` 之后追加 `if is_retired_leaf(leaf): inactive += 1; continue`。
  - `Selection` 结构**未改**（`fold_epoch.py:218` 以关键字重建它，改结构会静默丢计数）；退役载体按定义就是非活跃，计入 `inactive`；清单命中本身仍可经 `retired_carriers.match_leaf()` 观测。
- `status ∈ {superseded, retracted, archived}` 非活跃：沿用既有 `INACTIVE_STATUSES`，**未改**。
- `api.py` / `snapshot.py` / `merkle.py` / `views` / `signal_api` 均未改；`signal_api/pull.py`、`views/common.py` 因消费同一 `select_leaves` / `uniqueness_violations` 自动生效。

---

## 2. 正式测试（经 F40 唯一入口，最近一轮全绿）

命令与证据：`adapter_final/summary.json`、`adapter_final/adapter.log`、每 case 独立目录（`result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json`）。

```text
2026-11-11T12:02:56+00:00 approval_ok=True reason=
[wp2b-probe]            natural exit rc=0 status=PASS
[wp2b-red-first]        natural exit rc=0 status=PASS
[wp2b-single-point]     natural exit rc=0 status=PASS
[wp2b-h07a-regression]  natural exit rc=0 status=PASS
[wp2b-h08-regression]   natural exit rc=0 status=PASS
exit_code=0 counts={'PASS': 5, 'FAIL': 0, 'BLOCKED': 0, 'UNDECIDABLE': 0, 'STALL': 0, 'TIMEOUT': 0} total_wall=9.9s
```

| case | 内容 | 结果 |
|---|---|---|
| `wp2b-probe` | 活跃过滤正向 oracle（26 项断言） | PASS（26/26，`active_filter.json`） |
| `wp2b-red-first` | 两条必红先证（两跑制） | PASS（2/2，`red_first_result.json`） |
| `wp2b-single-point` | `RETIRED_CARRIERS` 单点（静态 grep + 运行期模块扫描） | PASS（`single_point.json` / `single_point_grep.txt`） |
| `wp2b-h07a-regression` | 既有 state_vector / 快照 / Merkle 全量回归（106 checks） | PASS，0 failures |
| `wp2b-h08-regression` | 既有 fold / fold_epoch 全量回归（131 checks，含 fold==replay ≥50 组） | PASS，0 failures |

> 注：`adapter/`（首轮）是**审批门拦截**记录：`whole_timeout_s=300s>120s` 且未带 `--approved-overrun` → 5 case `BLOCKED(approval_required)`、**未 spawn**、无产品信号。随后以 `--whole-timeout-s 120`（实测总墙 9.9s）复跑得 `adapter_final/` 全绿。该 BLOCKED 不构成产品红/绿。

### 2.1 正向 oracle（`wp2b-probe`，26/26）

原始 stdout：

```text
{"checks": 26, "failed": 0, "retired_hits": 2, "active_with_filter": 3, "active_without_filter": 5, "violations_with_filter": 0, "violations_without_filter": 2}
```

关键断言（`active_filter.json`）：

- **`@v2` 被排除 / `@v3` 进入活跃**：`@v2` 两叶 `not in active_leaves`，`@v3` 两叶 `in active_leaves`。
- **`uniqueness_violations == 0`**（有过滤）；**同一输入的基线 oracle（改前语义）= 5 活跃 / 2 组冲突**——这正是过滤移除的冲突。
- **`fold.select_leaves`**：`active=3, inactive=2, excluded=0, duplicates=0`，且与 `active_leaves` 集合逐项相等。
- **清单外旧载体不被误排除**：① 同 `anchor_id` 但 `generation=3` → 不退役；② 同 identity（id+gen）但 `carrier_path` 指向 `@v3` → 不退役（路径优先，不做 identity 通配）；③ 无关普通叶 → 不退役。
- **既有 219/legacy 基线不破**：构造 86 identity × 3 副本 = **258** 归档叶（I-MIG-7 已知三重重复）：改前/改后均 **258 inactive / 0 active / 0 violation**，`from_leaves` 状态向量**逐字段相等**。
- **载体文件只读**：`F701@v2` 前后 sha256 相等（`1657001b…46af2`）。

### 2.2 器械自检（观测动作确实发生）

- **清单文件实际读入**：`retired_carriers.__file__` 解析到 `modules/模块13_Homura-s-gun锚点契约/core/retired_carriers.py`（真模块，非副本）；`len(entries())==1`。
- **清单值非伪造**：`entry.original_sha256` == 本次对真实 `F701_ANCHOR.md` 重算的 sha256；`entry.identities` == 从该文档实解析出的 2 条 claim 的 `(id, generation)`。
- **`@v2`/`@v3` 实际参与计算（打印计数）**：`combined_leaves=5`、`retired_hits=2`（`@v2` 命中清单）、`active_with_filter=3`（= 2×@v3 + 1 control）、`active_without_filter=5`、`violations 0 vs 2`。
- **文档事实**：`F701@v2` = 180 行 / 9708 字节 / 2 claims / 全部 `status=declared` / `provenance=declared` / `authority.kind=none` / `generation=1` / `schema=anchor/v1` / `scope=s5`。
- 回归器械自检：`h07a/selfcheck.json` `ok=true`（registry 14 scopes、Merkle root/proof、snapshot 文件与水位、fold 组均被实际观测）；`h08/selfcheck.json` `ok=true`（fold/fold_epoch 模块路径、registry cluster_key、card 行、root、增量重算、fixtures 均被实际观测）。

### 2.3 红先证（两跑制，2/2）

原始 stdout：`{"pairs_total": 2, "pairs_failed": []}`

| # | 反事实动作（仅进程内重绑**单点定义**，不写文件） | RED（故意断言错期望 → 必须 AssertionError） | RED 观测 | GREEN（真清单） |
|---|---|---|---|---|
| R1 | 删掉 `@v2` 清单项（`RETIRED_CARRIERS=()`） | 断言「@v2 仍被排除」→ 失败 | `active=4`（2×@v2 + 2×@v3）、`violations=2`、`v2_excluded=false` | `entries()==1`、@v2 全排除、`violations==0` |
| R2 | 把 `@v3` 也加进清单 | 断言「@v3 仍活跃」→ 失败 | `active=0`、`v3_active=false` | @v3 全活跃、`violations==0` |

`finally` 恢复冻结元组，并断言恢复成功（`red_first_result.json` → `summary.ok=true`）。

---

## 3. 单点 grep 证据（`single_point_grep.txt` / `single_point.json`）

生产面（模块13 全树 + 模块0）静态扫描 + 运行期 `sys.modules` 扫描：

```text
== RETIRED_CARRIERS definition ==
modules/模块13_Homura-s-gun锚点契约/core/retired_carriers.py:92: RETIRED_CARRIERS: Final = (

== retired_carriers imports ==
modules/模块13_Homura-s-gun锚点契约/core/fold.py:48: from .retired_carriers import is_retired_leaf
modules/模块13_Homura-s-gun锚点契约/core/fold.py:63: from retired_carriers import is_retired_leaf  # type: ignore
modules/模块13_Homura-s-gun锚点契约/core/state_vector.py:46: from .retired_carriers import is_retired_leaf
modules/模块13_Homura-s-gun锚点契约/core/state_vector.py:49: from retired_carriers import is_retired_leaf  # type: ignore

== runtime modules defining the table ==
core.retired_carriers

ok=True consumers_import_function_only=True entries=1
```

- **定义唯一**：`RETIRED_CARRIERS =` 只出现在 `retired_carriers.py`。
- **读取唯一**：**运行期**只有 `core.retired_carriers` 模块命名空间持有该表；两个消费者只导入**函数** `is_retired_leaf`（`hasattr(sv|fold, "RETIRED_CARRIERS") == False`）。
- 另两处同名 token 只是**说明文字**（非读取）：`ah_codes.py:118`（WP1 冻结的 `AH-RETIRED-MANIFEST` 摘要串）、`state_vector.py`/`fold.py` docstring。`ah_codes.py` 不在本叶写面，未改。

---

## 4. 回退指针（逐文件 sha256）

模块目录未被 git 跟踪，改前基线取自未改动快照 `test_reports/f37/hsg/h11/tmp/reuse/modules/模块13_Homura-s-gun锚点契约/core/`（其 `state_vector.py` 15568B@2026-10-30 14:06:48、`fold.py` 28493B@2026-10-30 16:33:13，与本叶开工前观察到的原文件**大小/时间完全一致**）。

| 文件 | 改前 sha256 | 改后 sha256 |
|---|---|---|
| `state_vector.py` | `1ae5a4ac7b321fe007242a30e1de6a6cd07efb02248d0c8117574d8712dda396` | `91c430c390c00ed4ad2ffdb65748d2278e3a6f04a7402a8e2eea6820ccbe2b52` |
| `fold.py` | `5b1b27679fa4aa46ca3871834246165a739923eecac95c8f4a8c06c3f86c2fa0` | `b1f97f1816afab41dc2a51e1a50a8a060de5d20933e2bc40909e3ea0b751a041` |

回退 = 从上述快照按 sha256 校验后还原两文件；`retired_carriers.py` 直接删除。**不影响 `.anchors`**（v2 字节零改动，已实测）。

---

## 5. 未闭合项（如实登记）

1. **rules-6 变更档未写**：`.trae/**` 不在本叶写面。须由父层并入 `.trae/documents/20261110_模块13_f37机械头部漂移修复.md`。
2. **`retired_carriers.py` owner 口径与 spec §5.1 有重叠**：spec 写「单 owner = 叶 P1/WP1；WP2b 只读」，但本叶开工时该文件不存在（WP1 证据目录无任何 `retired_carriers` 物化）。本叶按本任务书列为交付物创建；**请父层与 WP1 对齐 owner 归属**（内容与单点纪律已满足）。
3. **后继 `@v3` 未落地**：`successor_path` 是前向指针，`F701_eureka-prokaryon@v3/` 目录当前不存在（实测 `successor_dir_exists=false`）。WP4/M3 建 v3 时必须保持「路径 + `generation=2` + `supersedes`→v2」一致；若改名，需单点更新清单。
4. **校验器（WP2）尚未消费清单**：`AH-RETIRED-MANIFEST` 语义在 `ah_codes.py` 已冻结，但 `validators/anchor_validate.py` 尚未接线。本叶已提供 `by_path()` / `match_leaf()` 供 WP2 直接调用；接线属 WP2 写面。
5. **UI `ui/live_snapshot.py` 未改（判断为无需改）**：它只扫 `.anchors/*.json` 归档载体并在存在 active `anchor/v1` 时拒绝投影；`F701@v2` 是 `.eureka/.anchors/specs/**.md`，不在此集合。若将来 UI 直接加载 `.eureka/.anchors/specs/**` 叶，应改走 `state_vector.active_leaves`（已含过滤）。
6. **h09（signal_api）回归未跑**：不在本 WP 验收面；其 `select_leaves` 语义变化仅限清单命中，已由 h08 覆盖（h09 若要跑需经适配器另批）。
7. **红先证用「进程内重绑单点定义」模拟删/加清单项**：不触碰文件，`finally` 恢复并断言；如验收方要求「真改文件」的变体，可另批。

---

## 6. 实际写过的路径（全量）

代码（3）：

- `modules/模块13_Homura-s-gun锚点契约/core/retired_carriers.py`（新）
- `modules/模块13_Homura-s-gun锚点契约/core/state_vector.py`
- `modules/模块13_Homura-s-gun锚点契约/core/fold.py`

证据（`test_reports/f37/drift/wp2b/**`）：

- `manifest_facts.py`、`wp2b_probe.py`、`wp2b_red_first.py`、`single_point_check.py`、`core_diff.py`
- `active_filter.json`、`red_first_result.json`、`single_point.json`、`single_point_grep.txt`、`core_diff.txt`
- `adapter/**`（首轮审批门 BLOCKED 记录）、`adapter_final/**`（正式全绿）
- `h07a/**`、`h08/**`（既有回归套件的**副本**及其证据：因原套件会写自身目录、超出本叶写面，故复制到本叶证据域运行；`h08` 副本仅把 `REPO=H08.parents[3]` 改为 `parents[4]`，其余逐字未改）
- `REPORT.md`（本文件）、`commands.md`

**未写**：`public/**`、`.eureka/**`、`.anchors/**`、cherry、`.trae/**`、`modules/模块0|模块2|模块3/**`、`extractors/**`、`validators/**`、`templates/**`、`ui/**`、`signal_api/**`、`views/**`。运行期未跑 dev/live，未起核/桥/浏览器。
