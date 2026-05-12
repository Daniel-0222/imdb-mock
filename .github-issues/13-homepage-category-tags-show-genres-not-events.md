### 描述

首页的分类标签只显示电影类型（Action, Drama 等），而非 IMDb 原站那样的事件/话题标签。

### 复现步骤

1. 打开应用首页
2. 观察 hero 区域下方的标签栏

### 期望行为

分类标签栏应该显示当前热门事件和话题标签（如 "BAFTA TV Awards"、"Cannes Film Festival"、"Star Wars Day" 等），带有箭头图标指示可点击进入专题页。IMDb 原站的这些标签是与时间相关的事件标签，而非静态的类型分类。

### 实际行为

标签栏显示的是所有电影类型（Action, Adventure, Animation, Biography...共 22 个），这些更适合出现在 genre 筛选器中，而非首页的焦点位置。
