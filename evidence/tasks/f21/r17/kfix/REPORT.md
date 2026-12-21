# F21 R17 lane K-fix 报告：K 测试桩同步（2 红转绿）

> 执行 = 2026-10-12 01:48~01:57 · lane = K-fix（**只改测试桩，产品码零改动**）· 发端 = V3 收口（`test_reports/f21/r17/v3/REPORT.md` §三：2 条新增红 = K 分页改造引发两档 stop-cascade 测试替身未同步）。
> 纪律：§4.16（无窗 `creationflags=0x08000000`、单跑 deadline ≤290s、收尾清理）；popper-sword 红先证两跑（修前 RED → 修后 GREEN）；**未启动/未重启 dev、核、桥**。

## 〇、结论

| 项 | 结果 |
|---|---|
| RED（修前，正确 runner） | **2 failed / 17 passed**（`EurekaAgentService.e1e2.test.ts:302` + `EurekaAgentService.terminalFrame.test.ts:330`，签名与 V3 逐字一致） |
| GREEN（修后） | **19 passed / 0 failed**（2 文件全量；exit=0） |
| 全量回归（V3 同口径 `services/agents`） | **65 文件 / 619 passed / 0 failed**（exit=0；V3 的 617 + 本修 2 例） |
| K 既有套件回归 | kernelMirrorR17 15/15 · kernelMirror 8/8 · kernelMirrorRetry 4/4 · r15bc 15/15 = **42/42** |
| typecheck:node（tsgo） | **rc=0 零输出** |
| 产品码 | `EurekaAgentService.ts` SHA256 = `913E61D05ABC…1CBCC5` 修前修后**恒等**（零改动） |

## 一、修复内容（测试桩同步，2 处）

| 文件:行 | 修前 | 修后 |
|---|---|---|
| `EurekaAgentService.e1e2.test.ts:115→117` | `/127\.0\.0\.1:4096\/session\/?$/`（仅旧形态） | `/127\.0\.0\.1:4096\/(?:api\/)?session(?:\?|$)/` |
| `EurekaAgentService.terminalFrame.test.ts:129→131` | 同上 | 同上 |

- 根因：R17-K 将 `listKernelSessionsFromKernel` 改 v2 主路 `GET /api/session?limit=200[&cursor=]`（`EurekaAgentService.ts:5747-5751`）+ 旧路由 `GET /session?limit=3000` 降级（:5696）；两档 fetch 替身仅匹配旧形态 ⇒ v2 URL 未匹配抛错 ⇒ `kernelTreeDescendants` fail-closed `[]` ⇒ `report.children=[]` 两断言红。
- 修法 = **版本无关替身**：一条正则同时覆盖 旧 `/session`（含 `?limit=` 降级）与 v2 `/api/session?limit=[&cursor=]`（对实现侧 URL 选型免疫）；响应体 `{data:[...]}` 不变（v2 解析器视「无 cursor」为终页，旧形状兼容）。产品码零改动。
- 改后 SHA256：e1e2 `063D55F2…CDE33A5`（before `2B5314A1…B06DBC94`）；terminalFrame `A574EF2A…34C240`（before `E710C1B7…CA4AC2B0`）。

## 二、环境假红插曲（透明登记；**非产品/非本次桩问题**）

- 首次 RED 复现（01:49）意外出 13 红（两档）与全量 166 红（33 文件），远超 V3 的 2 红。逐级排查（工作区 mtime、git status、env、进程表均无变化）后定位 = **本 lane 初版 runner 用 `cwd=d:\...`（小写盘符）**，vitest root 变 `d:/eureka_agent/cherry-studio-v1.9`（与基线 `D:/…` 大小写异）⇒ 环境级联失败（停止确认链全灭、fs mock 路径敏感链炸、`renameSync is not a function` 未处理拒斥等）。
- 判别实验：同文件（B6-6）同刻双跑——我的 runner 8F ↔ R15R runner（V3 基线）8P（`out/probe_b6_6_*`）；修正 runner（`os.path.realpath(D:\…)` + 绝对 vitest.mjs 路径，与 V3 基线逐字一致）后 8P。
- 处置：初版 runner 的三份输出保留改名 `out/ARTIFACT_env_invalid_*.txt`（保真记录，不充当本批判据）；采用修正版 runner 重跑全部 RED/GREEN/回归。**附带发现**：K lane 记录的 kernelMirror 5F/3P / kernelMirrorRetry 3F/1P 前置环境退化在修正 runner 下亦全绿（42/42）——同源环境因素。
- 工艺候选（交 §11.3 通道，未直接入册）：**「vitest 运行器 cwd 盘符大小写（`D:` vs `d:`）可致 root 大小写漂移 → 环境级联假红」**——建议随本批 craft 候选处理（GN-004 → H4 → 手册族实例 §B）。

## 三、红先证两跑（判据非恒真）

| 跑 | 日志 | 数字 | 签名 |
|---|---|---|---|
| RED（修前） | `out/red_before_2files.txt` | 2F/17P（exit=1） | `e1e2:302:36 expected [] to deeply equal ['ses_ext_child','ses_ext_grandson']` · `terminalFrame:330:31 expected [] to deeply equal ['ses_ext_kb2b']` |
| GREEN（修后） | `out/green_2files.txt` | 19P/0F（exit=0） | 两档全量含 kernel 腿 c 组 / KB-2b 全断言链（children/source/sessionInterrupts/帧字段） |

## 四、回归明细

| 套件 | 日志 | 结果 |
|---|---|---|
| `services/agents` 全量（V3 同 filter） | `out/reg_full_agents_filter.txt` | 65 文件 / 619 例全绿（exit=0；10.53s） |
| kernelMirror 族（R17/既有/Retry）+ r15bc | `out/reg_kernelMirror_family.txt` | 42/42（exit=0） |
| typecheck:node | `out/typecheck_node.txt` | rc=0（零输出） |

## 五、证据索引与复跑入口

```
test_reports/f21/r17/kfix/
├─ REPORT.md（本文件）
├─ run_vitest_kfix.py（修正版运行器；cwd=realpath 大写盘符 + 绝对 vitest.mjs）
├─ out/
│   ├─ red_before_2files.txt / green_2files.txt          ← 两跑制主证据
│   ├─ reg_full_agents_filter.txt / reg_kernelMirror_family.txt / typecheck_node.txt
│   ├─ probe_b6_6_my_runner(→ARTIFACT_env_invalid_*) / probe_b6_6_r15r_runner.txt / probe_b6_6_fixed_runner.txt
│   └─ ARTIFACT_env_invalid_red_before_e1e2_terminalFrame.txt / ARTIFACT_env_invalid_red_full_agents_filter.txt
└─ snapshots_before|after/（e1e2 / terminalFrame 改前改后副本 + sha256.txt）
```

复跑（须与基线同口径）：
```powershell
python D:\eureka_agent\test_reports\f21\r17\kfix\run_vitest_kfix.py <log> EurekaAgentService.e1e2.test EurekaAgentService.terminalFrame.test
python D:\eureka_agent\test_reports\f21\r17\kfix\run_vitest_kfix.py <log> services/agents
python -X utf8 D:\eureka_agent\test_reports\f21\r15\r\run_r15r.py tc-node D:\eureka_agent\test_reports\f21\r17\kfix\out\typecheck_node.txt
```

## 六、未闭合项 / 残余

1. 无本 lane 未闭合项：2 红闭环（RED 2F → GREEN 0F），全量 619/619，typecheck 绿，产品码零改动。
2. 工艺候选 1 条（§二，runner 盘符大小写环境假红）→ 交 §11.3 craft 通道，**未**直接追加手册。
3. 通道 B（MDLT live）不适用：本 lane 为测试夹具同步（不改产品行为），无新行为需要 live 触发路径；K 的 live 判据（K2C→0 等）仍留 R17 收口批（K lane 已声明）。
