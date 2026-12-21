# W1-A2 · `.opencode` skill 镜像落地记录（V4-2 + V4-9）

> **性质**：W1-A 产出的 `.opencode/skills` 镜像 patch 的**落地执行 + 校验记录**。按 V4-1/V4-2/V4-9 裁决与主线程委派，将 `.eureka`（权威）镜像同步到 `.opencode`（dev 侧）。**不宣称 C4 / C1 / H3 / V4 / f25 任一闭合**；**不碰 `public/` / `current-note.md` / `modules/` 产品码 / 用户 `DECISION_SHEET.md`**。
> **写面**：`f25/ledger/**`（本文件 + `patches/opencode_mirror.patch.md` 应用状态 + `tasks.md` append）+ 授权镜像目标 `.opencode/skills/{G3,X4}`（4 文件）。**未跑 live / 未起 dev / 未测资源**。
> **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` 原文（路径 `.trae/specs/f25-eureka-planning-system/`）+ 同目录 `note.md`；读取时间 2026-11-08（静态）。
> **task_id**：本叶 = 主线程委派（W1-A2）；无独立 task 工具返回 `task_id`，按「主线程内联 / 委派叶」处置，未自造 ID。
> **wall**：纯静态文件作业（字节镜像 + hash/格式校验）；无 live / 无 dev / 无资源测试 / 无无界循环。装置耗时登记为文档与文件整理，不作任何产品判据（§4.13 v46）。

---

## 〇、首屏结论

1. **镜像已落地**：`.opencode/skills` 4 文件与 `.eureka` 对应副本**逐对 MD5 相等**（4/4 PASS）。
2. **V4-2（G3 无描述）**：`.opencode/skills/G3-gn004-eurekaspec-review/SKILL.md` frontmatter 现为 3 行（`---` / `name` / `---`），**无 `description`**；YAML 解析合法，keys = `[name]`。
3. **V4-9（P2/C1 拆分镜像）**：`.opencode` X4 已与 `.eureka` 同文——`SKILL.md` 增 D5 行、D4 行改指针、§七尾指针同步；`references/生命周期与装配.md` §五改为指针；**新增 `references/装配登记.md`**（C1 自有）。
4. **canonical 一致**：四文件无 bare 旧短名（`kongming-spec-forge` / `gn004-eurekaspec-review` 无前缀形态命中 = 0）；D1~D5 交叉链接全部解析成功。
5. **加载面**：`.opencode/opencode.json` 未改（仅 `instructions: .opencode/rules/*.md`；skill 由目录源自动发现），未触碰其它 skill。
6. **未闭合声明**：H2 三语 i18n load-target patch（f26 域）**仍未应用**；dev 侧 G3 召回隔离「两副本同改」前置**已成立**，但隔离效果属行为面，**未跑 live = 当前不可判定**。**f25 整体 `未闭合`。**

---

## 一、s0401 写前闸门判定

| 项 | 判定 |
|---|---|
| 目标 | `.opencode/skills/G3-gn004-eurekaspec-review/SKILL.md`、`.opencode/skills/X4-kongming-spec-forge/{SKILL.md, references/生命周期与装配.md, references/装配登记.md}` |
| 场景归类 | **非免检通行区**（`modules/`/`tests/`/`global_mock/`）、**非枚举核心资产**（`public/`/`.trae/rules/`/全局 `AGENTS.md`/入口文件）、**非跨模块破坏性批处理**、**非工程交接锚点**。属 dev 侧加载面 skill 定义的**受控定向写**（f23 域；本叶获主线程显式委派「按 V4-1/V4-2/V4-9 落地镜像 patch」） |
| 判定 | **ALLOWED**（最小补丁：仅 3 个 X4 文件 + 1 个 G3 文件，不动他 skill；改前字节备份为回滚锚点） |
| 回滚锚点（EC-1） | `C:\Users\jopsa\AppData\Local\Temp\opencode\w1a2_backup\`（改前 3 文件副本）+ 下表 BEFORE 哈希 |

> 注：`.opencode/skills/**` 按 f25-W1-A 记录属 f23 独占写面。本叶写前已存**改前字节备份 + BEFORE 哈希**；若主线程/f23 owner 判定该写仍须回退，按 §五 回滚锚点逐字恢复，`.eureka` 侧不动。

---

## 二、差异核对（改前）与改法

**改前实测（Python MD5）**：X4 三文件 `拆点与拓扑.md` / `四锚规范.md` / `自检视图.md` **已与 `.eureka` 逐对 SAME**；仅以下 4 文件 DIFF/MISSING。

| # | 文件（`.opencode`） | 改前状态 | 改前 MD5 | 改法 |
|---|---|---|---|---|
| 1 | `X4.../SKILL.md` | DIFF（缺 D5 行；D4 行与 §七尾指针为合并态） | `84de92b6ce2ff75ff37b77db8f68e439` | 镜像 `.eureka` 同文（D4 行→指针；+D5 行；§七尾→D5 指针） |
| 2 | `X4.../references/生命周期与装配.md` | DIFF（§五 = 装配正文全文，105 行） | `3ef9717c66410748290bbe737df33204` | 镜像 `.eureka` 同文（§五→指针 + §六结论改拆分口径，65 行） |
| 3 | `X4.../references/装配登记.md` | **MISSING** | — | 新建，逐字同 `.eureka` D5 装配正文（51 行） |
| 4 | `G3.../SKILL.md` | DIFF（frontmatter 含 `description: "-"`） | `56faeb72a8fabe9db96d336a77a21fb3` | 镜像 `.eureka` 同文（frontmatter 删 description，3 行） |

**改法说明**：以 `.eureka` 侧（权威=产品侧）为源，按字节复制到 `.opencode` 侧。改前全文件统一 diff 已确认**唯一差异即为 V4-2/V4-9 目标行**（G3 仅 description 行；X4 SKILL 仅 D4/D5 与 §七尾两处；生命周期 §五/§六），故字节镜像 = 精确应用 patch，且天然满足「双副本同文」验收。

---

## 三、校验结果（改后，机判）

**双副本同文（hash）**：

| 文件 | `.opencode` MD5 | `.eureka` MD5 | 结果 |
|---|---|---|---|
| `X4.../SKILL.md` | `4008ba5f1caba126cccde7d41e176d34` | `4008ba5f1caba126cccde7d41e176d34` | PASS |
| `X4.../references/生命周期与装配.md` | `82cfc93126f61874649c430d83107cf2` | `82cfc93126f61874649c430d83107cf2` | PASS |
| `X4.../references/装配登记.md` | `02df9f99356aa6c88693b3c991ebb9af` | `02df9f99356aa6c88693b3c991ebb9af` | PASS |
| `G3.../SKILL.md` | `8208233f75fb124118f7f3fda7fbf21c` | `8208233f75fb124118f7f3fda7fbf21c` | PASS |

**其余静态校验**：

- **G3 frontmatter**：`['---','name: G3-gn004-eurekaspec-review','---','']`；`frontmatter_3_lines=True`；`has_description=False`；YAML `safe_load` 合法，keys=`['name']`。
- **X4 frontmatter**：YAML 合法，keys=`['name','description']`，`name=X4-kongming-spec-forge`（canonical）。
- **深页链接**：D1~D5 五个 `references/*.md` 链接全部 `OK`（含新增 D5 `装配登记.md`）。
- **旧短名扫描**（四改动文件）：bare `kongming-spec-forge`=0、bare `gn004-eurekaspec-review`=0。
- **未触其它 skill**：仅上述 4 文件写入；`.opencode/skills` 其余目录无改动。

**加载面**：`.opencode/opencode.json` = `{"$schema":..., "instructions":[".opencode/rules/*.md"], "snapshot":false}`（读后未改）。该配置只声明 rules 加载；skill 由目录源（`.opencode/skills/*/SKILL.md`）自动发现，镜像在既有目录内，加载面不受影响。`skill.ts` loader 复核：`description` 为 `Schema.optional`——删字段后 `description=undefined`（V4-2 语义成立），`"-"` 不会被视为空。

---

## 四、未落 / 残余（显式）

| 项 | 状态 | 说明 |
|---|---|---|
| **H2 三语 i18n load-target** | **未落（f26 域）** | `patches/h2_i18n_canonical.patch.md` 仍需 f26 owner 应用；本叶不碰 cherry i18n |
| **dev 侧 G3 召回隔离效果** | **当前不可判定** | 「两副本同改」前置现已成立；隔离效果属行为面，未跑 live |
| **C4 / C1 行为面 / H3 通道 B** | **未闭合 / 当前不可判定** | 镜像落地 ≠ 行为闭合；本叶不宣称 |
| **f25 整体 / V4** | **未闭合** | 语义冻结 + 镜像落地不改变总口径 |

> **不宣称**：本记录**不宣称**任何闭合；`未闭合` / `当前不可判定` 不得写成 PASS。**镜像同文 ≠ f25 闭合。**

---

## 五、回滚锚点（EC-1）

1. 停用镜像 → 用 `C:\Users\jopsa\AppData\Local\Temp\opencode\w1a2_backup\` 下 3 个改前副本覆盖回 `.opencode` 对应路径（G3 恢复 `description: "-"`；X4 SKILL / 生命周期恢复合并态）。
2. 删除新增 `.opencode/skills/X4-kongming-spec-forge/references/装配登记.md`。
3. `.eureka` 侧**不动**（权威源）。
4. 改前哈希见 §二；改后哈希见 §三，可用于逐文件核对。

---

## 六、三段交接

### (1) 工程过程
读 W1-A 冻结记录 + `opencode_mirror.patch.md` + 两 skill 双副本 + loader + `opencode.json` → 全量 MD5 diff 确认仅 V4-2/V4-9 残余 → s0401 判定 ALLOWED（备份）→ 以 `.eureka` 字节镜像 4 文件 → hash/YAML/链接/短名四类静态校验 → 写本记录 + append `patches/opencode_mirror.patch.md` 应用状态 + `tasks.md` v22。

### (2) 交接状态
`.opencode` X4（3 文件）与 G3（1 文件）**镜像已落地、4/4 同文**；G3 无描述且 frontmatter 合法；canonical 一致、零旧短名。H2 i18n 仍待 f26；行为面（召回隔离 / C4 / C1）`当前不可判定`。**f25 整体 `未闭合`。**

### (3) 最终结果
产物：本文件 + 4 个 `.opencode` 镜像文件（3 X4 + 1 G3）+ `patches/opencode_mirror.patch.md` 应用状态段 + `tasks.md v22` append。证据：§三 4/4 hash PASS + 静态校验全绿。回滚锚点：§五。**不宣称任何闭合。**
