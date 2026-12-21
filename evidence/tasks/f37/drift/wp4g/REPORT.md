# f37 WP4-G 生成器对齐 · 报告

> **状态**：`PASS`（`regen.json`）。沙箱重生成，不覆盖 M1/M2 语料。
> **验收**：AH-* 域 0 block（L-03 既有残留不计入 block）；二次重生成幂等；块在顶部（AH-POS）。

## 一、执行对象与产出

| 生成器 | 沙箱输出 | 结果 |
|---|---|---|
| `test_reports/f37/hsg/new_standard/tools/build_documents_v2.py` | `sandbox/ns/documents` 86 + validation | rc=0；AH 0；二次 rc=0 |
| `test_reports/f37/hsg/new_standard/tools/build_new_standard.py --render-only` | `sandbox/new_standard/legacy-86.anchor.md` 1 | rc=0；AH 0；二次 rc=0 |
| `test_reports/f37/hsg/h14/c/tools/gen_documents.py --all` | `sandbox/h14/documents` 44 + manifest | rc=0；AH 0；二次 rc=0 |

## 二、AH / L-03 / 幂等 / 红先证

- `ah_violations_total = 0`（ns / h14 / combined 三份 sandbox 校验，`EUREKA_HSG_HEADER=enforce`，`--carrier auto`）。
- 既有 L-03 残留（与 WP4a 校正一致）：ns 8、combined 8；h14 0；**不计入 AH block**。
- 幂等：三份生成器二次执行 `changed_files=[]`（`idempotent=true`）。
- 红先证：`green_top=true`（生成物块在第 2 行）；把块移回文末 → `AH-POSITION` 命中 1（`red_position_hits=1`，必红成立）。

## 三、生成器 diff

统一 diff（相对 T-MIG-0 备份 `test_reports/f37/drift/backup/<sha256>.md`）：`generator_diff.txt`。

要点：
1. 块位置：文档 H1 之后 → 顶部唯一 ` ```anchor-header `。
2. schema：`anchor/v1` → `anchor-header/v1`。
3. 散文：`下方/文末唯一 anchor 块` → `顶部唯一 anchor-header 块`；h14 §六标题「置于文档末尾」→「置于文档顶部」。
4. `build_documents_v2.py`：header-aware 本地 body_hash；结构校验替代 H-01（H-01 只识旧 fence）；H-02 强制 `enforce`；新增 `--out-dir/--validation-dir`。
5. `build_new_standard.py`：本地 body_hash（去 H-01 依赖）；新增 `--render-only/--out-doc`。
6. `gen_documents.py`：块上移 + 散文/标题改顶部 + schema。

## 四、证据路径

- `regen.json`（总判定）、`gen_*.json`（三份原始 stdout/stderr）、`validate/*.json`（三份校验）、`sandbox/**`（生成物）、`generator_diff.txt`。
- 未写：M1/M2 语料（仅读取）、`public/**`、`.eureka/**`、`.anchors/**`、cherry、`modules/**`。
