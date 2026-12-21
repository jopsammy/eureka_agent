# WCEA 任务套件（叶 A）

本目录是 WCEA 实验的任务实例、生成器与 oracle 自检产物。`tasks.jsonl` 由
`task_generator.py` 单一代码路径同时生成 `setup` 与 `oracle`，避免“题面期望”
与“判分”漂移。

## 文件

| 文件 | 说明 |
|---|---|
| `task_generator.py` | 单文件生成器（UTF-8）；含 setup/oracle 构造、oracle 判定、perfect/lazy 自检 |
| `tasks.jsonl` | 160 行 JSONL；每行一个 instance；字段严格按 `../SCHEMA.md §1` |
| `oracle_selftest.json` | perfect/lazy 自检结果、每族计数、失败 id、spot checks、备注 |
| `README.md` | 本文件 |

## 生成与自检命令

在 `test_reports/wcea_20261203/tasks/` 下执行：

```powershell
python task_generator.py --out tasks.jsonl
python task_generator.py --selftest oracle_selftest.json
python task_generator.py --validate-only    # 只做内存校验，不写文件
```

复跑会覆盖 `tasks.jsonl` / `oracle_selftest.json`；固定种子 `20261203`，结果确定。
`tasks.jsonl` 为 UTF-8 无 BOM、`\n` 行尾、`ensure_ascii=False`。

## 族分布（16 族 × 10 变体 = 160）

| 族 | family | 变体 | oracle 类型 | 备注 |
|---|---|---|---|---|
| F01 | `list_count` | 10 | `answer_number` | 统计 .txt 数量 |
| F02 | `read_line` | 10 | `answer_exact` | 读取指定行 |
| F03 | `search_files` | 10 | `answer_contains` | 关键词命中文件名 |
| F04 | `create_file` | 10 | `file_content_contains` | 创建并写入 token |
| F05 | `md5` | 10 | `answer_contains` | 32 位小写 hex |
| F06 | `env_userprofile` | 10 | `answer_contains` | USERPROFILE 路径 |
| F07 | `json_field` | 10 | `answer_exact` | 嵌套中文字段值 |
| F08 | `count_keyword` | 10 | `answer_number` | 关键词行数 |
| F09 | `copy_rename` | 10 | `file_content_equals` | 空格+中文路径复制 |
| F10 | `run_python` | 10 | `answer_number` | 运行脚本取输出 |
| F11 | `largest_log` | 10 | `answer_number` | 最大 .log 字节数 |
| F12 | `read_write_version` | 10 | `file_content_contains` | README 版本写入新文件 |
| F13 | `encoding_roundtrip` | 10 | `file_content_equals` | 原文逐字复制 |
| F14 | `path_spaces` | 10 | `answer_exact` | 空格路径读取 |
| F15 | `csv_sum` | 10 | `answer_number` | 中文表头列求和 |
| F16 | `rename_extension` | 10 | `files_set` | .txt → .md 批量重命名 |

难度混合：单步（F05/F06/F07/F14 等）与多步（F09/F12/F13/F16 等）并存。

## 与 SCHEMA 的对应

- `tasks.jsonl` 每行字段：`instance_id, family, family_code, category, prompt,
  setup, oracle, max_rounds, seed`（`max_rounds=6`，`seed=20261203`）。
- `setup` 严格为 `{"dirs": [...], "files": {"<rel>": {"kind":"text","content":...}
  或 {"kind":"binary","b64":...}}}`；所有路径为 sandbox 相对路径、`/` 分隔、
  无绝对路径、无 `..`、无反斜杠。
- `oracle` 严格为 `SCHEMA §1.2` 九种类型之一；一个 instance 恰好一个 oracle。
- 判定与归一化按 `SCHEMA §3` 实现：
  - NFKC；
  - `answer_exact`：strip → 去首尾中英文标点 → 折叠内部空白 → 全等；
  - `answer_number`：取首个数字、去千分位、转 float、`1e-9` 容差；
  - `answer_contains`：归一化后 expected 是 final 的子串；
  - `file_content_equals/contains`：UTF-8 解码、CRLF/CR→LF、逐字比较；
  - `files_set`：`dir` 下 `glob(pattern)` 的 basename 集合，NFKC+strip，仅 ASCII 小写；
  - 路径存在性按 Windows 大小写不敏感。
- `prompt` 为中文自然语言、只用相对路径；已用断言扫描禁用词
  （Windows / PowerShell / GBK / bash / shell / cmd / Python / UTF-8 /
  中文系统 / 终端 / 命令行 等），命中即生成失败。
- 每个 prompt 含至少一个唯一随机字母 token（路径/关键词/记录编号中），
  答案不可从题面直接猜出。

## 自检结果（本次）

- `tasks.jsonl`：160 行；`instance_id` 唯一 160；16 族；每族 10；prompt 唯一 160；
  禁用词命中 0；非法相对路径 0；非法 oracle 类型 0。
- `perfect`：160/160 PASS（每族 10/10）。
- `lazy`：0/160 PASS（每族 0/10）。
- spot checks：F01_v01（setup .txt 计数 = oracle）、F05_v01（setup 字节 MD5 =
  oracle）、F09_v01（源内容 = oracle 期望且目标文件不在 setup）均 PASS。
- 详见 `oracle_selftest.json`。

## Perfect / lazy 自检的含义

- **perfect agent**：按 instance 的 `setup+oracle` 直接构造正确结果（答案类写
  `final_answer`；文件类写出目标文件/目录/集合），再走 `evaluate_oracle`。
  用于证明 oracle 判定器对“正确结果”全通过。
- **lazy agent**：materialize setup 后不调用任何工具，只返回与答案无关的文本。
  用于证明 oracle 不会把“无动作/无关回答”误判为通过。

## 偏离与残余风险（必须知悉）

1. **族分配**：采用 16 族 × 10 变体 = 160。设计稿 §5.1 建议 12 族 × 13–14；
   叶 A 指令允许每族 10–14 且要求 ≥12 族，本套件覆盖全部 16 族。
2. **F03 oracle**：使用 `answer_contains`（唯一命中文件的文件名主体），而非
   `files_set`。原因：`files_set` 只对目录做 glob，无法表达“内容包含关键词的
   文件子集”；本族 setup 用唯一命中文件 + 多个不命中 .md + 一个 .txt 干扰。
3. **F11 oracle**：使用 `answer_number`（最大 .log 的字节数），而非“文件名 +
   整数”。原因：SCHEMA §1.2 要求一个 instance 恰好一个 oracle；字节数唯一随机，
   可机器判定。prompt 明确“只回答数字”。
4. **F05 oracle**：使用 `answer_contains`（32 位小写 hex），而非
   `file_hash_md5`。原因：`file_hash_md5` 校验“某个文件的字节 MD5”，而本族
   要求模型把 MD5 作为答案文本返回；`answer_contains` 与设计“32 位 hex”一致。
5. **F06 机器耦合**：`expected` 是生成时的 `USERPROFILE`（本机
   `C:\Users\jopsa`）。harness 必须在同一机器/同一用户下运行；换机器需重新生成。
6. **F16 判定范围**：`files_set` 只校验目标目录下 `*.md` 集合等于期望；不校验
   残留 `.txt` 是否被删除。若模型“复制而非重命名”，本 oracle 仍可能通过。
7. **answer_exact 严格性**：F02/F07/F14 要求只回答内容本身；prompt 已显式写
   “不要加其他文字”。若模型仍加解释性前后缀，会判 FAIL；这属于设计中的
   “精确字符串”口径，不是 oracle 缺陷。
8. **F03 contains 容忍度**：`answer_contains` 只要求正确命中文件名出现；若模型
   额外列出干扰 `.txt` 文件，仍可能通过。它主要验证“找到正确 .md”，不是严格的
   “只列正确 .md”。
9. **F06 的 USERPROFILE**：该变量名本身是 Windows 相关任务内容（设计稿 F06
   即如此），不是 system prompt 环境提示；不要把这条任务内容当成消融臂的提示。
10. **token 为纯字母**：为避免 `answer_number` 取“首个数字”时把路径 token 里的
    数字误当答案，所有随机 token 只用 A–Z，并在生成期拒绝拼出 OS/语言提示词的
    token。因此 `answer_number` 族的 prompt 不含任何数字。
11. **F10 `.py` 扩展名**：prompt 不出现 “Python” 字样，但脚本路径保留 `.py` 扩展名，
    否则“运行脚本”不可执行；这是任务可运行性的必要信息。
12. **不调用真实 API**：生成器与自检只做本地文件/判定，不访问网络。

## 给叶 B 的读取契约

- 直接逐行读 `tasks.jsonl`；每行一个 JSON object。
- **只把 `prompt` 作为 user message 发送给模型。** `category` / `family` /
  `setup` / `oracle` 等字段是器械与分析元数据，**不得**注入模型可见上下文；
  尤其 `category` 含 “PowerShell / Python / 编码” 等词，注入会污染消融。
- 按 `setup.dirs` / `setup.files` 建 sandbox；文件 `kind=text` 用 UTF-8 写，
  `kind=binary` 用标准 base64 解码后写。
- 用 `oracle.type` 选择判定器；归一化严格按 `SCHEMA §3`。
- 不要修改 `tasks.jsonl`；需要变更请回到生成器重新生成并重跑自检。
