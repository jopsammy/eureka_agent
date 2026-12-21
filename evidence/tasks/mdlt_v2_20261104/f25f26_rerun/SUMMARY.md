# f25/f26 MDLT v2 生产复跑（dev-36）· 2026-11-04

> 叶任务：按 `test_reports/mdlt_v2_20261104/retro_audit.md` P0 清单重跑 f25 K6B / f25 H3 / f26 C3 / f26 C9 / f26 C2(chat 子句)。
> 口径：`AGENTS.md §4.13` MDLT v2（前置门 / 动作-读回 / 代码级止损 / 四值）+ 手册 §B-增补15。
> 环境：dev-36（`EUREKA_SPECTRUM_OFFSET=36`；vite 5209 / cdp 9369 / api 23369）；共享核 4096(pid 25096) + 共享桥 8770(pid 23416，新码) attach 只读；人类 Cherry 23333(pid 26436) 未触。**未重启共享核/桥。**

---

## 一、前置门（preflight）

`preflight.json` = **PASS**（17:10:08，35.1s）：

| 项 | 结果 |
|---|---|
| 端口三源 | runtime_ports=23369 / renderer=23369 / main getStatus=23369 / listen owner=33676，全等 |
| agent API | `/health`=200、`/v1/agents`=200（x-api-key） |
| eureka | 真实 UI 点击 `[data-madoka-switch]` → `madokaEnabled=true`，route `#/agents` |
| 路由 | `#/agents` |
| provider/model | kernel config apiKey present；eureka agent 存在 |
| 输入口 | textarea=1、send enabled=12、无 error toast |
| 资源 | free=12838MB；harness RSS=49.4MB；dev-36 树 1510.7MB |

---

## 二、逐案四值

| 支线 | 案件 | 四值 | 关键机判 | 墙钟 |
|---|---|---|---|---|
| f25 | K6B 正例（eureka spec 四件套为审查对象） | **PASS**（1/1） | `full_load=true`（SKILL.md + 判据执行卡 + 探针协议卡）；terminal=`stop`；ledger `accepted→…→dispatch_started→execution_started→execution_succeeded`；SP/PR 应用 | 114.69s |
| f25 | K6B 负例（代码 diff；四件套仅基线） | **PASS**（1/1） | `full_load=false`；四件套基线实读 **4 件**；terminal=`stop`；ledger `execution_succeeded` | 72.62s |
| f25 | H3 现状对齐（Homura 真实回合） | **PASS**（DUT 豁免） | 8/8：注入 red/green、核 user=prompt、Homura 子会话 `ses_e5a26fa12ffe1wBOy9olIyeTth`（Homura，stop，6790 chars）、three_things 全真、DOM 证据齐 | click→terminal **345.4s** |
| f26 | C3 狂奔档 GN-004 在岗 | **PASS** | UI `data-eureka-tier=madness` + 桥 `狂奔档 active=true`；`governance_submit` 真调用；`dispatch_started.agent=GN-004`（child `ses_e5a21490bffeQZpk5rcazhd77u`）+ **`execution_succeeded`**；child finish=stop | 132.5s |
| f26 | C9 指挥档纪律段 + 真实回合 | **PASS** | 三档 UI↔桥一致；command prompt 3619 含 `指挥模式行为纪律`/`委派逐项攻坚`；sage 2917 不含；madness 2917 不含；真实 command 回合 nonce 入核；恢复 sage clean | 20.4s（turn） |
| f26 | C2 chat 子句 | **BLOCKED**（chat_provider_401） | chat 回合**真实发生**且 `u1_delta=0` / `kernel session+message delta=0` / 无 submission；但 chatbox 默认助手 provider 返回 **401**（`api.cherry-ai.com`，fresh dev-36 userData 无有效 Cherry key）→ `no_error` 子项不可满足 | 6.0s |

**合计**：PASS 5 / BLOCKED 1 / FAIL 0 / UNDECIDABLE 0（另有 H3 超时豁免 1 项待人类追认）。

---

## 三、红先证 / 器械自检

`redfirst_selfcheck_v2.json`：

- **RED 6/6** 抛 `AssertionError`（K6B pos 剥离、K6B neg 加装、H3 反事实文本、C3 反事实 id、C9 sage 反事实、C2 u1 反事实）。
- **GREEN 8/8** 通过。
- `instrument_selfcheck.ok=true`（含 preflight PASS、cleanup PASS、每案观测动作发生性字段）。
- `detector_non_tautological=true`。

**器械缺陷登记（不计产品红）**：H3 首版检测器以「新会话 first user message == prompt」判定，但本轮注入复用了既有 eureka 会话（K6B 会话），导致 45s 内误判「无会话」；按 v2 器械自检纪律改用「窗口内任一 user message == prompt」重判，原注入/发送观测本身已发生（textarea 已清空、核侧 user 消息存在、Homura 子会话存在）。`redfirst` 中 H3 注入 red/green 取自同一轮 pre-rejudge stdout。

---

## 四、止损 / DUT 豁免

- **软线 120s**：K6B 正例 114.69s（未触发）；K6B 负例 72.62s；C3 132.5s（触发，登记 `dut_exemption`）；C9 20.4s。
- **H3：click→terminal 345.4s**。超过 §4.16 单次 5min **45.4s**。已按「不静默超时、不杀真实回合」等待终态并显式登记 `dut_exemption`（`requires_human_ratification=true`）。**该项列入闸门包，需人类追认或后续拆案。**
- 单案硬上限：K6B 180s / H3 300s(+30s 重判) / C3 240s / C9 180s；均在代码级 deadline 内。

---

## 五、清理 / 资源

`cleanup.json`：verdict 结构 = `instance_ports_free=true`、`shared_unchanged=true`；5209/9369/23369 → FREE；共享 4096(25096)/8770(23416)/Cherry 23333(26436) owner 前后不变；avail 14.04GB。按本实例端口 owner + `out-offset-36` cmdline 展开精确 terminate（未 `/T`、未按名）。

---

## 六、闸门包

| # | 项 | 需要谁 | 说明 |
|---|---|---|---|
| G-1 | H3 真实回合 345.4s（>§4.16 5min 45.4s） | 人类 / f25 归属方 | 本轮未杀、已显式登记 DUT 豁免；按 §4.16 超 5min 单轮需人类授权。建议后续把 H3 拆为「同轮观测 + 事后重判」或放宽该 DUT 时限。 |
| G-2 | C2 chat `no_error` 子项 | 人类 / f26 归属方 | fresh dev-36 userData 无 Cherry chat provider key（renderer providers apiKey 全 false），chatbox 401。治理子项（无 U1/核/治理痕迹）**PASS**；若要闭合 C2 全句，需提供有效 chat provider 或接受「治理子句单独成立」。 |
| G-3 | K6B/H3 样本窗口 | f25 归属方 | 本轮 K6B 正/负各 1 次真实窗口（旧证据 3+3）；如需与旧口径对齐可追加样本。 |
| G-4 | f25/f26 四锚更新 | 主线程 / GN-004 | 本叶已 append 至 f25 §十五/topology v9/tasks v20/checklist §二十/note §二十九；f26 §十八/topology v12/tasks §十一/checklist §十七/note，最终三值不代签。 |

---

## 七、证据索引

| 文件 | 内容 |
|---|---|
| `preflight.json` / `selfcheck.json` | 前置门 PASS |
| `raw/pos_1.json` / `raw/neg_1.json` / `summary_pos.json` / `summary_neg.json` | K6B 正/负 |
| `h3_channelB_live_v2.json` / `h3_dom_v2.json` | H3 |
| `c3_gn004_madness.json` / `c3_submission_events.json` | C3 |
| `c9_v2.json` | C9 三档 + 真实回合 |
| `c2_chat_v2.json` | C2 chat 子句 |
| `redfirst_selfcheck_v2.json` | 红先证 + 器械自检 |
| `launch.json` / `cleanup.json` / `dev36_launcher_stdout.log` | 装置 |
