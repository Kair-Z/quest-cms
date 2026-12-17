# Widget SDK（页面功能组件协议）设计规范

> 版本：v1.1（基于 v1.0 修订）  
> 状态：P0 条件性实现基线（架构基线；待 v1.1 交叉验收冻结）
> 依赖：Core Plugin Protocol v1.1、Page Schema v1.1  
> 适用范围：页面构建器中的业务组件注册、配置、渲染与扩展

---

## 0. 文档定位

Widget 是可被 Page Schema 引用、可在页面中重复使用的功能组件。Widget 可以由 Feature Plugin 或符合协议的其他插件贡献。

Widget 不是页面模板，不是 Layout，不是任意 Vue 组件拖拽容器，也不是业务数据本身。

规范用词：MUST 为强制；MUST NOT 为禁止；SHOULD 为默认要求；MAY 为允许。P0 为第一版必须交付。

# 1. 设计目标与非目标

目标：
- 插件可以向 Widget Registry 注册页面组件；
- Page Schema 只保存 Widget 引用与配置；
- Page Builder 根据 Schema 自动生成属性面板；
- Widget 在 Public App 和 Editor Preview 中有明确运行模式；
- Widget 通过受限 Context 获取平台能力；
- Widget 缺失、禁用或版本不兼容时可安全降级；
- 配置版本可迁移，且不自动篡改已发布页面快照。

非目标：
- 不允许 Widget 执行任意数据库查询；
- 不允许 Widget 直接操作其他 Widget 的内部状态；
- 不允许 Widget 修改全站 Router、Layout 或 Theme；
- 不把 Vue 实例、函数、DOM 节点写入 Page Schema；
- 第一版不做任意代码可视化编程；
- 不要求每个 Widget 都支持 SSR，但必须明确声明能力。

# 2. 核心概念

| 概念 | 含义 |
|---|---|
| Widget | 页面中的功能组件 |
| WidgetDefinition | Widget 的注册定义 |
| Widget Registry | 根据 pluginId/widgetId 查找定义和组件 |
| Widget Config | 某个 Widget 实例的业务配置 |
| Widget Style | 某个 Widget 实例的局部样式覆盖 |
| WidgetContext | Core 注入的受限运行上下文 |
| Widget Instance | Page Schema 中一个具体 Widget 节点 |
| Config Migration | Widget 配置版本迁移 |

Widget 定义属于插件代码；Widget 实例配置属于页面数据。

# 3. Widget ID 与引用

Widget 全局引用使用：

`pluginId/widgetId`

示例：`com.example.blog/latest-posts`

规则：
- `pluginId` 必须是已安装插件的稳定 ID。
- `widgetId` 在所属插件内唯一且稳定。
- Widget ID 发布后不得随意重命名；重命名必须提供迁移映射。
- Page Schema 不保存组件文件路径或动态 import 字符串。
- Registry 将稳定引用解析为已注册组件。

# 4. WidgetDefinition

```ts
interface WidgetDefinition {
  id: string
  pluginId: string
  widgetVersion: string
  name: string
  description?: string
  category: string
  component: unknown
  configSchema: object
  defaultConfig: Record<string, unknown>
  capabilities: WidgetCapabilities
  configVersion: number
  styleSchema?: object
  defaultStyle?: Record<string, unknown>
}

interface WidgetCapabilities {
  repeatable: boolean
  nestable: boolean
  responsive: boolean
  ssrMode: 'ssr' | 'client-only' | 'ssr-required'
  editorPreview: boolean
}
```

规则：
- `componentEntry` 由 Registry Loader 解析并管理，不能从数据库任意路径加载。
- `defaultConfig` 必须通过 `configSchema` 校验。
- `configVersion` 必须为正整数。
- `capabilities` 决定 Builder 是否允许重复、嵌套、响应式配置等操作。
- 未声明 `repeatable` 的 Widget 默认不可在同一页面重复放置；具体是否全站重复由产品策略确定。
- `nestable` 为 false 时，不能作为容器承载子节点。

# 5. Config Schema

Widget 必须提供可机器校验的配置 Schema。推荐采用 JSON Schema 子集，平台统一支持字段类型、必填、默认值、枚举、范围、长度、描述和分组。

示例：

```json
{
  "type": "object",
  "properties": {
    "title": {
      "type": "string",
      "title": "区块标题",
      "default": "最新文章"
    },
    "limit": {
      "type": "integer",
      "title": "显示数量",
      "minimum": 1,
      "maximum": 20,
      "default": 5
    },
    "showCover": {
      "type": "boolean",
      "title": "显示封面",
      "default": true
    }
  },
  "required": ["limit"],
  "additionalProperties": false
}
```

约束：
- 第一版只支持平台明确实现的 Schema 关键字。
- 不支持 `eval`、任意表达式、远程 Schema 或任意 JS 控件。
- `additionalProperties` 默认按 false 处理，防止未知配置悄悄混入。
- 配置表单组件由 Core 根据 Schema 生成；插件可在后续 SDK 申请受控自定义控件。
- Schema 变化必须有 `configVersion` 和迁移函数。

# 6. Page Schema 中的 Widget 节点

Widget 实例结构由 Page Schema 统一定义，Widget SDK 只约定其引用与配置语义：

```json
{
  "id": "node_01",
  "type": "widget",
  "widgetRef": {
    "pluginId": "com.example.blog",
    "widgetId": "latest-posts",
    "pluginVersion": "1.2.0",
    "widgetVersion": "1.0.0",
    "configVersion": 1
  },
  "config": { "title": "最新文章", "limit": 5 },
  "style": { "tokens": {} }
}
```

注意：完整节点字段、布局父子关系、响应式结构由 Page Schema 文档定义。此处不得另造第二套页面节点协议。

# 7. Config 与 Style 分离

- `config` 决定功能行为和业务展示数据查询条件。
- `style` 决定实例级展示覆盖。
- 颜色、字体等通用视觉属性优先使用 Theme Tokens。
- Widget 不能把视觉样式混入业务配置。
- Widget 不得在运行时修改自身持久化配置；编辑态由 Editor Store 统一修改。
- Public Runtime 只读取已发布页面快照，不直接保存配置。

样式优先级由 Theme SDK 统一定义；Widget 局部覆盖属于较高优先级，但不得破坏平台安全和可访问性要求。

# 8. WidgetContext

```ts
interface WidgetContext {
  mode: "editor" | "preview" | "public"
  site: {
    id: string
  }
  page: {
    id: string
    revisionId?: string
  }
  theme: {
    id: string
    tokens: Record<string, string>
  }
  viewport: {
    breakpoint: "mobile" | "tablet" | "desktop"
  }
  api: WidgetApiClient
  events: WidgetEventClient
}
```

约束：
- Context 由 Core 创建，不允许插件自行伪造权限。
- `api` 只能调用已授权、已公开的 API。
- Widget 不能直接访问数据库或其他插件内部 Store。
- Editor 模式可以提供选中、聚焦等编辑能力，但不能把 Editor 内部 Store 完整暴露给插件。
- Public 模式不得暴露编辑器操作。
- 敏感凭证不得出现在 WidgetContext。

# 9. 数据获取与业务边界

Widget 可以：
- 调用本插件公开 API；
- 调用 Core 提供的公共读取 API；
- 通过受控服务读取数据；
- 根据配置展示列表、详情或统计。

Widget 不得：
- 直接连接数据库；
- 直接请求其他插件未公开接口；
- 依赖其他插件私有数据表；
- 在组件挂载时执行无上限请求；
- 将访问密钥硬编码在前端；
- 以客户端隐藏按钮作为写权限控制。

数据权限必须在后端服务执行。Widget 的 `configSchema` 不能被视为 API 授权机制。

# 10. Editor / Preview / Public 三种模式

| 模式 | 用途 | 约束 |
|---|---|---|
| `editor` | Page Builder 画布 | 可显示选中边框、占位数据、编辑提示 |
| `preview` | 发布前预览 | 尽量接近 Public，不允许保存页面 |
| `public` | 访客访问 | 不包含编辑器 UI 和编辑能力 |

Widget 必须根据 mode 调整行为：
- Editor 中不能因为真实 API 数据暂时不可用而使画布无法编辑。
- Preview 应尽可能使用与 Public 相同的渲染逻辑。
- Public 不得加载编辑器脚本和管理权限。
- 仅在 Editor 模式展示的辅助 UI 不得进入发布快照。

# 11. 响应式能力

若 `responsive=true`：
- Widget 可声明可配置的断点属性；
- 页面 Schema 保存断点配置，不保存运行时计算结果；
- 缺省断点继承通用配置；
- Builder 负责编辑和校验；
- Widget 负责按 Context 渲染。

若 `responsive=false`，Builder 不得向该 Widget 提供虚假的独立断点配置入口。

断点统一为 Mobile `<768px`、Tablet `768–1023px`、Desktop `>=1024px`。

# 12. 嵌套与重复

- `repeatable` 控制同一页面是否允许出现多个实例。
- `nestable` 控制该 Widget 是否可以作为容器。
- 普通业务 Widget 默认不可嵌套。
- Core Layout 节点负责承载通用布局；不要把 Grid、Flex 等通用结构重复实现成大量业务 Widget。
- 防止无限嵌套：Page Schema 校验必须有最大深度和节点数量限制。

# 13. Widget 注册、禁用和缺失处理

注册：
1. 插件必须已启用；
2. 必须声明 `widget.register`；
3. WidgetDefinition 必须校验；
4. ID 不得冲突；
5. 注册项必须带 pluginId/version；
6. Registry 提交成功后 Builder 才能显示该 Widget。

禁用：
- 注销该插件所有 Widget 注册项；
- 已发布页面中引用该 Widget 时，渲染 Missing Widget 安全占位；
- 不得删除页面节点和配置。

卸载：
- 检查草稿、发布版本和模板引用；
- 提示引用位置；
- 默认保留页面 Schema；
- 管理员可先替换 Widget、保留缺失节点或明确删除。

Missing Widget 至少展示：缺失插件/Widget 标识、原节点保留状态、管理员处理提示。Public 端可按策略隐藏不可用内容或显示安全占位，不能泄露内部错误堆栈。

# 14. 配置迁移

Widget 新版本修改配置时：
- 提升 `configVersion`；
- 提供从旧版本到新版本的确定性迁移；
- 迁移输入输出必须可校验；
- 迁移应先作用于草稿副本；
- 迁移失败保留原配置；
- 迁移结果需预览和验证；
- 不自动改写已发布页面快照。

迁移函数不得访问网络、系统时间、随机数或其他插件私有状态，以保证结果可重复。

# 15. Widget Registry API 概念

```ts
interface WidgetRegistryClient {
  register(definition: WidgetDefinition): RegistrationResult
  unregister(widgetRef: string): void
  get(widgetRef: string): WidgetDefinition | undefined
  listByPlugin(pluginId: string): WidgetDefinition[]
}
```

此为 SDK 概念接口，实际实现必须遵守 Core Plugin Protocol 的注册授权、唯一性和批量注销规则。

# 16. 性能与稳定性

- Widget 应避免无必要的全局监听和重复请求。
- 同一页面重复 Widget 的数据请求可由 API 层按需缓存，但不得共享可变组件内部状态。
- Widget 应处理空数据、加载中、错误和权限不足状态。
- 单个 Widget 异常必须由 Error Boundary 隔离。
- 不得阻塞页面其余 Widget 渲染。
- Widget 的数据量、请求频率和节点复杂度应有平台级限制。

# 17. P0 / P1

P0：
- WidgetDefinition；
- Widget Registry；
- Widget ID 规则；
- JSON Schema 配置表单基础子集；
- Config/Style 分离；
- WidgetContext；
- Editor/Preview/Public 模式；
- repeatable/nestable/responsive/ssrMode 能力声明；
- Missing Widget；
- Config Version；
- 禁用和卸载引用检查。

P1：
- 自定义属性控件 SDK；
- Widget 性能监控；
- Widget 预览缩略图；
- 更丰富的响应式属性；
- Widget 版本兼容工具；
- SSR 优化与缓存策略。

# 18. 验收标准

1. Feature 插件可以注册 Widget，Builder 能发现它。
2. Builder 根据 Config Schema 生成属性表单。
3. Widget 节点只保存稳定引用、配置和样式数据。
4. Widget 不可直接访问数据库或其他插件私有 Store。
5. Editor、Preview、Public 三种模式行为边界正确。
6. 插件禁用后，Registry 中对应 Widget 被注销。
7. 已有页面引用禁用 Widget 时不会导致整页崩溃。
8. 配置迁移失败时原配置保留。
9. Widget 异常不会拖垮整页。
10. 响应式配置符合统一断点规则。

# 19. 编码防跑偏红线

- 不得把 Vue 组件对象写入 Page Schema。
- 不得在 Page Schema 中保存任意 JS、函数或表达式。
- 不得把 Widget Config 与 Style 混为一体。
- 不得让 Widget 直接修改 Editor Store 或数据库。
- 不得让 Widget 绕过 Core API。
- 不得把 `widgetId` 当作全局唯一而忽略 `pluginId` 命名空间。
- 不得因插件禁用而删除页面节点。
- 不得自动迁移线上已发布快照。
- 不得让插件通过自定义 Schema 关键字执行代码。
- 不得让 Widget 直接 import 其他插件内部组件。

若需求无法在当前协议下实现，先提交协议变更提案，说明兼容性、权限和迁移影响，等待确认后再编码。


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


## B. v1.1 Widget Definition 与引用版本契约（P0）

### B.1 唯一引用格式

Widget 的稳定引用为 `widgetRef = pluginId + "/" + widgetId`。Page Schema 中必须保存结构化引用，至少包含 `pluginId`、`widgetId`、`pluginVersion`、`widgetVersion`、`configVersion`。不得用一个 `version` 同时表达插件包、Widget 定义和配置结构版本。

### B.2 Definition 必需字段

```ts
interface WidgetDefinition {
  id: string
  widgetVersion: string           // SemVer
  componentEntry: string          // 插件包内组件入口
  name: string
  category: string
  configSchema: JsonSchema
  defaultConfig: Record<string, JsonValue>
  configVersion: number
  capabilities: {
    repeatable: boolean
    nestable: boolean
    responsive: boolean
    ssrMode: 'ssr' | 'client-only' | 'ssr-required'
    editorPreview: boolean
  }
  compatibility: {
    supportedConfigVersions: number[]
    supportedWidgetVersions?: string[]
  }
  styleSchema?: JsonSchema
}
```

`category` 是必填字符串字段（`WidgetDefinition` Schema 的 `required` 包含 `category`），缺少 `category` 的定义必须拒绝注册。v1.1 `WidgetDefinition` 不包含 `pluginId`，插件归属由 Core Manifest 与 Registry 记录确定；v1.0 示例中的 `pluginId`、`description` 不属于 v1.1 Definition 字段。

Definition 通过 Core Manifest 的 `contributes.widgets[].definition` 文件声明，运行时由 Widget Registry Loader 加载组件入口。SDK 不得创建独立插件 Manifest。Registry 只在插件 Enabled 且 `widget.register` 授权有效时注册。

### B.3 repeatable / nestable 语义

`repeatable` 指同一页面允许出现多个实例；不表示全站数量。若为 false，Page Service 在同一 Page Schema 内拒绝第二个相同 widgetRef。`nestable` 指 Widget 可作为父容器并持有 children；P0 普通业务 Widget 必须为 false。P0 不允许第三方 Widget 自定义任意父子规则。

### B.4 渲染模式权限

| 模式 | 允许能力 |
|---|---|
| Editor | 读取编辑态 config、调用受限 Builder API；不得直接持久化 |
| Preview | 使用预览数据和只读 API；不得产生业务写入 |
| Public | 仅公开数据 API；不得读取草稿、后台数据或管理权限 |

服务端 API 必须独立鉴权，不能依赖 WidgetContext 的 mode 字段作为唯一安全控制。WidgetContext 不得暴露 DB、其他插件 Store、全局 Router 写权限或密钥。

### B.5 Missing Widget 默认行为

Public Runtime 默认以安全占位替代缺失/不兼容 Widget，不输出堆栈和内部路径；管理员可在站点设置中对特定 Widget 类型选择隐藏策略。发布校验必须提示缺失引用；P0 默认允许发布但需管理员显式确认，若该 Widget 被标记为页面必需能力则阻止发布。节点原始引用、config、style 必须保留。

### B.6 配置迁移

迁移定义必须声明 `fromConfigVersion`、`toConfigVersion`、迁移器 ID 和目标 Schema。迁移函数必须确定性、无网络、无随机、无系统时间、无其他插件私有状态。迁移只对草稿副本运行，成功后重新校验、预览并保存；失败保留旧配置。P0 只要求提供兼容读取和 Missing Widget；自动化迁移流程按 Page SDK 的 P0 约束实施，复杂迁移工具可列 P1。

## C. P0 / P1 修订与红线

P0：Registry Loader；Definition 校验；WidgetRef 结构化字段；configSchema 表单；Editor/Preview/Public 权限分层；repeatable 同页语义；Missing Widget；错误边界；响应式统一断点。

P1：第三方 iframe Widget；多版本并存；高级迁移编辑器；跨 Widget 消息协议扩展。

不得将插件版本与 Widget 版本混用；不得在 Page Schema 存组件路径；不得让 Widget 直接改 Editor Store 或 DB；不得通过自定义 Schema 关键字执行代码；不得自动迁移已发布快照。
