"""wire · 接线点清单 + U0 纯 HTTP 客户端 + 双向追溯（FULL-BUILD · 组 C）。

- `MANIFEST.json`：接线点清单（字段固定，route_owner 区分本模块路由与核侧接口）；
- `u0_client.py`：**纯 HTTP** 客户端（urllib；超时/重试/取消），不 import 本模块内部实现；
- `trace.py`：hot → outbox → cold → readmodel 双向追溯（只读 sqlite，无业务 import）。
"""
