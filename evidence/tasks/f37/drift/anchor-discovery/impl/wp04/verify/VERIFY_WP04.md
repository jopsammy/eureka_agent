# WP-04（D2 边界）· Leaf-2 独立核验报告

- 角色：**GL-B/WP-04 独立核验叶（Leaf-2）**；不采信 Leaf-1 自述；不越级宣称 WP-04/整体闭合。
- 日期：2026-11-14
- 被核对象：`modules/模块0_核适配层/u0_anchor_d2.py`（944 行，Leaf-1 新建）+ `impl/wp04/{probe_wp04_d2.py,build_wp04_fixtures.py}`
- 依据：`landing/GL_B/WP04/GL_B_WP04_GROUP_CONTRACT.md` §2/§3/§4/§5 + 四锚（`spec §13.1/13.2/13.5`、`tasks §2 WP-04`、`topology §10.2`、`checklist C-AD-1/5`）
- 方法：`popper-sword-coding`（六步骨架；证据勘察→独立复跑→反事实/消融→器械自检→归因二次验证）+ `G0-zero-mask-meta-discipline-ritual`（叶角色）
- 纪律：只写 `impl/wp04/verify/**`；产品代码 / 探针 / fixture / `public/**` / `.anchors/**` / `.eureka/**` / CUI / 桥 / cherry / `.trae/**` / 根 `AGENTS.md` / `current-note.md` / Leaf-1 `artifacts/**` `evidence/**` 一律只读。

---

## 0. 总判定

**WP-04（D2 边界）在通道 A 范围内、按组契约 §2/§3/§4 的可核要件：PASS。**

- 3 案 F40 独立复跑全绿，九件套齐全，`orphans=[]`（首轮 `run_id=20261113T164319Z_20900`；**补强后复核 `run_id=20261113T165802Z_10964`**，见 §11）。
- B1–B9 独立反事实/消融**全部 non-tautological**（RED 必 `AssertionError` + GREEN 通过）；其中 B8=V2、B9=V1 为补强后新增。
- **未发现产品红**（未发现需要报 `FAIL(reason)` 的缺陷）。
- **补强后复核结论：R-WP04-V1 / V2 已闭合**（§11），产品模块 `u0_anchor_d2.py` 未改（mtime `2026-11-14 00:34:38`，SHA256 `A8F3ADD3…C97FF`）。
- 通道 B（MDLT）= `BLOCKED(no_dev_live_boundary)`（组契约 §7 登记，非本叶范围）；C-AD-5 的 `pending→preflight 拒绝`、C-AD-13 整体归 WP-08（残差）。

---

## 1. 独立复跑（A，不复用 Leaf-1 证据）

经 **F40 唯一入口** `test_reports/_harness/test_entry_adapter.py` 跑 3 案，证据落**我自己的**目录。

- **run_id = `20261113T164319Z_20900`**，`exit_code=0`，`wall_actual_total=1.646s`，`approval_ok=True`（`--approved-overrun` + `--approval-ref "GL_B_WP04_GROUP_CONTRACT_s5_whole300"`）。
- 证据根：`impl/wp04/verify/evidence/20261113T164300Z/`

| 案 | case id | status | wall_actual | exit | 九件套 | orphans |
|---|---|---|---|---|---|---|
| recall | `01_probe_wp04_d2.py` | **PASS** | 0.545s | 0 | 9/9 | `[]` |
| oversize | `02_probe_wp04_d2.py` | **PASS** | 0.533s | 0 | 9/9 | `[]` |
| contracts | `03_probe_wp04_d2.py` | **PASS** | 0.536s | 0 | 9/9 | `[]` |

九件套（每案）：`result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json`；聚合 `summary.json` + `adapter.log`。
资源（适配器实测）：`avail_mb≈10773`、`adapter_rss_max≈27.5MB`、`child_rss_max≈10.9MB`、`wall_violation=false`。

> **写面偏差（正向）**：任务给定命令未带 `--artifacts-dir`，而探针默认把制品写进 **Leaf-1 的 `impl/wp04/artifacts/`**（属禁写面）。为遵守硬写面，我在复跑命令追加 `--script-arg --artifacts-dir --script-arg <verify/artifacts/<ts>>`，制品落 `verify/artifacts/20261113T164300Z/`。**不改判据、不影响结果**（3 案仍 PASS）。

---

## 2. 判据真实性：独立反事实 / 消融（B）

独立脚本 `verify/independent_checks.py`（**不调用** Leaf-1 的 `expected_after` 计算路径，自写 `_independent_recompute_expected`），经 F40 运行：**run_id=`20261113T164810Z_21028`，status=PASS，instrumented=True**；证据 `verify/evidence/20261113T164733Z_independent_final/`；结果 `verify/independent_result.json`。

| ID | 判据 | 独立 GREEN | 独立 RED（反事实，原文） | non-taut |
|---|---|---|---|---|
| B1 | recall 非恒真（独立期望集 + 丢 1 个 add Δ） | `recall=1.0 (42/42)`；独立分母=42；与持久 manifest `expected_after` 一致；baseline 含待删锚点 | `AssertionError: recall=0.976 (dropped one add)`（丢 `AD-NEW-00`，missing=1） | ✅ |
| B2 | delete 非恒真 | 删除锚点 `AD-037` 在 after `anchor_map` 中**不存在**（baseline 存在） | `AssertionError: deleted anchor still present` | ✅ |
| B3 | 热路径零重读非恒真 | 2 个 add 路径 `misc/added_00.md` / `scopes/b/added_01.txt` **磁盘确实不存在**（`os.path.exists=False`）；`disk_reads=0` | `AssertionError: disk_reads must be >0` | ✅ |
| B4 | >4KB 非恒真 | `late_5kb.md` 原始字节中 `` ```anchor-header `` 偏移 = **5002**（rebuild 亦 5002）> 4096；`status=oversize_blind`、`source_state=DEGRADED`；4 文档 status 表与期望逐项一致；`blind_count=2`、候选行=1 | `AssertionError: must be no_header` | ✅ |
| B5 | schema 校验非恒真 | 真实候选行过真实 `anchor_record.schema.json`：clean errors `[]`；篡改 `source_state="FRESHISH"` → 报错 | `AssertionError: tampered row accepted`；实际错误 `source_state: 'FRESHISH' is not one of [...]` | ✅ |
| B6 | closure_relevant 只能 null + 幂等键不含 path | pending 1 条，`closure_relevant=None`、`state=pending`；rename 前后**同键**、键不含 `misc/old_v.md`/`misc/new_v.md`；rename 未产第二条 | `AssertionError: path found in key` | ✅ |
| B7 | `disk_reads` 计数器**承重**（消融） | 带 bytes：`disk_reads=0`；无 bytes：`disk_reads=1` + `reread=True` + `source_state=DEGRADED`，同一 anchor | `AssertionError: fallback must read disk once` | ✅ |
| B8 | modify 事件**承重**（补 Leaf-1 弱判据） | 8 个 modify：`body_hash` 前后**均改变**、`generation` 均=2 | `AssertionError: modify did not change body_hash` | ✅ |

> **自我纠错留痕（诚实登记）**：B4 初版我只抽 1 个 oversize 文档却断言 `blind_count==2`，被**自己的器械自检**判 `UNDECIDABLE`（`blind_ok=false`）。这是**我方 oracle 缺陷（D-T1）**，非产品红；改为抽全 4 文档后 `blind_count=2` 复跑 PASS。中间证据保留在 `verify/evidence/*_independent*`。

---

## 3. 代码事实核对（C，file:line）

`modules/模块0_核适配层/u0_anchor_d2.py`（逐行读）：

| 核对项 | 结论 | file:line |
|---|---|---|
| op 白名单 | `OPS=("add","modify","delete","rename")`；非白名单 → `D2-E-OP` | `:72`；判定 `:725-727` |
| **无 else upsert** | rename 分支 `:767-798` 返回；add/modify `:800-828` 返回；无兜底 upsert | `:767-828` |
| rename 缺 `from` → 拒 | `D2-E-RENAME` | `:729-730` |
| 非 rename 带 `from` → 拒 | `D2-E-RENAME` | `:731-732` |
| 缺 path → 拒 | `D2-E-PATH` | `:733-735` |
| add/modify **bytes 优先** | `_as_event_bytes`（`_bytes`/event_bytes）；`reread = data is None` | `:636-642, 765-766` |
| bytes 路径 `disk_reads` 不增 | `extract_from_bytes` 不调 `extract_from_path`、不增计数 | `:350-371`（`extract_from_bytes`）；计数仅在 `:383`（`extract_from_path`） |
| 无 bytes 才 fallback + DEGRADED | `extract_from_path(..., source_state="DEGRADED")` | `:801-806` |
| delete before_hash / resolver / `D2-E-BEFORE` | 事件值→resolver→否则拒；写 tombstone | `:737-751` |
| delete **不读盘** | 删除分支无 `extract_from_path`；返回 `disk_read=False` | `:752-762` |
| no_header vs oversize_blind | `size <= PROBE_BYTES → no_header`，`size>PROBE_BYTES → oversize_blind` | `:249-265`（关键 `:250`） |
| oversize_blind → DEGRADED | `state="DEGRADED"` | `:251` |
| `candidate_rows()` 用真实 schema | `validate_against("anchor_record", candidate)`；schema 读 `public/schema/anchor/anchor_record.schema.json` | `:857`；`load_schema` `:424-429` |
| 不构造信封 | candidate 仅 10 字段（无 `version/generated_at/watermark/coverage`） | `:845-856` |
| Pending `closure_relevant` 只能 None | `"closure_relevant": None` | `:575` |
| 幂等键不含 path | 公式 material 无 `path` | `:507-527` |
| JSONL append-only | `open(self.path,"a",...)` + `handle.write(line+"\n")` | `:596-604` |
| 抽取层复用模块13 | `load_capture` 导入 `extractors.header_declared`；`capture.parse_declared_text(text,path)` | `:159-176, 285` |
| **无第二套解析器** | 全文唯一 `json.loads` 仅用于读 schema（`:427`）；header 解析全部委派模块13；`HEADER_MARK` 仅做 4KB 探针字节标记 | `:51, 179-182, 285, 427` |
| `.anchors` 写路径 | 仅 2 处 docstring 提及；**无**任何 `.anchors` 写入 token | `:22, :584`（均文档字符串） |
| 实际写操作 | `open(path,"rb")`（只读回退 `:385`）、`open(self.path,"a")`（pending append `:600`）、`mkdir`（pending 目录 `:589`） | — |

> 静态 `.anchors` 扫描由我独立执行（非仅采信 `anchors_write_scan.txt`）：`.anchors` 命中仅 `:22/:584` 两处 docstring，且同无写 token → **0 写路径**。

---

## 4. 器械自检复核（D）

独立脚本断言（`independent_result.json.selfcheck`，全 `_ok=true` → instrumented=True）：

| 观测项 | 实测 | 期望 | 结论 |
|---|---|---|---|
| 语料文件数 | 60 | 60 | ✅ |
| anchor 文档数 | 42 | 42 | ✅ |
| `processed` / Δ | 12 | 12 | ✅ |
| `anchor_map` 规模 | 42 | 42 | ✅ |
| 事件 bytes 最小长度 | 353 B | >0 | ✅ |
| `probe_hits` | 52 | 42+8+2=52 | ✅ |
| `extracted` | 52 | 52 | ✅ |
| 盲区数（4 oversize 文档全抽） | 2 | 2 | ✅ |
| F701 文档数 | 5 | 5 | ✅ |

观测动作确实发生（语料真实写入临时目录、候选行非空、RED 反事实可触发），非恒真观测。

---

## 5. 归因二次验证（E）

对 Leaf-1 每条 RED，换视角自问「是否来自目标缺陷 / 是否测试自身写坏 / 期望集错 / 器械假红」：

| Leaf-1 RED | 我的独立复现 | 归因判定 |
|---|---|---|
| R1 recall dropped Δ | B1：丢 `AD-NEW-00` → 0.976（41/42），分母独立=42 | **成立**：来自 oracle 对 Δ 缺失的区分力，非测试写坏；非产品缺陷（这是自证非恒真的对照） |
| R2 deleted 必消失 | B2：`AD-037` baseline 在、after 无 | **成立**：baseline 已证待删锚点曾存在，排除「本就空」 |
| R3 热路径零重读 | B3 + **B7 消融**：带 bytes=0、无 bytes=1 | **成立且增强**：B7 证明计数器承重，排除「计数器恒 0」 |
| O1 >4KB 不得当 no_header | B4：偏移 5002>4096 → oversize_blind | **成立**：raw 字节偏移实证，非推测 |
| O2 盲区不得当确认空 | 契约代码 `is_confirmed_empty`（`:875-881`）+ probe 断言；独立 oversize 复跑 blind=2 | **成立** |
| C1 schema 校验非恒真 | B5：真实 schema 拒 `FRESHISH`，clean 行通过 | **成立**：用真实契约文件、非镜像 |
| C2 closure_relevant 只能 null | B6：pending 全 None | **成立** |
| C3 幂等键不含 path | B6：rename 前后同键且不含路径 | **成立** |

**补充发现（非产品红，属度量/证据边界）**：
1. Leaf-1 的 `modified_recall==1.0` **不具区分力**（modify 不改 id/path，缺失 modify 也仍会 1.0）。我以 **B8** 补证 modify 确实生效（8 个 `body_hash` 改变 + generation=2）。这是**度量局限**，不是产品缺陷。
2. `D2-E-ANCHOR-MISMATCH`（`:315-320, :777-784`）**仅代码事实可核**；探针无动态反例（recall 的 modify 带匹配 anchor_id、rename 断言 id 不变）。属**动态证据缺口**，已列残差。

---

## 6. 四值结论（F，逐项）

### 6.1 WP-04 三条验收

| 验收 | 结论 | 依据 |
|---|---|---|
| 变更→注入 **recall=1.0** | **PASS** | A：processed=12/12、recall 42/42；B1 独立分母+丢 Δ 反证 0.976；B8 modify 承重 |
| **delete 后消失** | **PASS** | B2：`AD-037` baseline 在、after 无；候选行亦无 |
| **>4KB 显式策略** | **PASS** | B4：late 偏移 5002>4096 → `oversize_blind`+`DEGRADED`+盲区；4 文档 status 表全对；`is_confirmed_empty(blind>0)=False` |

### 6.2 组契约 §2 / §3 / §4 逐项

| 契约项 | 结论 | 依据 |
|---|---|---|
| §2 op 白名单 / 非法拒 / 无 else upsert | **PASS** | C `:72,725-727,767-828` |
| §2 rename `from` 双向约束 | **PASS** | C `:729-732`；A contracts 案 |
| §2 add/modify bytes 优先、`disk_reads==0`、fallback `DEGRADED` | **PASS** | B3+B7；C `:636-642,765-811` |
| §2 delete before_hash/resolver/`D2-E-BEFORE`、不读盘 | **PASS** | C `:737-762`；A contracts 案 |
| §2 `anchor_id` 不一致 → `D2-E-ANCHOR-MISMATCH` | **PASS（静态）** | C `:315-320,777-784`；**动态案缺失**（残差） |
| §2 `content_oid` 透传可空 | **PASS** | C `:764, docstring`；schema oneOf null |
| §2 热路径不重读全文 | **PASS** | B3+B7 |
| §2 `seq` 非 D2 职责（只记录） | **PASS（N/A）** | C delete tombstone 记 `seq`；不做回退判定 |
| §3 ≤4KB 探针 + `oversize_blind` 显式盲区 + D8 显式 | **PASS** | B4；C `:179-182,249-265` |
| §3 `is_confirmed_empty` 盲区>0 必 False | **PASS** | C `:871-881`；probe/独立 oversize |
| §4 候选行真实 `anchor_record` schema + 无信封 | **PASS** | B5；C `:839-860` |
| §4 Pending `closure_relevant` 只 null / 键无 path / append-only | **PASS** | B6；C `:507-527,575,596-604` |
| §4 不产 `InjectionSegment` / 不写 `.anchors` | **PASS** | C 静态扫描 0 写路径；无 `InjectionSegment` |
| §5 F40 唯一入口 / 3 案 / 九件套 / 红先证 / 器械自检 / 真实 schema / 无窗 | **PASS** | A 复跑 + B 独立；我复跑均经 F40 |

### 6.3 C-AD 映射

| 判据 | 结论 | 说明 |
|---|---|---|
| **C-AD-1**（任意路径可发现；5 F701） | **PASS（WP-04 面）** | A recall 案 `f701_ok=5`；特殊路径（非 `.md` / `.eureka/` 类 / 7 层深）均可见；独立复跑一致 |
| **C-AD-5**（只产候选；无 Homura 不影响闭合） | **PASS（WP-04 子面）/ 未闭合（WP-08 子面）** | `closure_relevant=None` + 不写 `.anchors` 已证；`pending→preflight 拒绝` 归 WP-08（契约 §7 残差） |
| **C-AD-13**（非 Homura `.anchors` 写=0） | **PASS（WP-04 贡献）/ 整体归 WP-08** | 本模块静态 0 + 运行时 temp 下 `.anchors` 0 个；三条直写路径退役整体归 WP-08 |
| 通道 B MDLT | **BLOCKED** | `BLOCKED(no_dev_live_boundary)`（契约 §7；本叶不跑 dev/live） |

---

## 7. 与 Leaf-1 自述的差异

1. **制品写向**：Leaf-1 命令使探针写 `impl/wp04/artifacts/`；我在独立复跑中加 `--artifacts-dir` 重定向到 `verify/artifacts/`，以遵守「不写 Leaf-1 artifacts」硬写面。**结论一致（3 案 PASS），仅证据归属不同**。
2. **`modified_recall` 判据弱**：Leaf-1 以 `modified_recall=1.0` 作证据；我判其**不具区分力**，另加 B8 证明 modify 承重（结论仍 PASS，但证据更强/更诚实）。
3. **`D2-E-ANCHOR-MISMATCH`**：Leaf-1 报告以 `:315-320` 声称已实现；我确认代码存在，但**双方均无动态反例**——属证据缺口（非产品红）。
4. **B4 器械自检**：我初版 oracle 缺陷（抽 1 文档断言 blind=2）被自动判 UNDECIDABLE；修正后 PASS。此为我方 D-T1，非 Leaf-1 不一致。
5. **其余**：A 的 3 案状态、九件套、orphans、RED 文案（`recall=0.976` 等）与 Leaf-1 一致。

---

## 8. 残差（本叶不闭合 / 不改产品）

| ID | 缺口 | 边界 | 去向 |
|---|---|---|---|
| ~~R-WP04-V1~~ | `D2-E-ANCHOR-MISMATCH` 动态反例缺失 | **已闭合**（§11）：探针新增 `anchor-mismatch` case + 我独立 B9 复核 | ✅ |
| ~~R-WP04-V2~~ | `modified_recall` 判据不区分 body 更新 | **已闭合**（§11）：探针新增 `modify_must_change_body_hash_and_generation` + 我独立 B8 复核 | ✅ |
| R-WP04-V3 | `PROBE_HEADER_TEXT`（`:52`）定义未使用（死常量） | 无行为影响 | 清理 nit（保留） |
| R-WP04-V5 | 探针把 `anchor_mismatch_ok` 放进 `selfcheck`（与既有 `op_checks_ok` 同型）：若 mismatch 未被拒，会把本应 `FAIL` 降级为 `UNDECIDABLE` | 不造成恒真、不影响当前 PASS；属**严重度归类**问题（FAIL→UNDECIDABLE 可诊断性下降） | 建议后续把观测结论类项移出 `instrumented` 聚合（非阻断） |
| C-AD-5 子面 | pending→闭合 preflight 拒绝未实现 | 组契约 §7 / WP-08 | WP-08 |
| C-AD-13 整体 | 三条 `.anchors` 直写路径退役未在本波次 | 组契约 §7 | WP-08 |
| 通道 B | 无 dev live boundary | 契约 §7 | `BLOCKED(no_dev_live_boundary)` |
| F8-G1 | >4KB 无逐条 visibility 字段 | 片级 DEGRADED + 盲区清单降级 | 回 WP-01 s0601 |
| R-WP04-V4 | rename 有 bytes 时不再写索引行（body_hash/generation 按契约「不变」） | 与契约一致，但若内容在 rename 时变更，索引元数据保持旧值 | WP-08 对账时留意（契约已定，非缺陷） |

**本叶未发现需报 `FAIL(reason)` 的产品红。**

---

## 11. 补强后复核（V1 / V2）

GL-B 续接：实现叶按残差 R-WP04-V1/V2 补强**探针**（`probe_wp04_d2.py` 963→1065 行），**产品模块 `u0_anchor_d2.py` 未改**（mtime `2026-11-14 00:34:38`，SHA256 `A8F3ADD31EE8CFF5649C1B1DC87BB0E20B2550C2957D01312F39301AFABC97FF`，与复核前一致）；`build_wp04_fixtures.py` 未改（mtime `2026-11-14 00:33:49`）。

### 11.1 独立复跑（新证据目录）

经 F40 唯一入口，3 案跑入 `verify/evidence/20261113T165801Z_recheck/`（制品重定向 `verify/artifacts/20261113T165801Z_recheck/`，不写 Leaf-1 artifacts）：

- **run_id = `20261113T165802Z_10964`**，`exit_code=0`，`wall_actual_total=2.185s`，`approval_ok=True`。
- 3 案：`01 recall` PASS(1.075s) / `02 oversize` PASS(0.533s) / `03 contracts` PASS(0.537s)。
- 九件套每案齐全；**orphans = `[]`（3 案全空）**；`wall_violation=false`；preflight `avail=8216.7MB`。

### 11.2 V1（`D2-E-ANCHOR-MISMATCH`）——独立红先证

**探针侧（复跑实测）**：`contracts` 案新增 `anchor-mismatch`：`wrong_change` 真 schema `schema_errors=[]`（合法 ChangeRecord），D2 `observed={code:"D2-E-ANCHOR-MISMATCH", message:"event anchor_id='AD-WRONG' != extracted anchor_id='AD-RIGHT'"}`；RED `AssertionError: mismatched anchor_id accepted without error`，`non_tautological=True`。

**我方独立 B9**（不采信探针）：自建 `wrong_change_v`（`anchor_id=AD-WRONG-V`，bytes 声明 `AD-RIGHT-V`），用**我自己的** `jsonschema.Draft7Validator(change_record.schema.json)` 校验 `schema_errors=[]`（证明拒绝来自 D2 语义而非 schema）；`apply_change` 抛 `D2Error`，`code=D2-E-ANCHOR-MISMATCH`、`message` 逐字含 `AD-WRONG-V != AD-RIGHT-V`；且拒绝后 `anchor_map=={}`（无部分 upsert）。
- GREEN：`code=="D2-E-ANCHOR-MISMATCH" ∧ schema_errors==[] ∧ 无部分写` → 通过。
- RED（反事实，断言不抛错）：`AssertionError: mismatch accepted without error: code=D2-E-ANCHOR-MISMATCH` → 非恒真 ✅。

### 11.3 V2（modify 承重）——独立红先证

**探针侧（复跑实测）**：`recall` 案新增 `modify_must_change_body_hash_and_generation`：`modified_body_hash_changed=True`、`modified_generation_2=True`、`selfcheck.modify_anchors=8`；RED `AssertionError: modify anchors kept their body_hash`，`non_tautological=True`。

**我方独立 B8**（不采信探针）：8 个 modify 锚点，`baseline_body_hash`（取自 fixture manifest 的声明 body_hash）与 `after_body_hash`（取自 D2 候选行）**逐一无变化**对比，8/8 `body_hash_changed=True`、`after_generation=2`；期望源（fixture）与观测源（D2）分离。
- GREEN：8/8 改变且 generation==2 → 通过。
- RED（断言 body 未变）：`AssertionError: modify did not change body_hash` → 非恒真 ✅。

### 11.4 回归（既有 8 条判据未被放宽/改写）

逐段对比复核前口径（§2/§3）：
- `recall` 案既有断言**阈值未变**：`recall==1.0`、`modified_recall==1.0`、`added_recall==1.0`、deleted 不残留、`disk_reads==0`、`rows==len(active)`、event bytes>0、F701 special_visible —— 全部保持；仅**新增** V2 断言与 1 条 `red_green`（未替换旧项）。
- `oversize` 案 `checks` 逐项与复核前**逐字一致**（`blind_count_two`、`confirmed_empty_false`、`confirmed_empty_true_when_clean`、`disk_reads_four`、`late_bounded_read==PROBE_BYTES` 等）。
- `contracts` 案 `rename_checks` / `pending_checks` / `candidate_checks` / `fallback_checks` / `scan_checks` **逐字一致**；仅**新增** anchor-mismatch 段与 1 条 `red_green`。
- 产品模块 `file:line` 未变（mtime+hash 证明文件未动，§3 表仍有效）。

### 11.5 新器械缺陷检查

- **无新恒真断言**：V1/V2 的 RED 均为「GREEN 成立时必 `AssertionError`」，`non_tautological=True`（探针侧与我方 B8/B9 双重确认）。
- **无 fixture↔D2 共享期望源**：V2 的 before（fixture manifest body_hash）与 after（D2 候选行）来源分离；V1 的 `AD-RIGHT` 由 `make_doc` 构造、错误 id `AD-WRONG` 为固定注入值，非从 D2 输出反推。
- **发现 1 处严重度归类问题（非恒真、非阻断）**：探针把 `anchor_mismatch_ok` 纳入 `selfcheck`（`instrumented` 聚合），若未来 mismatch 未被拒（真实产品红），会被判 `UNDECIDABLE` 而非 `FAIL`——与既有 `op_checks_ok` 同型（属既有模式延续）。当前实测 `anchor_mismatch_ok=True`，不影响 PASS；登记为 R-WP04-V5。

### 11.6 补强后四值结论

| 项 | 结论 |
|---|---|
| 3 案复跑 | **PASS**（3/3，orphans=[]） |
| V1 `D2-E-ANCHOR-MISMATCH` | **PASS**（探针 + 独立 B9；schema 合法、D2 语义拒绝、无部分写） |
| V2 modify 承重 | **PASS**（探针 + 独立 B8；8/8 body_hash 变、generation=2） |
| 回归 | **PASS**（既有断言未放宽/改写；产品 file:line 未变） |
| WP-04 总判定 | **仍 PASS**（未发现产品红） |

---

## 9. 写面自证（实际写过的全部路径）

`D:\eureka_agent\` 前缀下，本叶**只写** `test_reports/f37/drift/anchor-discovery/impl/wp04/verify/**` 内文件：

1. `.../verify/independent_checks.py`（新建，独立反事实/消融脚本；补强后扩至 B1–B9）
2. `.../verify/independent_result.json`（脚本输出，最终=B1–B9 全 PASS）
3. `.../verify/VERIFY_WP04.md`（本报告，含 §11 补强后复核）
4. `.../verify/artifacts/20261113T164300Z/**`（首轮探针制品）、`.../verify/artifacts/20261113T165801Z_recheck/**`（补强后探针制品）
5. `.../verify/evidence/20261113T164300Z/**`（首轮 F40 九件套）、`.../verify/evidence/20261113T165801Z_recheck/**`（补强后 3 案）、`.../verify/evidence/20261113T165801Z_recheck_independent/**`（补强后独立脚本）
6. `.../verify/evidence/*_independent*/**`（F40 九件套，独立脚本多次运行，含初版 UNDECIDABLE 留痕）

**确认未写（mtime + 扫描双证）**：

| 禁写面 | 证据 |
|---|---|
| `modules/模块0_核适配层/u0_hsg_signal.py` | mtime `2026-11-11 21:01:53`（早于本次核验；未改） |
| `modules/模块0_核适配层/u0_anchor_d2.py` | mtime `2026-11-14 00:34:38`（补强前后均未变；SHA256 `A8F3ADD3…C97FF`） |
| `public/schema/anchor/*` | mtime `2026-11-14 00:06–00:07`（WP-01 落位时，早于本次；只读） |
| Leaf-1 `impl/wp04/artifacts/**` | mtime `2026-11-14 00:37`（早于复核）；我的制品落 `verify/artifacts/` |
| 探针 `probe_wp04_d2.py` | mtime `2026-11-14 00:54:07`（实现叶补强，**我只读**） |
| `.anchors/` | mtime `2026-11-08 09:44:51`；`verify/` 下 `.anchors` 目录数 = 0 |
| `.eureka/` | mtime `2026-11-01 21:21:08` |
| fixture / CUI / 桥 / cherry / `.trae/**` / 根 `AGENTS.md` / `current-note.md` | 未触碰（未在写面清单） |

---

## 10. 复算入口

```
# A. 主复跑（3 案，F40）
python test_reports/_harness/test_entry_adapter.py ^
  --script test_reports/f37/drift/anchor-discovery/impl/wp04/probe_wp04_d2.py --script-arg recall ^
    --script-arg --artifacts-dir --script-arg test_reports/f37/drift/anchor-discovery/impl/wp04/verify/artifacts/<ts> ^
  --script test_reports/f37/drift/anchor-discovery/impl/wp04/probe_wp04_d2.py --script-arg oversize ^
    --script-arg --artifacts-dir --script-arg test_reports/f37/drift/anchor-discovery/impl/wp04/verify/artifacts/<ts> ^
  --script test_reports/f37/drift/anchor-discovery/impl/wp04/probe_wp04_d2.py --script-arg contracts ^
    --script-arg --artifacts-dir --script-arg test_reports/f37/drift/anchor-discovery/impl/wp04/verify/artifacts/<ts> ^
  --evidence-dir test_reports/f37/drift/anchor-discovery/impl/wp04/verify/evidence/<ts> ^
  --case-timeout-s 120 --whole-timeout-s 300 --approved-overrun ^
  --approval-ref "GL_B_WP04_GROUP_CONTRACT_s5_whole300"

# B. 独立反事实/消融（F40）
python test_reports/_harness/test_entry_adapter.py ^
  --script test_reports/f37/drift/anchor-discovery/impl/wp04/verify/independent_checks.py ^
  --evidence-dir test_reports/f37/drift/anchor-discovery/impl/wp04/verify/evidence/<ts>_independent_final ^
  --case-timeout-s 110 --whole-timeout-s 110 --approved-overrun ^
  --approval-ref "GL_B_WP04_LEAF2_independent"
```

- 主复跑 key：`run_id=20261113T164319Z_20900`，`counts={PASS:3}`（首轮）；**补强后 `run_id=20261113T165802Z_10964`，`counts={PASS:3}`**。
- 独立 key：`run_id=20261113T164810Z_21028`（首轮，B1–B8）；**补强后 `run_id=20261113T165836Z_10348`，`counts={PASS:1}`，`B1–B9 non_tautological=true`**。
