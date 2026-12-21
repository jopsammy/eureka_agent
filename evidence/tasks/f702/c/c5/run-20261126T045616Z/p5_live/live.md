# C5 LIVE 腿（m6）· 隔离核 + 专用桥 + 真模型「发消息 → 停止」

> 判定 owner ≠ 实现者 → 待独立复核。
> 脚本：`c5_live.py`（代码级时间墙 150s + 资源门 + finally 精确清理；独立 driver，非 adapter —— 全栈含核，RSS 门不适用，沿 A4/D5 live precedent）。
> 栈：隔离 prokaryon 核 `23452` + 专用桥 `8790`；未触碰共享 23336/8770/8779/4096、f42 offset11、人类 Cherry 23333。
> 模型：`deepseek:deepseek-flash`（密钥只读注入，未打印/未落盘）。

## 结果：**PASS**（`p5_live/live_summary.json`）

| 条件 | 值 |
|---|---|
| busy observed（`sid ∈ /api/session/status?fresh=1`） | **true**（prompt 后 3ms 首拍命中，`busy_polls_fresh=1`） |
| 先非 fresh 播种 → 再显式 fresh | non-fresh `contains_sid=true`；fresh `contains_sid=true`（fresh 读到真实 busy） |
| fresh 请求被桥消费 | `readCoalesceFreshRequests` 增量 **3** |
| fresh 旁路 500ms 缓存 | `readCoalesceFreshBypasses` 增量 **2** |
| 500ms 缓存保留 | `readCoalesceTtlMs = 500` |
| interrupt 受理 | HTTP 200 `{success:true, state_at_accept:'busy', fencing_token:2}` |
| 停止确认（显式 fresh 轮询直到 idle） | idle 确认 **true**，首拍即 idle（`idle_polls_fresh=1`） |
| **停止确认时延** | **61ms**（interrupt → fresh 确认 idle；≤3000ms 预算） |
| 资源 | avail before 16029MB / after 16025MB |
| 清理 | bridge `--stop` rc=0（guardKilled+bridgeKilled）；kernel `taskkill /T /F 8052`；`23452/8790` 均 FREE |

## 关键对照（同一停止动作下的陈旧窗）

- interrupt 后**立即非 fresh** 读：`contains_sid = true`（仍报 busy → 500ms 微缓存陈旧窗）。
- 同刻**显式 fresh** 读：首拍即 idle，确认 **61ms**。
- ⇒ 真实链路上「非 fresh 会滞留旧 busy」与「fresh 立即看到真终态」并存，正是 C5「停止链显式 fresh、非 fresh 仍享缓存」的设计证据。

## 边界（诚实）

- 本腿证明 **桥 + 核** 端的 fresh 通道在真实停止链路上被消费、且能及时看到终态；**EAS 停止链的 `?fresh=1` 接线**由单元（G1–G3）与静态 diff 证明，未在 Electron 全栈中重跑（live 未起 dev/Cherry）。
- 未触发 fresh 不可达场景（桥 down）——该降级由单元 G3 覆盖（fresh 连续失败 ⇒ `unknown`，不当已停）。
