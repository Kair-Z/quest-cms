# Protocol Tests

本目录存放协议 JSON Schema 的可执行正反例夹具、夹具清单与待实现的语义校验用例说明。

## 目录结构

```text
docs/protocols/tests/
├── manifest.json                  # 权威夹具清单：示例、正例、反例、预期错误与来源
├── valid/<schema-stem>/*.json     # 必须通过对应 JSON Schema
├── invalid/<schema-stem>/*.json   # 必须按清单声明的预期错误被拒绝
├── semantic-cases.md              # 代码级 Semantic Validator 的待实现用例
└── README.md
```

Schema 与夹具目录的映射规则：`<schema-stem>` 对应 `docs/protocols/schemas/<schema-stem>.schema.json`。

## 夹具清单（manifest.json）

`manifest.json` 是测试资产与运行时校验的唯一权威来源，要求：

- `schemas` 必须与 `docs/protocols/schemas/*.schema.json` 的 Schema 集合完全一致，每个 Schema 显式声明 `examples`、`validFixtures`、`invalidFixtures`（列表不得省略）。
- 每个反例声明：`schema`、`file`、`rule`、`expected.path`、`expected.keyword`；`expected.messageContains` 可选且仅作为补充诊断。**instance path 与 validator keyword 是核心通过/失败断言**；`messageContains` 不匹配只输出 `DIAGNOSTIC` 提示，不因错误消息文本变化使正确的结构断言判为无效。允许的 Schema 自身派生错误必须显式列入 `allowedAdditionalErrors`，未声明的额外错误视为无关错误并使校验失败。
- 每个反例通过 `source.base` 与 `source.modification` 记录来源基线及修改点（D4 可追溯性）。
- `expectedCounts` 固定声明 Schema、示例、正例夹具、反例夹具数量，实际数量与声明不一致即失败。
- 校验脚本会同时比对实际发现文件集合与清单文件集合：缺失、改名、多余文件、删除目录或修改预期错误元数据都会失败。

`expected` 匹配规则支持 `oneOf` / `anyOf` / `allOf` 组合错误：脚本递归检查 `ValidationError.context` 查找声明的目标错误路径与关键字，核心断言严格匹配 `path + keyword`（不放宽），同时拒绝清单未声明的无关顶层错误；`messageContains` 变化只产生诊断信息。仅 `errors.length > 0` 不再被视为反例通过。`jsonschema` 版本约束为 `>=4.20,<5`，当前使用 `ValidationError.absolute_path / validator / context / message` 稳定字段。

## 执行方式

```bash
python scripts/validate_protocols.py          # 正常校验协议、Schema、示例与夹具
python scripts/test_validate_protocols.py    # 校验器负向自测试（临时副本，自动清理）
```

`test_validate_protocols.py` 在系统临时目录复制 `docs/protocols` 与校验脚本后执行，覆盖：基准副本通过；移除清单反例条目、删除夹具文件、修改 expected keyword、删除 tests 目录、重命名夹具文件均要求校验器以非零退出并返回 `PROTOCOL VALIDATION FAILED`；修改 `messageContains` 文本仍应通过核心断言并输出非致命 `DIAGNOSTIC`。不会修改真实测试资产。

## 边界说明

- JSON Schema 只负责结构、类型、必填项、节点组合和基础值约束。
- `semantic-cases.md` 所列的 Semantic Validator 用例（全树唯一 ID、深度/数量限制、Registry 解析、Widget 版本兼容、`configSchema`、Widget `styleSchema`、Theme Token 白名单、URL/安全校验等）**尚未有可执行运行时代码，不得声称已通过**；这些用例将在 Page Service / 相关模块实现时通过真实测试验证。
- `SHA256SUMS.txt` 的范围：仅覆盖协议与守卫资产（守卫配置、`docs/adr/`、`docs/migrations/`、`docs/protocols/` 含 `tests/manifest.json` 与全部夹具、`packages/protocol/schemas/` 生成镜像、`scripts/` 含自测与同步脚本）；**不覆盖** `backend/server/**` Java/Maven 工程、`apps/**` 与 `packages/**` 业务/共享库代码（协议镜像除外）、根 `package.json`/`package-lock.json`/`pom.xml`/`mvnw`、构建产物及运行数据，不代表整个仓库所有文件；范围头部注释同步写在该文件中。`SHA256SUMS.txt` 自身无法自包含哈希，因此不在清单条目内。
