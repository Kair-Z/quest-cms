# Template SDK（页面模板协议）设计规范

> 版本：v1.1（基于 v1.0 修订）  
> 状态：P0 条件性实现基线（架构基线；待 v1.1 交叉验收冻结）
> 依赖：Core Plugin Protocol v1.1、Page Schema v1.1  
> 适用范围：Page Template、Section Template、Site Template 的定义、安装、应用和版本管理

---

## 0. 文档定位

Template 是可复用的页面结构数据资产，用于快速生成页面。模板直接复用 Page Schema，不创建第二套页面结构协议。

模板不是：
- 可执行插件；
- Theme；
- Layout Plugin；
- 运行时页面；
- 任意 JS 包；
- 已创建页面的实时父级依赖。

模板市场与插件市场分离：
- 插件市场交付代码和运行时能力；
- 模板市场交付 Schema、配置和预览资源。

# 1. 设计目标与非目标

目标：
- 支持 Core 内置模板和模板市场扩展；
- 支持完整页面、局部 Section 和整站初始化模板；
- 支持模板安装、预览、应用和版本管理；
- 支持模板声明插件依赖；
- 应用模板时生成独立页面草稿；
- 模板升级不自动覆盖已创建页面；
- 模板卸载不删除已创建页面。

非目标：
- 不执行模板包中的 JS；
- 不建立独立 Template Page Schema；
- 不将模板安装等同于创建页面；
- 第一版不做模板自动合并；
- 第一版不做完整 Site Template 自动化安装流程，可先预留协议。

# 2. 模板类型

| 类型 | 标识 | 说明 | 第一版 |
|---|---|---|---|
| Page Template | `page` | 完整页面结构 | P0 |
| Section Template | `section` | 局部区域结构 | P0 |
| Site Template | `site` | 整站初始化配置与页面集合 | 协议预留，P1 |

模板分类与模板类型分离。分类用于市场筛选，例如 Portfolio、Blog、Landing、About、Contact。

# 3. 模板归属与来源

- Template System 独立于 Theme、Layout 和 Widget。
- 来源包括 Core 默认模板、官方模板、社区模板和市场模板。
- 模板自身不提供运行时组件。
- 模板中的 Widget 必须引用已注册 Widget。
- 模板可以推荐或声明 Theme/Layout，但不能绕过相应系统的安装和授权流程。

# 4. Template Manifest

模板包使用 `template.json`，不使用可执行插件 Manifest。

```json
{
  "templateSchemaVersion": "1.1",
  "id": "com.personal.template.portfolio-home",
  "name": "Portfolio Home",
  "version": "1.0.0",
  "templateType": "page",
  "category": "portfolio",
  "pageType": "home",
  "pageSchemaVersion": "1.1",
  "payloadType": "page-schema",
  "dependencies": {
    "plugins": [
      { "pluginId": "com.example.project", "versionRange": ">=1.0.0 <2.0.0", "optional": false }
    ],
    "widgets": [
      { "pluginId": "com.example.blog", "widgetId": "latest-posts", "widgetVersionRange": "^1.0.0", "optional": false }
    ],
    "themes": [
      { "pluginId": "com.personal.theme.minimal", "themeId": "minimal", "themeVersionRange": "^1.0.0", "optional": true }
    ],
    "layouts": [
      { "pluginId": "com.personal.layout.sidebar", "layoutId": "sidebar", "layoutVersionRange": "^1.0.0", "optional": true }
    ]
  },
  "preview": {
    "cover": "./preview/cover.webp",
    "screenshots": ["./preview/desktop.webp", "./preview/mobile.webp"]
  },
  "entry": "./schema/page.json",
  "metadata": { "author": "Official", "license": "MIT" }
}
```

规则：
- `id` 稳定且全局唯一。
- `version` 遵循 SemVer。
- `templateType` 只能为 `page`、`section`、`site`。
- `pageSchemaVersion` 必须受当前 Page Runtime 支持。
- `entry` 必须指向包内数据文件。
- 依赖只声明需求，不自动获得安装或启用权限。
- 不允许模板 Manifest 声明任意脚本入口。

# 5. 模板包结构

```text
portfolio-home-1.0.0.zip
└── template/
    ├── template.json
    ├── schema/
    │   └── page.json
    ├── preview/
    │   ├── cover.webp
    │   ├── desktop.webp
    │   └── mobile.webp
    └── README.md
```

模板包原则上只包含：
- JSON Schema 数据；
- 预览图片；
- 静态资源；
- 文档。

不得包含：
- JS、TS 执行入口；
- Vue 组件；
- JAR、可执行文件；
- 安装脚本；
- 任意 HTML 执行模板。

静态图片资源必须经过文件类型、大小和内容校验。

# 6. 模板内容与 Page Schema

Page Template 的 `entry` 内容必须是符合 Page Schema 规范的完整 Schema。

Section Template 的 `entry` 是符合 Page Schema 节点规则的 Section 子树，不是另一种自定义页面协议。

Site Template 未来可以定义多个 Page Schema 和站点级配置的组合清单，但必须复用 Page Schema、Layout、Theme、Navigation 的既有协议。

# 7. 安装与应用必须分离

这是模板系统最重要的规则。

## 7.1 安装模板

安装是把模板包校验并登记到模板库：
1. 上传模板包；
2. 校验 Manifest；
3. 校验 Page Schema；
4. 校验依赖声明；
5. 校验资源路径和文件类型；
6. 保存模板及版本；
7. 生成安装记录。

安装模板：
- 不创建页面；
- 不覆盖现有页面；
- 不自动执行插件；
- 不自动获得插件权限；
- 不修改当前站点 Layout 或 Theme。

## 7.2 应用模板

应用是从模板生成一个独立页面草稿：
1. 用户选择模板；
2. 展示插件、Theme、Layout 依赖；
3. 如需安装插件，展示插件版本和权限影响；
4. 用户确认后，先由 Plugin Runtime 走正常插件安装授权流程；
5. 检查模板依赖是否满足；
6. 深拷贝模板 Schema；
7. 重建 Page ID；
8. 递归重建所有 Node ID；
9. 生成页面草稿；
10. 进入 Builder 预览和编辑。

默认行为是创建新页面，不覆盖已有页面。

# 8. 依赖处理

模板依赖可包括：
- Feature Plugin；
- Widget；
- Theme；
- Layout；
- 受控资源。

规则：
- 必需插件缺失时不能应用模板，除非用户明确同意先安装。
- 用户选择自动安装依赖时，必须先展示完整依赖列表、版本范围、权限和信任级别。
- 插件安装授权仍由 Plugin Runtime 完成，模板不能绕过。
- 可选依赖缺失时可应用，但对应 Widget/视觉能力必须有降级提示。
- 模板不得依赖插件内部文件路径或私有组件。
- 依赖循环和版本冲突按 Core Plugin Protocol 处理。

# 9. ID 重建与数据隔离

应用模板必须：
- 深拷贝整个 Schema；
- 新建 Page ID；
- 递归生成所有节点 ID；
- 重新生成可能存在的内部引用 ID；
- 不保留模板源文件的可变对象引用；
- 不把模板自身 ID 当作页面 ID。

生成页面后，页面与模板之间只保留来源元数据，例如 `templateId`、`templateVersion`，不建立实时双向依赖。

# 10. 替换已有页面

默认不支持应用模板时覆盖已有页面。

若未来提供“替换页面”：
- 必须二次确认；
- 显示将被替换页面；
- 自动保留原页面 Revision；
- 先创建替换草稿；
- 用户预览后再发布；
- 不允许直接覆盖线上发布快照。

第一版可不实现替换功能。

# 11. 模板升级策略

模板升级不自动修改已经应用生成的页面。

- 模板库保留多个版本或明确的当前版本指针。
- 已创建页面记录来源 `templateId` 和 `templateVersion`。
- 用户可查看新旧模板差异。
- 用户可以重新创建新页面，或手动按新模板调整。
- 第一版不做自动合并。
- 不得在模板升级时批量覆盖用户页面。

# 12. 模板卸载策略

卸载模板只移除模板库中的模板资源/安装记录：
- 不删除已应用生成的页面；
- 不删除页面 Revision；
- 不卸载模板依赖插件；
- 不自动删除静态资源副本；
- 如果模板正在被某个创建流程引用，应阻止或等待该流程结束。

模板卸载后，页面来源元数据仍可保留。

# 13. 数据模型建议

## 13.1 `site_template`

模板身份与当前版本信息：
- `id`
- `template_id`
- `name`
- `template_type`
- `category`
- `status`
- `source`
- `installed_at`

## 13.2 `site_template_revision`

模板版本：
- `id`
- `template_id`
- `version`
- `manifest_json`
- `schema_json` 或资源引用
- `package_digest`
- `preview_metadata`
- `created_at`

## 13.3 `site_template_install_record`

安装记录：
- `id`
- `template_id`
- `version`
- `source`
- `operator_id`
- `installed_at`

## 13.4 `site_page` 来源字段

可记录：
- `template_id`
- `template_version`

这只是来源信息，不是实时依赖关系。模板卸载不影响已生成页面。

不建议使用含义模糊的 `site_page_template` 表来同时表示模板库和页面实例来源。

# 14. Template Registry 与管理 API 建议

Template Registry 管理模板元数据、版本和可用性，不负责渲染页面。

建议 API：

| 方法 | 路径 | 用途 |
|---|---|---|
| `GET` | `/admin/templates` | 模板列表 |
| `GET` | `/admin/templates/{templateId}` | 模板详情 |
| `POST` | `/admin/templates/install` | 安装模板包 |
| `POST` | `/admin/templates/{templateId}/apply` | 应用模板生成草稿 |
| `DELETE` | `/admin/templates/{templateId}` | 卸载模板 |
| `GET` | `/admin/templates/{templateId}/revisions` | 模板版本列表 |

所有操作必须有管理员权限、Schema 校验和审计记录。

# 15. 安全与资源校验

模板包是外部输入，即使来自官方市场也必须校验：
- ZIP 路径穿越；
- 文件数量和大小；
- JSON Schema；
- Page Schema 节点类型；
- Widget 引用；
- URL 协议；
- 图片 MIME 与真实文件类型；
- 外部资源域名策略；
- 不允许脚本和可执行入口。

模板不能通过 `template.json` 注入任意权限、路由、后端接口或组件代码。

# 16. P0 / P1

P0：
- Page Template；
- Section Template；
- Template Manifest；
- 模板 ZIP 安装和校验；
- 模板列表与详情；
- 模板预览；
- 安装/应用分离；
- Page Schema 复用；
- 应用时 ID 重建；
- 依赖展示与确认；
- 应用后创建草稿；
- 模板升级不覆盖页面；
- 模板卸载不删除页面。

P1：
- Site Template；
- 模板市场；
- 模板评分和收藏；
- 新旧版本差异；
- 模板推荐；
- 可视化模板制作工具；
- 更完善的依赖自动安装流程。

# 17. 验收标准

1. 模板包可以通过 ZIP 安装并进入模板库。
2. 非法 Schema 或含可执行入口的模板包被拒绝。
3. 安装模板不会创建页面。
4. 应用 Page Template 会创建新的页面草稿。
5. 应用模板后 Page ID 和全部 Node ID 均重新生成。
6. 模板依赖插件缺失时会提示并阻止或按用户确认流程处理。
7. 模板依赖安装必须经过 Plugin Runtime 授权。
8. 模板升级不会修改已创建页面。
9. 模板卸载不会删除已创建页面。
10. Section Template 可作为局部节点插入现有页面，并经过 Schema 校验。
11. 模板包不能执行任意 JS。

# 18. 编码防跑偏红线

- 不得为 Template 设计第二套 Page Schema。
- 不得把模板实现为可执行插件。
- 不得把安装模板和应用模板合并成一个含糊操作。
- 不得在应用模板时复用 Page/Node ID。
- 不得默认覆盖已有页面。
- 不得在模板升级时自动覆盖用户页面。
- 不得在模板卸载时删除已生成页面。
- 不得让模板绕过插件安装授权。
- 不得在模板包中执行 JS、Vue 或安装脚本。
- 不得把模板与 Theme 或 Layout 混为一体。

新增模板类型必须说明数据结构、依赖、应用行为、ID 生成、升级和卸载语义；未完成这些定义不得进入编码。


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


## B. v1.1 Template Manifest 与依赖引用契约（P0）

### B.1 Template 是独立数据资产，不是 Plugin

Template 包使用 `template.json`，由 Template Registry 解析；不进入 Plugin Runtime，不具有插件 `kind`、插件 `apiVersion`、权限申请、生命周期入口或可执行贡献。旧示例中的 `kind: "template"` 必须删除。字段 `schemaVersion` 改为 `templateSchemaVersion`，避免与 Plugin Manifest Schema 混淆。

### B.2 Template Manifest 唯一结构

```json
{
  "templateSchemaVersion": "1.1",
  "id": "com.personal.template.portfolio-home",
  "name": "Portfolio Home",
  "version": "1.0.0",
  "templateType": "page",
  "category": "portfolio",
  "pageType": "home",
  "pageSchemaVersion": "1.1",
  "payloadType": "page-schema",
  "dependencies": {
    "plugins": [{ "pluginId": "com.example.project", "versionRange": "^1.0.0", "optional": false }],
    "widgets": [{ "pluginId": "com.example.blog", "widgetId": "latest-posts", "widgetVersionRange": "^1.0.0", "optional": false }],
    "themes": [{ "pluginId": "com.personal.theme", "themeId": "minimal", "themeVersionRange": "^1.0.0", "optional": true }],
    "layouts": [{ "pluginId": "com.personal.layout", "layoutId": "sidebar", "layoutVersionRange": "^1.0.0", "optional": true }]
  },
  "preview": { "cover": "./preview/cover.webp", "screenshots": [] },
  "entry": "./schema/page.json",
  "metadata": { "author": "Official", "license": "MIT" }
}
```

Page Template 的 `entry` 必须是完整 Page Schema，`payloadType` 必填且固定为 `page-schema`；Section Template 的 `entry` 必须是 Page Schema 允许的 Section 子树或明确声明的 Section 内容片段，`payloadType` 必填且只能为 `section-node` 或 `section-content`；Site Template 保留 `templateType: "site"` 的未来扩展能力，但 P0 阶段不允许安装和应用，由 Template Registry/平台校验拒绝。所有资源路径必须为包内相对路径。

| templateType | P0 状态 | payloadType | entry 内容 |
|---|---|---|---|
| `page` | 启用 | 必填，固定 `page-schema` | 完整 Page Schema |
| `section` | 启用 | 必填，`section-node` 或 `section-content` | Section 子树，或显式声明的 Section 内容片段 |
| `site` | P1 预留；P0 禁止安装与应用 | 预留（由 P1 定义） | 多页面清单（P1） |

Template Manifest Schema 对 `page` 与 `section` 执行上述条件必填和取值约束；`site` 保留在 `templateType` 枚举中仅作为未来扩展位，不代表 P0 可用。

### B.3 资源依赖引用

- 插件依赖：`pluginId + versionRange`。
- Widget 依赖：`pluginId + widgetId + widgetVersionRange`。
- Theme 依赖：`pluginId + themeId + themeVersionRange`。
- Layout 依赖：`pluginId + layoutId + layoutVersionRange`。

不得仅用 `themeId` 或 `layoutId` 作为全局引用。Page Schema 中所有 WidgetRef 必须扫描并生成隐式 Widget 依赖；其所属插件依赖自动合并到 `dependencies.plugins`。显式与隐式依赖冲突时拒绝安装/应用并报告冲突，不得静默选择版本。

### B.4 依赖安装确认

应用模板时展示完整依赖树、版本范围、必需/可选状态、信任等级和插件请求权限。用户选择自动安装时，依赖插件仍由 Plugin Runtime 逐个执行安装、授权和启用流程；模板不能授予权限或降低 trustLevel。任何插件需要额外权限时，必须单独展示并确认。依赖未满足时必需依赖阻止应用，可选依赖按 Missing Widget/Theme/Layout 降级。

## C. Section Template 插入事务（P0）

Section Template 通过 Page Service `insertTemplateSection` 命令应用，参数包括 `pageId`、`targetParentNodeId`、`expectedDraftRevision`、`templateId`、`templateVersion`、`insertIndex`。Page Service 校验模板已安装、Page Schema 版本、依赖、目标父节点和父子约束；深拷贝 payload；递归重建全部 Node ID；校验最终 Schema；在一个事务中保存新草稿版本。任何校验或写入失败都整体回滚。客户端不得直接把模板 JSON 写入编辑 Store 后绕过 Page Service。

## D. 静态资源策略

模板安装时将包内静态资源复制到内容寻址的 Template Asset Store，记录 digest、MIME、大小和归属模板版本。应用模板时创建页面资源引用，不重复复制大文件；模板卸载不得删除仍被页面引用的资源。资源垃圾回收必须基于引用计数/索引并延迟执行。模板包禁止 JS、TS、Vue、JAR、可执行文件、安装脚本和任意 HTML 执行模板。

## E. P0 / P1 与红线补充

P0：独立 Template Manifest Schema；Page/Section Template；完整资源依赖格式；Widget 自动依赖收集；依赖确认；Section 插入事务；静态资源内容寻址；模板安装与应用分离。

P1：Site Template；市场支付/评分；模板差异比较；自动合并；复杂依赖解决器。

不得把 Template 注册进 Plugin Runtime；不得使用 `kind: template`；不得仅以 Theme/Layout 短 ID 定位依赖；不得自动覆盖页面或删除仍被页面引用的资源。
