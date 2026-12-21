# W5-L1b · f26 chat provider 配置 + chat 三档 live · 执行 brief

> **角色**：W5-L1b（f26 chat provider 设置 + chat×贤者/指挥/疯狂 live 叶；承接 W5-L1 的 `chat_provider_unconfigured` 阻断）。
> **窗口**：独立 offset 45 dev（vite 5218 / cdp 9378 / api 23378）；共享核 4096(pid 9892) / 共享桥 8770(pid 12960) / 人类 Cherry 23333(pid 16492) **只读 attach，未重启**。
> **边界（已遵守）**：未碰 23333；未重启 4096/8770；未直改 localStorage/store（所有配置经真实 UI 路由/点击/输入）；未改 `public/` / `current-note` / 用户 `DECISION_SHEET` / 产品码；未按名杀（清理按自起 launcher PID 树 + 本实例端口 owner）。
> **四锚已读**：`spec.md`/`topology.md`/`tasks.md`/`checklist.md` + `note.md`（2026-11-08 逐份原文）；另读 `ledger/w5l1_live_brief.md`、`ledger/w2c_static_brief.md §四`、`test_reports/f26/w5l1/**`、`AGENTS.md §4.13` MDLT v2、`test_reports/_harness/README.md`（F40）。
> **非声明**：本 brief **不宣称** C3 / C9 / C2 / C7 / C5 / f26 整支闭合，**不宣称人类签收**；三值/六值以证据原文为准。

---

## 〇、首屏结论

| 项 | 结论 | 证据 |
|---|---|---|
| **Q13 renderer/chatbox provider** | **PASS（已解决 W5-L1 的 `chat_provider_unconfigured`）** | `config_evidence.json`（verdict=PASS，5/5 checks）；`q13_provider_evidence.json` |
| **preflight（配置后最终）** | **PASS** | `preflight_final/`；`preflight.json`（`renderer_chat_provider.ok=true`） |
| **chat × 贤者** | **PASS**（MDLT 四值） | `run_chat_sage_r7/`；`combo_chat_sage/result.json` |
| **chat × 指挥** | **PASS**（MDLT 四值） | `run_chat_command/`；`combo_chat_command/result.json` |
| **chat × 疯狂** | **PASS**（MDLT 四值） | `run_chat_madness/`；`combo_chat_madness/result.json` |
| **清理** | **PASS** | `cleanup.json`（三口 closed；共享 owner 前后不变） |
| **产品缺陷** | **未发现；产品码改动 = 0** | 设置页正常渲染；W5-L1 的“空渲染”未复现，见 §二 |

> 注：适配器把脚本 `rc=4`（BLOCKED/UNDECIDABLE 语义）统一记为进程 `FAIL`；**MDLT 四值以各 `result.json` 的 `three_value` 为准**（本报告不把 BLOCKED/UNDECIDABLE 写成 PASS，也不把适配器 FAIL 当产品红）。

---

## 一、启动与前置（offset 45）

- **登记**：`test_reports/instances/OFFSET_REGISTRY.md` append 领用行 + 释放行（保留不删）。
- **启动**：`launch_dev45b.py`（`EUREKA_SPECTRUM_OFFSET=45` + `start_dev.py --no-kill`，`DETACHED|CREATE_NO_WINDOW`）。launcher pid=36692；vite owner 29392；electron(9378/23378) 28572；`runtime_ports_dev-45.json` instanceTag=dev-45 / spectrumOffset=45 / api=23378 / kernel=4096。启动前 avail 12112MB；三口 FREE，共享面均在。
- **preflight（注入前机判，落 `preflight.json`）**：
  - 实例归属 ok；端口三源 all_equal=23378（runtime_ports / renderer `apiServerActualPort` / 主进程 `getStatus.config.port` / 实际 LISTEN owner 28572）；
  - agent API `/health`=200、`/v1/agents`=200；`/api/health`=404（设计如此）；
  - eureka 已开（`madokaEnabled=true`，真 UI 态 `data-madoka-state=eureka`）；路由 `#/agents`（hash 导航到 sanctioned route）；
  - kernel provider：`Cherry-deepseek` hasApiKey=true，default_model=`Cherry-deepseek/deepseek-flash`，eureka agent 在册；
  - **renderer/chatbox provider（本叶新增门）**：deepseek `enabled=true / hasKey=true / keyLen=35 / models=[deepseek-v4-flash,deepseek-v4-pro,deepseek-flash]`；assistant 绑定 `deepseek/deepseek-flash` → `ok=true`；
  - 输入口：可见 textarea=3、主输入存在、send 可点、无 toast；
  - 资源：free 9353MB ≥6144；probe RSS 49.5MB <1GB（dev-45 树 RSS 1549MB 另记，不计入器械阈值）。

---

## 二、provider 配置路径（真实 UI；无产品缺陷）

**路径**：`#/settings/provider`（真实点击侧栏设置图标进入）→ `#/settings/provider?id=deepseek`（sanctioned route，选中 deepseek）→ 真实 UI 填充/点击。

**步骤（`config_provider_ui.py` → `config_evidence.json`）**：

1. 原生 input setter + input/change/blur 事件填 **API 密钥**（值来自 `D:\eureka_agent\deepseekapi.md`，**从未打印/写入证据**；只记 `key_len=35`）。
2. 填 **API 地址**；按候选 host 做最小连通性探针（仅记 status/error）后选择可达 host。
3. 点击 provider **启用** switch（`aria-checked=false → true`）。
4. 模型列表 **添加模型**（真实 modal：模型 ID=`deepseek-flash`）→ provider models 增加 `deepseek-flash`。
5. 回首页，经**真实模型选择器**（`lucide-chevrons-up-down` 按钮）选择 `deepseek-flash` → assistant.model 绑定 `deepseek/deepseek-flash`；DOM 按钮 = `deepseek-flash | 深度求索`。
6. 只读 store 校验 5/5：`provider_has_key / provider_enabled / host_set / model_present / assistant_model_is_target` = **PASS**。

**关键事实 — host 选择（非产品缺陷）**：

- 根 key 文件写 `url=https://api.deepseek.cn/v1/chat/completions`；实测 `api.deepseek.cn` **TLS handshake timeout**（不可达）。
- `https://api.deepseek.com` 用**同一 key** 返回 200（`deepseek-flash` 可用）。→ 选择 `https://api.deepseek.com`。
- 判定：这是**根 key 文件的 URL 陈旧/不可达**（配置材料事实），不是产品缺陷。`host_probes` 已留证（不含 key）。
- 若后续仍 401 才升 Q13 R/C2 判据分歧；本次为 200 + 真实回复。

**设置页“空渲染”复核**：本叶经真实侧栏设置点击 + `#/settings/provider?id=deepseek` 均正常渲染（provider 列表、API 密钥、模型列表齐备）；W5-L1 记录的空渲染未复现（疑 lazy chunk 时序/未选 provider），**未改任何 cherry 代码**，无产品缺陷可修。

---

## 三、chat × 三档逐案机判（每案真实提示词注入）

> 统一路径：eureka 态真实 UI 设档 → 真实 UI 切 chatbox → **原生 textarea setter + Enter** 注入带 nonce 的提示词 → **以 renderer store 的新 assistant 消息**判定回复（避开 prompt 回显）。逐环机判：`madoka_chatbox` / `mode_tool_absent` / `assistant_reply_present` / `no_provider_error` / `no_u1_trace` / `no_submission_trace` / `no_kernel_trace`。

| case | MDLT 四值 | 适配器进程值 | 关键依据 | 证据 |
|---|---|---|---|---|
| **chat × 贤者** | **PASS** | PASS（rc0, 18.9s） | ui=sage / bridge=常规档；madoka=chatbox；mode tool 卸载（count=0）；新 assistant 回复含 `<nonce>-OK`（model=deepseek/deepseek-flash, status=success）；无 provider error；U1/submission/kernel 本 nonce 轨迹 = 0 | `run_chat_sage_r7/`；`combo_chat_sage/` |
| **chat × 指挥** | **PASS** | PASS（rc0, 16.8s） | ui=command / bridge=指挥档；其余同贤者（chat 态治理不发生） | `run_chat_command/`；`combo_chat_command/` |
| **chat × 疯狂** | **PASS** | PASS（rc0, 18.4s） | ui=madness / bridge=狂奔档；其余同上；**chat 态不因疯狂档预授权而派发 Geass**（无 submission/U1/kernel 轨迹） | `run_chat_madness/`；`combo_chat_madness/` |

**器械自检（每案）**：`madoka_anchor_count=1`、`textareas_visible=2`、`mode_tool_count=0`、`injection_in_store=true`（注入 nonce 在 renderer store user 消息可检索）；`owners_before/after` 三点 + 共享面 owner 稳定。
**红先证（每案）**：`assistant_reply_present`、`no_u1_trace` 两条主判据取反断言 → `red_first_ok=true`（非恒真）。

---

## 四、测试缺陷（D-T）与修复（均为器械缺陷，不写成产品红）

| # | 类型 | 现象 | 修复 | 结果 |
|---|---|---|---|---|
| D-T1 | oracle 恒真/假阳 | 首版 `reply_seen` 用 DOM 全文匹配 `<nonce>-OK`，命中**用户提示词自身**（提示词含该串）→ 提前判“有回复” | 改读 renderer store 的**新 assistant 消息**（`createdAt>=t0` + `status=success` + 文本含 nonce-OK），并新增 `injection_in_store` 自检 | 重跑 PASS（r7） |
| D-T1 | oracle 误红 | provider error 用 DOM 全文扫描，命中**历史错误消息**（W5-L1 旧 401 文本） | provider/turn error 改为**本 turn 新 assistant 消息的 error 块**（since 过滤） | PASS |
| D-T2 | 器械-选择器 | “添加模型”误点 provider 列表的“添加”（带文本）按钮 → 打开**添加提供商** modal，模型未加 | 改选**图标-only**的模型加号按钮（`svg.lucide-plus` 且无文本）+ 开跑前关闭陈旧 modal（Cancel/Esc） | 模型添加成功 |
| D-T2 | 器械-点击 | 模型选择弹窗虚拟列表：点外层容器不触发 `ModelItem.onClick` | 定位 `ModelItem` 行矩形并 `page.mouse.click` 真实坐标 | 绑定成功 |
| D-T4 | flake-时序 | eureka engage 未 `idle` 时点 madoka switch 被忽略 → 30s 无变化被适配器判 `STALL` | `toggle_madoka` 增 phase-idle 守卫 + 多轮重试 | 切档稳定 |
| D-T2 | 环境事实 | `api.deepseek.cn` TLS handshake timeout（根 key 文件 URL） | 候选 host 探针后选 `api.deepseek.com`（同 key 200） | 回复成功 |

> 以上均为**测试装置/环境前置**问题，已修并重跑；**不计产品红**，无一被转写成产品 PASS/FAIL。

---

## 五、残余（三值，不代签）

| # | 残余 | 三值 |
|---|---|---|
| R1 | 根 key 文件的 `url=https://api.deepseek.cn/...` **不可达**（TLS 超时）；本次用 `api.deepseek.com`（同 key 200）。属**配置材料陈旧**，非产品缺陷 | **未闭合（材料事实）** |
| R2 | 共享桥 8770（pid 12960，起于 02:29）**早于** W4-M1 改动 → `decision_source` / `auto_continue` 运行期消费本窗口未生效（W5-L1 R4 同项）；chat 路径不使用该治理字段 | **当前不可判定（新码未在岗）** |
| R3 | chat 默认话题保留多轮历史探针消息（qwen 旧 401 + 本轮探针）；未清理聊天历史（非必需） | **登记** |
| R4 | 默认助手 `assistant.model` 已绑定 `deepseek/deepseek-flash`；`llm.defaultModel` 仍为 `qwen/cherryai`（新建助手默认模型），本叶未改全局默认模型 | **登记（旁证）** |
| R5 | `dev45b_launcher_stdout.log` 含 app 自生成的本地 API Server key（`cs-sk-...`）→ **已就地 redact**；其余证据无 key | **已处置（redact）** |
| R6 | **边界事故（诚实披露）**：早期一次 PowerShell `ConvertFrom-Json` 解析失败，导致内核 `~/.config/opencode/opencode.json` 原文在**本地工具输出**回显（含 apiKey）；未写入 `test_reports/f26/w5l1b/**` 任何证据/文档，未再次回显；后续脚本一律只记 redacted 长度（`key_len`） | **已登记** |
| R7 | chat × 指挥/疯狂 仍**无** U1/submission/kernel 轨迹 = chat 态治理不发生（本叶判据内的预期）；不据此主张 C5/WP7 全能力闭合 | **未闭合（C5/WP7 另判）** |

**不宣称**：C3 / C9 / C2 / C7 / C5 / f26 整支 / 人类签收 **均未闭合**；本叶只交付「chat provider 配置 + chat 三组合」证据。

---

## 六、清理证据

- `cleanup_dev45b.py`：按自起 **launcher 36692 PID 树 `/T /F`** + 本实例端口 owner 精确清理（cmdline 守卫 `start_dev.py` / `electron-vite` / `electron`；**未按名杀**）。
- 结果（`cleanup.json`）：`verdict=PASS`；5218/9378/23378 **全 closed**；共享面 owner **前后不变**——4096=9892 / 8770=12960 / 23333=16492。
- 释放行已 append 至 `OFFSET_REGISTRY.md`。

---

## 七、三段交接 + wall

- **(1) 工程过程**：读四锚 + W5-L1/W2-C brief + MDLT/F40 → 登记 offset45 → 起 dev-45 → 真实 UI 配置 deepseek provider/model（含 host 探针选 .com）→ preflight（配置后 PASS）→ chat×三档逐案 F40 执行（修 6 处器械缺陷后重跑）→ 聚合 Q13/summary → 精确清理(PASS) → 登记释放 → 本 brief。
- **(2) 交接状态**：**未闭合（本叶范围已完成）**。provider 配置 **PASS**；chat 三组合 **PASS**；Q13 renderer 链 **PASS**；残余 R1–R7 显式登记；C3/C9/C2/C7/C5/签收不代签。
- **(3) 最终结果**：`test_reports/f26/w5l1b/**`（launch/preflight/配置证据/三案 combo + adapter 证据/q13/summary/cleanup + 截图 + 探针）。未改产品码 / `public/` / `current-note` / `DECISION_SHEET`；未重启共享核/桥；未 git 提交。
- **wall**：仪器化 MDLT 总 wall ≈ **256s**（含失败重跑：config 3 次失败+2 次成功 90.6s；preflight 3 次 14.2s；chat 7 次 sage 重跑+command+madness 150.9s；其余为探针）；单案 case ≤120s、每轮 whole ≤300s、stall 30s（均含代码级墙）。无 >5min 单轮、无无界循环、无按名杀、无共享面重启。
- **改文件清单**：仅 `test_reports/f26/w5l1b/**`（脚本+证据）、`test_reports/instances/OFFSET_REGISTRY.md`（append 领用/释放）、本 brief；**产品码 0 改动**。

---

## 八、F40 复算入口

```text
# config
python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f26/w5l1b/config_provider_ui.py \
  --case-timeout-s 120 --whole-timeout-s 300 --stall-s 30 \
  --approved-overrun --approval-ref W5-L1b-f26-live-20261108 \
  --evidence-dir test_reports/f26/w5l1b/config_run4

# preflight
python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f26/w5l1b/preflight_dev45b.py \
  --case-timeout-s 120 --whole-timeout-s 300 --stall-s 30 \
  --approved-overrun --approval-ref W5-L1b-f26-live-20261108 \
  --evidence-dir test_reports/f26/w5l1b/preflight_final

# chat combos
python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f26/w5l1b/combo_chat_probe.py \
  --script-arg --combo --script-arg <chat_sage|chat_command|chat_madness> \
  --case-timeout-s 120 --whole-timeout-s 300 --stall-s 30 \
  --approved-overrun --approval-ref W5-L1b-f26-live-20261108 \
  --evidence-dir test_reports/f26/w5l1b/run_<case>
```
