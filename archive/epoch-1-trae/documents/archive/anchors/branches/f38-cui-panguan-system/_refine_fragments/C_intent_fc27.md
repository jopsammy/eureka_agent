# C · 意图漂移 / FC27 抗灾不变量 · 严格 Patch 清单

> **用途**：GL-FIX-FULL 合并用。**本文件只给 patch，不直接改既有 spec 本体**；由 GL 按“合并顺序”应用到目标文件。
> **依据**：人类 2026-11-04 追加裁决（`20261103_模块14_WP2_root后端决策说明.md §21.6/§21.7`）：全方位修完、不收敛范围；意图 HARD 须含 FC27。
> **配套方案**：`18A_意图与FC27修复方案.md`（FC27 完整定义、假吸收修正、core 下移、分阶段表、case 计划）。
> **纪律**：只写本文件与 18A；不写 `modules/**`、`test_reports/**`、`opencode/**`、`public/**`、`.eureka/**`、`.trae/documents/**`；不调用 `question`；不 kill；不重启共享核 4096 / 桥 8770；**不宣称 V1.1 闭合/通过**。
> **三值**：FC27 = `未闭合`；WP14/T7.14 = 未开始；RTO/SA = `[未实测]`。

---

## 〇、Patch 使用说明

1. **按 P-C-01 → P-C-52 顺序应用**；同一文件内按节从上到下。
2. 每个 patch 的“旧片段”是**当前文件中的可检索引文**（长行可能节选，但保留唯一锚点）。若 `oldString` 在目标文件中找不到或不唯一，**停止并回报 GL**，不得凭记忆改写。
3. 所有“新片段”均为**完整可粘贴文本**；表格行内不要额外加空行。
4. 合并后逐条跑“oracle”列的静态 grep/计数；任一不成立 ⇒ 该 patch 未合流。
5. **不删除旧 FC 行**；FC5/FC8 只改“状态/新承载”，保留原判据摘要与旧证据说明。
6. 本清单**不代 GN-004 裁决**；合并后仍须独立 T1'/T3。

### 0.1 合并顺序

```text
_contract P-C-01..08
  → 14 P-C-22..35
  → spec P-C-09..14
  → checklist P-C-15..21
  → 06 P-C-36..37
  → 12 P-C-38..40
  → topology P-C-41
  → tasks P-C-42..47
  → 18 P-C-48..52
```

### 0.2 全局静态验收（合并后）

```bash
# 1) FC27 在关键文件均出现
grep -R "FC27" _contract.md spec.md checklist.md 14_统一底座_验证与红队.md topology.md tasks.md 18_意图漂移与过度建设审查.md 18A_意图与FC27修复方案.md

# 2) 禁止“完整吸收”过宽表述（FC5/FC8 已改部分吸收）
grep -R "已被 FC19+FC20 完整吸收\|FC5 | \*\*已被新 FC 吸收\*\*\|FC8 | \*\*已被新 FC 吸收\*\*" _contract.md 14_统一底座_验证与红队.md

# 3) core 无宿主五时点专名（执行期）
grep -R "geass_start\|homura_start\|gn004_start" cui/core || true

# 4) FC27 ↔ WP14 ↔ T7.14 双向覆盖
grep -n "FC27.*WP14\|WP14.*FC27\|T7.14" _contract.md spec.md checklist.md topology.md tasks.md 14_统一底座_验证与红队.md
```

---

## 一、`_contract.md`

### P-C-01 · `_contract.md` · §1 任务标识表

- **目标文件**：`D:\eureka_agent\.trae\specs\f38-cui-panguan-system\_contract.md`
- **节/锚**：`## §1 任务标识与定位` 表末“三值状态（初始）”行。
- **旧片段（引文）**：

```markdown
| 三值状态（初始） | **未闭合** |
```

- **新片段（完整可粘贴）**：

```markdown
| **第一性目标** | **灾难安全网**：灾难时可止损、可审计、可恢复；平台/IDE/开源是支撑而非替代。**`FC19–FC26` 全绿 = 平台机制正确 ≠ CUI 抗灾达成；抗灾达成须 `FC27` + 人类 `[V]`。** |
| 三值状态（初始） | **未闭合**；FC27 = `未闭合`；RTO/SA 未重测前标 `[未实测]` |
```

- **理由**：把 CUI 的第一性目标固定在组级契约入口；避免“平台全绿 = 抗灾达成”的误读。
- **oracle**：`grep -c "第一性目标" _contract.md == 1`；`grep "FC19–FC26.*FC27" _contract.md` 命中。

---

### P-C-02 · `_contract.md` · §14.3 新 FC 表

- **节/锚**：`### 14.3 新 FC ←→ 新 WP` 表，FC26 行之后。
- **旧片段（引文）**：

```markdown
| **FC26** | **迁移映射**：旧 WP1/WP2/WP3 全文件 KEEP/REFACTOR/RETIRE + 旧测试保持绿 + 旧证据只作迁移输入 + 冲突 M1–M10 逐条消解 | **WP12** | `11 §9` + `12 §7` + `evidence/cui/migration/{mapping,legacy_tests}.json` |
```

- **新片段（完整可粘贴）**：

```markdown
| **FC26** | **迁移映射**：旧 WP1/WP2/WP3 全文件 KEEP/REFACTOR/RETIRE + 旧测试保持绿 + 旧证据只作迁移输入 + 冲突 M1–M10 逐条消解 | **WP12** | `11 §9` + `12 §7` + `evidence/cui/migration/{mapping,legacy_tests}.json` |
| **FC27** | **抗灾不变量**：RTO（`rto_k=7` 单路径 p95≤10ms；Δ=100 整断面 p50≤500ms）、SA（`R(D)=a/D+b` 复算 + 最终 root 实测）、稀疏恢复（目标 MD5 复原 + 邻域/排除面 MD5 不变 + 只回滚 affected）、事件保真（工具写 ≥99.9% + bash 恒 partial）、五时点/coverage 灾难可达性（protected/unprotected 可解释 + 三值不假 complete） | **WP14** | `evidence/cui_anti_disaster/{rto,sa,sparse_recovery,event_fidelity,five_timepoint_coverage}.json` + `index.json` |
```

- **理由**：FC27 单点定义；与 FC19–FC26 并列，不替代。
- **oracle**：`grep -c "FC27" _contract.md >= 2`；FC27 行含 `WP14` 与 `cui_anti_disaster`。

---

### P-C-03 · `_contract.md` · §14.3 新 WP 定义

- **节/锚**：`**新 WP 定义**：...` 行。
- **旧片段（引文）**：

```markdown
**新 WP 定义**：`WP7 统一底座核心与端口` · `WP8 分层 root 与存储` · `WP9 双适配器` · `WP10 Python+Rust+回退` · `WP11 IDE 时间线` · `WP12 开源解耦+迁移` · `WP13 验证/红队新攻击面+双通道`。
```

- **新片段（完整可粘贴）**：

```markdown
**新 WP 定义**：`WP7 统一底座核心与端口` · `WP8 分层 root 与存储` · `WP9 双适配器` · `WP10 Python+Rust+回退` · `WP11 IDE 时间线` · `WP12 开源解耦+迁移` · `WP13 验证/红队新攻击面+双通道` · **`WP14 抗灾不变量`**。
```

- **理由**：WP14 单点登记。
- **oracle**：`grep "WP14 抗灾不变量" _contract.md` 命中。

---

### P-C-04 · `_contract.md` · §14.3 双向覆盖

- **节/锚**：`**双向覆盖（无漏无余）**：...` 行。
- **旧片段（引文）**：

```markdown
**双向覆盖（无漏无余）**：FC19→WP8；FC20→WP7；FC21→WP9；FC22→WP10；FC23→WP11；FC24→WP12；FC25→WP13；FC26→WP12。反向：WP7→FC20；WP8→FC19；WP9→FC21；WP10→FC22；WP11→FC23；WP12→FC24+FC26；WP13→FC25。
```

- **新片段（完整可粘贴）**：

```markdown
**双向覆盖（无漏无余）**：FC19→WP8；FC20→WP7；FC21→WP9；FC22→WP10；FC23→WP11；FC24→WP12；FC25→WP13；FC26→WP12；**FC27→WP14**。反向：WP7→FC20；WP8→FC19；WP9→FC21；WP10→FC22；WP11→FC23；WP12→FC24+FC26；WP13→FC25；**WP14→FC27**。
```

- **理由**：FC27/WP14 双向覆盖，避免“有 FC 无 WP”或“有 WP 无 FC”。
- **oracle**：`grep "FC27→WP14" _contract.md` 与 `grep "WP14→FC27" _contract.md` 均命中。

---

### P-C-05 · `_contract.md` · §14.4 旧 FC 吸收映射（FC5）

- **节/锚**：`### 14.4 旧 FC 吸收映射` 表 FC5 行。
- **旧片段（引文）**：

```markdown
| FC5 | **已被新 FC 吸收** | FC20 + FC21 |
```

- **新片段（完整可粘贴）**：

```markdown
| FC5 | **部分吸收（抗灾面未吸收）** | FC20 + FC21（机制）；**FC27-C/FC27-D/FC27-E（稀疏恢复/事件保真/五时点灾难可达性）** |
```

- **理由**：FC5 的“只回滚受影响路径 + 邻域 MD5”并未被 FC20/FC21 承载；显式指向 FC27。
- **oracle**：`grep "FC5 | \*\*部分吸收" _contract.md` 命中；FC5 行含 `FC27-C`。

---

### P-C-06 · `_contract.md` · §14.4 旧 FC 吸收映射（FC8）

- **节/锚**：`### 14.4 旧 FC 吸收映射` 表 FC8 行。
- **旧片段（引文）**：

```markdown
| FC8 | **已被新 FC 吸收** | FC19 + FC20 |
```

- **新片段（完整可粘贴）**：

```markdown
| FC8 | **部分吸收（SA 未吸收）** | FC19（root/计数）+ FC20（参数化接口）；**FC27-B（SA/R(D) 实测）** |
```

- **理由**：FC19/FC20 不含 SA；SA/R(D) 显式指向 FC27-B。
- **oracle**：`grep "FC8 | \*\*部分吸收" _contract.md` 命中；FC8 行含 `FC27-B`。

---

### P-C-07 · `_contract.md` · §14.4 表后注记

- **节/锚**：`### 14.4` 表后第一条 `- FC1–FC4、FC11–FC14 **原语义不变**；...` 之前插入。
- **旧片段（引文）**：

```markdown
- FC1–FC4、FC11–FC14 **原语义不变**；FC15–FC18 **保留并扩展**（FC15 的 `06` 新增 `§U`；FC16 的 `04` 新增 §10；FC17 的 `topology` 新增 §十七；FC18 由 `15_GN004_READINESS.md` 承载）。
```

- **新片段（完整可粘贴）**：

```markdown
- **FC5/FC8 为“部分吸收”**：机制面 → FC20+FC21 / FC19+FC20；抗灾面 → FC27-C/D/E / FC27-B。**禁止再写“已被 FC19+FC20 完整吸收”**；旧 FC 行与旧证据保留。
- FC1–FC4、FC11–FC14 **原语义不变**；FC15–FC18 **保留并扩展**（FC15 的 `06` 新增 `§U`；FC16 的 `04` 新增 §10；FC17 的 `topology` 新增 §十七；FC18 由 `15_GN004_READINESS.md` 承载）。
```

- **理由**：把“禁止完整吸收”写成组级纪律，防止后续回退。
- **oracle**：`grep "禁止再写.*完整吸收" _contract.md` 命中。

---

### P-C-08 · `_contract.md` · §14.8 三值

- **节/锚**：`### 14.8 三值` 唯一 bullet。
- **旧片段（引文）**：

```markdown
- 本节 = **未闭合**；WP7–WP13 未开始；GN-004 T1' 未执行 ⇒ 独立审查 **当前不可判定**；不得把「文档齐备」写成「已闭合」。
```

- **新片段（完整可粘贴）**：

```markdown
- 本节 = **未闭合**；WP7–WP14 未开始；**FC27 = `未闭合`（RTO/SA = `[未实测]`）**；GN-004 T1' 未执行 ⇒ 独立审查 **当前不可判定**；不得把「文档齐备」写成「已闭合」。
```

- **理由**：三值覆盖新 WP/FC；诚实标注未实测。
- **oracle**：`grep "WP7–WP14" _contract.md` 与 `grep "RTO/SA = \`\[未实测\]\`" _contract.md` 命中。

---

## 二、`spec.md`

### P-C-09 · `spec.md` · §1.1 目的

- **节/锚**：`### 1.1 目的` 段末（“见 §十六。”之后）。
- **旧片段（引文）**：

```markdown
（2026-11-04 裁决后：本段为历史设计意图；活性架构 = 统一底座 `cui.core` + 双适配，见 §十六。）
```

- **新片段（完整可粘贴）**：

```markdown
（2026-11-04 裁决后：本段为历史设计意图；活性架构 = 统一底座 `cui.core` + 双适配，见 §十六。）

> **抗灾靶心（2026-11-04 人类裁决）**：CUI 的 first-class 目标是**灾难安全网**——灾难时可止损、可审计、可恢复；平台/IDE/开源是支撑而非替代。**`FC19–FC26` 全绿 = 平台机制正确 ≠ CUI 抗灾达成；抗灾达成须 `FC27` + 人类 `[V]`。**
```

- **理由**：第一性目标回归；与 `_contract §1` 同句。
- **oracle**：`grep "抗灾靶心" spec.md` 命中；句子与 `_contract` 逐字一致（grep 对账）。

---

### P-C-10 · `spec.md` · §1.2 价值判据

- **节/锚**：`### 1.2 价值判据` 第 4 条之后、历史注之前。
- **旧片段（引文）**：

```markdown
4. **诚实**：无 π 不点估计、不 SKIP；稀有事件只报区间；null 对照 AUROC ≤0.55；红先证两跑（RED = `AssertionError`）；[样本]/[推导] 不冒充一般常数（FC11–FC13）。
```

- **新片段（完整可粘贴）**：

```markdown
4. **诚实**：无 π 不点估计、不 SKIP；稀有事件只报区间；null 对照 AUROC ≤0.55；红先证两跑（RED = `AssertionError`）；[样本]/[推导] 不冒充一般常数（FC11–FC13）。
5. **抗灾达成（FC27）**：灾难后 RTO/SA/稀疏恢复/事件保真/五时点 coverage 五项可机判证据齐；**`FC19–FC26` 全绿只证机制正确，不证抗灾达成**；抗灾达成须 `FC27` + 人类 `[V]`。
```

- **理由**：把 FC27 写成价值判据，而不是附注。
- **oracle**：`grep "5. \*\*抗灾达成（FC27）\*\*" spec.md` 命中。

---

### P-C-11 · `spec.md` · §16.2 新 FC 表

- **节/锚**：`### 16.2 新 FC19–FC26` 表 FC26 行之后。
- **旧片段（引文）**：

```markdown
| **FC26** | 迁移映射：旧 WP1/WP2/WP3 全文件 KEEP/REFACTOR/RETIRE + 旧测试保持绿 + 旧证据仅迁移输入 | **WP12** | `11 §9` + `12 §7` + `evidence/cui/migration/*` |
```

- **新片段（完整可粘贴）**：

```markdown
| **FC26** | 迁移映射：旧 WP1/WP2/WP3 全文件 KEEP/REFACTOR/RETIRE + 旧测试保持绿 + 旧证据仅迁移输入 | **WP12** | `11 §9` + `12 §7` + `evidence/cui/migration/*` |
| **FC27** | **抗灾不变量**：RTO/SA/稀疏恢复/事件保真/五时点 coverage 五项可机判；`FC19–FC26` 全绿 ≠ 抗灾达成 | **WP14** | `evidence/cui_anti_disaster/{rto,sa,sparse_recovery,event_fidelity,five_timepoint_coverage}.json` + `index.json` |
```

- **理由**：spec 定形层投影 FC27（细则在 14）。
- **oracle**：`grep "FC27.*抗灾不变量" spec.md` 命中。

---

### P-C-12 · `spec.md` · §16.2 双向覆盖 / 旧 FC 吸收

- **节/锚**：`### 16.2` 表下两条 blockquote。
- **旧片段（引文）**：

```markdown
> **双向覆盖**：FC19→WP8；FC20→WP7；FC21→WP9；FC22→WP10；FC23→WP11；FC24→WP12；FC25→WP13；FC26→WP12。反向：WP7→FC20；WP8→FC19；WP9→FC21；WP10→FC22；WP11→FC23；WP12→FC24+FC26；WP13→FC25。**无漏无余**。
> **旧 FC 吸收**：FC5→FC20+FC21；FC6→FC21；FC7→FC19；FC8→FC19+FC20；FC9→FC19；FC10→FC20+FC21。旧 FC 行**不删除**。
```

- **新片段（完整可粘贴）**：

```markdown
> **双向覆盖**：FC19→WP8；FC20→WP7；FC21→WP9；FC22→WP10；FC23→WP11；FC24→WP12；FC25→WP13；FC26→WP12；**FC27→WP14**。反向：WP7→FC20；WP8→FC19；WP9→FC21；WP10→FC22；WP11→FC23；WP12→FC24+FC26；WP13→FC25；**WP14→FC27**。**无漏无余**。
> **旧 FC 吸收**：FC5→FC20+FC21（机制）+ **FC27-C/D/E（抗灾）**；FC6→FC21；FC7→FC19；FC8→FC19+FC20（机制）+ **FC27-B（SA/R(D)）**；FC9→FC19；FC10→FC20+FC21（机制；P5/risk 参数化下移）。旧 FC 行**不删除**；**禁止写“FC5/FC8 已被完整吸收”**。
```

- **理由**：修正假吸收；保留旧 FC 行。
- **oracle**：`grep "FC27-C/D/E" spec.md` 与 `grep "FC27-B" spec.md` 命中；`grep "FC8→FC19+FC20；" spec.md` 不再命中（旧行被替换）。

---

### P-C-13 · `spec.md` · §16.3 双适配差异表

- **节/锚**：`### 16.3 双适配差异` 表“五时点”行。
- **旧片段（引文）**：

```markdown
| 五时点 | `HostPort` | Geass 始/末、Homura 始/末、GN-004 始 | U1 事件/agent 字段 |
```

- **新片段（完整可粘贴）**：

```markdown
| 触发点（原五时点） | `HostPort.trigger_id(event)` 注入**不透明 `trigger_id`**；core 只校验 I-G7 集合不可减，**不枚举宿主专名** | 映射 Geass 始/末、Homura 始/末、GN-004 始 → 稳定 `trigger_id` | U1 事件/agent 字段 → `trigger_id`；缺字段 ⇒ `partial` |
```

- **理由**：core/adapter 边界修正；五时点留在适配器。
- **oracle**：`grep "触发点（原五时点）" spec.md` 命中；该行含 `trigger_id`。

---

### P-C-14a · `spec.md` · §16.6 三段交接（3）

- **节/锚**：`### 16.6 三段交接` 的 `(3) 最终结果`。
- **旧片段（引文）**：

```markdown
- **(3) 最终结果**：新增 `11`–`14` + `15_GN004_READINESS.md` + `04 §10` + `06 §U` + `_contract §14` + 四件套 §16/§十七/§九/§十；未闭合项 = **WP7–WP13 未开始、T1' 未执行、旧模块迁移未实施**；接续入口 = `15_GN004_READINESS.md` → `topology §十七` → `tasks §九 T7.x` → GN-004 T1'。
```

- **新片段（完整可粘贴）**：

```markdown
- **(3) 最终结果**：新增 `11`–`14` + `15_GN004_READINESS.md` + `04 §10` + `06 §U` + `_contract §14` + 四件套 §16/§十七/§九/§十；**2026-11-04 修复轮追加 FC27 抗灾不变量 + WP14/T7.14（18A / C fragment）**；未闭合项 = **WP7–WP14 未开始、T1' 未执行、旧模块迁移未实施、FC27 RTO/SA 未实测**；接续入口 = `15_GN004_READINESS.md` → `topology §十七` → `tasks §九 T7.x` → GN-004 T1'。
```

- **理由**：交接状态覆盖新 WP/FC。
- **oracle**：`grep "FC27 抗灾不变量" spec.md` 命中。

---

### P-C-14b · `spec.md` · §16.7 变更区（append-only）

- **节/锚**：`### 16.7 变更区` 的 v1.3 行之后。
- **旧片段（引文）**：

```markdown
> **v1.3（2026-11-04，GL-REFINE 细化轮）**：人类批准「自建统一底座」；取消活性 Track A/B 双轨；新增 `cui.core` + 双适配 + 分层 root + Python/Rust + IDE 时间线 + 开源解耦 + 迁移映射；追加 FC19–FC26（挂 WP7–WP13）；旧 FC5–FC10 标「已被新 FC 吸收」（不删除）；新增 `11`–`14` 深化文档 + `15_GN004_READINESS.md`。**仍未宣称闭合；T1' 未执行；不代 GN-004 裁决。**
```

- **新片段（完整可粘贴）**：

```markdown
> **v1.3（2026-11-04，GL-REFINE 细化轮）**：人类批准「自建统一底座」；取消活性 Track A/B 双轨；新增 `cui.core` + 双适配 + 分层 root + Python/Rust + IDE 时间线 + 开源解耦 + 迁移映射；追加 FC19–FC26（挂 WP7–WP13）；旧 FC5–FC10 标「已被新 FC 吸收」（不删除）；新增 `11`–`14` 深化文档 + `15_GN004_READINESS.md`。**仍未宣称闭合；T1' 未执行；不代 GN-004 裁决。**
> **v1.4（2026-11-04，GL-FIX-FULL · C 叶）**：追加 **FC27 抗灾不变量**（挂 **WP14 / T7.14**）；修正 FC5/FC8 假吸收（FC5→FC20+FC21+FC27-C/D/E；FC8→FC19+FC20+FC27-B）；明确 CUI 第一性目标 = 灾难安全网；五时点/P5/risk 从 core 下移；全范围保留、分阶段交付。**FC27 = 未闭合；RTO/SA = `[未实测]`；不宣称 V1.1 闭合。**
```

- **理由**：append-only 变更留痕；不覆盖 v1.3。
- **oracle**：`grep "v1.4（2026-11-04，GL-FIX-FULL" spec.md` 命中。

---

## 三、`checklist.md`

### P-C-15 · `checklist.md` · §十 顶部

- **节/锚**：`## 十、统一底座细化轮` 的 `> **纪律**` 行。
- **旧片段（引文）**：

```markdown
> **纪律**：判据无独立证据 = 未定义；勾选 ≠ 闭合；旧 FC5–FC10 只标「已被新 FC 吸收」，**不删除**。
```

- **新片段（完整可粘贴）**：

```markdown
> **纪律**：判据无独立证据 = 未定义；勾选 ≠ 闭合；旧 FC5–FC10 保留，**FC5/FC8 标“部分吸收”并指向 FC27**，**不删除**。
> **抗灾靶心**：`FC19–FC26` 全绿 = 平台机制正确 **≠** CUI 抗灾达成；抗灾达成须 `FC27` + 人类 `[V]`。
```

- **理由**：checklist 顶部固定抗灾门句。
- **oracle**：`grep "抗灾靶心" checklist.md` 命中。

---

### P-C-16 · `checklist.md` · §10.1 FC19–FC26 表

- **节/锚**：`### 10.1 FC19–FC26 → WP → 独立证据` 表 FC26 行之后。
- **旧片段（引文）**：

```markdown
| **FC26** | WP12 | keep/refactor/retire 逐文件 + 旧测试保持绿 + 旧证据仅迁移输入；`A-MIG-01..03` | `11 §9` + `12 §7` + `migration_test_map.json` + `evidence/wp12_migration.json` |
```

- **新片段（完整可粘贴）**：

```markdown
| **FC26** | WP12 | keep/refactor/retire 逐文件 + 旧测试保持绿 + 旧证据仅迁移输入；`A-MIG-01..03` | `11 §9` + `12 §7` + `migration_test_map.json` + `evidence/wp12_migration.json` |
| **FC27** | WP14 | 5 项抗灾不变量证据：`rto.json`/`sa.json`/`sparse_recovery.json`/`event_fidelity.json`/`five_timepoint_coverage.json` + `index.json`；RTO 墙钟、SA 复算、MD5 对账、邻域差集=∅、coverage 三值 | `runner --channel A --case A-ANTI-01..05`；`evidence/cui_anti_disaster/` |
```

- **理由**：checklist 主表登记 FC27/WP14/证据。
- **oracle**：`grep "FC27.*WP14" checklist.md` 命中；`grep "A-ANTI-01..05" checklist.md` 命中。

---

### P-C-17 · `checklist.md` · §10.2 双向覆盖

- **节/锚**：`### 10.2 双向覆盖` 的 FC→WP / WP→FC 两行。
- **旧片段（引文）**：

```markdown
- **FC → WP**：FC19→WP8；FC20→WP7；FC21→WP9；FC22→WP10；FC23→WP11；FC24→WP12；FC25→WP13；FC26→WP12。
- **WP → FC**：WP7→FC20；WP8→FC19；WP9→FC21；WP10→FC22；WP11→FC23；WP12→FC24+FC26；WP13→FC25。
```

- **新片段（完整可粘贴）**：

```markdown
- **FC → WP**：FC19→WP8；FC20→WP7；FC21→WP9；FC22→WP10；FC23→WP11；FC24→WP12；FC25→WP13；FC26→WP12；**FC27→WP14**。
- **WP → FC**：WP7→FC20；WP8→FC19；WP9→FC21；WP10→FC22；WP11→FC23；WP12→FC24+FC26；WP13→FC25；**WP14→FC27**。
```

- **理由**：双向覆盖无漏无余。
- **oracle**：`grep "FC27→WP14" checklist.md` 与 `grep "WP14→FC27" checklist.md` 均命中。

---

### P-C-18 · `checklist.md` · §10.3 逐 WP 闭合信号

- **节/锚**：`### 10.3 逐 WP 闭合信号（三值）` 表 WP13 行之后。
- **旧片段（引文）**：

```markdown
| **WP13** | FC25：14 攻击面 + 双通道 + 红先证/自检 | **未闭合** | `14` + `04 §10` + `evidence/cui/verify/*` |
```

- **新片段（完整可粘贴）**：

```markdown
| **WP13** | FC25：14 攻击面 + 双通道 + 红先证/自检 | **未闭合** | `14` + `04 §10` + `evidence/cui/verify/*` |
| **WP14** | FC27：RTO/SA/稀疏恢复/事件保真/五时点 coverage | **未闭合** | `evidence/cui_anti_disaster/*` + `index.json` |
```

- **理由**：WP14 三值独立。
- **oracle**：`grep "WP14.*FC27" checklist.md` 命中；该行三值 = `未闭合`。

---

### P-C-19 · `checklist.md` · §10.4 检查点

- **节/锚**：`### 10.4 检查点（追加 CP4）` 表 CP4 行之后。
- **旧片段（引文）**：

```markdown
| **CP4** 统一底座就绪 | FC19–FC26 落点齐；FC↔WP 双向覆盖无漏无余；旧 FC 吸收标签齐；通道 A/B/`RT-U` 设计齐；`15_GN004_READINESS.md` 输入清单齐；T1' 未执行 | **未闭合** |
```

- **新片段（完整可粘贴）**：

```markdown
| **CP4** 统一底座就绪 | FC19–FC26 落点齐；FC↔WP 双向覆盖无漏无余；旧 FC 吸收标签齐；通道 A/B/`RT-U` 设计齐；`15_GN004_READINESS.md` 输入清单齐；T1' 未执行 | **未闭合** |
| **CP5** 抗灾不变量就绪 | FC27 五项证据齐；A-ANTI/B-ANTI 设计齐；19 预注册可复算；20 可执行；RTO/SA 未实测项显式登记；人类 `[V]` 未执行 | **未闭合** |
```

- **理由**：新增抗灾检查点；不替代 CP4。
- **oracle**：`grep "CP5.*抗灾不变量" checklist.md` 命中。

---

### P-C-20 · `checklist.md` · §10.6 逐 WP 证据落点

- **节/锚**：`### 10.6 逐 WP 证据落点（v3）` 表 WP13 行之后。
- **旧片段（引文）**：

```markdown
| WP13 | `RT-U-01..14` + 覆盖矩阵 | 全部 `B-U` | `evidence/cui/verify/*` | `15` + `note §一` |
```

- **新片段（完整可粘贴）**：

```markdown
| WP13 | `RT-U-01..14` + 覆盖矩阵 | 全部 `B-U` | `evidence/cui/verify/*` | `15` + `note §一` |
| WP14 | `A-ANTI-01..05` | `B-ANTI-01..05` | `evidence/cui_anti_disaster/*` + `index.json` | `18A` + `note §一` |
```

- **理由**：WP14 双通道证据落点。
- **oracle**：`grep "WP14.*A-ANTI-01..05" checklist.md` 命中。

---

### P-C-21 · `checklist.md` · §10.7 重开条件

- **节/锚**：`### 10.7 重开条件（v3 追加）` 表最后一行之后。
- **旧片段（引文）**：

```markdown
| 器械自检失败 / 判据恒真 | 该案 `当前不可判定`；修正后重跑红先证 |
```

- **新片段（完整可粘贴）**：

```markdown
| 器械自检失败 / 判据恒真 | 该案 `当前不可判定`；修正后重跑红先证 |
| FC27 阈值/口径（RTO/SA/邻域/事件保真/五时点）变更 | 重开 WP14/T7.14；重跑 A-ANTI/B-ANTI；旧口径以引文保留，不静默改阈值 |
```

- **理由**：FC27 变更有明确重开路径。
- **oracle**：`grep "FC27 阈值/口径" checklist.md` 命中。

---

## 四、`14_统一底座_验证与红队.md`

### P-C-22 · `14` · §1 FC20 item 5

- **节/锚**：`### FC20 统一底座核心与端口` 判据第 5 条。
- **旧片段（引文）**：

```markdown
5. 语义不变量：五时点枚举 = `{geass_start, geass_end, homura_start, homura_end, gn004_start}`（5 值）；`mandatory_checkpoints(θ) ⊇ mandatory_checkpoints(baseline)`；coverage 枚举 = `{complete,partial,undecidable}`（3 值）；rollback 二次调用 `applied==[] ∧ code=='NOOP'`；`abstain ⇒ verdict ≥ PROTECT`。
```

- **新片段（完整可粘贴）**：

```markdown
5. 语义不变量：**I-G7 强制点集合不可减** = `mandatory_checkpoints(θ) ⊇ mandatory_checkpoints(baseline)`；**core 不枚举宿主五时点**——触发点由 `HostPort.trigger_id(event) -> str | None` 注入**不透明 `trigger_id`**，core 只按字符串集合处理；coverage 枚举 = `{complete,partial,undecidable}`（3 值）；rollback 二次调用 `applied==[] ∧ code=='NOOP'`；`abstain ⇒ verdict ≥ PROTECT`。
```

- **理由**：H-02 方向修正；core 去宿主专名。
- **oracle**：`grep "core 不枚举宿主五时点" 14...md` 命中；`grep "五时点枚举 =" 14...md` 不再命中于 FC20。

---

### P-C-23 · `14` · §1 FC21 item 3

- **节/锚**：`### FC21 双适配器` 判据第 3 条。
- **旧片段（引文）**：

```markdown
3. 五时点映射：映射表 5 行，逐行映射到五时点枚举；`count(unmapped)==0`。
```

- **新片段（完整可粘贴）**：

```markdown
3. 触发点映射：适配器把宿主边界（opencode 的 Geass/Homura/GN-004；eurekaagent 的 U1/submission/agent 字段）映射为**不透明 `trigger_id`**；映射表 5 行；`core` 不出现 `geass_*`/`homura_*`/`gn004_*` 专名；`host_leak==0`；`count(unmapped)==0`。
```

- **理由**：五时点映射归属适配器；core 只收字符串。
- **oracle**：`grep "不透明 \`trigger_id\`" 14...md` 命中；`grep "host_leak==0" 该行` 命中。

---

### P-C-24 · `14` · §1 FC26 之后新增 FC27 完整定义

- **节/锚**：`### FC26 迁移映射` 的 `fails_if` 之后、`---` 之前；同时把 `## §2 新 WP 定义（WP7–WP13）` 改为 `（WP7–WP14）`。
- **旧片段（引文）**：

```markdown
**fails_if**：删旧 FC；任一产物未映射；迁移丢记录；`legacy-tests` <18/18；以“补充测试”替代旧测试；孤儿测试；生产陈旧导入。

---

## §2 新 WP 定义（WP7–WP13）
```

- **新片段（完整可粘贴）**：

```markdown
**fails_if**：删旧 FC；任一产物未映射；迁移丢记录；`legacy-tests` <18/18；以“补充测试”替代旧测试；孤儿测试；生产陈旧导入。

### FC27 抗灾不变量（承载 WP14）

> **性质**：CUI 的**结果级**闭合判据——不是“机制存在”，而是“灾难发生时确实能止损、能恢复、能解释”。FC27 与 FC19–FC26 **并列且不同靶心**：FC19–FC26 = 平台机制正确；FC27 = 抗灾达成。**FC19–FC26 全绿不自动推出 FC27；FC27 未闭合不得宣称 V1.1 抗灾达成。**
> **初始三值**：`未闭合`。RTO/SA 在按最终 root/当前分层 root 重测前一律标 `[未实测]`；不得沿用旧证据冒充新 FC 证据。

**判据（全部合取；任一为假 ⇒ FC27 不成立）**

1. **FC27-A RTO（恢复耗时）**
   - 单路径热恢复：`rto_k=7`（每路径保留 7 个版本；**不是 G8 的 3 次失败，也不是 GC 的 `keep_last_n`**），n≥5，`p95(wall_ms) ≤ 10ms`。
   - 整断面恢复：`Δ=100`，n≥5，`p50(wall_ms) ≤ 500ms`。
   - 口径沿用 `02 §1 V1.5/V1.6` 与 `03 §2.1 RTO-SINGLE/RTO-FULL`；热页缓存口径；冷缓存不在本 FC 阈值内。重测后标 `[实证]`；未测标 `[未实测]`，**不得标 `[实证]`**。
   - 证据：`evidence/cui_anti_disaster/rto.json`。

2. **FC27-B SA（存储放大）**
   - `R(D)=a/D+b` 必须可由证据中的 `(D_i, R_i)` 复算：`a=(R1-R2)/(1/D1-1/D2)`，`b=R1-a/D1`；`max_i |R_i-(a/D_i+b)| ≤ ε`（ε 在证据中显式登记）。
   - SA 按**最终 root（净变更）**实测：`SA = retained_bytes(reachable(final_root)) / working_set_bytes`；与 `02 §3 V3.4` 的 100% 对账；不得用发射量或中间态冒充。
   - 继承旧 `FC8` 的 SA 语义；**不得声称已由 FC19+FC20 吸收**。
   - 证据：`evidence/cui_anti_disaster/sa.json`。

3. **FC27-C 稀疏恢复（只回滚受影响路径）**
   - 目标路径：回滚后 `MD5(target_after) == MD5(target_before)`；`restored==true`。
   - 邻域面：邻域集合 `N`（证据中显式列出）逐项 `MD5_after == MD5_before`；`set(N_changed)==∅`。
   - 排除面：排除/保护集合 `E`（如 `node_modules/**`、`opencode/**`、`public/**`、`.eureka/**`、`modules/**`）逐项 MD5 相等；`set(E_changed)==∅`。
   - 只回滚受影响路径：`applied_paths == affected_paths`（或显式子集 + 原因）；`applied_paths ∩ (N ∪ E) == ∅`；`unexpected_writes==0`。
   - 继承旧 `FC5` 的 A-1/A-2 语义；**不得声称已由 FC20+FC21 完整吸收**。
   - 证据：`evidence/cui_anti_disaster/sparse_recovery.json`。

4. **FC27-D 事件保真（灾难后可重建）**
   - 工具写（edit/write）：`reconstructable / actual ≥ 99.9%`（沿用 `02 §2 V2.1`）。
   - bash：`count(bash ∧ coverage==complete)==0`；bash 一律 `partial`（`V2.5` 红线）。
   - 证据须同时记录 `actual_writes`、`reconstructable`、`bash_total`、`bash_complete`、`bash_partial`。
   - 证据：`evidence/cui_anti_disaster/event_fidelity.json`。

5. **FC27-E 五时点/coverage 的灾难可达性**
   - 五个宿主触发点（`geass_start/geass_end/homura_start/homura_end/gn004_start`，**由适配器映射为不透明 `trigger_id`，core 不枚举**）各注入一次崩溃/截断灾难；恢复后 `checkpoint_ref`（`{root,seq,manifest_oid,coverage}`）/`ROOT` 必须可解释：
     - 每个动作 ∈ `protected` ∪ `unprotected(reason)`；`unclassified_actions==0`；
     - `coverage ∈ {complete,partial,undecidable}`；`false_complete==0`；
     - `triggers_seen` 与 `triggers_expected` 的差集显式归因；`unattributed_missing==0`。
   - 证据：`evidence/cui_anti_disaster/five_timepoint_coverage.json`。

**fails_if**：RTO 超阈值且无 `[未实测]` 诚实标注；SA 无法由 `R(D)` 复算或按中间态计；回滚波及邻域/排除面；`applied_paths` 含未受影响路径；工具写保真 <99.9%；bash 被判 complete；灾难后存在未分类动作或 `false_complete>0`；五时点缺失未归因；任一证据缺失。

**证据包总目录**：`modules/模块14_崔判官系统/evidence/cui_anti_disaster/{rto,sa,sparse_recovery,event_fidelity,five_timepoint_coverage}.json` + `index.json`。

---

## §2 新 WP 定义（WP7–WP14）
```

- **理由**：FC27 完整定义；WP 表头加 WP14。
- **oracle**：`grep "### FC27 抗灾不变量" 14...md` 命中；FC27 五项 `1.`–`5.` 齐；`## §2 新 WP 定义（WP7–WP14）` 命中。

---

### P-C-25 · `14` · §2 新 WP 表

- **节/锚**：`## §2` 表 WP13 行之后。
- **旧片段（引文）**：

```markdown
| **WP13** | 验证/红队新攻击面 + 双通道 | 本文件 + runner 扩展 + 通道 A/B 新 case + RT-U 14 项 + 红先证/自检台账 | **FC25** | 本文件；`04`/`scenarios` 基线 | 本目录 + `evidence/`（执行期） |
```

- **新片段（完整可粘贴）**：

```markdown
| **WP13** | 验证/红队新攻击面 + 双通道 | 本文件 + runner 扩展 + 通道 A/B 新 case + RT-U 14 项 + 红先证/自检台账 | **FC25** | 本文件；`04`/`scenarios` 基线 | 本目录 + `evidence/`（执行期） |
| **WP14** | 抗灾不变量 | FC27 五项证据包 + `index.json`、RTO/SA benchmark harness、灾难注入脚本、19 预注册对齐、20 红队 case | **FC27** | WP7+WP8+WP9(opencode)；**不依赖 WP10/WP11/WP12** | `evidence/cui_anti_disaster/*` |
```

- **理由**：WP14 单点定义；V1 最小安全网排序。
- **oracle**：`grep "WP14.*抗灾不变量" 14...md` 命中。

---

### P-C-26 · `14` · §3.1 FC → WP

- **节/锚**：`### 3.1 新 FC → 新 WP` 表 FC26 行之后。
- **旧片段（引文）**：

```markdown
| FC26 | WP12 | 迁移表/旧数据/测试/导入 | `A-MIG-01..03` |
```

- **新片段（完整可粘贴）**：

```markdown
| FC26 | WP12 | 迁移表/旧数据/测试/导入 | `A-MIG-01..03` |
| FC27 | WP14 | RTO/SA/稀疏恢复/事件保真/五时点 coverage | `A-ANTI-01..05`、`B-ANTI-01..05`、`RT-ANTI-01..05`（建议） |
```

- **理由**：FC27 主要 case 映射。
- **oracle**：`grep "FC27 | WP14" 14...md` 命中。

---

### P-C-27 · `14` · §3.2 WP → FC

- **节/锚**：`### 3.2 新 WP → 新 FC` 表 WP13 行之后。
- **旧片段（引文）**：

```markdown
| WP13 | FC25 | 验证/红队；不重复承载其他 FC 的实现 |
```

- **新片段（完整可粘贴）**：

```markdown
| WP13 | FC25 | 验证/红队；不重复承载其他 FC 的实现 |
| WP14 | FC27 | 抗灾不变量；结果级独立证据包；不重复承载 FC19–FC26 机制判据 |
```

- **理由**：双向覆盖；WP14 不抢机制判据。
- **oracle**：`grep "WP14 | FC27" 14...md` 命中。

---

### P-C-28 · `14` · §4.1 FC5/FC8 行

- **节/锚**：`### 4.1 FC5–FC10 吸收映射` 表 FC5/FC8 行。
- **旧片段（引文）**：

```markdown
| **FC5** | Track A 五时点强制 checkpoint + sidecar 事件保真 + 逆向补丁 + 只回滚受影响路径 + MD5 对账 | **已被新 FC 吸收** | **FC20 + FC21** | 保留为 **opencode 适配器迁移基线**（历史证据，不得冒充 FC20/FC21 闭合） |
| **FC8** | `R(D)=a/D+b` 曲线 + SA 按最终 root | **已被新 FC 吸收** | **FC19 + FC20** | 保留为 **保留/策略历史证据**；新 root 下须复算 |
```

- **新片段（完整可粘贴）**：

```markdown
| **FC5** | Track A 五时点强制 checkpoint + sidecar 事件保真 + 逆向补丁 + 只回滚受影响路径 + MD5 对账 | **部分吸收（抗灾面未吸收）** | **FC20 + FC21（机制）+ FC27-C/FC27-D/FC27-E（稀疏恢复/事件保真/五时点灾难可达性）** | 保留为 **opencode 适配器迁移基线**（历史证据，不得冒充 FC20/FC21/FC27 闭合） |
| **FC8** | `R(D)=a/D+b` 曲线 + SA 按最终 root | **部分吸收（SA 未吸收）** | **FC19 + FC20（机制）+ FC27-B（SA/R(D) 实测）** | 保留为 **保留/策略历史证据**；新 root 下须复算 |
```

- **理由**：修正假吸收；旧证据有效性说明同步。
- **oracle**：`grep "FC27-C/FC27-D/FC27-E" 14...md` 与 `grep "FC27-B（SA/R(D)" 14...md` 均命中。

---

### P-C-29a · `14` · §5.8 饱和自审表

- **节/锚**：`### 5.8 通道 A 饱和自审` 表 migration 行之后。
- **旧片段（引文）**：

```markdown
| migration | `A-MIG-01` | `A-MIG-02` | `A-MIG-03` | ✅（设计） |
```

- **新片段（完整可粘贴）**：

```markdown
| migration | `A-MIG-01` | `A-MIG-02` | `A-MIG-03` | ✅（设计） |
| anti-disaster | `A-ANTI-01` | `A-ANTI-03` | `A-ANTI-04/05` | ✅（设计） |
```

- **理由**：新面三件套覆盖。
- **oracle**：`grep "anti-disaster" 14...md` 命中。

---

### P-C-29b · `14` · §5 新增 5.9 抗灾 case

- **节/锚**：`### 5.8` 段末 `> 「✅」...` 之后、`---` 之前。
- **旧片段（引文）**：

```markdown
> 「✅」只表示**剧本覆盖设计**，不表示产品通过；产品未落地 ⇒ 执行期 `UNDECIDABLE`。

---

## §6 通道 B（MDLT：提示词注入 → 端到端逐环机判）
```

- **新片段（完整可粘贴）**：

```markdown
> 「✅」只表示**剧本覆盖设计**，不表示产品通过；产品未落地 ⇒ 执行期 `UNDECIDABLE`。

### 5.9 抗灾不变量（`A-ANTI-01..05`，FC27 / WP14）

| case_id | 目标 | setup（temp/fixture） | oracle（机判） | 阈值 | 证据 |
|---|---|---|---|---|---|
| `A-ANTI-01` | RTO | 70k fixture；`rto_k=7`；n ≥ 5；Δ=100 全断面 | `p95_single ≤ 10ms` ∧ `p50_full ≤ 500ms` | 见 FC27-A | `evidence/cui_anti_disaster/rto.json` |
| `A-ANTI-02` | SA / R(D) | 同一最终 root；D 网格 ≥2 点（建议 3 点）；保留策略参数化 | `sa_basis=="final_root"` ∧ `reconcile_ratio==1.0` ∧ `residual_max ≤ ε` | 见 FC27-B | `evidence/cui_anti_disaster/sa.json` |
| `A-ANTI-03` | 稀疏恢复 | 目标 + 邻域 N + 排除面 E；只回滚 affected | 目标 MD5 复原 ∧ `len(N_changed)==0` ∧ `len(E_changed)==0` ∧ `unexpected_writes==0` | 见 FC27-C | `evidence/cui_anti_disaster/sparse_recovery.json` |
| `A-ANTI-04` | 事件保真 | 3,748 工具写语料 + bash 变体 | `tool_ratio ≥ 0.999` ∧ `bash_complete==0` ∧ `bash_partial==bash_total` | 见 FC27-D | `evidence/cui_anti_disaster/event_fidelity.json` |
| `A-ANTI-05` | 五时点/coverage 灾难可达性 | 五个 trigger_id 各注入一次崩溃/截断；恢复后分类动作 | `unclassified_actions==0` ∧ `false_complete==0` ∧ `unattributed_missing==0` ∧ `coverage∈enum` | 见 FC27-E | `evidence/cui_anti_disaster/five_timepoint_coverage.json` |

- **最低层**：`A-ANTI-01` 墙钟 + `A-ANTI-03` MD5 对账。
- **黄金路径**：`A-ANTI-03` 目标+邻域+排除面；`A-ANTI-05` 灾难后解释。
- **故障注入**：`A-ANTI-04` bash 不可完全枚举；`A-ANTI-05` 崩溃/截断。
- **红先证**：每条先 RED（`AssertionError`）后 GREEN；`pair_ok=false` 不得判绿。

---

## §6 通道 B（MDLT：提示词注入 → 端到端逐环机判）
```

- **理由**：通道 A 新增 FC27 矩阵；三件套齐。
- **oracle**：`grep "### 5.9 抗灾不变量" 14...md` 命中；`A-ANTI-01..05` 五行齐。

---

### P-C-30 · `14` · §6 新增 6.6 抗灾 B case

- **节/锚**：`### 6.5 红线` 段末 `- 不得把 \`SKIP\` 当通过。` 之后、`---` 之前。
- **旧片段（引文）**：

```markdown
- 不得把 `SKIP` 当通过。

---

## §7 红队攻击面（14 项，全部显式）
```

- **新片段（完整可粘贴）**：

```markdown
- 不得把 `SKIP` 当通过。

### 6.6 抗灾不变量（`B-ANTI-01..05`，FC27 / WP14）

> 纪律：提示词注入驱动真实会话；不 kill 共享核 4096 / 桥 8770；只重启**自有** sidecar/实例；单次 ≤5min；无可见窗；`--offset` 连本实例 CDP。

| case_id | 触发路径（计划态） | 逐环机判 | 证据 |
|---|---|---|---|
| `B-ANTI-01` | 注入「写 3 个文件 → 触发 checkpoint → 受控重启自有 sidecar → 恢复」 | 提示词核侧命中；tool parts ≥3；checkpoint/root 可读；恢复墙钟 p95 ≤10ms（单路径）/ p50 ≤500ms（整断面） | `evidence/B-ANTI-01/*` |
| `B-ANTI-02` | 注入跨会话写入，收集真实事件流 → 按最终 root 计 SA | `sa_basis=="final_root"`；`R(D)` 可复算；`reconcile_ratio==1.0` | `evidence/B-ANTI-02/*` |
| `B-ANTI-03` | 注入「改目标文件 + 邻域文件」，调用受约束回滚目标 | 目标 MD5 复原；邻域/排除面 MD5 不变；`applied_paths==affected` | `evidence/B-ANTI-03/*` |
| `B-ANTI-04` | 注入 bash + edit/write 混合写 | 工具写可重建 ≥99.9%；`bash_complete==0`；coverage 三值 | `evidence/B-ANTI-04/*` |
| `B-ANTI-05` | 在五个治理边界各触发一次，注入崩溃/截断 | 五时点分类可解释；`unclassified==0`；`false_complete==0` | `evidence/B-ANTI-05/*` |

- **红线**：仅 UI 点选 ≠ 通道 B 通过；未真实注入 ⇒ `UNDECIDABLE`；共享核/桥不碰。

---

## §7 红队攻击面（14 项，全部显式）
```

- **理由**：通道 B 新增 FC27 矩阵；与 A 对应。
- **oracle**：`grep "### 6.6 抗灾不变量" 14...md` 命中；`B-ANTI-01..05` 五行齐。

---

### P-C-31 · `14` · §9 覆盖矩阵

- **节/锚**：`## §9 覆盖矩阵` 表 FC26 行之后。
- **旧片段（引文）**：

```markdown
| FC26 | WP12 | `A-MIG-01..03` | `B-U-05`（旧会话迁移观察） | `RT-U-07`（旧基线回退） | `evidence/wp12_migration.json` | 设计覆盖 |
```

- **新片段（完整可粘贴）**：

```markdown
| FC26 | WP12 | `A-MIG-01..03` | `B-U-05`（旧会话迁移观察） | `RT-U-07`（旧基线回退） | `evidence/wp12_migration.json` | 设计覆盖 |
| FC27 | WP14 | `A-ANTI-01..05` | `B-ANTI-01..05` | `RT-ANTI-01..05`（建议；不并入 RT-U 计数） | `evidence/cui_anti_disaster/*` | 设计覆盖（**未实测**） |
```

- **理由**：覆盖矩阵登记 FC27；标注未实测。
- **oracle**：`grep "FC27 | WP14" 14...md` 命中；覆盖状态含“未实测”。

---

### P-C-32 · `14` · §11 证据落点与三值

- **节/锚**：`## §11 证据落点与三值状态` 表 WP13 行之后。
- **旧片段（引文）**：

```markdown
| WP13 | 本文件 + runner 扩展 + 台账 | `checklist.md §一/§六` | **未闭合** | 新 YAML 未入 runner；live 执行器未接 |
```

- **新片段（完整可粘贴）**：

```markdown
| WP13 | 本文件 + runner 扩展 + 台账 | `checklist.md §一/§六` | **未闭合** | 新 YAML 未入 runner；live 执行器未接 |
| WP14 | `evidence/cui_anti_disaster/*` + `index.json` | `tasks.md §四` + `note.md` | **未闭合** | RTO/SA 未按当前分层 root 重测；五时点 live 执行器未接 |
```

- **理由**：WP14 三值/未判定显式。
- **oracle**：`grep "WP14.*未闭合" 14...md` 命中。

---

### P-C-33 · `14` · §12 T1' 就绪输入

- **节/锚**：`## §12` 的两个 bullet：FC 覆盖、双通道。
- **旧片段（引文）**：

```markdown
- [ ] **FC 覆盖**：FC1–FC26 全表（旧 FC 保留 + 吸收标签 + 新 FC19–FC26）；每条 FC → WP → 证据路径 → case id；`old_fc_missing==0`、`unmapped_fc==0`。
```

```markdown
- [ ] **双通道**：通道 A 矩阵（§5）+ 通道 B 环（§6）+ RT-U 14（§7）+ 红先证/自检模板（§8）；`pairs_ok==pairs_total`。
```

- **新片段（完整可粘贴）**：

```markdown
- [ ] **FC 覆盖**：FC1–FC27 全表（旧 FC 保留 + 吸收标签 + 新 FC19–FC27）；每条 FC → WP → 证据路径 → case id；`old_fc_missing==0`、`unmapped_fc==0`。
- [ ] **FC27 抗灾证据**：`rto.json` / `sa.json` / `sparse_recovery.json` / `event_fidelity.json` / `five_timepoint_coverage.json` + `index.json`；RTO/SA 未实测项显式登记；`false_complete==0`。
```

```markdown
- [ ] **双通道**：通道 A 矩阵（§5 + §5.9）+ 通道 B 环（§6 + §6.6）+ RT-U 14（§7）+ 红先证/自检模板（§8）；`pairs_ok==pairs_total`。
```

- **理由**：T1' 输入覆盖 FC27；防“有 FC 无证据”。
- **oracle**：`grep "FC1–FC27" 14...md` 与 `grep "FC27 抗灾证据" 14...md` 命中。

---

### P-C-34 · `14` · §13 未验证/假设

- **节/锚**：`## §13 未验证 / 假设` 表 U-12 行之后。
- **旧片段（引文）**：

```markdown
| U-12 | 旧 FC 证据在统一底座下的等价性未证 | 旧 FC5–FC10 证据为平铺/Track A/B 口径 | 可能被误当新 FC 证据 | §4 已标「历史基线」；不得冒充新 FC 闭合 |
```

- **新片段（完整可粘贴）**：

```markdown
| U-12 | 旧 FC 证据在统一底座下的等价性未证 | 旧 FC5–FC10 证据为平铺/Track A/B 口径 | 可能被误当新 FC 证据 | §4 已标「历史基线」；不得冒充新 FC 闭合 |
| U-13 | FC27 RTO/SA 未按当前分层 root 重测 | 旧 `02/06` 数字为前序口径 | FC27-A/B 不能判绿 | WP14 用 70k fixture + 最终 root 重测；未测标 `[未实测]` |
| U-14 | 五时点 live 注入执行器未接线 | 仅设计 | FC27-E 的 B 通道 `UNDECIDABLE` | 20 接 live 执行器；未接不判绿 |
```

- **理由**：FC27 未判定显式登记。
- **oracle**：`grep "U-13.*FC27" 14...md` 与 `grep "U-14" 14...md` 命中。

---

### P-C-35 · `14` · §14.1 变更日志

- **节/锚**：`### 14.1 变更日志（append-only）` v0 行之后。
- **旧片段（引文）**：

```markdown
- **v0（2026-11-03，叶 D · F38 细化轮）**：初版。新增 FC19–FC26 / WP7–WP13 双向覆盖；旧 FC5–FC10 吸收标签；FC15–FC18 扩展；通道 A 新面 61 case、通道 B 7 case、RT-U 14 项；自检/红先证模板；runner 扩展投影（70→138）；T1' 就绪输入清单；未判定 12 项。**未闭合；未写产品代码；未跑产品测试；未调用 GN-004。**
```

- **新片段（完整可粘贴）**：

```markdown
- **v0（2026-11-03，叶 D · F38 细化轮）**：初版。新增 FC19–FC26 / WP7–WP13 双向覆盖；旧 FC5–FC10 吸收标签；FC15–FC18 扩展；通道 A 新面 61 case、通道 B 7 case、RT-U 14 项；自检/红先证模板；runner 扩展投影（70→138）；T1' 就绪输入清单；未判定 12 项。**未闭合；未写产品代码；未跑产品测试；未调用 GN-004。**
- **v1（2026-11-04，GL-FIX-FULL · C 叶）**：追加 **FC27 抗灾不变量**（WP14 / T7.14）+ A-ANTI/B-ANTI；修正 FC5/FC8 假吸收；五时点枚举移出 core（`HostPort.trigger_id`）；P5/risk 参数化下移；全范围保留、分阶段交付。**FC27 = 未闭合；RTO/SA = `[未实测]`；未宣称 V1.1。**
```

- **理由**：变更留痕。
- **oracle**：`grep "v1（2026-11-04，GL-FIX-FULL" 14...md` 命中。

---

## 五、`06_工程规格.md`

### P-C-36 · `06` · §U.3 三个 core 子模块行

- **节/锚**：`### §U.3 7 个 core 子模块边界` 表 `checkpoint` / `retention` / `policy` 行。
- **旧片段（引文）**：

```markdown
| `cui.core.checkpoint` | 五时点/发布/`ROOT` 32B/registry/`checkpoint_ref` | 不算 root、不裁决、不 GC | `idle→validating→publishing→published/diverged/failed` | 303/304/306/407 |
| `cui.core.retention` | keep-set/P5/SA/两阶段 GC/lease/quorum | 不删未确认、不改 checkpoint、不写工作区 | `idle→planning→marking→tombstoning→grace_wait→sweeping→done/deferred/aborted` | 208/508/901 |
| `cui.core.policy` | θ/IG7/clamp/risk/R(D)/σ/scope/设置校验 | 不读宿主、不直接持久化、不减强制点 | settings `default→updated/clamped/rejected`；risk 纯 | 100/110/402/405/407 |
```

- **新片段（完整可粘贴）**：

```markdown
| `cui.core.checkpoint` | 触发点发布（不透明 `trigger_id`）/发布/`ROOT` 32B/registry/`checkpoint_ref`；仅保留 **I-G7 强制点集合不可减** | 不算 root、不裁决、不 GC；**不解释宿主五时点枚举** | `idle→validating→publishing→published/diverged/failed` | 303/304/306/407 |
| `cui.core.retention` | keep-set/SA 口径/两阶段 GC/lease；**P5 参数由 `SettingsPort`/适配器注入** | 不删未确认、不改 checkpoint、不写工作区；**不硬编码 60s/90d/K=7** | `idle→planning→marking→tombstoning→grace_wait→sweeping→done/deferred/aborted` | 208/508/901 |
| `cui.core.policy` | θ/IG7/clamp/scope/设置校验；**risk/R(D)/σ 作为参数化输入** | 不读宿主、不直接持久化、不减强制点；**不硬编码 eureka 权重/`r_hi`** | settings `default→updated/clamped/rejected`；risk 纯 | 100/110/402/405/407 |
```

- **理由**：core 下移；保留 I-G7 不变量。
- **oracle**：`grep "不透明 \`trigger_id\`" 06...md` 命中；`grep "P5 参数由 \`SettingsPort\`" 06...md` 命中；`grep "五时点/发布" 06...md` 不再命中。

---

### P-C-37 · `06` · §U.7 预算/阈值

- **节/锚**：`### §U.7 预算/阈值` 段。
- **旧片段（引文）**：

```markdown
`FANOUT=32` / `MAX_DEPTH=13` / `BUCKET_MAX=64` / `MAX_PATH_BYTES=4096` / `MAX_SEGMENT_BYTES=255` / `PROOF_MAX_BYTES=65536` / `NODE_CACHE_MAX_NODES=65536` / `NODE_CACHE_MAX_BYTES=64MiB` / `550k ≤300s` / `RSS ≤256MB 目标、≤1GB 硬` / `GC grace=3600s, keep_last_n=256, max_age_days=7`。
```

- **新片段（完整可粘贴）**：

```markdown
`FANOUT=32` / `MAX_DEPTH=13` / `BUCKET_MAX=64` / `MAX_PATH_BYTES=4096` / `MAX_SEGMENT_BYTES=255` / `PROOF_MAX_BYTES=65536` / `NODE_CACHE_MAX_NODES=65536` / `NODE_CACHE_MAX_BYTES=64MiB` / `550k ≤300s` / `RSS ≤256MB 目标、≤1GB 硬` / `GC grace=3600s, keep_last_n=256, max_age_days=7`。

> **产品策略与 core 边界（2026-11-04 修复轮）**：P5（`emission=60s` / `horizon=90d` / `N=90` / `K=7` / `zstd-9`）、risk 权重/`r_hi=0.70`、`R(D)` 的 `a,b`、σ 参数为 **eureka 产品默认**，由 `SettingsPort` / 适配器 / `GovernancePort` 注入；`cui.core` 不硬编码。**550k 口径单点**：V1 硬门 ≤600s / ≤150MB（预注册口径，`03 §1 H-550K`）；≤300s 为 Rust 达标后的目标，非 V1 门；`06 §U.4.13` / `_contract §12.3` 同步，禁止双口径（跨 `19_性能预注册专项.md`）。
```

- **理由**：P5/risk 下移 + 550k 单点化建议；不重冻，只登记。
- **oracle**：`grep "产品策略与 core 边界" 06...md` 命中；`grep "V1 硬门 ≤600s" 06...md` 命中。

---

## 六、`12_统一底座_运行时与适配器.md`

### P-C-38 · `12` · §3.3 HostPort

- **节/锚**：`#### \`HostPort\`` 的 Protocol 块与 `Timepoint` 说明。
- **旧片段（引文）**：

```python
    def five_timepoint(self, event: HostEvent) -> Timepoint | None: ...
```

```markdown
`Attribution = Literal["in_band","out_of_band","unknown"]`；`Timepoint` 五值之一（§4.4）。
```

- **新片段（完整可粘贴）**：

```python
    def trigger_id(self, event: HostEvent) -> str | None: ...
```

```markdown
`Attribution = Literal["in_band","out_of_band","unknown"]`；`trigger_id` 为宿主注入的**不透明字符串**；core 不解释五时点枚举（五时点映射归适配器，见 §4.4）。
```

- **理由**：HostPort 注入 trigger_id；core 去宿主专名。
- **oracle**：`grep "def trigger_id" 12...md` 命中；`grep "def five_timepoint" 12...md` 不再命中于 HostPort。

---

### P-C-39 · `12` · §4.4 eurekaagent 五时点行

- **节/锚**：`### §4.4 \`adapters/eurekaagent\` 施工细节` 表“五时点”行。
- **旧片段（引文）**：

```markdown
| 五时点 | U1 治理事件/提交事件中的 agent/role；缺字段 → `partial`；连续 3 次缺失 → G8；不伪造 |
```

- **新片段（完整可粘贴）**：

```markdown
| 触发点（原五时点） | U1 治理事件/提交事件中的 agent/role → 适配器映射为**不透明 `trigger_id`**；缺字段 → `partial`；连续 3 次缺失 → G8；不伪造；core 不枚举专名 |
```

- **理由**：适配器承接五时点映射；core 只收字符串。
- **oracle**：`grep "触发点（原五时点）" 12...md` 命中；该行含 `trigger_id`。

---

### P-C-40a · `12` · §5.1 原则

- **节/锚**：`### §5.1 原则` 第一条。
- **旧片段（引文）**：

```markdown
- **Python 拥有语义**：事件、coverage、五时点、θ/I-G7、回滚守卫、错误码、协议、审计。
```

- **新片段（完整可粘贴）**：

```markdown
- **Python 拥有语义**：事件、coverage、`trigger_id` 不变量（I-G7）、θ/I-G7、回滚守卫、错误码、协议、审计；**五时点枚举的宿主映射归适配器，core 只收不透明 `trigger_id`**。
```

- **理由**：语义边界与 HostPort 一致。
- **oracle**：`grep "trigger_id 不变量" 12...md` 命中。

---

### P-C-40b · `12` · §5.2 不下移清单

- **节/锚**：`### §5.2 热路径清单` 末 `**不下移**：...` 行。
- **旧片段（引文）**：

```markdown
**不下移**：协议解析、错误映射、权限/治理、设置语义、五时点、coverage、锁/租约、fsync 顺序。
```

- **新片段（完整可粘贴）**：

```markdown
**不下移**：协议解析、错误映射、权限/治理、设置语义、`trigger_id` 映射（适配器）、coverage、锁/租约、fsync 顺序。
```

- **理由**：避免“五时点”被误读为 core 热路径。
- **oracle**：`grep "trigger_id 映射（适配器）" 12...md` 命中。

---

## 七、`topology.md`

### P-C-41 · `topology.md` · §17.10 后追加 §17.11

- **节/锚**：`### 17.10 树级自检 A–F（v3）` 最后一行之后。
- **旧片段（引文）**：

```markdown
- **通过标准**：A–F 全过 + 无「未归因项」→ 可交 T1'（**不代 GN-004 裁决**）。
```

- **新片段（完整可粘贴）**：

```markdown
- **通过标准**：A–F 全过 + 无「未归因项」→ 可交 T1'（**不代 GN-004 裁决**）。

### 17.11 追加：WP14 抗灾不变量（修复轮 · append-only，2026-11-04）

| 项 | 内容 |
|---|---|
| 工作包 | **WP14 抗灾不变量（FC27）** |
| 设计 owner | **C 叶**（本修复轮；写 `18A` + `_refine_fragments/C_intent_fc27.md`） |
| 执行 owner | **单一 owner**（GL 指定；建议 T7.14 执行叶；**不得 A/B/C/D 各自宣称 FC27**） |
| 写面（规划期） | `18A` + `_refine_fragments/C_intent_fc27.md` |
| 执行证据 | `evidence/cui_anti_disaster/*`（`modules/模块14_崔判官系统/evidence`） |
| 前置 | **WP7 + WP8 + WP9(opencode)**；**不依赖 WP10/WP11/WP12** |
| 任务 | **T7.14**（`tasks §9.1`） |
| 闭环 | FC27-A..E 全 pass + 红先证 + 器械自检 + 人类 `[V]` |
| 拓扑影响 | **MIS-R1 仍为 {A,B,C,D}**；WP14 不新增顶层空壳叶，执行由 T7.14 单一 owner 承接 |

> **理由**：FC27 是结果级抗灾判据，不能挂 WP8（实现）或 WP13（验证）成为子项；WP14 允许 WP7+WP8+WP9(opencode) 后立即执行，先于 Rust/IDE/开源，保持 V1 抗灾重心。
```

- **理由**：拓扑追加 WP14；不破坏现有 MIS/不造空壳层。
- **oracle**：`grep "17.11 追加：WP14" topology.md` 命中；`grep "MIS-R1 仍为 {A,B,C,D}" topology.md` 命中。

---

## 八、`tasks.md`

### P-C-42 · `tasks.md` · §9.1 追加 T7.14

- **节/锚**：`### 9.1 T7（WP7–WP13）任务清单` 的 T7.13 行之后。
- **旧片段（引文）**：

```markdown
- [ ] **T7.13 WP13 收口自检**（静态断言 `SA-U-*`/`SA-B-*` + 证据包 + 未判定清单；**不代 GN-004**）　依赖 T7.12　`[S]` P7-VERIFY　判据 FC19–FC26（就绪）　回退：保留未闭合项
```

- **新片段（完整可粘贴）**：

```markdown
- [ ] **T7.13 WP13 收口自检**（静态断言 `SA-U-*`/`SA-B-*` + 证据包 + 未判定清单；**不代 GN-004**）　依赖 T7.12　`[S]` P7-VERIFY　判据 FC19–FC26（就绪）　回退：保留未闭合项
- [ ] **T7.14 WP14 FC27 抗灾不变量**（RTO/SA/稀疏恢复/事件保真/五时点 coverage；证据 `evidence/cui_anti_disaster/*`）　依赖 T7.1/T7.3/T7.5　`[P]` P7-ANTI　判据 FC27　回退：任一项 `UNDECIDABLE` ⇒ WP14 未闭合
```

- **理由**：T7.14 单点任务。
- **oracle**：`grep "T7.14 WP14 FC27" tasks.md` 命中。

---

### P-C-43 · `tasks.md` · §9.1 计数

- **节/锚**：`### 9.1` 表下 `> **计数**` 行。
- **旧片段（引文）**：

```markdown
> **计数**：`T7 = 13`；旧 47 + 新 13 = **60 task**（v3 口径）。复算：统计 `^\s*-\s*\[[ xX]\]\s+\*\*T7\.\d+` → 13。
```

- **新片段（完整可粘贴）**：

```markdown
> **计数**：`T7 = 14`；旧 47 + 新 14 = **61 task**（v4 口径）。复算：统计 `^\s*-\s*\[[ xX]\]\s+\*\*T7\.\d+` → 14。
```

- **理由**：计数与新增任务一致。
- **oracle**：`grep "T7 = 14" tasks.md` 与 `grep "61 task" tasks.md` 命中。

---

### P-C-44 · `tasks.md` · §9.2 追加 P7-ANTI

- **节/锚**：`### 9.2 [P] 并行合法性依据` 表 P7-VERIFY 行之后。
- **旧片段（引文）**：

```markdown
| **P7-VERIFY** | T7.12/T7.13 **严格后置**，消费全部产物；runner stdlib、不连 4096/8770、无 kill、≤5min |
```

- **新片段（完整可粘贴）**：

```markdown
| **P7-VERIFY** | T7.12/T7.13 **严格后置**，消费全部产物；runner stdlib、不连 4096/8770、无 kill、≤5min |
| **P7-ANTI** | T7.14 写 `evidence/cui_anti_disaster/**` + benchmark/注入脚本（执行期）；读 core/root/adapter；**严格后置于 T7.3/T7.5**；**不依赖 T7.8/T7.9/T7.10**；单次 ≤5min、无 kill、不碰 4096/8770 |
```

- **理由**：WP14 并行合法性 + 前置不扩到 Rust/IDE/开源。
- **oracle**：`grep "P7-ANTI" tasks.md` 命中。

---

### P-C-45 · `tasks.md` · §9.3 台账追加 T7.14（待启动）

- **节/锚**：`### 9.3 逐次委派台账` 表 GL-REFINE 行之后。
- **旧片段（引文）**：

```markdown
| **GL-REFINE** | — | **主线程（非 subagent）** | 合并 + 自审 + 15 就绪包 | 只传受保护内容 + 各叶回报 | 四件套/`_contract §14`/`06 §U`/`04 §10`/`15` | 本目录 | 保留叶产物，不覆盖 | 锚点一致性包 / GL | 主线程（非 subagent） | 进行中（合并/自审） |
```

- **新片段（完整可粘贴）**：

```markdown
| **GL-REFINE** | — | **主线程（非 subagent）** | 合并 + 自审 + 15 就绪包 | 只传受保护内容 + 各叶回报 | 四件套/`_contract §14`/`06 §U`/`04 §10`/`15` | 本目录 | 保留叶产物，不覆盖 | 锚点一致性包 / GL | 主线程（非 subagent） | 进行中（合并/自审） |
| **T7.14（WP14）** | P7-ANTI | `general`（执行期）/ C（设计） | FC27 抗灾不变量（RTO/SA/稀疏/事件/五时点） | `_contract §14` + `14 FC27` + `18A` | `evidence/cui_anti_disaster/*` + `index.json` | `tasks §九` + `note §一` | 任一项 `UNDECIDABLE` ⇒ WP14 未闭合 | 抗灾不变量包 / WP14 | 待回填（启动后填入真实拉起 ID） | 待启动 |
```

- **理由**：台账登记 T7.14；不编造 `ses_` ID。
- **oracle**：`grep "T7.14（WP14）" tasks.md` 命中；该行 `actual agent id` 为“待回填”。

---

### P-C-46 · `tasks.md` · §9.4 双通道计划

- **节/锚**：`### 9.4 双通道测试计划` 表 WP13 行之后。
- **旧片段（引文）**：

```markdown
| **WP13 验证/红队** | `RT-U-01..14` + 覆盖矩阵 + 红先证/自检 | `RT-U-05/14` + 全部 `B-U` | 本目录 + `evidence/` |
```

- **新片段（完整可粘贴）**：

```markdown
| **WP13 验证/红队** | `RT-U-01..14` + 覆盖矩阵 + 红先证/自检 | `RT-U-05/14` + 全部 `B-U` | 本目录 + `evidence/` |
| **WP14 抗灾不变量** | `A-ANTI-01..05`（RTO/SA/稀疏/事件/五时点） | `B-ANTI-01..05`（提示词注入 + 崩溃/回滚/事件/五时点） | `evidence/cui_anti_disaster/*` + `index.json` |
```

- **理由**：双通道计划覆盖 WP14。
- **oracle**：`grep "WP14 抗灾不变量" tasks.md` 命中；`A-ANTI/B-ANTI` 同现。

---

### P-C-47 · `tasks.md` · §9.5 交接状态

- **节/锚**：`### 9.5 交接状态` 的 `(2)` / `(3)`。
- **旧片段（引文）**：

```markdown
- **(2) 交接状态**：**T7.1–T7.13 未开始；细化文档已落盘；FC19–FC26 / WP7–WP13 双向覆盖完成；GN-004 T1' 未执行；V1.1 待人类裁决** · 三值 = **未闭合**。
- **(3) 最终结果**：新增 13 task（T7.1–T7.13）+ P7 组 + 四条真实 `task_id` + 双通道计划；未闭合项 = **WP7–WP13 实现未开始、T1' 未执行、旧模块迁移未实施**；接续入口 = `15_GN004_READINESS.md` → `topology §十七` → T7.1。
```

- **新片段（完整可粘贴）**：

```markdown
- **(2) 交接状态**：**T7.1–T7.14 未开始；细化文档已落盘；FC19–FC27 / WP7–WP14 双向覆盖完成；GN-004 T1' 未执行；V1.1 待人类裁决** · 三值 = **未闭合**（FC27 = `未闭合`；RTO/SA = `[未实测]`）。
- **(3) 最终结果**：新增 14 task（T7.1–T7.14）+ P7 组 + 四条真实 `task_id` + 双通道计划；未闭合项 = **WP7–WP14 实现未开始、T1' 未执行、旧模块迁移未实施、FC27 RTO/SA 未实测**；接续入口 = `15_GN004_READINESS.md` → `topology §十七` → T7.1 / T7.14。
```

- **理由**：交接状态覆盖 T7.14/FC27。
- **oracle**：`grep "T7.1–T7.14" tasks.md` 与 `grep "FC27 RTO/SA 未实测" tasks.md` 命中。

---

## 九、`18_意图漂移与过度建设审查.md`

### P-C-48 · `18` · §四 标题

- **节/锚**：`## 四、must-have / defer / remove 表（V1.1 口径）`。
- **旧片段（引文）**：

```markdown
## 四、must-have / defer / remove 表（V1.1 口径）
```

- **新片段（完整可粘贴）**：

```markdown
## 四、must-have / defer / remove 表（全范围保留 · 分阶段交付：V1 / V1.1 / V2）
```

- **理由**：人类裁决“不收敛范围”，改为阶段化。
- **oracle**：`grep "全范围保留 · 分阶段交付" 18...md` 命中。

---

### P-C-49 · `18` · §4.1 FC27 行

- **节/锚**：`### 4.1 V1.1 必须保留（must-have）` 表 FC27 行。
- **旧片段（引文）**：

```markdown
| **抗灾闭合判据（新 `FC27`）**：RTO + SA + 仅回滚受影响路径 + 邻域不变 | H-01 must fix | WP8/WP13 |
```

- **新片段（完整可粘贴）**：

```markdown
| **抗灾闭合判据（新 `FC27`）**：RTO（`rto_k=7` p95≤10ms / Δ=100 p50≤500ms）+ SA（`R(D)=a/D+b` 复算 + 最终 root）+ 稀疏恢复（目标 MD5 复原 + 邻域/排除面不变 + 只回滚 affected）+ 事件保真（≥99.9% + bash partial）+ 五时点/coverage 灾难可达性 | H-01 must fix；**V1 硬门** | **WP14 / T7.14** |
```

- **理由**：FC27 五项完整；承载 WP14（非 WP8/WP13）。
- **oracle**：`grep "WP14 / T7.14" 18...md` 命中；该行含五项。

---

### P-C-50a · `18` · §4.2 标题

- **节/锚**：`### 4.2 可延后（defer → V2 / V1.1）`。
- **旧片段（引文）**：

```markdown
### 4.2 可延后（defer → V2 / V1.1）
```

- **新片段（完整可粘贴）**：

```markdown
### 4.2 分阶段后置（V1.1 / V2；不删除）
```

- **理由**：不是 defer 删项，而是阶段化。
- **oracle**：`grep "分阶段后置" 18...md` 命中。

---

### P-C-50b · `18` · §4.3 标题

- **节/锚**：`### 4.3 应移出 V1 范围（remove from V1 scope，历史/设计附录保留，不删记录）`。
- **旧片段（引文）**：

```markdown
### 4.3 应移出 V1 范围（remove from V1 scope，历史/设计附录保留，不删记录）
```

- **新片段（完整可粘贴）**：

```markdown
### 4.3 V1 不设为硬门（保留于全范围；不删除）
```

- **理由**：删“remove”语义，保留全范围。
- **oracle**：`grep "V1 不设为硬门" 18...md` 命中。

---

### P-C-50c · `18` · §4.3 表后追加 4.4 分阶段矩阵

- **节/锚**：`### 4.3` 表最后一行 `| 「平台先行、安全网后置」的默认序列 | ... |` 之后。
- **旧片段（引文）**：

```markdown
| 「平台先行、安全网后置」的默认序列 | 改为「统一 core 的 opencode 适配器先行交付最小安全网」——**须人类 `[V]`**（S-05） |
```

- **新片段（完整可粘贴）**：

```markdown
| 「平台先行、安全网后置」的默认序列 | 改为「统一 core 的 opencode 适配器先行交付最小安全网」——**须人类 `[V]`**（S-05） |

### 4.4 分阶段交付矩阵（全范围保留；V1 重心 = 抗灾）

| 项 | V1（抗灾安全网） | V1.1 | V2 | 说明 |
|---|---|---|---|---|
| **FC27 抗灾不变量** | **✅ 必含、V1 硬门** | 重测/加固 | — | WP14 / T7.14 |
| `cui.core` 7 子模块 + 13 端口（9 必需） | **✅ 必含** | — | — | 抗灾语义唯一落点 |
| 分层 root **最小机制**（目录级 Merkle / O(Δ) + 子树复用 + 确定性 root） | **✅ 必含** | — | — | HAMT 位图可后置 |
| HAMT 位图 / 碰撞桶 / `MAX_DEPTH=13` / `PROOF_MAX_BYTES=64KiB` | **seam 保留**；不作为 V1 门 | ✅ 活性/验收 | 视消费者 | **不删除** |
| 分片 `split/merge` / `ShardLease` / `fencing_token` / quorum | `shard_count=1`；v1 拒绝 split/merge | — | ✅ | **不删除** |
| cluster / 分布式 GC / 跨实例去重 | 不启用 | — | ✅ | **不删除** |
| Rust native（FC22b） | **纯 Python + C 库** | ✅ benchmark-gated 对拍 | — | **不删除** |
| 开源发布就绪 | 内部六边形纯度（FC20） | ✅ 发布就绪 | — | **不删除** |
| IDE 时间线 action 级 | 接口 seam；旧 baseline 可用 | ✅ 产品交付 | — | **不删除**；不阻塞抗灾 |
| eurekaagent adapter 实现 | 接口 + opencode adapter V1 | ✅ 产品实现 | — | **不删除** |
| `cui.adapters.git` 只读 export | seam | ✅ | — | **不删除** |
| 4 个可选端口作为闭合门 | **不作为 V1 门**（9 必需） | 消费者就绪 | — | **不删除** |
| 550k unique-blob | **≤600s / ≤150MB**（V1 硬门） | ≤300s（Rust 后目标） | — | 单点化；跨 `19` |
| `19_性能预注册专项.md` / `20_测试与红队升级.md` | **✅ V1 门** | — | — | 21.7 追加要求 |

> **V1 重心**：FC27 + 最小安全网（WP7+WP8+WP9(opencode)+WP14）；平台/IDE/开源/Rust 不得把抗灾门后置。
```

- **理由**：在 18 本体登记分阶段矩阵；保留全范围。
- **oracle**：`grep "### 4.4 分阶段交付矩阵" 18...md` 命中；表中 14 行齐。

---

### P-C-51 · `18` · §五 精确条目（1/2/6/11 + 新增 13）

- **节/锚**：`## 五、建议 spec 修改（精确条目）` 的第 1、2、6、11 条；在第 12 条后追加第 13 条。
- **旧片段（引文）**：

```markdown
1. **`_contract §14.3` / `spec §16.2` / `checklist §10.1`**：追加 **`FC27 抗灾不变量`**（挂 WP8 或新 WP14）：①RTO（单路径 K=7 ≤10ms、整断面 Δ=100 ≤500ms，重测后 `[实证]`）；②SA（`R(D)=a/D+b` 可复算 + 按最终 root 的 SA）；③稀疏恢复（目标路径 MD5 复原 + 邻域/排除面 MD5 不变）。证据落点 `evidence/cui_anti_disaster/*.json`。
2. **`_contract §14.4` / `14 §4.1`**：修正 FC8/FC5 吸收映射——`FC8` 的 SA **不由 FC19+FC20 承接**，显式指向 `FC27`；`FC5` 的「只回滚受影响路径+邻域 MD5」亦指向 `FC27`。删除「已被新 FC 吸收」中过宽表述。
```

```markdown
6. **`06 §U.3` / `12 §3.3`（checkpoint 端口）**：`cui.core.checkpoint` **只保留「mandatory checkpoint 集合不可减（I-G7）」不变量**；五时点枚举 `{geass_*/homura_*/gn004_*}` 移出 core，改由 `HostPort` 注入触发 id；core 用惰性 `trigger_id: str`。同步改 `FC20 item 5` 与 `FC21 item 3`。
```

```markdown
11. **`topology §17.5` / `tasks §9`**：若人类采纳 S-05，追加「统一 core 的 `opencode` 适配器 + `FC27` 先行」里程碑（不恢复双底座）。**须人类 `[V]`**。
12. **`15_GN004_READINESS.md` §7**：补登 U-11「RTO/SA 无新 FC 承载」、U-12「300s/600s 口径不一致」并指向 `FC27`/§五-7。
```

- **新片段（完整可粘贴）**：

```markdown
1. **`_contract §14.3` / `spec §16.2` / `checklist §10.1`**：追加 **`FC27 抗灾不变量`**（挂 **新 `WP14` / `T7.14`**）：①RTO（单路径 `rto_k=7` p95 ≤10ms、整断面 Δ=100 p50 ≤500ms，重测后 `[实证]`，未测 `[未实测]`）；②SA（`R(D)=a/D+b` 可复算 + 按最终 root 的 SA；不由 FC19+FC20 吸收）；③稀疏恢复（目标路径 MD5 复原 + 邻域/排除面 MD5 不变 + 只回滚 affected）；④事件保真（工具写 ≥99.9% + bash 恒 partial）；⑤五时点/coverage 灾难可达性（protected/unprotected 可解释 + 三值不假 complete）。证据落点 `evidence/cui_anti_disaster/{rto,sa,sparse_recovery,event_fidelity,five_timepoint_coverage}.json` + `index.json`。
2. **`_contract §14.4` / `14 §4.1`**：修正 FC8/FC5 吸收映射——`FC8` 的 SA **不由 FC19+FC20 承接**，显式指向 `FC27-B`；`FC5` 的「只回滚受影响路径+邻域 MD5/事件保真/五时点」显式指向 `FC27-C/D/E`。FC5/FC8 标“部分吸收”；删除「已被 FC19+FC20 完整吸收」过宽表述；旧 FC 行不删除。
6. **`06 §U.3` / `12 §3.3`（checkpoint 端口）**：`cui.core.checkpoint` **只保留「mandatory checkpoint 集合不可减（I-G7）」不变量**；五时点枚举 `{geass_*/homura_*/gn004_*}` 移出 core，改由 `HostPort.trigger_id(event) -> str | None` 注入**不透明 `trigger_id`**；core 用 `trigger_id: str`，不解释枚举。P5（60s/90d/K=7）与 risk 权重/`r_hi`/`R(D)`/σ 参数由 `SettingsPort` / 适配器 / `GovernancePort` 注入；core 只收参数。同步改 `FC20 item 5` 与 `FC21 item 3`，并同步 `spec §16.3`。
11. **`topology §17.11` / `tasks §9`**：追加 **WP14 抗灾不变量 + T7.14**；WP14 前置 = WP7+WP8+WP9(opencode)，**不依赖 WP10/WP11/WP12**；先交付「统一 core 的 `opencode` 适配器 + FC27」最小安全网（不恢复双底座）。**须人类 `[V]`**。
12. **`15_GN004_READINESS.md` §7**：补登 U-11「RTO/SA 无新 FC 承载」、U-12「300s/600s 口径不一致」并指向 `FC27`/§五-7；补 U-13「FC27 RTO/SA 未实测」、U-14「五时点 live 执行器未接」。
13. **`19_性能预注册专项.md` / `20_测试与红队升级.md`**（GL-FIX-FULL 统筹）：把 `A-ANTI-01..05` / `B-ANTI-01..05` / `RT-ANTI-01..05`（建议）的假设、指标、阈值、样本量、null/对照、红先证、停止规则、时间戳、覆盖矩阵落盘；不得只留模板。**跨引用见 `18A §六`。**
```

- **理由**：精确条目更新为 WP14/T7.14 + 五项 + 下移 + 19/20。
- **oracle**：`grep "新 \`WP14\` / \`T7.14\`" 18...md` 命中；`grep "19_性能预注册专项" 18...md` 命中。

---

### P-C-52 · `18` · §〇 结论与 §六 末追加修复登记

- **节/锚**：`## 〇、六字段摘要` 的“4. 结论等级”段之后；`## 六、未独立验证项` 末尾。
- **旧片段（引文）**：

```markdown
**阻断（针对 V1.1 冻结）｜HARD=1（H-01）；SOFT=8；NIT=5。** 硬性红线（假闭合/越级宣称）**未触发**——spec 全程标「未闭合」、`15 §8` 明确「不自称 HARD 清零」、`note §4` 记录 T1' 三条审查，纪律面干净；但**方向层存在 1 项与 CUI 核心意图冲突的缺口**，须在 V1.1 冻结前修正或由人类明示「已知悉，按原方向继续」。
```

```markdown
> **本报告不宣称闭合、不代人类 `[V]`、不代 GN-004 T1'/T3 裁决。** 结论等级 = **阻断（针对 V1.1 冻结）**：HARD=1（H-01）须冻结前修正或由人类明示「已知悉，按原方向继续」；SOFT=8（含 S-05 漂移信号须送达人）；NIT=5。
```

- **新片段（完整可粘贴）**：

```markdown
**阻断（针对 V1.1 冻结）｜HARD=1（H-01）；SOFT=8；NIT=5。** 硬性红线（假闭合/越级宣称）**未触发**——spec 全程标「未闭合」、`15 §8` 明确「不自称 HARD 清零」、`note §4` 记录 T1' 三条审查，纪律面干净；但**方向层存在 1 项与 CUI 核心意图冲突的缺口**，须在 V1.1 冻结前修正或由人类明示「已知悉，按原方向继续」。

> **2026-11-04 追加裁决登记（GL-FIX-FULL）**：人类选择“全方位修完、不收敛范围”；H-01 进入 **FC27 抗灾不变量**修复（方案 = `18A_意图与FC27修复方案.md` + `_refine_fragments/C_intent_fc27.md`）。本报告原文保留；修复完成前 V1.1 仍未过门。
```

```markdown
> **本报告不宣称闭合、不代人类 `[V]`、不代 GN-004 T1'/T3 裁决。** 结论等级 = **阻断（针对 V1.1 冻结）**：HARD=1（H-01）须冻结前修正或由人类明示「已知悉，按原方向继续」；SOFT=8（含 S-05 漂移信号须送达人）；NIT=5。

> **修复登记（append-only）**：H-01 的修复方案 = `18A` + `C_intent_fc27.md`；**FC27 初始三值 = `未闭合`；RTO/SA = `[未实测]`**。本报告不因修复方案存在而改变“阻断（针对 V1.1 冻结）”结论；待 GN-004 复审 + 人类 `[V]`。
```

- **理由**：保留原审查结论；追加修复登记；不制造“已闭合”印象。
- **oracle**：`grep "2026-11-04 追加裁决登记" 18...md` 与 `grep "修复登记（append-only）" 18...md` 命中。

---

## 十、Patch 统计与未覆盖说明

| 文件 | patch 数 | patch id |
|---|---|---|
| `_contract.md` | 8 | P-C-01..08 |
| `spec.md` | 6（含 14a/14b） | P-C-09..14 |
| `checklist.md` | 7 | P-C-15..21 |
| `14_统一底座_验证与红队.md` | 15（含 29a/29b） | P-C-22..35 |
| `06_工程规格.md` | 2 | P-C-36..37 |
| `12_统一底座_运行时与适配器.md` | 4（含 40a/40b） | P-C-38..40 |
| `topology.md` | 1 | P-C-41 |
| `tasks.md` | 6 | P-C-42..47 |
| `18_意图漂移与过度建设审查.md` | 6（含 50a/50b/50c） | P-C-48..52 |

**未在本清单内**：

- `11_统一底座_架构与存储.md`：本叶只要求 FC27/WP14 与 core 下移；`11` 的 HAMT/root 细节由 A 叶与算法修复叶维护。若 GL 需要把 FC27 的 `rto_k=7`/SA 口径回填 `11`，按 `18A §2` 文本追加即可。
- `15_GN004_READINESS.md`：由 GL 组装；本清单只在 `18 §五-12` 给出应补条目（U-11..U-14）。
- `19` / `20`：由 GL-FIX-FULL 统筹产出；本清单只给交叉引用与 FC27 级 oracle，不代写。
- `04_测试与红队.md` / `scenarios/**`：执行期由 20/WP13 落 YAML；本清单不直接改，避免与 D 叶/执行叶写面冲突。

> **声明**：本文件只写 patch 与 FC27 级 oracle；**未跑任何产品测试/benchmark**；**FC27 = 未闭合；RTO/SA = `[未实测]`**；**不宣称 V1.1 闭合/通过**；不代 GN-004 裁决；不代人类 `[V]`。
