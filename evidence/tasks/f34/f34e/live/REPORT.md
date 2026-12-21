# F34-E 真实 MDLT（子终止 → 父 task 结果）· 2026-10-21

> 目的：用真实 eureka 会话 + 真实 `task` 子代理 + 真实静默 bash，验证 C-5 统一模型的最小真实链：
> **判卡死 → 终止子 → 父级收到 task 结果**。
> 边界：本轮 `--no-repacing`（根起搏单独验证）；主进程优先动作 = C-2-B 待接。

## 一、会话与配置

| 项 | 值 |
|---|---|
| root | `ses_ea170f619ffe5ZTSkZ9okqyih2` |
| child | `ses_ea170d981ffe20Ju8wEnldOhSo` |
| guard pid | 23928 |
| kernel | `http://127.0.0.1:4096`（lease 解析） |
| window / grace / tick / confirm | 15000 / 5000 / 1000 / 5000 ms |
| root repacing | `disabled_by_config`（本轮范围外） |
| 命令 | `f34_eureka_guard.py --scope-directory D:\eureka_agent ... --no-repacing` |

## 二、真实链

1. root 经 task 工具委派 `general` 子代理；
2. child 调用 bash：`python -c "import time; time.sleep(300)"`，timeout 600000；
3. guard 播种后 15s 窗口无活动，判 `suspected_hang`；
4. `POST /session/<child>/terminate` `mode=subtree` 被接受，`/session/status` 确认 idle；
5. child 的 bash part 变为 `error`，`cancelReason.reason=hung`、`source=arbiter`、`silenceMs=16288`；
6. parent 的 task part 收到同一 `cancelReason`（`deliveredToParent=true`，`deliveryDetail="parent task part carries cancelReason"`）；
7. 父模型自动继续（生成 retry task），随后本轮测试用 root `terminate` 清理（root cancelReason 为清理，不属于 MDLT 判决）。

## 三、机判（可复算）

命令：

```powershell
python test_reports/f34/f34e/live/verify_live.py
```

结果文件：`verify.json` / `verify.out.txt`；全部断言 true：

| 断言 | 结果 |
|---|---|
| child tool part 观测到 | true（1） |
| parent task part 观测到 | true（2） |
| child cancelReason 存在 | true |
| parent cancelReason 存在 | true |
| parent_notification.delivered | true |
| arbitration terminate confirmed | true（2 条 arbitration：terminate + notify_parent） |
| 总判 | **ok=true** |

关键证据：

- `events.jsonl`：`subagent.arbitration`（action=terminate，result.confirmed=true，state=idle，attempts=1，silenceMs=16288）+ `parent_notification`（delivered=true）+ `n7_audit`。
- child tool：`status=error`，`error="Tool execution aborted"`，`metadata.cancelReason.reason=hung`。
- parent task：`status=error`，`error="child session ... terminated: suspected hang"`，`metadata.cancelReason` 同源。

## 四、401 根因（已定位并修复）

- 根因不在 API/key 本身：`~/.config/opencode/opencode.json` 的 `Cherry-deepseek.options.apiKey` 带**前导空格**（36 字符；文件 key 为 35 字符）。
- 直接请求使用无空格 key → 200；核 provider 使用带空格 key → 401 `Authentication Fails ... invalid`。
- 修复：trim 后写回 config（备份 `opencode.json.bak_before_keytrim_20261021`）→ `POST /config/reload` 200 → 真实 eureka 会话返回 `EUREKA-4096`。
- 结论：此前 401 = **配置值污染**，不是 key 失效/网络/端点问题；不再把 401 当结构性阻塞。

## 五、未闭合（不冒充）

1. **根起搏真实路径**：本轮 `--no-repacing`；F34-E fake E-d/E-h 已覆盖根严格 3 窗 + 桥续跑，但真实根需另案（父仍在 in-flight 时不满足 root strict）。
2. **主进程优先动作（C-2-B）**：guard 当前直接走核 `terminate`；Cherry 主进程 `terminateClusterNode` / `stopGovernanceChild` 优先路径未接。
3. **完美重投 / 前缀缓存**：仅内注续跑，事件 `perfectReplay=false`。
4. **父 busy 时 fallback 语义**：本轮父收到 task 结果，未触发 fallback；fallback 仍由 fake E-g/E-g2 覆盖。

## 六、结论

**F34-E 真实子链 MDLT = 通过（T1/T2 最小真实链）**；根起搏与主进程优先仍按未闭合项推进。
