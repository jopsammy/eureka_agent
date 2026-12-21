# f29 WP1 · init 骨架落盘清单（本仓实测）

> 日期：2026-11-01 · 执行者：f29-WP1
> 方式：`New-Item -ItemType Directory` + 空 `.gitkeep`（与 `initEurekaSkeleton()` 的产物形态一致：8 目录 + 8 占位文件）
> 三值：**已闭合**（就「骨架落盘」这一事实面而言；WP1 整体仍受挂点缺口影响 = `当前不可判定`）

## 一、清单

| # | 目录（相对工程根） | 存在 | `.gitkeep` | 字节 |
|---|---|---|---|---|
| 1 | `.eureka/config/` | 是 | 是 | 0 |
| 2 | `.eureka/schema/` | 是 | 是 | 0 |
| 3 | `.eureka/interface_stub/` | 是 | 是 | 0 |
| 4 | `.eureka/config_template/` | 是 | 是 | 0 |
| 5 | `.eureka/pre_generated_mock/` | 是 | 是 | 0 |
| 6 | `.eureka/global_mock/` | 是 | 是 | 0 |
| 7 | `.eureka/dependencies/` | 是 | 是 | 0 |
| 8 | `.eureka/test_cases/` | 是 | 是 | 0 |

## 二、边界核对

| 项 | 结果 |
|---|---|
| `.eureka/config/settings.json` | **不存在**（本批不写配置实体） |
| 本批是否创建 `.eureka/specs` | **否**（f25 侧创建：`CreationTime=2026-11-01 20:39:29`，早于本批 20:50:07） |
| 本批是否创建 `.eureka/documents` | **否**（f25 侧创建：`CreationTime=2026-11-01 21:21:08`，晚于本批） |
| 六对标物现状 | `rules`/`skills`/`agents` 既有（f23）；`config` 本批新建；`specs`/`documents` 归 f25 |

## 三、复算命令

```powershell
Get-ChildItem -LiteralPath "D:\eureka_agent\.eureka" -Force -Directory | Select-Object Name,CreationTime | Sort-Object CreationTime
foreach($d in @("config","schema","interface_stub","config_template","pre_generated_mock","global_mock","dependencies","test_cases")){
  "$d -> " + (Test-Path -LiteralPath "D:\eureka_agent\.eureka\$d\.gitkeep")
}
Test-Path -LiteralPath "D:\eureka_agent\.eureka\config\settings.json"
```
