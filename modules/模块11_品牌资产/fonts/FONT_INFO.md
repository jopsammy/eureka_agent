# 字体与许可记录（wordmark 转曲源）— 2026-10-18 换源批

> **用途**：本目录字体文件**仅入生成链与证据**（`gen_wordmark_inter.py` 转曲 `Eureka Agent`）；**产品产物无字体依赖**（转曲为纯路径），字体文件不进产物运行时。

## 一、字体清单

| 项目 | 值 |
|---|---|
| 字体名 | **Inter**（4.1 release 内静态字重） |
| 使用文件 | `Inter-Bold.ttf`（wght 700）、`Inter-Light.ttf`（wght 300） |
| 版本 | `Version 4.001;git-9221beed3`（UPM 2048） |
| 来源 | GitHub `rsms/inter` release **v4.1**（published 2024-11-16） |
| 下载 URL（真实下载地址） | `https://github.com/rsms/inter/releases/download/v4.1/Inter-4.1.zip` |
| 抽取路径（zip 内） | `extras/ttf/Inter-Bold.ttf` · `extras/ttf/Inter-Light.ttf` |
| 下载方式 | GitHub API 查 latest release → 取 assets `browser_download_url` → urllib 下载（2026-10-18） |

## 二、sha256（存档复算）

| 文件 | sha256 |
|---|---|
| `Inter-Bold.ttf` | `288316099B1E0A47A4716D159098005EEF7C0066921F34E3200393DBDB01947F` |
| `Inter-Light.ttf` | `164414F0AACBE98A7E64ADDC43F7B3BFD2E32F7B90E101FEEAB227F14C371BDA` |
| `LICENSE.txt` | `262481E844521B326F5ECD053E59B98C8B2DA78C8EE1BDBB6E8174305E54935A` |

## 三、许可

- **SIL Open Font License, Version 1.1**（OFL-1.1）——版权行：`Copyright (c) 2016 The Inter Project Authors (https://github.com/rsms/inter)`。
- 官方许可全文已随包存档于本目录 `LICENSE.txt`（自 Inter-4.1.zip 内 `LICENSE.txt` 原样抽取，sha256 见上）。
- **转曲使用合规性**：OFL-1.1 允许字形衍生与嵌入；本项目仅以字形轮廓转曲为 logo 图形（非再分发字体软件本体）。（字体**不**随产品分发。）

## 四、选型理由（与 Segoe UI 观感相称性）

- Inter 与 Segoe UI 同属现代人文主义无衬线（neo-grotesque/humanist 谱系）：大字腔（x-height）、开口结构和笔画对比度相近 → 同字重替换后 lockup 节奏与体量感基本延续。
- 静态字重直接可用（无需可变字体实例化）；UPM 2048 与旧源一致（转曲脚本零特判）。
- 段位对应：`Inter-Bold` ← Segoe UI Bold（Eureka）；`Inter-Light` ← Segoe UI Light（Agent）。**逐字重映射见 `FINAL_README.md` §五-2。**
