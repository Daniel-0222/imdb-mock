### 描述

点击导航栏的 "Menu" 按钮会触发浏览器原生 alert 弹窗，显示 "Menu panel would open here"，而不是打开一个实际的菜单面板。

### 复现步骤

1. 打开应用首页
2. 点击导航栏左侧的 "Menu" 按钮（汉堡菜单图标旁边）
3. 观察结果

### 期望行为

点击 Menu 按钮后应该展开一个下拉菜单或侧边面板，显示各种导航选项（如 Movies、TV Shows、Awards & Events 等分类），参考 IMDb 原站的菜单面板行为。

### 实际行为

点击后弹出浏览器原生 alert 弹窗，显示文本 "Menu panel would open here"，没有任何实际菜单内容展示。这会阻塞页面交互。
