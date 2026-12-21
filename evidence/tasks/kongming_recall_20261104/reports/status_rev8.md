# kongming-spec-forge description 召回调优 · 状态报告（B 叶，rev8 / 闸门态）

> 交付对象：组级层。**本报告不宣称闭合**：用例集在 GN-004 冻结基线下通过，但存在需人类裁定的口径项（CAL），按协议未进入评测、未改 description。

## 一、闭合判据（一句话）

> 本叶闭合 = 用例（51+51）经独立 GN-004 无 HARD 通过 + 基线/最终 102×5 复跑仅改 `kongming-spec-forge/SKILL.md` 第 3 行 description、body 指纹改前后一致、最终 51/51 trigger + 51/51 not 全过并如实留证（不打印 key、不越界）。

当前状态：**未达成全闭合**（GN-004 cases 冻结基线通过，但 CAL 口径项待人类裁定；评测未启动；description 未改）。

## 二、评测模板（固定，不含 key）

- model = `deepseek-flash`；base = `https://api.deepseek.com/v1`；temperature = 0；max_tokens = 300；每例 5 次；并发 ≤5。
- system：`你是一个 skill 触发判定器。给定一个可用 skill 的名称与 description，以及用户即将开始的一项任务，判断「在任务开始时是否应调用这个 skill」。只依据 skill 的 description 与任务内容做判断，不要臆测隐藏信息。输出必须是严格 JSON：{"trigger": true 或 false, "reason": "一句话理由"}`
- user：`可用 skill\n名称：<name>\ndescription：\n<description>\n\n用户任务：\n<task>\n\n请判断任务开始时是否应调用该 skill，仅输出 JSON。`
- 判定：should-trigger 需 5/5 `trigger=true` 且 5 次均解析成功；should-not 需 0/5（全 false）且 5 次均解析成功。
- key：`key=***`（脚本从 `D:\eureka_agent\deepseekapi.md` 内部读取，未打印、未落盘）。

## 三、用例统计与分布

- 总数 **102** = **51 should-trigger + 51 should-not**。
- 触发侧 **13 类**（每类 3–4 例）：软件/多模块、软件/单模块改造、迁移、测试/验证、数据/统计、研究/事实核查、写作/报告、运维/事故、安全/权限、产品/规划、治理/契约、跨会话/长程、不可逆/高成本。
- 非触发侧 **18 类**：闲聊、一步查询、单文件小改、单条命令、翻译、简单计算、纯格式转换、紧急止血、连续纯计算链、重命名/格式微调、API 用法问答、拼写纠正、大而单闭合-批量机械、大而单闭合-整篇文档、单模块中等单闭合、伪规划陷阱-机械（P1–P8）、伪规划陷阱-查询整理（Q1–Q7）、数据单闭合。
- 长度桶（S≤30 / M 31–80 / L>80 字符）：
  - trigger：**13 / 33 / 5**（min 18 / median 36 / max 110）
  - not：**19 / 29 / 3**（min 3 / median 34 / max 94）
- 关键边界：紧急止血（N8，单动作）vs 运维/事故（G1–G4，多断面/跨团队）；单模块中等（A5–A7 有共享面/不可逆 vs N15 纯单闭合）。
- 分布矩阵与全量用例见 `evals/cases.md`。

## 四、反捷径自检（脚本计算，rev8）

| 指标 | trigger | not | 判定 |
|---|---:|---:|---|
| 全局禁用词命中 | 0 | 0 | ✅ |
| NOT 侧自评措辞 | — | 0 | ✅ |
| 规划∪枚举词命中例数 | 24 | 19 | 接近 |
| 朴素词表分类器（plan∪enum→trigger） | — | — | **0.549** |
| 最强单情态 token | — | — | **0.588**（`要→trigger`）≤0.60 |
| 最强二规则（token） | — | — | **0.608** ≤0.65 |
| 最强单 n-gram（2–4 字，support≥4，全枚举） | — | — | **0.588**（`，看→not`）≤0.60 |
| 最强二规则（n-gram） | — | — | **0.627** ≤0.65 |
| 长度单阈值（全切点） | — | — | **0.598** ≤0.60 |
| 字符级最大成对相似度 | — | — | **0.456**（Q2~Q6，同标签） |
| 重复任务 / 标点异常 | — | — | 0 / 0 |

- H-LEN-1（rev7 长度捷径 0.6373）已消除（改长 4 例 not → 0.598）。
- 残余：`|T−N|/51 > 0.10` 的 n-gram **21/162**（含 `数据`、`麻烦`、`看是否`、`一起` 等），GN-004 归为 CAL-1/2/3 口径项（见 `gn004_cluster_review.md`）。

## 五、GN-004 聚集性审查

- 8 轮独立 GN-004（task_id 与逐轮结论见 `gn004_cluster_review.md`）。
- 最后一份（rev8，`ses_e4df7eeeeffeIQhIJ2fSsaaduU`）：
  - **cases 冻结基线通过**（token 0.588/0.608；n-gram 0.588/0.627；长度 0.598/0.608，均 ≤0.60/≤0.65）；
  - runner 3 项可改 HARD（runs==5 / meta 绑定 / desc-sha 必填）——**B 叶已修复并 `py_compile` 通过**，按 GN-004 要求应再完整复审一次；
  - **CAL-1/2/3 待人类裁定**（A=继续清 ≤0.10；B=收窄为仅 ≤0.60/≤0.65 并排除语义判据词；CAL-3=单字/标点是否纳入基线族）。
- **未取得「无 HARD」**，故未进入评测。

## 六、指纹（改前 = 现状，SKILL.md 未被改写）

| 项 | 值 |
|---|---|
| 文件 SHA256 | `abe00d84f1d789294c5f19aad7f847a1b22551bed0db19233c5e22b8686c3253` |
| body SHA256（第 4 行到文件尾，按 `\n` 切分后 `[3:]` 拼接） | `e3a83fcba5a61470d31d959fd4f463848ca225fd716fdb5d0da2be91d80f77e9` |
| description SHA256 | `97236ce7753e498e59719eee50a4b21afa1ff44513a8b8c6e92169dfcf65a5e3` |
| description 长度 | 242 字符 |
| 调优前 description | 见 `runs/baseline_description.txt`（原样） |
| 调优后 description | **未产生**（评测闸门未过，未写回） |

调优前 description 全文：

```
当接到任务、并且这个任务可能跨越多个检查点、需要多分支/并行/委派/共享写面编排、或触及不可逆与高成本面时，先调用这个 Skill 把任务从「直接开做」拉进规划态——按规划五问与九步程序产出四锚点（定形/结构/执行/证据）到 `.eureka/specs/<task>/`，并以分级 L0-L2 防止流程膨胀。它的召回动机不是「写一堆规划文档」，而是「在动手前把闭包单元、冲突面、证据与回退点摊平，使规划产物可被独立审查与跨断面接续」。不适用于三问全否的单闭合小任务（L0 直接做）。
```

## 七、Runner（已实现，未执行）

`scripts/eval_trigger.py`：
- prompt 仅插值 `name / description / task`；显式断言 `task` 逐字存在、标签字面量不进入 prompt；固定种子打乱顺序。
- `--workers` 1..5 硬断言；`--runs` 必须 =5；`--description-sha256` 必填。
- ckpt 元数据绑定 `cases_sha256 + description_sha256 + model + temperature + max_tokens + runs + base_url`。
- 代码级墙：整轮 `--max-seconds` 默认 270s；单请求 `(connect 10s, read 30s)`；`STALL_SECONDS=30`；psutil 缺失 fail-closed；avail<6144MB 或进程 RSS>1GB 停手；`finally` 取消未启动任务；断点续跑（JSONL append）。
- 退出码：0 = 完整且全解析；2 = 有 outstanding / aborted / unparsed（不得当作产品红/绿）。
- **未执行任何 API 调用**；`runs/` 仅有基线 description 与指纹。

## 八、时间墙 / 资源实际值

- 本轮**未运行评测**，无 API 墙值/资源峰值可报。
- 脚本内建墙（设计值）：整轮 ≤270s、单请求 ≤30s read、stall 30s、资源门 6144MB/1GB。
- 实测仅涉及本地 Python 生成/编译（秒级），无越界、无长循环。

## 九、越界与合规自报

- **只改 description？** 否——本次**未改** `SKILL.md`（description/body 均原文）。B 叶写入面仅 `test_reports/kongming_recall_20261104/**`。
- **动 body？** 否。body SHA256 与基线一致。
- **git / 启 dev？** 否。
- **打印 key？** 否（全程 `key=***`；key 仅由脚本内部读取使用）。
- **改 gn004 / .opencode / .trae / public / cherry / opencode 源码？** 否。
- **写 `.eureka/specs` / `.eureka/documents`？** 否。

## 十、闸门（需组级层/人类裁决）

1. **CAL-1/2**：≤0.10 配平线是否继续清（A）或收窄为仅 ≤0.60/≤0.65 并排除语义判据词（B）。
2. **CAL-3**：单字/标点族（`和` 0.7647、`、` 0.7157、`和+中` 0.8039）是否纳入基线族（纳入=需全量重写；排除=记录理由）。
3. runner 3 项修复后是否再做一次完整 GN-004 复审（建议与 CAL 裁定同批）。

**裁定前**：不得把本用例集/runner 的「通过」当作最终召回结论；不得进入 102×5 评测；不得写回 description。

## 十一、风险

- **不收敛/过拟合风险**：7 轮用例反复改写中，多次出现「配平 A 族 → 新生 B 族」的换位（如 `看一下`→`帮我看看`→`麻烦`）。继续无条件追 ≤0.10 会持续侵蚀自然度、且不保证收敛；GN-004 自身也把该线归为口径项。
- **语义判据词不可消除**：`数据/需要/一起` 等与 skill 触发谓词（共享面/领域）同源，删除等于删语义信号。
- **未做模型实测**：所有数字均为用例/runner 静态属性，不代表 deepseek-flash 的真实触发率。
