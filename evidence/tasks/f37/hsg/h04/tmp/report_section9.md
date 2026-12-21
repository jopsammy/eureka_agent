## 九、GL-0 复核修复：make_instance body_hash（2026-10-30，同一 task_id）

### 9.1 问题

GL-0 复核时直接运行 `tmp/make_instance_and_diff.py`，脚本把 `body_hash` 写为全 0 占位，依赖外部 `--fix-body-hash` 补救；重跑即复位，`check_h01.py` 报 `H01-BODYHASH@/claims/0/body_hash`（exit 1）。该脚本不满足「可复现」。

### 9.2 修复（仅原写面）

`tmp/make_instance_and_diff.py`：

1. **内嵌 H-01 口径的 body_hash 计算**：动态加载 `test_reports/f37/hsg/h01/tools/check_h01.py`，复用其 `extract_blocks` + `body_hash`（剔除整个 fenced `anchor` 块含 fence 行、UTF-8、LF 源），**写盘前计算并回填**，不再留下全 0。
2. **evidence.hash = 当前被引文件真实 sha256**（`test_reports/f37/hsg/h04/REPORT.md`）；`valid_until.dependency` 与 evidence.hash 同值。
3. **写盘后自检**：重新从磁盘读取并复算 body_hash，断言与块内声明一致、无零哈希残留、无占位符残留。

不涉及注册表、模板结构、`public/`、`.anchors/`。

### 9.3 结果

| 项 | 值 |
|---|---|
| `body_hash` | `sha256:401e8f38039f953b956e7a2323b1240034d4c9f24daf2b278dde788ee3211869` |
| claim 字段数 | 14（required 14） |
| 顶层 keys | `claims / schema / scope`（无 `schema_path`） |
| evidence | `kind=file`，hash = `sha256(REPORT.md)`，`dependency` 与之一致 |
| `check_h01.py --files tmp/anchor_doc_template_instance.md` | `violations=0`，exit 0（`evidence_schema_alignment.json`） |

### 9.4 幂等性（重复运行仍 PASS）

连续两次运行同一脚本并各自校验，结果一致：

- run #1：`body_hash = sha256:401e8f38…11869` → check exit 0；
- run #2：同一 `body_hash` → check exit 0（实例逐字节相同）。
- 证据：`tmp/idempotency.json`（两次 digest + 两次 check 结果）。

### 9.5 反证（仍精确命中）

| 反证 | exit | rule | pointer |
|---|---|---|---|
| 注回 `schema_path` | 1 | `L-01` | `/schema_path` |
| 删除 `asserted_at` | 1 | `L-01` | `/claims/0/asserted_at` |

证据：`evidence_schema_alignment_red.json`、`evidence_schema_alignment_red_asserted_at.json`（由修复后的实例重新生成，避免旧实例污染）。

### 9.6 状态

**H-04 任务仍为「未闭合，待 G-HSG-W1 复审」**；本次仅修复证据可复现性，不宣称 W1/F37/C-HSG-5 闭合，未提交 git。
