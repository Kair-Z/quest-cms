# CMS Protocol Revision v1.1

本压缩包是插件化个人网站 CMS 的协议联动修订稿。状态：**待最终交叉评审与冻结**，不是已完成真实 Nuxt/Spring Boot 集成测试的实现承诺。

## 文档

1. `Core_Plugin_Protocol_v1.1.md`：插件公共身份、Manifest、依赖、权限、信任、生命周期、Registry。
2. `Page_Schema_v1.1.md`：页面节点、Widget 引用、草稿/发布 Revision、迁移和校验。
3. `Widget_SDK_v1.1.md`：Widget Definition、Config Schema、版本兼容、SSR 能力和上下文。
4. `Layout_SDK_v1.1.md`：网站 Shell、Region/Slot、CorePageOutlet、Preset 和切换。
5. `Theme_SDK_v1.1.md`：Design Tokens、CSS 作用域、组件预设和主题切换。
6. `Template_SDK_v1.1.md`：Template Manifest、全限定依赖、安装/应用、ID 重建。
7. `Cross_Plugin_Contracts_v1.0.md`：Event Bus 与 Plugin Service Contract 最小协议。
8. `Frontend_Runtime_Architecture_v1.0.md`：Nuxt 4 Public App、Admin SPA、Build、SSR/Hydration、Runtime Snapshot。
9. `Protocol_Consistency_and_Migration_v1.1.md`：跨协议矩阵、迁移与验收清单。

## JSON Schemas

`schemas/` 包含 Plugin Manifest、Page Schema、Widget Definition、Layout Definition、Theme Definition、Template Manifest 的 JSON Schema。Schema 是协议校验起点；仍需用真实样例执行正反例测试，并在 CI 中固定 Draft 2020-12 校验器。

## 关键冻结决策

- Template 是数据资产，不是 `kind: template` 插件。
- 插件信任等级由平台判定，Manifest 不得自报信任或授权结果。
- `pluginVersion`、`widgetVersion`、`configVersion`、`pageSchemaVersion`、`templateVersion` 语义分离。
- Layout 可以重构 Shell，但必须且只能渲染一个 `CorePageOutlet`。
- Page Template 复用 Page Schema；应用模板必须重建 Page ID 和所有 Node ID。
- Public App 采用 Nuxt 4 SSR；Admin App 采用 Vue 3 + Vite SPA。
- 插件代码变更走受控构建；SSR 与 Hydration 使用同一不可变 Runtime Snapshot。
- P0 支持受限安全升级，不支持不可逆业务数据迁移；更完整迁移编排列为 P1。

## 状态说明

文件中的协议定义已做静态一致性修订和 Schema 语法校验；尚未完成：真实 Nuxt 4 构建验证、Spring Boot 插件运行时集成测试、全部 JSON 示例正反例验证、威胁建模和最终人工冻结评审。

> 注意：JSON Schema 的 `$id` 使用 `https://cms.example/schemas/...` 作为示例命名空间。正式实现前应替换为项目实际控制的稳定 Schema URI，并保持版本不可变。
