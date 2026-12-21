# BP-8 固定锚点旧口径同步 · 证据报告

> **执行者**：Homura（状态管理者 / `.anchors` 正式固定区唯一写者）
> **时间**：2026-11-16T21:13:27+08:00
> **触发**：人类 W12 要求同步 BP-8 固定锚点旧口径；组级契约 §11.1 明确指派 Homura/PL 同步固定 `.anchors`
> **结论**：**已同步（可同步范围：BP-8 边界行）**；§十三叶级派发表行在该固定代不存在 → **N/A（未凭空补造）**。未宣称任何闭合。

---

## 一、目标与范围

| 项 | 内容 |
|---|---|
| 目标文件 | `.eureka/.anchors/specs/F701-a/subs/F701-a-BP/tasks.md` |
| 改动行 | 第 **143** 行（§四 BP-8 brief 的 `边界:`） |
| 连带账本 | `.eureka/.anchors/specs/F701-a/FIXED.json`（gen 1→2；仅更新该文件哈希 + 记 gen2_sync） |
| 未改 | 其余 16 个固定 md、draft、`public/**`、`modules/**`、schema、rules、AGENTS.md、current-note、其他锚点 |

## 二、改前 / 改后

### 2.1 哈希与体量

| 对象 | 改前 | 改后 |
|---|---|---|
| `subs/F701-a-BP/tasks.md` sha256 | `47af5a197506f055101ee7bae5b3462f409b5e9b9a38d47ce157896500f2df57` | `e1d6012117fa4e27c704357c21a16a1a49eb90775d9ac0281fd5c7d3870b8a38` |
| 字节 | 14468 | 14593（+125） |
| 行数 | 239 | 239（纯行内替换） |
| `FIXED.json` sha256 | `4a46d9568c76c67d9c6db4e166e248e17ea8127bcb05f839c6f91bccf3f466aa` | `f53a9fda52697fc718e3385fd9735b3d0a51590b32e62370400ad20785000fa9` |

- 改前核对：fixed tasks.md 哈希 == `FIXED.json` gen1 记录值（`47af…`），**改前固定副本完整未漂移**。
- 改后核对：17/17 个固定 md 实际 sha256 与 `FIXED.json` gen2 `files` 映射**全部一致**（`ALL_17_MATCH_MANIFEST`）。

### 2.2 行号 diff（唯一改动）

```diff
@@ line 143 @@
- 边界: 只写对账/审计/证据；不改核/桥实现
+ 边界: 只写对账/审计/证据 + 桥侧冲突升级（additive `_bp8_*` / tracker conflict 分支；不改核；`_ROUTES`/`_BP2_NATIVE_ROUTES` 冻结表不动；CP1 级写面）
```

- 完整 diff：`diff.txt`（git diff --no-index，before/after 副本）。
- 新行与 draft `.eureka/specs/F701-a/subs/F701-a-BP/tasks.md` 第 143 行**逐字一致**（含反引号与空格）。

## 三、写前判定（分级闸门）

> 工具面未提供 `produce_write_before_decision`（EC-7 ②：闸门不工具化，维持提示词自律），按同一分级判据自行判定。

| 项 | 判定 |
|---|---|
| tier | **T0/T1 边界（对齐现状 + ratify 既有裁定）**——非闭合声明、非支线/阶段整体闭合、非解离 |
| direction | **allow** |
| exit | **allow** |

**依据**：

1. 本改动**不改变任何三值/闭合状态**：固定副本 §十一 交接仍为 `未闭合`；未写「已闭合」；未撤销任何账本已闭合事实。
2. 本改动是 **ratify（追加确认）**，不是新决策：组级契约 `.trae/documents/20261116_模块0_F701a_W8组级接口与写面清单.md` §11.1 已裁定「追加 BP-8 桥侧 additive 写面」，并**明确**「`.eureka/.anchors/specs/F701-a/subs/F701-a-BP/tasks.md`（固定锚点，归 Homura）当前仍可能是旧口径……→ Homura/PL 同步」，且 §11.6 再次指派。
3. 旧口径与硬门**自相矛盾**：`checklist.md` FC-BP-8 8d 硬性要求同 `event_id/seq` 的 compat/native 冲突 → `BRIDGE_COMPAT_NATIVE_CONFLICT`、未决标 `current_undecidable`；旧边界「不改核/桥实现」使该硬门**无合法写面**。同步属**纠偏**（对齐事实/判据），非扩权。
4. 同源支撑齐备：checklist FC-BP-8 8d；BP-78 复核 `ses_e1ba4c83affe4yarSPz6pwHr8a` = PASS_WITH_RESIDUALS（HARD 0）；F40 `20261116T121525Z_24176` PASS 4/4；bridge `5a30ce85…`；回滚锚 `b132b175…`；人类 W12 要求。
5. 不触 T2：非 `AGENTS.md`、非 `public/` 契约、非支线级/阶段级整体闭合。

## 四、排除的替代方案

| # | 替代方案 | 否决理由 |
|---|---|---|
| 1 | 不改固定锚点，仅另立 `state/` 锚点记录差异 | 组级契约 §11.1 明确要求**同步固定 `.anchors` 旧口径**；只立 state 会让固定副本持续与 FC-BP-8 8d 矛盾，后续读固定副本者误判「BP-8 不得动桥」 |
| 2 | 用 draft（500 行）整篇覆盖固定副本 | 超出「只改 BP-8 边界/表行」；会把大量执行记录与未闭合状态变更一起搬入固定副本，属越权且污染冻结基线 |
| 3 | 在固定副本凭空补 §十二/§十三 叶级派发表 | gen1 固定代**不存在**该表（固定副本止于 §十一）；补造 = 新增结构性内容（牵连其他 7 叶 brief），非同步 |
| 4 | 改 `public/` / `modules/` / 桥实现 | 不在 Homura 写面（deny）；bridge 回滚属 PL 回滚锚职责 |
| 5 | 再等人类单独批准 | W11 裁定 + 组级契约明确指派 + 人类 W12 要求已构成同源支撑；非 T2 对象，无需重复请示 |

## 五、校验与「legacy_carrier」显式标注

- `anchor_validate`（`modules/模块13_Homura-s-gun锚点契约/validators/anchor_validate.py`）：
  - **改前**：`warn AH-MISSING / block=0 / verdict=PASS / exit=0`
  - **改后**：`warn AH-MISSING / block=0 / verdict=PASS / exit=0`
  - 原始输出：`validator_before.json` / `validator_after.json` / `validator_after.stdout.txt`
- **warn 显式标注（不得静默当 OK）**：该固定文件是 **`legacy_carrier`**（无 `anchor-header` 块；F701-a 固定集 17 文件均无）。按 f37 规则 9，legacy 锚点**只做一次性分类/隔离，不得重新声明成新状态**，故本次**不补 `anchor-header`**（补则属结构重声明，超出本次范围）。
- `block=0` → 无 block 级错误，**无需回滚/隔离**。

## 六、回滚

- **回滚字节**：`before/subs_F701-a-BP_tasks.md`（gen1 原字节，14468B）+ `before/FIXED.json`（gen1 原字节，4062B）。
- **回滚动作**：将两文件原样写回 → 恢复 `tasks.md = 47af5a19…`、`FIXED.json = 4a46d956…`。
- **边界**：此回滚**只回固定锚点口径**；bridge 回滚锚 `b132b175…`（BP-3 3e 收口）属 PL 层，二者不互相替代。

## 七、三值（诚实标注）

| 对象 | 三值 | 说明 |
|---|---|---|
| 本同步动作（固定锚点 BP-8 边界） | **已闭合** | 写入 + 17/17 哈希一致 + validator block=0 + 证据落盘 |
| §十三叶级派发表行 | **N/A（当前不可判定→不适用）** | gen1 固定代不存在该表；未凭空补造 |
| BP-8 实现 | **未闭合** | 组级契约记 S3/S4 UNDECIDABLE；本同步不改实现状态 |
| BP 子支线 | **未闭合** | — |
| F701-a | **未闭合** | — |

**边界句**：本报告只证「固定锚点 BP-8 边界口径已与 W11 裁定/draft 对齐」。**不证 BP-8 实现完成、不证 BP 子支线/F701-a 闭合、不证兼容不破。** 不得由本同步推导任何闭合结论。

## 八、三段交接

- **(1) 工程过程**：核对固定/draft 差异 → 分类固定集为 legacy_carrier → 备份 gen1 字节 → 仅替换第 143 行 → FIXED.json gen 1→2 + 更新该文件哈希 + 记 gen2_sync → 17/17 哈希复核 → anchor_validate → 证据落盘。
- **(2) 交接状态**：**本同步动作 = 已闭合**；BP-8 / BP / F701-a = **未闭合**；后续固定副本与 draft 的其余差异（执行记录、§十二/§十三 等）**未同步**，属另批范围。
- **(3) 最终结果**：固定锚点 BP-8 边界旧口径已消除；draft 保持未动（sha `70df28e3…`）；public/modules 零写入；证据见本目录。

## 九、证据清单

| 文件 | 内容 |
|---|---|
| `hashes_before.json` / `hashes_after.json` | 改前/改后 sha256、字节、行数 |
| `before/` | gen1 原字节（两文件，回滚用） |
| `after/` | 改后字节（两文件） |
| `diff.txt` | 唯一换行的 git diff |
| `validator_before.json` / `validator_after.json` / `validator_after.stdout.txt` | anchor_validate 输出 |
| `decision.json` | 机读写前判定记录 |
| `cmd.json` | 执行命令与退出码记录 |
