# f30 B5 品牌残留扫描（scan_brand.py + 可配置白名单）

> f30 支线「品牌与表现层统一」的**静态判据工具**（B1/C-B、B5/C-T、B4/C-U 复用）。
> 上游：`.trae/specs/f30-brand-presentation/`（spec §五 写面 / checklist §二 B1/B5 复算命令）。
> 本目录只含扫描工具与证据；**扫描全程只读**，不修改 cherry 任何文件。

## 文件清单

| 文件 | 作用 |
|---|---|
| `scan_brand.py` | 扫描器（纯 Python，不依赖 ripgrep、不起子进程） |
| `brand_whitelist.json` | 默认白名单（可配置保留项，条目必填 `reason`） |
| `run_red_green.py` | 红先证两跑证据运行器（red / green 两相），产出 `evidence/` |
| `fixtures/mixed_case/` | 合成样本 A：2 条应报 + 1 条 license 白名单保留（结构精确断言用） |
| `fixtures/clean_case/` | 合成样本 B：唯一命中为 license 白名单保留（clean 通过用） |
| `evidence/` | 运行证据（summary_<phase>.json/.md + 各步原始报告） |

## 快速开始

```powershell
cd D:\eureka_agent\test_reports\f30\b5_copy

# 1) RED：对 cherry 原样扫，期望命中（证明扫描器能红）——B1/B5 落地前的基线
python scan_brand.py --root D:\eureka_agent\cherry-studio-v1.9 --surface f30 --expect hits --json-out evidence/red_real.json

# 2) GREEN：改后（B1/B5 落地后）期望 clean——b5 门禁调用
python scan_brand.py --root D:\eureka_agent\cherry-studio-v1.9 --surface f30 --expect clean --json-out evidence/green_real.json

# 3) 红先证两跑（器械自检 + 反事实断言 + 结构断言；当前应跑 red 相）
python run_red_green.py --phase red      # 全 PASS = 判据非恒真、扫描器能红
python run_red_green.py --phase green    # 改后复核用；未改前预期 GREEN-REAL FAIL（残留即证据）

# 4) 兜底重算（B5 收口复核；对照 checklist §二 B5 行）
python scan_brand.py --root D:\eureka_agent\cherry-studio-v1.9 --surface b5 --expect clean
```

## 扫描模式集（默认 4 模式，大小写不敏感）

| id | 正则 | 覆盖 |
|---|---|---|
| `name` | `cherry[-\s]*studio` | 品牌名全变体：Cherry Studio / CherryStudio / cherry-studio / cherrystudio |
| `hq` | `cherryhq` | GitHub 组织（反馈/源码链接 `github.com/CherryHQ`） |
| `domain` | `cherry-ai` | 域名/邮箱/更新源：cherry-ai.com、releases.cherry-ai.com、support@cherry-ai.com |
| `author` | `kangfenmao` | 作者/npm 命名空间：com.kangfenmao.CherryStudio、`@kangfenmao/*` |

自定义模式集：`--patterns-file patterns.json`（`{"patterns":[{"id","regex","desc"}...]}`）。

## 扫描面（surface 预设 + 覆盖）

| surface | 相对根 | 用途 |
|---|---|---|
| `f30`（默认） | `src/renderer`、`src/main`、`packages/shared`、`package.json`、`electron-builder.yml`、`dev-app-update.yml`、`build` | 全谱（含 i18n `locales/` + `translate/`、主进程身份串、更新源） |
| `b5` | `src/renderer` | 文案/链接/反馈清理核对 |
| `b1` | `package.json`、`electron-builder.yml`、`src/main`、`packages/shared` | 身份字符串核对 |
| `b4` | `electron-builder.yml`、`dev-app-update.yml`、`AppUpdater.ts`、`build/nsis-installer.nsh` | 更新源核对 |

自定义：`--roots <rel1> <rel2> ...`（覆盖 `--surface`）。

**默认排除**：目录 `node_modules/.git/dist/out/coverage/__pycache__/.vscode/.turbo`；后缀 `*.map`、`*.min.js`、`*.min.css`；二进制探测（前 8KB 含 `\x00`）；单文件 > 2MB 跳过（计入 `skipped_binary` / `skipped_large`）。

## 白名单 schema（可配置保留项）

```json
{
  "entries": [
    {
      "id": "W-XXX",
      "category": "license-attribution",
      "reason": "必填——可核对的保留理由",
      "path_globs": ["**/LICENSE*"],
      "pattern_ids": ["*"],
      "line_regex": "(?i)copyright|licen[cs]e",
      "status": "active",
      "added": "YYYY-MM-DD"
    }
  ]
}
```

匹配语义（全部条件同时成立才白名单化）：`path_globs` 对**相对路径**（`/` 分隔，支持 `**`）命中 + `pattern_ids` 含该模式（`["*"]`=全部）+ `line_regex`（可选，对**所在行**全文搜索，Python 正则，内联 `(?i)` 控制大小写）。`status=inactive` 停用不删除。**命中行仍全量出现在报告 hits 中并标 `whitelisted=true`**，仅从 `unwhitelisted` 计数排除。

默认种子条目：

- `W-DEP-SCOPE`：`'@cherrystudio/*'`、`'@kangfenmao/*'` 模块导入路径（依赖命名空间，技术标识符非表现面）；
- `W-LICENSE`：license/copyright 行（开源署名保留项，AGPL 基底署名义务）。

**白名单纪律**：新增条目必填 `reason`（缺 reason 直接报错退出码 2）；白名单只用于**确实应当保留**的项（依赖标识符/合规署名等），**不得**用于掩盖应清理的品牌残留；每条的 `added` 日期与理由随条目留痕。

## 输出（结构化清单）

`--json-out report.json` 产出完整结构化报告：`summary`（files_scanned / total / whitelisted / unwhitelisted / by_pattern / by_whitelist_entry / aborted）+ `hits[]`（`file` / `line` / `column` / `pattern_id` / `matched` / `snippet` / `whitelisted` / `whitelist_id` / `whitelist_reason`）。控制台打印摘要 + 前 N 条 unwhitelisted 样例（`--print-sample`，默认 20；中文片段在 GBK 控制台可能乱码，**以 JSON 报告为准**）。

## 退出码

| 码 | 含义 |
|---|---|
| 0 | `--expect report` 完成 / `clean` 且无未白名单命中 / `hits` 且 ≥1 未白名单命中 |
| 1 | 期望未满足（clean 仍有余留；或 hits 无命中——模式失效信号） |
| 2 | 配置/用法错误（根不存在、白名单缺 reason、JSON 损坏） |
| 3 | 护栏中止（deadline / max-hits / max-files / RSS / 可用内存）——判「当前不可判定」，不得报红绿 |

## 护栏与纪律（AGENTS.md §4.16 / §4.15）

- **内建 deadline**：默认 120s（`--deadline-sec`），超时中止退出码 3；
- **输出上限**：`--max-hits 5000`、`--max-files 20000`；单文件 `--max-file-mb 2.0`；
- **资源阈值**：启动前可用内存 ≥ `--min-avail-mb 2048`；扫描中自进程 RSS > `--max-rss-mb 1024` 中止（每 250 文件检查一次）；
- **无窗旗标**：本扫描器**不起任何子进程**；`run_red_green.py` 拉起子进程一律带 `CREATE_NO_WINDOW=0x08000000`（Python）/node 场景须 `windowsHide`；
- **只读**：不写被测树、不删改任何文件；证据只落本目录 `evidence/`；
- **单次 ≤5min**：单次扫描实测秒级；运行器单步超时 240s。

## 红先证两跑（本次 D2 产出证据）

`run_red_green.py --phase red` 五步：

| 步骤 | 期望 | 断言语义 |
|---|---|---|
| RED-REAL | cherry 原样 `--expect hits` → exit 0 | 能红：unwhitelisted ≥ 1 且 4 模式均有命中（+ files_scanned ≥ 100 器械自检） |
| RED-CF(clean 期望违例) | mixed_case `--expect clean` → exit 1 | 反事实：clean 期望被**按预期违反**（若 exit 0 则判据恒真 → FAIL） |
| RED-CF(hits 期望违例) | clean_case `--expect hits` → exit 1 | 反事实：hits 期望被**按预期违反** |
| GREEN-STRUCT | mixed_case 结构精确断言 | total=3 / whitelisted=1 / unwhitelisted=2，逐条 file:line:pattern 精确匹配 |
| GREEN-CLEAN | clean_case `--expect clean` → exit 0 | 白名单过滤后 clean 成立 |

证据：`evidence/summary_red.json` / `summary_red.md`（含各步原始报告与文件哈希）。改后复核：`--phase green`（GREEN-REAL 必须 clean 通过）。

## 使用边界

- 本工具是**静态字符串扫描**，不替代运行期观察（B4 网络观测 / B5 DOM 文本核对为通道 B 补充）；
- 扫描面为文本文件；图标/位图等品牌资源残留由 B3 哈希/视觉对照覆盖；
- 行号基于 UTF-8（`errors=ignore`）解码后文本；非 UTF-8 文件个别字节可能影响列号，文件级命中不受影响。
