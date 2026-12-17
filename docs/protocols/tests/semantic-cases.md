# Page Schema Semantic Validator 用例（待实现）

本文件定义 JSON Schema 第一层无法完成、必须由代码级 Semantic Validator（Page Service 权威校验）实现的第二层校验用例。当前批次（批次 B）仅定义用例，**未实现 Semantic Validator，不得将以下用例报告为已通过**。

## 1. 树级结构语义

| 用例 ID | 输入 | 预期结果 |
|---|---|---|
| SEM-ID-001 | 页面 Schema 中两个节点使用相同 `id` | 拒绝保存/发布，返回稳定错误码与重复 ID 路径 |
| SEM-ID-002 | 复制节点后仅修改父节点 ID，子节点沿用旧 ID | 拒绝；复制必须递归重建全部子节点 ID |
| SEM-LIMIT-001 | 节点深度超过配置最大值（P0 默认 12） | 拒绝；部署可收紧，页面数据不得放宽 |
| SEM-LIMIT-002 | 节点总数超过配置最大值（P0 默认 500） | 拒绝 |
| SEM-MATRIX-001 | Section 内嵌 Section（Schema 层已拒绝，Validator 复核） | 拒绝并返回父子矩阵错误 |
| SEM-MATRIX-002 | Container/Grid/Flex/Columns 内嵌 Section（Schema 层已拒绝，Validator 复核） | 拒绝并返回父子矩阵错误 |
| SEM-ROOT-001 | PageRoot 直接挂载 Widget | 拒绝并返回父子矩阵错误 |

## 2. Widget / Registry 语义

| 用例 ID | 输入 | 预期结果 |
|---|---|---|
| SEM-WIDGET-001 | WidgetRef 指向未安装/未启用插件或不存在的 Widget | 保存草稿按策略拒绝或标记；发布前按缺失 Widget 策略阻止/确认，保留节点与配置 |
| SEM-WIDGET-002 | WidgetRef 的 `widgetVersion`/`configVersion` 与当前 WidgetDefinition 不兼容 | 按 Missing Widget 降级或拒绝发布，不得猜测迁移 |
| SEM-WIDGET-003 | `config` 不符合 WidgetDefinition 的 `configSchema`/`defaultConfig` | 拒绝保存/发布并返回字段级错误 |
| SEM-WIDGET-004 | `repeatable=false` 的 Widget 在同一 Page Schema 出现第二个相同 widgetRef | 拒绝 |
| SEM-WIDGET-005 | `nestable=false` 的 Widget 试图承载子节点 | 拒绝（Schema 层一并阻断 children） |
| SEM-WIDGET-006 | 插件禁用/卸载后页面仍引用该 Widget | 保留节点和配置；运行时显示 Missing Widget 安全占位，不删除节点 |

## 3. Style / Theme / 安全语义

| 用例 ID | 输入 | 预期结果 |
|---|---|---|
| SEM-STYLE-001 | `style.tokens` 使用不在 Core/Theme/Widget 允许清单中的 Token 名称 | 拒绝保存/发布 |
| SEM-STYLE-002 | Token 值包含 `url(...)`、`javascript:`、`expression(...)`、`@import` 或任意 CSS 注入片段 | 拒绝；按 Token 类型校验值（颜色、长度、字体栈、阴影、透明度等） |
| SEM-STYLE-003 | `style.overrides` 嵌套包含选择器/任意 CSS 文本/可执行字符串 | 拒绝；仅允许受支持且有界的 JSON 值，视图渲染层只消费白名单 |
| SEM-STYLE-004 | Widget 实例的局部 Style 未通过该 WidgetDefinition 声明的 `styleSchema` 校验（未知属性、非法 Token 覆盖或未经允许的样式键） | 拒绝保存/发布；Widget 局部样式仅允许覆盖 Widget SDK 公开且 `styleSchema` 允许的白名单属性 |
| SEM-STYLE-005 | `responsive` 值包含未支持字段或非法断点值 | 拒绝 |
| SEM-PAGETYPE-001 | `root.config.pageType` 不在 Core 注册机制允许的页面类型集合内 | 拒绝保存/发布；Schema 不定义枚举，由 Semantic Validator 校验合法值 |
| SEM-URL-001 | `config` 中出现 `javascript:` URL、危险协议或未授权外链 | 拒绝 |

**Renderer 边界（约束说明，尚未以运行时测试验证）**：Renderer 只消费经过 JSON Schema 与 Semantic Validator 校验通过的 Theme Token 及 Widget 局部样式白名单属性；不得执行任意 CSS 文本、动态表达式或未经授权的样式指令。上述 SEM-STYLE-001～005 当前仅为待实现 Semantic Validator 的测试规格，不代表运行时安全已经实现或通过测试。

## 4. 未知节点与兼容策略

| 用例 ID | 输入 | 预期结果 |
|---|---|---|
| SEM-UNKNOWN-001 | 读取历史 Revision 含未知节点类型 | 不崩溃、不清空整页；原始 JSON 隔离保存到 `unknownNodePayload` 并显示安全占位 |
| SEM-UNKNOWN-002 | 未知节点/未知字段被尝试透传给组件 | 拒绝透传；未知字段默认拒绝保存 |

## 5. Template 与待实现边界

- `templateType: "site"` 由 Template Registry/平台在 P0 安装与应用入口拒绝（Schema 保留枚举仅作 P1 扩展位）。
- Section Template 插入必须经 Page Service `insertTemplateSection` 事务，重建全部 Node ID，失败整体回滚；验证用例归属 Template/Page 服务测试。
- 上述语义用例的代码实现、测试框架归属与错误码映射，需在对应模块实现批次中经批准后落地。
