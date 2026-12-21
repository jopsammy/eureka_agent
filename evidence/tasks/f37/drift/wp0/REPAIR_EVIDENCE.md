# f37 漂移修复 · 修复批取证（GL-FIX）

> 只读/静态作业。所有运行经 `test_reports/_harness/test_entry_adapter.py`。无 dev/live，无可见窗，无共享核/桥操作。
> 本文件不构成"四锚通过"或"双通道通过"；它是修复批的取证索引。

## 1. F40 适配器复跑（P1-12）

| case | 脚本 | 结果 | 证据 |
|---|---|---|---|
| A 语料盘点 | `test_reports/f37/drift/A/tools/f37drift_census_A.py` | **PASS**（exit 0，wall 0.54s） | `wp0/adapter_A_census/summary.json` |
| 载体清单 | `test_reports/f37/drift/wp0/corpus_manifest.py` | **PASS**（exit 0，wall 0.55s） | `wp0/adapter_corpus/summary.json` |
| h05 / ns S2 / legacy S2 校验 | `anchor_validate.py` | **FAIL（exit 1）= 预期检出 L-03（24 条），不是器械失败/产品通过** | `wp0/adapter_h05/**`、`wp0/adapter_ns_S2/**`、`wp0/adapter_legacy_S2/**` |

**未适配器复跑**：B 为手工只读（无脚本）；C 共三个脚本，实测 **150.0s / 83.94s / 238.0s**。V1–V12 聚合依赖 150s 的 `v1_v12_probe.py`，故单跑 83.94s 的 V4 分片不能闭合整组；150s/238s 均超默认 120s 且未获人类特批。⇒ 按 P1-12，B/C 为**辅助只读取证，不构成闭合证据**；漂移诊断三值降级为**当前不可判定**（限定域 = 只读取证）。

## 2. 载体守恒（P1-1 / P1-9 / P2-12）

> 口径注（O-1）：前身 `drift/A/REPORT.md` / `commands.md` 中的"四组语料目录"为**历史辅助表述**，以本文件的 **5 来源（3 组目录 + 2 单件）** 口径为准。

`wp0/corpus_manifest.json`（经适配器 PASS）实测：

```json
{"pre_migration": 218, "header_targets": 131, "archive_exempt": 87, "retired_manifest": 1, "target": 219,
 "formula": "219 = 131 header + 87 archive_exempt + 1 retired"}
{"same_name_common": 86, "same_name_identical_sha256": 86, "legacy_only": ["index.md"]}
```

- legacy 目录 **87 文件 = 86 载体 + `index.md`（无块，classification=`excluded`）**；archive 豁免 **87 载体 = 86 legacy + 1 h05 draft**（不同口径，P2-12）。
- h14 44/44；new_standard 86/86；F701@v2 块 `start=55`。
- **两份清单（N-01，不得混用）**：`corpus_manifest.json` = 迁移前 **219 路径 = 218 载体 + index（excluded）**；`drift/migration/target_manifest.json` = 目标态 **220 路径 = 219 载体 + index（excluded）**，**由 T-MIG-4 后产出（当前规划期不存在，manifest 中 `exists=false`）**。A-D9-01 的并集对象固定为后者。
- `head_15_paths` = `[h05 draft]` 仅表示"块在首 15 行内"；`ahpos_compliant_paths = []` 由脚本 `ahpos3_ok()` **计算**（非硬编码），并含自检 `positive=True / neg_preamble=False / neg_fence=False`（AH-POS-3 合规 = 0，h05 块前有 8 行 blockquote）。
- h05 draft canonical LF 下块 `start=12`，块前 8 行 blockquote（第 3–10 行）+ 标题/空行 ⇒ **不满足 AH-POS-3**。
- 排除清单：`new_standard/legacy-86.anchor.md`（staging 大数组源，带 86-claim 块，未计入 218；若未来纳入须重列并撤销 219 口径）。

## 3. 既有 L-03 残留（P2-16 / P1-D 修正）

命令（经适配器，单次批量）：

```text
anchor_validate.py <S2_*.md> --max-files 32 --max-claims 128
```

结果：
- `new_standard/documents/S2_步1..步8`：**8 条 L-03**（`wp0/adapter_ns_S2/**`）；
- `legacy/S2_步1..步8`：**8 条 L-03**（`wp0/adapter_legacy_S2/**`）；
- `h05/legacy-86.anchor.draft.md`：**8 条 L-03**（claims 34–41，`wp0/adapter_h05/**`）；
- 三组 declared/computed 哈希逐字相同 ⇒ **同源于 8 个 `.anchors/S2_步N.json` 证据文件漂移，共 24 条**；不是 h05 特有（P2-16 归因修正）。
- 旧 `h05/validate_draft_result.json` 的 `h01_violations=0` 属历史/不同 hash-scope 口径（`--hash-scope all` 默认），不得直接采信。

处置：登记为**已接受残留**，从 I-MIG-4 的 block 计数显式扣除；h05 不迁移、字节冻结；这些 claim 不进活跃集。
**范围说明（P2-3°）**：24 是"已知 8 源"外推（h14 44 份未实跑）；**T-MIG-0 用 131+87+1 全集单次调用 `--hash-scope all --max-files 240 --max-claims 512` 实测替换 24**，不等即停手重列。
**状态解读（P2-12）**：上述三案 `result.json`/`summary.json` 为 `FAIL`（exit 1）是**预期检出 L-03**，不是器械失败，也不代表产品通过；反向自检（干净副本 → 0 L-03）由 A-D9-09 红先证承担。

## 4. 静态事实（写入四锚时引用）

| 事实 | 位置 |
|---|---|
| `input_kind` 枚举无 header 类型 | `public/schema/anchor/anchor_adapter.interface.json:35-45` |
| `is_archived_legacy` 逐 claim 谓词 | `modules/模块13.../validators/anchor_validate.py:496-525` |
| `build_documents_v2.py` 块在中部 | `:204`（`## 元信息` 在 `:181`；`:158` 是函数起点） |
| `build_new_standard.py` 块在尾部 | `:134` |
| h14 `gen_documents.py` 块在尾部 | `:230` / `:288-290` |
| 单卡注入上限 62 行 | `u0_hsg_signal.py:269-283`（4×(1+12+2)+2=62） |
| 既有 L-03 24 条（8 个 `.anchors/S2_步N.json`） | `wp0/adapter_ns_S2/**`、`wp0/adapter_legacy_S2/**`、`wp0/adapter_h05/**` |

## 5. 行尾与心跳（O-1 / P2）

- `wp0/apply_text_fixes.py` 使用 `Path.write_text`，在 Windows 下把六份文档写为 **CRLF**。语义无影响；若未来做字节/哈希基线，先做 LF 归一化（O-1）。
- 证据心跳见下。

### 证据心跳（P2）

`corpus_manifest.py` 已写 `TEST_WALL_PROGRESS_FILE`（`adapter_corpus/**/progress.txt` 非空）。A census / anchor_validate 为既有脚本，未写 progress；其 heartbeat 由 `stdout.log` 文件增长提供，适配器仍判 PASS；登记为**已接受观察项**（不改变 PASS 结论）。
