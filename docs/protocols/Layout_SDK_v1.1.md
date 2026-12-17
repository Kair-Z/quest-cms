# Layout SDK（网站布局插件协议）设计规范

> 版本：v1.1（基于 v1.0 修订）  
> 状态：P0 条件性实现基线（架构基线；待 v1.1 交叉验收冻结）
> 依赖：Core Plugin Protocol v1.1  
> 适用范围：Public App 网站 Shell 的结构定义、布局插件、区域扩展和布局切换

---

## 0. 文档定位与规范用词

本文定义 Layout Plugin 如何接入网站 Shell。Layout 有权改变整个 Shell 的 DOM 结构、区域排列和响应式行为，但不能取代 Core 页面运行时。

- **MUST**：必须遵守。
- **MUST NOT**：禁止。
- **SHOULD**：默认应当遵守；偏离需说明原因。
- **MAY**：允许扩展。
- **P0**：第一版必须实现；**P1**：后续增强。

本文继承 Core Plugin Protocol 的 Manifest、pluginId、权限、生命周期和 Registry 规则，不重复定义插件安装机制。

# 1. 设计目标

Layout System 必须支持：

1. 通过安装 Layout Plugin 改变整个网站 Shell 结构。
2. 支持顶部导航、左侧导航、双栏、浮动导航、透明 Header 等布局形态。
3. 支持标准区域与插件扩展区域。
4. 允许 Feature 插件向公开 Slot 贡献内容。
5. 支持响应式布局和布局级配置。
6. 支持布局切换、预览、回滚和区域映射。
7. 保证 CorePageOutlet 始终存在，页面内容仍由 Page Runtime 渲染。

## 1.1 非目标

第一版不做：
- 在后台任意拖拽和编辑整个 Shell DOM 树；
- 允许 Layout 替换 Page Runtime 或 Page Renderer；
- 允许 Layout 直接修改其他插件组件内部结构；
- 允许 Layout 直接修改 Page Schema；
- 允许 Layout 插件绕过 Core API 读写业务数据；
- 允许 Layout 将任意 JS 写入布局配置。

# 2. 子系统职责

| 子系统 | 职责 |
|---|---|
| Layout System | Shell 结构、区域编排、响应式布局 |
| Theme System | 颜色、字体、边框、阴影、透明度等视觉 Token |
| Navigation Service | 导航项数据、层级、目标和启用状态 |
| Widget System | 页面功能组件的注册与解析 |
| Page Runtime | Page Schema 的解析和页面内容渲染 |
| Plugin Runtime | Layout Plugin 安装、授权、启用和卸载 |
| Layout Slot Registry | 管理公开区域中的扩展点和贡献项 |

Layout 决定“放在哪里、如何排列”；Theme 决定“看起来是什么样”；Navigation Service 决定“导航数据是什么”。

# 3. Shell Contract

## 3.1 Core Shell 必须提供的能力

Core 提供稳定 Shell Contract，至少包括：

- `CorePageOutlet`：页面主内容出口，必须存在且只能有一个主出口。
- `LayoutRegion`：标准区域渲染入口。
- `LayoutContext`：当前站点、路由、主题、设备断点等受限上下文。
- `NavigationContext`：只读导航数据及受控导航操作。
- `ThemeContext`：当前主题 Token 和主题元数据。
- `SlotRegistry`：区域扩展贡献查询。

Layout 可以决定 `CorePageOutlet` 的位置、容器宽度和周围结构，但不得替换、复制或绕过它。

## 3.2 标准区域

| Region ID | 用途 | 是否必需 |
|---|---|---:|
| `header` | 顶部品牌区、头部内容 | 否 |
| `primary-navigation` | 主导航呈现 | 否 |
| `sidebar` | 侧边区域 | 否 |
| `main` | 页面主内容 | 是 |
| `aside` | 主内容辅助区域 | 否 |
| `footer` | 页脚 | 否 |
| `overlay` | 弹层、抽屉、全局浮层 | 否 |

标准区域 ID 是跨 Layout 的兼容接口，不允许改变其含义。Layout 可以增加自定义 Region，但不得删除或重新定义 `main`。

## 3.3 Region 定义

概念类型：

```ts
type RegionId = string

interface LayoutRegionDefinition {
  id: RegionId
  label: string
  description?: string
  required?: boolean
  acceptsSlots?: boolean
  allowedContributionTypes?: string[]
  responsive?: boolean
}
```

Region 是 Layout 提供的区域，不等同于 Widget。Region 内可以渲染 Core 内容或 Slot Registry 中符合约束的贡献项。

# 4. LayoutDefinition

```ts
interface LayoutDefinition {
  id: string
  pluginId: string
  layoutVersion: string
  name: string
  description?: string
  componentEntry: string
  regions: LayoutRegionDefinition[]
  defaultConfig: Record<string, unknown>
  configSchema: object
  capabilities: LayoutCapabilities
}

interface LayoutCapabilities {
  responsive: boolean
  supportsTransparentHeader?: boolean
  supportsCollapsibleSidebar?: boolean
  supportsAside?: boolean
  supportsFooter?: boolean
  supportsOverlay?: boolean
}
```

约束：
- `id` 在所属插件内唯一，完整引用由 `pluginId + layoutId` 定位；`layoutVersion` 是 Layout Definition 的 SemVer。
- `pluginId` 必须对应已启用且已授权的 Layout Plugin。
- `component` 只能来自已注册插件入口，不得由数据库字符串动态执行。
- `defaultConfig` 必须符合 `configSchema`。
- `capabilities` 是能力声明，不代表自动启用所有能力。
- 一个 Layout 必须声明受保护的 `main` 逻辑区域，并在组件树中恰好渲染一次 `CorePageOutlet`；`main` 不接受普通 Slot Contribution。

> v1.1 退役说明：v1.0 示例中的 `LayoutDefinition.pluginId` 不再属于 v1.1 的 LayoutDefinition；Layout 归属由 Core Manifest 的 `contributes.layouts[]` 与 Registry 记录（`LayoutRef = pluginId/layoutId`）确定。v1.0 `LayoutCapabilities` 中的 `supportsTransparentHeader`、`supportsCollapsibleSidebar`、`supportsAside`、`supportsFooter`、`supportsOverlay` 字段已退役；v1.1 的 `capabilities` 仅保留 `responsive` 与 `ssr`（见 v1.1 B.2 与 `layout-definition.schema.json`）。

# 5. Layout Plugin Manifest 扩展

Layout Plugin 使用 Core Manifest，并增加 `layout` 扩展：

```json
{
  "manifestVersion": "1.1",
  "id": "com.personal.layout.vertical-sidebar",
  "name": "纵向侧边栏布局",
  "version": "1.0.0",
  "kind": "layout",
  "publisher": { "id": "com.personal", "name": "Personal CMS" },
  "compatibility": { "core": ">=1.1.0 <2.0.0", "pluginApi": "^1.1.0" },
  "runtime": { "admin": "none", "public": "nuxt-build" },
  "entry": { "public": "./dist/layout-entry.js" },
  "dependencies": { "plugins": [] },
  "permissions": ["layout.register"],
  "contributes": { "layouts": [{ "id": "vertical-sidebar", "definition": "./layout-definition.json" }] }
}
```

实际 Manifest Schema 以 Core Plugin Protocol 为准；此处展示 Layout 扩展字段，不得另建一套插件身份或生命周期。

# 6. LayoutContext

Layout 只接收完成授权和裁剪的上下文：

```ts
interface LayoutContext {
  site: {
    id: string
    name: string
  }
  route: {
    path: string
    pageId?: string
  }
  viewport: {
    breakpoint: "mobile" | "tablet" | "desktop"
  }
  theme: {
    id: string
    tokens: Record<string, string>
  }
  navigation: NavigationContext
  config: Record<string, unknown>
}
```

禁止向 LayoutContext 注入：
- 数据库连接；
- 其他插件内部 Store；
- 任意文件系统访问；
- 后端密钥或访问令牌；
- 不受限的 Core 内部对象。

# 7. Vue 渲染约定

概念示例：

```vue
<template>
  <div class="site-layout site-layout--vertical">
    <LayoutRegion name="sidebar" />
    <div class="site-layout__content">
      <LayoutRegion name="header" />
      <main class="site-layout__main">
        <CorePageOutlet />
      </main>
      <LayoutRegion name="footer" />
    </div>
    <LayoutRegion name="overlay" />
  </div>
</template>
```

约束：
- `CorePageOutlet` 必须存在且只能存在一个。
- 不得自行再次解析 Page Schema。
- 不得把页面 Widget 当作 Layout 内部私有组件直接 import。
- Layout 不得把其他插件组件实例保存到全局变量。
- Region 渲染必须经过 Core Region/Slot API。

# 8. Layout Slot Protocol

Slot 用于让 Feature 插件向 Layout 公开区域贡献内容。

```ts
interface LayoutSlotContribution {
  id: string
  pluginId: string
  region: RegionId
  componentRef: string
  order?: number
  visibility?: {
    breakpoints?: Array<"mobile" | "tablet" | "desktop">
  }
  config?: Record<string, unknown>
}
```

规则：
1. 贡献项必须通过 LayoutSlotRegistry 注册。
2. 必须指定目标 Region。
3. Region 不存在或不接受该类型时，注册失败或进入待处理状态。
4. Layout 可控制排列与可见性，不得修改贡献组件的内部状态。
5. 插件禁用时，其 Slot 贡献必须注销。
6. 插件卸载后，持久化配置不得变成不可解释的数据；应标记缺失并允许管理员处理。

# 9. Navigation 集成

Navigation Service 负责导航数据，Layout 负责渲染。

建议统一数据：

```ts
interface NavigationItem {
  id: string
  label: string
  type: "internal" | "external" | "anchor"
  target: string
  icon?: string
  enabled: boolean
  children?: NavigationItem[]
}
```

Layout 可选择横向、纵向、折叠或浮动呈现，但不得自行复制维护另一份导航数据。

`navigation.read` 控制读取；如 Layout 不需要修改导航，则不应申请 `navigation.write`。

# 10. Layout Preset

Preset 是同一 Layout 内的预设配置，不是独立插件。

示例：
- `horizontal`
- `vertical`
- `floating`
- `centered`
- `transparent-header`

判断规则：
- 仅参数变化：使用 Preset。
- Shell 区域、DOM 结构或区域排列发生显著变化：使用新的 Layout Plugin。
- 不允许把大量结构分支堆进一个 Layout，以“配置项”伪装多套完全不同布局。

# 11. Theme 协作与样式边界

- Layout 负责结构、定位、尺寸关系和响应式行为。
- Theme 负责颜色、字体、圆角、阴影、透明度、模糊等视觉 Tokens。
- Layout 必须优先使用 Theme Tokens。
- Layout 样式必须命名空间化，例如 `.site-layout--vertical`。
- 不得使用无作用域的全局选择器修改其他插件组件。
- 透明 Header：Layout 决定悬浮/覆盖 Hero 的结构；Theme 提供透明度、模糊和颜色。
- 样式优先级遵循 Theme SDK 文档定义的统一规则。

# 12. 响应式规则

统一断点：
- Mobile：宽度 `< 768px`
- Tablet：`768px–1023px`
- Desktop：`>= 1024px`

规则：
- Layout 必须声明 `responsive` 能力。
- Desktop 区域结构不得简单缩小后强行塞入 Mobile。
- Mobile 可将 Sidebar 转为 Drawer、折叠区或隐藏区，但必须有明确交互入口或可访问性策略。
- `main` 在所有断点都必须可访问。
- 区域隐藏不能导致其中配置和贡献数据被删除。

# 13. 布局切换与 Region Mapping

布局切换只改变活动 Layout 及其配置，不得修改：
- Page Schema / Page Revision；
- Widget Config；
- Theme Config；
- Navigation Config；
- 页面业务数据。

当旧 Layout 的区域在新 Layout 中不存在时：
1. 尝试使用显式 Region Mapping。
2. 无映射时保留原配置，不得静默删除。
3. 后台提示哪些区域暂未呈现。
4. 管理员可以重新映射、保留为未映射或明确删除。

示例：

```json
{
  "fromLayout": "two-column",
  "toLayout": "vertical-sidebar",
  "mappings": {
    "aside": "sidebar",
    "header": "header",
    "main": "main"
  }
}
```

# 14. 管理后台要求

P0：
- 已安装布局列表；
- 布局详情与兼容性；
- 当前活动布局；
- 启用/切换布局；
- 布局配置表单；
- 切换前预览；
- 依赖和权限提示；
- 切换失败回滚；
- Region 未映射提示。

P1：
- Layout Editor；
- 可视化区域树；
- 更多预设；
- 布局历史版本；
- 页面级布局覆盖。

第一版不得把任意拖拽编辑 Shell DOM 作为前置条件。

# 15. 数据模型建议

- `site_layout`：已安装 Layout 元数据和状态。
- `site_layout_config`：Layout 配置及 Schema 版本。
- `site_layout_revision`：布局配置历史版本。
- `site_layout_slot_config`：持久化 Slot 贡献配置或映射。
- `site_layout_active`：站点当前活动 Layout（也可合并到站点设置）。

运行时组件注册由 Registry 管理，不建议将 Vue 组件实例或函数写入数据库。

# 16. 生命周期与异常

- 启用前校验插件权限、依赖、LayoutDefinition 和 `main` Region。
- 切换前校验配置 Schema。
- 切换失败时恢复旧 Layout 和旧配置。
- Layout 渲染异常必须有 Core Error Boundary，不能使整个 Public App 白屏。
- 当前 Layout 插件禁用或缺失时，自动回退 Core 内置 `layout-default`，同时保留原配置并提示管理员。
- 缺失 Slot 贡献显示可诊断占位或安全忽略，不得执行未知代码。

# 17. P0 / P1

P0：
- Layout Registry；
- Core 内置 Default Layout；
- Layout Plugin 注册；
- 标准 Region；
- CorePageOutlet 约束；
- LayoutContext；
- Layout Config Schema；
- NavigationContext；
- Slot Registry 基础能力；
- 布局切换、预览和失败回滚；
- Region Mapping 基础处理；
- 缺失 Layout 回退。

P1：
- Layout Editor；
- 页面级 Layout；
- 更多动态区域编排；
- Layout 市场；
- 可视化 Slot 管理。

# 18. 验收标准

1. 安装并启用纵向 Sidebar Layout 后，整个 Shell 可改变为侧边栏结构。
2. 所有 Layout 都恰好渲染一个 `CorePageOutlet`。
3. 切换 Layout 不改变 Page Schema 和 Widget Config。
4. 导航数据不因 Layout 切换而丢失。
5. 不存在的旧 Region 配置被保留并提示。
6. 禁用 Layout Plugin 后可回退默认 Layout。
7. Slot 贡献可以按 pluginId 注销。
8. Mobile/Tablet/Desktop 下主内容均可访问。
9. Layout 无法访问其他插件私有 Store。
10. Layout 渲染异常不会导致整个站点不可用。

# 19. 编码防跑偏红线

- 不得把 Layout 简化为 Header/Nav 皮肤配置。
- 不得允许 Layout 替换 Page Runtime。
- 不得在 Layout 内复制 Page Renderer。
- 不得把 Navigation 数据写死在 Layout 插件里。
- 不得让 Feature 插件直接注入其他插件组件内部。
- 不得把 Theme Tokens 与 Layout 结构混为一体。
- 不得在切换布局时重写页面 Schema。
- 不得静默丢弃未映射 Region 数据。
- 不得将 Layout 插件配置当作可执行代码。
- 不得绕过 Core Plugin Protocol 管理 Layout 插件。

后续 AI 编码任务必须遵循本文件与 Core Plugin Protocol；协议不足时先提交最小变更提案，不得自行扩展权限或架构边界。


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


## B. v1.1 Shell / Region / Slot 强制契约

### B.1 `main` 是受保护的 Core Outlet，不是普通 Region

标准区域集合为 `header`、`primary-navigation`、`sidebar`、`main`、`aside`、`footer`、`overlay`。其中 `main` 是受保护的逻辑区域：Layout Definition 必须声明 `main`，但 Layout Vue 树必须且只能渲染一次 `<CorePageOutlet />`。不得用 `<LayoutRegion name="main" />` 替代它，也不得在普通 Slot Contribution 中注册到 `main`。CorePageOutlet 由 Core 提供，内部 Page Runtime 由 Core 控制。

Layout 可以决定 CorePageOutlet 在 DOM 中的位置、容器和周围结构，但不得替换、复制、包裹出第二份或自行解析 Page Schema。Core 在 Layout 启用和渲染时必须检测 outlet 数量；数量不是 1 时拒绝激活该 Layout 并回退上一个活动 Layout。

### B.2 唯一 Layout Contribution 结构

Layout Plugin 必须遵循 Core Manifest。`contributes.layouts[]` 的每项包含 `id`、`definition`（包内 JSON 定义文件路径）；定义文件包含 `id`、`layoutVersion`、`componentEntry`、`regions`、`capabilities`、`configSchema`、`defaultConfig` 和 `presets`。组件入口不是插件级 `entry`，不得再添加顶层 `layout` 或插件级 `layout.entry` 字段。`LayoutDefinition` 不包含 `pluginId`，插件归属由 Manifest/Registry 确定。

```ts
type LayoutRef = `${string}/${string}` // pluginId/layoutId
interface LayoutDefinition {
  id: string
  layoutVersion: string
  componentEntry: string
  regions: LayoutRegionDefinition[] // 必须恰好声明一个 protected main
  capabilities: { responsive: boolean; ssr: boolean }
  configSchema: JsonSchema
  defaultConfig: Record<string, JsonValue>
  presets?: LayoutPresetDefinition[]
}
interface LayoutRegionDefinition {
  id: string
  role: 'header'|'primary-navigation'|'sidebar'|'aside'|'footer'|'overlay'|'main'|'custom'
  accepts: Array<'widget-ref'|'core-slot-ref'>
  multiple: boolean
  required?: boolean
}
```

`main` 必须 `required: true`、`accepts: []`，不得允许 Slot contribution；其实际内容由 CorePageOutlet 输出。标准区域必须兼容；Layout 可以增加自定义 Region（`role: "custom"`），但自定义 Region 不得伪装成标准 Region。

### B.3 Slot Component Ref

禁止自由字符串 `componentRef`。P0 仅允许两种引用：`{ type: "widget", pluginId, widgetId, widgetVersionRange }` 或 `{ type: "core", componentId }`。Core Slot Component 必须来自 Core 白名单。Widget 引用必须经过 Widget Registry、插件权限和可见性校验；不得直接引用另一个插件的 Vue 文件路径或内部组件。

Slot 持久化配置只保存引用、区域、顺序、可见性和 JSON config，不保存组件实例。插件禁用时 Registry contribution 注销，但配置保留为 Missing Contribution。

### B.4 Preset 与 Config

Preset 是 LayoutDefinition 中声明的静态预设，具有稳定 `presetId` 和受 Schema 校验的配置覆盖。用户选择 Preset 时，Core 将其解析并合并为普通 Layout Config 快照；运行时不依赖一个会随插件版本变化的隐式 preset 指针。保存 `layoutDefinitionVersion` 和 `configVersion`。升级 Preset 不自动改写站点已保存配置。

### B.5 Layout 切换事务

切换前检查插件 enabled、trust、权限、LayoutDefinition、Outlet 约束、configSchema、依赖和 Region Mapping。先在隔离预览环境构建新 Layout；通过健康检查后原子切换 active pointer。失败时保留旧指针和旧配置。区域迁移只生成映射草稿，不得静默删除未映射配置。

## C. P0 / P1 修订

P0：Core Default Layout；一个可信 Sidebar Layout Plugin；标准 Region；唯一 CorePageOutlet；Layout Config Schema；Slot 仅 WidgetRef/CoreSlotRef；Preset 快照；切换预览和回滚；缺失贡献降级。

P1：第三方隔离 Layout 执行；完整 Layout Editor；页面级 Layout；任意 Shell DOM 可视化拖拽；跨布局自动推断 Region Mapping。

## D. 编码红线补充

- 不得把 `main` 当成可插拔普通 Region。
- 不得让 Layout 插件渲染零个或多个 CorePageOutlet。
- 不得在 Layout SDK 重复定义插件级 Manifest、trustLevel 或生命周期。
- 不得把任意字符串或文件路径当作 Slot componentRef。
- 不得在切换 Layout 时修改 Page Schema、Widget Config、Theme Config 或 Navigation 数据。
