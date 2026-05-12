### 描述

首页电影卡片上的 "+ Watchlist" 按钮点击后只是在前端切换显示文本为 "✓ Added"，但实际上并没有将电影保存到用户的 Watchlist 中。

### 复现步骤

1. 使用已登录的账号访问首页
2. 在 "Trending" 或 "Top picks for you" 区域找到任意电影卡片
3. 点击卡片底部的 "+ Watchlist" 按钮
4. 观察按钮变为 "✓ Added"
5. 导航到 Watchlist 页面查看

### 期望行为

点击 "+ Watchlist" 按钮后，该电影应被添加到用户的 Watchlist 中，且在 Watchlist 页面中可以看到该电影。

### 实际行为

按钮点击后仅在前端视觉上变为 "✓ Added"，但发送到后端的请求使用了错误的字段名（发送 `title_id` 而非 `imdb_id`），导致电影实际上并未被添加到 Watchlist。刷新页面后按钮也会重置回 "+ Watchlist"。
