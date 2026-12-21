# F21 R11 G-C1 红先证与回归证据索引

> 变更档：`.trae/documents/20261010_模块8_R11搜索限线程与防抖加固.md`（模块8-20261010-01）
> 调研依据：`../r11_perf_report.md` 案1。本批零 dev 启动、零真实 rg 性能实测（性能活测归收口批）；
> 真实 rg 仅经由**既有** live 测试（ripgrepSearch.filename.test.ts 真实工作仓断言）被动触发。

## 红先证两跑（RED=改前 / GREEN=改后）

| 文件 | 内容 |
|------|------|
| `red_cherry.txt` | cherry `ripgrepSearch.r11gc1.test.ts` 改前跑：**4 failed / 2 passed**——argv 无 `--threads=2`（filename+content）、单字符内容 rg 照起、glob 缺 `!**/__pycache__/**`、treeList 含 `__pycache__`；器械自检 + 双通路回归 2 例绿（观测动作发生性成立） |
| `green_cherry.txt` / `green_cherry_final.txt` | 同文件改后跑：**6/6 passed**（final = 移除未用 import 后终版） |
| `red_module8.txt` | 模块8 `r11gc1SearchPerf.test.tsx` 改前跑：**3 failed / 3 passed**——组件 memo 7 vs 2（父重渲 ×5 全量传导）、项级 memo 700 vs 200（50 项 text 读取）、自适应防抖 2 vs 1（350ms 处已触发第二笔）；乱序不回退 / 干净不升档 / ref 收口 3 钉绿（既有语义保底） |
| `green_module8.txt` | 同文件改后跑：**6/6 passed** |

## bisect 链（--threads 引入的真实仓回归定因与补口）

| 文件 | 内容 |
|------|------|
| `regression_cherry_idepanel.txt` | 全目录首跑：1 failed（filename.test 真实工作仓断言——root README.md 缺席）|
| `ab_prerevert_realrepo.txt` | 临时回退三改动后：**绿**（证失败由本批引入） |
| `ab_bisect1_threads.txt` | 仅 `--threads=2`（无 sort）：**红**——定因 = 并行 walk 完成序非确定，根 README.md 跌出前 200 filename 命中窗/5s 窗 |
| `ab_bisect2_sort_fix.txt` | 全量实现 + `--sort=path`：**绿**（确定性枚举序闭合 R6 契约） |
| `ripgrepSearch.ts.r11_post` / `treeList.ts.r11_post` | 实现后快照（回滚参照；A/B 期间工作副本依据） |

## 回归与 typecheck

| 文件 | 内容 |
|------|------|
| `regression_cherry_idepanel_v2.txt` | cherry main idepanel 全目录：**29 文件 / 313 测试全绿**（含 4 ripgrepSearch 套件、treeList/watcher/sessionBaseline/ipc 消费面；cancelBudget 适配后含在內） |
| `regression_module8_search.txt` | 模块8 搜索相关 6 文件：**42/42 绿** |
| `regression_module8_full.txt` | 模块8 全量：**39 文件 / 297 测试全绿** |
| `typecheck_cherry_node.txt` | cherry `typecheck:node`（tsgo）：EXIT 0 |
| `typecheck_module8.txt` | 模块8 `tsc --noEmit`：EXIT 0 |

既有红登记：无（零新增）。
