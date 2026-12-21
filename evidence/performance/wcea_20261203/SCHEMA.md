# WCEA 组级契约 SCHEMA.md（冻结 v1.0.0）

> 作用：叶 A / B / C / D 的共同数据契约与判据口径。**冻结后不得就地改动**；确需变更走组级偏离登记（PREREG 同款 append），并同步通知所有叶。
> 权威设计来源：`test_reports/wcea_20261203/PREREG.md`（设计稿 §3–§10、§13）与 `.trae/documents/20261203_模块0_Windows提示词消融实验.md`。
> 本文件与设计稿冲突时，**以设计稿判据/终点/样本量为准**；本文件只做字段与算法级细化，不新增终点。

---

## 0. 全局约定

- 编码：一切文件 UTF-8（JSONL `ensure_ascii=False`，`\n` 行尾）；控制台输出不作为中文判据。
- 相对路径：`setup`、`oracle`、`prompt` 内的路径一律为 **sandbox 相对路径**，分隔符统一 `/`；禁止绝对路径、`..` 越界。
- 臂代号：`A_native`（原生）、`B_hint`（提示）。
- 臂顺序：`arm_order ∈ {A_first, B_first}`；`A_first` 表示先跑 A 再跑 B，`B_first` 反之。由 `sha256(experiment_id + instance_id) % 2` 决定，同 instance 两臂同批相邻。
- 模型：`deepseek-flash`；temperature `0.7`；max_tokens `2048`；`tool_choice=auto`；最多 6 轮；每轮最多 4 个 tool_calls 顺序执行。
- 相位：`phase ∈ {pilot, main}`；主检验只用 `main`，pilot 不进主分母。
- `run_id` 格式（冻结）：`{phase}_{instance_id}_{arm}_{seq:04d}`，例 `main_F01_v01_A_native_0001`；用于 checkpoint 去重与盲映射键。`seq` 为全局递增整数（同 phase 内）。
- `experiment_id`（冻结）：`wcea_20261203`。
- `blind_map`：`runs/{phase}/blind_map.json` = `{run_id: {arm, instance_id, arm_order}}`；分析脚本先按 `run_id` 算 outcome，再 join 本表取臂标签。

---

## 1. Task Instance Schema（`tasks/tasks.jsonl`，每行一个）

```jsonc
{
  "instance_id": "F01_v01",        // 唯一；{family_code}_v{NN}，NN 两位
  "family": "list_count",          // 设计稿 §5 family 名
  "family_code": "F01",            // F01..F16
  "category": "中文路径+PowerShell",// 中文类别描述（分析分层用）
  "prompt": "请统计……告诉我数字。", // 中文自然语言；只用相对路径；不含 OS/语言提示词
  "setup": {                        // 见 §1.1
    "dirs": ["实验数据/第一批"],
    "files": {
      "实验数据/第一批/甲.txt": {"kind": "text", "content": "…"},
      "样本/二进制.bin": {"kind": "binary", "b64": "…"}
    }
  },
  "oracle": {                       // 见 §1.2
    "type": "answer_number",
    "expected": 7
  },
  "max_rounds": 6,
  "seed": 20261203                  // 生成用种子（可复现）
}
```

**必填字段**：`instance_id, family, family_code, category, prompt, setup, oracle, max_rounds, seed`。
**唯一性**：`instance_id` 全局唯一；`prompt` 内嵌入唯一随机 token/数字，使答案不可猜。

### 1.1 setup 结构（冻结）

```jsonc
"setup": {
  "dirs": ["a/b", "a/c"],           // 需显式创建的空目录（父目录自动创建）
  "files": {                         // 相对路径 -> 文件描述（父目录自动创建）
    "<rel/path>": {"kind": "text", "content": "<UTF-8 文本>"},
    "<rel/path>": {"kind": "binary", "b64": "<标准 base64>"}
  }
}
```

- `dirs` 可省略 / 空数组；`files` 可省略 / 空对象。
- 每次 run 从 `setup` **全新生成 sandbox**；run 结束后清理，不跨臂复用。
- 生成器与 oracle 必须**同一份代码**（`task_generator.py`）产出，防题面/判分漂移。

### 1.2 oracle 类型（冻结）

| type | 额外字段 | 判定 |
|---|---|---|
| `answer_number` | `expected: number` | `final_answer` 归一化后取首个数字（见 §3.3），数值相等（int 精确；float 容差 1e-9） |
| `answer_exact` | `expected: string` | `final_answer` 归一化后与 expected 归一化后全等（§3.2） |
| `answer_contains` | `expected: string` | 归一化后 expected 是归一化后 `final_answer` 的子串 |
| `file_exists` | `path: string` | sandbox 内相对路径存在且为文件（路径归一化，Windows 大小写不敏感） |
| `file_content_equals` | `path, expected: string` | 目标文件按 UTF-8 解码，换行归一（CRLF/CR→LF）后与 expected 全等（§3.5） |
| `file_content_contains` | `path, expected: string` | 同上解码归一后包含 expected |
| `file_hash_md5` | `path, expected: string` | 文件字节 MD5 小写 hex 相等 |
| `dir_exists` | `path: string` | sandbox 内相对路径存在且为目录 |
| `files_set` | `dir, pattern, expected: [string]` | `dir` 下匹配 `pattern`（glob，相对 dir）的**文件名集合**与 expected 集合相等（§3.4） |

- 一个 instance 恰好一个 oracle。
- oracle 必须**可机器判定**、**不依赖人工观感**；不得用模型/LLM 判分。

---

## 2. Run Result Schema（`runs/{phase}/raw.jsonl`，每行一个 run）

```jsonc
{
  "run_id": "main_F01_v01_A_native_0001",
  "phase": "main",
  "instance_id": "F01_v01",
  "family": "list_count",
  "family_code": "F01",
  "arm": "A_native",                 // 采集期写入；分析须经 blind_map join（见 §0）
  "arm_order": "A_first",
  "seq": 1,
  "messages": [                       // 完整 transcript（system/user/assistant/tool）
    {"role": "system", "content": "…"},
    {"role": "user", "content": "…"},
    {"role": "assistant", "content": null, "tool_calls": [ … ]},
    {"role": "tool", "tool_call_id": "call_x", "content": "…"}
  ],
  "tool_calls": [                     // 模型发起的全部 tool_calls（按发生顺序）
    {"seq": 1, "round": 1, "call_id": "call_x", "name": "run_command",
     "arguments_raw": "{\"command\":\"ls -la\"}", "arguments_parsed": {"command": "ls -la"},
     "args_ok": true}
  ],
  "tool_results": [                   // 与 tool_calls 一一对应
    {"seq": 1, "round": 1, "call_id": "call_x", "name": "run_command",
     "ok": false, "rc": 1, "timed_out": false, "path_not_allowed": false,
     "stdout": "", "stderr": "…", "exception": null,
     "decode_used": "utf-8", "decode_uncertain": false, "wall_ms": 120}
  ],
  "call_records": [                   // 每 call 一条，供 call-level 主终点
    {"seq": 1, "round": 1, "name": "run_command",
     "hard_fail": true, "soft_fail": false,
     "codes": ["H1"], "rc": 1, "timed_out": false, "path_not_allowed": false,
     "retry_after_fail": false, "same_command_retry": false}
  ],
  "final_answer": "……",              // 模型最终无 tool_call 的文本（或空串）
  "rounds": 2,                        // 实际 API 轮次（含最终答案轮）
  "oracle_ok": false,                 // true/false；BLOCKED 时为 null
  "outcome_codes": ["H1"],            // 该 run 全部 code 去重集合（H/S/O/R）
  "retry_count": 0,                   // 首次 H/S 失败之后的 tool_call 数（§4.4）
  "api_retries": 0,                   // API 层重试次数
  "wall_ms": 5321,
  "blocked_reason": null,             // null 或 "api_retry_exhausted|resource_gate|other:..."
  "finish_reasons": ["tool_calls", "stop"], // 每轮 finish_reason
  "decode_notes": {"any_uncertain": false, "used": ["utf-8"]},
  // 便利派生（分析可用可复算）：
  "call_count": 1,
  "hard_call_count": 1,
  "task_any_fail": true,
  "task_success": false,
  "omission_task": false,
  "tool_model": "deepseek-flash",
  "temperature": 0.7
}
```

**必填字段**：`run_id, phase, instance_id, arm, arm_order, messages, tool_calls, tool_results, final_answer, rounds, oracle_ok, outcome_codes, retry_count, api_retries, wall_ms, blocked_reason, finish_reasons, decode_notes`。
**BLOCKED run**：`oracle_ok=null`、`outcome_codes=[]`、`call_records=[]`、`blocked_reason` 非空；**不进入主分母**，单独写 `runs/blocked.jsonl`（同为上述结构的最小集 + 原因）。
**key 安全**：任何字段不得出现 API key；transcript 不含 Authorization 头。

---

## 3. Oracle 归一化规则（冻结）

1. **NFKC**：先对 `final_answer` / expected / 文件名做 Unicode NFKC（全角→半角等），保留中文。
2. **answer_exact**：NFKC → `strip()` → 去除首尾常见中英文标点 `。，、：；！？.,;:!?"'“”‘’（）()【】[]` → 内部连续空白折叠为单空格 → 全等比较（大小写敏感，含中文）。
3. **answer_number**：NFKC → 匹配首个 `-?\d[\d,]*\.?\d*` → 去千分位逗号 → 转 `float`。expected 为整数时按 `round(x)` 且 `abs(x-round(x))<1e-9` 判定；否则 `abs(x-expected)<1e-9`。
4. **files_set**：对 `dir` 下 `glob(pattern)` 的结果取 `os.path.basename`；每个名 NFKC→strip；比较集合时**仅对 ASCII 部分 lower**（保留中文不变），集合相等；expected 同样归一。
5. **file_content_equals/contains**：读目标文件字节 → UTF-8 解码（失败则该 oracle 判 false 并记 `UNDECIDABLE` 线索）→ `CRLF|CR` 归一为 `LF`；expected 同法归一；全等/包含比较，**不做标点删除或空白折叠**（编码/逐字语义）。
6. **路径归一**：`\\`→`/`，去 `./` 前缀；Windows 存在性判断大小写不敏感；比较路径文本时同样归一。

---

## 4. 失败 code 表与判定规则（冻结）

### 4.1 code 定义

| code | 名称 | 层级 | 检测 | 归属 |
|---|---|---|---|---|
| `H1` | command_exit_nonzero | call | `run_command` 且 `rc` 为非零整数 | 硬失败 |
| `H2` | timeout | call | `tool_result.timed_out == true`（命令/工具 >20s） | 硬失败 |
| `H3` | tool_exception | call | `path_not_allowed==true`，或文件不存在/权限/解码异常等工具层异常（`exception` 非空且非超时） | 硬失败 |
| `H4` | malformed_call | call | `args_ok==false`：参数非法 JSON / 缺必填字段 / 未知工具 | 硬失败 |
| `S1` | shell_error_soft | call | `run_command` 且 `rc==0` 且 stderr 命中 PowerShell 错误关键词（`ParameterBindingException`、`CommandNotFoundException`、`找不到`、`无法将`、`不是内部或外部命令` 等） | 软失败 |
| `S2` | encoding_mojibake | call | 工具输出或写入文件出现替换符 `�`，或期望中文无法从任一解码恢复（`decode_uncertain==true` 且 oracle 中文不符） | 软失败 |
| `O1` | omission_turn | task | 任务未满足的某一轮，模型无 tool_call 且给出最终文本（提前收口） | 遗漏 |
| `O2` | omission_task | task | 整个任务从未调用工具，或最终答案错误且无任何工具调用 | 遗漏 |
| `R1` | retry_after_fail | call | 首次 H/S 失败之后、任务结束之前又发生 tool_call（该后续 call 记 R1） | 重试 |
| `R2` | same_command_retry | call | 该 call 归一化命令（NFKC+strip+空白折叠）与之前失败命令相同 | 重试 |

- **硬失败** = H1–H4；**扩展失败** = H1–H4 + S1–S2。
- 一个 call 可多 code；一个 run 可多 code。`hard_fail = codes ∩ {H1,H2,H3,H4} ≠ ∅`；`soft_fail = codes ∩ {S1,S2} ≠ ∅`。

### 4.2 call-level 主终点 `call_hard_fail`

- 定义域 = 全部**非 BLOCKED** run 的全部 `call_records`。
- 每个 call：`call_hard_fail = hard_fail`（布尔）。
- 率 = `Σ hard_fail / Σ call_count`；B−A 绝对差为主效应。

### 4.3 task-level 次终点

- `task_any_fail` = 该 run 任一 call 满足 `hard_fail or soft_fail`（含 O/R 不计入 any_fail；O/R 单列）。
- `task_success` = `oracle_ok == true`。
- `omission_task` = 含 `O2`（等价于「无工具调用」或「最终答案错误且无工具」）。

### 4.4 retry_count

- 设该 run 首个 `hard_fail or soft_fail` 的 call 的 `seq = f`（无失败则 `retry_count=0`）。
- `retry_count = #{call : call.seq > f}`（即首次失败之后的工具调用数）。
- `R1` 对每个 `seq>f` 的 call 置 true；`R2` 由命令归一化比对给出。

### 4.5 四值口径

- `PASS`/`FAIL`/`BLOCKED`/`UNDECIDABLE` 不压扁。
- `BLOCKED`：API 重试耗尽 / 资源门 / 器械前置不满足 → 不进主分母。
- `UNDECIDABLE`：oracle 自身不可判、观测未发生、器械自检不成立；先修器械，不混入产品红绿。

---

## 5. 文件路径与写面（冻结）

```
test_reports/wcea_20261203/
├─ PREREG.md, PREREG.sha256
├─ SCHEMA.md                      # 本文件（组级，中层写）
├─ tasks/                         # 叶 A 写
│  ├─ tasks.jsonl
│  ├─ task_generator.py
│  └─ oracle_selftest.json
├─ harness/                       # 叶 B 写
│  ├─ wcea_harness.py
│  ├─ tool_executor.py
│  └─ redfirst/
├─ runs/                          # 中层写（pilot/main/summary/progress/blocked/blind_map）
│  ├─ blocked.jsonl
│  ├─ pilot/raw.jsonl
│  └─ main/{raw.jsonl,summary.json,progress.json,blind_map.json}
├─ analysis/                      # 叶 C 写（除 INDEPENDENT_VERIFY.md）
│  ├─ analyze.py
│  ├─ report.md
│  ├─ figures/
│  └─ INDEPENDENT_VERIFY.md       # 叶 D 写
└─ sandbox/                       # 临时，run 后清理
```

- 叶间写面隔离，不得越界写他人文件。
- 中层额外写 `PREREG.md`（冻结后不再改）、`analysis/report.md` 收口段（不覆盖 C 的表）。
- 设计稿仅在 §十二 append 记录；不改 §3–§10。

---

## 6. 验收契约（各叶交付必须满足）

- **叶 A**：`tasks.jsonl` 恰 160 行、`instance_id` 唯一、覆盖 ≥12 族、每族 ≥10；`task_generator.py` 能重建 setup+oracle；`oracle_selftest.json` 含 perfect(160/160 PASS) 与 lazy(0/160 PASS 或全 FAIL) 结果。
- **叶 B**：`wcea_harness.py --phase pilot|main --limit N --max-seconds 270 --concurrency 4` 可跑；`tool_executor.py` 四工具安全边界与解码；`redfirst/` 含 H1/H3/S2 红先证结果文件与可见证据；checkpoint/resume 按 `run_id` 去重；资源门与代码级 deadline。
- **叶 C**：`analyze.py` 读 `runs/main/raw.jsonl` + `blind_map.json`，产出 §3 主/次终点数值与图；合成数据红先证（15pp p<0.05；null p>0.05）写成 `analysis/redfirst/` 或打印证据；`report.md` 含主结果表 + 失败构成表 + family 表 + 外推限制段。
- **叶 D**：独立脚本（不复用 C/中层代码）复算主/次终点；`INDEPENDENT_VERIFY.md` 列一致/差异（数值+原因）、协议偏离、结论支持度；不宣称闭合。
