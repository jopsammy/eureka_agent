# s0401 安全文件写入闸门记录 — 删除 rules-7 索引 + a/b AC 范式 + skill 角色责任 + 四位置

- 验证对象：人类 2026-11-04 驳回上一版，要求删除 `rules-7.md` 索引、a/b 改 AC 范式、skill 补角色责任与两条动作门、refs 动作化、四位置同步
- 验证时间：2026-11-04
- 场景归类与判定：

| 目标 | 场景归类 | 判定 | 依据 |
|---|---|---|---|
| 四位置 `rules/rules-7.md`（删除） | **核心资产** | **ALLOWED（人类显式处理）** | 人类 2026-11-04 显式驳回并要求删除；改前快照保留 |
| 四位置 `rules/rules-7-a.md` / `rules-7-b.md` | **核心资产** | **ALLOWED（人类显式处理）** | 人类显式授权改 AC 范式 |
| 四位置 `rules/rules-0.md` / `rules-8.md` / live skills 引用 | 核心资产引用 | **ALLOWED（人类显式处理）** | 人类要求清零旧引用 |
| 四位置 `skills/G0-meta-discipline-ritual/**` | 自建资产 / 人类授权例外 | **ALLOWED** | 人类显式授权 |
| eureka `AGENTS.md` / `ANCHORSHISTORY.md` / `current-note.md` / S5 tasks / H-15 registry / 验收包 / 变更档 | 核心资产 / 交接锚点 / live 台账 | **ALLOWED** | 更新 v44 与 live 引用 |

## 改前快照

目录：`.trae/documents/meta-discipline-ritual_20261104/p6a/snapshots/`

| 位置 | 文件 | 改前 SHA256 |
|---|---|---|
| eureka `.opencode` | rules-7.md | `32EA7BB8452F2FB530F4EC520CF5935A7C8B21D194B37998F6007D43139D7021` |
| eureka `.opencode` | rules-7-a.md | `3E97DB1735F3EA3AF5D0350C0F62630570EB39E585D2AAFDA596CF6B2BE55F0E` |
| eureka `.opencode` | rules-7-b.md | `835731FF639D11A031186944916F1DEC10F23E62EC6920B57EE581C284B2E0CA` |
| eureka `.opencode` | rules-0.md | `CA51A3E4D921CF923E9190392E70430FAE4B1FAFEF85B8522C3577C9C31743BD` |
| eureka `.opencode` | SKILL.md | `FAC1B238B2F1715625C11BF94DE50C728928975812BA88C862727C513884FFD0` |
| eureka `.eureka` | rules-7.md | `32EA7BB8452F2FB530F4EC520CF5935A7C8B21D194B37998F6007D43139D7021` |
| eureka `.eureka` | rules-7-a.md | `3E97DB1735F3EA3AF5D0350C0F62630570EB39E585D2AAFDA596CF6B2BE55F0E` |
| eureka `.eureka` | rules-7-b.md | `835731FF639D11A031186944916F1DEC10F23E62EC6920B57EE581C284B2E0CA` |
| eureka `.eureka` | rules-0.md | `AD02EC9AAB812E71BD6ADA79643364CD65A96EC0883439AEE04F4993669285A9` |
| eureka `.eureka` | SKILL.md | `FAC1B238B2F1715625C11BF94DE50C728928975812BA88C862727C513884FFD0` |
| 机械化 `.opencode` | rules-7.md | `32EA7BB8452F2FB530F4EC520CF5935A7C8B21D194B37998F6007D43139D7021` |
| 机械化 `.opencode` | rules-0.md | `3145F7F47868F443DC17D5E12CD717A7B5D11410C7A63B74217B78248836ADBF` |
| native `.opencode` | rules-7.md | `32EA7BB8452F2FB530F4EC520CF5935A7C8B21D194B37998F6007D43139D7021` |
| native `.opencode` | rules-0.md | `CA51A3E4D921CF923E9190392E70430FAE4B1FAFEF85B8522C3577C9C31743BD` |
| eureka root | `AGENTS.md` | `2C7794C1DB5C45361C764A113DA0B67B6C2486F234BD3039CA8C4A83B27BCEEC` |
| eureka root | `ANCHORSHISTORY.md` | `29C51F188767C847006654A2668BBD22125739F589F4FF50467B244403CAC67F` |
| eureka root | `current-note.md` | `8ABAF5759553F0D1FB06A542009725010A6E14873B1DF7B7600D52545537F1D5` |

> a/b/skill/refs 四位置改前逐字节一致；refs 三件改前 hash：main `8F58DE74…` / middle `A41A14D8…` / leaf `3D719AF6…`。

## 回滚方法

1. 四位置：用 `snapshots/<loc>/*` 覆盖回 rules-7.md / rules-7-a.md / rules-7-b.md / rules-0.md / SKILL.md / references/*。
2. eureka 根锚点：用 `snapshots/eureka_root/*` 覆盖回 AGENTS.md / ANCHORSHISTORY.md / current-note.md。
3. 复算 SHA256 应回到上表改前值。

## 边界

- 只改四位置 rules/skill/引用与 eureka 根锚点/证据；未改 `public/`、cherry、opencode 源码、其它 rules；未 git 提交；未启 dev；未碰共享核/桥。
- 历史 specs/documents 的旧引用保留，验收包注明「旧引用」；live rules/skill 旧引用清零。

## 5. 主线程验收清理元话语（2026-11-04）

- 四位置 skill 标题下「这是门，不是理论」→「先过门；过门后按角色读对应参考。…」。
- 新 skill hash `17dbb2470dc002b603a720e341c41b8e66f83d8c22ae117b43de402bb5b4bc54`（3,640 B / 50 行，四位置一致）。
- 未跑 GN-004、未改 a/b/refs/AGENTS/ANCHORSHISTORY。
