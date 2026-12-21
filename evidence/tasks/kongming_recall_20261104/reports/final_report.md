# kongming-spec-forge description 召回调优 · 最终报告（B 叶 → 组级层）

> 状态：**全流程完成**。最终 description 写回 `SKILL.md` 第 3 行；基线/候选/最终均经 F40 唯一入口适配器执行；最终 102×5 = **51/51 trigger + 51/51 not**。

## 一、组级冻结口径（已执行）

- CAL-1/2 = **B**：聚集性验收线 = 单特征 ≤0.60、二规则/二阈值 ≤0.65；`|T−N|/51 > 0.10` 残余不作为 HARD。
- CAL-3 = **排除单字/标点族**（`和`/`、`/`和+中` 属结构相关量）。
- 已写入 `gn004_cluster_review.md §五/§六`。

## 二、评测协议（基线/候选/最终一致）

- model=`deepseek-flash`；base=`https://api.deepseek.com/v1`；temperature=0；**max_tokens=2048**（固定）；每例 5 次；workers=5；连接超时 (10,30)s。
- 每例独立请求；prompt 仅含 `name + description + task`，不含 id/expected/reason/category/domain；固定种子打乱顺序。
- 判定：trigger 需 5/5 `true`；not 需 0/5（全 `false`）；5 次均须解析成功。
- 执行入口：`test_reports/_harness/test_entry_adapter.py`（case/whole=300s，`--approved-overrun --approval-ref group-level-2026-11-04-CAL-freeze`），断点续跑。
- **max_tokens 说明**：初测 300 会导致部分响应被截断（reasoning 占满），1024 仍有 2 次 `finish=length`；最终固定 2048 后 510/510 全解析。基线/候选/最终均使用 2048，口径一致。

## 三、用例集（revision 8）

- 102 = 51 trigger + 51 not；trigger 13 类、not 18 类。
- 长度桶：trigger 13/33/5、not 19/29/3。
- 自检（脚本计算）：banned 0/0；naive 0.549；最强单 token 0.588、二规则 0.608；最强单 n-gram 0.588、二规则 0.627；长度单阈值 0.598；max_similarity 0.456。

## 四、GN-004 最终复核

- task_id = **`ses_e4def7f15ffeT5g2pUovvnzrbt`**
- 结论 = **cases 聚集性无 HARD（CAUTION-PASS，仅 SOFT）**，在组级冻结口径下成立。
- runner 3 项修复（H-R1 runs==5 / H-R2 meta 8 字段 / H-R3 desc-sha 必填）判 **已修复**。
- 历史 8 轮 GN-004 task_id 见 `gn004_cluster_review.md §一`。

## 五、评测结果

### 5.1 基线（现状 description，sha `97236ce…`）

- **trigger 49/51、not 40/51**（wall 239.6s）。
- 失败：E4、J3（trigger 漏触发）；N8-1、N8-4、N13-1、N13-2、N13-3、N14-1、P1、P2、P5、P6、P8（not 过触发）。

### 5.2 候选迭代（≤6 轮，实际 3 轮）

| 轮 | 描述要点 | trigger | not | 失败例 |
|---|---|---:|---:|---|
| v1 | 补多来源核对/规范设计；排除机械重复/整篇文档/单动作热修 | 51/51 | 49/51 | P6、Q2 |
| v2 | 强化「同一文本/常量/路径/命名规则机械重复到多文件/服务/环境」 | 51/51 | 49/51 | N14-1(1/5)、Q6(1/5) |
| v3 | 显式排除「整本书翻译/校对/字段提取」「少数接口字段命名（即使排先后）」 | **51/51** | **51/51** | 无 |

### 5.3 最终复跑（写回后，从 SKILL.md 抽取的 description，sha `b3df1c…`）

- **trigger 51/51、not 51/51、failed=[]**（wall 219.5s；510/510 全解析；aborted=None；outstanding=0）。
- 逐类全部 100%（含：大而单闭合-批量机械 3/3、整篇文档 3/3、紧急止血 4/4、伪规划陷阱-机械 8/8、查询整理 7/7）。

## 六、指纹（body 改前=改后）

| 项 | 改前 | 改后 |
|---|---|---|
| 文件 SHA256 | `abe00d84f1d789294c5f19aad7f847a1b22551bed0db19233c5e22b8686c3253` | `04b71c524bf191614506d294563f8a88099a010655d7439a33fd4f092d4bff33` |
| body SHA256（第 4 行起，`\n` 切分 `[3:]`） | `e3a83fcba5a61470d31d959fd4f463848ca225fd716fdb5d0da2be91d80f77e9` | **同左（未变）** |
| description SHA256 | `97236ce7753e498e59719eee50a4b21afa1ff44513a8b8c6e92169dfcf65a5e3` | `b3df1c982cde581ba7dac1eb414169225a9d5570e83dc8aaab8edf4f9bcc6b52` |

- 调优前 description：`runs/baseline_description.txt`（242 字）。
- 调优后 description：`runs/final_description.txt`（427 字，与 SKILL.md 第 3 行逐字一致）。

调优后 description 全文：

```
当一项任务需要跨多个检查点持续推进、涉及多分支/并行/委派/共享写面编排、需要跨团队或多来源对齐与交叉核对、或触及不可逆与高成本操作、或需要设计规范/制度/流程时，先调用这个 Skill 把任务从「直接开做」拉进规划态——按规划五问与九步程序产出四锚点（定形/结构/执行/证据）到 .eureka/specs/<task>/，并以分级 L0-L2 防止流程膨胀。它的召回动机不是「写一堆规划文档」，而是「在动手前把闭包单元、冲突面、证据与回退点摊平，使规划产物可被独立审查与跨断面接续」。只要任务本质上仍是单闭合、可逆、无共享面的 L0 小任务——例如单条命令、单文件小改、一行热修、紧急止血这类单动作处理、简单查询/翻译/计算/格式转换、单点或少数几个接口字段的核对/命名/改名（即使要排先后），以及只是把同一文本/常量/路径/命名规则机械地替换、删除或复制到多个文件/服务/环境、整篇文档或整本书的翻译/校对/字段提取（即使数量很多）——都不要调用。
```

## 七、时间墙 / 资源实际值

| 运行 | wall | 结果 | 备注 |
|---|---:|---|---|
| 基线 v3（max_tokens=2048） | 239.6s | 49+40 | 适配器 PASS |
| cand v1 | 228.6s | 51+49 | PASS |
| cand v2 | 222.4s | 51+49 | PASS |
| cand v3 | 218.9s | 51+51 | PASS |
| final（写回后） | 219.5s | 51+51 | PASS |

- 均在 ≤300s 整轮墙内；并发 5；单请求 30s read；stall 30s；psutil fail-closed；RSS/avail 未越阈；finally 清理。
- 早期 max_tokens=300/1024 的批次因截断/2 次未解析不作为有效结果（已保留 ckpt 但未采信）。

## 八、越界与合规自报

- **只改第 3 行 description**：是。body 一字未动（body SHA 改前=改后）。
- **写面**：`.eureka/skills/kongming-spec-forge/SKILL.md` 第 3 行 + `test_reports/kongming_recall_20261104/**`。
- **未改** body、gn004、`.opencode`/`.trae`/public/cherry/opencode；**未 git、未启 dev**；**未打印 key**（全程 `key=***`）。
- **三值诚实**：未把超时/空结果写成通过；早期未解析批次已明确标注不采信。

## 九、残余风险

- **模型非严格确定性**：temp=0 下仍观察到候选边界的 1/5 偶发（v2 的 N14-1/Q6）；v3 与最终复跑均 5/5/0/5 全过，但边界样例存在轻微方差。
- **用例设计性偏斜**：not 侧含 8 例数据单闭合 + 15 例伪规划陷阱（保守上界），已在 GN-004 SOFT 登记；逐类报告已分列。
- **max_tokens=2048** 为固定口径；若更换模型/版本，需重新标定。
