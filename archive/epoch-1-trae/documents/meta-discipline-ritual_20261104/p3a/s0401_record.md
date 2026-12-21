# s0401 安全文件写入闸门记录 — 结构事件升级 + 机械化工程同步

- 验证对象：人类 2026-11-04 追加裁决（rules-7 §十二 / G0-meta-discipline-ritual 升级为结构事件触发 + 契约/净收益门槛；同步测试工程 `D:\机械化内存整理`）
- 验证时间：2026-11-04
- 场景归类与判定：

| 目标 | 场景归类 | 判定 | 依据 |
|---|---|---|---|
| eureka `.opencode/rules/rules-7.md`、`.eureka/rules/rules-7.md` | **核心资产** | **ALLOWED（人类显式处理）** | 人类 2026-11-04 显式授权升级；改前快照 + 回滚 |
| eureka `.opencode/skills/G0-meta-discipline-ritual/**`、`.eureka/skills/G0-meta-discipline-ritual/**` | 自建资产 / 人类授权例外 | **ALLOWED** | 人类显式授权 |
| `D:\机械化内存整理\.opencode\rules\rules-7.md` | 跨工程核心资产（测试工程） | **ALLOWED（人类显式处理）** | 人类 2026-11-04 显式授权同步 |
| `D:\机械化内存整理\.opencode\skills\G0-meta-discipline-ritual/**` | 跨工程自建资产 | **ALLOWED（人类显式处理）** | 人类显式授权同步 |
| `AGENTS.md` §4.1.1/§4.17、`ANCHORSHISTORY.md`、`current-note.md`、S5 tasks、H-09 registry、验收包/变更档 | 核心资产 / 交接锚点 / live 台账 | **ALLOWED** | 仅更新 live 引用与升级登记 |

## 改前快照

目录：`.trae/documents/meta-discipline-ritual_20261104/p3a/snapshots/`

| 文件 | 改前 SHA256 | 大小 |
|---|---|---|
| eureka `.opencode/rules/rules-7.md` | `DC3DA7FAF9EC6B5E610FAF54DFECEFCCF1F59526DA654C27E54B11E6D928B49E` | 16,271 B |
| eureka `.eureka/rules/rules-7.md` | `7B35241CA844AED2496FF75F91ACB1E4BE55FA86B1E490EE78875F2088043827` | 25,401 B |
| eureka `.opencode/skills/G0-meta-discipline-ritual/SKILL.md` | `00D93AED30966685E16F10EAA00B7CFEEE3379B3BD6923E0CA72670AF30B0FF7` | 1,923 B |
| eureka `.eureka/skills/G0-meta-discipline-ritual/SKILL.md` | 同上 | 1,923 B |
| `AGENTS.md` | `8A5800CA5E1F401B1D64153D8B9BAADA758C26D3678B5DB4A4112C1F8F185DEB` | 89,878 B |
| `ANCHORSHISTORY.md` | `CAAB59110B455E20B4BC4E97ED8F8F6AA5ECBB08B451F3BAC79FDED182AE3EB9` | 61,409 B |
| `current-note.md` | `ED6897A6EB94570E5DE244D9E5BD88E11424AF692CCEB16BF8E0C8807F1C25D3` | 160,113 B |
| 机械化 `.opencode/rules/rules-7.md` | `DC3DA7FAF9EC6B5E610FAF54DFECEFCCF1F59526DA654C27E54B11E6D928B49E` | 16,271 B |
| 机械化 `.opencode/skills/G0-meta-discipline-ritual/SKILL.md` | `00D93AED30966685E16F10EAA00B7CFEEE3379B3BD6923E0CA72670AF30B0FF7` | 1,923 B |

> 跨工程改前一致：机械化 rules-7 与 eureka `.opencode` 全文件同 hash；两侧 skill 同 hash。

## 回滚方法

1. eureka rules/skill：用 `snapshots/eureka/*` 覆盖回对应路径。
2. 机械化 rules/skill：用 `snapshots/jixiehua/*` 覆盖回对应路径。
3. 锚点：用 `snapshots/eureka/AGENTS.md` / `ANCHORSHISTORY.md` / `current-note.md` 覆盖回原路径。
4. 复算 SHA256 应回到上表改前值。

## 边界

- 只改上述 rules/skill/AGENTS/ANCHORSHISTORY/current-note/证据；未改 `public/`、cherry、opencode 源码、其它 rules；未 git 提交；未启 dev；未碰共享核/桥。
- 机械化工程只改 `.opencode/rules/rules-7.md` 与 `.opencode/skills/G0-meta-discipline-ritual/SKILL.md`。
- `tasks.md` / `s5_human_live_registry.md` 为 live 台账，未纳入本批快照；如需回滚，按 `p2a` 快照 + `p2a` 记录人工重建（GN-004 第 6 轮 P2-2 已登记）。
