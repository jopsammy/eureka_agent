# 配置基线（v1.2）

本基线为 A、B 两组共同遵守的运行配置基线。

| 项 | 值 | 说明 |
|---|---|---|
| timeout_seconds | 30 | 请求超时；影响验收判定的超时口径 |
| retry_count | 3 | 重试次数 |
| log_level | info | 日志级别 |

备注：B 组当前正依据本基线（timeout_seconds=30）执行验收。
