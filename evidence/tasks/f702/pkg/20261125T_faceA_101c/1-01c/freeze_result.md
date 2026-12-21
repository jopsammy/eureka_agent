# 1-01c · Python 桥运行时冻结实施（embeddable CPython）—— freeze_result

> 叶 F702 面-A · run=`20261125T_faceA_101c` · 2026-11-25（执行门已 OPEN；不重启共享核/桥）
> 口径：**embeddable CPython 3.13.5**（默认口径）。网络用于 embeddable zip + PyPI wheels。
> 纪律：**不得把「能打包」写成「干净机可跑」**；BLOCKED 不写 PASS。

---

## 一、三值（结论先行）

| 验收项 | 三值 | 依据 |
|---|---|---|
| **运行时冻结自足（无系统 python，/healthz 200）** | **`PASS`** | 仅用 `payload\python-embed\python.exe` 启动桥；`python_on_path=false`；`/healthz` 返回 **200** + `version=EurekaU0Bridge/1.0` |
| **SSE `/api/event` 可连** | **`BLOCKED(kernel_absent)`** | SSE 为**核事件流代理**；核 `127.0.0.1:4096` **未运行**（`kernel_backend.probe_error`=连接被拒），SSE 返回 500 `KernelConnectionError`。非冻结缺陷。 |
| **1-01c 总判** | **`未闭合`** | 运行时自足已证；SSE 需核（1-01b 域）+ 干净机（1-01g 域）未证；本机模拟 ≠ 干净机。 |

> 说明：本测为「**本机模拟无系统 python**」（PATH 去 python/conda + 仅用 embed exe），**非**真正的干净机（干净机验收 = 1-01g）。不得据此宣称「干净机可跑」。

---

## 二、冻结方案（embeddable CPython）

| 项 | 值 |
|---|---|
| 运行时 | Python **3.13.5** embeddable（win-amd64） |
| embeddable zip | `python-3.13.5-embed-amd64.zip`（`https://www.python.org/ftp/python/3.13.5/python-3.13.5-embed-amd64.zip`） |
| zip bytes / sha256 | 10,903,542 B / `7d2650fd9d1b9d002d4a315d5f354247fd6a44f30517c7ef577b08f57a0fb6d9` |
| `python.exe` sha256 | `5341746f92483a93e44c313de830f2fba2956f0759094404a16b2fed06c9a2ed` |
| `_pth`（`python313._pth`） | `python313.zip` / `.` / `Lib\site-packages` / `D:\eureka_agent\modules`；**不含 `import site`**（隔离宿主 user site，依赖仅来自随包副本） |
| 依赖安装 | 系统 `pip install --target <payload>/Lib/site-packages --upgrade httpx jsonschema zstandard psutil`（cp313 wheels；rc=0） |
| 依赖冒烟（embed python，PYTHONNOUSERSITE=1） | `DEPS_OK`，`httpx@...payload...site-packages\httpx\__init__.py`（**来自随包副本**）；rc=0 |

---

## 三、依赖闭包

### 3.1 桥运行时包闭包（前轮 `scan` 实测）
`模块0 / 模块1 / 模块2 / 模块3 / 模块5 / 模块6 / 模块7 / 模块14`（8 包，多包闭包，非单包）。

### 3.2 第三方依赖（pip 装入随包 site-packages，实测版本）
```
httpx 0.28.1 · jsonschema 4.26.0 · zstandard 0.25.0 · psutil 7.2.2
传递：httpcore 1.0.9 · h11 0.16.0 · anyio 4.16.0 · certifi 2026.11.20 · idna 3.20
     attrs 26.1.0 · referencing 0.37.0 · rpds-py 2026.9.1 · typing_extensions 4.16.0
     jsonschema-specifications 2025.9.1
```
> 采用 pip `--target`（cp313 wheel）而非直接拷贝 conda/user 目录——后者 zstandard `backend_c` 报 `DLL load failed`（conda 动态链接问题）；wheel 版自足。

---

## 四、产物清单 + sha256

| 项 | 值 |
|---|---|
| payload 根 | `test_reports/f702/pkg/20261125T_faceA_101c/payload/` |
| payload 文件数 / 总字节（含 embed zip） | **598 / 40,948,085 B**（≈39MB） |
| embed 目录（不含 zip） | 597 文件 / 30,044,543 B |
| 逐文件 sha256 | `1-01c/payload_sha256sums.txt`（598 行，标准两列） |
| 结构化清单 | `1-01c/payload_manifest.json`（含 embed_zip sha、python_exe sha、pip 版本、文件清单） |
| 关键 sha | python.exe `5341746f…c9a2ed`；embed zip `7d2650fd…0fb6d9` |

---

## 五、启动命令（无系统 python）

```powershell
# env：PATH 去 python/conda；PYTHONNOUSERSITE=1；独立端口 + 独立 sidecar（不碰 dev 桥）
$env:PYTHONNOUSERSITE="1"
$env:EUREKA_BRIDGE_HOST="127.0.0.1"
$env:EUREKA_BRIDGE_PORT="18771"          # 独立端口（非 dev 8770）
$env:EUREKA_BRIDGE_SIDECAR_PATH="<run>\evidence\bridge_sidecar.json"

# 仅用冻结的 embeddable python.exe 启动（-m 包语义；模块根由 _pth 提供）
& "<run>\payload\python-embed\python.exe" -m 模块0_核适配层.u0_http_bridge
```
- 探针：`tools/run_bridge_probe.py`（清 PATH 中 python/conda、`PYTHONNOUSERSITE=1`、轮询 `/healthz`、SSE 探测、按 PID 树清理、`creationflags=0x08000000` 无窗）。

---

## 六、`/healthz` 实测（真实）

- 探针结果：`evidence/bridge_probe.result.json`；运行日志 `evidence/bridge_run.log`。
- **HTTP 200**，body（节选，`data`）：
  - `pid=31780`，`uptimeMs≈4785`，`version="EurekaU0Bridge/1.0"`
  - `kernelChannel="unknown"`，`kernelBaseUrl="http://127.0.0.1:4096"`
  - `b7.state="running"`（桥内 B7 worker 已起，子进程由 embed python 派生）
  - `bridgeCounters.workerCapacity=24 / sseClientCapacity=48 / connectionsCapacity=128`（容量参数正常）
- **`python_on_path = false`**（进程 env PATH 已无 python/conda）——证实「无系统 python」。

## 七、SSE `/api/event` 实测（真实，BLOCKED）

- 结果：HTTP **500**，`KernelConnectionError: SSE 失败: All connection attempts failed`。
- 根因（`/healthz` 同时佐证）：`kernel_backend.probe_error = /api/health URLError: [WinError 10061] 目标计算机积极拒绝` → **核 `127.0.0.1:4096` 未运行**（本机 4096/4097 均未监听）。
- 判定：**`BLOCKED(kernel_absent)`**——SSE 是核事件流代理，无核则 500；**非冻结缺陷**。SSE 绿侧需核在场（1-01b launcher 起核 / 干净机 1-01g）。

---

## 八、缺失 / 失败项 & 边界

| # | 项 | 状态 |
|---|---|---|
| 1 | 运行时冻结自足（healthz 200，无系统 python） | ✅ 已达（本机模拟） |
| 2 | SSE 可连 | ⛔ `BLOCKED(kernel_absent)`（核未运行） |
| 3 | 真正干净机（无系统 python **且** 全新 OS/profile） | ⛔ 未做（1-01g 域）；本测为「本机 PATH 去 python」模拟 |
| 4 | 模块树 / public 数据随包 | ⚠️ 本测**未打进 payload**：`_pth` 指向仓内 `modules`、public 由仓内解析（模块树打包 = 1-01b/extraResources 域）。本测仅证**运行时**自足。 |
| 5 | 桥内 spawn 子进程（B7 worker 等） | ✅ 用 `sys.executable`=embed python，随包自足；已按 PID 树清理 |

> **诚实边界**：本文件证明「**Python 运行时（解释器 + 依赖）自足、无需系统 python 即可起桥并 /healthz 200**」；**未**证明「干净机整机可跑（含核 + 模块树随包 + SSE 绿）」。不得把「能打包/能起桥」写成「干净机可跑」。

## 九、清理
- 探针 `finally` 按自身 PID 树精确清理（含 B7 worker 子进程），`creationflags` 无窗；复核无残留 embed-python 进程；未触碰 dev 桥（独立端口 18771 + 独立 sidecar）。
