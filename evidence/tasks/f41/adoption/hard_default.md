# `hard` 作为 F41 执行者标准配方默认 —— 落法 / 边界 / 协调 / 回退

> **性质**：WP-2.3（G-D 叶）交付物。本文是**默认值提议 + 跨组协调契约 + 验收判据**；**不是** `.trae/documents/` 变更档（不在本叶写面，由 G-D lead 合并时按 rules-6 补）。
> **本组写面边界（硬）**：本组只写 `test_reports/f41/adoption/**`；**未修改** `test_entry_adapter.py`（G-A 单写面）、**未修改** `.opencode/**`（G-B / G-C 写面）、**未修改** `AGENTS.md`。
> **上游**：`spec.md` FC9 / §八（`hard` 误拦回退）、`tasks.md` WP-2.3、`checklist.md` H-GATE-5、`ledger_schema.md §二-5`、`_harness/README.md §9.5`。
> **本组产出**：`reconcile.py` / `ledger_wp23.jsonl` / `escape_grep.txt` / `manifests/negative/*` / `evidence/hard_H-C1..H-C3/**`。

---

## 一、结论（一句话）

**`hard` 的默认地位落在「执行者调用约定 / 文档 / 账本」三层，不落在适配器内置默认。**
适配器 `--mdlt-gate` 的内置默认**保持 `off`**；F41 执行者标准配方**必须显式成对给出** `--mdlt-gate hard` **与** `--manifest <recipe manifest>`。

> 成对是硬要求：`hard` 在**没有 `--manifest`** 时对每一个 case 都返回 `BLOCKED(manifest_missing)`（本组 H-C1 已实证）。只改其中一半 = 把全部 MDLT 变成不可执行。

---

## 二、「默认值」到底改在哪三处（改文档与约定，不改代码）

| # | 层 | 落点 | 改什么 | owner | 本组状态 |
|---|---|---|---|---|---|
| D1 | **文档级默认** | `.opencode/skills/mdlt-machinery/references/runbook.md` | 新增「标准调用头」块（见 §二-1），并**不得**出现 `--mdlt-gate off` 作为推荐写法 | G-B（WP-1.2） | 本组**只给文本**，未落 |
| D2 | **调用约定级默认** | `.opencode/skills/mdlt-machinery/SKILL.md` | 执行命令模板里 `--mdlt-gate hard --manifest …` 成对出现；`off` 只能出现在「紧急止血 / 兼容」说明里 | G-B（WP-1.3） | 本组**只给文本**，未落 |
| D3 | **常驻规则级指针** | `.opencode/rules/rules-MDLT.md` §二 | **≤1 短句**：「执行者标准配方默认 `hard`（须与 `--manifest` 成对）；适配器内置默认 `off` 为 F41 前兼容档」 | G-C（WP-1.4） | 本组**只给文本**，未落（**体量受限**，见 §二-3） |
| D4 | **账本级默认** | `test_reports/f41/adoption/ledger_schema.md`（已冻结）+ `ledger*.jsonl` | **不改 schema**；`gate_mode` 行值对 F41 标准配方记 `hard`，回退时新行记 `warn` | G-D lead | 本组已按此写 `ledger_wp23.jsonl`（`gate_mode="hard"`） |
| — | **适配器内置默认** | `test_reports/_harness/test_entry_adapter.py:1646` `default="off"` | **不改**（理由见 §三） | G-A | 本组**禁写**，零改动 |

### 二-1 · 标准调用头（D1 的文本，可直接粘贴）

```text
python test_reports/_harness/test_entry_adapter.py \
  --mdlt-gate hard \
  --manifest .opencode/skills/mdlt-machinery/references/manifests/<recipe_id>.md \
  --script <probe.py> --case-id <ID> \
  --evidence-dir test_reports/<area>/<run-scoped-dir> \
  --case-timeout-s 120 --whole-timeout-s 120
```

配套两行**必须同屏**：

```text
off   = 仅紧急止血 / F41 前遗留脚本兼容（显式声明，不是默认）
warn  = hard 的已登记回退档（误拦率 >5% 时启用，见 spec.md §八）
```

### 二-2 · D1 / D2 验收（可复算，落地后由 G-B 执行）

```powershell
# (a) runbook 不得把 off 写成默认/推荐
Select-String -Path .opencode\skills\mdlt-machinery\references\runbook.md -Pattern '--mdlt-gate off'
# 期望 0（若出现，必须同行含 "emergency" / "legacy"）

# (b) runbook 必须出现成对调用头
Select-String -Path .opencode\skills\mdlt-machinery\references\runbook.md -Pattern '--mdlt-gate hard'
# 期望 >=1
Select-String -Path .opencode\skills\mdlt-machinery\references\runbook.md -Pattern '--manifest '
# 期望 >=1

# (c) SKILL.md 同上
Select-String -Path .opencode\skills\mdlt-machinery\SKILL.md -Pattern '--mdlt-gate hard'
# 期望 >=1
```

### 二-3 · D3 体量约束（先算再写）

`rules-MDLT.md` 当前 **7,590 B / 38 行**（硬限 ≤8,192 B / ≤120 行）→ **剩余 ≈602 B**。
**建议**：D3 只加 1 句（约 55–70 B），不得把调用头全文塞进常驻规则（细则在 runbook → `J2` 单一真相源）。

---

## 三、为什么不改适配器内置默认（`off` → `hard`）

1. **`off` 是 F41 前兼容选择，不是疏忽。** `README §9.5` 把三档语义冻结为 `off`（默认，与 F41 前行为一致）/ `warn` / `hard`；`FC1` 要求「旧案零行为变化」。改内置默认 = 静默改写全部存量脚本的语义。
2. **单写面纪律。** 适配器由 G-A 持有（`test_reports/_harness/**`）；本组授权写面是 `test_reports/f41/adoption/**`，**改适配器即越界**。
3. **语义层级不对。** 适配器默认是「对所有执行者生效的产品行为」，应由 G-A 提案 + 人类裁决；采纳组不能在自己的 WP 里顺手改。
4. **回退成本。** `hard` 误拦率 >5% 时（`spec.md §八`），改执行者约定只需改一行文本、账本新增 warn 行；改内置默认则要回滚代码 + README + 自测期望（S14–S17）+ 基线，且期间所有在飞支线同时受影响。
5. **逃生口可辨识性。** 内置默认留 `off`，才能区分「有人**显式**关闭闸门」（可审计、可追责）与「没人配置」（默认值）。全员 hard 之后，这个区分消失。
6. **闸门可测性。** `off` 保留是 `--self-test` S1–S13 与新用例的对照基线；改默认会让「不带 gate 参数」的行为漂移，自测语义跟着漂。

---

## 四、与 G-A 的协调点（C1–C4，需 G-D lead 转发）

| # | 协调项 | 内容 | 本组已提供 |
|---|---|---|---|
| **C1** | 拒绝面稳定性 | `hard` 的三类 preflight 拒绝 `manifest_missing` / `recipe_unknown` / `manifest_invalid` **exit 2、不 spawn**，G-A 不得静默改原因串或退出码 | 3 案实证（`evidence/hard_H-C1..H-C3`）：`exit_code=null`、`wall_actual=0.0`、`cmd.json.pid=null`、`stdout.log=0B` |
| **C2** | 若未来提升内置默认 | 须由 G-A 发版，并同步 `README §9.5`、自测 S14–S17 期望、「如何显式 off」说明；本组 3 案可直接作回归样本 | 3 案证据目录 + `ledger_wp23.jsonl` |
| **C3** | 文档文本归属 | 标准调用头（§二-1）由 G-B 落 runbook / SKILL；本组只交付文本与验收 grep，不写 `.opencode/**` | 本文 §二-1 / §二-2 |
| **C4** | 账本语义 | `gate_mode` 是**行为基线**字段：hard 行与 warn 回退行都按实记；append-only，不改旧行 | `ledger_wp23.jsonl` 3 行（`gate_mode="hard"`） |

---

## 五、回退（`hard` → `warn`）

**触发**（任一）：误拦率 >5%（`spec.md §八`）；任一合法案被判 `BLOCKED(manifest_*)` 且 manifest 实际合格；G-A 拒绝面语义变更未通告。

**动作**（按顺序，全部可逆、不碰代码）：

1. 执行者约定改回 `--mdlt-gate warn`（**文档先行**：runbook / SKILL 的调用头，由 G-B 执行）。
2. 账本**新增**行 `gate_mode="warn"`；hard 旧行保留（append-only）。
3. `test_entry_adapter.py` **零改动**；`off` 不作为回退档（只作紧急止血）。
4. 留痕：`.trae/documents/` 变更档（owner：G-D lead / G-B，按 rules-6 命名）。

**回退后 FC9 的口径**：FC9（`hard` 逃逸 = 0）**不得**在 warn 期被宣称成立；warn 期只结 FC8（命中率 / 齐全率）。账本里 hard 行与 warn 行必须能按 `phase` + `gate_mode` 分开复算。

---

## 六、复算入口

```powershell
python test_reports/f41/adoption/reconcile.py --phase WP-2.3   # escape_count 必须 0
Select-String -Path test_reports\f41\adoption\ledger_wp23.jsonl -Pattern '"gate_mode": "hard"'   # 3
```

---

## 七、三值状态

- **本文（hard 默认落法）** = `已闭合`（提议 + 文本 + 验收判据齐）。
- **D1 / D2 / D3 落地** = `未闭合`（owner 非本组；未落即不得宣称「hard 已是项目默认」）。
- **适配器内置默认变更** = `当前不可判定`（不在本组权限内，属 G-A + 人类裁决）。

---

## 八、交接（三段，强制）

**(1) 工程过程**：读 `README §9.5` / `rules-MDLT §二` / `ledger_schema` → 3 个 hard 负例实跑并取证（含未 spawn 证据）→ 复算逃逸 = 0 → 反推「默认应该落在哪一层」→ 划出三处文档/约定落点与一处禁区（适配器内置默认）→ 写协调点与回退。

**(2) 交接状态**：本文 `已闭合`；D1/D2/D3 落地 `未闭合`（待 G-B / G-C）；适配器零改动。

**(3) 最终结果**：标准调用头文本 1 份、验收 grep 3 条、协调项 4 条、回退路径 4 步；未修改任何 `.opencode/**` / `_harness/**` / `AGENTS.md`。
