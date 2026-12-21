# EP-F20F21 桥节流 · F21 探针证据包索引（2026-10-10）

> 结论摘编见协同锚点 §8.3；本目录 = 全部装置 + 原始产物 + 分析输出的单点落点。

## 四轮实验（同装置族：补丁探针桥 39491 + 核直连臂 + 直连消费者 + 经生产桥驱动洪峰）

| 轮 | 脚本 | 变量 | 结果 |
|---|---|---|---|
| adapter 判别 | `../adapter_client_discriminator.py` | 真适配器客户端直连核 | 全速（3.1s/1342 帧）⇒ 客户端栈排除 |
| A 双订阅对照 | `run_patched_ab.py`（fast） | P1 补丁桥 vs P2 补丁适配器客户端 | 双双全速（0.66/0.11ms） |
| B 慢消费者 | `run_patched_ab.py slow` + `slow_consumer.py` | 消费者 recv512+50ms | P1 仍全速 ⇒ loopback 缓冲吸收 350KB，无背压回流 |
| C ticker 复现 | `run_ticker_ab.py` + `probe_bridge_patched3.py` | +全局 loop ticker +栈采样 | round1 快 / **round2-3 paced（帧=ticker=80ms）**；栈：loop 卡 sendall/select |
| D 干净器械 | `run_clean_ab.py` + `probe_bridge_patched4.py` | 零逐帧文件 IO（内存计数） | **round2-3 paced 复现（40ms 量子）**；栈：56-67% `wfile.write`(sendall)、27% `_client_closed` select+peek、空闲 `_poll` 6-11% |
| E 修复形态 | `run_fixverify_ab.py` + `probe_bridge_patched5.py` | +合并写泵（20ms 批送）+ liveness 节流（0.5s） | **三轮全绿（0.22-0.25ms；loop 栈 ~98% 空闲）** ⇒ 因果闭合 |

## 分析输出（SHA256 前 16 位）

- `analysis_clean.txt` `09A1839561375998` — D 轮数字（paced 40.7/39.9ms）
- `analysis_stacks_clean.txt` `E7EAAABEA8B4E7DA` — D 轮栈分布（sendall/select 冻结）
- `analysis_fixverify.txt` `5738D5AF5718E6CD` — E 轮数字（全绿 0.22-0.25ms）
- `analysis_stacks_fixverify.txt` `EDE1A56DAB0DF469` — E 轮栈分布（~98% 空闲）
- `analysis_ticker3.txt` `00E2A7C06AEB32FC` / `analysis_stacks2.txt` `F1BD8DFDAE1C619D` — C 轮
- `analysis_out.txt` / `analysis_out_slow.txt` — A/B 轮

## 原始产物

- `chunks_p1_fixverify.jsonl` `13840A8BA2E92B05` — E 轮逐 chunk 到达（墙钟+线程时间）
- `ticks_p1_fixverify.jsonl` `C903A3FE200BA3D3` — E 轮全局 loop ticker
- `stackdump_p1_fixverify.txt` `E309528ABB8A11EB` — E 轮全线程栈采样（50ms）
- C/D 轮原始 jsonl 被 E 轮同名覆盖（原文保真登记：C/D 数字以对应 analysis 文件为准）
- runner 日志：`runner_log*.txt`（四轮）
- 装置：`probe_bridge_patched{2,3,4,5}.py` / `probe_client_patched.py` / `raw_kernel_consumer.py` / `slow_consumer.py` / `analyze_ticker_ab.py` / `analyze_stacks.py`

## 环境事实（2026-10-10 登记）

- 生产桥 8770（pid 31432）与核 4096（pid 21976）全程零改零重启；探针端口 39489/39490/39491 验证关闭。
- **dev-default cherry 的桥/核流量经 FlClash 本地代理（127.0.0.1:7890）**（FlClashCore pid 38864 持 8770/4096 上游连接；electron pid 9628 侧端口 2443/13880 ↔ 代理侧 2444/13881 配对）。
- 同刻 winsock 微基准（新进程）：sendall 0.046ms / select 0.003ms / sleep(0.01) 精度 10.3ms ⇒ 非全机 socket 栈问题。
