# F17 R5 B1 —— attempt 3 真实栈证据抽取（M7 实跑 + 环境缺陷）

> 来源：`run_seq3.log` / `dev_XR1.log` / `bridge_f17r5.log` / `run_XR1.json` / 核 `opencode.log` / 核 sqlite。
> 时间：2026-10-06 18:36–18:43（本地）。

## 1. r1 回合全链路（M7 实跑证据链）

| 时刻 | 事实 | 来源 |
|---|---|---|
| 18:40:22.382 | 核会话创建 `ses_eef332891ffeNINawo6MjrGbJZ` | 核 log/DB |
| 18:40:26.901 / 27.008 | user 消息 + assistant 消息（核侧） | 核 DB |
| 18:40:27.244 → 18:40:29.035 | 核模型流执行并完成（`exiting loop` @18:40:29.039） | 核 log |
| 18:40:27 ~ 18:41:52 | **渲染/主进程零事件到达**（dev log 无任何该会话 `Eureka kernel event`；sentinel 无执行证据） | dev log |
| 18:41:52.686 | 看门狗触发（90s 空闲窗，armed@18:40:22.68） | dev log |
| 18:41:54.087 | 看门狗对账 `kernel evidence shows turn completed` | dev log |
| 18:41:54.088 | `Eureka stream finished` + **`F17 R5 M7 terminal synthesis`**（修复代码实跑） | dev log |
| 18:40:27+91.9s | 渲染侧 sentinel D_ack 失败关闭（错误文案：受理超时） | run_XR1.json r1 |
| 18:40:27+100.5s | **消息 success**（post_error_success；error→success = 9.2s） | run_XR1.json r1 |

**判定**：`核已收口而渲染未收口 → M7 补终态 → success` 链在真实 dev 栈完整发生。
pre-B1 同形态对照（既有数据）：XG1/XG3 = 永久停在 ERROR（sentinel 失败关闭，无回翻）；XA2（sentinel off）= 348.3s 仍 processing。

## 2. XR1 注入未执行（阻断点）

- r2 提交被锁（`isSendDisabled`，`snap_when_locked` 在案）→ run_arm 中止于 r2（`aborted: r2-locked`），
  注入轮 4 未到达；`inject` 字段缺席（`run_XR1.json` rounds=2）。
- 根因（初判）：r1 的零事件悬挂 + 101s 后回翻成功，使会话/输入处于锁定态（r1 wall=148.2s；r2 fire 后立即 locked）。

## 3. 环境级缺陷（阻塞 XR1，非本批改动）

- dev 实例对**本回合**零事件（核侧已完成）；而**其他会话**事件可到达 GES（dev log `global event dropped`
  计数 200→1200 递增）——即 dev 实例的 GES 连接确有事件流，唯独本回合事件缺席。
- 受控探针（`test_reports/f17_r5/`）：
  - `probe_event_location.py`：**核直连 `/event` 正常**（28 帧，含探针会话全回合）。
  - `probe_adapter_stream.py`：**适配器 `connect_event_stream()` 正常**（60+ 帧）。
  - `probe_event_path.py` / `probe_event_ownership.py`：**自管桥 `/api/event` 对客户端零帧**（2 例独立探针，
    含经共享桥创建的会话亦零帧）。
- 结论：桥 SSE 写路径在当前环境失效；桥代码 mtime 2026-10-03（R4C 工作轮 04:00-05:30 之后未改动）——
  **环境级缺陷**（超 B1 写面：桥/U0 零触碰纪律）。
- 本机另见：vite 5174 OS 级 EACCES（裸 node listen 探针：5174 ERR / 5175 OK）→ 已用 `EUREKA_VITE_PORT=5175` 绕过。

## 4. 共享栈零触碰（attempt 3）

- I7 pre（`i7_checks.log`）：5173=6684 / 9333=29752 / 8770=23168 / 23334=29752 / 4096=32164。
- 本实例自管进程全回收（seq 收尾：vite 5175 released / cdp 9334 released / bridge 8777 stopped）；
  探针桥全回收（8777/8778 当前 free）。
- 注：4097 上的 opencode（pid 16456）为**他支线进程**（启动于 18:45:11，非本实例；本实例 dev 于 18:43 已 shutdown）。
