# 00 · 快照与归档说明（2026-11-24 current-note 锚点净化 Wave1）

> **批次**：模块0 锚点净化 · Wave1（`current-note.md`，**激进档**，人类 2026-11-24 授权）
> **执行者**：Homura（组级 lead / 唯一写者）
> **变更档**：`.trae/documents/20261124_模块0_锚点净化.md`
> **中枢登记**：`ANCHORSHISTORY.md` §四-11 ~ §四-20（+ §〇 / §五 / §六 各一行）

## 一、本夹清单

| 文件 | 字节 | 行 | 说明 |
|---|---|---|---|
| `current-note_pre-purification.md` | 143,228 | 312 | **整份逐字节快照**（净化前原文；sha256 见下）——**V=0 唯一回滚依据** |
| `00_SNAPSHOT_info.md` | 本文件 | — | 快照与归档说明 |
| `01_frontmatter_history_20261124.md` | 19,767 | 120 | 24 个 frontmatter 键原文逐字（21 历史断面 + 2 重复口径 + `v10_3_freeze`） |
| `02_body_history_20261124.md` | 115,183 | 467 | 157 行 / 96 个下沉块原文逐字（按 §四-11~§四-20 十轴分区） |
| `03_removed_current_state_20261124.md` | 14,332 | 54 | 被压缩为「基线 / 现行约束」的 5 个键 + 6 个块的**压缩前原文** |

## 二、快照哈希与体量

```
path      : D:\eureka_agent\current-note.md
sha256    : c21e423b51be45e0e512fa831a357486033d18a6a6b9213285b903fb20034a17
bytes     : 143228        lines : 312 (CRLF)
max line  : 2065 (字符)   fm keys : 31
blocks    : 96 个 `> **…**` 块 / 11 个 `## ` 段
mtime     : 2026-11-24T10:46:45+08:00
```

**核对**：本例复制前/后 `Get-FileHash -Algorithm SHA256` 双侧一致 = 上值（字节级相同，143,228 B）。

## 三、回滚（V=0，文件级重建）

```powershell
Copy-Item -LiteralPath "D:\eureka_agent\.trae\documents\archive\anchors\purification_20261124\current-note_pre-purification.md" `
          -Destination "D:\eureka_agent\current-note.md" -Force
(Get-FileHash "D:\eureka_agent\current-note.md" -Algorithm SHA256).Hash
# 期望：C21E423B51BE45E0E512FA831A357486033D18A6A6B9213285B903FB20034A17
```

`ANCHORSHISTORY.md` 回滚 = 删除 §四-11 ~ §四-20 整段 + §〇/§五/§六 三处登记行（append-only 区段，文本锚点可精确删除）。

## 四、解析与复核约定

1. **现行源** = `current-note.md` 首屏七字段；**本夹与中枢 §四-11~§四-20 一律不得据以接续**（回溯 / 审计用）。
2. **保真** = 原文逐字搬运，未改写，未润色；换行统一 CRLF（原文件同为 CRLF）。
3. **档案正文中出现的相对路径**（如 `test_reports/…`、`.trae/…`）按工程根 `D:\eureka_agent` 解析，与原文一致。

## 五、本批遗留观察（不属本波修复范围）

1. **`ANCHORSHISTORY.md` 存在前置的混排行尾**：全文 374 处 LF-only 换行，**全部位于本次追加区之前**（首行 `# ANCHORSHISTORY…` 起即存在，§六 F3-A 段落亦有），本批追加区 0 处。属**前置缺陷**，本波不改写（保真原则），留待后续净化波次统一。
2. **`ANCHORSHISTORY.md` §六 变更史**体量与长行（含 F3-A 段落控制字符残留）建议纳入后续波次评估。
3. **L1 报告 §4 的 K02 / K03 出处标注偏差**：其全串在 `test_reports/homura_closure_20261124/{gen18,gen9}_sha256.txt`（`FIXED.json` 行），`current-note.md` 原文仅给截断形式 `f2a67af3…` / `21d64ef0…`；本批已在基线 A1 补全串并复核磁盘（信息增强，非改写）。
