### 描述

Full Credits 页面存在一个备用模板 `fullcredits.html`（注意没有下划线），它引用了不存在的路由和变量，如果被意外使用会导致 500 错误。

### 复现步骤

1. 查看 templates 目录中存在的两个全员名单模板：`full_credits.html` 和 `fullcredits.html`
2. `fullcredits.html` 模板中引用了 `url_for('title_detail', title_id=movie.id)` 和 `url_for('person', person_id=...)` 等不存在的路由
3. 实际路由使用的是 `url_for('title_detail', imdb_id=...)` 和 `url_for('person_detail', imdb_id=...)`

### 期望行为

应该只有一个明确使用的全员名单模板，且模板中所有路由引用应该正确无误。

### 实际行为

存在两个功能重叠的模板文件（`full_credits.html` 和 `fullcredits.html`）。其中 `fullcredits.html` 引用了不存在的路由名称（`person`、`reviews`）和错误的参数名（`title_id` 而非 `imdb_id`），可能导致混淆或未来维护时意外使用错误模板引发报错。
