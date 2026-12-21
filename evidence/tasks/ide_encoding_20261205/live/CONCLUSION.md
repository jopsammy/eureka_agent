# IDE 文件编码鲁棒性 —— CDP 通道 B 机活测结论

- 执行叶：CDP 活测叶（channel B / MDLT）；日期 2026-12-05
- 被验证：主进程 IDE 读取链路 GB18030/GBK/BOM/UTF-16 探测解码；保存保留原编码；lossy 源保存拒绝；rg 命中行 bytes 解码
- 正式入口：`test_reports/_harness/test_entry_adapter.py`（case-id=`ide-encoding-live`，`--case-timeout-s 300 --approved-overrun`）
- 适配器终态：`adapter_status=PASS` / `case_verdict=PASS` / `verdict_conflict=False`（`live/adapter/summary.json`、`live/adapter/ide-encoding-live/result.json`）
- 四值：`PASS` / `FAIL` / `BLOCKED` / `UNDECIDABLE`（冻结，不压扁）；本结论**不宣称全局闭合**

## P0 preflight（全过）

| 项 | 值 |
|---|---|
| CDP target | `Eureka Agent` @ `http://127.0.0.1:5173/#/agents`（type=page） |
| renderer API | `window.api.idePanel.readFile` = function |
| gate | `{locked:false}`（保存前置放行） |
| 资源门 | avail=7633.2MB（≥6144）、self RSS=26.59MB（<1024） |
| 实例 | dev-default（`--replace` 重建后：vite/cdp/api/bridge/core 全 true，owner_check=ok；共享核 23336 reused、共享桥 8770 attach，未重启） |

## 逐项四值表

| # | 项 | 值 | 关键实测 |
|---|---|---|---|
| 1 | 真实 `.bat` 读取 | **PASS** | content 含「座签活测一键启动」、无 U+FFFD、hash=`b56397391adf3a1f070afa562539e33e`、stat.size=7430、content_len=6687 |
| 2 | 纯中文短 GBK | **PASS** | content 精确 == `第一行座签\n第二行活测\n`（bytes 22，GB18030）、无 U+FFFD |
| 3 | >64KB ASCII 前缀 + GBK 尾巴 | **PASS** | size=200018、含「座签活测一键启动」、无 U+FFFD（前缀 200000×`A`） |
| 4 | 搜索命中行显示 | **PASS** | 窄化 `search(root,'title',{maxHits:50,glob:'*.bat'})` 命中该 `.bat` line=3，text=`title Eureka Agent - 座签活测一键启动`，无 U+FFFD |
| 5a | 保存保留原编码 | **PASS** | saveFile 带 baseHash → 磁盘字节 == 新文本 GB18030（after_md5 == expected=106d12d1402c29b378db0c6cd9dcd1bc，≠UTF-8 字节） |
| 5b | lossy 源保存拒绝 | **PASS** | 读 GBK 正文+`0xFF` → saveFile reject（`[IDE_PANEL_IO_ERROR]` 无法可靠解码/拒绝保存）；磁盘字节前后 md5 均=7948e6326806db4dfc3c29af15d5fe83（零写盘） |
| 6 | UI 渲染 | **UNDECIDABLE** | IDE 面板未打开（`.monaco-editor` 不存在，hasMonaco=false）；真实 IPC 已 PASS。按委派不伪造 PASS |

## 器械自检

- CDP `Runtime.evaluate` 实际执行 13 次（transcript 见 `ide-encoding-live/live_detail.json.transcript`）
- 读回非空：`.bat` hash 非空、content_len=6687；搜索响应真实返回
- timeOrigin=1796410496505.8（reload 基线锚点）
- 磁盘字节由 Python 直读校验（非仅 IPC 自述）

## 残余 / 未判定

1. **UI 渲染 = UNDECIDABLE**：面板未开，未做 DOM 点击 → `.view-lines` 中文断言；需人类打开 IDE 面板后复看。
2. **搜索主路径截断**：按委派原始参数 `search(root,'title',{maxHits:50})` → n=50、truncated=true、`.bat` 未进前 50（被 `__screenshots__/*.png` 文件名命中占据排序）。此为搜索排序/上限属性，**非编码缺陷**；改用 `glob:'*.bat'` 即命中且中文正确。证据并存 `search_primary` / `search_narrow`。
3. **mdlt_gate=off**（兼容路径）：本活测无注册 recipe/manifest（不改 skill 资产，单写者纪律）；正式结构闸门走 `mdlt_runner.py --recipe` 需另行注册。
4. 控制台偶见 `?` 乱码仅为 PowerShell 终端显示编码，JSON 证据文件为 UTF-8 正确内容。

## 证据清单（`test_reports/ide_encoding_20261205/live/`）

| 文件 | 内容 |
|---|---|
| `adapter/` | 唯一入口正式取证（summary/result/time_wall/resources/phases/progress/stdout） |
| `ide-encoding-live/live_detail.json` | CDP target 快照、13 次 evaluate 输入/输出转录、磁盘字节前后哈希、search 原始响应、夹具字节头、selfcheck |
| `live_cdp_test.py` | 活测探针脚本（经适配器包裹执行） |
| `CONCLUSION.md` | 本结论 |

> 清理：自建夹具 `live-fixtures/`（含被保存测试改写的 save_gbk.txt）与 `_dryrun/` 调试产物、`%TEMP%` 冒烟脚本已按精确路径删除；浏览器连接已 close；dev 实例**保留运行**供人类查看。
