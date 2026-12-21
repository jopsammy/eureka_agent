# Eureka Skill 召回测试与增强 · 统一规格（组级冻结）

> 组级语义层冻结口径。所有叶必须逐条遵守；仅在组级书面授权下方可偏离。
> 目标根：`D:\eureka_agent\.eureka\skills`（G0 另涉四位置，见 G0 专章）。

## 0. 范围与排除

- **自动召回测试对象 = 有非空 description 的 skill**（17 件）：G0、M1、M2、M3、M4、S0、S1、S1-merging、S2、S3、S5、S7-adapting、S7-scanning、X1、X2、eureka-migration、kongming-spec-forge。
- **排除（点名仪器，frontmatter description = `-`）**：`G1-geass-contract-forge`、`G2-homura-agentsmd-forge`、`gn004-eurekaspec-review`。**不得加 description、不得纳入召回评测**；报告中须列明排除。
- **不得改**：`.opencode` 其他 skill/rules（G0 改名引用除外）、`.trae` 规则、`public/`、cherry、opencode 源码；不 git、不启 dev。
- **召回增强只改** `.eureka/skills/<skill>/SKILL.md` 的 **frontmatter description**；**body 一字不动**（以 body_sha256 证明）。

## 1. 每 skill 用例规格（31 例）

- **31 = 16 should-trigger + 15 should-not**（可微调但总数必须 31，且至少 12/12；报告实际比例）。
- **跨类型 / 跨领域 / 跨长度**：禁止同模板换词；长度桶需覆盖短/中/长；领域 ≥6 类。
- trigger 侧：覆盖该 skill 的真实召回场景 + 边界（近邻但确应触发的场景）。
- not 侧：覆盖单闭合小改、闲聊、纯查询、其他 skill 的更典型场景、伪触发陷阱、长度极端。
- 每条用例字段：`id, category, domain, task, expected(trigger|not), reason, len, len_bucket`。
- **每例 5 次**独立请求判定。
- **通过 = trigger 5/5 且 not 0/5；31/31 全过**。
- 基线先跑（当前 description）；若基线 31/31 → 记录「无需改 description」并保留原文；否则按 skill-creator 四因子做候选（≤6 轮），最终写回后 **31×5 终跑**。

## 2. 判据与抗过拟合

- 参考 `acp-skill-creator-6-1/references/description-four-factor-guide.md`。
- 用例须防止词法可判性过高：避免 trigger 与 not 仅靠专有名词/单个 token 区分。
- 若某用例失败，先判断是 description 缺陷还是用例缺陷（错标）；错标用例可修正并重跑，但须留痕。
- 最多 6 轮候选；未全过则停并如实报告（不得无限循环、不得放宽判据）。

## 3. 评测协议（冻结）

- 评测器：`D:\eureka_agent\test_reports\eureka_skill_recall_20261104\_shared\eval_trigger.py`（不得改判据）。
- API：读 `D:\eureka_agent\deepseekapi.md` 取 key；BASE = `https://api.deepseek.com/v1`；model = `deepseek-flash`；temp=0；max_tokens=2048。**key 不得打印、不得落盘到证据**（评测器只打印 `key=***`）。
- **唯一测试入口 = F40 适配器**：`D:\eureka_agent\test_reports\_harness\test_entry_adapter.py`。所有正式基线/候选/终跑必须经它运行。
- 每次调用一次 skill/一阶段 = 一个 adapter case；证据目录每阶段独立。
- adapter 命令模板（PowerShell 下用 `--script-arg=<v>` 形式）：
  ```
  python test_reports/_harness/test_entry_adapter.py \
    --script <..._shared/eval_trigger.py> \
    --script-arg=--cases --script-arg=<cases.json> \
    --script-arg=--description-file --script-arg=<desc.txt> \
    --script-arg=--description-sha256 --script-arg=<sha> \
    --script-arg=--out --script-arg=<out.json> \
    --script-arg=--ckpt --script-arg=<ckpt.jsonl> \
    --script-arg=--max-seconds --script-arg=240 \
    --script-arg=--workers --script-arg=5 \
    --script-arg=--runs --script-arg=5 \
    --evidence-dir <evidence> \
    --case-timeout-s 260 --whole-timeout-s 300 \
    --approved-overrun --approval-ref eureka-skill-recall-20261104
  ```
- **时间墙**：单 skill 单阶段 adapter whole ≤300s（特批），eval `--max-seconds 240`；代码级墙由适配器执行。**单次 >300s 禁止**（需人类对特定轮次授权；本批组级批准口径 = ≤300s）。
- 并发：每个 eval `--workers 5`（协议硬限）。不得跨 skill 同时开多个 eval 进程（同一叶内串行；叶间并行）。
- 结果判定读 `<out.json>` 的 `summary`（`trigger_pass/trigger_total`、`not_pass/not_total`、`failed`、`outstanding_runs`、`aborted`），**不是**只看 adapter 的 PASS。

## 4. description 读/写与指纹

- 提取/指纹工具：`_shared/skill_desc.py --skill-md <SKILL.md> [--out desc.txt]`；输出 `description/desc_len/desc_sha256/body_sha256`。
- 写回：**只替换 frontmatter `description:` 这一行的值**（保持 `name:` 与 body 逐字节不变）。写回后重跑 `skill_desc.py`，断言 `body_sha256` 与基线一致。
- 记录改前/改后：`desc_sha256`、`body_sha256`、`desc_len`。

## 5. GN-004 聚集性专项审查（每 skill 必做，先于评测）

- 在构造完 31 用例 + 分布矩阵后、基线评测前，**由叶独立 `task` 拉起 `subagent_type='GN-004'`** 审查用例表（id/类/任务/期望/理由/长度/领域 + 分布统计）。
- 审查要点：是否同模板换词、是否词法可判、trigger/not 是否边界重叠、领域/长度是否聚集、是否漏关键场景。
- **有 HARD → 修用例并完整重审，直至无 HARD**（SOFT 可记录后放行）。**不得自审替代**。
- 记录 GN-004 `task_id` 与结论（HARD/SOFT/通过）。
- 资源纪律：同一时刻最多 1 个 GN-004；拉起前 avail ≥6144MB。

## 6. 证据目录（每 skill）

```
test_reports/eureka_skill_recall_20261104/<leaf>/<skill>/
  cases.json / cases.md          # 用例 + 分布矩阵
  gn004_cluster.md               # 用例表 + GN-004 结论 + task_id
  baseline_desc.txt / baseline_results.json / baseline_fingerprint.json
  cand_vN.txt / cand_vN_results.json
  final_desc.txt / final_results.json / final_fingerprint.json
  adapter_*/                     # 每个阶段一个 adapter 证据目录
  summary.md                     # 本 skill 结论
```

## 7. 叶返回给组级的结果（结构化）

每 skill 一行/块：
- skill 名、基线 trigger x/16、not x/15、是否改 description
- 最终 trigger/not、失败例 id
- 改前/改后 desc_sha256 + body_sha256（未变）
- GN-004 task_id + 结论（无 HARD）
- 证据路径

另须返回：本叶 `task_id`（由组级捕获）、残余/风险、串并行说明。

## 8. 通用纪律

- 不无界循环；每阶段有 deadline；异常即停并如实登记，不把超时写成空/False。
- 不改授权写面外的文件；不碰 `.opencode` 其他 skill/rules（G0 引用除外）。
- 不打印/落盘 key。
- 历史文件保守：不删、不覆盖他人产物；追加式留痕。
