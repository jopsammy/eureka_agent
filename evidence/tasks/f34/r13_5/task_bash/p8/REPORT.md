# R13.5 叶 P8 证据索引：prokaryon 最小 task/bash 委派面

任务：补最小 `task` / `bash`，使 F34 single-tier 能产生 delegated child（人类裁 A）。
边界：仅 `modules/模块i_EurekaProkaryon/session/{builtin_tools,execution}.py` + 新测试 + 变更档；
不碰 `public/` / cherry / U0 / `r12_equiv3` / F701 `_freeze`；不重启共享面。

## 1. 红先证（改前 → 改后）

| 阶段 | 入口 | 结果 | 说明 |
|---|---|---|---|
| 改前 | `red_pre_fix/`（adapter PASS） | `RED_CONFIRMED` | R1 `ALLOWED_TOOL_NAMES=('f701_echo',)`；R2/R3 `task`/`bash` → `tool_not_allowed`；R4 签名无 `context` |
| 改后 | `red_post_fix/`（adapter FAIL） | `NOT_RED` | 四项红条件全部不再成立（`tool_context_missing` / 签名含 `context`） |

原始输出：
- `red_pre_fix/red_pre_fix/stdout.log`
- `red_post_fix/red_post_fix/stdout.log`

## 2. 绿（通道 A，F40 唯一入口）

| 用例集 | 证据目录 | 结果 |
|---|---|---|
| `session/test_task_bash.py` | `final_green/` | **18 passed** in 0.76s（`pytest_final_green.txt`） |
| session 全量回归 | `regress_final/` | **144 passed** in 13.77s（基线 126 + 新增 18；`pytest_final_regress.txt`） |
| 基线（改前） | `regress_baseline/` | 126 passed in 14.51s |

## 3. 变因对照（消融：execution.py 上下文传递是否承重）

| 阶段 | 证据 | 结果 |
|---|---|---|
| 去掉 `context=`（临时消融） | `ablation/` | 3 个 task 真链路用例转红：`task` → `tool_context_missing`（`pytest_ablation_nocontext.txt`） |
| 还原 | `green_restore/` | 18 passed |

结论：`execution.py` 的 `context={"service": self, "session": sess}` 是承重改动，不是装饰。

## 4. child / truth 事件面 / nonce 端到端证据

`evidence_child_final/`（脚本 `evidence_child_db_nonce.py`，落 `evidence_child_db_nonce.json`）：

```json
{
  "ok": true,
  "checks": {
    "parent_completed": true,
    "task_result_ok": true,
    "nonce_in_parent_task_text": true,
    "child_created_in_truth": true,
    "nonce_in_child_assistant_text": true,
    "child_terminal_completed": true,
    "metadata_parent_link": true
  },
  "parent_session_id": "ses_...",
  "child_session_id": "ses_...",
  "child_session_created": {"type": "session.created", "agent": "eureka", "seq": 0},
  "child_assistant_texts": ["", "OK-S-p8evid001"],
  "child_event_types": ["session.created", "message.user", "message.assistant", "tool.call",
                        "tool.result", "message.assistant", "part.text", "session.terminal"],
  "child_metadata": {"parent_session_id": "ses_...", "tool": "task",
                     "subagent_type": "general", "task_depth": 1, "description": "F02S-p8evid001"}
}
```

## 5. 判据与窗口标定

- `task` 轮询步进 0.05s（远小于 30s 单步墙）；总墙默认 `EUREKA_TASK_TIMEOUT_S=600`
  标定依据：child 需 `ping -n 120`（≈120s）+ 2~3 次模型调用（单次 provider 超时默认 60s，
  `model_runner.DEFAULT_TIMEOUT_S=60`）⇒ 最坏 ≈300s；×2 安全系数 = 600s。
- `bash` 默认墙 `N+30s`（N 为 ping 次数；30s 为该环境 ping 单包最坏 RTT 的保守余量）；
  测试用 `EUREKA_BASH_TIMEOUT_S=0.3` 短墙 + `ping -n 5`（≈4s），**不实际跑 120s**。
- `task_depth` 上限 2（root→child→grandchild；depth 3 拒绝），防递归失控。

## 6. 器械自检

- 红先证脚本改前 exit 0 / 改后 exit 1 → 判据有区分力（非恒真）。
- 消融前后同断言由红转绿 → 环境与断言本身可复现。
- `PY_COMPILE_OK`（三文件语法编译）。
- 全部命令经 F40 适配器（`test_reports/_harness/test_entry_adapter.py`），
  产物含 `result.json` / `time_wall.json` / `preflight.json` / `cmd.json` /
  `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json`。

## 7. 残余 / 风险

1. **工具意图词扩张**：`task` / `bash` 进入 `TOOL_SPECS` 后成为 `has_tool_intent` 的具名词
   （独立单词 `task` / `bash` 会命中）。门本身未变，但「含独立单词 task 的普通提示词」现在
   会向模型提供工具。缓解：工具执行仍需执行上下文；`bash`/`task` 各有严格白名单与 typed error。
   若需收紧，需改 `tool_intent.py`（本叶边界外）。
2. **child 生命周期**：父取消时 task 主动 `interrupt(child)`；父 SIGKILL 级丢失时 child 可能
   残留到自身模型超时（默认 60s 单次调用超时）后失败关闭，不会悬挂。
3. **`bash` 仅 loopback ping**：不是通用 shell；其他命令一律 `bash_not_allowed`（已在测试中钉死）。
4. **未做真实 provider live 复验**：本叶只做通道 A + 端到端内存 truth 面；F34 single-tier
   MDLT（真实 provider / 真实 bash 120s）由上层在合并后跑，属通道 B。
