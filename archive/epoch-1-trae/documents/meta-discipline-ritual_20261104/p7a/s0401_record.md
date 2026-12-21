# p7a s0401 写入闸门记录 — description 召回优化

- 时间：2026-11-04
- 任务：G0 description 召回优化（仅 frontmatter description）
- 人类授权：本轮任务显式要求「只把最佳 description 写回四位置」；属人类显式处理。
- 改前快照：`p7a/snapshots/{eureka_opencode,eureka_doteureka,jixiehua_opencode,native_opencode}_SKILL.md`

## 场景归类与判定

| 目标 | 归类 | 判定 | 理由 |
|---|---|---|---|
| `.opencode/skills/G0-meta-discipline-ritual/SKILL.md` | 核心资产（skill 本体） | **ALLOWED** | 人类显式指令；仅 description 行；body 未动 |
| `.eureka/skills/G0-meta-discipline-ritual/SKILL.md` | 核心资产（`.eureka/**` 白名单） | **ALLOWED（人类显式处理）** | AGENTS §4.1.1 白名单 + 本轮显式授权；仅 description 行 |
| `D:\机械化内存整理\.opencode\skills\...\SKILL.md` | 跨工程镜像（测试工程） | **ALLOWED** | 人类显式列名四位置之一；仅 description 行 |
| `D:\opencode与deepseek原生输出测试\.opencode\skills\...\SKILL.md` | 跨工程镜像（测试工程） | **ALLOWED** | 人类显式列名四位置之一；仅 description 行 |
| `.trae/documents/meta-discipline-ritual_20261104/acceptance_package.md` | 工程交接锚点 | **ALLOWED** | 既有命名/结构；追加证据行 |
| `.trae/documents/20261104_模块0_元纪律与仪式落地.md` | 工程交接锚点 | **ALLOWED** | 既有命名/结构；更新 hash 与证据 |

- 未触碰：`public/`、`.trae/rules/`、根 `AGENTS.md`、`ANCHORSHISTORY.md`、rules-7-a/b、references、SKILL.md body。
- 未启 dev、未 git、未碰共享核/桥。
- 未跑 GN-004（本轮为 description 优化）。

## 复算

- 四位置新 SHA256：`a92b87552261c8f43d988aa4eed5f6c7bd1e2e9c7d345d4302d6a104236473f7`（4,270 B / 46 行）
- 四位置逐字节一致：True
- body 前后同 hash：`f4efc8fc0782b4c0e2bbb184df6da9a367bca77e05e07ac47777f2200bd26e48`（unchanged True）
- description 长度：644 字符（<1024）
- 评测：基线 18/20（recall 80% / false 0%）→ 候选 B 20/20（recall 100% / false 0%）
- 证据：`test_reports/meta_discipline_test/desc_opt_20261104/REPORT.md`

## 回滚

用 `p7a/snapshots/` 下同名文件覆盖四位置 `SKILL.md` 即可恢复改前字节（旧 hash `7de7af82…` / 4,085 B）。
