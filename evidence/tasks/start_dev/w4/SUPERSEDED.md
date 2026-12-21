# SUPERSEDED — V1 收口包（2026-11-20 12:43）已被 V2 取代

本目录下以下 V1 产物中的「provider 缺失默认降级」「40 case PASS」口径**作废**，不得作为
当前验收依据（原文保留作历史回溯）：

- `REPORT.md`（V1 中层收口包）
- `REVIEW.md`（V1 启动前复核）
- `GROUP_CONTRACT.md`（V1 组级契约；其 §3 / §7 的 provider 默认降级条款由 V2 §5.1 作废）

## 现行权威（V2，2026-11-20）

| 文档 | 作用 |
|---|---|
| `test_reports/start_dev/w4/GROUP_CONTRACT_V2.md` | 组级冻结契约（provider fail-closed、detached 判据、HSG、R17 路径/端口） |
| `.trae/documents/20261120_模块0_startup无痛与R17启动器分文件修复.md` | 变更档（问题/方案/回滚/验证） |
| `test_reports/start_dev/w4/INDEPENDENT_REVIEW_V2.md` | Lane D 独立盲复核 |
| `test_reports/start_dev/w4/GROUP_REPORT_V2.md` | 组 lead 整合与残差 |

## 关键口径差异

1. provider：V1 = 默认降级（degraded）；**V2 = 默认 fail-closed**（`FAILED(provider_absent)`，
   `--allow-no-provider` 仅显式 UI 诊断）。
2. 代码：V1 hash `76f22109...`；**V2 start_dev.py = `8ACE927C6412E9DA89D53903BB585B8B2B1A0492648B6F664761F4ED93D56757`**
   （145102B），FREEZE.json 已更新。
3. 验收：V1 40 case 不再引用；V2 证据见 `a2/**` 与 `test_reports/r17/**`。

> 真实 provider key 当前为空；真实 dev / HSG live / 真实 owner 正向路径仍按
> `BLOCKED` / `UNDECIDABLE` 记录（见 GROUP_REPORT_V2 §4）。
