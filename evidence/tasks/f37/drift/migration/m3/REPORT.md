# f37 漂移修复 · M3 准备叶 · 报告（2026-11-12）

> **人类裁决（逐字）**：「**删除 FIXATION、删除 @v2、F701 五份固定文档就地各加机械头、不建 @v3**」；并裁定：「**FIXATION 是 F701 spec 自带的冻结记录，但『禁止就地修改 + 新版本目录』是 FIXATION 自扩纪律；人类裁定铲掉 FIXATION、就地加头、删除 @v2。**」

- 本叶只做准备与 `.eureka/specs/` 草稿同步；**`.eureka/.anchors/**` 的删除与就地加头由 Homura 另派执行**。
- 本叶未跑 dev/live，未写 `public/**`、`.eureka/agents|rules|skills/**`、`modules/**`、cherry、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`。

---

## 一、守恒新算（目标态）

| 项 | 数 | 口径 |
|---|---:|---|
| header 载体 | **135** | 86（new_standard）+ 44（h14）+ **5（F701 固定文档就地加头）** |
| archive 豁免 | **87** | 86（archive/anchors/legacy）+ 1（h05 draft） |
| retired | **0** | `@v2` 已删除；`RETIRED_CARRIERS` 空 |
| **总载体** | **222** | **135 + 87 + 0** |

- 迁移前（@v2 删除后）= **217** = 86(legacy) + 86(new_standard) + 44(h14) + 1(h05)；目标 = 217 + 5（F701 就地新增 header）。
- **原口径 `219 = 131 + 87 + 1`、`131 = 86 + 44 + 1(@v3)`、`retired = 1(@v2)` 已在四锚中以「已被人类裁决替换」保留，不作验收值。**

---

## 二、五份 header payload

目录：`test_reports/f37/drift/migration/m3/`

| 文件 | payload | claim id | claim_type | asserted_status | body_hash |
|---|---|---|---|---|---|
| spec.md | `spec.md.anchor-header.json` | `F701.eureka-prokaryon.doc.spec` | evidence | 未闭合 | `sha256:92834b32…fe7b` |
| topology.md | `topology.md.anchor-header.json` | `F701.eureka-prokaryon.doc.topology` | evidence | 未闭合 | `sha256:5a0172bf…4936` |
| tasks.md | `tasks.md.anchor-header.json` | `F701.eureka-prokaryon.doc.tasks` | evidence | 未闭合 | `sha256:52087589…8ae` |
| checklist.md | `checklist.md.anchor-header.json` | `F701.eureka-prokaryon.doc.checklist` | evidence | 未闭合 | `sha256:e614c368…b90b` |
| note.md | `note.md.anchor-header.json` | `F701.eureka-prokaryon.doc.note` | custom | 未闭合 | `sha256:14bcc422…8b01` |

- 共同字段：`schema=anchor-header/v1`、`scope=s5`、`subject.kind=document`（`id` 指向对应固定文档）、`generation=1`、`supersedes=null`、`provenance=declared`、`authority.kind=none`（**未宣称任何逐文档认证**；F701 仍 `未闭合`）、`valid_until.dependency = body_hash`。
- `evidence` 两项（真实哈希、均非 `.anchors/`，规避 L-08 自指）：
  1. `.trae/specs/F701_eureka-prokaryon/GN004_F701_R7_SUMMARY.md`（`sha256:0bc99fae…f5be`）
  2. 对应 `.eureka/specs/F701_eureka-prokaryon/<doc>`（草稿真实哈希）

---

## 三、逐文件 before / after / 位置

| 文件 | before sha256（现状） | after sha256（预测，CRLF 就地插入） | body_hash（剔头后实算） |
|---|---|---|---|
| spec.md | `sha256:c33a31ca…7976` | `sha256:e721d81c…468e` | `sha256:92834b32…fe7b` |
| topology.md | `sha256:f39cfbcf…4135` | `sha256:10ec3e43…be97` | `sha256:5a0172bf…4936` |
| tasks.md | `sha256:69beb684…8192` | `sha256:fb9e1fcf…405b` | `sha256:52087589…8ae` |
| checklist.md | `sha256:9d7dd8d2…460b` | `sha256:37b91372…b52c` | `sha256:e614c368…b90b` |
| note.md | `sha256:1369aa39…23aa` | `sha256:7bafc0e9…aec` | `sha256:14bcc422…8b01` |

- **header 位置**：H1 在第 1 行；` ```anchor-header ` 开 fence 在第 2 行（H1 后、正文前）；五份文档现状均无任何既有 ` ```anchor ` / ` ```anchor-header ` 块（grep = 0）。
- **after 为预测值**：等于「按 payload 的 `json.dumps(indent=2)` + 文件 EOL（CRLF，实测 `lf_only=0`）插在 H1 之后、不改任何非块行」的精确模拟。若 Homura 的格式化/换行不同，`after raw sha256` 会变，但 **`body_hash` 必须仍等于上表值**（迁移不变式 I-MIG-1）。
- **body_hash 复算**：5/5 相等（`simulation.json` 的 `all_body_hash_preserved=true`）。

---

## 四、红先证 / 器械自检

`red_first.json`（两跑制）全部通过：

| 案 | 动作 | 结果 | 判 |
|---|---|---|---|
| RED-A | 删除 `claims[0].asserted_at` | schema errors = 1 | 能红 |
| GREEN-A | 未改动 payload | schema errors = 0 | 正例过 |
| RED-B | 正文（块外）追加 1 行 | `AH-BODYHASH` block=1，verdict FAIL | 能红 |
| GREEN-B | 五份模拟文档过 `anchor_validate --carrier header` | verdict PASS / files=5 / claims=5 / violations=0 / block=0 / hash_recomputations=10 | 正例过 |

- **器械自检**：实际读取 5 份固定文档（字节数 / CRLF 计数见 `hashes.json`）；模拟 5 份 header 均 `position_ok=true`；`anchor_validate` 实际执行并输出 `verdict=PASS`。
- **草稿残留自检**：`fixation_grep.json` → `unexplained_residual = 0`（其余命中均在「已按人类裁决移除」说明行内）。

---

## 五、`.eureka/specs/` 草稿同步（仅 CP0/CP0b 引用 + 追加说明）

| 文件 / 位置 | 改动 |
|---|---|
| `checklist.md` CP0 行 | 证据 `FIXATION.md` → 「五份固定文档顶部 `anchor-header`（F701@inplace）」 |
| `checklist.md` CP0b 行 | 证据 `FIXATION.md`（五件 SHA256）→ 「五份固定文档顶部 `anchor-header`（F701@inplace）；原 `FIXATION.md` 已按人类裁决移除」 |
| `note.md` §15.1 第 3 步 | 固定引用 → 就地 `anchor-header`（F701@inplace） |
| `note.md` §15.3 CP0b 行 | `FIXATION.md` → 就地 `anchor-header`（F701@inplace） |
| `note.md` §16.4 四锚行 | `待换代（Gen3）` → 就地 `anchor-header`（F701@inplace；原记录随 FIXATION 已移除） |
| `checklist.md` EOF | 追加 §三十四「M3 机械头就地」说明 |
| `note.md` EOF | 追加 §十七「M3 机械头就地」说明 |

- **未改**任何判据、三值、判决（F701 仍 `未闭合`）。

---

## 六、Homura 执行清单（`.eureka/.anchors/**`）

1. 对以下五份文档，在 **H1 之后、正文之前**就地插入 payload 的 `anchor-header` 块（` ```anchor-header ` + `json.dumps(payload, ensure_ascii=False, indent=2)` + ` ``` `），**行尾匹配文件现状（CRLF）**，**不改任何非块行**：
   - `spec.md` / `topology.md` / `tasks.md` / `checklist.md` / `note.md`（`.eureka/.anchors/specs/F701_eureka-prokaryon/`）。
2. **删除** `.eureka/.anchors/specs/F701_eureka-prokaryon/FIXATION.md`。
3. **删除** `.eureka/.anchors/specs/F701_eureka-prokaryon@v2/`（整个目录）。
4. **校验**（唯一入口语义；本批为单次只读校验）：
   ```powershell
   python "D:\eureka_agent\modules\模块13_Homura-s-gun锚点契约\validators\anchor_validate.py" `
     "D:\eureka_agent\.eureka\.anchors\specs\F701_eureka-prokaryon" `
     --carrier header --repo-root "D:/eureka_agent" --hash-scope all `
     --json-out "D:\eureka_agent\test_reports\f37\drift\migration\m3\homura_validate_result.json"
   ```
   期望：`verdict=PASS`、`files=5`、`claims=5`、`block=0`、`AH-*` 主码为 0。
5. 复核：五份 `body_hash` 等于本报告第三节值；`after raw sha256` 若与预测一致即为精确复现。
6. **不要**改 `.eureka/specs/**`（草稿已由本叶同步；Homura 只读）。

---

## 七、本叶实际写过的路径

- `.trae/specs/f37-drift-repair/spec.md`（append-only v4 校正）
- `.trae/specs/f37-drift-repair/checklist.md`（append-only v4 校正）
- `.trae/specs/f37-drift-repair/tasks.md`（append-only v4 校正）
- `.trae/specs/f37-drift-repair/topology.md`（append-only v4 校正：DAG/写面/门/停止条件中的 `@v3` 与 `219` 口径）
- `.eureka/specs/F701_eureka-prokaryon/checklist.md`（CP0/CP0b 引用 + §三十四说明）
- `.eureka/specs/F701_eureka-prokaryon/note.md`（§15.1/§15.3/§16.4 引用 + §十七说明）
- `test_reports/f37/drift/migration/m3/**`（payload、脚本、证据、模拟件、本报告）

**未写**：`.eureka/.anchors/**`、`public/**`、`.eureka/agents|rules|skills/**`、`modules/**`、`cherry-studio-v1.9/**`、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`。
