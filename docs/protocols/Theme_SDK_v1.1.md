# Theme SDK（主题插件协议）设计规范

> 版本：v1.1（基于 v1.0 修订）  
> 状态：P0 条件性实现基线（架构基线；待 v1.1 交叉验收冻结）
> 依赖：Core Plugin Protocol v1.1  
> 适用范围：站点全局主题、Design Tokens、组件视觉预设和局部样式覆盖

---

## 0. 文档定位

Theme 负责站点视觉规范，不负责页面结构、Shell 结构、业务功能或内容数据。

- Layout：决定结构与区域排列。
- Theme：决定颜色、字体、边框、阴影、圆角、透明度等视觉规范。
- Template：提供页面初始结构。
- Widget：提供页面功能组件。
- Page Schema：保存页面结构和实例配置。

第一版每个站点一个全局活动主题。Core 内置 `theme-default`，不可卸载。

# 1. 目标与非目标

目标：
- 提供统一 Design Tokens；
- 支持 Core 默认主题和 Theme Plugin；
- 支持全局主题切换；
- 支持 Widget 组件预设；
- 支持单个组件局部样式覆盖；
- 保证主题 CSS 作用域化；
- 支持预览、校验、回滚和缺失主题回退。

非目标：
- Theme 不修改 Page Schema 的结构；
- Theme 不改变 Layout DOM 结构；
- Theme 不提供业务 Widget；
- Theme 不执行任意 JS；
- 第一版不支持同一站点多套页面级主题；
- 不开放任意全局 CSS 注入。

# 2. ThemeDefinition

```ts
interface ThemeDefinition {
  id: string
  pluginId: string
  themeVersion: string
  name: string
  description?: string
  tokens: ThemeTokenSet
  componentPresets?: Record<string, object>
  assets?: Record<string, string>
  cssEntry?: string
  configSchema?: object
  defaultConfig?: Record<string, unknown>
}

interface ThemeTokenSet {
  color: Record<string, string>
  typography: Record<string, string | number>
  spacing: Record<string, string>
  radius: Record<string, string>
  shadow: Record<string, string>
  border: Record<string, string>
  effect?: Record<string, string>
}
```

ThemeDefinition 必须通过 Theme Registry 注册。`id` 全局唯一；插件归属和版本必须可追踪。

# 3. Token 命名与 CSS Variables

Token 使用语义化命名，不以某个具体颜色值命名。

建议核心 Token：

```css
[data-site-theme="minimal"] {
  --site-bg: #ffffff;
  --site-fg: #171717;
  --site-muted: #737373;
  --site-primary: #2563eb;
  --site-primary-contrast: #ffffff;
  --site-surface: #f8fafc;
  --site-border: #e5e7eb;

  --site-font-body: system-ui, sans-serif;
  --site-font-heading: system-ui, sans-serif;

  --site-radius-sm: 4px;
  --site-radius-md: 8px;
  --site-radius-lg: 16px;

  --site-shadow-sm: 0 1px 2px rgb(0 0 0 / 8%);
  --site-shadow-md: 0 8px 24px rgb(0 0 0 / 10%);
}
```

规则：
- 插件优先使用语义 Token，不硬编码视觉值。
- Token 必须有 Core 默认值。
- Theme 可以覆盖 Token 值，但不能删除必需 Token。
- Token 值必须经过格式校验，禁止危险 CSS 表达式和 URL。
- Theme 应提供亮色/暗色适配能力的扩展点，但第一版可以只实现单一模式或一组基础模式。

# 4. Token 分类

| 分类 | 示例 | 作用 |
|---|---|---|
| Color | bg、fg、primary、surface、border | 色彩体系 |
| Typography | font-body、font-heading、text-size | 字体与字号 |
| Spacing | space-xs、space-md、space-xl | 间距 |
| Radius | radius-sm、radius-md、radius-lg | 圆角 |
| Shadow | shadow-sm、shadow-lg | 阴影 |
| Border | border-width、border-style | 边框 |
| Effect | blur、overlay-opacity | 模糊、透明效果 |

Core 应维护必需 Token 清单和默认值。Theme 可以扩展自定义 Token，但自定义 Token 不得要求 Core 或其他插件必须识别。

# 5. 主题样式优先级

统一优先级：

1. Widget 实例局部覆盖；
2. Theme 组件预设；
3. 全局 Theme Tokens；
4. Core 默认值。

解释：
- Widget 局部覆盖只作用于当前 Widget 实例。
- Theme 组件预设为同类组件提供一致视觉风格。
- 全局 Tokens 是站点整体视觉基础。
- Core 默认值保证主题缺失或 Token 缺少时仍能显示。

优先级不意味着允许局部样式突破安全白名单。任何层级都不能注入脚本、任意全局 CSS 或危险 URL。

# 6. Theme Plugin Manifest 扩展

Theme 使用 Core Manifest，`kind` 为 `theme`，并通过 `contributes.themes` 注册主题定义。

```json
{
  "manifestVersion": "1.1",
  "id": "com.personal.theme.minimal",
  "name": "Minimal Theme",
  "version": "1.0.0",
  "kind": "theme",
  "publisher": { "id": "com.personal", "name": "Personal CMS" },
  "compatibility": { "core": ">=1.1.0 <2.0.0", "pluginApi": "^1.1.0" },
  "runtime": { "admin": "none", "public": "nuxt-build" },
  "entry": { "public": "./dist/theme-entry.js" },
  "dependencies": { "plugins": [] },
  "permissions": ["theme.register"],
  "contributes": { "themes": [{ "id": "minimal", "definition": "./theme-definition.json" }] }
}
```

主题包可以包含 CSS 和静态资源，但不得包含必须执行的任意 JS。

# 7. CSS 作用域与安全

- Theme CSS 必须限定在站点根作用域，例如 `[data-site-theme="minimal"]`。
- 禁止无作用域重置 `html`、`body`、`*` 或影响 Admin App 的规则。
- 不得覆盖 Core 安全组件的交互状态和可访问性样式。
- 禁止 `@import` 加载未知远程 CSS。
- 外部字体资源必须通过允许的资源策略加载。
- CSS 体积和选择器复杂度应有限制。
- Theme CSS 不得操作其他插件内部 DOM 结构。
- 不允许通过 CSS 隐藏权限敏感内容来替代权限控制。

# 8. Theme 与 Layout 的边界

Theme 不决定：
- Header 是否存在；
- Navigation 是顶部还是侧边；
- Sidebar 是否折叠；
- Main 与 Aside 的结构；
- Footer 的 DOM 位置。

Layout 决定上述结构。Theme 只提供视觉 Token 和组件风格。

例如透明导航：
- Layout 决定 Header 是否悬浮、是否覆盖 Hero、定位方式；
- Theme 决定透明背景、模糊、文字颜色和边框。

# 9. Theme 与 Widget 的协作

Widget 应优先使用 Theme Tokens。Theme 可提供 Widget 类型的视觉预设，例如：
- Blog Article Card；
- Project Card；
- Profile Panel；
- Gallery Item。

预设必须基于稳定 Widget 类型/公开样式契约，不得依赖某个插件的私有 DOM 选择器。

Widget 可以提供局部覆盖，但只能作用于自身根节点或 SDK 明确允许的子区域。

# 10. 主题配置

Theme 可提供 `configSchema`，例如：
- 内容最大宽度；
- 默认圆角等级；
- 标题字体风格；
- 页面背景模式；
- 卡片密度。

配置属于 Theme 自身命名空间，不能改变 Page Schema 的业务配置。

主题配置必须版本化，升级迁移失败时保留旧配置并回滚到安全默认值。

# 11. 全局主题选择与生命周期

第一版：
- 每个站点一个活动 Theme；
- `theme-default` 始终可用且不可卸载；
- 安装 Theme 不代表自动启用；
- 切换 Theme 不修改 Page Schema、Layout Config、Navigation Config 和 Widget Config；
- 切换失败恢复原 Theme；
- 当前 Theme 被禁用或卸载前必须先切换到其他 Theme；
- 已有页面引用的 Token 缺失时回退 Core 默认 Token。

未来可扩展页面级主题覆盖，但第一版不实现。

# 12. 数据模型建议

- `site_theme`：已安装主题元数据和状态。
- `site_theme_config`：主题配置及 Schema 版本。
- `site_theme_revision`：主题配置历史。
- `site_theme_active`：站点当前活动主题指针。

Theme 包文件由 Plugin Runtime/资源系统管理；数据库不保存 CSS 执行代码文本作为动态脚本。

# 13. 后台主题管理

P0：
- 主题列表；
- 主题详情和预览图；
- 当前活动主题；
- 主题切换；
- Theme Config 表单；
- Token 校验；
- 预览与确认；
- 缺失 Token 回退；
- 切换失败恢复。

P1：
- 主题市场；
- 主题自定义编辑器；
- 页面级主题；
- 亮暗模式自动切换；
- 自定义 Token 可视化编辑。

# 14. P0 / P1

P0：
- Core 默认主题；
- Theme Registry；
- ThemeDefinition；
- 必需 Token 清单；
- CSS Variables 注入；
- CSS 作用域检查；
- Theme Config Schema；
- 全局单主题选择；
- 预览、切换和回滚；
- Token 缺失回退。

P1：
- 页面级主题覆盖；
- 可视化 Token 编辑器；
- 主题市场；
- 自动暗色模式；
- 更丰富组件预设。

# 15. 验收标准

1. Core 默认主题在无插件时可正常渲染。
2. 合法 Theme Plugin 可以注册并出现在主题列表。
3. 切换 Theme 不改变 Page Schema。
4. 缺失 Token 回退 Core 默认值。
5. Theme CSS 不影响 Admin App 和其他站点作用域。
6. Theme 无法改变 Shell 结构。
7. Widget 可以读取 Theme Tokens。
8. 切换失败恢复原主题。
9. 当前活动主题不能在未替换时被卸载。
10. Theme 配置迁移失败时旧配置保留。

# 16. 编码防跑偏红线

- 不得把 Theme 做成 Layout。
- 不得让 Theme 决定 Header、Sidebar、Navigation 的 DOM 结构。
- 不得把 Theme 与 Template 合并。
- 不得让 Theme 包执行任意 JS。
- 不得开放无作用域全局 CSS。
- 不得让 Widget 硬编码依赖某个主题的私有类名。
- 不得切换主题时重写 Page Schema 或 Layout Config。
- 不得删除 Core 必需 Token。
- 不得用 CSS 隐藏代替权限控制。
- 不得在第一版擅自实现页面级主题覆盖。

新增 Token 必须说明语义、默认值、校验规则和缺失回退；新增视觉预设必须说明其适用的公开组件契约。


---

# v1.1 统一协议修订（规范性补充；优先级高于本文旧版冲突表述）

> 修订版本：v1.1  
> 状态：P0 条件性实现基线修订 / 待最终验收冻结
> 生效规则：本节及其引用的《Cross-Plugin Contracts v1.0》与《Protocol Consistency & Migration v1.1》优先于本文 v1.0 中冲突的示例、字段说明和 P0/P1 划分。旧版内容保留用于追溯，不再作为冲突部分的实现依据。

## A. 版本与规范效力

1. 本修订不改变已确认的产品架构：Core、Layout、Theme、Widget、Page Runtime、Page Builder、Template 仍然分层；Layout Plugin 仍可改变整个 Public Shell；Theme 只负责视觉；Template 是数据资产；Widget 是页面功能组件。
2. `MUST` / `MUST NOT` 为强制规则；`SHOULD` 为默认规则；`MAY` 为允许项。P0/P1 代表交付优先级，不改变安全强制要求。
3. 本文 v1.0 的旧示例若与 v1.1 统一契约冲突，以 v1.1 为准。实现不得混用两套字段。
4. 所有 JSON 对象默认拒绝未声明字段；只有明确声明 `extensions` 的位置允许扩展，且扩展值必须是受限 JSON 数据，不得包含可执行代码。


## B. v1.1 Token / CSS 作用域唯一规则（P0）

### B.1 Theme 不另造插件 Manifest

Theme Plugin 使用 Core 的唯一 `plugin.json`，`kind: "theme"`，通过 `contributes.themes[].definition` 指向 ThemeDefinition JSON。ThemeDefinition 中的 `cssEntry` 仅是 CSS 静态资源入口，不是 JS 执行入口；不得另设顶层 `theme` 插件对象或第二套 `entry`。Theme ID 全局引用为 `themeRef = pluginId + "/" + themeId`。`ThemeDefinition` 不包含 `pluginId`；v1.0 接口示例中的 `pluginId` 字段自 v1.1 起退役，归属由 Core Manifest/Registry 记录确定。

### B.2 Token 映射算法

Theme Token JSON 必须采用分组结构。映射到 CSS Custom Properties 时统一使用 `[data-site-theme]` 根节点，不允许 `:root`。映射规则：

- `color.bg` → `--site-bg`；`color.fg` → `--site-fg`；`color.primary` → `--site-primary`；`color.surface` → `--site-surface`；`color.border` → `--site-border`。
- 其他 Token 使用 `--site-{group}-{kebab-case-key}`，例如 `typography.fontBody` → `--site-typography-font-body`。
- 嵌套对象按路径逐级 kebab-case 后以 `-` 连接；数组不允许直接映射为 Token。
- 同名 Token 冲突时拒绝 Theme 注册，不得按加载顺序覆盖。

Core 必需 Token 列表及默认值由 Core 版本发布；Theme 不得删除必需 Token。值必须按 Token 类型校验（颜色、长度、字体栈、阴影、透明度等），拒绝 `url()`、`@import`、表达式、危险函数和未经许可的外部资源。

### B.3 CSS 注入/卸载

CSS 只允许作用于 `[data-site-theme="{themeId}"]` 或 Theme Runtime 生成的唯一根作用域；禁止无作用域修改 `html`、`body`、`*`、Admin App 或其他插件私有 DOM。CSS 文件必须先下载/校验/解析，再在预览容器中应用；应用成功后切换活动 Theme 指针。加载失败恢复旧样式和旧指针。卸载时按资源版本 ID 精确移除，不得删除其他 Theme 的样式。缓存键必须包含 pluginId、themeId、pluginVersion、CSS digest。

外部 URL 默认禁止；如未来允许，必须通过 Core 资源白名单、CSP 和内容安全校验，不能由 Theme 任意加载远程 CSS/字体。

### B.4 Component Preset 与 Widget 绑定

`componentPresets` 必须以结构化 WidgetRef 为键，禁止使用含义不清的组件名或 CSS 选择器。建议结构：`componentPresets: [{ widgetRef: { pluginId, widgetId }, presetId, tokens }]`。预设只能覆盖 Widget SDK 声明的公开 style tokens；不得依赖私有 DOM 选择器、类名或内部结构。Widget 局部样式优先级仍为：Widget 实例局部覆盖 > Theme 组件预设 > 全局 Theme Tokens > Core 默认值，但所有层级受同一安全白名单约束。

### B.5 活动主题

P0 每站一个活动 Theme；Core `theme-default` 不可卸载。切换前校验信任、权限、必需 Token、CSS 作用域和资源完整性；预览通过后原子切换。Theme 插件被禁用/卸载前必须切换到 `theme-default` 或另一个可用 Theme。

## C. P0 / P1 与红线补充

P0：Token 映射；必需 Token 类型校验；`[data-site-theme]` 作用域；CSS 资源加载/卸载/缓存/失败回滚；WidgetRef 组件预设；单活动 Theme。

P1：页面级 Theme；自动暗色模式；可视化 Token 编辑器；受限远程资源白名单。

不得使用 `:root` 注入主题变量；不得通过 CSS 隐藏权限敏感信息；不得让 Theme 包执行任意 JS；不得依赖 Widget 私有 DOM。
