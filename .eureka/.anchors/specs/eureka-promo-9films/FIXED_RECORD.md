# `eureka-promo-9films` · FIXED_RECORD（Homura 锚点固定记录）

> **性质**：本文件是「锚点固定」这一**单一闭合单元**的固定记录（过程 / 状态 / 结果三段交接）。
> **本文件不承载**：任务四锚的判据、拓扑、任务清单、证据映射（见同目录固定件）；也不改变任务本身的三值（`STATE.md §一` 单元三值仍为「未闭合」）。
> **写者**：Homura（状态管理者 / 治理族），由主线程点名拉起。
> **写面**：`.eureka/.anchors/specs/eureka-promo-9films/**`（本单元唯一可写面）。

## 一、工程过程

1. **召回与角色**：显式加载 `G0-zero-mask-meta-discipline-ritual`（lelouch / suzaku / Zero），按**叶**角色读 `references/leaf.md`；本单元为单一闭合单元，不建中层、不派叶（下游 G/A/B 业务叶不属本单元）。
2. **草案齐备性确认**：`list .eureka/specs/eureka-promo-9films/` → 六件齐备（另含 `verify_topology.py`，**不属六件，未固定**）。
3. **写前判定**：目标区 `.eureka/.anchors/specs/eureka-promo-9films/` 在本次固定前**不存在同名文件**（机械证据见 §三-2「首次固定」判定）。
4. **逐字节保真复制**：六件以 `rb` 读入整块、`xb` 独占创建写出（不重排、不改写、不截断、不经文本层）。
5. **指纹复核**：Python `hashlib` 通道 + PowerShell `Get-FileHash`（.NET 实现）**双通道跨实现**逐件实算 SHA256 并比对。
6. **清单落盘**：`fixed_manifest.json`（含 `path` / `sha256` / `bytes` / `manifest_sha256`）。
7. **写后校验**：调用 `modules/模块13_Homura-s-gun锚点契约/validators/anchor_validate.py`（只读校验，stdout 取证）。
8. **本记录落盘**。

### 过程异常（如实登记）

- 首次执行的固定脚本在**完成六件复制与固定件指纹计算之后**、生成清单阶段抛 `KeyError`（清单构造读取了不存在的键），脚本以非零退出。
- **影响面**：六件复制步骤已在异常前完成（每件为 `xb` 独占创建 + 整块写出，无部分写）；异常**未触及六件**，也未触及草案。清单随后由独立脚本重新生成。
- **处置**：不重跑复制（避免覆盖既有副本）；改为**只读复核**（`VERIFY_ONLY_NO_WRITE_TO_SIX`）确认六件指纹，再单独生成清单。
- **代价**：首次脚本的「草案固定前指纹」快照因异常**未落盘**（见 §四-2 的证据补强说明）。

## 二、交接状态

| 项 | 值 |
|---|---|
| 闭合单元 | 锚点固定（草案六件 → 正式锚点区） |
| 三值状态 | **已闭合** |
| 固定时间 | `2026-12-10T01:45:11+08:00`（六件固定件 mtime 一致，机械取证） |
| 记录时间 | `2026-12-10T01:48:17+08:00` |
| 授权来源 | 人类 **V1 裁决**「eureka-promo-9films 计划批准并通过」（本会话）· 主线程点名 Homura · `STATE.md §四` 接续入口第 3 步 |
| 固定性质 | 权威副本落位；**不改变任务三值**（`STATE.md §一` 单元三值仍为「未闭合」；闭合仍须各 FC 证据与后续 V2/V3） |
| 越级声明 | **无**。本单元不宣称任务整体闭合，不宣称进入执行 |

## 三、最终结果

### 3.1 六件指纹表（逐件）

| path | 草案 sha256 | 固定 sha256 | 判定 | bytes |
|---|---|---|---|---|
| `STATE.md` | `57f0f01709763dae27036fb8b59d52a036fc66efd3774ae7d6be76df420b0a7f` | `57f0f01709763dae27036fb8b59d52a036fc66efd3774ae7d6be76df420b0a7f` | **MATCH** | 6646 |
| `spec.md` | `22df8983a0045207004e0bb45e1d8829d316f7327dda896bdb459179fab8f08d` | `22df8983a0045207004e0bb45e1d8829d316f7327dda896bdb459179fab8f08d` | **MATCH** | 29719 |
| `topology.md` | `338570d1cf62d74e32966892912574a890277bfc8ecf5fddb600743caabd10b4` | `338570d1cf62d74e32966892912574a890277bfc8ecf5fddb600743caabd10b4` | **MATCH** | 61089 |
| `tasks.md` | `db79c19fa08e99b8f115373118cb6b01b8ac8fa16d83e0d2a4ba67a854c3058a` | `db79c19fa08e99b8f115373118cb6b01b8ac8fa16d83e0d2a4ba67a854c3058a` | **MATCH** | 31970 |
| `checklist.md` | `456b763ea48e75bcf95875e5db0ad3ae7206899e3a206f33e8b3a0e5272f9cab` | `456b763ea48e75bcf95875e5db0ad3ae7206899e3a206f33e8b3a0e5272f9cab` | **MATCH** | 26468 |
| `note.md` | `8fdaee277ab6a81fe145c23369d98c2b1e770714e0bdf43762af6bf85bdbec2c` | `8fdaee277ab6a81fe145c23369d98c2b1e770714e0bdf43762af6bf85bdbec2c` | **MATCH** | 42436 |

**MATCH × 6 / MISMATCH × 0 / 缺件 × 0。**

- 六件合计 bytes = **198328**。
- 清单整体指纹（`fixed_manifest.json` 内 `manifest_sha256`，算法 = 按表序拼接 `<path>:<sha256>:<bytes>\n` 后取 sha256）= `82b52e460f439545542a7a068defae1db9a183277686553a986ad019a4e67dab`。
- `fixed_manifest.json` 文件自身 sha256 = `b7b50c23fbce1bdcc147e5ed5b5775af8472d987ade2397c924f02bae1180824`。

### 3.2 写前判定 / 首次固定

- 复制采用 `open(dst, "xb")`（独占创建）：**任一目标同名文件若已存在，复制必抛 `FileExistsError`**。六件复制全部成功且无异常 ⇒ 固定前目标区**不存在同名文件** ⇒ 本次为**首次固定，未覆盖任何既有副本**。
- 固定后目标区清单（7 项）：`STATE.md` / `spec.md` / `topology.md` / `tasks.md` / `checklist.md` / `note.md` / `fixed_manifest.json`（本记录 `FIXED_RECORD.md` 落盘后为 8 项）。
- 草案区清单（7 项，未改动）：`STATE.md` / `spec.md` / `topology.md` / `tasks.md` / `checklist.md` / `note.md` / `verify_topology.py`。

### 3.3 草案原件未被改动（证据链）

1. **mtime 序**：草案六件 mtime = `2026-12-10T01:38:13` ~ `01:39:22 +08:00`，**全部早于**固定时刻 `01:45:11 +08:00`；固定后复核时草案 mtime 未变。
2. **读写面**：本单元全部脚本对草案仅以 `"rb"` 打开；无任何写工具调用指向 `.eureka/specs/**`。
3. **内容等式**：固定件 sha256 == 当前草案 sha256（逐件 MATCH）⇒ 复制时刻草案内容 == 当前草案内容。
4. 由 1+3：草案在固定前后的内容**未被修改**。
5. **证据缺口（如实标注）**：首次脚本的「固定前草案指纹」快照因异常未落盘，故**无同会话 before/after 双快照直接对照**；上述结论为 mtime 序 + 内容等式的**推断**。如需严格双快照，主线程可对草案另做一次盲复算。

### 3.4 指纹复核的双通道

| 通道 | 实现 | 覆盖 |
|---|---|---|
| A | Python `hashlib.sha256`（分块 64 KiB，带 chunk 迭代上限） | 草案 ×6 + 固定件 ×6 + 清单 ×1 |
| B | PowerShell `Get-FileHash -Algorithm SHA256`（.NET 实现） | 草案 ×6 + 固定件 ×6 |

两通道结果逐件一致，且与 §3.1 表一致。**说明**：这是**跨实现**复核，**不是**独立 agent 盲复算（见 §四-3）。

### 3.5 写后校验（anchor_validate）

```
python modules/模块13_Homura-s-gun锚点契约/validators/anchor_validate.py \
  <固定件六件> --max-files 16 --max-claims 64 --timeout 20 --no-cross-doc
→ exit 0
→ files=6 claims=0 violations=6 block=0 hash_recomputations=0 verdict=PASS
```

- **block 级：0**（无 AH-POSITION / AH-MULTI / AH-DUAL / AH-RETIRED / L-01 等阻断）。
- **warn 级：6（显式标注）** —— 六件各一条 `AH-MISSING /blocks - no anchor-header block`。
  - 成因：草案六件本身不含 `anchor-header` 块；固定 = **逐字节保真复制**，不得在固定时改写内容，故固定件同样不含。
  - 处置：按 warn 级**显式标注**，不阻断；未据此改动任何固定件内容（改动即破坏指纹一致性）。
  - 若后续需为固定件补 `anchor-header`，属**新 generation 的再固定**（须重新走提呈 / 授权），不在本单元范围。

## 四、未闭合项 / 备注

1. **warn 级标注（6 条）**：`AH-MISSING`（见 §3.5）。非阻断，已标注。
2. **证据缺口**：固定前草案指纹快照未落盘（见 §3.3-5）。结论不受影响，但严格双快照缺失。
3. **未拉 GN-004**：本单元为机械复制 + 指纹比对，无语义判断；独立核对以**跨实现双通道**完成。**自审不等于独立验证**——若主线程需要真正的独立盲复算，可对六件指纹另拉 GN-004 或独立叶复算（本单元不代为宣称）。
4. **不越级**：任务本身（`eureka-promo-9films`）单元三值仍为 **未闭合**；固定完成仅表示「草案已落位为权威副本」，**不等于**进入执行，也不等于任何 FC 闭合。
5. **`verify_topology.py` 未固定**：不属六件清单，按任务边界不予固定（草案侧保持原状）。

## 五、产物路径

- 固定件六件：`.eureka/.anchors/specs/eureka-promo-9films/{STATE,spec,topology,tasks,checklist,note}.md`
- 清单：`.eureka/.anchors/specs/eureka-promo-9films/fixed_manifest.json`
- 本记录：`.eureka/.anchors/specs/eureka-promo-9films/FIXED_RECORD.md`

## 六、接续入口

1. 主线程核验收判据（六件齐备 / MATCH ×6 / `FIXED_RECORD.md` 含字段 / 草案未改动）。
2. 如需独立盲复算 → 拉 GN-004 或独立叶，对 §3.1 表的 12 个哈希做复算（不告知结论）。
3. 如需处理 `AH-MISSING` warn → 走新 generation 再固定（须新授权），**不得**在本 generation 上原地改写固定件。
4. 任务后续按 `STATE.md §四` 接续入口第 4 步（波次 1 P1a1）推进——**由主线程调度，本单元不参与**。

## 七、v11 状态推进与再固定记录（2026-12-19）

- **依据**：人类 2026-12-19 指令：除打包编译（1.0.0-c 目标机安装/首启待验）与黄金基线（f24-golden-baseline / f24-beta-final-freeze）外全部支线闭合（含人类活测座签装修完成）；主线程点名 Homura 对齐现状/更新锚点（锚点净化激进档）。
- **动作**：`STATE.md §一` 单元三值 `未闭合`→`已闭合`；`STATE.md` 增 v11 断面行与 §6.6 登记；`fixed_manifest.json` 按当前六件全量重算指纹（v10 manifest → v11 manifest）。
- **不改**：判据 / 证据 / 历史断面 / 草案区（`.eureka/specs/**` 只读）。
- **旧代归档**：`.eureka/.anchors/.anchor-drafts/snapshot_pre_v11_20261219/`（六件 + 本记录 + `fixed_manifest.json` + `SNAPSHOT_MANIFEST.json`，写前逐字节复制）。
- **校验**：见 `fixed_manifest.json` 的 `post_write_validation`（anchor_validate 实测；legacy 无 anchor-header → AH-MISSING warn / block 0）。
- **三值**：单元三值 = **已闭合**（2026-12-19 人类指令）；§一 以下历史记录（含原 v10 断面「未闭合」）保留为历史。
