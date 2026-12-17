# ADR-0004: 协议 v1.1 作为 P0 条件性实现基线

| 字段 | 内容 |
|---|---|
| 编号 | ADR-0004 |
| 状态 | Accepted |
| 日期 | 2026-12-17 |
| 决策者 | 项目负责人 |
| 实施批次 | 批次 B |

## 背景

`docs/protocols/` 协议集 v1.1 已完成架构与字段语义设计，但各文档仍标注“修订稿 / 待交叉验收冻结”；`Protocol_Consistency_and_Migration_v1.1.md` §6 的 11 项编码前验收清单未勾选，`Frontend_Runtime_Architecture_v1.0.md` §12 的真实 Nuxt 4 原型验证未完成。实现工作需要明确的协议基线，但条件性基线不能被表述为最终冻结。

## 决策

1. 将当前 v1.1 协议集（Core Plugin Protocol、Page Schema、Widget SDK、Layout SDK、Theme SDK、Template SDK、Cross-Plugin Contracts、Frontend Runtime Architecture、Protocol Consistency & Migration）作为 **P0 条件性实现基线**。
2. 已明确的架构职责、字段语义、权限/信任/生命周期/Registry 边界不得随意改变；本基线不等于最终冻结。
3. 未解决或未完成的事项继续记录（见 `docs/protocols/README.md` 状态说明与各文档未决项），任何协议语义变更仍须按变更控制流程先批准后实施。
4. 统一各协议文档状态说明为条件性基线；`Protocol_Consistency` §6 复选框保持未勾选，最终冻结前必须逐项完成并记录评审证据。
5. 正式冻结的必要条件包括：交叉评审与 §6 验收清单完成、Frontend Runtime 原型验证完成、Schema 正反例与 Semantic Validator 用例落地、威胁建模与人工评审完成、负责人明确批准最终冻结。
6. 本 ADR 不改变任何既有协议条款语义。

## 后果

- 正面：批次 B 及后续开发有明确且受控的协议依据，避免以“最终冻结”名义跳过评审。
- 负面/风险：协议状态仍带条件性，后续原型验证发现的问题必须显式登记并通过修订流程处理，不能静默改语义。
- 协议影响：仅状态声明与文档一致性说明；无业务语义变更。

## 参考

- `docs/protocols/README.md`
- `docs/protocols/Protocol_Consistency_and_Migration_v1.1.md`
- `docs/protocols/Frontend_Runtime_Architecture_v1.0.md`
