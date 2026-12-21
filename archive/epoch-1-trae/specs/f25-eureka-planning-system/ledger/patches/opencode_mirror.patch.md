# Patch · `.opencode/skills` 镜像同步（V4-2 + V4-9）

> **性质**：越界 patch（`.opencode/skills/**` 属 f23 独占写面，f25 不直写）。**未应用**。由 f23 owner 在 s0401 闸门后应用，使 `.opencode` 与 `.eureka` 两副本同文。
> **授权依据**：V4-2（G3 无描述）、V4-9（P2/C1 拆文件）。DECISION_ALIGNMENT 明确「`.opencode/skills/G3/**` 属 f23 独占，需协同」。
> **纪律**：双副本同文；只改下列三处，不动他 skill。

## 1) `.opencode/skills/G3-gn004-eurekaspec-review/SKILL.md`

BEFORE（frontmatter）：
```yaml
---
name: G3-gn004-eurekaspec-review
description: "-"
---
```
AFTER：
```yaml
---
name: G3-gn004-eurekaspec-review
---
```
理由（V4-2 实测）：`opencode/packages/core/src/skill.ts` 中 `description: Schema.String.optional`——**`"-"` 是普通非空字符串**，loader 不视为空；「无描述」须**删去字段**（frontmatter 仍合法）。删后 `description = undefined`，`Skill.fmt` 不列入 available_skills（隔离召回）。

## 2) `.opencode/skills/X4-kongming-spec-forge/SKILL.md`

BEFORE（深页索引 D4 行 + §七尾指针）：
```
| **D4 生命周期与装配** | [references/生命周期与装配.md](references/生命周期与装配.md) | 进入/维持/释放/重入；装配接缝 | 按下-立起-释放-重入、段与装配、三装配者、重入指路牌、装配登记（S0-*/S1-*/G1/G2/M4 装配正文） |
...
> 细则（上下文压缩后如何恢复、装配接缝、重入指路牌写法）见 D4；**装配登记小节已在 D4 §五 完成 MIS-1 单写合并**（S0-*/S1-*/G1/G2/M4 装配正文）。
```
AFTER：与 `.eureka` 版一致——
```
| **D4 生命周期与装配** | [references/生命周期与装配.md](references/生命周期与装配.md) | 进入/维持/释放/重入；装配接缝 | 按下-立起-释放-重入、段与装配、三装配者、重入指路牌、装配接缝指针（装配正文见 D5） |
| **D5 装配登记** | [references/装配登记.md](references/装配登记.md) | 装配收口（挂点 / 触发语 / 产出契约 / 接缝守恒） | S0-*/S1-*/G1/G2/M4 装配正文、D1/D2/D5/D6 跨治理族硬约束、加载降级（**C1 自有写面，V4-9 拆出以保 MIS-1=6**） |
...
> 细则（上下文压缩后如何恢复、装配接缝、重入指路牌写法）见 D4；**装配正文（S0-*/S1-*/G1/G2/M4）已在 D5 `references/装配登记.md` 独立单写**（V4-9 拆出，C1 自有写面，与 P2 深页文件不相交 → MIS-1=6 为真）。
```

## 3) `.opencode/skills/X4-kongming-spec-forge/references/生命周期与装配.md`

BEFORE：`## 五、装配登记（MIS-1 单写，2026-11-02 已合并）` 起整段装配正文（表 A1~A6 + 5.1/5.2/5.3）。
AFTER：与 `.eureka` 版一致——§五 改为指针：
```
## 五、装配登记（已拆出 → `references/装配登记.md`，C1 自有）

> **拆分说明（V4-9，2026-11-07）**：...（见 `.eureka` 版同段）...
>
> 装配正文见 [references/装配登记.md](装配登记.md)（台账正本 = 支线 `ledger/c1_assembly.md`）。本页不再承载装配正文（避免 P2↔C1 同文件双写）。
```
并同步 §六 结论（改「装配正文已拆至 `references/装配登记.md`」）。

## 4) `.opencode/skills/X4-kongming-spec-forge/references/装配登记.md`（新增）

新建文件，内容 = `.eureka/skills/X4-kongming-spec-forge/references/装配登记.md` 逐字同文（D5 装配正文）。**权威来源 = `.eureka` 版**（产品侧）；本文件为其 dev 侧镜像。

## 应用后验收（机判）

1. 两副本同文：`Get-FileHash` 对 `SKILL.md` / `references/生命周期与装配.md` / `references/装配登记.md` 三对 = 逐对相等。
2. G3 frontmatter 行数 = 3（`---` / `name` / `---`），无 `description`。
3. `config_loader` 载入 G3：`description` 为 `undefined`（不入 available_skills 列表）。
4. `topology.md` MIS-1=6 复算：P2 4 深页 vs C1 `装配登记.md` 写面不相交。

## 回退

恢复 `.opencode` 三文件改前字节（G3 恢复 `description: "-"`；X4 SKILL/生命周期恢复合并态；删除新增 `装配登记.md`）。`.eureka` 侧不动。

---

## 应用状态：**已应用（W1-A2，2026-11-08）**

> 执行记录 = [ledger/w1a2_opencode_mirror.md](../w1a2_opencode_mirror.md)。s0401 判定 `ALLOWED`（受控定向写 + 改前字节备份）。

- **同文校验 4/4 PASS**（`.opencode` = `.eureka` MD5）：SKILL.md `4008ba5f…`；生命周期与装配.md `82cfc931…`；装配登记.md `02df9f99…`；G3 SKILL.md `8208233f…`。
- **G3 frontmatter**：3 行、无 `description`、YAML 合法。
- **canonical/短名**：四文件零 bare 旧短名；D1~D5 链接全解析。
- **未落**：H2 三语 i18n（f26 域）仍待应用；行为面召回隔离未跑 live = `当前不可判定`。
- **不宣称闭合**：镜像同文 ≠ C4/C1/f25 闭合。
