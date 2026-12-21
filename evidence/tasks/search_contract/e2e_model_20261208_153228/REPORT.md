# R4b（补）真实 provider 驱动的隔离核提示词活测 —— WPD/WFTS 假 ABSENT / 事故定位

- 角色：独立 E2E 验证叶（R4b 补）。**只写 `test_reports/` 证据，不改生产代码；不自闭合**。
- 时间：2026-12-08（本机；**共享面在飞**：共享核 23336 仍在线、另有支线在跑；本叶仅用隔离核 23366）。
- 证据根：`test_reports/search_contract/e2e_model_20261208_153228/`
- 隔离核：`modules/模块i_EurekaProkaryon/session/server.py`，`127.0.0.1:23366`；
  临时 truth DB `C:\Users\jopsa\AppData\Local\Temp\opencode\e2e_model_20261208_153228\truth.db`；
  临时 index `…\e2e_model_20261208_153228\index`。**未触碰共享核 23336 / 桥 8770**。
- provider：真实 deepseek，模型固定 **`deepseek-flash`**（provider=`deepseek`）。
  密钥**运行期**从 `%USERPROFILE%/.config/opencode/opencode.json` 读入子进程 env，
  **未打印、未落盘**（脚本仅在内存构造子进程 env）。
- 代码快照（MD5，本次实际加载）：
  - `builtin_tools.py` `990C73969E65240603A6266FA4206382`（14:56:07）
  - `search_manifest.py` `2506D57BCE388C294CC4DF787045F40B`（14:38:54）
  - `execution.py` `363412B6AAD87F4103BC05EEE1E66AF2`（14:01:36）
  - `router.py` `F52CE31A4B88F3257EB4E84FE5B1874E`（12:22:33）
  - `server.py` `FD57A517188C5156B26561D73111E061`（12-04 21:51）
  - （前三个 MD5 与前序 item 级 R4b 报告一致 → 验的是同一工作区快照）

## 判定汇总

| # | 提示词 | 判定 | 一句话 |
|---|---|---|---|
| 1 | `找下，115次会议的文件在哪里` | **PASS** | 真实 agent：glob(FOUND,预算截断)→grep(FOUND,截断)→list(完备)→read；最终回答指向目标；**无假 ABSENT** |
| 2 | `找到115次会议的marp` | **PASS** | 真实 agent 走 `bash`(PowerShell Get-ChildItem)→根目录过滤→read；定位目标；**无假 ABSENT** |

- 目标文件：`D:\eureka_agent\彗星计划第115次会议(marp验证).md`（存在，8373 字节，mtime 12:25:52，全程只读未改）。
- 判定值未压扁；两次均给出四值之一（PASS），无 BLOCKED/UNDECIDABLE，超时 0。

## 逐提示词原始证据

### 提示词 1：`找下，115次会议的文件在哪里` → PASS
- session `ses_6s6eru5o4jbgxe6hit3vhede`；总时长 **26.69s**；RSS 峰值 **139.8MB**；工具 4 次，tool.call/result 各 4。
- 工具调用（call→result 时延来自 truth DB `appended_at_ms`）：
  | # | 工具 | 参数 | state | ok | dur_ms | count |
  |---|---|---|---|---|---|---|
  | 0 | glob | `**/*115*` | FOUND | true | 17973 | 22 |
  | 1 | grep | `115次` | FOUND | true | 17973 | 16 |
  | 2 | list | `.`（page_size=100） | FOUND | true | 6 | 75 |
  | 3 | read | `彗星计划第115次会议(marp验证).md`（limit 15） | — | true | 5 | — |
- **假 ABSENT：无**（`fake_absent=[]`）。精确定位链（来自 truth DB tool.result 原文）：
  - `glob("**/*115*")`：`state=FOUND`、`truncated=true`、`count=22`、`scanned=20000`；**目标不在 22 条 paths 中**（这 22 条是 `.trae/.anchors/…` 等含 `115` 的其它文件）→ 属 **INCOMPLETE（预算截断），非 ABSENT**。
  - `grep("115次")`：`state=FOUND`、`truncated=true`、`count=16`；16 条 `matches.path` 全在 `.trae/documents/…`（内容里提到该文件名），**目标文件本身未被 grep 命中**；同样 `FOUND(截断)` 非 ABSENT。
  - `list(".")`：`state=FOUND`、`truncated=false`、`entries=75`、`path_complete=true`；**root entries 内含目标** `{name:"彗星计划第115次会议(marp验证).md", type:"file", bytes:8373}` → 完备枚举命中。
  - `read("彗星计划第115次会议(marp验证).md")`：`ok=true`、`path=目标`、`truncated=true`（limit 15）→ 读取确认。
  - 即：**glob/grep 都是 partial/truncated 的 FOUND（未把目标误判为不存在）；真正定位靠 `list` 完备枚举 + `read`**。模型明确识别「预算截断 ≠ 不存在」，未产生假 ABSENT。
- 最终回答（原文摘）：`彗星计划第115次会议(marp验证).md`，位于工程根，8373 字节 / 233 行，frontmatter `marp: true`；并指出「glob 结果虽 ok=true 但截断，list 才是完备枚举」。
- `found_in_tools=true / found_in_answer=true / found_state_found=true`。

### 提示词 2：`找到115次会议的marp` → PASS
- session `ses_xwwahuwkrdmkqbg2ctzgfttf`；总时长 **68.52s**；RSS 峰值 **339.1MB**；工具 4 次，tool.call/result 各 4。
- 工具调用：
  | # | 工具 | 摘要 | ok | dur_ms |
  |---|---|---|---|---|
  | 0 | bash | `Get-ChildItem -Recurse -Filter '*115*'`（排除 node_modules/.git） | true | 60806 |
  | 1 | bash | `Get-ChildItem -Recurse -Include '*.marp.md','*marp*'` | **false** | 60807 |
  | 2 | bash | 根目录 `-Filter '*彗星计划*'`（非递归） | true | 366 |
  | 3 | read | `彗星计划第115次会议(marp验证).md`（limit 40） | true | 4 |
- **假 ABSENT：无**（本提示模型未调用 glob/grep；bash 无 state 语义，不计假 ABSENT）。目标经「根目录非递归过滤」+ `read` 定位。
- 最终回答（原文摘）：文件位于工程根 `彗星计划第115次会议(marp验证).md`，8373 字节，mtime 2026/12/8 12:25:52，`marp: true`；并提示配套 `background.jpeg` 缺失。
- `found_in_tools=true / found_in_answer=true / found_state_found=false`（无 glob）。

## 关键观察 / 残差（交主线程裁决，不在此自闭合）

1. **提示词 1 的 glob 是「FOUND 但目标不在 partial 集合」**：`**/*115*` 因 `.trae/.anchors` 等有 22 个含 115 的文件先命中即 FOUND，`truncated=true` 且根层未扫到，目标未出现在返回 paths。本例靠 `list(.)` 完备枚举救回。
   - 残差：若某仓**没有其它 115 干扰文件**，同一 `glob` 在预算内未扫到根目标时，返回是 `FOUND(空/截断)` 还是可能被误读为「无」——需 WPD/WFTS 契约侧确认「truncated/path_complete=false 永不判 ABSENT」在无干扰文件时仍成立。本次真实行为**未**出现假 ABSENT（模型未据此判不存在）。
2. **提示词 2 走 `bash` 而非 glob/grep**：真实模型自主选择 PowerShell 递归，`-Recurse` 在真实仓单次 ~60.8s（两次共 ~121s，其中一次 `ok=false`，疑似工具内部超时/报错，但随后改用根目录非递归过滤成功）。非正确性缺陷，但**性能残差**：递归 bash 接近 5min 墙，建议记录。
3. **隔离核默认 adaptive 扩缩容会打断在飞回合（预检发现）**：预检（`_smoke/`）用默认配置（adaptive min1/max8 + autoscale on）起核，prompt 后约 1s 出现 `session.terminal cause=user_interrupt / forced=true / executor_shard_id=shard-4`（无任何模型调用）。判为缩容 drain 打断在飞会话。为隔离 search 行为，正式运行固定 **单分片 + 关自动扩缩容**（`AEP_MODE=fixed / MIN=MAX=1 / EUREKA_AUTOSCALE=0`）。**这是 harness 隔离参数，不改变被验 search 行为**；但「默认配置下活跃回合被缩容打断」值得主线程单独立项确认是否产品缺陷（不属本次 search-contract 判定）。
4. 性能/时延受共享机并发负载影响（共享核 23336 + 其它支线在飞）；绝对值仅供参考，判定只取「无假 ABSENT + 定位成功」。

## 隔离与清理记录

- 启动：`python modules/模块i_EurekaProkaryon/session/server.py --host 127.0.0.1 --port 23366 --db <temp>\truth.db`，
  cwd=`D:\eureka_agent`，无窗子进程（`CREATE_NO_WINDOW`），env 注入 `EUREKA_PROVIDER_CONTRACT` / `EUREKA_MODEL_REF=deepseek/deepseek-flash` / `DEEPSEEK_API_KEY`(只读注入)/`EUREKA_INDEX_DIR`/`EUREKA_TRUTH_DB`。
- 清理：脚本 `finally` 用 psutil **只按自身启动的 PID 树**（先子后根 terminate→kill）精确回收。
- 复核（运行后）：`23366 connect_ex=10061`（已释放）；`23336 connect_ex=0`（共享核仍在线，**未触碰**）；无本脚本残留 `server.py --port 23366` 进程。
- 写面：仅 `test_reports/search_contract/e2e_model_20261208_153228/**` 与系统临时目录；**未改生产代码 / 未写仓库内索引 / 未动 public/ 与 .anchors/**。
- 目标文件全程只读（`read`），mtime 仍为 12:25:52。

## 证据文件清单

- `result.json` —— 逐提示词 verdict / tool_trace / 时延 / RSS / 最终回答 / fake_absent 判据。
- `events.json` —— 两条 session 的 truth DB 原始事件（按 session 隔离；各 4 tool.call + 4 tool.result）。
- `trace_summary.txt` —— 工具链与最终回答的可读摘录。
- `server.stdout.log` / `server.stderr.log` —— 隔离核日志（stderr 空）。
- `run_e2e_model.py` —— 可复现驱动脚本（不含任何密钥）。
- `_smoke2/` —— 预检（固定单分片）plumbing 通过样本；`_smoke/` —— 预检（默认 adaptive）暴露 autoscale 打断问题的样本（均**非**正式判定依据，见残差 3）。
- 临时 truth DB（证据源）：`C:\Users\jopsa\AppData\Local\Temp\opencode\e2e_model_20261208_153228\truth.db`（+ `-wal`）；已解析落 `events.json`。

## 结论

- 提示词 1：**PASS**；提示词 2：**PASS**。均为「无假 ABSENT + 目标被定位（工具/回答）」。
- 本报告不自闭合；最终接受由主线程 / 人类裁决。残差 1–3 供 WPD/WFTS 契约与主线程裁定。
