# Core Plugin Protocol（核心插件协议）

> 文档版本：v1.1  
> 状态：P0 条件性实现基线（修订稿；未最终冻结）
> 适用项目：插件化个人网站 CMS  
> 替代版本：Core Plugin Protocol v1.1  
> 本文定位：插件身份、包格式、依赖、权限、信任与执行边界、生命周期、注册协调和操作审计的唯一平台级规范。

---

## 0. 文档使用规则

### 0.1 规范用词

- **必须 / MUST**：强制要求。
- **不得 / MUST NOT**：禁止行为。
- **应该 / SHOULD**：默认要求；偏离时必须记录原因、风险和批准人。
- **可以 / MAY**：允许的可选能力。
- **P0 / P1 / P2**：第一版必须实现 / 后续增强 / 远期能力。

### 0.2 协议优先级

发生定义冲突时，按以下顺序处理：

1. 本 Core Plugin Protocol 定义插件公共身份、包、依赖、权限、信任、生命周期和注册协调规则。
2. 对应子系统 SDK 定义本子系统的扩展能力和专属配置，例如 Widget、Layout、Theme。
3. Page Schema 定义页面数据结构；Template SDK 定义模板数据资产格式。
4. 实现代码不得反向成为协议定义来源。

子系统 SDK 可以细化 Core 规则，但不得重新定义 `pluginId`、插件版本、插件状态、权限授权、信任级别或生命周期语义。

### 0.3 强制边界

1. 所有插件必须由 Plugin Runtime 统一安装、启用、禁用、升级和卸载。
2. Manifest 是插件包静态声明的唯一入口，但不是信任证明或权限授权书。
3. 插件声明能力不代表能力已注册；能力注册必须经过对应 Registry 校验。
4. 插件声明权限不代表权限已授予；受保护操作必须在服务端再次校验。
5. 插件代码、插件配置、页面 Schema、模板数据必须分开管理。
6. 禁用或卸载插件不得默认删除其业务数据。
7. 插件异常不得使 Core 或无依赖插件整体不可用。

---

# 1. 目标与非目标

## 1.1 目标

Core Plugin Protocol 为平台提供统一的插件公共机制：

- 识别插件身份、类型、版本、发布者和兼容范围。
- 安全接收、校验、安装和存储插件包。
- 解析插件依赖、冲突和兼容性。
- 管理信任等级、执行环境和权限授权。
- 协调插件生命周期和操作事务。
- 将插件声明的能力交给对应 Registry 校验、注册和注销。
- 追踪插件配置、版本、权限和状态变更。
- 支持失败恢复、构建产物回滚和运行时快照一致性。

## 1.2 非目标

本协议不定义：

- Blog、Project、Gallery 等具体业务模型和 API。
- Widget 的配置 Schema、组件 Props 和渲染细节。
- Layout 的 Shell DOM、Region、Slot 和布局配置。
- Theme 的 Design Tokens、CSS 变量和样式优先级。
- Page Schema 的节点结构和页面发布流程。
- Template 的模板结构、安装和应用流程。
- 任意第三方代码的通用安全沙箱。
- 插件市场支付、评价、分成和自动分发。

上述内容由对应协议定义。Core 只定义这些子系统接入插件体系时必须遵守的公共规则。

---

# 2. 插件类型、扩展能力与数据资产

## 2.1 唯一顶层插件类型

v1.1 支持以下 `kind`：

| kind | 责任 | 典型贡献能力 |
|---|---|---|
| `feature` | 业务功能插件 | Admin 菜单/路由、Public 路由、Widget、Service、Event |
| `layout` | 网站 Shell 结构插件 | Layout Definition、Layout Preset |
| `theme` | 视觉主题插件 | Theme Definition、Design Tokens、主题资源 |
| `integration` | 外部服务集成 | Integration、受控 Service、Event |
| `system` | Core 官方系统扩展 | 经平台白名单批准的系统级能力 |

`widget` 不属于顶层插件类型。Widget 是由允许的插件类型贡献、由 Widget Registry 管理的扩展能力。

## 2.2 Template 不是 Plugin

Template 是可安装的数据资产，不是可执行插件：

- Template 不得声明 `kind: "template"`。
- Template 包不得包含可执行插件入口，不得通过模板安装获得代码执行能力。
- Template 使用独立的 Template Manifest、Template Registry 和安装记录。
- Template 可以声明对插件、Widget、Layout 或 Theme 的依赖，但依赖解析与用户确认由 Template SDK 定义；实际插件安装仍必须调用 Plugin Runtime。
- Template 不得伪装成 Plugin，也不得复用 Plugin 生命周期状态。

## 2.3 类型约束

- 一个插件只能声明一个 `kind`。
- `kind` 决定允许声明的贡献能力集合，不自动授予权限。
- 插件可以贡献多个能力，但每项能力必须在 `contributes` 中声明。
- `system` 只能由 Core 官方签名、平台白名单认可的包提供；普通 ZIP 上传不得自行声明为 `system`。
- 类型与贡献能力不匹配时，Manifest 校验失败，拒绝安装。

---

# 3. 插件包与 Manifest

## 3.1 唯一 Manifest

插件包根目录必须包含且只能包含一个 `plugin.json`。不得同时使用 `manifest.json`、`plugin.yaml` 或其他文件作为第二套权威声明。

Manifest 只描述静态元数据、依赖、请求权限、贡献能力和入口位置。平台计算出的信任等级、授权结果、安装状态、启用状态和运行时状态不得由 Manifest 自行指定。

## 3.2 Manifest v1.1 规范示例

以下示例是统一结构示意。实际插件只填写适用的入口和贡献项；不得用空壳声明冒充能力。

```json
{
  "manifestVersion": "1.1",
  "id": "com.example.blog",
  "name": "Blog",
  "description": "博客内容管理与展示",
  "version": "1.2.0",
  "kind": "feature",
  "publisher": {
    "id": "com.example",
    "name": "Example Studio"
  },
  "compatibility": {
    "core": ">=1.1.0 <2.0.0",
    "pluginApi": "^1.1.0"
  },
  "runtime": {
    "admin": "browser-build",
    "public": "nuxt-build",
    "server": "core-managed"
  },
  "entry": {
    "admin": "./dist/admin-entry.js",
    "public": "./dist/public-entry.js",
    "server": "./server/plugin-service.jar"
  },
  "dependencies": {
    "plugins": [
      {
        "id": "com.example.media",
        "versionRange": ">=1.0.0 <2.0.0",
        "optional": false
      }
    ]
  },
  "permissions": [
    "content.read",
    "content.write",
    "media.read",
    "admin.menu.register",
    "widget.register"
  ],
  "contributes": {
    "adminMenus": [],
    "adminRoutes": [],
    "publicRoutes": [],
    "widgets": [],
    "layouts": [],
    "themes": [],
    "integrations": [],
    "services": [],
    "events": []
  },
  "lifecycle": {
    "activate": "./dist/activate.js",
    "deactivate": "./dist/deactivate.js"
  },
  "metadata": {
    "homepage": "https://example.com",
    "license": "MIT"
  }
}
```

注意：

- `manifestVersion` 是 Manifest 格式版本，不是插件版本，也不是 Plugin API 版本。
- `compatibility.core` 是 Core 版本范围；`compatibility.pluginApi` 是插件 SDK/API 兼容范围。二者不得混用。
- `runtime` 描述插件声明需要的平台运行目标，不代表平台允许该代码进入对应运行环境。实际执行策略由平台信任策略和构建策略决定。
- `entry` 只允许包内相对路径。未使用的入口应省略，不得填入不存在的文件。
- `dependencies.plugins` 是唯一的插件依赖声明位置，不再重复声明 `dependencies.core`。
- `trustLevel`、`grantedPermissions`、`installationStatus`、`activeBuildId` 不属于 Manifest 字段。

## 3.3 字段规则

| 字段 | 必填 | 规则 |
|---|---:|---|
| `manifestVersion` | 是 | 固定为受支持的 Manifest Schema 版本 |
| `id` | 是 | 全局稳定 ID，反向域名风格；安装后不可更改 |
| `name` | 是 | 展示名称，可修改 |
| `version` | 是 | SemVer |
| `kind` | 是 | 必须是平台支持的顶层插件类型 |
| `publisher.id` | 是 | 发布者稳定 ID |
| `compatibility.core` | 是 | Core SemVer 版本范围 |
| `compatibility.pluginApi` | 是 | Plugin API SemVer 版本范围 |
| `runtime` | 是 | 声明所需运行目标，值必须来自平台枚举 |
| `entry` | 按运行目标 | 入口路径必须存在且位于插件包内 |
| `dependencies` | 是 | 插件依赖；无依赖时使用空数组 |
| `permissions` | 是 | 请求权限编码；允许为空数组 |
| `contributes` | 是 | 贡献能力声明；只允许使用平台已定义字段 |
| `lifecycle` | 可选 | 生命周期入口；执行位置由 Runtime 决定 |
| `metadata` | 否 | 展示和分发元数据，不参与授权判断 |

## 3.4 ID、版本和路径

- `id` 安装后不可变；改名只修改 `name`。
- 插件版本必须遵循 SemVer，不允许 `latest`。
- 依赖必须使用明确版本范围；生产发布构建必须解析并锁定具体依赖版本。
- 同一 `pluginId` 同一时刻只能有一个活动版本，但可以保留多个已安装/备份版本。
- 所有入口路径必须是相对路径，规范化后不得越出插件包根目录。
- 禁止绝对路径、路径穿越、危险符号链接和指向包外的入口。

## 3.5 Manifest 校验

安装前至少校验：

1. JSON 语法、Manifest Schema 和未知字段策略。
2. `id`、`version`、`kind`、发布者 ID 合法性。
3. Core 与 Plugin API 版本兼容性。
4. `runtime` 与 `entry` 的匹配关系。
5. 所有入口文件存在、路径安全、文件类型符合要求。
6. 依赖声明合法、依赖版本可解析、无循环依赖。
7. 权限编码均为平台已注册权限。
8. `contributes` 字段属于该 `kind` 允许的能力集合。
9. ZIP 文件数量、解压后体积、单文件大小和压缩比在平台限制内。
10. 包摘要、签名（若发布渠道要求）和来源信息。

校验失败必须拒绝安装，不得进入激活、构建或注册流程。未知权限和未知 `kind` 不得静默忽略。

---

# 4. 依赖协议

## 4.1 依赖定义

依赖只能指向稳定的 `pluginId` 和 SemVer 范围，不得指向对方源码路径、文件名、数据库表或私有模块。

```json
{
  "id": "com.example.media",
  "version": ">=1.0.0 <2.0.0",
  "optional": false
}
```

- 必需依赖：缺失、禁用或版本不兼容时，依赖方不得进入可运行状态。
- 可选依赖：缺失时插件可以运行，但必须按 SDK 定义禁用依赖该能力的部分，并向管理员暴露降级状态。

## 4.2 依赖规则

- P0 只支持有向无环依赖图（DAG）。
- 禁止直接和间接循环依赖。
- 依赖方只能通过被依赖插件显式公开的 Service Contract、Event 或 Registry 元数据访问能力。
- 禁用或卸载插件前必须计算依赖者。
- 必需依赖不可用时，依赖方应进入 `blocked`，不得继续假装正常运行。
- 可选依赖不可用不得导致整个插件激活失败，但必须产生可观测诊断信息。
- 自动安装依赖必须展示插件 ID、版本、来源、权限请求和信任影响，并经管理员确认。

## 4.3 顺序

- 安装/构建/启用：依赖在前，依赖者在后。
- 禁用/卸载：依赖者在前，被依赖者在后。
- 依赖图解析结果必须记录在本次操作快照中，执行期间不得因并发安装而悄悄改变。

---

# 5. 信任等级与执行环境

## 5.1 信任等级由平台判定

信任等级是平台基于发布者、签名、审核、来源和管理员策略计算的安装元数据，不允许插件在 Manifest 中自我声明。

| 等级 | 含义 | 默认策略 |
|---|---|---|
| `official` | Core 官方维护并签名 | 可进入平台批准的构建与运行流程 |
| `verified` | 发布者和包已完成平台审核 | 按审核结果、权限和运行目标限制执行 |
| `community` | 社区发布，未达到 verified 标准 | 默认限制；不得自动进入 SSR 或主应用同 Realm |
| `unknown` | 来源、签名或发布者无法验证 | 默认禁止启用；需管理员显式确认仍不代表可突破隔离策略 |

信任等级不是安全证明，也不能替代运行时权限控制。

## 5.2 执行环境是强制策略，不由 Manifest 决定

插件可能涉及以下执行位置：

- Admin Browser Runtime：后台浏览器端。
- Public Nuxt Runtime：前台 Nuxt SSR/客户端运行时。
- Core Managed Server Runtime：由 Core 管理的服务端受控扩展。
- Isolated Runtime：独立进程、容器或独立 Origin/iframe。
- Build Pipeline：受控构建流水线。

平台必须根据插件信任等级、能力类型和审核策略决定实际执行环境。Manifest 的 `runtime` 只是需求声明。

## 5.3 前端代码边界

- 与主应用运行在同一 JavaScript Realm 的 Vue 插件不构成安全沙箱。
- 第一版自有/官方可信插件可以在经过审核的构建产物中运行。
- 未审核第三方代码不得直接进入 Admin 或 Public 主应用同 Realm。
- 未审核第三方 UI 扩展必须采用 iframe + 独立 Origin 等隔离方案，并通过受控消息协议通信。
- iframe 必须校验 Origin、消息类型、载荷大小、调用权限和请求来源。
- 前端权限仅控制交互，不构成数据安全边界；后端 API 必须独立鉴权。

## 5.4 后端代码边界

- 不可信第三方 JAR 不得加载到 Core 主 JVM。
- P0 不支持普通用户上传任意 JAR 后直接执行。
- 自有/官方后端扩展必须经过审核、构建和部署策略；高风险扩展必须运行在独立进程或容器。
- 后端扩展不得共享 Core 数据库超级权限。
- 文件、网络、进程和数据库访问必须经受控接口和权限策略。

## 5.5 Nuxt SSR 与构建边界

结合 Public App 的 Nuxt SSR 架构，采用 **Build-time Registration + Runtime Configuration**：

- 新增或升级插件代码，必须经过构建流水线生成新的前端 Runtime Build；不得在 SSR 请求中任意下载并执行未知 JS。
- 页面内容、Page Schema、Widget Config、Layout Config、Theme Config 等纯数据变化，不应触发前端代码构建。
- SSR 只能使用当前已激活、审核通过且构建产物中存在的插件代码。
- 每次 SSR 请求必须基于不可变 Runtime Snapshot，确保 SSR 与客户端 Hydration 使用同一 Build ID、Page Revision、Layout/Theme 版本和插件注册清单。
- 请求级状态必须隔离；不得将用户、页面或请求状态写入进程级共享 Registry。
- Module Federation 不作为 P0 强制依赖；未来引入前必须完成 Nuxt SSR、服务端加载、客户端加载和 Hydration 一致性验证。

---

# 6. 权限协议

## 6.1 三层权限模型

权限必须同时经过：

1. **声明**：Manifest 声明插件请求的权限。
2. **授权**：Permission Service 根据权限风险、插件信任和管理员决策生成授权记录。
3. **运行时校验**：受保护 API、Registry 操作和服务调用在执行时校验授权状态。

Manifest 声明绝不等于授权。隐藏菜单、禁用按钮或前端路由守卫不能替代服务端权限校验。

## 6.2 权限命名空间

P0 权限建议至少覆盖：

| 权限 | 说明 |
|---|---|
| `content.read` / `content.write` | 读取/修改获授权范围内的内容 |
| `media.read` / `media.write` | 读取/管理媒体资源 |
| `admin.menu.register` | 注册后台菜单 |
| `admin.route.register` | 注册后台路由 |
| `public.route.register` | 注册前台路由 |
| `widget.register` | 注册 Widget |
| `layout.register` | 注册 Layout |
| `theme.register` | 注册 Theme |
| `navigation.read` / `navigation.write` | 读取/修改导航配置 |
| `event.publish` / `event.subscribe` | 发布/订阅获准事件 |
| `service.provide` / `service.consume` | 提供/调用公开服务 |
| `settings.read` / `settings.write` | 读取/修改本插件设置 |
| `external.http` | 通过受控代理访问外部 HTTP 服务 |

权限字典由 Core 管理。插件不得自行创建任意权限编码。新增权限必须经过协议评审，明确风险等级、授权时机、执行校验点和撤销语义。

## 6.3 权限授权记录

授权记录至少包含：`pluginId`、插件版本或权限声明摘要、权限编码、授权状态、授权人、授权时间、撤销人、撤销时间和策略版本。

- 新版本新增权限必须重新授权后才能使用相关能力。
- 权限撤销必须立即影响服务端受保护操作。
- 权限缩减不得自动恢复用户此前明确拒绝的权限。
- 插件升级不得静默扩大权限。

## 6.4 权限与 Registry 的关系

注册能力必须同时满足：

- 插件已安装且处于允许激活的状态；
- `kind` 允许贡献该能力；
- Manifest 已声明该贡献；
- 对应 SDK/API 版本兼容；
- 对应权限已授权；
- 贡献定义通过子系统 Schema 校验；
- 插件运行环境满足该能力的安全要求。

---

# 7. 生命周期与状态模型

## 7.1 状态拆分原则

v1.1 将**持久化插件状态（安装实例期望/结果状态）**、**生命周期操作状态**和**运行时可用性**分开管理。不得将它们混为一个 `status` 字段。

### 持久化插件状态

| 状态 | 含义 |
|---|---|
| `installed` | 包已安装并通过静态校验，尚未启用 |
| `enabled` | 管理员期望启用，且最近一次激活流程已成功提交 |
| `disabled` | 管理员明确禁用 |
| `blocked` | 因依赖、权限、兼容性或平台策略无法运行 |
| `failed` | 最近一次关键生命周期操作失败，需诊断或恢复 |

未安装的插件不在 `plugin_installation` 中创建伪记录；可通过查询结果表达为未安装。

### 生命周期操作状态

操作记录独立保存：`queued`、`running`、`succeeded`、`failed`、`rolled_back`、`cancelled`。操作阶段可细分为 validate、stage、build、activate、register、verify、commit 等，但阶段属于 Operation，不属于插件最终状态。

### 运行时可用性

运行时可用性由以下条件共同决定：

- 插件持久化状态；
- 当前激活构建产物是否包含该插件；
- 当前 Runtime Snapshot 是否包含其注册清单；
- 依赖是否可用；
- 权限是否仍有效；
- 子系统 Registry 是否成功注册。

因此 `status = enabled` 不代表每个请求都必然可用。请求时必须使用当前已发布 Snapshot 判断。

## 7.2 合法状态转换

| 当前状态 | 操作 | 成功后状态 |
|---|---|---|
| 不存在 | install | `installed` |
| `installed` | enable | `enabled` |
| `disabled` | enable | `enabled` |
| `enabled` | disable | `disabled` |
| `installed` / `disabled` | uninstall | 删除安装记录并保留必要审计记录 |
| `enabled` | upgrade | 恢复升级前期望状态，成功版本切换 |
| `installed` / `disabled` | upgrade | 保持升级前状态 |
| 任一已安装状态 | 依赖/策略变化 | 必要时转为 `blocked` |
| `failed` | retry/recover | 依据恢复结果转为原期望状态或 `disabled` |

不允许从 `blocked` 直接假设启用成功。解除阻塞后必须重新执行依赖、权限和兼容性校验，再执行 Enable。

## 7.3 Install

Install 必须：

1. 接收 ZIP 并生成唯一 `operationId`。
2. 写入 staging 隔离目录。
3. 检查压缩包路径、文件数量、大小、压缩比和符号链接。
4. 解析并校验唯一 `plugin.json`。
5. 校验兼容性、依赖声明、权限字典、贡献能力和入口。
6. 计算包摘要并验证来源/签名策略。
7. 检查同一 `pluginId` 的版本冲突和依赖影响。
8. 将包原子移动到版本化安装目录。
9. 写入安装元数据和操作审计。
10. 最终状态为 `installed`，不自动启用。

Install 不执行插件业务入口、不注册运行时能力、不自动授予权限。失败必须清理 staging，不能留下可被识别为已安装的半成品。

## 7.4 Enable

Enable 必须：

1. 获取该插件生命周期操作锁。
2. 校验持久化状态、Core/API 兼容性、依赖、信任等级和权限。
3. 按依赖拓扑顺序准备依赖。
4. 在受控环境创建 PluginContext。
5. 执行允许的初始化/激活钩子，且必须有超时和资源限制。
6. 将贡献声明提交给对应 Registry 进行二次校验。
7. 形成新的候选 Runtime Registry Snapshot / Build（具体构建策略由 Frontend Runtime 文档约束）。
8. 执行健康检查和一致性检查。
9. 原子提交活动版本/快照。
10. 更新持久化状态为 `enabled` 并记录审计。

Enable 中途失败时，必须撤销本次新增注册、释放资源并恢复上一活动 Snapshot。不得留下半启用状态。若无法安全恢复，状态置为 `failed` 或 `blocked`，并停止对外提供该插件能力。

## 7.5 Disable

Disable 必须：

1. 阻止新请求继续进入该插件能力；
2. 先处理依赖者（拒绝、联动禁用或按明确策略处理）；
3. 执行有超时限制的清理钩子；
4. 从候选 Registry Snapshot 中移除该插件注册项；
5. 原子切换到不包含该插件的活动 Snapshot；
6. 释放运行时资源；
7. 保留插件包、配置和业务数据；
8. 更新状态为 `disabled` 并记录审计。

清理钩子失败不得阻止 Core 强制撤销注册项；必须记录失败原因。禁用不得删除页面数据。页面引用缺失能力时，应按对应 SDK 规则显示 Missing Widget、Layout fallback 或其他明确降级状态。

## 7.6 Upgrade

Upgrade 必须采用版本化、可回滚流程：

1. 获取生命周期操作锁并记录升级前状态、版本、授权和活动 Build ID。
2. 在独立 staging 安装并完整校验新版本。
3. 比较新旧 Manifest、依赖、权限和贡献能力。
4. 新增权限必须先取得管理员授权；未授权不得激活新版本。
5. 执行配置迁移和必要的数据迁移；迁移必须有版本号、幂等策略和失败处理。
6. 构建新候选产物；不得覆盖唯一可回滚版本。
7. 在候选环境验证插件、依赖、Registry、SSR/Hydration 兼容性。
8. 通过健康检查后原子切换活动版本和 Runtime Snapshot。
9. 保留旧版本和旧 Build，达到保留策略后才可清理。
10. 恢复升级前期望状态并记录审计。

升级失败时必须保持旧活动版本和旧 Snapshot 可用；如果数据迁移不可逆或无法安全回滚，则不得自动继续切换，必须进入人工恢复流程。升级不得静默修改已发布 Page Revision 或已生成页面快照。

P0 支持受限的安全升级：仅限受信任插件，必须保留旧包与旧 Build、校验权限/依赖/已发布引用、完成候选构建和健康检查后原子切换；不支持不可逆业务数据迁移。P0 不承诺无停机热升级。任何不能证明可回滚的升级必须拒绝执行。

## 7.7 Uninstall

Uninstall 必须：

1. 检查依赖者并按反向依赖顺序处理。
2. 检查 Page Draft、Published Page Revision、Template、Layout、Theme、Widget、Navigation、Service 等资源引用。
3. 向管理员展示将失效的引用和迁移选项。
4. 如果存在未处理且无法安全降级的引用，拒绝卸载。
5. 禁用插件并确认活动 Snapshot 已移除其能力。
6. 注销该插件所有 Registry 项和服务订阅。
7. 归档或保留插件配置、迁移记录和业务数据。
8. 删除插件代码包（保留策略允许时先归档）。
9. 写入卸载审计记录。

卸载代码不得默认删除插件业务表、用户内容、上传媒体或页面配置。删除数据必须是单独操作，具有独立权限、二次确认、影响预览和审计记录。

---

# 8. PluginContext 与插件通信

## 8.1 PluginContext

Plugin Runtime 只向插件注入受限上下文。概念结构：

```ts
interface PluginContext {
  plugin: {
    id: string
    version: string
    kind: PluginKind
  }
  apiVersion: string
  runtime: {
    target: 'admin' | 'public' | 'server' | 'isolated'
    buildId?: string
    snapshotId?: string
  }
  services: {
    logger: PluginLogger
    settings: PluginSettingsService
    events: PluginEventService
    permissions: PluginPermissionService
  }
  registries: PluginRegistryClients
}
```

此接口是概念契约。各 SDK 可以提供不同的类型包，但不得暴露绕过 Core 权限和 Registry 的底层句柄。

## 8.2 插件可以

- 通过公开 SDK 注册 Manifest 已声明且授权的能力。
- 通过 Core API 访问授权范围内的数据和服务。
- 通过插件自身配置服务保存配置。
- 通过 Event Bus 发布/订阅已授权事件。
- 通过公开、版本化的 Service Contract 调用其他插件服务。

## 8.3 插件不得

- 直接访问 Core 内部 Store、Router 或私有模块。
- 直接访问其他插件内部 Store、组件实例、DOM、源码路径或数据库表。
- 直接写入平台菜单、权限、注册表或安装元数据表。
- 通过全局变量暴露私有 API。
- 创建影响全站或其他插件的无作用域 CSS。
- 将函数、任意 JS、Vue 实例或可执行脚本写入 Page Schema、Template 或普通配置。
- 绕过 Core API 访问其他插件业务数据。

## 8.4 插件间通信

只允许：

1. 公开 Service Contract：定义稳定服务 ID、版本、输入输出、超时和权限要求。
2. Event Bus：事件必须有命名空间、版本、载荷 Schema 和权限约束。
3. Registry 元数据：只能发现公开能力，不得据此访问私有实现。

禁止源码级隐式依赖、直接数据库耦合和无版本约束的全局事件。

---

# 9. Registry 注册、所有权与持久化边界

## 9.1 Registry 所有权

Plugin Runtime 负责生命周期协调，不拥有各子系统能力的业务语义。每个 Registry 的定义、校验和运行时解析归对应子系统所有。

| Registry | 所属子系统 | 管理内容 |
|---|---|---|
| AdminMenuRegistry | Admin Shell | 后台菜单贡献 |
| AdminRouteRegistry | Admin Router | 后台插件路由 |
| PublicRouteRegistry | Public Router | 前台插件路由 |
| WidgetRegistry | Widget System | Widget Definition 与组件解析元数据 |
| LayoutRegistry | Layout System | Layout Definition |
| ThemeRegistry | Theme System | Theme Definition |
| IntegrationRegistry | Integration System | 外部集成能力 |
| EventRegistry | Event Bus | 事件订阅关系 |
| ServiceRegistry | Plugin Service Layer | 插件公开服务 |

## 9.2 注册项公共字段

每个 Registry 注册项至少具备：

- `pluginId`
- `pluginVersion`
- `registrationId`
- `contributionId`
- `apiVersion`
- `status`
- `sourceManifestDigest`

具体 SDK 可增加字段，但不得删除这些追踪所需信息或自行重新定义其含义。

## 9.3 注册规则

- 注册前必须验证插件状态、贡献声明、权限和 SDK 兼容性。
- 注册项 ID 在对应 Registry 内唯一。
- 冲突必须失败，不允许后加载覆盖先加载。
- Registry 必须支持按 `pluginId` 查询、完整枚举和批量注销。
- 注册与注销必须可重复执行，且具备幂等性。
- Registry 的运行时索引与用户持久化配置必须分离。
- 插件不得直接写 Registry 持久化表；若某类注册声明需要持久化，由 Core/子系统服务负责。

## 9.4 注册与发布不是同一概念

- Manifest `contributes` 是静态声明。
- Registry 候选项是经过校验、等待激活的注册结果。
- Active Registry Snapshot 是某次构建/运行时发布所使用的不可变注册集合。
- 禁用或升级必须生成新的候选集合并原子切换，不能原地修改正在服务请求使用的 Snapshot。

## 9.5 菜单与路由

- 菜单仅在插件启用、注册有效且当前用户权限满足时展示。
- 菜单隐藏不构成权限控制。
- 路由守卫和后端 API 必须独立校验身份与权限。
- 禁用插件后菜单和路由必须从活动注册快照中移除。
- 管理员对菜单排序、分组和显示的配置优先于插件默认值；插件不得强制覆盖管理员配置。

---

# 10. 插件配置、业务数据与迁移

## 10.1 配置归属

- 配置按 `pluginId` 命名空间隔离。
- Core 负责配置存储入口、访问控制和版本元数据。
- 插件负责定义自身配置 Schema、默认值和迁移规则。
- 插件不得读取或修改其他插件配置命名空间。
- 密钥、Token 等敏感配置必须加密存储，读取时按需脱敏；不得通过普通前端配置 API 返回明文。

## 10.2 业务数据归属

- 业务数据由对应 Feature/Integration 业务模块负责。
- 插件卸载默认保留业务数据。
- 重新安装相同 `pluginId` 时，必须校验数据 Schema 兼容性后才能恢复使用。
- 插件表和资源必须有稳定命名空间。
- 插件不得擅自修改 Core 表结构或其他插件业务表。

## 10.3 迁移规则

- 配置迁移和业务数据迁移必须区分。
- 每个迁移必须记录源版本、目标版本、迁移 ID、执行结果和时间。
- 迁移应尽量幂等；非幂等迁移必须有明确的重复执行保护。
- 迁移必须先在候选版本/副本环境验证。
- 无法安全回滚的数据迁移不得与代码版本切换混成一个不可恢复操作。
- Widget Config、Page Schema、Layout Config、Theme Config 的迁移分别由对应 SDK 定义，Core 只负责升级事务编排，不得代替子系统猜测配置语义。

---

# 11. 并发、幂等、超时与审计

## 11.1 操作互斥

同一 `pluginId` 同一时刻只允许一个生命周期变更操作。install、enable、disable、upgrade、uninstall 必须通过同一操作锁协调。

并发请求必须返回稳定错误码或当前 `operationId`，不得并行执行多个生命周期钩子。

## 11.2 幂等性

- 每个操作必须具有唯一 `operationId`。
- 重复提交相同操作请求不得重复注册、重复迁移或重复删除。
- 对已禁用插件执行 Disable 应返回幂等成功或明确状态结果。
- 对未安装插件执行 Uninstall 应返回明确的未安装结果。
- Registry 注册/注销必须可重试。
- 幂等键、操作参数摘要和执行结果必须可审计。

## 11.3 超时和失败隔离

- 生命周期钩子必须有平台设置的超时。
- 插件初始化异常不得阻止 Core 启动。
- 单插件失败不得阻止无依赖插件启动。
- Core 必须能够强制撤销插件注册项，即使插件清理钩子失败。
- 日志必须包含 `pluginId`、版本、阶段、错误码、`operationId` 和关联 Build/Snapshot ID（适用时）。

## 11.4 审计字段

至少记录：操作 ID、插件 ID、插件版本、操作类型、操作者、开始/结束时间、前后状态、权限变化、依赖变化、Manifest 摘要、Build ID、Snapshot ID、结果、错误码和脱敏错误摘要。

---

# 12. 数据模型建议

以下为逻辑模型，不替代最终数据库 DDL。

## 12.1 `plugin_installation`

记录当前安装实例和期望状态：

| 字段 | 说明 |
|---|---|
| `id` | 主键 |
| `plugin_id` | 稳定插件 ID，唯一 |
| `name` | 名称快照 |
| `version` | 当前安装版本 |
| `kind` | 插件类型 |
| `desired_status` | installed / enabled / disabled / blocked / failed |
| `trust_level` | 平台判定的信任等级 |
| `manifest_json` | Manifest 快照 |
| `manifest_digest` | Manifest 摘要 |
| `package_digest` | 包摘要 |
| `active_build_id` | 当前活动构建 ID，可空 |
| `installed_at` | 安装时间 |
| `updated_at` | 更新时间 |

## 12.2 `plugin_operation`

记录每次生命周期操作：

| 字段 | 说明 |
|---|---|
| `operation_id` | 唯一操作 ID |
| `plugin_id` | 插件 ID |
| `operation_type` | install/enable/disable/upgrade/uninstall |
| `operation_status` | queued/running/succeeded/failed/rolled_back/cancelled |
| `phase` | 当前执行阶段 |
| `from_version` / `to_version` | 版本变化 |
| `from_status` / `to_status` | 状态变化 |
| `previous_build_id` / `candidate_build_id` | 构建切换信息 |
| `operator_id` | 操作者 |
| `error_code` / `error_message` | 失败信息 |
| `started_at` / `finished_at` | 执行时间 |

## 12.3 `plugin_permission_grant`

记录授权：`plugin_id`、`permission_code`、`grant_status`、`manifest_digest`、`granted_by`、`granted_at`、`revoked_by`、`revoked_at`、`policy_version`。

## 12.4 `plugin_dependency`

记录已解析依赖：`plugin_id`、`dependency_plugin_id`、`version_range`、`resolved_version`、`optional`、`resolution_status`。

## 12.5 `plugin_config`

记录配置：`plugin_id`、`config_key`、`config_value`、`config_schema_version`、`updated_at`。敏感字段应采用独立加密策略。

## 12.6 `plugin_build` / `plugin_runtime_snapshot`

若 Public App 使用 Nuxt SSR 构建，应记录：

- Build ID、插件代码版本清单、包摘要、构建状态、构建产物位置、创建时间。
- Snapshot ID、Build ID、Page Revision ID、Layout/Theme 版本、注册清单摘要、发布状态。

具体 Snapshot Schema 由 Frontend Runtime Architecture 定义；本协议要求其不可变、可追踪、可回滚。

> 不建议把所有 Registry 项塞进一张万能表。插件声明、运行时索引、用户配置和发布快照是不同数据类型，应分别管理。

---

# 13. ZIP 包与目录约束

## 13.1 包结构示例

```text
com.example.blog-1.2.0.zip
└── plugin/
    ├── plugin.json
    ├── dist/
    │   ├── admin-entry.js
    │   ├── public-entry.js
    │   └── lifecycle.js
    ├── server/
    │   └── plugin-service.jar
    ├── assets/
    └── README.md
```

该结构仅为示例；具体运行目标不需要的目录可以省略。

## 13.2 包安全

- 必须有明确的插件根目录和唯一 Manifest。
- 禁止路径穿越、危险符号链接、设备文件和包外入口。
- 安装时不得执行任意 npm install、shell 脚本或远程下载脚本。
- 必须限制 ZIP 大小、解压后大小、文件数量、单文件大小和压缩比。
- 先解压到 staging 并校验，再原子移动到版本化目录。
- 包摘要必须记录；签名校验由发布渠道策略决定，但不得将无签名等同于可信。

## 13.3 目录建议

```text
/plugins
  /packages
    /com.example.blog
      /1.2.0
  /staging
  /backup
/builds
  /admin
  /public
/runtime-snapshots
```

具体目录属于部署实现，但必须支持隔离、版本并存、原子切换和回滚。

---

# 14. 管理 API 建议

以下为逻辑 API 建议，最终路径由统一后端 API 规范确定。

| 方法 | 路径 | 用途 |
|---|---|---|
| GET | `/admin/plugins` | 插件列表 |
| GET | `/admin/plugins/{pluginId}` | 插件详情 |
| POST | `/admin/plugins/install` | 上传并安装包 |
| POST | `/admin/plugins/{pluginId}/enable` | 启用 |
| POST | `/admin/plugins/{pluginId}/disable` | 禁用 |
| POST | `/admin/plugins/{pluginId}/upgrade` | 升级 |
| DELETE | `/admin/plugins/{pluginId}` | 卸载 |
| GET | `/admin/plugins/{pluginId}/dependencies` | 依赖关系 |
| GET | `/admin/plugins/{pluginId}/permissions` | 权限请求与授权 |
| PUT | `/admin/plugins/{pluginId}/permissions` | 授权/撤销 |
| GET | `/admin/plugin-operations/{operationId}` | 操作状态 |
| GET | `/admin/plugin-operations` | 操作历史 |
| GET | `/admin/plugin-builds` | 构建记录 |

API 要求：

- 管理 API 必须认证并校验管理员权限。
- 上传接口必须限制文件类型、体积和解压资源消耗。
- 状态变更必须支持 `operationId` 和幂等处理。
- 长耗时操作可以异步执行。
- 错误响应必须包含稳定错误码，不得返回未经脱敏的异常堆栈。

---

# 15. 错误码

| 错误码 | 含义 |
|---|---|
| `PLUGIN_MANIFEST_INVALID` | Manifest 无效 |
| `PLUGIN_MANIFEST_VERSION_UNSUPPORTED` | Manifest 版本不支持 |
| `PLUGIN_ID_CONFLICT` | 插件 ID 冲突 |
| `PLUGIN_VERSION_INCOMPATIBLE` | 插件/Core 版本不兼容 |
| `PLUGIN_API_INCOMPATIBLE` | Plugin API 版本不兼容 |
| `PLUGIN_RUNTIME_UNSUPPORTED` | 运行目标不支持 |
| `PLUGIN_DEPENDENCY_MISSING` | 必需依赖缺失 |
| `PLUGIN_DEPENDENCY_CONFLICT` | 依赖版本冲突 |
| `PLUGIN_DEPENDENCY_CYCLE` | 存在循环依赖 |
| `PLUGIN_DEPENDENTS_EXIST` | 存在依赖者 |
| `PLUGIN_PERMISSION_UNKNOWN` | 声明未知权限 |
| `PLUGIN_PERMISSION_DENIED` | 权限未授权 |
| `PLUGIN_TRUST_POLICY_DENIED` | 信任策略拒绝执行 |
| `PLUGIN_PACKAGE_UNSAFE` | 包结构或内容不安全 |
| `PLUGIN_STATE_INVALID` | 当前状态不允许操作 |
| `PLUGIN_OPERATION_IN_PROGRESS` | 已有生命周期操作执行中 |
| `PLUGIN_REGISTRATION_INVALID` | 注册定义无效 |
| `PLUGIN_REGISTRATION_CONFLICT` | Registry 注册冲突 |
| `PLUGIN_ACTIVATION_FAILED` | 激活失败 |
| `PLUGIN_DEACTIVATION_FAILED` | 清理失败 |
| `PLUGIN_BUILD_FAILED` | 构建失败 |
| `PLUGIN_SNAPSHOT_CONFLICT` | Snapshot 不一致或切换冲突 |
| `PLUGIN_UPGRADE_FAILED` | 升级失败 |
| `PLUGIN_ROLLBACK_FAILED` | 回滚失败 |
| `PLUGIN_REFERENCED` | 仍被页面或资源引用 |

---

# 16. 与其他子系统的职责边界

| 子系统 | 负责 | 不负责 |
|---|---|---|
| Core Plugin Protocol | 插件身份、Manifest、依赖、权限、信任、生命周期、操作协调 | 具体业务、页面渲染、子系统配置细节 |
| Plugin Runtime | 安装包、状态机、操作锁、上下文、生命周期编排 | Widget/Layout/Theme 的业务语义 |
| Permission Service | 权限字典、授权、撤销、运行时校验 | 仅靠隐藏菜单决定访问权限 |
| Widget System | Widget Definition、配置 Schema、组件解析与缺失降级 | 插件安装和权限授权 |
| Layout System | Shell、Region、Slot、Layout Preset | 插件安装和主题视觉 |
| Theme System | Tokens、主题资源和样式作用域 | 页面结构和 Shell 结构 |
| Page Runtime | 解析并渲染已发布 Page Schema | 执行任意页面脚本 |
| Page Builder | 编辑 Page Schema 草稿 | 直接写数据库或绕过 Page Service |
| Template System | 模板数据资产、安装、应用、依赖提示 | 作为可执行插件运行 |
| Frontend Runtime | Nuxt Build、Runtime Snapshot、SSR/Hydration 一致性 | 修改插件权限或业务数据 |
| Navigation Service | 导航数据 | 决定导航在 Shell 中的结构位置 |

## 16.1 安装 Blog 插件流程

1. Plugin Runtime 接收 ZIP 并写入 staging。
2. Core 校验 Manifest、依赖、权限请求、贡献声明和包安全。
3. 平台计算信任等级与允许的运行环境。
4. 插件包安装为 `installed`，不执行插件入口。
5. 管理员查看权限、依赖和运行风险并授权。
6. Enable 创建受限 PluginContext。
7. 插件贡献交由 AdminMenuRegistry、WidgetRegistry 等对应 Registry 校验。
8. 构建候选 Admin/Public Runtime（如涉及前端代码）。
9. 验证通过后原子激活并更新 Snapshot。
10. 禁用时生成不包含该插件注册项的新 Snapshot；业务数据保留。

---

# 17. P0 / P1 / P2 实施范围

## 17.1 P0 必须交付

- [ ] Manifest v1.1 JSON Schema 和唯一 `plugin.json` 规则。
- [ ] `kind`、SemVer、Core/API 兼容性校验。
- [ ] ZIP staging、路径安全、大小/数量限制、包摘要。
- [ ] 安装记录与版本化包存储。
- [ ] 持久化状态与 Operation 状态拆分。
- [ ] Install / Enable / Disable / Uninstall 基础闭环。
- [ ] P0 安全升级闭环：仅允许受信任插件、候选构建、配置兼容性校验、原子切换和旧版本回退；不支持不可逆业务数据迁移。
- [ ] 必需/可选依赖校验和循环依赖检测。
- [ ] 权限声明、授权、撤销和服务端校验。
- [ ] 平台信任等级元数据，不接受 Manifest 自报信任。
- [ ] PluginContext 最小接口。
- [ ] AdminMenuRegistry、AdminRouteRegistry 和至少一个真实 Widget Registry 接入。
- [ ] Registry 按 `pluginId` 完整查询和批量注销。
- [ ] 生命周期操作互斥、幂等和超时。
- [ ] 操作日志、稳定错误码和失败清理。
- [ ] 禁用后能力从活动注册集合中移除。
- [ ] 卸载前依赖与 Page/Template/Layout/Theme/Widget 引用检查。
- [ ] 插件业务数据默认保留。
- [ ] Public App 插件代码走受控 Build-time Registration，不在 SSR 请求中执行任意远程代码。

## 17.2 P1

- [ ] 完整签名与可信发布者证书体系。
- [ ] 插件市场和自动更新。
- [ ] 自动化配置/业务数据迁移编排、灰度升级和多版本并行验证。
- [ ] Isolated Runtime 的统一生命周期管理。
- [ ] iframe 第三方前端插件通信 SDK。
- [ ] 插件健康检查、资源配额和运行指标。
- [ ] 依赖自动安装与版本求解。
- [ ] 更细粒度的数据范围权限。
- [ ] 插件配置 Schema 自动迁移工具。

## 17.3 P2

- [ ] 多版本并行测试和灰度激活。
- [ ] 多租户插件隔离策略。
- [ ] 第三方插件沙箱自动化评估。
- [ ] 插件市场供应链风险评分。

## 17.4 明确禁止

- [ ] 任意第三方 JAR 直接加载主 JVM。
- [ ] 未审核第三方 JS 直接进入主应用同 Realm。
- [ ] SSR 请求期间动态下载并执行未知插件代码。
- [ ] 插件直接修改 Core/其他插件数据库表。
- [ ] 插件绕过 Registry 自行修改全局 Router 或菜单。
- [ ] 模板包执行任意 JS。
- [ ] 插件之间循环依赖。
- [ ] 卸载时自动删除业务数据。
- [ ] 覆盖唯一旧版本且不保留恢复点。

---

# 18. 验收标准

1. 合法 Feature 插件 ZIP 可安装，最终状态为 `installed`，且安装过程不执行插件业务入口。
2. Manifest 缺失、重复、格式错误或版本不支持时拒绝安装。
3. 声明未知权限时拒绝安装或进入明确的待处理状态，不得静默放行。
4. 插件不能通过 Manifest 自行声明为 `official` 或 `verified`。
5. 缺少必需依赖时不能启用，并返回明确错误码。
6. 循环依赖被检测并拒绝。
7. 未授权 API 调用在服务端被拒绝。
8. 插件启用后可通过对应 Registry 注册菜单、路由和 Widget。
9. 注册冲突不会覆盖先注册项。
10. 插件启用中途失败后，本次注册项全部回滚，旧 Snapshot 仍可用。
11. 插件禁用后活动 Snapshot 不再包含其能力，业务数据保留。
12. 插件清理钩子失败时 Core 仍能强制注销注册项并记录错误。
13. 存在必需依赖者时卸载被阻止并列出依赖者。
14. 存在页面或模板引用时，卸载前显示影响；未处理的关键引用会阻止卸载。
15. 同一插件并发状态变更不会并行执行生命周期钩子。
16. 插件升级不会产生新旧代码混合运行；失败时旧版本和旧 Snapshot 保持可恢复。
17. SSR 与 Hydration 使用同一 Build ID 和 Runtime Snapshot。
18. 插件异常不会导致 Core 或无依赖插件整体启动失败。
19. 所有生命周期操作、权限变化和版本切换均可审计。

---

# 19. AI 编码与 Code Review 防跑偏规则

以下约束必须附加到后续插件平台和插件开发任务中：

> 严格遵守《Core Plugin Protocol v1.1》。不得自行新增插件类型、Manifest 字段语义、生命周期状态、权限编码或注册机制；不得绕过 Plugin Runtime、Permission Service 或对应 Registry；不得将 Manifest 声明视为权限授权或信任证明；不得将 Template 当作可执行 Plugin；不得让未审核第三方代码进入主应用同 Realm 或 Nuxt SSR 执行链；不得在 SSR 请求期间下载并执行插件代码；不得直接修改其他插件内部状态、数据库表或私有 API；不得在禁用/卸载时默认删除业务数据；不得覆盖唯一可回滚版本；不得修改已发布 Page Revision 来迁就插件升级。若需求超出协议，必须先指出缺口并提出最小协议变更，等待确认后再编码。不得擅自扩大任务范围。

## 19.1 新增能力评审清单

任何新增插件能力必须回答：

1. 属于哪个 `kind` 和子系统？
2. 是否需要新增 Manifest `contributes` 字段？
3. 是否需要新增权限编码？风险等级和校验点是什么？
4. 由哪个 Registry 所有和校验？
5. 哪个 Runtime 执行？是否进入 Nuxt SSR？
6. 启用、禁用、升级、卸载时如何注册、注销和回滚？
7. 是否影响 Page Draft、Published Revision、Template 或 Runtime Snapshot？
8. 是否有配置/数据迁移？是否幂等、可恢复？
9. 如何观测失败和审计？
10. 是否扩大了信任边界或代码执行权限？

无法回答上述问题的能力不得直接进入编码。

---

# 20. 后续协议必须定义的内容

| 文档 | 必须定义 | 不得重新定义 |
|---|---|---|
| Page Schema | Page/Section/Layout/Widget 节点、版本、校验、迁移 | Plugin ID、插件生命周期 |
| Widget SDK | Widget Definition、configSchema、defaultConfig、WidgetContext、SSR 能力 | 插件授权和安装状态 |
| Layout SDK | LayoutDefinition、Shell Contract、Region、Slot、Preset、LayoutContext | 插件安装/信任机制 |
| Theme SDK | Theme Definition、Tokens、CSS Scope、主题优先级 | 插件权限模型 |
| Template SDK | Template Manifest、模板依赖、安装/应用/版本策略 | `kind: template` 或可执行插件生命周期 |
| Frontend Runtime Architecture | Nuxt Build、Runtime Snapshot、SSR/Hydration、插件构建激活 | Manifest 的公共身份字段 |
| Cross Plugin Contracts | Service Contract、Event Bus、Registry 跨系统协作 | 插件状态和授权语义 |

---

# 21. v1.0 → v1.1 迁移说明

| v1.0 | v1.1 | 迁移要求 |
|---|---|---|
| `schemaVersion` | `manifestVersion` | 迁移字段名；明确其只表示 Manifest 格式版本 |
| `apiVersion` | `compatibility.pluginApi` | 与 Core 版本兼容范围分离 |
| `engines.core` | `compatibility.core` | 统一兼容性声明位置 |
| `dependencies.core` | 移除 | Core 版本范围只保留在 `compatibility.core` |
| `trustLevel`（若由包提供） | 平台安装元数据 | 禁止从 Manifest 信任自报值 |
| `validating/enabling/disabling/upgrading/uninstalling` 混合状态 | 持久化状态 + Operation 状态 | 数据库迁移时将进行中的操作转为 Operation 记录；最终状态按恢复检查确定 |
| Registry 即时注册 | Candidate Registry + Active Snapshot | 运行时注册需通过候选集合和原子激活 |
| `entry.server` 默认可执行 | 受控 Server Runtime | 不可信 JAR 不得加载主 JVM |
| `kind: template`（如有实现） | Template 独立数据资产 | 转移至 Template Registry，不进入 Plugin Runtime |

迁移必须先备份原 Manifest 和插件安装元数据。无法映射的字段不得静默丢弃，应生成迁移报告并阻止自动启用。

---

# 22. 架构冻结清单

- [x] 所有可执行扩展使用统一 Plugin Manifest。
- [x] Template 是独立数据资产，不是 Plugin。
- [x] 插件类型、贡献能力、权限、信任等级分离。
- [x] 信任等级由平台判定，Manifest 不可自报。
- [x] 执行环境由平台策略决定，Manifest 仅声明运行目标。
- [x] 持久化插件状态、生命周期操作状态、运行时可用性三者分离。
- [x] 插件依赖使用 DAG。
- [x] 插件能力由对应子系统 Registry 所有和校验。
- [x] Registry 注册可追踪、幂等、按 pluginId 注销。
- [x] Nuxt SSR 采用受控构建产物和不可变 Runtime Snapshot。
- [x] 插件升级不得静默修改已发布页面快照。
- [x] 禁用/卸载默认保留业务数据。
- [x] 不可信前端/后端代码不得默认进入主应用安全上下文。

**结论：Core Plugin Protocol v1.1 是插件公共机制的唯一基线。其他 SDK 必须引用本协议，不得另造插件身份、权限、信任、生命周期或安装机制。该文档在完成六份协议联动评审和 JSON Schema 校验前，状态仍为“修订稿”，不能标记为最终冻结；当前按 ADR-0004 作为 P0 条件性实现基线使用，条件性基线不等于最终冻结。**
