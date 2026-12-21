# Batch B · legacy S2 锚点（86 篇）证据 hash 对齐报告

> 组级包：anchor-alignment ｜ 组：B ｜ Homura task_id：`ses_e0811648affe3sukrL5P0QEMyP`
> 写面：仅 8 篇文档顶部 anchor-header 内的 `claims[0].evidence[0].hash`。

---

## 一、概况

| 项 | 值 |
|---|---|
| 文件数 | 86（`test_reports/f37/hsg/new_standard/documents/*.md`） |
| claims | 86（每篇 1 claim） |
| 改动文件 | 8（S2_步1..8） |
| 未改动文件 | 78 |
| 改动字段总数 | 8 |
| status | 86 篇全部 `archived`（改动前后保持） |
| generation / provenance | `generation=2` / `provenance=legacy`（未动） |

---

## 二、基线（改前）

`files=86 claims=86 violations=8 block=8 warn=0 verdict=FAIL`，规则 `L-03`（evidence hash mismatch），pointer 均为 `/claims/0/evidence/0/hash`，涉及 S2_步1..8。

---

## 三、改动清单（8 条，全部为 `claims[0].evidence[0].hash`；ref = 根 `.anchors/S2_步N.json`）

| # | 文件 | old | new（= computed） |
|---|---|---|---|
| 1 | `S2_步1.md` | `sha256:53582bb7d386185dfc48e79e7e66c869dce029dbd1ab79ead5860908923c17db` | `sha256:5313ea5f0b7707a5c8d6a6466f2814ea68e531e097db7b7d0f069338c30c3817` |
| 2 | `S2_步2.md` | `sha256:4b24ad72f5e2a56b6e3bd503788ab432ad0c3368e7881b78d4cf330bb9a09dfe` | `sha256:78ff7a01e14599010283d30259755df3029370454c556301227d1a1a0ab5acd5` |
| 3 | `S2_步3.md` | `sha256:291a2e9ef4808216452ec0e05d7affec5a78f296280e961e1307c82e4cb4a03c` | `sha256:cdfa8c03f4dde7071391d494931506f362174e06a78a7fe4b1ec15879d08c972` |
| 4 | `S2_步4.md` | `sha256:5bcdbf904308f68b07c9ecfebd2e20226dac036c8615f7eaf106138be937b509` | `sha256:18cfdfbb1480b44efa511fdfcd16caf302181fbb8f1e90038ff3d369f162d4fb` |
| 5 | `S2_步5.md` | `sha256:782e8b629773adc9d55c55973b69d04257e4f5b64e69c6090ed88a1157f5c49c` | `sha256:6f6670d8d40b437f3947354282f9b76887457ab4750afda71fcd4c3dbc451216` |
| 6 | `S2_步6.md` | `sha256:a336bee198bff00ebcdf55c36ad281c5fa91fddc0cf6ff0ab620a66942f4a697` | `sha256:f3cc8d0a5edc34c59389e41a139d3a8b1b5ab9f1c326916dcf152f089856ec2b` |
| 7 | `S2_步7.md` | `sha256:1a21aa3f461a712192c7a6984a6e9c50cefca5f78b86ca3171ec08abb8261dc6` | `sha256:68e6314f3226bfd37929923ee292770341080ad172d3bca78fbaaeca833c8f9b` |
| 8 | `S2_步8.md` | `sha256:eb4c808f977414b9cfa1fa67ca864c7a39cd7e2472dd0ac278172df8c4eb38de` | `sha256:450e4ea25a1ae58633de838951453fd6e0d70461aeaad5bc81f7ecacb3191e92` |

8 条 `computed == new`（见 `DIFF_SUMMARY.txt` / `HASH_B_post.json`）。全部保持 `status=archived`。

---

## 四、未改动（78 篇）

其余 78 篇（含 `S2.md` / `S2_ 步1.md`（空格变体）/ `S2_probe.md` / `S2_步9.md` 等）基线即无 violation，零改动。完整 78 条路径见 `CHANGES.json` 的 `unchanged` 段。

---

## 五、body_hash

8 篇改动文件 **body_hash 8/8 未变**（只改 header 内 `evidence[0].hash`，正文与 body 未动）。78 篇未改动文件 body_hash 当然不变。

---

## 六、mtime 证据

仅这 8 篇 mtime 为 2026-11-20T15:57:58 – 15:58:03（S2_步1 → S2_步8 逐一）；其余 78 篇无本次改动痕迹。

---

## 七、validator 前后

| 阶段 | files | claims | violations | block | warn | hash_recomputations | verdict |
|---|---:|---:|---:|---:|---:|---:|---|
| 改前（B_baseline） | 86 | 86 | 8 | 8 | 0 | 86 | **FAIL** |
| 改后（B_post） | 86 | 86 | 0 | 0 | 0 | 86 | **PASS** |

改后 `notes=86`：L-06（`supersedes` 目标不在本批 → not judged），**非 warn、不阻断**。

---

## 八、根因

8 个 ref（根 `.anchors/S2_步N.json`）**均存在**：

- `S2_步1..5.json` mtime = 2026-11-19T06:02（重写）
- `S2_步6..8.json` mtime = 2026-11-03

均晚于文档 `asserted_at = 2026-10-30T09:40:27+08:00` → **as-of 陈旧（stale as-of）**，**非文件缺失**。对照 `S2_步9.json` mtime 2026-10-15 与声明仍一致（未漂移），故不在本次改动范围。

---

## 九、残余（本组必须上报、未就地改）

1. **正文与 header 已不一致（重要）**：8 篇正文各有 3 处旧 hash 残留（约 L60 元信息、L80 证据来源、L82 valid_until 引用）。本次只改 header，正文未动以免改 body_hash → 需另开「正文同步 + body_hash 重算」变更。
2. **`valid_until.dependency` 故意保留旧值 ×8**：按「只改 evidence.hash」纪律未动；validator 不校验其一致性（仅 L-05 存在性），属语义残余，建议随 H-14f 类刷新一并处理。
3. **legacy 既有形态**：8 篇（及 S2_步9）`supersedes` = 自身 claim id（规范禁止形态，legacy 导入遗留）；正文 L64 写 generation `1`/null，header 实为 `2`/`legacy.S2:-N`。未改。

---

## 十、三段交接

- **(1) 工程过程**：读 HASH_B_pre/post、DIFF_SUMMARY、MTIMES → 确认 8 处差异且仅 evidence[0].hash → 由 Homura 子会话（`ses_e0811648affe3sukrL5P0QEMyP`）改 8 字段 → 复跑 validator。
- **(2) 交接状态**：**已闭合**（B 组范围内）。B validator PASS、block=0。
- **(3) 最终结果**：8 字段对齐、78 篇零改动、8 篇 body_hash 未变、archived 保持；残余 3 条已上报。本组为组级对齐，不构成 F37 全局闭合。
