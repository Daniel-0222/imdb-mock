### 描述

`person.html` 模板中引用了不存在的路由名称和参数，如果被渲染会导致页面报错。

### 复现步骤

1. 查看 templates 目录，存在 `person.html` 和 `person_detail.html` 两个人物页面模板
2. `person.html` 中使用了 `url_for('title_detail', title_id=movie.id)` 这样的路由引用
3. 而实际路由的参数名是 `imdb_id` 而非 `title_id`

### 期望行为

人物页面模板应该正确引用已有路由，不应出现未定义的路由名或参数名。

### 实际行为

`person.html` 模板中多处使用 `title_id=movie.id` 作为 url_for 参数，但 `title_detail` 路由接受的参数是 `imdb_id`。此外还引用了 `person.indicator`、`person.roles`、`person.known_for`、`person.filmography`、`person.awards` 等数据库中不存在的字段。如果该模板被渲染将导致 TemplateError。
