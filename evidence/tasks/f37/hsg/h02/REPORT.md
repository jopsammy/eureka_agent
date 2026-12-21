# H-02 · anchor_validate · REPORT

> 叶：f37/homura-s-gun W2 · H-02（`general`）· 拉起方 GL-0
> 写面：`modules/模块13_Homura-s-gun锚点契约/validators/**`、`test_reports/f37/hsg/h02/**`
> **未宣称 H-02 / W2 / F37 闭合**；未提交 git；未跑 live；未写 `public/**`、`.anchors/**`、H-01/H-04/H-05 写面；未接入产品运行时。
> `actual_agent_id`：**当前不可判定**（本叶执行期间未观察到 `task` 工具返回的 `task_id`；由拉起方捕获回填）。

---

## 〇、三段交接

### (1) 工程过程

1. 独立读取 f37 四锚（spec §5/§6 L-01~L-08、§6.3、§6.2 P2-1、§11 C-HSG-3）、topology §三、tasks H-02/§10.8、checklist A-C2-01~06。
2. 独立读取 H-01 schema/tool/fixtures/REPORT、H-04 `core/scopes.yaml`、H-05 legacy 86 草案。
3. 实现 `validators/anchor_validate.py`（CLI + importable API）：L-01~L-08、DOC-UNIQUE、批量、批上限、硬 deadline、确定性输出、精确 pointer + 行号。
4. 新建 H-02 fixtures（L-03 / L-06 / 跨文档 L-07 / origin=b7 / P2-1 门）并生成 manifest。
5. 写 `tools/check_h02.py` 机判：H-01 **4 正/22 反**（当前全量；该批时点为 3 正/20 反，W2 P1 后 H-01 新增 1 正/2 反）、新 fixture（当前 16/16）、4 文件批、重复运行、上限/超时、红先证、器械自检、legacy 86、性能。
6. 两轮实测：首轮发现并修正性能瓶颈（L-07 正则重复编译、pathlib realpath、无违规文档仍解析 JSON 位置）；二轮全绿。

### (2) 交接状态

| 项 | 三值 | 说明 |
|---|---|---|
| H-02 交付物 | **已就位** | validator + fixtures + 机判证据 + REPORT |
| H-02 任务闭合 | **未闭合** | 叶不越级宣称闭合；待 GL-0 集成 + GN-004 独立复核 + C-HSG-3 验收 |
| W2 / F37 | **未闭合** | 本叶不宣称 |
| C-HSG-3 | **证据具备，待签收** | 8 规则/批量/<100ms/必终止/精确 pointer 均有证据 |
| W3 前置 P2 小修 | **证据具备，待 W3 复审** | 计数统一、selfprobe 注释清理、strict all 复跑；H-02/W2/F37 仍未闭合 |
| 产品运行时接入 | **未做** | H-03b 负责工具入口/角色隔离 |

### (3) 最终结果

`evidence_check.json` = **PASS**：H-01 复用 valid 4/4 + invalid 22/22（strict `all`）；新 fixture 16/16 + 跨文档 2/2；4 文件批、重复运行、上限/超时、红先证、legacy 86、器械自检全绿。

---

## 一、实现与 CLI

### 1.1 文件

| 文件 | 内容 |
|---|---|
| `modules/模块13_Homura-s-gun锚点契约/validators/anchor_validate.py` | 主实现：CLI + `build_context()` / `validate_paths()` API |
| `modules/模块13_Homura-s-gun锚点契约/validators/__init__.py` | 稳定导出（H-03b/Homura/GN-004 可直接 import） |
| `modules/模块13_Homura-s-gun锚点契约/validators/README.md` | 用法、规则、边界、终止/确定性说明 |
| `test_reports/f37/hsg/h02/tools/make_fixtures.py` | 生成 H-02 fixtures（真实 sha256 / body_hash） |
| `test_reports/f37/hsg/h02/tools/check_h02.py` | 机判编排 |
| `test_reports/f37/hsg/h02/fixtures/**` | 16 条新 fixture + evidence payload + 4 条跨文档 fixture（含 L-08 同名不同路径正例/自指反例） |
| `test_reports/f37/hsg/h02/fixtures_manifest.json` | 新 fixture 期望 rule/pointer |

### 1.2 CLI

```powershell
# 单文档 / 多文档 / 同目录
python modules\模块13_Homura-s-gun锚点契约\validators\anchor_validate.py `
  test_reports\f37\hsg\h05\legacy-86.anchor.draft.md

python ...anchor_validate.py <file1> <file2> <file3> <file4> `
  --hash-scope all --cross-doc --json-out out.json

# 严格证据哈希（默认 all；H-01 已改为稳定 evidence_payload，strict all = 0）
python ...anchor_validate.py <path...> --hash-scope file  # 可选：只校验 kind=file

# 有界批量
python ...anchor_validate.py <dir> --max-files 64 --max-claims 256 --timeout 2
```

退出码：`0` 无 block；`1` 有 block；`2` usage/环境/批上限；`3` 内部 deadline。

输出每条：`path / pointer / line / rule / severity / message / fix`。JSON 输出**不含墙钟**，同输入同选项逐字节一致；性能计时单独写 `--timing-json`。

### 1.3 API

```python
from validators.anchor_validate import build_context, validate_paths

ctx = build_context()  # 默认 schema=H-01 draft, registry=H-04 scopes.yaml
payload = validate_paths(
    ["path/a.md", "path/b.md"],
    ctx,
    cross_doc=None,        # None => auto when >1 file
    hash_scope="all",      # all | file | none
    max_files=64,
    max_claims=256,
    max_bytes=2 * 1024 * 1024,
    timeout_s=2.0,
)
```

---

## 二、规则覆盖矩阵

| rule | 实现要点 | 正例 | 反例 | 证据 |
|---|---|---|---|---|
| **L-01** | 复用 H-01 `draft/anchor.schema.json`（`$id=urn:eureka:anchor:v1:draft`），schema 错误统一打 `L-01`；notary 派生字段由 `additionalProperties:false` 拒收 | H-01 valid 4/4；H-02 valid 4 | H-01 invalid L-01×4；新 fixture 无额外 L-01 | `self_check.json` schema_sha；`h01_reuse.json` |
| **L-02** | 读 H-04 `core/scopes.yaml` 的 `scope`+`aliases`（30 名），**无写死 scope 枚举**；归一化去 repo 根/斜杠/大小写 | H-01 valid_02 alias `eureka/f34` | H-01 `f99/unknown-line` → `L-02@/scope` | `self_check.json` registry_names=30 / `schema_reused_not_copied=true` |
| **L-03** | 证据存在性 + **真实 sha256 复算** + `body_hash` 复算；`.anchors/` 只读；网络 ref 拒绝；event/other 非路径 ref 记 note（H-07 域） | 新 `valid_L03_real_file`；legacy 86（86 次真实哈希） | 新 missing file / hash mismatch / body_hash mismatch | `new_fixtures.json`；`legacy86_result.json` `hash_recomputations=86` |
| **L-04** | `claim_type=closure` 且 `authority.kind ∉ {human,gn004}`；**显式谓词** `is_archived_legacy()` 豁免 | H-01 valid_03 / 新 valid_L08（archived closure + none） | H-01 active none；H-01 archived+declared；新 archived b7（L-04+L-08） | `h01_reuse.json`；`new_fixtures.json` |
| **L-05** | closure 必须有 `valid_until` 且含 `seq|time|dependency` | 所有 valid closure | H-01 `L-05@/claims/0/valid_until` | `h01_reuse.json` |
| **L-06** | 同 batch/文档内：重复 `(id,generation)`、`supersedes` 目标世代非 `gen-1`、键不匹配、同 id 世代缺口/非单调；外部目标记 note（不伪造有效） | 新 `valid_L06_chain`（gen1→gen2） | 新 duplicate gen / supersedes wrong gen / key mismatch | `new_fixtures.json`；`red_first.json` |
| **L-07** | `<...>` 模板 + token 词边界；**`_` 作分隔符**（`TODO_value` 命中）；合法词表精确值（`legacy_placeholder`）不误报；跨文档 **token 指纹** | H-01 valid_03；新 legal word；跨文档 legal pair | H-01 6 条 L-07；新 `TODO_value`；跨文档 TODO pair | `h01_reuse.json`；`new_fixtures.json` |
| **L-08** | self / `.anchors/` / `origin=b7` / `状态_标注` / `b7_note`；archived legacy **仅 `.anchors/`** 豁免，self/b7 仍拒。**P1 修复**：self 仅裸 basename==doc_name、`ref==doc_rel`、`#anchor`/`self`；同名不同路径不判 self | 新 valid_L08（archived `.anchors/`）；新 `selfprobe/REPORT.md` → 另一目录 `REPORT.md` 0 violations | H-01 self/active anchors；新 origin=b7；新 archived b7；新 archived craft；新 self-by-rel / self-by-basename | `h01_reuse.json`；`new_fixtures.json` |
| **P2-1 门** | 豁免谓词前置 `claim_type ∈ {closure,evidence}`；craft/coverage/counter/custom 永不豁免 | archived closure/evidence | 新 `invalid_L08_archived_craft` → `L-08` | `new_fixtures.json` |
| **P2-2 门** | `_` 不作 token 词字符；合法词表先精确剥离 | `legacy_placeholder` 静默 | `TODO_value` / `foo_PLACEHOLDER` / `my_TBD_here` / 裸 `PLACEHOLDER` | H-01 L-07 6 条 + 新 red-first |
| **DOC-UNIQUE** | 每文档恰好一个 fenced `anchor` 块 | valid 文档 | H-01 no block / two blocks | `h01_reuse.json` |
| **BATCH-SIZE** | 单文档字节上限（默认 2 MiB） | 正常文档 | `--max-bytes 100` → `BATCH-SIZE` | `caps_timeout.json` |

### 2.1 精确 pointer / 行号样例

| 构造 | 命中 |
|---|---|
| 删除 `claims[0].authority` | `L-01 @ /claims/0/authority`（line 10）+ `L-04 @ /claims/0/authority/kind` |
| 改坏证据哈希 | `L-03 @ /claims/0/evidence/0/hash`（line 31） |
| 注入 `TODO_value` | `L-07 @ /claims/0/asserted_status`（line 17） |
| 重复 `(id, generation)` | `L-06 @ /claims/1/generation`（line 57） |
| 证据文件不存在 | `L-03 @ /claims/0/evidence/0/ref` |
| `body_hash` 不符 | `L-03 @ /claims/0/body_hash` |
| `supersedes` 世代错 | `L-06 @ /claims/1/supersedes` |
| `origin=b7` | `L-08 @ /claims/0/evidence/0/ref` |
| archived craft | `L-08 @ /claims/0/evidence/0/ref`（P2-1 门） |
| 跨文档 TODO | `L-07 @ /claims/0`（跨文档）+ `L-07 @ /claims/0/asserted_status`（单文档） |

> 行号来自 JSON Pointer → 行映射（`JsonPositionParser`）；无违规则惰性解析，不付位置扫描成本。

### 2.2 G-HSG-W2 P1 修复：L-08 同名不同路径

- 位置：`anchor_validate.py:561` `self_ref_reason()`。
- 删除：`low.endswith("/" + base)`（把任意目录下同名 `REPORT.md` 误判为 self）。
- 现行 self 条件：`is_bare && low == doc_name`、`low == doc_rel`、`low == doc_abs`、或 `#anchor`/`self`。
- 带路径但同名不同目录：**不判 self**；同路径/自身引用仍 `L-08`。
- 正例：`fixtures/selfprobe/REPORT.md`（basename `REPORT.md`）引用 `fixtures/other/REPORT.md`（同名不同路径、真实 hash）→ **0 violations**。
- 反例：`invalid_L08_self_by_rel.md`（引用自身 repo-relative path）→ `L-08@/claims/0/evidence/0/ref`；`invalid_L08_self_by_basename.md`（裸 basename）→ 同 pointer。

---

## 三、合法/非法结果

### 3.1 H-01 复用（只读）

| 项 | 结果 |
|---|---|
| valid 4/4 | **PASS**（strict `--hash-scope all`；包含 H-01 新增 `selfprobe/REPORT.md`） |
| invalid 22/22 | **按预期拒绝**，精确 `rule+pointer` |
| 说明 | H-02 新增 L-03，因此 H-01 非法 fixture 额外允许 `L-03`（部分自指/缺失 ref 会同时报 L-03）；期望的 L-01/L-02/L-04/L-05/L-07/L-08 pointer 全部命中 |

**当前事实（G-HSG-W2 P2 清理）**：H-01 `valid_01`/`valid_02` 已改为稳定 `evidence_payload_a.json` / `evidence_payload_b.json`，strict `--hash-scope all` = **0 violations**（`h01_strict_all.json`，`all_zero=true`）。
**历史（保留 + 指针）**：清理前 `valid_01/02` 的 report/test 哈希为合成值（H-01 R-4；P2-3 只修了 valid_03），strict all 会报 L-03。历史登记见 `h01_strict_stale.json`（`status=RESOLVED`，`pointer=h01_strict_all.json + REPORT.md section 3.1`）。

### 3.2 H-02 新 fixture

| 分类 | 结果 |
|---|---|
| 新 fixture | **16/16**（含 L-08 同名不同路径正例 + self-by-rel / self-by-basename 反例） |
| 跨文档组 | **2/2**（TODO pair 命中；legal pair 静默） |
| L-08 同名不同路径 | `selfprobe/REPORT.md` → `other/REPORT.md`：**0 violations**；self-by-rel / self-by-basename：**`L-08@/claims/0/evidence/0/ref`** |
| 4 文件同批 | **4 files / 5 claims / 0 violations** |
| 重复运行 | in-process 与 CLI 两次输出**逐字节一致** |
| 上限/超时 | `max-files`/`max-claims` → exit 2；`timeout 0` → exit 3；`max-bytes` → exit 1 + `BATCH-SIZE` |
| 红先证 | 4 个 RED 均命中精确 rule+pointer；GREEN 0 violations |
| 器械自检 | schema 实际加载、registry 实际加载（30 名）、真实哈希复算发生（legacy 86 次）、行号出现、超时护栏生效、fixture 计数 >0 |

### 3.3 legacy 86

| 项 | 结果 |
|---|---|
| 文档 | `test_reports/f37/hsg/h05/legacy-86.anchor.draft.md`（只读） |
| claims | **86** |
| violations | **0** |
| hash_recomputations | **86**（真实 `.anchors/` 文件 SHA256） |
| verdict | **PASS** |

---

## 四、性能（负载敏感）

> 单机、warm in-process；**不含** Python 进程启动与 schema/registry 首次加载。CLI 墙钟含启动，不能与核心目标混算。

> 口径统一：下表数字 = 当前 `performance.json` 的本轮 30 跑；CLI 墙钟单列，不混入核心目标。

| 场景 | p50 | p95 | wall（30 跑） | per-run | max | 目标 <100ms |
|---|---:|---:|---:|---:|---:|---|
| 4 文件批 | **10.1ms** | **11.8ms** | 300.3ms | 10.0ms | 12.0ms | **达标** |
| legacy 86 claims | **57.1ms** | **72.0ms** | 1784.5ms | 59.5ms | 73.2ms | **达标** |

- CLI 墙钟（含 Python 启动/import）：4 文件批 median **300.3ms**；legacy86 median **339.7ms**。这是进程启动成本，不是核心批耗时，**不与 in-process 数字混算**。
- **瓶颈**：legacy 86 主要是 `jsonschema` draft-07 校验（86 claims × 多 `$ref`） + 86 个真实 `.anchors/` 文件 SHA256 读取；4 文件批已预热，成本很小。
- **不伪绿 / 负载敏感**：本轮 30 跑 max 均 <100ms（`max_over_target=false`）；但此前重复实测曾出现 legacy 单次 max 102.6 / 106.6 / 121.9ms（p95 70–85ms），属负载离群，未隐藏。p95 是目标口径；测量不跨机/并发比较。
- 已做优化：L-07 正则预编译 + 结果缓存、跨文档复用单文档 token、证据路径词法 containment（去掉逐文件 realpath）、无违规文档惰性跳过 JSON 位置解析。

---

## 五、红先证 / 重复运行 / 器械自检

### 5.1 红先证（两跑制）

| RED | 变异 | 期望 | 结果 |
|---|---|---|---|
| missing_authority | 删除 `claims[0].authority` | `L-01@/claims/0/authority` | ✅（line 10，另有 L-04） |
| evidence_hash_mismatch | 证据哈希改为 0 | `L-03@/claims/0/evidence/0/hash` | ✅（line 31） |
| todo_value | `asserted_status=TODO_value` | `L-07@/claims/0/asserted_status` | ✅（line 17） |
| duplicate_generation | 同 id 同 generation | `L-06@/claims/1/generation` | ✅（line 57） |

GREEN（同一调用、未变异 fixture）= 0 violations。两跑证据：`red_first.json`。

### 5.2 重复运行

- in-process 同输入两次：`json.dumps(..., sort_keys=True)` **完全相同**。
- CLI 同参数两次写 JSON：**逐字节相同**（JSON 内无墙钟）。
- 证据：`batch_repeat.json`。

### 5.3 器械自检

`self_check.json`：

| 项 | 结果 |
|---|---|
| fixture 计数 | H-02 = 21（rglob `.md`，含 helper `other/REPORT.md`），H-01 = 26（>0） |
| schema 实际加载 | ✅ `sha256:47f7e341…`，`$id=urn:eureka:anchor:v1:draft` |
| schema 复用非复制 | ✅ 指向 H-01 draft；实现源码无 scope 枚举 |
| registry 实际加载 | ✅ 30 个 canonical+alias，`version=scope/v1` |
| 哈希复算确实发生 | ✅ legacy 86 次 |
| 行号确实出现 | ✅ |
| 超时护栏确实生效 | ✅ exit 3 |
| fixture 确实执行 | ✅ |

---

## 六、边界 / 未闭合项 / 风险

| # | 项 | 三值 | 说明 |
|---|---|---|---|
| R-1 | H-02 任务闭合 | **未闭合** | 待 GL-0 集成 + GN-004 + C-HSG-3 验收 |
| R-2 | W2 / F37 | **未闭合** | 本叶不宣称 |
| R-3 | L-03 event/other 非路径 ref | **明确边界** | 记 note，不伪造 existence/hash；由 H-07 witness 解析。网络 ref 直接拒 |
| R-4 | L-06 外部 `supersedes` 目标 | **明确边界** | 同 batch/文档内校验；批外目标记 note，不判有效；H-07/notary 负责跨时解析 |
| R-5 | 跨文档 L-07 指纹定义 | **已知晓** | 指纹 = 占位 token 集合的 sha256；只在不同文档间比较，单文档 86 claims 永不误判。全内容指纹/62-of-86 指纹属 H-05 分类域，不在本叶 |
| R-6 | H-01 valid_01/02 证据哈希 | **已解决** | 现引用稳定 `evidence_payload_a/b.json`，strict all = 0（`h01_strict_all.json`）。历史合成哈希登记见 `h01_strict_stale.json`（RESOLVED） |
| R-7 | schema 仍为 H-01 draft | **未闭合（非本叶）** | 未写 `public/`；正式落位 = CH-HSG-2（s0601 + Geass + 人类） |
| R-8 | 性能 max 离群 | **已登记** | 本轮 legacy p95 72.0ms / max 73.2ms；历史重复实测曾见 102.6 / 106.6 / 121.9ms max（p95 70–85ms）；负载敏感；瓶颈 = jsonschema + 86 文件哈希 |
| R-9 | 未接入产品运行时 | **未做** | CLI/API 就绪；H-03b 负责 Homura/GN-004 工具入口与写后强制校验 |
| R-10 | 超时是协作式 | **已知晓** | `tick()` deadline + 文件/字节/claims 上限保证终止；不是 OS 级抢占。单批默认 2s、64 文件、256 claims、2 MiB/文档 |

---

## 七、复算命令

```powershell
cd D:\eureka_agent

# 生成/刷新 H-02 fixtures（只写 h02/fixtures）
python test_reports\f37\hsg\h02\tools\make_fixtures.py

# 全量机判（H-01 复用 + 新 fixture + 批量 + 红先证 + 自检 + legacy + 性能）
python test_reports\f37\hsg\h02\tools\check_h02.py

# 单文档 / legacy
python modules\模块13_Homura-s-gun锚点契约\validators\anchor_validate.py `
  test_reports\f37\hsg\h05\legacy-86.anchor.draft.md

# 严格模式示例（H-01 valid_01 现为稳定 payload；strict all = 0）
python modules\模块13_Homura-s-gun锚点契约\validators\anchor_validate.py `
  test_reports\f37\hsg\h01\fixtures\valid_01_closure_and_craft.md
```

---

## 八、证据索引

| 文件 | 内容 |
|---|---|
| `evidence_check.json` | 总机判（verdict=PASS） |
| `h01_reuse.json` | H-01 4 正/22 反复用逐条结果（strict all） |
| `h01_strict_all.json` | H-01 valid_01/02/03 strict all = 0（当前事实） |
| `h01_strict_stale.json` | 历史合成哈希登记（RESOLVED，指针 = h01_strict_all.json） |
| `new_fixtures.json` | H-02 16 条新 fixture + 2 组跨文档 |
| `batch_repeat.json` | 4 文件批 + in-process/CLI 重复运行 |
| `caps_timeout.json` | max-files / max-claims / timeout / max-bytes / API 异常 |
| `red_first.json` | GREEN + 4 RED 两跑证据 |
| `legacy86_result.json` | legacy 86 = 0 violations / 86 hash recomputations |
| `w3_strict_all.json` | W3 前置复跑：H-01 valid 4 + selfprobe + legacy 86 → 6 files / 94 claims / 0 violations / 94 hash recomputations |
| `performance.json` | p50/p95/wall/max、CLI 墙钟、负载敏感说明、瓶颈 |
| `self_check.json` | 器械自检 |
| `fixtures/**` | 16 新 fixture + 4 跨文档 + evidence payload + `selfprobe/REPORT.md` / `other/REPORT.md` |
| `fixtures/selfprobe/REPORT.md`、`fixtures/other/REPORT.md` | L-08 同名不同路径正例（basename 相同、目录不同、真实 hash） |
| `fixtures/invalid_L08_self_by_rel.md`、`fixtures/invalid_L08_self_by_basename.md` | L-08 self 反例（自路径 / 裸 basename） |
| `tmp/red_*.md` | 红先证变异副本 |

---

## 九、W3 前置 P2 小修（2026-10-30，同 task_id）

| 项 | 结果 |
|---|---|
| 计数统一 | `REPORT.md` 旧计数 “H-01 3 正/20 反” 改为当前 **4 正/22 反**，并标注该批时点为 3 正/20 反；当前全量见 §三/`h01_reuse.json` |
| selfprobe 注释 | `fixtures/selfprobe/REPORT.md` 头部 ASCII `?` 乱码改为清晰英文说明；仅该文件变化（重生成前后 22 文件逐字节对比：changed=1） |
| anchor 载荷 | claims / evidence.hash / authority / valid_until / semantics 未变；注释变更导致自身 `body_hash` 由 `sha256:c1e85305…` 更新为 `sha256:a80cc0d3…`（按 I7 同步） |
| 证据引用 | `other/REPORT.md` 内容与 hash 未变（仍 `sha256:e412593e…`）；selfprobe 非任何 claim 的证据，无外部引用需改 |
| 复跑 | `check_h02.py` = **PASS**；strict all（H-01 valid 4 + selfprobe + legacy 86）= **6 files / 94 claims / 0 violations / 94 hash recomputations**（`w3_strict_all.json`） |
| 三值 | **证据具备，待 W3 复审**；H-02 / W2 / F37 仍未闭合 |

> 历史数字保留规则：凡出现旧计数，均标“该批时点”；当前全量以 §三 + `evidence_check.json` / `h01_reuse.json` / `new_fixtures.json` 为准。
