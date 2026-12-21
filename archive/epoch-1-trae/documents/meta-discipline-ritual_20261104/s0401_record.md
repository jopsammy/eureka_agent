# s0401 安全文件写入闸门记录 — meta-discipline-ritual

- 验证对象：本轮写入目标
- 验证时间：2026-11-04
- 场景归类与判定：

| 目标 | 场景归类 | 判定 | 依据 |
|---|---|---|---|
| `.opencode/rules/rules-7.md` | 核心资产（规则真相源） | **ALLOWED（人类显式处理）** | 人类 2026-11-04 显式授权新增 §十二；已做改前快照 + 回滚方法 |
| `.eureka/rules/rules-7.md` | 核心资产 + 默认只读 | **ALLOWED（人类显式处理）** | 人类 2026-11-04 显式授权双侧同文；`.eureka/rules/**` 默认只读，本授权为显式例外；已做改前快照 + 回滚 |
| `.opencode/skills/meta-discipline-ritual/**` | 普通自建资产（新建） | **ALLOWED** | 非 public/、非 `.trae/rules/`、非 AGENTS；新建目录 |
| `.eureka/skills/meta-discipline-ritual/**` | 默认只读 + 人类授权例外 | **ALLOWED（人类显式处理）** | 人类 2026-11-04 显式授权双侧 skill；已记录“人类显式处理” |
| `.trae/documents/**`（变更档 / 证据） | 工程交接锚点 | **ALLOWED** | 命名与元数据按 rules-6 校验；证据目录为子目录留痕 |

## 前置快照与回滚

- 改前快照目录：`.trae/documents/meta-discipline-ritual_20261104/snapshots/`
  - `opencode_rules-7.md`（SHA256 `E12A1AA8196A00B4BB94B399A1DA1B697F7093472B50CC1DE34677A91098C8AE`）
  - `eureka_rules-7.md`（SHA256 `B202EDF103D5411EC240E73F5E3721E072D0B0F5B16679C67D7D026B0A8DB752`）
- skill 目录改前不存在（`Test-Path` = False，双侧）。
- **回滚方法**：
  1. 规则：用上述两份快照覆盖回对应路径（`Copy-Item -LiteralPath snapshots\opencode_rules-7.md -Destination .opencode\rules\rules-7.md -Force`，eureka 同理）；随后复算 SHA256 应回到改前值。
  2. skill：删除新建的 `.opencode/skills/meta-discipline-ritual/` 与 `.eureka/skills/meta-discipline-ritual/`（改前不存在）。
  3. 证据/变更档：保留（不影响产品），如需彻底回退可一并删除证据目录。

## 说明

- 人类显式授权不替代闸门：本记录即闸门判定与留痕，写入范围严格限定在本轮授权清单内（两个 rules-7 + 两个 skill 目录 + `.trae/documents/`）。
- 未触碰 `public/`、`AGENTS.md`、其它 rules、cherry 与 opencode 源码。
