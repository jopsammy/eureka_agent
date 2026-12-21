# RESULT · 架构契约工具面口径修正（architecture_contract@1 → 1.1.1）

- 任务：修正 `contracts/architecture_contract@1.{json,md}` 与实现不一致的工具面 / 默认模型口径
- 日期：2026-11-30
- 变更档：`.trae/documents/20261129_模块i_架构契约工具面口径修正.md`

## 一、改前 / 改后 diff 摘要

### JSON `a1_increments.model_execution_plane`

| 字段 | 改前 | 改后 |
|---|---|---|
| `version`（顶层） | `1.1.0` | `1.1.1` |
| `provider.default_model` | `deepseek-v4-pro` | `deepseek-flash` |
| `tool_whitelist.allowed` | `["f701_echo"]` | `["f701_echo","task","bash","read","write","governance_submit","skill","grep","glob","list","websearch","webfetch","attach_file"]` |
| `tool_whitelist.denied` | `["shell","文件读写","网络","任意其他工具名"]` | `["public/ 写入（非 Geass）","任意未登记工具名"]` |
| `tool_whitelist.denied_semantics` | 仅 tool_not_allowed | 未登记名 → tool_not_allowed；public/ 非 Geass → write 工具层拒绝 |
| `tool_whitelist.bash_is_open_shell`（新增） | — | `true` |
| `tool_whitelist.public_protection`（新增） | — | `"write 工具层拒绝非 Geass 写 public/（工具层，不是 OS 只读；bash 全开）"` |
| `tool_whitelist.tool_loop_bound`（新增） | — | `"无硬上限（DEFAULT_MAX_TOOL_ROUNDS=None）"` |
| `tool_loop_bound`（顶层） | `"最多 1 个 tool 轮 + 1 次最终调用（单 turn 最多 2 次 provider 调用）"` | `"无硬上限（DEFAULT_MAX_TOOL_ROUNDS=None）"` |
| `turn_flow[3]` | `仅执行白名单 f701_echo → … 再调用一次 provider` | `执行白名单工具集（13 个）→ … 继续调用 provider（无硬轮次上限…）` |
| `out_of_scope_for_a1`「多轮 tool 循环（>1轮）」 | 无注记 | 加注记：实现已无硬上限，仅指 A1 时点 |

### MD 对应段落

| 位置 | 改前 | 改后 |
|---|---|---|
| 默认模型行 | `deepseek-v4-pro` | `deepseek-flash`（对齐 `model_runner.DEFAULT_MODEL`） |
| 单轮流程第 4 步 | `仅执行白名单 f701_echo → 再调用一次` | `执行白名单工具集（13）→ 继续调用（无硬轮次上限）` |
| 工具白名单段 | `仅 f701_echo；不接 shell/文件/网络；≤2 次 provider 调用` | `13 工具；bash 全开 shell；public 保护在 write 工具层；无轮次硬上限` |
| §十 | 无注记 | 加注记：多轮 tool 循环仅指 A1 时点 |

## 二、JSON 解析通过

```
> python -c "json.load(open(..., encoding='utf-8'))"
JSON_OK  version= 1.1.1
```

## 三、与 `ALLOWED_TOOL_NAMES` 逐项比对

来源：`session/builtin_tools.py:79-80`

```
impl     = ('f701_echo','task','bash','read','write','governance_submit','skill',
            'grep','glob','list','websearch','webfetch','attach_file')
contract = ('f701_echo','task','bash','read','write','governance_submit','skill',
            'grep','glob','list','websearch','webfetch','attach_file')
MATCH    = True
```

## 四、其他实现一致性核对

| 契约口径 | 实现依据 | 结论 |
|---|---|---|
| `default_model = deepseek-flash` | `model_runner.py:41 DEFAULT_MODEL="deepseek-flash"` | 一致 |
| 无 tool 轮次硬上限 | `execution.py:158 DEFAULT_MAX_TOOL_ROUNDS=None`（`DEFAULT_MAX_MODEL_CALLS=None`） | 一致 |
| bash 全开 shell | `builtin_tools.py` `subprocess.Popen(..., shell=True)`（OS shell，无命令白名单） | 一致 |
| public/ 保护在 write 工具层（非 OS 只读） | `builtin_tools.py` write 分支 `public_write_denied` → 拒绝 + 引导 Geass(s0601) | 一致 |

## 五、残余

- `contracts/architecture_contract@0.json`（A0 历史基线）：按任务约束**未改动**。
- `public/schema/prokaryon/*` 公共契约权威：未动（走 s0601，非本任务面）。
