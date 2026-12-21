# s0401 写前闸门判定（f29 WP2 + WP5 离线批）

> 日期：2026-11-02 · 执行者：f29 WP2+WP5 离线执行者（GL-S5-W1-PLAN 委派）
> 触发依据：写 `.eureka/config/**`、cherry 新组件、证据域与工程交接草稿。

## 一、逐目标判定

| 目标 | 场景归类 | 判定 | 依据 |
|---|---|---|---|
| `.eureka/config/migration.schema.json` | 免检通行区（§4.1.1 白名单 `.eureka/config/**`，写者 f29） | `ALLOWED`（轻量：路径命中 + 格式） | `AGENTS.md §4.1.1` |
| `.eureka/config/migration.example.json` | 同上 | `ALLOWED` | 同上 |
| `.eureka/config/settings.schema.json` | 同上 | `ALLOWED` | 同上 |
| `.eureka/config/settings.example.json` | 同上 | `ALLOWED` | 同上 |
| `cherry-studio-v1.9/src/renderer/src/components/Eureka/EurekaMigrationDialog.tsx`（新） | 免检通行区（§4.2.1 D 组逐文件列名，f29 写者） | `ALLOWED` | `AGENTS.md §4.2.1 D 组` |
| `test_reports/f29/w1/**` | 证据域 | `ALLOWED` | 证据域惯例（§4.15 offset 登记同域） |
| `test_reports/f29/w1/wp2wp5_anchor_update_draft.md` | 工程交接草稿（不落 `.trae/specs`） | `ALLOWED`（格式：三段 + 三值 + 回退点） | 委派书写面；`rules-5` 三段交接 |

## 二、明确不写（越界即停）

- `.eureka/specs/**`（f25）、`.eureka/skills/**`（只读）、`.eureka/rules/**`、`.eureka/.anchors/**`、`.eureka/archive/**`、`.eureka/sessions.index.jsonl`；
- `cherry .../pages/settings/EurekaConfigSettings.tsx`（WP1 owner）、`SettingsPage.tsx`、`hooks/agents/useEurekaProbe.ts`、`components/Eureka/EurekaProbeButton.tsx`；
- `.trae/specs/f29-runtime-config/**`（WP6 已更新至 v5）、`.trae/documents/**`、i18n 三语文件、`public/`、`opencode/`、`modules/`、根 `AGENTS.md`、`.trae/rules/`、他支线资产；
- `.eureka/config/settings.json` / `migration.json`（真实运行态，本轮不写）。

## 三、结论

- 三值：**已闭合**（放行判定完成；回滚 = 删除本批新增文件，源配置与既有文件零改动）。
- 未触发 `ASK_USER` / `BLOCKED`：无核心资产写、无跨模块破坏性动作、无 `public/` 触碰。
