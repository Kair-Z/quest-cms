# CMS Protocol Revision v1.1

本压缩包是插件化个人网站 CMS 的协议联动修订稿。当前状态：**P0 条件性实现基线（未最终冻结）**（见 `docs/adr/ADR-0004-protocol-v1.1-conditional-baseline.md`）。它作为当前 P0 实现的架构职责与字段语义基线，不是已完成真实 Nuxt/Spring Boot 集成测试的实现承诺，也不等于最终冻结。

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

`schemas/` 包含 Plugin Manifest、Page Schema、Widget Definition、Layout Definition、Theme Definition、Template Manifest 的 JSON Schema。Schema 是协议校验起点；`scripts/validate_protocols.py` 已在 CI 中固定 Draft 2020-12 校验器，并执行正例与反例夹具验证。语义校验（全树唯一 ID、深度/数量、Registry 兼容、configSchema、Token 白名单等）由后续代码级 Semantic Validator 负责，见 `tests/semantic-cases.md`。

## 关键架构决策

- Template 是数据资产，不是 `kind: template` 插件。
- 插件信任等级由平台判定，Manifest 不得自报信任或授权结果。
- `pluginVersion`、`widgetVersion`、`configVersion`、`pageSchemaVersion`、`templateVersion` 语义分离。
- Layout 可以重构 Shell，但必须且只能渲染一个 `CorePageOutlet`。
- Page Template 复用 Page Schema；应用模板必须重建 Page ID 和所有 Node ID。
- Public App 采用 Nuxt 4 SSR；Admin App 采用 Vue 3 + Vite SPA。
- 插件代码变更走受控构建；SSR 与 Hydration 使用同一不可变 Runtime Snapshot。
- P0 支持受限安全升级，不支持不可逆业务数据迁移；更完整迁移编排列为 P1。

## 状态说明

当前 v1.1 协议集按 ADR-0004 作为 **P0 条件性实现基线**：

- 已完成：静态一致性修订；6 个 JSON Schema 通过 Draft 2020-12 自身校验；6 个示例与正/反例夹具校验（`VALIDATION_REPORT.md`）；Schema `$id` 统一为项目自控 URN（ADR-0005）；Page Schema 双层校验职责与 Layout/Template/Widget 文档一致性修订。
- 尚未完成：真实 Nuxt 4 构建与 SSR/Hydration 原型验证、Spring Boot 插件运行时集成测试、Semantic Validator 及其负例测试（待 Page Service/相关模块实现）、威胁建模和最终人工冻结评审。
- 最终冻结前必须完成：Core 六协议联动评审、`Protocol_Consistency_and_Migration_v1.1.md` §6 验收清单、`Frontend_Runtime_Architecture_v1.0.md` §12 原型验证、Semantic Validator 用例落地、负责人最终冻结批准。

> 说明：JSON Schema 的 `$id` 已采用项目自控 URN 命名空间 `urn:quest-cms:schema:<name>:1.1`（ADR-0005）；不依赖未购买域名，且每个已发布版本的 `$id` 不可变。
