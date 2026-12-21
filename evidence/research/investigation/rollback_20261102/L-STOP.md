# L-STOP：止血组合与回滚颗粒度档位（只读调查 + 方案设计）

> 叶：L-STOP（止血与颗粒度档位）。**本轮零写入产品面、零进程操作、零删除。**
> 结论分级标注：`[实证]` = 本轮源码/文件/命令直接读出；`[文档]` = 外部文档；`[推断]` = 由实证推导、未直接验证。
> 组级契约由 GL-RB 持有；本文只给可执行组合与档位，不做最终授权裁决。

---

## 0. 关键更正（必须先看）

**任务 A-3 的预期收益不成立。** `[实证]`

```
git -C D:\eureka_agent ls-files --others --exclude-standard -- opencode cherry-studio-v1.9 vscode
→ 恰 3 行：opencode/  cherry-studio-v1.9/  vscode/
```

三棵参考树**各自是嵌套 git 仓**，git 把它们在 `--others` 里折叠成 1 个目录条目（共 3 条），
**不会**展开为文件枚举。因此：

- 把它们加进真实仓 `.git/info/exclude`，对 `ls-files --others` 的降幅 ≈ **3 → 0 条（≈0%）**；
- 影子仓本来就没有逐文件快照它们（只有 gitlink / 跳过的区别），所以「丢失三棵树回滚能力」也不成立
  （**它们本来就不在影子仓的回滚范围内**）。

真正的 66k 来源（`[实证]`，按顶层目录统计）：

| 顶层目录 | untracked 文件数 |
|---|---|
| `modules/` | **66,299** |
| `.trae/` | 3,297（+ 非 ASCII 重复计 1,545 为编码分组假象） |
| `evidence/` | 399 |
| `理论基础/` | 227 |
| `.opencode/` | 202 |
| `.eureka/` | 102 |
| **全仓合计** | **72,412** |

⇒ 与「首步全量 stage 66k ≈56s」吻合的是 `modules/`，**不是**三参考仓。
`modules/` 内部构成（node_modules / dist / build 产物占比）本轮未测 → **当前不可判定**（见 §6）。

---

## 任务 A：止血组合

### A-1 项目级 `snapshot:false`（推荐：今天就能做的那一条）

**① schema 是否接受** `[实证]`
- v1（当前 `packages/opencode` 1.18.11 所走的配置面）：
  `opencode/packages/core/src/v1/config/config.ts:52-55` → `snapshot: Schema.optional(Schema.Boolean)`
  （描述原文：`... Defaults to true.`）
- `opencode/packages/opencode/src/config/config.ts:25` 直接 `import { ConfigV1 }`，`Info = ConfigV1.Info & {...}`（:111），
  解析走 `ConfigParse.schema(ConfigV1.Info, ...)`（:228）⇒ **`snapshot` 是合法键**。
- v2 面另有复数键 `snapshots`（`packages/core/src/snapshot.ts:126`，schema `packages/core/src/config.ts:66`），
  由 `v1/config/migrate.ts:47` 把 `snapshot → snapshots` 迁移。
  ⚠️ **两套键名不同**，写错键会被忽略（或 schema 报错）→ 落地前须确认运行期是 v1 还是 v2（§6 不可判定 1）。
  本文按组级契约给的 v1 行号（`snapshot/index.ts:169`）与 1.18.11 判断，**建议写单数键 `snapshot`**。

**② 项目级文件是否会被读到** `[实证]`
- `packages/opencode/src/config/config.ts:407-415` 通过 `ConfigPaths.files("opencode", ctx.directory, ctx.worktree)` 读项目文件；
  `:417-430` 对 `.opencode` 目录额外读 `opencode.json` / `opencode.jsonc`。
- 合并顺序 `:399-440`：global → 项目文件 → `.opencode` 文件（后者胜）⇒ **项目级可覆盖全局**。
- `:173-176` 注释：配置在 location 打开时读一次并缓存 ⇒ **已在跑的实例不会热更**，需重开/重启**本实例**。
- 读取点 `packages/opencode/src/snapshot/index.ts:167-170`：`return (yield* config.get()).snapshot !== false`。

**精确写入位置与片段（不要真写 —— 待授权）**
文件：`D:\eureka_agent\.opencode\opencode.json`
```json
{
  "$schema": "...(保持原值)...",
  "instructions": ["...(保持原值)..."],
  "snapshot": false
}
```
（若运行期确认为 v2，则键改 `"snapshots": false`；**不要同时写两个键**，避免 schema 严格模式报错。）

**影响面**
- 作用域 = `ctx.directory / ctx.worktree` 所属实例 ⇒ **只影响 cwd 为 `D:\eureka_agent` 的实例/支线**；
  其他 cwd 的项目、全局配置、其他用户目录**不受影响**。`[实证：InstanceState/InstanceContext 分桶]`
- 反向代价：本工程内**所有**会话失去文件回滚/撤销（不只是只读叶）——见 A-6 的「只给只读叶」评估（当前不可用）。

**授权点**：**需人类授权**（改项目级配置属跨支线共享面；`.opencode/` 是开发侧实际加载面）。
**风险**：低（纯开关，不改代码）；副作用是回滚能力消失。
**一句话机测判据**：配置写入并重开实例后，触发一次写工具，`%USERPROFILE%\.local\share\opencode\snapshot\global\<hash>\` 下
`index` mtime **不变**，且步骤墙钟回落到无 snapshot 基线。
**回滚**：删除该键（或置 `true`）并重开实例即可；影子仓未删，回滚能力立即恢复。

---

### A-2 清陈旧 `index.lock`

**事实复核** `[实证]`：`...\snapshot\global\ee07c444...\index.lock`，`Length=0`，`LastWriteTime=2026/10/17 14:46:06`。

**判据（三条同时满足才可删）**
1. 大小 = 0B；
2. mtime 已停滞（远早于当前，且与 `index` 的 mtime 差值不再变化）；
3. **无持有者**：不存在以该 `--git-dir` 为参数的 `git` 子进程；且该目录下无 `.git/index.lock` 之外的新生活跃产物。
   （`[实证]` 源码：影子仓由 `git --git-dir <gitdir> --work-tree <worktree>` 驱动，`snapshot/index.ts:75`；
   本进程互斥是 Effect flock（`:165`），**与 git 的 `index.lock` 不是同一把锁**。）

**风险**：若真有活进程正在 `git add`，删锁 → 两个 git 并发写 index → 索引损坏（可重建，但要重付全量 stage 成本）。
**跨实例协同**：**必需** —— 影子仓按 `Hash.fast(worktree)` 分桶（`:71`），**同 cwd 的所有实例共用同一影子仓同一把 git 锁**；
按 AGENTS §4.15：先发协同通告 → 取得各占用方 ack → 选避让窗口 → 只删该文件（`Remove-Item -LiteralPath`，**禁树杀/禁按名清场**）。
**回滚**：**无**（删了就删了）；但可**自愈**：下一次 capture 重建 index，首步全量 stage ≈ 66k / ≈56s（外推），随后回到 2.4s/次。
**授权点**：**需人类授权 + 需协同**（删除文件是破坏性动作；且属共享面）。
**一句话机测判据**：删除后一次 capture 的墙钟 ≈56s（首步）且随后连续 3 次 ≈2.4s，且 `<gitdir>/index.lock` 不再出现 0B 残留。

---

### A-3 真实仓 `.git/info/exclude` 排除三参考仓 —— **不建议作为止血**（见 §0）

若仍要执行（例如为了 `rg` 检索面收敛，而非止血）：
**确切 3 行**（文件 `D:\eureka_agent\.git\info\exclude`）：
```
/opencode/
/cherry-studio-v1.9/
/vscode/
```
- `sync()`（`snapshot/index.ts:182-193`）会把真实仓 `info/exclude` 内容原样抄进影子仓 `info/exclude` ⇒ 影子仓同步忽略这三条。`[实证]`
- **rg 是否读它**：ripgrep 默认遵循 `.gitignore`、`.ignore` **与 `.git/info/exclude`**（仅在仓库内检索时），`--no-ignore` 可关闭。`[文档]`
  https://github.com/BurntSushi/ripgrep/blob/master/GUIDE.md#automatic-filtering
  ⇒ 一旦写入，**默认检索将跳过这三棵树**（本工程 `grep` 工具底层实现未核实 → `[推断]` 同样会跳过）。
- **预期降幅**：`ls-files --others` **3 → 0 条，≈0%**（§0 实证）。**不是止血手段。**
- **回滚能力**：这三棵树**本来就不在**影子仓快照内（嵌套仓折叠），故**无新增损失**。`[推断，基于折叠行为]`
- **白名单**：`.git/**` **不在** AGENTS §4.1 白名单 ⇒ **需人类授权**；且它同时改变检索面 ⇒ **需协同**（影响所有支线检索）。
- **回滚方式**：删掉这 3 行 / `git checkout` 不可用（info/exclude 不在版本控制）→ 手工恢复备份。
- **机测判据**：`git ls-files --others --exclude-standard | Measure-Object -Line` 从 72,412 → 72,409。

---

### A-4 按 agent 类型 / 只读叶关闭快照 —— **当前不可用**

- `[实证]` agent 配置 schema（`packages/core/src/v1/config/agent.ts:12-25`）**无 `snapshot` 字段**；
  `StructWithRest` 只意味着多余键不被拒，**不被任何代码消费**。
- `[实证]` `enabled()`（`packages/opencode/src/snapshot/index.ts:167-170`）只读**全局/项目 config**，**不接收 agent 上下文**。
- 结论：**当前不支持**；需基线改造（最小点：`snapshot/index.ts:167-170` 增加 agent 维度 +
  `v1/config/agent.ts:12` 增加字段 + 调用侧把 agent 传入 capture）→ **需人类授权（改核基线）**。

### A-5 独立 cwd / 独立实例

- `[实证]` 影子仓路径 = `Global.Path.data/snapshot/<project.id>/Hash.fast(worktree)`（v1 `:71`；v2 `core/src/snapshot.ts:98`）
  ⇒ **不同 cwd/worktree = 不同影子仓 = 不同锁车道**；**同 cwd 的多实例共用同一影子仓**（这也是 A-2 必须协同的根因）。
- `[实证]` offset 只隔离端口：`test_reports/instances/OFFSET_REGISTRY.md` 口径 `vite=5173+N / cdp=9333+N / api=23333+N`，
  **核/桥为全机共享，不随 offset**；该表是 append 式「计划面」，运行期事实面以 `runtime_ports*.json` + 实际 owner 为准。
- 做法：`EUREKA_SPECTRUM_OFFSET=<N>` 领用 → 在本表 append 一行（用者/支线/时刻/端口）→ 用**独立 cwd**
  （如复制一份 worktree）才换影子仓；**仅换 offset 不换 cwd 不换影子仓**。
- 代价：新 worktree = 冷影子仓 → 首步全量 stage（≈56s 外推）。
- 授权点：**可直接做**（本地实例）；但若涉及共享核/桥或他路在用槽位 → **需协同**。

### A-6 额外候选评估

| 候选 | 评估 |
|---|---|
| 清 `opencode.db` 次级放大 | **不建议**：会话/消息/权限真值源（§4.7.1），删除 = 不可逆证据损失；且本轮无实证表明它是本次瓶颈。→ **当前不可判定 + 高风险**，不做。 |
| `snapshot:false` 只给只读叶 | **当前不可用**（同 A-4，无 per-agent 开关）；替代近似 = 只读叶走**独立 cwd**（A-5）。→ 改造前不可行。 |

---

## 止血排序（今日可执行度 × 可逆性 × 影响面）

| # | 动作 | 授权点 | 影响面 | 可逆 | 备注 |
|---|---|---|---|---|---|
| **1（今天就能做）** | A-1 项目级 `"snapshot": false` + 重开本实例 | **需人类授权** | 仅本 cwd 实例（含同仓各支线） | ✅ 删键即恢复 | 最小、可逆、不重启他路、不动共享面 |
| 2（次选） | A-2 清 0B `index.lock` | **需人类授权 + 需协同** | 同 cwd 全实例共用影子仓 | ❌ 删除不可逆（index 自愈） | 只治「坏锁 3.87s」，不治 66k 枚举 |
| 3 | 测 `modules/` 构成并精确排除构建产物（`.git/info/exclude`） | **需人类授权 + 需协同** | 全局检索面 + 回滚范围 | 手工回退 | **唯一可能真降 66k 的路径**，但需先测（§6-2） |
| 4 | A-3 排除三参考仓 | 需人类授权 + 需协同 | 检索面 | 手工回退 | **收益 ≈0%，仅作检索面收敛，不作止血** |
| 5 | A-5 独立 cwd 车道 | 可直接做（涉共享面则需协同） | 新 worktree | ✅ | 不降本，只隔离争用 |
| 完整组合 | 1 + 2 + (3) + 5 | 见上 | — | — | 1 先落地即止血；2/3/5 为后续优化 |

---

## 任务 B：回滚颗粒度档位表

成本口径（组级实测）：健康 **2.4s/次**、坏锁 **3.87s/次**；现行 **≈3 次/步** ⇒ 每步 ≈ **7.2s（健康）/ 11.6s（坏锁）**；每 submission（N 步）≈ **3N × (2.4~3.87)s**。

| 档位 | 快照频率 | 成本量级 | 恢复粒度 | 崩溃语义（进程被杀后能恢复到哪） | 适用对象 | 默认建议 | 授权点 |
|---|---|---|---|---|---|---|---|
| `off` | 0 | 0 | 无文件回滚（仅会话/消息） | 恢复到「磁盘现状」，无文件级还原 | 只读叶、纯分析、止血期 | ✅ **止血期默认** | 需人类授权（改配置） |
| `每 submission` | 每上交事务 1 次 | ≈2.4~3.87s / submission | 到上一次 submission 边界 | 丢失**整笔**在飞 submission（含期间全部文件写） | 治理闭环、可承受重做 | 改造后推荐 | 需人类授权 + 基线改造 |
| `每 task` | 每 task 闭合 1 次 | ≈1 次/task | 到上一个 task 闭合点 | 丢失**整个在飞 task** | 长任务、task 间低耦合 | 改造后推荐 | 需人类授权 + 基线改造 |
| `每 step` | 现行 ≈3 次/步 | ≈7.2s / 11.6s 每步 | 到本步 start 快照 | 丢失**当前步**的文件写（回到上一步末） | 默认/通用 | 现状；坏锁期不建议 | 现行默认，无需授权 |
| `每 tool-call` | 每工具调用 ≥1 次 | ≥ 2.4~3.87s × 调用数（比现行更密） | 到上一 tool-call | 丢失**当前工具调用**的写 | 高危写操作/单点调试 | ❌ 不推荐常开 | 需人类授权 + 基线改造 |
| `仅写工具` | 只在 edit/write/apply_patch 前 | ≈写工具次数 × 2.4~3.87s | 到上一个写工具前 | 丢失最近一次写工具的效果（可重放） | 只读为主的会话 | ✅ 性价比最高 | 需人类授权 + 基线改造 |
| `语义锚点` | 只在 GN-004 / 提交-接受边界 | 极少（每治理边界 1 次） | 到治理边界 | 丢失自上个治理边界以来的全部写 | 治理强约束任务 | ✅ 与治理语义对齐 | 需人类授权 + 基线改造 |

### 各档「当前是否支持」`[实证]`

| 档位 | 支持？ | 依据 / 最小改造点 |
|---|---|---|
| `off` | ✅ 支持 | 配置 `snapshot:false`（`v1/config/config.ts:52`；读取 `snapshot/index.ts:169`） |
| `每 step` | ✅ 近似即现状 | 实测 3 次/步；v2 在 `core/src/session/runner/llm.ts:217`（start）与 `:318`（end）各 capture 一次 |
| `每 tool-call` | ❌ 需基线改造 | 需在工具执行前后插桩；最小点 `packages/opencode/src/snapshot/index.ts:318`（`track()`）的调用侧 |
| `仅写工具` | ❌ 需基线改造 | 在 `tool/edit`、`tool/write`、`apply_patch` 前触发 capture（v1 工具实现侧；v2 TODO 见 `core/src/tool/edit.ts:87`） |
| `每 task` | ❌ 需基线改造 | 需 task 边界钩子；最小点：`snapshot/index.ts:318` + task 生命周期调用方（当前无 task 概念） |
| `每 submission` | ❌ 需基线改造 | 需 submission 边界钩子；最小点：治理上交路径（U5'/U3 提交入口）调用 `Snapshot.track()` |
| `语义锚点` | ❌ 需基线改造 | 同 `每 submission`，挂到 GN-004 / 提交-接受边界；可复用 `governance_submit` 前置钩子 |

> 说明：`每 submission` / `每 task` / `语义锚点` **均不支持现成开关**，只能靠改造；三者共享同一个最小改造点（在治理边界调用 capture），
> 可一次改造同时提供三档。v2 侧对应 `core/src/snapshot.ts:129-144`（`capture`）与 `:124-127`（`enabled`）。

---

## 6. 当前不可判定清单

1. **运行期是 v1 还是 v2 的 config/snapshot 实现** —— 决定键名 `snapshot` vs `snapshots`。
   验证：查运行中服务的构建来源 / 启动日志版本；或在隔离实例写测试键后看是否被忽略。**未验证 ⇒ 不可判定。**
2. **`modules/` 的 66,299 untracked 构成**（node_modules/dist/build 产物占比）—— 决定「排除构建产物」能否真降本。
   验证（只读）：`git -C D:\eureka_agent ls-files --others --exclude-standard -- modules | ForEach-Object { ($_ -split '/')[0..2] -join '/' } | Group-Object | Sort-Object Count -Descending | Select-Object -First 15`
3. **是否存在 `snapshot` 的环境变量覆盖**（如 `OPENCODE_*SNAPSHOT*`）—— 本轮未 grep `Flag`。
4. **陈旧 `index.lock` 是否仍被某个僵死进程句柄持有**（Windows 上 0B 文件可被句柄共享打开）——
   验证：`handle.exe`/`Get-Process` 侧重 + 尝试独占打开；**未验证 ⇒ 不可判定**（这也是 A-2 必须协同时窗的原因）。
5. **本工程 `grep` 工具是否走 ripgrep 默认 ignore 规则** —— `[推断]` 是；未核实实现。
6. **A-1 落地后步骤墙钟的实际降幅** —— 需真实实例复测（本轮禁启停）。
