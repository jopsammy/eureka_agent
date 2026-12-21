# s0401 安全文件写入闸门记录 — 改名 G0- + 元污染清理

- 验证对象：人类 2026-11-04 追加裁决 A/B/C/D（skill 改名 `G0-meta-discipline-ritual` + 元污染清理 + 引用更新）
- 验证时间：2026-11-04
- 场景归类与判定：

| 目标 | 场景归类 | 判定 | 依据 |
|---|---|---|---|
| `.opencode/rules/rules-7.md`、`.eureka/rules/rules-7.md` | **核心资产** | **ALLOWED（人类显式处理）** | 人类 2026-11-04 显式裁决；改前快照 + 回滚 |
| `.opencode/skills/meta-discipline-ritual/**` → `G0-meta-discipline-ritual/**` | 自建资产（重命名 + 改写） | **ALLOWED** | 非 public/AGENTS；人类显式授权 |
| `.eureka/skills/meta-discipline-ritual/**` → `G0-meta-discipline-ritual/**` | 默认只读 + 人类授权例外 | **ALLOWED（人类显式处理）** | 人类 2026-11-04 显式授权 |
| `AGENTS.md`（仅 §4.1.1/§4.17） | **核心资产** | **ALLOWED（人类显式处理）** | 人类 2026-11-04 显式裁决 |
| `ANCHORSHISTORY.md` / `current-note.md` | 工程交接锚点 | **ALLOWED** | append/定点更新；格式校验 |
| `.trae/specs/s5-finalization/tasks.md` / `test_reports/s5_human_live_registry.md` | live 台账 / 活测登记 | **ALLOWED** | 仅更新 live 引用（旧名→G0-） |
| `.trae/documents/**` 变更档/验收包/证据 | 工程交接锚点 / 证据 | **ALLOWED** | 更新 live 引用与 hash |

## 改前快照

目录：`.trae/documents/meta-discipline-ritual_20261104/p2a/snapshots/`

| 文件 | 改前 SHA256 | 大小 |
|---|---|---|
| `.opencode/rules/rules-7.md` | `EE6E3DBF27D8C14A2C51FBDD96B8087E8F6A2080503B94816F15E7D9E3A47529` | 16,937 B |
| `.eureka/rules/rules-7.md` | `D9F3B66B0910200B4B9B31690BCE1B46485024DF610E5E4A76E0A5880C143DBC` | 26,067 B |
| `AGENTS.md` | `80E08F49F3AF0292B5A3151B9B80E2E568BA227BB451097DD4E02D2F08E14958` | 89,866 B |
| `ANCHORSHISTORY.md` | `533C60B5604971437B218BE9A54076C93C31901C0B665797AEA5A716A3E86A28` | 61,324 B |
| `current-note.md` | `5D8339CAA62377A6A11F0566F4CEB53D2E326BC945F3959C50739CD89F1B3097` | 160,087 B |
| 旧 skill（两文件同 hash） | `486FD5F8251E2D08F47D6C1258878D10352309A86F3A4FADC8CE4C37793B7EA4` | 4,418 B |
| `.trae/specs/s5-finalization/tasks.md` | `0ECA88DE9C1C3DE47D8B29CCB1193C0817D60792279D1854827C3A0A494F6FB5` | 61,248 B |
| `test_reports/s5_human_live_registry.md` | `E85C454A0E29949C4C9A6F81B9364309F6A8C2985EC781F78AEAC14C35B292A5` | 29,996 B |

## 回滚方法

1. rules：用 `snapshots/opencode_rules-7.md` / `snapshots/eureka_rules-7.md` 覆盖回原路径。
2. skill：删除 `G0-meta-discipline-ritual/` 双侧目录；用 `snapshots/old_skill_{opencode,eureka}/SKILL.md` 重建 `meta-discipline-ritual/` 双侧目录。
3. 锚点/台账：用 `snapshots/AGENTS.md` / `ANCHORSHISTORY.md` / `current-note.md` / `tasks.md` / `s5_human_live_registry.md` 覆盖回原路径。
4. 复算各 SHA256 应回到上表改前值。

## 边界

- 只改上述 live 资产与证据；未改 `public/`、cherry、opencode 源码、其它 rules；未 git 提交；未启 dev；未碰共享核/桥。
- 旧名 `meta-discipline-ritual` 仅允许保留在历史证据/历史文档中，并在验收包注明。
