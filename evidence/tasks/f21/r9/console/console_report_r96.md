# F21 R9-6「弹窗全歼」合并攻坚 · 交付报告（console 面）

> 产出目录：`test_reports/f21/r9/console/`；变更档：`.trae/documents/20261007_模块0_弹窗全歼_窗口守卫与守护误判修复.md`
> 人类死命令：py 黑窗 / node 黑窗 / powershell 蓝窗 / 浏览器弹窗——一起根修。

## 0. 结论摘要

| 通道 | 结果 |
|---|---|
| T1 浏览器守卫 | **绿**：谱驱动守卫（红 6F/3P → 绿 9P）+ dev-500 CDP reload 绿测（G1/G2/G3 全绿，历史增量全 0，器械自检有信号） |
| T2 py 黑窗 | **绿**：R9-3 代码在位复核 + 本批 30 用例回归全绿（1 例环境性重跑通过） |
| T3/T4 旗标 | **落地 64 文件**（f21 全域 + modules/tests/.trae 白名单；f17 仅清单）；验证器 63 OK + 1 既有合法旗标说明 |
| T5 看护闸 | **RED-OK**：演示红（匹配窗被隐藏 + 对照窗保持可见）+ 7 事件归属表 |
| T6 活测 | **零窗**：dev-500 生拍 delta=0（dev-400 生拍 2 窗实锤归因 f17 taskkill）；干净关闭 CLEAN；**真实回合被外部杀核中断（部分达成）** |

## 1. T1 浏览器根修（WindowService will-navigate）

**修法**：新增纯 Node 模块 `cherry-studio-v1.9/src/main/services/devOriginGuard.ts`，`WindowService.ts` will-navigate 挂点由 `url.includes('localhost:517'/'127.0.0.1:517')` 切换为 `decideWillNavigate(url)`。

判定源（禁硬编码，三源）：
1. 谱 `port_spectrum.json services.vite.base`（5173，读自谱）；
2. `resolvePort('vite')`（env `EUREKA_VITE_PORT` 优先 / offset 驱动——多开 100/200/400…、自迭代 20000 系）；
3. `test_reports/runtime_ports*.json` 全量枚举 `ports.vite`（族内已登记实例口）。

判定面：`'allow'`（自家 dev 页：不 preventDefault 不 openExternal）| `'external'`（原外部逻辑，`isSafeExternalUrl` 门控 openExternal）。严格 URL 解析（协议 http、host 回环族、端口 ∈ 集合）——**修掉 includes 假阳性**（`127.0.0.1:51730` / evil query 形态）。

**红先证两跑**：
- RED `red_r96.txt`：**6 failed / 3 passed**（5273/5373/25173 失配 + env/offset/自迭代驱动缺失 + 假阳性 `51730`/evil query + IPv6）；
- GREEN `green_r96.txt`：**9 passed**（含红侧同真值表全绿）。

**真实文件系统探针**（生产默认注入面）：`green_r96_realfs.json`——族口集合 = `[5173, 5183, 5273, 5193, 5373, 5203, 5213, 5573, 25173, 25273]`（dev-10/20/30/100/200/400 + self-iteration-20000/20100 + f17），5173/5273/5373/5573/25173 全部 allow；外部 https/假前缀/非族口全部 external。

**typecheck**：`typecheck_node_r96.txt` = exit 0。

**reload 绿测（T6b，dev-500）**：`t6b_reload_green.json`
- G1 页面真实重载 ✓：`timeOrigin` 1791365997782.5 → 1791366083600；注入 marker 消失；
- G2 无系统浏览器弹窗 ✓：五个实例口 URL 的 Chrome Profile2 visits 增量**全部 = 0**；
- G2 器械自检 ✓（读取通道有信号）：历史计数 dev-100(5273)=**257**、dev-200(5373)=41、self-iter(25173)=53——即 T1 定谳的历史弹窗证据在判据统计中可见（"若今天还会弹，一定能亮"）；
- G3 无新 chrome 窗口 ✓。
- 红侧不真弹：历史证据（browser_trap.log：5273/#/agents 等成批）+ 单测 red_r96。

**T1③ 全仓 Page.reload/导航清单**（只登记）：`audit_spawn_r96.json` 同源采集（reload 调用点见下方"reload 审计"）——92 处（test_reports 全域，含 f17_r4/r5、f19/f20/f21 live 族）；"成批"机制 = 多族探针在同一时间窗对各实例发 Page.reload，旧守卫下每发必弹（打开一个实例页又 reload 再弹）。

## 2. T2 py 黑窗（R9-3 复核 + 回归）

代码在位核对（`bridge_guardian.py` / `u0_http_bridge.py` / `start_dev.py`）：
- 误判硬化：`SHARED_MISS_THRESHOLD=3`（5s×3≥15s）+ `SHARED_HEALTH_TIMEOUT_S=5.0`（实测 645~2406ms×2.08）+ `SHARED_PORT_PROBE_TIMEOUT_S=2.0`；判死后锁内复探：健康→收养+`_adopt_correct_sidecar` 回正 / 空闲→spawn / 被占非健康→`skipped_occupied` 不扫描；
- 严格正口：`_bind_server_with_scan(strict)` 期望口忙→OSError fail-fast；start_dev shared 注入 `EUREKA_BRIDGE_BIND_MODE=strict`；自迭代保留 scan+offset；
- 错口自杀哨：`strict_port_mismatch` / `enforce_strict_bound_port`（CRITICAL + 2s 宽限 + exit(2)）；
- spawn 旗标：`make_spawn_fn` / dev Popen `CREATE_NO_WINDOW`。

**本批回归**（`green_r96_t2_regress.txt`）：30 用例集——**29 passed / 1 环境性失败**（`_find_free_adjacent_pair` 首跑撞端口密度：30 次找不到"占用口+相邻空闲口"对；连续重跑 2 次均 PASS ⇒ 非回归）；补丁后 `tests/test_bridge_supervisor.py` 锁互斥用例通过。

## 3. T3/T4 spawn 旗标审计与落地

- 全仓清单：`audit_spawn_r96.json` / `audit_spawn_r96.md`（2482 调用点；no_flag 2270——含 cherry bundle/历史脚本误报；f17 族 105 点**仅清单**）。
- **落地补丁 64 文件**（`apply_nofw_r96.py` AST/tokenize 精确插入；备份 `presnap_r96/`；失败即还原）：
  - f21 全域（r8/r9 runner 族、live 工具库 b2/d1live/r4seed/rverifyB、unified、badge、redcopy、console）；
  - modules 工具（模块9 launcher/scripts/diag/runB6Probe/runElectronProbes、模块10 launcher、模块8 run_tests、模块0 测试）；
  - tests（integration conftest/冷启动/故障注入、s3a 汇总、bridge_supervisor）；
  - .trae 工具（skills 4 脚本、AC pipeline 2 文件）；根级 `run_pnpm.py`。
  - 插入式 = `creationflags=(0x08000000 if os.name == "nt" else 0)`（无 os import 文件用 `__import__("os")` 变体）。
- 对账验证器 `verify_nofw_r96.txt`：**63 OK / 1 计数说明**（`green_dev_cachedir.py` 原文件已有一处 `creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)` 合法旗标——非错位）。
- **f17 族清单 + 实证**（仅登记不代改）：`d_d_seq.py:247/250/351`、`d_d_run_arm.py:289` 的 `taskkill` **无旗标**——本批生拍两次捕获其弹窗（见 T6），建议旗标 `creationflags=(0x08000000 if os.name == "nt" else 0)`。
- cherry 测试面：`LoggerRotation.test.ts` spawn powershell 补 `windowsHide: true`。
- **PS 蓝窗教训**：`browser_trap.py`（主线程每秒 spawn PS→风暴）作反例登记于变更档；本批所有新脚本一律带旗标（零例外）。

## 4. T5 看护闸验证

- 看护（`console_watch.py`，纯 ctypes 隐藏+记账，STOP 可控）：窗口期内 8 条隐藏事件全归属（`t5_attribution.md/json`）：f17 链 ×6（含 17:43:10 npm — D_STATUS ZB13 17:43:09 启动吻合；17:53:24 python 存活中）+ 本批演示自证 ×2。
- **演示红（`t5_counterfactual.json`，v2）**：造匹配窗（'npm run dev f21r9t5 …'）→ HIDE 日志 17:36:40.682 记录 + 复查不可见；对照窗（不匹配标题）6s 后仍可见 ⇒ 判定"捕获发生"且**观测有区分力**（非恒真）。verdict = RED-OK。
- 覆盖评估：f17 py/node/npm 窗全捕获 ⇒ 覆盖足够；powershell 裸标题窗（如"Windows PowerShell"）**不扩模式**（防误伤人类终端）——PS 弹窗由 T4 旗标根修解决，看护仅兜底已覆盖模式。

## 5. T6 全面活测

- **T6a 零窗（生拍）**：
  - dev-400 生拍（`t6a_spawn_400.json`）：启动链 12.9s/34.6s 就绪期零窗；+46.9s 出现 2 个 `taskkill.exe` 可见窗——**实锤归因 f17**（时间与 D_STATUS ZB12 收尾 17:38:58 完全吻合 + `d_d_seq.py:247/250/351` 代码无旗标）；本链自身零窗。
  - dev-500 生拍（`t6a_spawn_500.json`，f17 idle 窗口）：**delta = 0**，全启动窗 + 15s 尾观察零可见 console 窗；桥 attach（无新桥：8770 owner 恒 4232，sidecar 拍证）。
- **T6b reload 绿测**：见 §1（GREEN）。
- **T6c 真实回合（部分达成，外部中断）**（`t6c_turn.json` + dev-500 日志）：
  - 达成：onboarding 置标（其 `location.reload` 在新守卫下真实生效——二次隐性验证）+ **UI 全链路**（新建 Agent→选 "Eureka Agent"→提交→会话输入框出现→原生 setter+Enter 注入 prompt 成功发送）+ 渲染层会话创建（`session_1791366527316_73sbxrtxs`，EurekaAgentService "brand-new session" 日志）。
  - 中断：回合处理期间共享核 4096 **被 f17 ZB14 轮 reset 杀停**（核日志 09:52:00Z 断 + f17 D_STATUS 17:51:04 "run ZB14 reset 清场 + launch"）；核侧 needle 检索不可用。**非本批动作/缺陷**；核恢复后可用 `t6c4_turn_ui.py` 复跑核侧检索。
- **T6d 干净关闭**（`t6d_shutdown.json`）：taskkill /T 两 launcher 树（带旗标）；六 per-instance 口全释放；桥 8770 owner 恒 4232；verdict = CLEAN。
- T6c（baseline 受控重启）：**免**（R9-3 已做过一轮；本批 a/b 覆盖，且 f17 占用共享核/桥期风险高）。

## 6. 残余风险

1. **真实回合未闭环**（外部杀核中断）——需在核恢复（f17 ZB 轮或人类 GUI 拉起）后复跑 `t6c4_turn_ui.py` 终检 needle。
2. f17 族脚本（taskkill/npm/python spawn 无旗标）——清单已出，**待协调代改**；其弹窗现由看护闸兜住。
3. cherry 上游 powershell 点（`CodeToolsService.ts:544/550`、`OvmsManager.ts` 多处 `execAsync('powershell …')`）**仅登记**（超出 T4 括号范围；cherry 定向改造纪律）——建议后续批一并评估 `windowsHide`。
4. 历史一次性探针（f13/f16/f18/f19/f20/e51b 等）无旗标点未代改（不再运行；复用前先补）。
5. 核 4096 下线为环境性（f17 轮次管理），非本批动作。

## 7. 证据文件索引（test_reports/f21/r9/console/）

| 文件 | 内容 |
|---|---|
| red_r96.txt / green_r96.txt | T1 真值表红绿两跑（6F/3P → 9P） |
| green_r96_realfs.json | T1 生产真实 FS 探针（族口全集） |
| typecheck_node_r96.txt | cherry typecheck:node exit 0 |
| t6b_reload_green.json | reload 绿测（G1/G2/G3 + 器械自检） |
| green_r96_t2_regress.txt | T2 回归 29/30（+1 环境性重跑过） |
| audit_spawn_r96.json/md、audit_detail_r96.txt | T3/T4 全仓审计清单 |
| apply_nofw_r96.py、verify_nofw_r96.txt、presnap_r96/ | 补丁器 + 对账 + 备份 |
| t5_counterfactual.json、t5_attribution.md/json | T5 演示红 + 归属表 |
| t6a_spawn_400.json / t6a_spawn_500.json | 生拍零窗（400 归因 f17 / 500 delta=0） |
| t6c_turn.json | 回合部分达成记录 |
| t6d_shutdown.json | 干净关闭 CLEAN |
| console_watch.log | 看护闸权威事件源 |


---

> **GN-004 OBS-10 引名更正（2026-10-07）**：本文 §7 所引 `t6a_spawn_400.json` 实名 = 同目录 `t6a_spawn.json`（内容吻合）；§0 与 §4/归属表的事件计数口径别以 §4/归属表（8）为准。
