# Protocol Consistency & Migration（协议一致性与迁移说明）

> 版本：v1.1 | 状态：P0 条件性实现基线配套验收文件（未最终冻结）

> 说明：本文件作为 P0 条件性实现基线（ADR-0004）的配套验收文件。§6“编码前验收清单”中的复选框保持未勾选状态，条件性基线不改变最终冻结前置条件；最终冻结前必须逐项完成并记录评审证据。

## 1. 文档集与依赖关系

```text
Core Plugin Protocol v1.1
  ├── Layout SDK v1.1
  ├── Widget SDK v1.1 ── Page Schema v1.1
  ├── Theme SDK v1.1
  ├── Template SDK v1.1 ── Page Schema v1.1 / Core Plugin Protocol v1.1
  └── Cross-Plugin Contracts v1.0
```

Core 定义唯一插件身份、Manifest、权限、信任、生命周期、注册和卸载检查；SDK 只定义各自 contribution definition 和数据契约。Page Schema 是 Page Builder、Page Runtime、Widget、Template 共同依赖的数据结构。

## 2. 旧版冲突关闭表

| 审查项 | v1.1 决议 | 主要落点 |
|---|---|---|
| P0-01 Manifest 多套结构 | 唯一 plugin.json；contribution definition 分离 | Core + Layout/Widget/Theme |
| P0-02 Template kind 冲突 | Template 独立 template.json，无 plugin kind | Template |
| P0-03 trust 与执行环境 | trustLevel 平台记录；执行策略强制绑定 | Core |
| P0-04 生命周期/升级范围 | 持久化状态/operation/runtime availability 分离；P0 受限安全 Upgrade，P1 自动化数据迁移 | Core |
| P0-05 main 与 outlet | main 受保护；恰好一个 CorePageOutlet；不做普通 Slot | Layout |
| P0-06 Page Node 不完整 | 完整联合类型、父子矩阵、字段校验 | Page |
| P0-07 Widget 版本不清 | pluginVersion/widgetVersion/configVersion 分离 | Page + Widget |
| P0-08 Template 依赖引用 | plugin/widget/theme/layout 全限定资源引用 | Template |
| P1-01 Slot componentRef | 只允许 WidgetRef/CoreSlotRef | Layout |
| P1-02 Preset/Config | Preset 解析为 Config 快照 | Layout |
| P1-03 Token/CSS | 确定映射 + data-site-theme 作用域 | Theme |
| P1-04 Widget preset | 绑定结构化 WidgetRef 和公开 styleSchema | Theme + Widget |
| P1-05 Page 元数据 | Page Service 唯一权威 | Page |
| P1-06 Section 插入 | Page Service 原子命令 | Page + Template |
| P1-07 卸载引用检查 | Resource Reference Index 全范围 | Core |
| P1-08 Registry 持久化 | Manifest/Installation/Grant/Config/Active/Runtime 分离 | Core + 各 SDK |
| 公共协议缺口 | Event Bus + Service Contract 最小契约 | Cross-Plugin Contracts |

## 3. P0 实施边界（统一版）

### Core

- Plugin Manifest JSON Schema 与 ZIP 校验；
- 安装、依赖 DAG、权限授权与运行时校验；
- trustLevel 与执行环境策略；
- Install/Enable/Disable/Uninstall；
- Registry 原子提交/补偿注销；
- Resource Reference Index；
- 审计、操作互斥、启动恢复。

### Layout

- Core Default Layout；一个可信 Sidebar Layout Plugin；
- 标准 Region 与 protected main；
- 唯一 CorePageOutlet 校验；
- WidgetRef/CoreSlotRef Slot；
- Preset Config 快照；切换预览/回滚。

### Widget / Page

- 一个 Feature 插件贡献 1–2 个真实 Widget；
- WidgetDefinition JSON Schema 和 Config 表单；
- Page Schema 完整节点类型、父子矩阵、限制；
- Editor/Preview/Public 三模式；Missing Widget；
- 草稿/发布分离、不可变 Revision、乐观锁；
- Section Template 插入由 Page Service 原子完成。

### Theme

- Core Default Theme + 一个 Theme Plugin；
- Token 映射和必需 Token 校验；
- `[data-site-theme]` CSS 作用域；
- 预览、切换、资源卸载和失败回滚。

### Template

- Page Template + Section Template；
- 独立 Manifest；ZIP 静态资源校验；
- 安装/应用分离；依赖收集与确认；
- 应用时重建 ID；模板升级不改已创建页面。

### Cross-Plugin Contracts

- Event Definition 和 Service Contract Schema；
- 权限、版本、超时、幂等、审计；
- 禁用时注销订阅和服务。

## 4. P0 明确不做

- 未审核第三方 JS 进入主 Realm；
- 第三方 JAR 加载进 Core 主 JVM；
- iframe 完整沙箱和跨进程 RPC；
- 无停机热升级和请求中热替换；P0 只支持受限安全升级、候选构建与原子回退。
- 市场支付、评价、自动更新；
- 任意 Shell DOM 拖拽；
- 任意 CSS/JS 注入；
- Site Template 自动化；
- 页面级 Layout/Theme；
- 多人协同编辑。

## 5. 数据库与服务边界建议

Core 持久化：plugin_installation、plugin_permission_grant、plugin_operation_log、plugin_dependency、plugin_config、plugin_registration_audit、resource_reference（可重建）。

Layout 持久化：layout installation metadata 由 Core 统一安装记录管理；layout_config、layout_config_revision、active_layout pointer、slot_config。

Theme 持久化：theme_config、theme_config_revision、active_theme pointer；CSS 资源由资源存储管理。

Page 持久化：site_page 元信息、page_draft、page_revision、published_revision pointer；Page Service 唯一写入。

Template 持久化：site_template、site_template_revision、site_template_install_record、template_asset_reference。模板引用不构成已生成页面的实时父子依赖。

运行时 Vue 组件、函数、Registry 实例不得进入数据库。所有 JSON Config 必须带 schema/config version。

## 6. 编码前验收清单

- [ ] 所有 SDK 引用相同的 Core Manifest 字段，无顶层扩展冲突。
- [ ] `plugin.json` 和 `template.json` 的 Schema、文件名和解析器完全分离。
- [ ] trustLevel 不由 Manifest 自声明。
- [ ] P0 状态模型将持久化状态（installed/enabled/disabled/blocked/failed）与 Operation 阶段分离，不将 validating/enabling/upgrading 当作最终状态。
- [ ] CorePageOutlet 运行时校验恰好一次。
- [ ] WidgetRef 三个版本字段语义明确。
- [ ] Page Schema 每个节点字段、父子关系和未知节点行为明确。
- [ ] Template 依赖引用全部可全局定位。
- [ ] Resource Reference Index 覆盖草稿、发布、历史、模板、Layout、Theme、Slot、导航、依赖。
- [ ] Event Bus/Service Gateway 有 Schema、权限、超时、幂等和禁用注销。
- [ ] P0 仅包含受限安全 Upgrade；不包含无停机热替换、第三方主 JVM 加载和未审核主 Realm 执行。

## 7. 版本兼容与迁移原则

v1.0 文档作为历史基线保留，不直接覆盖。v1.1 实现从新建数据开始采用新字段；如已有 v1.0 Manifest/Page Schema/Template 数据，必须通过显式迁移工具转换。迁移需生成备份、输出差异报告、校验新 Schema、失败回滚。禁止在运行时同时猜测两套字段语义。

建议迁移：

1. Plugin Manifest：`schemaVersion` → `manifestSchemaVersion`；`dependencies.plugins[].version` → `versionRange`；将 Layout/Theme contribution 中的 `entry` 迁入 definition 文件；平台侧写入 trustLevel。
2. Page Widget Node：旧 `widget.version` 先映射到 `pluginVersion` 的候选值，但不能凭旧字段推断 `widgetVersion`；必须读取安装包 WidgetDefinition 生成 widgetVersion/configVersion，无法匹配则标记 Missing Widget 并保留原始 payload。
3. Template Manifest：删除 `kind`、`apiVersion`；`schemaVersion` → `templateSchemaVersion`；依赖改为全限定引用；扫描 Schema 自动补齐 Widget 依赖。
4. Theme CSS：从 `:root` 迁移到 `[data-site-theme]`；无法安全作用域化的规则需人工审查，不能自动全局注入。
5. Layout：把 `main` 普通 Region 声明转换为 protected main 元数据，并确保组件树只渲染一个 CorePageOutlet；不满足则不允许启用。

## 8. 变更控制

任何新增插件能力、节点类型、Region、Token 类别、Widget 能力、Template 依赖类型、事件或服务方法，都必须先提交协议变更：说明目标、字段/接口、权限、兼容策略、迁移、失败行为、P0/P1 和验收用例。协议未更新并通过交叉审查前不得进入实现。
