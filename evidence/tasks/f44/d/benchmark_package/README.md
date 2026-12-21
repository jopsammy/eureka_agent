# f44-D · i5-8265U / E3-1230 v3 本地模型 benchmark 包

> 目的：在目标 CPU 机器上复现本地降级模型（Qwen2.5-0.5B-Instruct Q3_K_M）在 `llama-server` 上的生成速度（tokens/s），用于“可用降级”判定。**不承诺 20 t/s**——按“可用降级”而非固定 tps 承诺（见 spec §六）。
> 归属：f44 Runtime Bundle / F44-D；作者：F44-D 独立验证。**本包不要求 F44-D 真机跑目标 CPU**；目标机执行者按本包记录。

## 一、模型与二进制（固定，不可替换）

| 项 | 值 |
|---|---|
| 模型文件 | `resources/runtime/models/qwen2.5-0.5b-instruct-q3_k_m.gguf` |
| sha256 | `590D2479D401DB206FE12A4562294D2DE6211E06338A6E34FBAD64B32F1469D0` |
| size | `432,041,824` bytes |
| license | Apache-2.0 |
| 后端目录 | `resources/runtime/llama/{cpu,cuda,vulkan}/llama-server.exe` |
| llama.cpp | b12921（随包） |

`run_bench.ps1` 启动前会校验 sha256 + size；不匹配即中止（不伪造）。

## 二、目标机

| 目标 CPU | 角色 | 预期（估算，非承诺） |
|---|---|---|
| Intel i5-8265U | 主流轻薄本 | 20–25 t/s |
| Intel Xeon E3-1230 v3 | 老工作站 | 15–18 t/s |

**GPU 非必需**：CPU 后端是必测基线。若目标机有 GPU，可加测 `-Backend vulkan -Ngl 99`（或 `cuda`），但 CPU 结果才作降级底线。

## 三、运行

```powershell
# 在工程根 D:\eureka_agent 下执行（默认 cpu 后端）
powershell -ExecutionPolicy Bypass -File test_reports\f44\d\benchmark_package\run_bench.ps1

# 指定后端 / 轮数 / 线程数
powershell -ExecutionPolicy Bypass -File test_reports\f44\d\benchmark_package\run_bench.ps1 -Backend vulkan -Ngl 99 -Runs 5 -Threads 8

# 若运行时不在默认位置（打包态/其他盘）
powershell -ExecutionPolicy Bypass -File test_reports\f44\d\benchmark_package\run_bench.ps1 -RuntimeRoot "C:\Program Files\Eureka\resources\runtime"
```

脚本行为：
1. 资源门：可用内存 < 6144MB → 中止（`BLOCKED`）。
2. 校验模型 sha256/size + 后端 exe 存在。
3. 随机回环端口启动 `llama-server`（隐藏窗口），轮询 `/health`（<=90s）。
4. 预热 1 次后，跑 `-Runs` 轮 `/completion`（`n_predict=128`, `temperature=0`, `cache_prompt=false`），取 llama.cpp 原生 `timings.predicted_per_second`。
5. 结果追加到同目录 `results.csv` 并打印。
6. 无论成败，按自起 PID 精确停止（不按名杀）。

## 四、记录字段（results.csv）

| 字段 | 含义 |
|---|---|
| `timestamp` | ISO-8601 本机时间 |
| `host` | 计算机名 |
| `cpu` | 处理器标识（如 `Intel(R) Core(TM) i5-8265U`） |
| `backend` | `cpu` / `vulkan` / `cuda` |
| `ngl` | GPU 层卸载数（cpu=0） |
| `threads` | CPU 线程数 |
| `model_sha256` | 实测模型 sha256 |
| `model_bytes` | 实测模型字节数 |
| `run` | 轮次 |
| `predicted_n` | 本轮生成 token 数 |
| `prompt_n` | 本轮 prompt token 数 |
| `predicted_tps` | 本轮生成 t/s（llama.cpp 原生） |
| `prompt_tps` | 本轮 prompt 处理 t/s |
| `wall_s` | 本轮墙钟秒 |
| `status` | `PASS` / `FAIL` / `BLOCKED` |
| `note` | 备注（异常/降级原因） |

判定：`status=PASS` 表示该轮 HTTP 200 且 `predicted_tps` 有效；取多轮中位数报“可用降级速度”。**不得**把 `BLOCKED`/缺测写成 PASS。

## 五、预期结论口径

- CPU `predicted_tps` 中位数 >= 约 10 t/s 视为“可交互降级”下限参考（非硬承诺，人类可调）。
- 若目标机显著低于估算，记录实测，按“可用降级”而非 20 t/s 承诺（spec §六）。
- GPU 若可用：`-Backend vulkan -Ngl 99` 应显示 `layer 0 assigned to device ...`；否则回落 `-Backend cpu`。
- CUDA：本仓随包 CUDA 构建在无 CUDA 设备机器上 `--list-devices` 为 `(none)`，属正常。

## 六、诚实边界

- 本包不在 F44-D 本机跑目标 CPU；真机数据由目标机执行者填入 `results.csv`。
- `predicted_tps` 是 llama.cpp 自报的生成速度（不含 prompt 处理）；`wall_s` 含 prompt + 生成，二者不可互换。
- 每轮 <=5min；脚本内置总时限（`-MaxSeconds`，默认 180s），超时即停并标 `BLOCKED`。
