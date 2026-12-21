# H-12 · 迁移演练 + 收口材料 · REPORT

> **叶**：f37 Homura-s-gun / W5 / H-12（唯一写面 = `test_reports/f37/hsg/h12/**`）。
> **性质**：收口材料 + legacy 86 迁移 **dry-run**（不执行真实写）。
> **不宣称**：W5 闭合、F37 闭合、任何 C-HSG 签收；未提交 git；未写 `.anchors` / `public/` / 共享核桥 / 共享 dev；未跑 live；未弹可见窗；未改四锚（只可向 GL-0 提案）。
> **结论（三值）**：**迁移 dry-run = 可恢复（字节级相等）、账本不变、86/三桶守恒**；**C-HSG 矩阵 = 通过 14 / 部分 1 / 未执行 1 / 未闭合 3**；**C-HSG-16 live = 未执行（待人类活测）**；**C-HSG-12 = 未闭合（GN-004 T3 + 人类签收 + 真实迁移窗口未发生）**。
> **续接修订（G-HSG-2 T3 P1-1/P2-3/P2-6/P2-7，2026-10-30）**：`build_matrix.py` 的指标改为从实体 JSON 读取（H-10/H-11/H-08/H-09 等不再手写）；H-10 更新为 node 27/27、red 27/27，H-11 更新为 A 67/67 + 2 declared-only、B 22/22 + 2 declared-only、red 42/42；LEDGER 回填 H-10/H-11/H-12 `task_id`；矩阵与 checklist **19/19 一致（0 差异）**。
> **P1-2 再修（T3 r2，2026-10-30）**：checklist 状态解析改为**最左显式状态词**（通过/部分/未执行/未闭合），不再用全文子串优先级；补 `matrix_red_first.json`（5/5 RED 真抛出、5/5 GREEN 通过），证明“通过（含未执行字样）”仍判通过；删除 C-HSG-2 的 “3/3+15/15” 过期注记。

---

## 〇、三段交接

### (1) 工程过程

1. 读 spec §10/§11/§12/§13、tasks H-12/§十三 W4、checklist 全表；读 H-05（分类/草案/归档方案/封存脚本/完整性）、H-11（A/B/verdict）、H-10/H-09/H-08/H-07/H-03b 收口证据。
2. 写 `tools/migration_dryrun.py`：复用 H-05 分类与归档草案；在 h12 临时副本上模拟归档（86 tombstone + 文件移入 archived）与恢复（86 reopen + generation 2 + 回放）；复算 940/995/20/6,498 只读归因；封存脚本仅 dry-run。
3. 写 `tools/build_matrix.py`：C-HSG-1~19 逐项判据/证据/三值/缺失项；每条证据路径存在性检查。
4. 产证据：`migration_dryrun.json`、`attribution.json`、`red_first.json`、`selfcheck.json`、`integrity_before/after.json`、`evidence_matrix.json/md`、`human_live_checklist.md`、`LEDGER.md`。

### (2) 交接状态

- **本叶自测完成**；dry-run 全绿（`ok=true`、`observation_ok=true`、`instrument_ok=true`）。
- **H-12 未闭合**：GN-004 T3（G-HSG-2）、人类签收（H2）、真实封存/回滚窗口未发生。
- **W5 / F37 未闭合**；R9 L2-LIVE 继续暂停。
- 下一接续：GL-0 汇总 → G-HSG-2 T3 → 人类 H2；活测/R9 前置见 `human_live_checklist.md`。

### (3) 最终结果（本叶）

| 项 | 结果 |
|---|---|
| 分类复用 | 62 placeholder + 12 unbacked + 12 legacy_open(8 未闭 + 4 已闭) = 86；status 74/8/4 |
| 归档块 | H-05 草案副本，86 claims，H-01 **0 violations** |
| 模拟归档 | 86 `anchor.archived` tombstones；archived 文件 86；temp anchors 剩 0；sim ledger 86 行 |
| 模拟恢复 | 86 文件字节级恢复（hash 全等）；86 `anchor.reopened`（generation 2 > 1）；sim ledger 172 行 |
| 恢复语义 | **fail-closed**：reopen 块 258 violations（86×3：H01-BODYHASH / L-04 / L-08）→ 无人类/GN-004 权威不得回活跃集 |
| 真实源完整性 | `.anchors` 87 文件 hash 前后全等；账本 SHA256 前后一致 |
| 封存脚本 | 仅 dry-run（`--human-window DRYRUN-NOT-AUTHORITATIVE`，**无 `--apply`**）；`writes=[]`、`deletes=false` |
| 只读归因 | 960=940+20；940=205/394/1/340；1,032=995+37；6,498=6,486+12；6,808=6,498+310 |
| 红先证 | 6 案：RED 6/6 真抛出、GREEN 6/6 通过；`instrument_ok=true` |
| C-HSG 矩阵 | **通过 14 / 部分 1 / 未执行 1 / 未闭合 3（共 19）** |
| 关键实体指标 | H-10 node **27/27**、red **27/27**；H-11 A **67/67 + 2 declared-only**、B **22/22 + 2 declared-only**、red **42/42**；H-08 **131/131**、H-09 **119/119** |

---

## 一、边界与写面

| 项 | 值 |
|---|---|
| 唯一写面 | `test_reports/f37/hsg/h12/**`（工具、证据、临时副本均在其中） |
| 未写 | `.anchors/**`、`public/**`、U1 账本、共享核/桥/b7、共享 dev |
| 未做 | 未跑 live；未弹可见窗；未提交 git；未改四锚；未执行 seal `--apply`；未执行 CH-HSG |
| 网络/进程 | 无网络；仅本地 `python` 子进程（`CREATE_NO_WINDOW`）；无共享端口 |
| 时限 | 本叶脚本 deadline 300s；实测 dry-run 1.7s、矩阵 <1s；单命令 <5min |

---

## 二、legacy 86 迁移 dry-run

### 2.1 分类复用（H-05）

| bucket | 数量 | 内含 status |
|---|---|---|
| `legacy_placeholder` | 62 | 当前不可判定 62 |
| `legacy_unbacked` | 12 | 当前不可判定 12 |
| `legacy_open` | 12 | 未闭合 8 + 已闭合 4 |
| **合计** | **86** | status 74/8/4 |

来源：`test_reports/f37/hsg/h05/legacy_classification.json`（复读，不重算分类；与 H-05 完全一致）。

### 2.2 归档块（文档级）

- 路径：`h12/tmp/archive/legacy-86.anchor.md`（H-05 `legacy-86.anchor.draft.md` 的副本）。
- `scope=f37/b7`、`status=archived`、`provenance=structured`、`authority.kind=none`、`evidence.kind=file`（`.anchors/…`）、真实 sha256。
- H-01：**86 claims，0 violations**（rc=0）。
- 分类桶只留在 CSV/JSON，不进声明块。

### 2.3 模拟归档（仅 h12 临时副本）

- 临时副本：`h12/tmp/anchors_sim`；备份：`h12/tmp/backup`；归档区：`h12/tmp/archived_sim`；模拟账本：`h12/tmp/ledger_sim/events.jsonl`。
- 写入 **86** 条 `anchor.archived` tombstone（含 `file_sha256`、`tombstone=true`、`generation=1`）。
- 86 个文件移入 archived 区；temp anchors 剩余 **0**；**未触碰真实 `.anchors`**。

### 2.4 模拟恢复（同一临时副本）

- 从 archived 区复制回 86 文件；与基线 hash **逐个相等** → `byte_restore_equal=true`。
- 追加 **86** 条 `anchor.reopened`：`generation=2`、`supersedes_generation=1`、`replayed=true`；sim ledger 共 **172** 行。
- 生成 generation-2 reopen 文档块（`h12/tmp/archive/reopened-generation2.anchor.md`）。
- **预期 fail-closed**：H-01 报 **258 violations（86×3）**，规则 = `H01-BODYHASH`（新正文）、`L-04`（authority=none）、`L-08`（active/reopened 复用 `.anchors` 历史证据）。→ 恢复不是静默绕过；真实回归需**新证据 + human/gn004 权威**。
- 结论：**字节级可恢复已证明；语义级重入被正确阻断**。

### 2.5 可恢复性与账本不变

| 项 | 值 |
|---|---|
| 真实 `.anchors` 文件数 | 87（86 `*.json` + `.gitkeep`） |
| 真实 `.anchors` 前后 | **全等**（`real_anchors_unchanged=true`） |
| 真实账本 SHA256 | `225a7d74c6974cd3c24dd04f8995d4c96646c899435907cef015cc779ee6e46f` |
| 账本前后 | **不变**（`real_ledger_unchanged=true`） |
| 与 H-05 快照账本 sha | 一致（`ledger_drift_vs_h05_snapshot=false`） |
| 证据 | `integrity_before.json` / `integrity_after.json` / `migration_dryrun.json` |

### 2.6 封存脚本状态

- 仅执行：`python .../h05/tools/seal_anchors.py --human-window DRYRUN-NOT-AUTHORITATIVE`（dry-run）。
- 返回：rc=0；`planned_tombstone_count=86`、`deletes=false`、`writes_protected_paths=false`、`writes=[]`。
- **未执行 `--apply`**；真实封存需人类 token + `--allow-write`，且只生成事件供 U1 单写（脚本本身不碰 `.anchors`/账本）。

---

## 三、只读归因（940 / 995 / 20 / 6,498）

复算来源：当前 `.anchors` + 当前 U1 账本（只读）。与 H-05 快照零漂移。

| 项 | 复算值 | 校验 |
|---|---|---|
| 账本行数 | **10,158** | — |
| distinct 非空 `checkpoint_ref` | **960** | 960 = 940 + 20 ✅ |
| 锚点 ref | **20** | 12 legacy_open + 8 placeholder-with-event |
| 非锚点 ref | **940** | 桶 = **205 / 394 / 1 / 340**，合计 940 ✅ |
| 空 ref 行 | **1,032** | 1,032 = 995（状态_标注）+ 37（审查_结论）✅ |
| 锚点注记行 | **6,808** | 6,808 = 6,498 + 310 ✅ |
| legacy_open 注记行 | **6,498** | 6,498 = 6,486「不一致」+ 12「B7 依据注记」✅ |
| contains-probe（原始） | **60** | 34 submission / 1 probe / 25 other（0 per）；不直接与三桶相加 |

- **差异登记（沿用 H-05）**：spec 写“约 6,480”；复算 6,486 不一致标记（+6，append-only）；另 12 B7 行合计 6,498。不凑数。
- **写侧 CH 未批**：`CH-HSG-1` 未批准/未实施；**940/995 未治愈**，本叶仅只读归因，**不得宣称治愈**。
- 证据：`attribution.json`（含 5 条恒等式检查与 `write_side_ch.cured=false`）。

---

## 四、C-HSG-1~19 证据矩阵

> 明细：`evidence_matrix.md` / `evidence_matrix.json`。**指标由实体 JSON 读取**（不是手写常量）；**证据路径机检**；三值状态与缺失项仍由人工/GN-004 判读。

### 4.1 统计（与 checklist 对齐后）

| 状态 | 数量 | 判据 |
|---|---|---|
| **通过** | **14** | C-HSG-2/3/4/5/7/8/9/11/13/14/15/17/18/19 |
| **部分** | **1** | C-HSG-1 |
| **未执行** | **1** | C-HSG-16（live） |
| **未闭合** | **3** | C-HSG-6/10/12 |
| **合计** | **19** | — |

### 4.2 关键实体指标（实体读取，非手写）

| 判据 | 实体指标 |
|---|---|
| C-HSG-2 | `h01/evidence_check.json`：valid 4/4、invalid 22/22、mismatches 0、verdict PASS |
| C-HSG-3 | `h02/performance.json`：4 文件批 p95 11.8ms（target 100ms）、legacy86 p95 72.0ms |
| C-HSG-4 | `h03a/check_prompt.json` 11/11；`h03b/test_results.json` 聚合 82 passed / 0 failed |
| C-HSG-8 | `h08/summary.json`：131/131、fold==replay 60/60、red 15/15 |
| C-HSG-9 | `h09/summary.json`：119/119、push 4、pull_all_ok=True、red 16/16、2520 组合 0 例外 |
| **C-HSG-10** | `h10/summary.json`：**56/56、node 27/27、red 27/27**；`h11/channel_b.json`：**B 22/22 + 2 declared-only**、DOM 13/13 |
| **C-HSG-11** | `h11/verdict.json`：**A 67/67 + 2 declared-only（不计绿）、B 22/22 + 2 declared-only**；`h11/red_first.json`：**red 42/42（A 29/B 13）**；instrument/selfcheck=True |
| C-HSG-13 | 令牌 14/14、回滚 8/8、valid_until 24/24 |
| C-HSG-18 | `h00/green.json`：总数 15、实存 15、未登记 0、verdict GREEN |

### 4.3 必须显式说明的边界

| 判据 | 状态 | 边界 |
|---|---|---|
| **C-HSG-1** | 部分 | 设计签收已发生（G-HSG-0 r4 CAUTION-PASS、P0=0；人类门 H1 已批准）；**W5 收口 T3（G-HSG-2）首轮 BLOCKED（P0-1），修复后待复审；人类最终签收未发生** |
| **C-HSG-4** | 通过（证据） | 11/11 + 82/0；**残余**：四层工具、spec §6.3 工具通道、per-family validator、直出卡未接写流程、写后 block 回滚未 live |
| **C-HSG-6** | 未闭合 | 分类守恒 86 已完成；**人类复核/批准分类表未发生** |
| **C-HSG-10** | 未闭合 | H-10 56/56 + node 27/27 + red 27/27；H-11 B 22/22 + 2 declared-only；**真实 Electron/Cherry 产品面、真实数据、人类观感未执行** |
| **C-HSG-12** | 未闭合 | 本叶仅 dry-run；**GN-004 T3、人类签收、真实封存/回滚窗口未发生** |
| **C-HSG-16** | **未执行** | 库级 4 边界 + 本地 harness 已具备；**live 真实会话四边界 + 零上下文模型行动未执行/待人类活测** |
| **C-HSG-17** | 通过（只读） | 940/995/20/6,498 已复算；**残余**：写侧 CH-HSG-1 未批、940/995 未治愈 |

### 4.4 与 checklist 对齐（19/19 一致，0 差异）

> 解析规则：取 checklist 状态单元格的**最左显式状态词**（通过/部分/未执行/未闭合），**不做全文子串优先级**。因此 `通过（…public 落位未执行…）` 判通过、`未闭合（…真实迁移窗口未执行…）` 判未闭合。
> 红先证：`matrix_red_first.json` — **5/5 RED 真抛出、5/5 GREEN 通过、instrument_ok=true**。
> 本叶不改四锚；当前无待 GL-0 同步的 checklist 差异。

| 曾疑项 | matrix | checklist（归一） | 结果 |
|---|---|---|---|
| C-HSG-2 | 通过 | 通过（4/4 + 22/22） | 一致；旧 3/3+15/15 注记已删 |
| C-HSG-12 | 未闭合 | 未闭合（括号内含“未执行”字样） | 一致（旧误判为“未执行”已修） |
| C-HSG-10 | 未闭合 | 未闭合 | 一致 |
| C-HSG-11 | 通过 | 通过 | 一致 |
| C-HSG-17 | 通过 | 通过（只读归因；CH 未批列残余） | 一致 |

### 4.5 全局未执行项（显式）

- `CH-HSG-1`：未执行（`checkpoint_ref` 空值 / `per_*` 写侧收紧；s0601 + Geass + 人类）。
- `CH-HSG-2`：未执行（`anchor/v1` + signal + adapter schema **落 public**；s0601 + Geass + 人类）。
- `C-HSG-16 live`：未执行（真实会话 push 四边界 + 零上下文模型）。
- `G-HSG-2 T3`：未闭合（W5 收口 GN-004 独立审查；首轮 BLOCKED，修复后待复审）。
- 人类 H2 最终签收：未执行。
- 真实 `.anchors` 封存 + tombstone U1 单写 + 回滚演练：未执行（人类授权窗口）。
- R9 L2-LIVE：继续暂停。
- 四层工具残余 / spec §6.3 validator 工具通道形态：未闭合。

---

## 五、人类活测 / R9 前置清单（摘要）

> 全文：`human_live_checklist.md`；每项均标注“需人类窗口/不可由机器代签”。

1. **C-HSG-16 live**：SI 私面 dev 真实会话触发 session_start / resume / pre_closure / pre_high_risk；零上下文模型读卡后须给出 action 动词 + 目标 id。**需人类窗口，不可机器代签。**
2. **B-C9-01 产品面**：SI 私面 dev UI 默认星座 + 五标签 + 语义缩放 + 下钻 + 错误态；DOM 锚点 >0 + 人眼观感。**需人类窗口。**
3. **观感/体感**：布局重叠、可读性、动画节流、near 默认焦点。**不可机器代签。**
4. **真实数据**：86 legacy 会话投影接入后复跑通道 B 判据。**需人类窗口。**
5. **分类表复核**：62/12/12 = 86、74/8/4。**人类批准。**
6. **真实迁移/回滚**：封存 + tombstone U1 单写 + reopen（新 generation + 新证据 + 权威）。**人类授权窗口。**
7. **GN-004 T3（G-HSG-2）**：由 GL-0 发起；**本叶不代签**。
8. **CH-HSG-1 / CH-HSG-2**：s0601 + Geass + 人类批准；public 落位。**未批前不写 public。**
9. **人类 H2 最终签收**：档 C 子集全覆盖 + GN-004 接受/警示放行。**F37 闭合点。**
10. **R9 L2-LIVE**：仍暂停；B7 不代 R9 闭合，R9 不代 B7 闭合；恢复需独立窗口与判据。

---

## 六、偏差 / 未闭合项（不得写成通过）

### 6.1 P2 残余（来自 W3/W4）

- H-07 P2-2 恒真自检、P2-15 status 大小写不对称、P2-16 TIMESTAMP_KEYS 死别名。
- 四层工具残余（modules config deny vs a3 透传；内核 fallback；Geass catch-all 写/删）。
- spec §6.3 validator 工具通道形态未定稿。
- per-family validator 证据未补齐。
- 直出卡未接入写流程；写后 block 回滚闭环未 live 实测。
- AGENTS.md 写权 prompt/config 表述差异；Geass `run *` 与 a3 `run public/**` 词法层残余。

### 6.2 C-HSG 未签收项

- 14 项“通过”= **证据包完整 + 机判通过**，不等于 GN-004/人类签收；签收归 C-HSG-12 / H2。
- 1 项部分、1 项未执行、3 项未闭合见 §四；与 checklist 为 **19/19 一致（0 差异）**，见 §4.4。

### 6.3 本叶明确未做

- 未执行真实迁移/封存；未执行 CH-HSG；未写 public；未跑 live；未提交 git；未改四锚。
- 未拉起 GN-004（越级闭合归 GL-0 / G-HSG-2）。

---

## 七、证据清单

| 文件 | 内容 |
|---|---|
| `migration_dryrun.json` | dry-run 全量：分类、归档块、tombstone、reopen、完整性、seal 状态、failures |
| `attribution.json` | 940/995/20/6,498 复算 + 恒等式 + 写侧 CH 状态 |
| `red_first.json` | 6 条 dry-run 判据红先证（RED 真抛出 / GREEN 通过） |
| `matrix_red_first.json` | checklist 状态解析红先证（5/5；证明“通过（含未执行字样）”仍判通过） |
| `selfcheck.json` | 观测动作自检（文件数、claims、tombstone、reopen、源哈希、临时副本位置） |
| `integrity_before.json` / `integrity_after.json` | 真实 `.anchors` + 账本前后 SHA256 |
| `evidence_matrix.md` / `.json` | C-HSG-1~19 判据/证据/三值/缺失项/路径存在性；**指标由实体读取**；含 checklist 对齐项 |
| `human_live_checklist.md` | 活测/R9 前置清单（人类窗口与不可代签） |
| `LEDGER.md` | 叶级台账与 task_id 回填口径 |
| `tools/migration_dryrun.py` / `tools/build_matrix.py` | 可复跑 harness |

### 复跑（单命令，均 <5 min）

```powershell
python test_reports/f37/hsg/h12/tools/migration_dryrun.py
python test_reports/f37/hsg/h12/tools/build_matrix.py
```

> 封存脚本仅 dry-run：`python test_reports/f37/hsg/h05/tools/seal_anchors.py --human-window DRYRUN-NOT-AUTHORITATIVE`（**不得加 `--apply`**）。

---

## 八、三值状态（本叶）

| 对象 | 状态 | 依据 |
|---|---|---|
| 迁移 dry-run | **可恢复（字节级）** | 86 tombstone / 86 reopen / hash 全等 / 账本不变 |
| 恢复的语义重入 | **fail-closed（符合预期）** | reopen 块 258 violations（L-04/L-08/BODYHASH） |
| 只读归因 | **已复算，未治愈** | 940/995/20/6,498；CH-HSG-1 未批 |
| C-HSG 矩阵 | **14 通过 / 1 部分 / 1 未执行 / 3 未闭合** | 见 §四；指标来自实体 |
| H-12 叶 | **自测完成，未闭合** | GN-004 T3 / 人类签收 / 真实窗口未发生 |
| W5 | **未闭合** | H-12 未闭合 |
| F37 | **未闭合** | 不得宣称 |
| R9 L2-LIVE | **暂停** | 不代闭合 |
