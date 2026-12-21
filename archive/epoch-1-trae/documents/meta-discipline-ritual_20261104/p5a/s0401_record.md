# s0401 安全文件写入闸门记录 — rules-7 拆分 + skill 纯门 + 四位置同步

- 验证对象：人类 2026-11-04 批准结构性重构（rules-7 → 索引 + a 动作 + b 抽象；skill → 纯门 + 三 ref；四位置同步）
- 验证时间：2026-11-04
- 场景归类与判定：

| 目标 | 场景归类 | 判定 | 依据 |
|---|---|---|---|
| eureka `.opencode/rules/rules-7[a/b].md`、`.eureka/rules/rules-7[a/b].md` | **核心资产** | **ALLOWED（人类显式处理）** | 人类 2026-11-04 显式批准；改前快照 + 回滚 |
| eureka `.opencode/skills/G0-meta-discipline-ritual/**`、`.eureka/skills/...` | 自建资产 / 人类授权例外 | **ALLOWED** | 人类显式授权 |
| 机械化 `.opencode/rules/rules-7[a/b].md`、native `.opencode/rules/rules-7[a/b].md` | 跨工程核心资产 | **ALLOWED（人类显式处理）** | 人类显式授权同步 |
| 机械化/native `.opencode/skills/G0-meta-discipline-ritual/**` | 跨工程自建资产 | **ALLOWED（人类显式处理）** | 人类显式授权同步 |
| 四位置 `rules-0.md` 引用更新 | 核心资产引用 | **ALLOWED（人类显式处理）** | 人类显式授权更新引用 |
| eureka `AGENTS.md` / `ANCHORSHISTORY.md` / `current-note.md` / S5 tasks / H-15 registry / 验收包 / 变更档 | 核心资产 / 交接锚点 / live 台账 | **ALLOWED** | 更新 v43 与 live 引用 |

## 改前快照

目录：`.trae/documents/meta-discipline-ritual_20261104/p5a/snapshots/`

| 位置 | 文件 | 改前 SHA256 |
|---|---|---|
| eureka `.opencode` | rules-7.md | `232A02E73EE1D72C51F1412C4FCB4E0B9E7C0E8C8597CF2A267183D71FE93864` |
| eureka `.opencode` | rules-0.md | `2D77DA1CDDE37028BB4A065536827EAA353C796A4735E20C6F2A99A6C2E70E06` |
| eureka `.opencode` | SKILL.md | `D295A573FCE8F1CE036F7434506FA6E65D75895CEB535F1AF881F388A3512BEC` |
| eureka `.eureka` | rules-7.md | `111D5897BFF7D3851CBC79275F88D0BBE8478E87908010D7E4C94987FE0CD6D8` |
| eureka `.eureka` | rules-0.md | `D824135AE8E17930B2D9FCF293EE453ADC61C91390AD027315CD3628DCA08AD9` |
| eureka `.eureka` | SKILL.md | `D295A573FCE8F1CE036F7434506FA6E65D75895CEB535F1AF881F388A3512BEC` |
| 机械化 `.opencode` | rules-7.md | `232A02E73EE1D72C51F1412C4FCB4E0B9E7C0E8C8597CF2A267183D71FE93864` |
| 机械化 `.opencode` | rules-0.md | `3145F7F47868F443DC17D5E12CD717A7B5D11410C7A63B74217B78248836ADBF` |
| 机械化 `.opencode` | SKILL.md | `D295A573FCE8F1CE036F7434506FA6E65D75895CEB535F1AF881F388A3512BEC` |
| native `.opencode` | rules-7.md | `232A02E73EE1D72C51F1412C4FCB4E0B9E7C0E8C8597CF2A267183D71FE93864` |
| native `.opencode` | rules-0.md | `2D77DA1CDDE37028BB4A065536827EAA353C796A4735E20C6F2A99A6C2E70E06` |
| native `.opencode` | SKILL.md | `D295A573FCE8F1CE036F7434506FA6E65D75895CEB535F1AF881F388A3512BEC` |
| eureka root | `AGENTS.md` | `92D8247C40EFF1CF30D81D546DA8B3B01C24A1932C4826BBADE2B6E869B17728` |
| eureka root | `ANCHORSHISTORY.md` | `5D8DC6A6BA3F2BBC8FE481B5BED218082CD3BEFD09F039DDAFE9E51F834B2A2F` |
| eureka root | `current-note.md` | `5F969C2EA3015181754D60DBC8E2A2A302ED303BC9A26AB098A1E3C62E1796F5` |

> refs 改前不存在（四位置均无 `references/`）。

## 回滚方法

1. 四位置：用 `snapshots/<loc>/*` 覆盖回 rules-7.md / rules-0.md / SKILL.md；删除新增的 `rules-7-a.md` / `rules-7-b.md` / `references/`。
2. eureka 根锚点：用 `snapshots/eureka_root/*` 覆盖回 AGENTS.md / ANCHORSHISTORY.md / current-note.md。
3. 复算 SHA256 应回到上表改前值。

## 边界

- 只改四位置 rules-7/规则引用/skill/refs 与 eureka 根锚点/证据；未改 `public/`、cherry、opencode 源码、其它 rules；未 git 提交；未启 dev；未碰共享核/桥。
- `.eureka` side-specific 的 §〇/§七/§八/§九 抽象内容已并入 common `rules-7-b.md`；四位置 a/b/index 逐字节一致。
