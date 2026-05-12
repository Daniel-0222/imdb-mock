### 描述

导航栏中 Watchlist 旁边的数字角标始终不显示，即使用户的 Watchlist 中已有电影。

### 复现步骤

1. 登录账号
2. 添加几部电影到 Watchlist
3. 观察导航栏中 "Watchlist" 按钮旁边的计数角标

### 期望行为

Watchlist 链接旁应该显示一个黄色的数字角标，标示当前 Watchlist 中的电影数量（如 "3"），与 IMDb 原站行为一致。

### 实际行为

角标永远不显示。导航栏中的计数逻辑检查的是 `session.get('watchlist')`，但实际的 Watchlist 数据存储在数据库的 `watchlist_json` 字段中，session 中从未设置 `watchlist` 键，导致角标条件永远不满足。
