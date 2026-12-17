# Cross-Plugin Contracts（跨插件通信最小协议）

> 版本：v1.0  | 状态：P0 条件性实现基线（v1.1 协议集配套规范，未最终冻结）  | 适用：Plugin Runtime、Feature、Layout、Widget、Theme、Integration

## 1. 目标与边界

本文件定义跨插件 Event Bus 与 Plugin Service Contract 的最小可执行契约。插件不得直接 import 其他插件私有模块、读取其他插件 Store/数据库表或绕过 Core API。所有跨插件交互必须经 Core Service Gateway 或 Event Bus。

## 2. 命名与身份

- `pluginId`：插件稳定 ID。
- `serviceId`：`pluginId/serviceName`，全局唯一。
- `eventType`：`pluginId.event-name.vN`，小写点分隔，版本显式。
- `contractVersion`：SemVer；破坏性变更提升 MAJOR。
- `registrationId`：每次运行时注册由 Core 分配，不由插件伪造。
- `correlationId`：跨服务/事件链路追踪 ID；`idempotencyKey`：写操作幂等键。

## 3. Event Definition

插件通过 Core Manifest `contributes.events[]` 声明事件 Definition 文件。事件定义至少包括 `eventType`、`version`、`payloadSchema`、`visibility`（internal/site/public）、`sensitivity`、`retention` 和 `delivery`。事件 payload 只允许 JSON 数据，必须通过 Schema 校验；不得包含凭证、密钥、会话 Cookie 或未经脱敏的敏感个人数据。

## 4. 发布与订阅

- 发布者必须获得 Core 权限 `event.publish`；订阅者必须获得 Core 权限 `event.subscribe`。Event Registry 还必须按事件 Definition 的 visibility、publisher allow-list、subscriber allow-list 和数据范围执行逐事件授权；不得把任意 `eventType` 拼接成未注册的权限编码。
- 订阅只能在插件 Enabled 状态生效；Disable/Uninstall 必须同步注销全部订阅。
- 订阅范围必须由 Event Definition 限定；public 事件仅允许明确标记为公开的数据。
- 事件默认至少一次投递；消费者必须幂等。P0 不承诺全局严格顺序；同一 aggregateKey 可由实现提供分区内顺序。
- 事件失败可重试，采用指数退避和最大重试次数；超过上限进入 Dead Letter 并可审计。
- 事件处理必须设置超时、最大 payload 大小和最大重试次数。
- 插件不能阻塞发布者主事务等待任意订阅者完成。需要可靠一致性时采用 Outbox/Inbox。

## 5. Event API 概念

```ts
interface EventEnvelope<T extends JsonValue = JsonValue> {
  eventId: string; eventType: string; eventVersion: string
  producerPluginId: string; occurredAt: string
  correlationId: string; aggregateKey?: string
  payload: T
}
interface EventBus {
  publish(eventType: string, payload: JsonValue, options?: { idempotencyKey?: string; correlationId?: string }): Promise<void>
  subscribe(eventType: string, handler: (event: EventEnvelope) => Promise<void>): Unsubscribe
}
```

`occurredAt` 由 Core 生成。消费者不能修改 envelope。handler 必须可重复执行且不能假设只调用一次。

## 6. Plugin Service Contract

服务提供者通过 `contributes.services[]` 声明 `serviceId`、`contractVersion`、方法列表、请求/响应 JSON Schema、所需权限、超时和幂等策略。提供者必须获得 Core 权限 `service.provide`；消费者必须获得 `service.consume`，并由 Service Gateway 按服务/方法 allow-list 进一步授权。消费者只能调用服务公开的方法，不得访问实现细节。

```ts
interface ServiceMethodDefinition {
  name: string; requestSchema: JsonSchema; responseSchema: JsonSchema
  timeoutMs: number; idempotent: boolean; requiredPermission?: string
}
interface PluginServiceGateway {
  call<TReq extends JsonValue,TRes extends JsonValue>(
    serviceId: string, method: string, request: TReq, options?: {
      contractVersionRange?: string; timeoutMs?: number; idempotencyKey?: string; correlationId?: string
    }
  ): Promise<TRes>
}
```

## 7. 调用策略

- P0 同进程调用也必须经过 Gateway，统一鉴权、Schema 校验、超时、审计和追踪。
- 超时默认 3 秒，单次调用最大值由 Core 策略限制；调用方可声明更短超时，不得无限延长。
- 自动重试仅允许幂等方法；非幂等写方法必须提供 idempotencyKey 或禁止重试。
- 服务不存在、版本不兼容、权限不足、Schema 错误、超时、业务错误使用不同错误码。
- 服务提供者禁用时，Gateway 返回 `SERVICE_UNAVAILABLE`；不得路由到已禁用版本。
- 禁用插件前先停止新调用，再等待在途调用到达 drain timeout；超时后取消/失败并审计。

## 8. 兼容性与版本

Patch：不改变行为的修复；Minor：向后兼容新增可选字段/方法；Major：移除/重命名/改变语义或收紧 Schema。消费者必须声明支持的版本范围。Core 不得在版本范围不匹配时静默降级。事件和服务契约必须保留旧版本过渡期或明确拒绝升级。

## 9. P0 / P1

P0：事件 Schema；服务 Schema；命名和版本；权限校验；订阅生命周期；超时；幂等；错误码；审计与 correlationId。

P1：跨进程 RPC；分布式 Event Bus；全局严格排序；服务发现负载均衡；多租户配额和高级熔断。

## 10. 编码红线

- 不得跨插件直接 import 私有实现。
- 不得将 Event Bus 当作同步 RPC。
- 不得对非幂等写方法自动重试。
- 不得在事件 payload 传递密钥、Cookie 或任意对象实例。
- 不得在插件禁用后保留有效订阅或服务注册。
- 不得用服务版本不匹配时的静默 fallback 掩盖契约错误。
