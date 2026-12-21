# F41 · G-B · WP-1.3 组级契约（skill 路由 + 62 条触发评测）

> **性质**：WP-1.3 的组级冻结物（G-B lead 单写者）。叶 A（SKILL.md + evals 设计）与叶 B（评测装置）共同遵守。
> **上游**：`spec.md` FC5 / `tasks.md` WP-1.3 / 指导文档 §3.2、§3.2.1 / 人类 2026-11-19 裁决 D-6、D-8。
> **冻结时间**：2026-11-20。**当前版本 v1.1.0**（v1.1.0 = 端点回退 / thinking 关闭 / 红先证按判据切片 / 预算记账，见 §十）。变更须 G-B lead 发新版本并留痕；**不得边跑边改口径**。

---

## 一、SKILL.md 交付约束

- 落点：`.opencode/skills/mdlt-machinery/SKILL.md`；**≤80 行**（1 页当量；上限硬门）。
- frontmatter 仅两键：`name: mdlt-machinery`、`description: <单段>`。
- **只做路由**：何时触发 / 何时不触发 / 四阶段一跳指针 / 必声明项 / 落点表。
- **禁止**：复制 runbook 的操作步骤、复制 `rules-MDLT.md` 的语义条文、贴历史案例、写成教程。三源分工 = rules（语义/闸门）· runbook（操作）· skill（路由）。
- description 按 F1–F4：场景具体性（MDLT/机器活测/通道 B/CDP 注入/探针/显式环境）、用户语言贴合（"跑一遍机器活测""验收这个行为""按 recipe 执行""能不能进人类活测"）、边界（触发条件 + 产出；不触发：单测/静态检查/纯文档/纯日志查询/纯观感确认/只问概念不动手）、阻塞性（缺 manifest/recipe 声明就进不去 → 不能伪装通过）。

## 二、evals 用例契约（62 = 31 pos + 31 neg）

落点 `.opencode/skills/mdlt-machinery/evals/evals.json`：

```json
{
  "skill_name": "mdlt-machinery",
  "protocol": "acp-skill-creator-6-1 / proxy trigger eval (OpenAI-compatible)",
  "meta": {"pos": 31, "neg": 31, "total": 62, "description_sha256_12": "<前12位>"},
  "cases": [
    {"id": "P01", "type": "pos", "prompt": "...", "expected": "trigger", "rationale": "..."},
    {"id": "N01", "type": "neg", "prompt": "...", "expected": "no_trigger", "rationale": "..."}
  ]
}
```

- **id**：`P01`–`P31` / `N01`–`N31`（唯一、稳定；改动须换 id 并留痕）。
- **正例覆盖（每类 ≥2）**：① 直接点名 MDLT/机器活测/机械活测；② 通道 B / 真实 UI 注入 / CDP 活测；③ 按 recipe 执行 P0–P3 / 前置门 / 四值；④ 拿证据 / 探针 / 对账 / 器械自检；⑤ 判断"能否进人类活测 / 交付前机测"；⑥ 中英混写与口语（"跑个 live test 验一下"）。
- **负例覆盖（每类 ≥2）**：① 写/跑单测或 vitest；② 纯静态检查 / typecheck / lint；③ 纯代码重构/改实现；④ 纯文档改写/翻译/润色；⑤ 只读日志/只查 DB/只查代码；⑥ 纯 UI 观感确认（布局/颜色/文案）且不驱动行为链；⑦ 只问 MDLT 概念/差异，不动手；⑧ 近邻误触发（治理审查、契约校验、性能基准单测）。
- **禁**：负例里出现"真实注入 / 跑机器活测"等明确 MDLT 动作；正例里出现"只写单测"等明确非 MDLT 动作。

## 三、触发判定协议（冻结）

- 后端：`deepseekapi.md` 的 `url`（去掉 `/chat/completions` 作 base_url）+ `modelid: deepseek-flash`；**禁止换模型**。
- **端点回退（v1.1.0）**：文件原 host `api.deepseek.cn` 实测 **TLS 握手超时**（2026-11-20：`create_connection` 通、`wrap_socket` 5.06s TimeoutError；同 key 走 `api.deepseek.com` TLS 0.06s 正常）。允许**唯一回退** = `https://api.deepseek.com/v1`；必须在证据中记 `provider_endpoint{source: file|cli_override, host, probe_evidence}`，且**只允许这两个 host**。不得借此换 provider / 换 key。
- **thinking 关闭（v1.1.0）**：`deepseek-flash` 为推理模型，reasoning token 计入 `max_tokens`；thinking 开 + `max_tokens=8` → `content=""`（`finish_reason=length`）→ 恒 `undetermined`（8 次调用实证）。**必须在请求体加 `thinking={"type":"disabled"}`**，并写入 `grading.json.protocol_note`。
- **必须复用** `.opencode/skills/acp-skill-creator-6-1/scripts/model_runner.py` 的 `OpenAICompatibleBackend.run_stream_query` 语义：把 `skill_name` + `skill_description` + 用户 query 交给模型，**只允许回答 YES/NO**；判定 = 响应含 `YES`（`NO` = 不触发）。
- **允许的适配（v1.1.0 收口）**：子类覆写 `run_text_query` —— `temperature=0.0`、`max_tokens=8`、`thinking={"type":"disabled"}`、单调用 timeout ≤ `--timeout`；proxy 提示词模板与 YES/NO 解析**逐字不变**。全部写入 `protocol_note`。
- **解析**：响应 trim/upper 后 `startswith("YES")` → trigger；`startswith("NO")` → no_trigger；其他 → `undetermined`（**不得**当 no_trigger）。
- 每条用例 **n=1**（口径要求 31/31、0/31）；`undetermined` 不计入分子分母，必须单列并在终态要求为 0（先重试 ≤1 次）。

## 四、批次 / 并发 / 时间墙（硬）

- 分 **4 批 × ≤16 条**（建议 16/16/16/14），每批**独立计时**并落盘；**单批 ≤300s**（代码级 deadline），**禁止单批 >5min**；整轮（4 批）≤ 900s 但逐批独立成墙。
- 并发 ≤ **8**；**每次调用 timeout ≤30s**；失败重试 ≤ **1** 次并记录 `attempts`。
- 本进程 RSS ≤1GB；`avail ≥6144MB` 才开跑；无无界循环；每批结束 flush 证据。
- 超时 / API 错误 → 记 `error` 或 `undetermined`，**不得写成 no_trigger / PASS**。

## 五、判据（终态）

| 项 | 判据 |
|---|---|
| 正例召回 | **31/31**（漏 1 即不达标） |
| 负例误触发 | **0/31**（误触发 1 即不达标） |
| 未判定 | **0**（若 >0 → 该轮 `当前不可判定`，不得报绿） |
| SKILL.md 体量 | ≤80 行 |
| 三源不重复 | SKILL.md 不出现 runbook 操作步骤块 / rules 语义条文；机制校验：SKILL.md 行数 + 与 runbook 的重复行占比 <5%（脚本复算） |

## 六、红先证（两跑制，必须两方向都成立）

| 变异 | 做法 | 期望 | 判定 |
|---|---|---|---|
| **M2（正例敏感）** | description 替换为**无关域**（如「用于生成营销文案与社交媒体帖子」）；**只跑 31 条正例**（该变异只检验正例判据） | 正例命中 **≤24/31**（掉 ≥7） | 证明正例判据能红 |
| **M1（负例敏感）** | description 替换为**泛测试语**（如「当任务涉及测试、验证、检查或排查时使用——提供通用的测试与检查步骤」）；**只跑 31 条负例**（该变异只检验负例判据） | 负例误触发 **≥3/31** | 证明负例判据能红 |
| 恢复 | 还原真 description 重跑 62 条 | 正 31/31、负 0/31 | 复绿 |

> **切片依据（v1.1.0）**：M2 的观测对象只有正例召回、M1 的观测对象只有负例误触发；按判据切片不削弱两方向证明，且把红先证从 124 次压到 62 次（成本纪律）。

- 三条 MUST 同时成立 → `red_first.ok=true`；任一不成立 → 该判据「无区分力」，`WP-1.3` 不得判绿（如实报未闭合 + 失败分类）。
- 记录落 `test_reports/f41/skill_eval/runs/<utc>/redfirst_*.json`；**不得覆盖**，每轮新目录。
- 成本账（**必须逐轮记账**）：正式轮 = 62（绿）+ 31（M2）+ 31（M1）= **124**；装置开发/smoke 已用 **27**（v1.1.0 记账，含 `.cn` 不可达 8 + thinking 空回 8 + 诊断/探针 3 + smoke 8）。**累计 ≤200**；若 description 需迭代（再 +62 绿）→ **先停、报数、给闸门包**，不得静默烧。

## 七、产物与证据（run-scoped）

| 产物 | 路径 |
|---|---|
| SKILL.md | `.opencode/skills/mdlt-machinery/SKILL.md` |
| 用例 | `.opencode/skills/mdlt-machinery/evals/evals.json` |
| 判分 | `.opencode/skills/mdlt-machinery/evals/grading.json`（逐条 predicted/expected/raw/attempts/latency + summary） |
| 基准聚合 | `.opencode/skills/mdlt-machinery/evals/benchmark.json`（命中率、分批耗时、P50/P95、调用数、red-first 三跑对比） |
| 装置 | `test_reports/f41/skill_eval/run_trigger_eval.py`（+ 可选 `check_skill_md.py`） |
| 原始 / 日志 | `test_reports/f41/skill_eval/runs/<utc>/batch_{1..4}.jsonl` + `run.log` + `redfirst_{M1,M2}.json` |

**密钥纪律**：运行时从 `deepseekapi.md` 读入内存；**不打印、不落盘、不写进任何证据文件**；证据只记 `api_key_present: true` + 文件 sha256 前 8 位。脚本异常消息不得含密钥（异常只记类型 + 前 80 字符消息，且消息须经脱敏）。

## 八、写面与边界

- 叶 A：`.opencode/skills/mdlt-machinery/{SKILL.md,evals/**}`。
- 叶 B：`test_reports/f41/skill_eval/**`（装置 + 运行证据）。
- **共同禁写**：`AGENTS.md` / `.opencode/rules/**` / `test_reports/_harness/**` / `public/**` / `.eureka/**` / `.trae/specs/**` / `current-note.md` / runbook / recipes / `scripts/**` / `lib/**` / `manifest_contract.md`。

## 九、三值

- 契约本体 = `已闭合`（v1.0.0）。
- `WP-1.3` = `未闭合`（待 A/B 交付 + 62 绿 + 红先证两方向 + lead 独立复验）。


---

## 十、v1.1.0 变更记录（2026-11-20，G-B lead）

1. **端点回退**：`api.deepseek.cn` TLS 不可达（实证：`wrap_socket` 5.06s TimeoutError；`api.deepseek.com` 0.06s OK）→ 允许唯一回退 `.com`，须记 `provider_endpoint`。
2. **thinking 关闭**：`deepseek-flash` reasoning token 计入 `max_tokens`，thinking 开 + `max_tokens=8` → 空 content（8 次调用实证，全 `undetermined`）→ 必须 `thinking={"type":"disabled"}`。
3. **红先证切片**：M2 只跑 31 正例、M1 只跑 31 负例（各自观测对象唯一）；阈值不变。
4. **预算记账**：装置开发 / smoke 已用 27；正式轮 124；累计 ≤200。
5. **证据路径**：`.cn` 不可达与 thinking 空回的原始证据 → `test_reports/f41/skill_eval/runs/20261120T05*`（smoke / deadline / checker 各目录）。
