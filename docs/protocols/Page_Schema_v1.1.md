# Page Schema（页面结构协议）设计规范

> 版本：v1.1（基于 v1.0 修订）  
> 状态：P0 条件性实现基线（架构基线；待 v1.1 交叉验收冻结）
> 依赖：Core Plugin Protocol v1.1、Layout SDK v1.1、Widget SDK v1.1  
> 适用范围：页面结构持久化、编辑、校验、渲染、发布和版本迁移

---

## 0. 文档定位

Page Schema 是页面内容结构的**数据协议**。它描述页面由哪些 Section、Layout 节点和 Widget 实例组成，以及它们的配置与样式。

Page Schema 不是：
- Vue 组件实例；
- 任意 HTML/JS 执行容器；
- 数据库业务记录的替代品；
- 网站 Shell Layout；
- Theme 定义；
- Template 的另一套格式。

模板直接复用 Page Schema。Page Builder 编辑 Page Schema；Page Runtime 读取已发布 Page Schema。

规范用词：MUST 强制；MUST NOT 禁止；SHOULD 默认要求。P0 为第一版必须实现。

# 1. 核心原则

1. Schema 只存数据，不存可执行代码。
2. 每个节点有稳定且唯一的 `id`。
3. 节点类型必须来自 Core 允许的节点类型。
4. Widget 节点通过 `pluginId/widgetId` 引用组件。
5. `config` 与 `style` 分离。
6. 页面草稿与发布版本分离。
7. 发布版本不可被编辑操作原地修改。
8. Schema 必须经过结构、能力、配置和权限校验。
9. 未知节点或缺失 Widget 必须安全降级。
10. Schema 迁移必须有明确版本和可回滚副本。

# 2. 页面层级

统一结构：

```text
Page
└── Section
    └── Layout Node
        ├── Layout Node
        │   └── Widget
        └── Widget
```

概念解释：
- **Page**：页面元信息和根节点集合。
- **Section**：页面纵向内容分区，可配置背景、宽度、间距等。
- **Layout Node**：Core 内置布局结构，例如 Container、Grid、Flex、Columns、Spacer、Divider。
- **Widget**：插件提供的业务功能组件。

不允许把网站 Header、Sidebar、Footer 等 Shell 区域直接作为普通 Page 节点；它们属于 Layout SDK。

# 3. Schema 顶层结构

```json
{
  "schemaVersion": "1.1",
  "root": {
    "id": "root_01",
    "type": "page-root",
    "config": { "pageType": "home" },
    "children": [
      {
        "id": "section_hero",
        "type": "section",
        "config": { "containerWidth": "wide", "verticalSpacing": "large" },
        "style": { "tokens": { "background": "surface" } },
        "children": [
          {
            "id": "widget_latest_posts_01",
            "type": "widget",
            "widgetRef": {
              "pluginId": "com.example.blog",
              "widgetId": "latest-posts",
              "pluginVersion": "1.2.0",
              "widgetVersion": "1.0.0",
              "configVersion": 1
            },
            "config": { "title": "最新文章", "limit": 5 },
            "style": {}
          }
        ]
      }
    ]
  }
}
```

说明：
- `schemaVersion` 固定为 `1.1`，是 Page Schema 协议版本，不等同于页面 Revision 号。
- 页面草稿/发布状态以 Page Service 的版本记录为准；Schema 不保存权威 Page ID、Slug、状态或数据库时间戳；导出元数据只能放在 `exportMetadata` 中。
- 时间戳由服务端管理，不应依赖浏览器时钟作为权威时间。

# 4. 节点基础协议

```ts
interface BaseNode {
  id: string
  type: string
  children?: PageNode[]
}

type PageNode =
  | PageRootNode
  | SectionNode
  | ContainerNode
  | GridNode
  | FlexNode
  | ColumnsNode
  | SpacerNode
  | DividerNode
  | WidgetNode
```

所有节点必须：
- 有唯一 ID；
- 类型在当前 Schema 版本支持列表内；
- 满足父子关系约束；
- 不超过节点数量和嵌套深度限制；
- 不包含未知可执行字段。

# 5. Core 内置节点

## 5.1 PageRoot

页面唯一根节点，只能包含 Section 节点。

## 5.2 Section

页面的主要纵向分区，可包含布局节点或 Widget。

```json
{
  "id": "section_hero",
  "type": "section",
  "config": {
    "containerWidth": "wide",
    "verticalSpacing": "large"
  },
  "style": {
    "backgroundToken": "surface"
  },
  "children": []
}
```

## 5.3 Container

提供内容宽度约束和水平居中。

## 5.4 Grid

提供网格布局，第一版建议 12 列系统，可嵌套。每个子项通过布局配置声明列跨度，不允许任意绝对定位作为默认布局方式。

## 5.5 Flex

提供行/列方向、对齐、间距和换行能力。

## 5.6 Columns

提供语义化多列布局，可在不同断点改变列数或堆叠方式。

## 5.7 Spacer / Divider

分别提供间距和分隔线。其配置必须有最大值、最小值限制。

通用布局节点的配置 Schema 由 Core 维护，不应由第三方插件重复注册同名节点。

# 6. Widget Node

```json
{
  "id": "widget_latest_posts_01",
  "type": "widget",
  "widgetRef": {
    "pluginId": "com.example.blog",
    "widgetId": "latest-posts",
    "pluginVersion": "1.2.0",
    "widgetVersion": "1.0.0",
    "configVersion": 1
  },
  "config": {
    "title": "最新文章",
    "limit": 5
  },
  "style": {
    "spacing": "normal"
  }
}
```

规则：
- Widget 引用必须由 Widget Registry 解析。
- Schema 不保存组件文件路径。
- `widgetRef.pluginVersion` 是创建时插件包 SemVer 快照，仅用于诊断和兼容审查，不要求多版本并行加载。
- `widgetRef.widgetVersion` 是 Widget Definition 自身的 SemVer。
- `widgetRef.configVersion` 是该实例配置结构的正整数版本。
- 三者语义不同，必须分别保存和校验。
- Widget 缺失时保留整个节点及其配置。

# 7. Config、Style 和 Responsive

- `config`：功能参数，如文章数量、数据过滤条件、标题内容。
- `style`：视觉属性，如间距、背景 Token、圆角等级。
- `responsive`：按断点覆盖的布局或样式值。

建议结构：

```json
{
  "style": {
    "padding": "medium",
    "backgroundToken": "surface"
  },
  "responsive": {
    "mobile": {
      "columns": 1
    },
    "tablet": {
      "columns": 2
    },
    "desktop": {
      "columns": 3
    }
  }
}
```

规则：
- 响应式断点固定为 Mobile `<768px`、Tablet `768–1023px`、Desktop `>=1024px`。
- 缺省断点继承通用值。
- 只允许 Schema 明确支持的响应式字段。
- 禁止存任意 CSS 字符串、脚本或动态表达式。
- 如提供少量自定义 CSS 能力，必须采用受限白名单和作用域机制；第一版不开放任意 CSS 注入。

# 8. Schema 校验

保存草稿和发布前均必须校验：

1. JSON 格式；
2. `schemaVersion` 是否支持；
3. 节点 ID 唯一；
4. 节点类型合法；
5. 父子结构合法；
6. 最大节点数、最大深度；
7. Grid/Flex/Columns 配置范围；
8. Widget 是否存在或是否允许缺失；
9. Widget Config Schema；
10. Widget Config Version；
11. Style/Responsive 字段白名单；
12. 禁止可执行内容和危险 URL；
13. 页面类型与允许节点能力匹配。

发布校验比草稿保存更严格。若有缺失 Widget，平台应按发布策略阻止发布或要求管理员明确接受缺失状态，不得静默忽略。

# 9. ID 规则

- Page ID、Node ID 全局或在明确作用域内唯一，推荐全局唯一。
- 每个节点 ID 创建后保持稳定。
- 复制节点时必须生成新的节点 ID，并递归重建所有子节点 ID。
- 模板应用时必须重建 Page ID 和所有 Node ID。
- 撤销/重做必须保留原节点身份，不得每次渲染随机生成 ID。
- ID 不承担权限功能，不可将猜测 ID 作为授权依据。

# 10. Page Builder 编辑协议

Editor Store 是编辑态唯一状态源：
- 节点增删改、拖拽排序、选中、撤销重做均先更新 Editor Store；
- 组件不得直接写数据库；
- 保存时将经过校验的 Schema 提交 Page Service；
- 自动保存只更新草稿；
- 发布操作单独执行；
- Dirty State 由 Store 统一维护。

P0 编辑能力：
- 添加、排序、删除、复制节点；
- 修改配置和样式；
- 嵌套；
- 撤销/重做；
- 自动保存草稿；
- 预览；
- 发布。

P1：
- 设备预览；
- 历史版本比较；
- 页面复制；
- 更多快捷操作。

# 11. 草稿、发布与版本

建议数据模型：

- `site_page`：页面身份、类型、Slug、状态等元数据。
- `site_page_revision`：不可变版本快照，含 Schema JSON、版本号、状态、作者和时间。
- `site_page_draft`：当前编辑草稿指针或草稿快照（可按实现合并）。
- `site_page_publish_record`：发布记录及当前发布版本指针。

规则：
- 编辑只修改草稿。
- Public App 只读取当前发布版本。
- 发布创建新的不可变 Revision。
- 回滚是创建/切换到一个历史内容的新发布动作，不是修改历史 Revision。
- 保存使用乐观锁，如 `version` / `updatedAt` 比较。
- 并发冲突不得静默覆盖；返回冲突并要求刷新或合并。
- Page Runtime 不得读取未发布草稿。

# 12. 页面发布流程

1. 获取草稿；
2. 校验 Schema；
3. 校验 Widget 引用和配置；
4. 校验资源和权限；
5. 生成不可变发布 Revision；
6. 原子更新当前发布指针；
7. 清理或刷新页面缓存；
8. 记录发布人、时间和版本。

任一步失败，当前线上发布版本必须保持不变。

# 13. 版本迁移

Schema 版本升级必须提供确定性迁移：
- 明确 `fromVersion` / `toVersion`；
- 不丢失未知但可保留的数据；
- 迁移前保留原始 Revision；
- 迁移失败保留原版本；
- 迁移后的草稿必须重新校验和预览；
- 不自动修改线上发布 Revision。

Widget Config Migration 由 Widget SDK 定义，Page Schema 负责承载迁移结果并校验。

# 14. 缺失节点与兼容策略

- 未知 Core 节点：阻止发布，编辑器显示不可识别节点占位。
- 缺失 Widget：保留节点和配置，显示 Missing Widget。
- 不兼容 Widget 配置：阻止发布，提供迁移或人工处理入口。
- 缺失 Theme Token：回退 Core 默认 Token。
- 不得在解析失败时清空整份页面 Schema。
- 不得把无法识别的节点直接删除。

# 15. 安全边界

Page Schema 是不可信数据输入，即使来自管理员也必须校验。

禁止：
- `script`、事件处理函数或任意 JS；
- Vue template 字符串编译；
- 任意组件路径；
- 任意 import；
- 任意服务端表达式；
- 可执行模板；
- 不受控 iframe；
- `javascript:` URL；
- 通过配置注入全局 CSS 或覆盖其他插件。

外链、图片和嵌入内容必须经过 URL 协议、域名策略和内容安全策略校验。

# 16. 与 Template 的关系

Template 不是另一套 Schema。Page Template 保存符合本协议的 Page Schema 生成数据。

应用模板时：
- 深拷贝 Schema；
- 重建 Page ID；
- 递归重建所有 Node ID；
- 校验插件依赖；
- 创建新页面草稿；
- 不覆盖已有页面，除非管理员明确执行替换并确认保留旧版本。

# 17. P0 / P1

P0：
- Schema v1.1；
- PageRoot、Section、Container、Grid、Flex、Columns、Spacer、Divider、Widget；
- 节点 ID 和父子约束；
- Config/Style 分离；
- Schema 校验；
- 草稿/发布分离；
- Revision 快照；
- 乐观锁；
- Page Runtime 只读发布版本；
- Missing Widget；
- 发布失败不影响线上版本。

P1：
- 更丰富的节点类型；
- 历史版本差异比较；
- 页面复制；
- 受限 CSS 扩展；
- 页面级 Layout 覆盖；
- 更丰富的响应式控制。

# 18. 验收标准

1. 可以保存合法 Page Schema 草稿。
2. 非法节点类型和重复 ID 会被拒绝。
3. Widget 节点引用由 Registry 解析。
4. Schema 不包含可执行代码。
5. 自动保存不会改变线上发布页面。
6. 发布创建不可变 Revision。
7. 发布失败时线上页面保持不变。
8. 并发编辑不会静默覆盖。
9. 缺失 Widget 不导致整页崩溃，节点配置保留。
10. 模板应用后 Page ID 和全部 Node ID 均重新生成。
11. Widget 配置迁移只修改草稿，不修改历史发布快照。

# 19. 编码防跑偏红线

- 不得建立与 Page Schema 并行的 Template Page Schema。
- 不得把 Shell Header/Sidebar/Footer 塞进普通 Page 节点树。
- 不得在 Schema 中保存 Vue 实例、组件对象、函数或任意 JS。
- 不得让 Widget 组件直接写数据库。
- 不得让 Public Runtime 读取草稿。
- 不得原地修改已发布 Revision。
- 不得因未知节点而清空页面。
- 不得复制节点时沿用旧 Node ID。
- 不得模板应用时复用模板原始 ID。
- 不得在发布失败时覆盖线上版本。

任何新增节点类型都必须定义：父子约束、Config Schema、Style Schema、响应式规则、迁移策略、缺失行为和安全校验；未定义完整不得进入编码。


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


## B. v1.1 完整节点数据契约（P0）

### B.1 通用 JSON 类型与节点字段

Schema 只允许 JSON 原始值、数组和对象；禁止函数、undefined、Date 实例、循环引用和可执行表达式。所有节点共享 `id`、`type`；`children` 仅在容器节点出现；`config`、`style`、`responsive` 必须按节点类型声明，不能任意扩展。

```ts
type JsonPrimitive = string | number | boolean | null
type JsonValue = JsonPrimitive | JsonValue[] | { [key: string]: JsonValue }
interface NodeBase<T extends string, C extends JsonValue = JsonValue> {
  id: string
  type: T
  config: C
  style?: StyleConfig
  responsive?: ResponsiveConfig
}
interface PageRootNode extends NodeBase<'page-root', { pageType: string }> { children: SectionNode[] }
interface SectionNode extends NodeBase<'section', SectionConfig> { children: LayoutNode[] }
interface ContainerNode extends NodeBase<'container', ContainerConfig> { children: ContentNode[] }
interface GridNode extends NodeBase<'grid', GridConfig> { children: ContentNode[] }
interface FlexNode extends NodeBase<'flex', FlexConfig> { children: ContentNode[] }
interface ColumnsNode extends NodeBase<'columns', ColumnsConfig> { children: ContentNode[] }
interface SpacerNode extends NodeBase<'spacer', SpacerConfig> {}
interface DividerNode extends NodeBase<'divider', DividerConfig> {}
interface WidgetNode extends NodeBase<'widget', JsonValue> {
  widgetRef: { pluginId: string; widgetId: string; pluginVersion: string; widgetVersion: string; configVersion: number }
}
type LayoutNode = ContainerNode | GridNode | FlexNode | ColumnsNode | SpacerNode | DividerNode | WidgetNode
type ContentNode = LayoutNode
type PageNode = PageRootNode | SectionNode | LayoutNode
interface ResponsiveConfig { mobile?: JsonValue; tablet?: JsonValue; desktop?: JsonValue }
interface StyleConfig { tokens?: Record<string,string|number>; overrides?: Record<string,JsonValue> }
```

`PageRootNode` 不保存 Page ID、Slug、状态或数据库时间戳。页面元数据（ID、slug、status、title、revision、timestamps）唯一归 Page Service 管理。Page Schema 快照只保存渲染所需的页面内容，并在 `root.config.pageType` 中保存必填字符串作为页面类型形状；Schema 不设置 `pageType` 枚举，合法值由 Core 注册机制（Page Service 校验）确定。若导出文件需要展示元信息，放在导出包的非权威 `exportMetadata` 中。

### B.2 父子关系矩阵

| 父节点 | 允许子节点 |
|---|---|
| PageRoot | Section |
| Section | Container / Grid / Flex / Columns / Spacer / Divider / Widget |
| Container / Grid / Flex / Columns | Container / Grid / Flex / Columns / Spacer / Divider / Widget |
| Spacer / Divider / Widget | 无 |

禁止 PageRoot 下直接放 Widget；禁止 Section 嵌套 Section；禁止 Spacer、Divider、Widget 持有 children。最大深度和节点数量由 Core Schema Validator 统一配置，P0 默认最大深度 12、最大节点数 500（部署可收紧，不得由页面数据放宽）。

Schema 第一层以 `layoutNode` 联合（Container / Grid / Flex / Columns / Spacer / Divider / Widget，不含 Section）约束 Section 与容器节点的 children，因此 Section 嵌套 Section、Container/Grid/Flex/Columns 内嵌 Section 会在 JSON Schema 阶段被拒绝；Semantic Validator 仍需复核父子矩阵与树级规则。

### B.3 Config / Style / Responsive

- `config` 是组件功能参数，必须通过该节点 Config Schema 校验。
- `style` 是实例视觉覆盖，只允许 SDK 公布的 Token 和有限白名单值；禁止任意 CSS 字符串、选择器、URL、脚本。`style` 顶层仅允许 `tokens` 与 `overrides`；`tokens` 的键必须符合 Token 键名格式，值为字符串或数字；`overrides` 为符合键名格式的键到 JSON 值的映射。以上结构由 JSON Schema 约束，Token 白名单与值安全由 Semantic Validator 校验。
- `responsive` 只允许 `mobile`、`tablet`、`desktop` 三个键；断点统一为 Mobile `<768px`、Tablet `768–1023px`、Desktop `>=1024px`。
- 未提供的断点值按 Desktop → Tablet → Mobile 的明确继承策略：当前断点缺失时向较大断点回退，再回退到基础 `config/style`。不得由各 Widget 自行解释断点名称。
- 双层校验分工：JSON Schema 负责字段结构、数据类型、必填项、允许的节点组合和基础值约束；Semantic Validator 负责全树节点 ID 唯一性、最大深度/节点数、Registry 引用与版本兼容、Widget `configSchema`、Theme Token 白名单、URL/可执行内容安全校验及未知节点隔离。

### B.4 未知字段和未知节点

Schema Validator 对未知字段默认拒绝保存。读取历史快照遇到未知节点时，Public Runtime 不得崩溃：将原始 JSON 隔离保存到 `unknownNodePayload`（不可执行、不参与渲染），显示安全占位；管理员可导出或人工修复。不得静默丢弃原始节点数据。未知字段不得被当作扩展字段自动透传给组件。

## C. WidgetRef 与版本语义（P0）

Widget Node 使用 `widgetRef`，不再使用含义不明的 `version`。

- `pluginVersion`：创建该节点时的插件包 SemVer。
- `widgetVersion`：WidgetDefinition 自身的版本。
- `configVersion`：该 Widget 实例 `config` 的结构版本，整数。
- `pageSchemaVersion`：整个 Page Schema 协议版本。

四者不得互换。P0 允许一个 pluginId 仅有一个活动安装版本。发布快照记录创建时版本用于诊断，但渲染必须由 Registry 判断当前 Widget 是否兼容该引用。若当前 Widget 声明兼容旧 widgetVersion/configVersion，则可渲染；若不兼容或缺失，使用 Missing Widget，不得猜测迁移。

配置迁移仅能作用于草稿副本，需从明确的 `fromConfigVersion` 到 `toConfigVersion` 迁移；迁移输入/输出均校验，失败保留原配置。不得自动修改已发布 Revision。插件升级前必须检查其 Widget 对当前发布页面的兼容性；P0 仅允许 Core 协议规定的受限安全升级；升级必须完成 Widget 引用兼容性检查，否则拒绝切换。自动化配置迁移编排属于 P1。

## D. Page Revision 与模板插入边界（P0）

Page Service 是页面元信息、草稿版本、发布版本、乐观锁和原子发布的唯一权威服务。Page Builder 只维护编辑态 Store，不直接写 DB。保存草稿需携带 `expectedDraftRevision`；版本不匹配返回冲突，禁止静默覆盖。发布创建不可变 Revision 并原子切换 Published Pointer。

Section Template 必须调用 Page Service 的 `insertTemplateSection` 命令：传入 `pageId`、`targetParentNodeId`、`expectedDraftRevision`、模板引用和插入位置。服务端校验目标父节点允许 Section 子树插入（仅 PageRoot 的 Section 插入位置允许；如果 Section Template 定义为 Section 内容片段，则需显式声明 `payloadType` 并按相应父子规则插入），重建所有 Node ID，校验完整 Schema，单事务写入草稿；任何步骤失败整体回滚。不得由前端直接 splice 数据后绕过服务端校验。

## E. P0 / P1 与红线补充

P0：完整节点类型和父子矩阵；Schema JSON Schema；字段白名单；深度/数量限制；三层 Widget 版本字段；Page Service 权威元数据；不可变 Revision；乐观锁；模板插入服务端事务；JSON Schema 结构校验 + Semantic Validator 语义/安全校验双层架构。

P1：Schema Diff UI；更多节点类型；页面级 Layout/Theme；页面协同编辑；跨版本自动合并。

不得在 Schema 中保存 Vue 组件对象、任意 CSS/JS、Page Service 权威元数据；不得因未知节点而清空页面；不得将历史发布快照原地迁移。
