# s0401 安全文件写入闸门记录 — 拓扑前提 / 信息集升级 + 机械化同步

- 验证对象：人类 2026-11-04 批准（rules-7 §十二 / G0-meta-discipline-ritual 升级为「拓扑前提 + 信息集」；每层拓扑、前提失效才重读、波次/节点是复核点不是触发器；三处同步）
- 验证时间：2026-11-04
- 场景归类与判定：

| 目标 | 场景归类 | 判定 | 依据 |
|---|---|---|---|
| eureka `.opencode/rules/rules-7.md`、`.eureka/rules/rules-7.md` | **核心资产** | **ALLOWED（人类显式处理）** | 人类 2026-11-04 显式批准；改前快照 + 回滚 |
| eureka `.opencode/skills/G0-meta-discipline-ritual/**`、`.eureka/skills/G0-meta-discipline-ritual/**` | 自建资产 / 人类授权例外 | **ALLOWED** | 人类显式授权 |
| `D:\机械化内存整理\.opencode\rules\rules-7.md` | 跨工程核心资产 | **ALLOWED（人类显式处理）** | 人类显式授权同步 |
| `D:\机械化内存整理\.opencode\skills\G0-meta-discipline-ritual/**` | 跨工程自建资产 | **ALLOWED（人类显式处理）** | 人类显式授权同步 |
| `AGENTS.md` / `ANCHORSHISTORY.md` / `current-note.md` / S5 tasks / H-09 registry / 验收包 / 变更档 | 核心资产 / 交接锚点 / live 台账 | **ALLOWED** | 更新 v42 与 live 引用 |

## 改前快照

目录：`.trae/documents/meta-discipline-ritual_20261104/p4a/snapshots/`

| 文件 | 改前 SHA256 | 大小 |
|---|---|---|
| eureka `.opencode/rules/rules-7.md` | `FCD67FF49191437B8437888890036D24080AE3119DE0B685334CE21E6E4EC61D` | 16,702 B |
| eureka `.eureka/rules/rules-7.md` | `AF2B4E0DAC7A32DDE03E40643E23D65F8EA6B2F7E071FB46DC3AFCD00A389B9D` | 25,832 B |
| eureka `.opencode/skills/G0-meta-discipline-ritual/SKILL.md` | `57B893B4028150181384141F207D1803764AF59A953B03C56609B68346482670` | 2,576 B |
| eureka `.eureka/skills/G0-meta-discipline-ritual/SKILL.md` | 同上 | 2,576 B |
| `AGENTS.md` | `08F2112EB6FB20C92ABEF774F84B6852546D5BF8B8CD934D59EC238D41283591` | 89,998 B |
| `ANCHORSHISTORY.md` | `3C291545E674B505A38B74FC7EB7E61C9BCCEFA79FF134281D79ADBC5299DF29` | 62,192 B |
| `current-note.md` | `F0CF44E8550A2D038D33247CB36EE92B9AEAE34F7EAF636DBE3D81C47C162AA7` | 159,982 B |
| 机械化 `.opencode/rules/rules-7.md` | `FCD67FF49191437B8437888890036D24080AE3119DE0B685334CE21E6E4EC61D` | 16,702 B |
| 机械化 `.opencode/skills/G0-meta-discipline-ritual/SKILL.md` | `57B893B4028150181384141F207D1803764AF59A953B03C56609B68346482670` | 2,576 B |

> 跨工程改前一致：机械化 rules-7 与 eureka `.opencode` 全文件同 hash；两侧 skill 同 hash。

## 回滚方法

1. eureka rules/skill：用 `snapshots/eureka/*` 覆盖回对应路径。
2. 机械化 rules/skill：用 `snapshots/jixiehua/*` 覆盖回对应路径。
3. 锚点：用 `snapshots/eureka/AGENTS.md` / `ANCHORSHISTORY.md` / `current-note.md` 覆盖回原路径。
4. 复算 SHA256 应回到上表改前值。

## 边界

- 只改上述 rules/skill/AGENTS/ANCHORSHISTORY/current-note/证据；未改 `public/`、cherry、opencode 源码、其它 rules；未 git 提交；未启 dev；未碰共享核/桥。
- 机械化工程只改 `.opencode/rules/rules-7.md` 与 `.opencode/skills/G0-meta-discipline-ritual/SKILL.md`。

## 5. description-only 召回实验（人类 2026-11-04 批准）

- 范围：仅三处 skill frontmatter `description`；**body 逐字节未动**。
- 三处路径：eureka `.opencode` / `.eureka` / 机械化 `.opencode` 的 `G0-meta-discipline-ritual/SKILL.md`。
- 改前 full `dd034a80…` / body `0e65ad7a…`；改后 full `d295a573…`（三处 identical）/ body `0e65ad7a…`（未变）。
- 未跑 GN-004（描述实验，不升级语义）；未改 rules/AGENTS/ANCHORSHISTORY/current-note 正文。
