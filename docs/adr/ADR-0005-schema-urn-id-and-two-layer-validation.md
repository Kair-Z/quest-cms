# ADR-0005: JSON Schema `$id` 采用项目自控 URN 与 Page Schema 双层校验

| 字段 | 内容 |
|---|---|
| 编号 | ADR-0005 |
| 状态 | Accepted |
| 日期 | 2026-12-17 |
| 决策者 | 项目负责人 |
| 实施批次 | 批次 B |

## 背景

1. 6 个 JSON Schema 的 `$id` 原使用占位命名空间 `https://cms.example/schemas/...`，依赖未购买域名且可能在正式实现前造成不稳定的 Schema 身份。
2. Page Schema 当前 JSON Schema 对节点父子关系、StyleConfig 和根 `config.pageType` 约束不足；但 JSON Schema 无法表达全树唯一 ID、深度/数量限制、Registry 引用、Widget 版本兼容与 `configSchema` 等跨资源语义。

## 决策

### 1. Schema `$id` 采用项目自控 URN

- 6 个 Schema 的 `$id` 统一为 `urn:quest-cms:schema:<name>:1.1`：
  - `urn:quest-cms:schema:plugin-manifest:1.1`
  - `urn:quest-cms:schema:page-schema:1.1`
  - `urn:quest-cms:schema:widget-definition:1.1`
  - `urn:quest-cms:schema:layout-definition:1.1`
  - `urn:quest-cms:schema:theme-definition:1.1`
  - `urn:quest-cms:schema:template-manifest:1.1`
- URN 不依赖域名购买，不依赖仓库/账号地址；版本化命名空间 `:1.1` 不可变，后续新版本不得复用或改写既有版本的 `$id`。
- `$schema` 保持 Draft 2020-12 元 Schema URI；校验脚本检查 `$id` 格式并执行 Draft 2020-12 校验。
- 内部引用继续使用 JSON Pointer（`#/$defs/...`），无需远程解析。

### 2. Page Schema 采用双层校验架构

- **第一层：JSON Schema**——负责字段结构、数据类型、必填项、允许的节点组合和基础值约束：
  - `root.config.pageType` 为必填字符串，不设置枚举；合法值由 Core 注册机制（Page Service）校验；
  - Section/容器 children 使用不含 Section 的 `layoutNode` 联合，禁止 Section 嵌套 Section、禁止 Container/Grid/Flex/Columns 内嵌 Section；
  - `StyleConfig` 仅允许 `tokens`/`overrides` 顶层字段，`tokens` 键需满足 Token 键名格式且值为字符串或数字，`overrides` 为合规键名到 JSON 值的映射。
- **第二层：Semantic Validator**——负责全树节点 ID 唯一性、最大深度（P0 默认 12）与最大节点数（P0 默认 500）、Widget Registry 引用解析与版本兼容、Widget `configSchema`、Theme Token 白名单、URL/可执行内容安全校验及未知节点隔离（`unknownNodePayload`）。其用例定义在 `docs/protocols/tests/semantic-cases.md`，将在后续模块实现时通过真实测试验证。
- 所有 Schema 修订均须配套正例与反例夹具；执行入口为 `python scripts/validate_protocols.py`。

### 3. 同步文档一致性

- Layout SDK：补充 `layoutVersion` 定义与 `custom` Region；明确 v1.0 `pluginId` 与 `capabilities` 旧字段退役。
- Template SDK：明确 `templateType` 与 `payloadType` 对应规则；P0 禁用 Site Template 安装/应用。
- Widget SDK：明确 `category` 必填；说明 v1.1 Definition 不含 `pluginId`。
- Theme SDK：说明 `ThemeDefinition` 不含 `pluginId`。
- 各协议统一 P0 条件性实现基线状态说明（ADR-0004）。

## 后果

- 正面：Schema 身份稳定且不依赖域名；结构约束在 Schema 层提前拦截非法节点与样式结构；语义校验职责清晰，不把 JSON Schema 表达不了的能力伪装成已验证。
- 负面/风险：依赖完整语义的用例必须等 Semantic Validator 实现，当前仅结构化用例可执行；Schema 收紧可能拒绝旧的宽松数据，需要按迁移/兼容策略处理（未经批准不自动迁移已发布页面）。
- 协议影响：属于已批准的协议配套携带 Schema 修订与文档澄清，不新增权限、生命周期、Registry 或插件能力语义。

## 参考

- `docs/protocols/schemas/*.schema.json`
- `docs/protocols/Page_Schema_v1.1.md`
- `docs/protocols/tests/`
- `scripts/validate_protocols.py`
- `docs/protocols/VALIDATION_REPORT.md`
