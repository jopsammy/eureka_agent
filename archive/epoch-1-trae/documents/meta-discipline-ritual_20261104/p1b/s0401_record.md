# s0401 安全文件写入闸门记录 — P1-B 登记落地

- 验证对象：人类裁决 **P1-B 选 A**（2026-11-04）
- 验证时间：2026-11-04
- 场景归类与判定：

| 目标 | 场景归类 | 判定 | 依据 |
|---|---|---|---|
| `AGENTS.md`（仅 §4.1.1 / §4.17） | **核心资产** | **ALLOWED（人类显式处理）** | 人类 2026-11-04 显式裁决 P1-B=A；限定只改 §4.1.1/§4.17；改前快照 + 回滚齐备 |
| `ANCHORSHISTORY.md`（§二 append） | 工程交接锚点（历史中枢） | **ALLOWED** | append-only 登记；不改既有条目 |
| `current-note.md`（七字段追加现状段） | 工程交接锚点 | **ALLOWED** | 按七字段语义追加现状段；不重写既有现状 |
| `.trae/documents/meta-discipline-ritual_20261104/**` | 工程交接锚点 / 证据 | **ALLOWED** | 变更档与证据目录 |

## 改前快照

目录：`.trae/documents/meta-discipline-ritual_20261104/p1b/snapshots/`

| 文件 | 改前 SHA256 | 大小 |
|---|---|---|
| `AGENTS.md` | `1EB7CABF68F003EDE4EE20CCDD10F3A74A996B8D4933DE7F55D08944D93C87B4` | 89,090 B |
| `ANCHORSHISTORY.md` | `155FD6ADC42304119C9EAB3B237EE9FC579C83E5BD83B3B79DF98739CE4F70E0` | 60,232 B |
| `current-note.md` | `E4A489DBE475F60BA97072661262BB1146E657445926EEF570F3D7AB10C6638C` | 158,796 B |

快照与改前实体逐位一致（`Get-FileHash` 复算）。

## 回滚方法

```powershell
$ev = "D:\eureka_agent\.trae\documents\meta-discipline-ritual_20261104\p1b\snapshots"
Copy-Item -LiteralPath "$ev\AGENTS.md"          -Destination "D:\eureka_agent\AGENTS.md" -Force
Copy-Item -LiteralPath "$ev\ANCHORSHISTORY.md"  -Destination "D:\eureka_agent\ANCHORSHISTORY.md" -Force
Copy-Item -LiteralPath "$ev\current-note.md"    -Destination "D:\eureka_agent\current-note.md" -Force
# 复算 SHA256 应回到上表改前值
```

## 边界

- AGENTS 仅改 §4.1.1（skill 白名单 + rules-7 第二例外）与 §4.17（一行指针）；**不改其它章节、不改头部版本行**（头部 v39→v40 同步留主线程，属本轮 AGENTS 写边界之外）。
- 未改 `public/`、其它 rules、cherry、opencode 源码；未 git 提交；未启 dev；未碰共享核/桥。
