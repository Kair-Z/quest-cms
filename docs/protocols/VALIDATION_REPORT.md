# 静态校验报告

## 执行结果

- JSON Schema 文件：6 个，全部通过 Draft 2020-12 Schema 自身校验。
- Schema `$id` URI：6 个，全部符合项目自控 URN 格式 `urn:quest-cms:schema:<name>:1.1`（ADR-0005）。
- 独立示例 JSON：6 个，全部通过对应 Schema 校验。
- 有效测试夹具（`docs/protocols/tests/valid/`）：4 个，全部通过对应 Schema 校验：
  - 既有 2 个（`style-overrides.json`、`section.json`）；
  - 新增完整嵌套布局 `nested-layout.json`（pageRoot → Section → Grid → Flex → Columns → Widget，同时覆盖 Spacer、Divider、responsive 与 StyleConfig）；
  - 新增 Template `section-content` 正例。
- 无效测试夹具（`docs/protocols/tests/invalid/`）：30 个，全部在 `docs/protocols/tests/manifest.json` 中显式声明；全部通过核心断言（instance path + validator keyword），无未声明的额外错误（`root-direct-widget` 的 2 条 Schema 派生错误已在清单中显式允许）；`messageContains` 为补充诊断约束，不因错误消息文本变化而判定结构断言失败。
- Markdown 中 JSON 代码块：13 个，全部可解析。
- 校验器负向自测试：`python scripts/test_validate_protocols.py` 全部通过（基准副本通过；移除清单反例、删除夹具文件、修改 expected keyword、删除 tests 目录、重命名夹具文件均导致校验失败；修改 messageContains 仅输出非致命诊断且仍通过）。
- 语义校验（Semantic Validator）用例：定义于 `docs/protocols/tests/semantic-cases.md`（含 SEM-STYLE-004 Widget `styleSchema` 与 Renderer 边界说明），尚未实现可执行代码，未在本报告中计为通过。

## 本轮覆盖的关键约束

- Page Schema：`root.config.pageType` 必填字符串（无枚举）；Section 不得嵌套 Section；Container/Grid/Flex/Columns 不得内嵌 Section；`style` 仅允许 `tokens`/`overrides` 及基础值约束；WidgetRef 版本字段完整；9 类节点统一引用 `styleConfig` 与 `responsiveConfig`。
- Template Manifest：`page` 类型 `payloadType` 必填且固定 `page-schema`；`section` 类型 `payloadType` 必填且限定为 `section-node`/`section-content`；`site` 保留扩展位但 P0 禁用（由平台/Registry 拒绝）。
- Widget Definition：`category` 必填。
- 6 个 Schema `$id` 全部为 `urn:quest-cms:schema:<name>:1.1`。

## 校验边界

本报告只代表静态 JSON Schema 与清单驱动的正反例夹具校验结果，不代表以下项目已完成：真实 Nuxt 4 构建/SSR/Hydration、Spring Boot 插件运行时与生命周期集成测试、代码级 Semantic Validator（树级唯一 ID、深度/数量、Registry 兼容、configSchema、Widget styleSchema、Theme Token 白名单与 URL 安全等）、构建/Snapshot 原子切换、权限绕过测试或威胁建模。上述项目必须在实现阶段通过代码级测试、集成测试和人工安全评审验证。
