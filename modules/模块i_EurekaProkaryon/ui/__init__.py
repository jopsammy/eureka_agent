"""ui · Eureka Prokaryon 设置页（自包含静态页 + additive 静态服务）。

- `settings/`：零外部依赖的 `index.html` / `settings.js` / `settings.css`；
- `server.py`：`GET /ui/settings` 静态服务（目录穿越防护）+ `install(server)` 挂载；
- 页面数据面只消费既有 `GET /settings`、`GET /telemetry`、`PUT /settings`，不改既有路由。
"""
