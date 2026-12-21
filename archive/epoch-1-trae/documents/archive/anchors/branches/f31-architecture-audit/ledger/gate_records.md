# f31 · 执行期闸门记录（G-f31-1 / G-f31-4）

> **锚位**：f31 执行期破坏性动作与受保护资产授权的**闸门留痕**（M1 修正）。
> **纪律**：人类原话 + 范围 + 改前快照/哈希 + 回退；不重写原话。

---

## 一、G-f31-1 · T6-A 切除（cherry-studio/ 非 `.git` 内容）

| 项 | 内容 |
|---|---|
| **闸门类别** | G-f31-1（破坏性清理：DeleteFile 批量） |
| **人类裁定（原话要点）** | 「T6 = ①A 删非 .git 内容（可逆）」（2026-10-18 经主线程转达；`exec_t6_cherry_route.md §六`、`tasks.md` v16） |
| **范围** | `D:\eureka_agent\cherry-studio\` 下**除 `.git/` 外全部内容**：52 个顶层项（`node_modules` 先行 93.9s；其余 50 项 50/50）；**保留 `.git/`（v1.9 git 宿主）** |
| **改前快照/哈希** | `test_reports/f31/t6/pre_delete_records.txt`（52 顶层项 size/文件数；`.git` 403,504,783 B；`git status`：cs=0 / v1.9=556；HEAD/pointer） |
| **执行证据** | `test_reports/f31/t6/t6a_delete.py`（幂等；缺 `.git` 即 REFUSE）+ `post_delete_records.txt`（残余仅 `.git`；v1.9 status 556 行不变；HEAD `da22fb79`） |
| **回收** | ≈2.2GB+（node_modules ≥1.62GB + 其余 ~0.60GB） |
| **回退** | `git -C cherry-studio checkout -- .`（删前全 tracked，可完整还原）；node_modules 可 `pnpm install` 重建；git objects 未动 |
| **状态** | **已执行并闭合**（G-f31-1 记录补齐） |

---

## 二、G-f31-4 · F4 核运行时 reload（opencode 源码）

| 项 | 内容 |
|---|---|
| **闸门类别** | G-f31-4（受保护资产：`opencode/**` 基线零改动，例外需人类显式授权） |
| **人类授权（原话要点）** | 「人类 2026-10-19 授权 F4（改 `opencode` 核支持运行时配置 reload）」（`note.md §⑨`；协同锚点 `.trae/documents/20261019_模块0_共享核运行时reload协同.md`） |
| **范围** | **8 个文件**（7 个改动行，其中 test fake/fixture 各 1）：`src/config/config.ts`、`src/provider/provider.ts`、`src/agent/agent.ts`、`src/server/routes/instance/httpapi/groups/config.ts`、`.../handlers/config.ts`、`test/server/httpapi-config.test.ts`、`test/fake/provider.ts`、`test/fixture/config.ts` |
| **改前快照/哈希** | 无独立改前快照（F4 源码批当时未落 snapshot）。**`opencode` 工作树存在他线改动**（GN-004 观测 28 M；本次复核 33 项，含他线）——**不得整树回退**；F4 **8 文件哈希逐项在案**（下）；回退**仅按 8 文件精确恢复**。当前 SHA256（前 16）：config `108a93ab6c479582` / provider `52337e0ec49a2065` / agent `4103b493eeeaa733` / groups/config `3887eb370b5286e4` / handlers/config `46b3bfbdeb092080` / test `a953f8611651fe75` / fake `b42af289f47d28e6` / fixture `04a09f674e05b777`；大小 28132/79003/17387/3086/1775/6744/3286/874 B |
| **验证** | `note.md §9.4`：`bun typecheck` OK；`httpapi-config.test.ts` 3 pass；相邻 144 pass / 1 skip；reload 红先证嵌入用例 |
| **部署边界** | **已验证部署（verification, no restart）**：`POST /config/reload` 200 / 43040B / 59ms；核 PID 3924 不变；exe 2026-10-21 01:53:24（`reload_verify.json`）；正式替换随 W1-β/T2 可选 |
| **回退** | `git -C opencode checkout -- <8 files>`（工作树改动可逆；不改核数据） |
| **状态** | **已授权 + 已实现 + 已验证部署（no restart）**（G-f31-4 记录补齐） |

---

## 三、器械自检

- 本文件写入前读取：`exec_t6_cherry_route.md §六`、`note.md §⑨`、`tasks.md` v16、8 个核文件（存在性/字节/哈希）。
- 计数：T6-A 52 顶层项 / `.git` 403.5MB；F4 **8 文件**（7 改动行）。
- 反证：把范围写成「全部 cherry-studio/**（含 `.git`）」→ 与人类原话不符；把 F4 范围写成 7 文件 → 与实测 8 文件不符（已在表中更正）。


---

## 三、G-f31-4 补充 · D3-A 会话级自愈写面（EurekaAgentService）

| 项 | 内容 |
|---|---|
| **闸门类别** | G-f31-4（受保护资产：cherry 产品写面；人类 D3 指令 + 变更档；**授权边界待人类最终确认**） |
| **人类指令（要点）** | D3 原话：「MDLT 过程中新开实例经常没有正确把真实 api 灌进去……是不是 MDLT 一直没有注意注入或者继承？也是应该把这部分缺口补上」；后续裁定 S2 + 授权凭据 seed；本轮执行批追加「空绑定重试」最小修复 |
| **写面** | cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts（新增 ensureSessionModel + runInvocation 调用点）；测试 __tests__/EurekaAgentService.d3aModelSelfHeal.test.ts |
| **哈希/大小** | EurekaAgentService.ts F0FF5C7893B9FE22…（334,843 B）；测试 5EF0C2C94B9B765E…（4,798 B） |
| **变更档** | .trae/documents/20261020_模块31_D3A自动绑定修复.md（问题/根因/方案/回退/结果） |
| **验证** | 单测 6/6；相邻 48/48；tsgo --noEmit -p tsconfig.node.json --composite false RC=0；live dev-12-d3a3 会话级 PASS |
| **回退** | 还原两处 + 删测试；无数据迁移 |
| **状态** | **已实现/已验证；人类终裁追认（授权边界确认）**（D3 最小修复保留） |
