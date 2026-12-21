# s0401 写前闸门记录（f25 · K6 落码 · 2026-11-03）

> 性质：写前闸门判定留痕。执行者 = f25 K6 落码叶（承接 V4 #3 K6，人类 2026-11-03 已裁）。
> 授权依据：人类 2026-11-03 裁决——① 按「审查对象」强制加载；② f25 只改 `words.md §6.1` 单段，`.eureka/agents/GN-004/prompt.md` 保留为投影并同步同段以保持逐字节一致（人类授权的一部分）；③ skill 保持无 description。

## 一、写面清单与场景归类

| 目标路径 | 动作 | 场景归类 | 判定 |
|---|---|---|---|
| `.trae/documents/AC核文件/words.md` §6.1（仅「点名加载（强制）」单段） | 定点替换单段 | **核心资产**（AC 核文件 / 运行期 `prompt_ref` 正本） | `ALLOWED`（**人类显式授权**单段改动；非 `public/`；非批量破坏性） |
| `.eureka/agents/GN-004/prompt.md` 同一段（L151） | 定点替换单段（同步投影） | **只读面例外**（§4.1.1 `.eureka/agents/**` 只读） | `ALLOWED`（**人类显式授权**——本段为保持 A/B 逐字节一致的同步改动，不扩写到其它段） |
| `test_reports/f25/w1/t2_words_before.md` / `t2_agents_gn004_prompt_before.md` / `t2_words_hash.json` / `s0401_gate_k6.md` | 新建备份与 hash/闸门记录 | 证据域（非核心资产） | `ALLOWED` |
| `test_reports/f25/v4_gap_list.md` | append | 证据域 | `ALLOWED` |
| `.trae/documents/20261103_模块0_f25_K6条件加载落码.md` | 新建 | 工程交接锚点（变更档） | `ALLOWED`（命名 + frontmatter + 四章 + 结果） |
| f25 `checklist.md` / `tasks.md` / `note.md` / `design/t2_*.md` + `s5-finalization/tasks.md` f25 行 | append / 单行状态更新 | 工程交接锚点 | `ALLOWED`（append-only；s5 tasks 仅 f25 单行） |

## 二、禁写面核对（全部未触）

| 禁写面 | 是否触碰 |
|---|---|
| `public/` | 否 |
| `opencode/` | 否 |
| `modules/` | 否 |
| `cherry-studio-v1.9/**` | 否 |
| 根 `AGENTS.md` / `.trae/rules/` / `.opencode/rules/` | 否 |
| `.eureka/skills/**`（`gn004-eurekaspec-review` 正文与 frontmatter） | 否（保持无 description） |
| `.eureka/agents/GN-004/prompt.md` 的 §6.1 以外段落 | 否（逐字节一致校验） |
| `.eureka/rules/**` | 否 |
| 他支线文件 | 否 |

## 三、格式校验

- 改动范围：两文件均**只替换 L151「点名加载（强制）」单段**；六原则 / 读取范围 / 输出协议 / 结论分级 / 三值一字不动。
- 改后校验：`SHA256(A) == SHA256(B)`，且 diff 仅该单行。
- 备份：`t2_words_before.md` / `t2_agents_gn004_prompt_before.md`，改前 SHA256 = `250055453C7F244B72EB49A9FC04AE8F5AC5C09F7D70CDA53A473DBD548A2176`。

## 四、闸门结论

- 判定：**`ALLOWED`**（两处写入均为**人类显式授权**的定点单段改动；授权不替代闸门——本记录即闸门留痕）。
- 三值：写前闸门 = `已闭合`。
- 回退：用 `t2_words_before.md` / `t2_agents_gn004_prompt_before.md` 整文件覆盖即可回到改前状态（320…= 改前 hash）。
