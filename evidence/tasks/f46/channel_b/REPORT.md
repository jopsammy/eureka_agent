# f46 P5c · 通道 B capture 叶报告（FC9）

> 角色：f46 lead 拉起的 **P5c 通道 B capture 叶（general）**；不自闭合，完成后返回 f46 lead。
> 召回：本节点已显式加载并召回 `G0-zero-mask-meta-discipline-ritual`（Zero/lelouch），按「叶」执行。
> 边界：仅写 `test_reports/f46/channel_b/**`；未改产品代码、测试文件、conftest、.eureka、public/。

## 一、路径类型（明确记录）

**in-process 真实 prokaryon 路径（ExecutionService + ModelRunner + 本地 HTTP capture）**，不是纯 `build_system_text` 单测。

- `ExecutionService`（真实执行面：`create_session` → `prompt` → 真实发线程 `_run_turn_model_inner` → `build_system_text` 装配 system → `_model_chat`）；
- `ModelRunner`（真实 OpenAI 兼容调用器，`stream=False`，`base_url` 指向本地 HTTP capture server，`api_key="test-key"`）；
- 本地 HTTP capture server（`ThreadingHTTPServer` on `127.0.0.1:<临时端口>`）：记录实际 `POST /chat/completions` 请求体；
- 真实 `urllib` 网络往返：模型请求体确实经 socket 发出并被 capture server 接收。

未采用 HTTP 全栈 `server.py /api/session` 的原因：in-process 真实路径已覆盖 FC9 判据（真实装配 + 真实 provider 请求构造 + 真实网络发出 + 请求体 system 内容），且在本机时限内稳定可复算；全栈会引入端口/启动窗口噪声而收益不增加。此选择在案卷显式记录。

## 二、判据与结果（FC9）

| 项 | ON（`EUREKA_SYSTEM_HINT=on`） | OFF（`EUREKA_SYSTEM_HINT=off`） |
|---|---|---|
| 请求数（capture 收到） | 1 | 1 |
| `messages[0].role` | `system` | `system` |
| system content 长度 | 89639 | 89614 |
| 是否含环境提示 | **是** | **否** |
| terminal 到达 | 是 | 是 |

环境提示文本（实测，UTF-8）：`本系统属于 windows 系统，是中文系统。`

- ON system 尾部（逐字）：`...\n</available_skills>\n\n本系统属于 windows 系统，是中文系统。`
- OFF system 尾部（逐字）：`...\n</available_skills>`（无提示块）

判定：**PASS** — on 系统消息含环境提示、off 不含；capture 器械自检成立（两跑各收到 ≥1 请求）。

## 三、器械自检

- capture server 收到请求数：ON=1，OFF=1（均 ≥1，非伪造）。
- system 内容取自 capture server 实际收到的 `POST /chat/completions` 请求体 `messages[0]`，非本地重算。
- 模型/端点：`model="capture"`，`base_url="http://127.0.0.1:5378"`（该次运行临时端口）。

## 四、证据文件

- `test_reports/f46/channel_b/capture_on.json`（on：完整 system content / 是否含提示 / 请求数 / model / base_url / 时间戳）
- `test_reports/f46/channel_b/capture_off.json`（off 对照，同结构）
- `test_reports/f46/channel_b/capture_summary.json`（两跑汇总 + 逐项 checks + 资源读数）
- 采集脚本：`test_reports/f46/channel_b/capture_prokaryon_channel_b.py`
- 适配器证据（run-scoped）：`test_reports/f46/channel_b/run_20261203_161419/`
  - `summary.json`（聚合）、`f46-P5c-capture/result.json`（单案终态）、`f46-P5c-capture/case_result.json`（脚本四值判定）、`stdout.log`/`stderr.log`。
- 适配器 summary 路径：`test_reports/f46/channel_b/run_20261203_161419/summary.json`

## 五、正式执行记录（经适配器）

命令形态（代码级 deadline + 资源门由适配器与脚本双层承担）：

```
python test_reports/_harness/test_entry_adapter.py \
  --script D:\miniconda3\python.exe \
  --script-arg D:\eureka_agent\test_reports\f46\channel_b\capture_prokaryon_channel_b.py \
  --cwd D:\eureka_agent \
  --evidence-dir test_reports/f46/channel_b/run_20261203_161419 \
  --case-id f46-P5c-capture --case-timeout-s 120 --whole-timeout-s 120 --avail-floor-mb 6144
```

- 注：首跑用 `--whole-timeout-s 300` 被适配器以 `approval_required`（>120s 需人类授权）拦下 → 改用 `120/120`（本例实跑 ~1.1s）重跑，无超墙。
- 结果：`adapter_status=PASS`，`case_verdict=PASS`，`verdict_conflict=false`，`exit_code=0`。
- 资源：`avail` 前后 ≈12284→12229MB（≥6144MB）；child RSS max 46.1MB（≤1024MB）；`orphans=0`。

## 六、未闭合 / 偏离（如实）

- 本叶只证 FC9 的 system 注入/关闭二态在真实 prokaryon 请求体上成立；不覆盖检测矩阵（OS/语言各分支）、缓存失效（FC5）、启动日志（P4）——归其他叶/单测。
- 未跑 HTTP 全栈 `server.py /api/session`（理由见 §一，已记录为路径选择而非缺陷）。
- 本叶**不宣称整体闭合**；整体闭合由 f46 lead 汇总裁决。
