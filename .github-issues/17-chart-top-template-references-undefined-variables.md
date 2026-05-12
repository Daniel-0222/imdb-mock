### 描述

`chart_top.html` 模板引用了路由中未传递的模板变量，如果被渲染会导致 UndefinedError。

### 复现步骤

1. 查看 templates 目录，存在 `chart_top.html` 和 `top_250.html` 两个 Top 250 页面模板
2. `chart_top.html` 中使用了 `watched_count`、`per_page`、`dir` 等变量
3. 实际的 `/chart/top/` 路由渲染的是 `top_250.html` 模板，并未传递这些变量

### 期望行为

每个模板要么被正确使用且所有引用变量都由路由传递，要么不存在无用的模板文件。

### 实际行为

`chart_top.html` 引用了 `watched_count`、`per_page`、`dir`、`url_for('title_detail', title_id=movie.id)` 等未定义的变量和错误的路由参数。该模板与 `top_250.html` 功能重叠但无法正常工作。
