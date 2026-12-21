# C1 叶 · 状态轮询风暴调用侧分析 · 证据索引

- 角色：C1 叶（只读，不改任何产品代码）
- 主档：`.trae/documents/20261204_模块0_Eureka状态轮询风暴分析.md`
- 事故：2026-12-04 23:41:27 前后，桥日志成片 `GET /api/session/active 504`、`GET /api/session/status 504`；UI 报 `Eureka kernel request timeout` / `无法连接服务器`。
- 边界：C1 只做「谁在高频调用 / 并发数学 / 错误文案 / 优先级建议」；服务端根因（核 O(N) 扇出 K1、桥 worker 饥饿 B1、B7 锁）不在本叶写面。

## 目录

| 文件 | 内容 |
|---|---|
| `README.md` | 本索引 + 方法 + 约束 |
| `bridge_log_analysis.txt` | 只读日志复算原始输出（端点计数 / 504 按秒 / 300s 锯齿） |
| `recount.py` | 可复跑的只读复算脚本（代码级 deadline，无窗，无网络） |
| `search_commands.md` | 静态检索命令与关键原始命中（file:line 来源） |
| `caller_table.csv` | 调用方表机读版 |

## 方法与约束（诚实边界）

- **只读**：仅 `grep` / `read` / 只读 Python 计数；未对共享 23336/8770 发任何探测请求。
- **证据级**：结论附 `file:line`；数字来自 `bridge.log` 只读计数（脚本内 60s deadline）。
- **不宣称闭合**：本叶交付 = 分析 + 证据；调用方表与并发数学为 C1 自算，**未独立盲复算**；「精确并发数 / leader 首属端点 / 核单次时延 D」标为当前不可判定。

## 复算

```
python test_reports/instances/incident_eureka_death/c1/recount.py
```

输出与 `bridge_log_analysis.txt` 一致（时间戳计数为确定性；日志若轮转/截断，结果会随文件变化）。
