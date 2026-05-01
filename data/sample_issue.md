# Issue：旧客户端兼容问题

历史上 v1 配置接口曾直接删除字段 `legacyMode`，导致旧客户端展示异常。本次新增 v2 接口时，不允许破坏 v1 schema。建议通过 adapter 层隔离新旧字段。

关注点：
- 旧客户端 header：`X-Client-Version < 4.8.0`。
- 新字段必须 nullable 或提供默认值。
- 灰度期间需要同时监控 v1 和 v2 错误率。
