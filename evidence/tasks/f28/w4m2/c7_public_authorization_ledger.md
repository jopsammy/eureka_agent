# f28 W4-M2 · C7 public 契约变更授权台账（补证）

> **性质**：C7（f28-C7「触核可控 + 契约零未授权改动」）的**补证材料**（Q7=投资补证）。
> **边界**：本文件为**只读整理**——不写 `public/`、不代 Geass/人类裁决、不伪造哈希。
> **纪律**：`s_c3_package §二.2` 明确「E-C7-1/E-C7-2 必须由 Geass/人类/他车道 owner 提供或确认；f28 自己写『我未改』不构成独立证据」。故本台账**只做映射与缺口登记**，逐文件 sha256 一列标注 `待 Geass 独立复核`。

---

## 〇、口径与缺口（先说不可判）

1. **无 pre-f28 public 字节基线**：仓库无 git commit、`public/` 未跟踪；11-03 快照只是「当时值」，不是「f28 改前值」。**因此本台账不能字面证明「逐字节未变」**。
2. **f28 窗口内 public 已发生授权内新增**（见 §一）：f28 I4 capability 契约、URSL undo 契约族、f39 subagent 2.0.0、f34 subagent_limits 1.1.0 等；旧 46 文件聚合快照已过期，不能再用。
3. **本台账能做的**：把当前 `public/` 变更**逐条映射到 CHANGELOG 记录的授权链**，并标出「无授权记录 / 无法归因」的条目。**sha256 与『逐字节未变』的独立复核归 Geass（E-C7-1）**。

---

## 一、public 变更 → 授权链映射（现状台账）

> 来源：`public/schema/CHANGELOG.md` + `public/schema/capability/CHANGELOG.md`（只读）；目录清单来自只读枚举（`public/schema` 13 entries / `undo` 11 / `capability` 2 / `subagent` 7，2026-11-08）。
> 授权链字段严格抄自 CHANGELOG，不新增解释。

| # | 文件/目录 | 版本 | 授权链（CHANGELOG 原文依据） | 执行 | f28 责任 |
|---|---|---|---|---|---|
| 1 | `public/schema/capability/capability_semantics.schema.json` | 1.0.0（新增） | 人类 2026-11-04 裁「B 改 public 契约 + s0601」；2026-11-05 逐项批准 5 项；s0601 上交 `f28-i4-capability-semantics-20261104-r2` | Geass | **f28 自身**（I4） |
| 2 | `public/schema/capability/CHANGELOG.md` | 同批 | 同上 | Geass | **f28 自身** |
| 3 | `public/schema/undo/**`（10 schema + CHANGELOG） | 1.0.0（新增） | 人类 2026-11-05 裁「V-URSL-2 **A**：全部 10 个落 `public/schema/undo/**`」；s0601 新契约族 | Geass | 他车道（URSL） |
| 4 | `public/schema/subagent/subagent_cluster_actions.schema.json` | 2.0.0 | 人类 2026-11-05 最终裁决；s0601 `f39-v1-cluster-actions-2.0.0-20261105` | Geass | 他车道（f39） |
| 5 | `public/schema/subagent/root_terminal_record.schema.json` | 2.0.0 | 同上 | Geass | 他车道（f39/f34） |
| 6 | `public/schema/subagent/subagent_state.schema.json` | 1.2.0 | 同上（MINOR additive） | Geass | 他车道（f39） |
| 7 | `public/schema/subagent/subagent_tree.schema.json` | 1.0.0（不变，文档补注） | 同上（结构零改动） | Geass | 他车道（f39） |
| 8 | `public/config_template/subagent_limits.schema.json` | 1.1.0 | 人类 2026-11-05 G-5 选 B；s0601 `f34-g5-subagent-limits-grace-confirm-20261105` | Geass | 他车道（f34） |
| 9 | `public/schema/governance_event_log/governance_event_log.schema.json` | 1.1.0 | 人类批准 + GN-004；f37 CH-HSG-1（MINOR + 同批迁移） | Geass | 他车道（f37） |
| 10 | `public/schema/anchor/*`（6 文件） | 1.0.0（新增） | 人类 2026-11-02 批（CH-HSG-2 落位）+ GN-004；s0601 | Geass | 他车道（f37） |
| 11 | `public/config_template/governance_mode_preset.schema.json` 等 3 文件 | 1.1.0/1.1.0/1.0.0 | 人类 2026-11-01 批#2 裁决「V3 契约签发 = 直接授权、批准」 | Geass | 他车道（f26） |

> **说明**：以上为**当前存在的变更**；其授权链均有 CHANGELOG 记录。**未在本表出现的 `public/` 历史冻结件**（ide_panel / blackbox / kernel / 根级 demo schema 等）属 S4.5 及更早冻结，本次窗口未见新变更记录。

---

## 二、E-C7-1 / E-C7-2 / E-C7-3 / E-C7-4 缺口登记

| 证据 | 内容 | 现状 | 归属 |
|---|---|---|---|
| **E-C7-1** | public 变更**逐文件 sha256** + 变更时间 + 授权通道 + owner | **未产出**（f28 不得自证；须 Geass/人类独立复核） | Geass + 人类（治理面） |
| **E-C7-2** | f28 窗口 public 增/改/删清单 + f28 vs 他车道归属 | **本文件 §一 为映射骨架**；**逐文件哈希与 mtime 未取**（bash 对 `public/**` 拒绝；且无 git 基线） | Geass/Homura + 各 owner ack |
| **E-C7-3** | 核 `opencode/**` 零改动声明（全树哈希或等效） | **弱闭合**：f28 判定「不触核」（V2 不适用）；无全树 pre-f28 哈希基线 | 核归属方 + f28 |
| **E-C7-4** | 当前 public 聚合复算（替代过期 46 文件值） | **未产出**（需对 `public/**` 全树哈希；本叶受 bash 拒绝约束，未取） | 独立复核者 |

> **诚实结论**：C7 仍为**当前不可判定**（与 `s_c3_package §二.3` 一致）。本补证把「授权链映射」补齐为可复核骨架，但**不**把「无授权变更」写成已成立；`opencode/` 零改动仍为弱闭合。**不阻塞 C10 定义面，但阻塞 f28 签收与「契约零未授权」全局声明**。

---

## 三、本批（W4-M2）对 public 的影响

- **零**：本批未写 `public/` 任何文件；无 s0601 提交；无契约补丁。
- 若后续需变更契约（例如 compact 键格式若需契约承载），只出 s0601 patch，不直接编辑。
