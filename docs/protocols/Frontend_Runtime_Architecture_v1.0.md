# Frontend Runtime Architecture（前端运行时架构）

> 文档版本：v1.0  
> 状态：P0 条件性实现基线（协议修订稿；待技术原型验证，未最终冻结）
> 适用项目：插件化个人网站 CMS  
> 依赖：Core Plugin Protocol v1.1、Page Schema v1.1、Widget SDK v1.1、Layout SDK v1.1、Theme SDK v1.1、Template SDK v1.1

## 1. 目标与架构决策

本文定义 Public App、Admin App、插件构建、SSR、Hydration、Runtime Snapshot 和运行时注册表的边界。本文不替代各子系统 SDK。

| 应用 | 技术方案 | 渲染方式 | 职责 |
|---|---|---|---|
| Public App | Nuxt 4 + Vue 3 + TypeScript | SSR；可选 SSG/缓存 | 面向访客的网站页面、SEO、页面渲染 |
| Admin App | Vue 3 + Vite + TypeScript + Element Plus | SPA | 插件管理、Page Builder、Layout/Theme/Template 管理 |
| Backend | Spring Boot | API / 受控服务 | 插件元数据、权限、页面版本、资源、发布与审计 |

Public App 与 Admin App 独立构建、部署。两者可以共享协议类型和 SDK 包，但不得共享运行时 Store、Router 实例或执行上下文。

## 2. 插件代码发布策略

第一版采用 **Build-time Registration + Runtime Configuration**：

- 新增、删除、升级插件代码，或改变前端可执行入口：触发受控构建并生成新的 Build ID。
- Page Schema、Widget Config、Layout Config、Theme Config、Navigation 数据和内容数据变化：只更新运行时数据，不触发前端代码构建。
- Runtime Registry 由当前 Build 的静态插件清单与运行时配置共同形成。
- SSR 请求期间不得下载并执行未知远程 JavaScript，不得动态 import 任意数据库路径。
- Module Federation 不作为 P0 强制依赖；引入前必须完成 Nuxt 服务端加载、客户端加载和 Hydration 一致性验证。

## 3. Runtime Snapshot

每次 Public SSR 请求必须绑定一个不可变 Runtime Snapshot。至少包含：

```ts
interface RuntimeSnapshot {
  snapshotId: string
  buildId: string
  pluginSet: Array<{ pluginId: string; pluginVersion: string; packageDigest: string }>
  registryDigest: string
  pageRevisionId: string
  layoutRef: { pluginId: string; layoutId: string; layoutVersion: string }
  themeRef: { pluginId: string; themeId: string; themeVersion: string }
  createdAt: string
}
```

规则：
- Snapshot 必须由服务端发布流程生成并签名/校验摘要。
- SSR 和客户端 Hydration 必须使用同一 Snapshot，不得各自重新解析“当前活动版本”。
- Snapshot 一经发布不可原地修改；变更生成新 Snapshot 并原子切换活动指针。
- 请求处理期间不得把用户、租户、路由或请求状态写入进程级共享 Registry。
- Snapshot 引用的 Build、插件包、Page Revision、Layout、Theme 资源必须在保留期内可读取。

## 4. Public 请求与渲染流程

1. 请求进入 Nuxt 4 Server Runtime。
2. 根据 Host/站点 ID 读取当前活动 Runtime Snapshot。
3. 校验 Snapshot 对应 Build 和资源清单可用。
4. 读取 Page Service 当前发布 Revision；不得读取草稿。
5. 根据 Snapshot 中的 LayoutRef、ThemeRef 解析定义。
6. Layout 渲染 Shell；必须且只能渲染一次 `CorePageOutlet`。
7. Page Runtime 校验并渲染 Page Schema。
8. Widget Registry 解析结构化 WidgetRef；按 SSR 能力处理。
9. 输出 HTML、Hydration 数据和 Snapshot 标识。
10. 客户端使用相同 Build ID、Snapshot ID 和 Registry Digest Hydrate。

任何关键版本不匹配时，必须返回受控错误或降级页面，不得以另一个版本悄悄 Hydrate。

## 5. Widget SSR 能力

WidgetDefinition 必须声明 SSR 能力：

- `ssr`：可在服务端渲染；SSR 与客户端使用相同定义和数据契约。
- `client-only`：只在客户端挂载；服务端输出稳定占位结构，避免 Hydration DOM 不一致。
- `ssr-required`：业务要求 SSR；若当前运行环境无法 SSR，发布或构建校验必须失败。

Widget 的服务端数据访问必须经过受控 API/Service；不得直接访问 Admin Store、浏览器对象或任意数据库连接。服务端渲染不得依赖请求间共享可变状态。

## 6. Layout 与 Theme 的 Nuxt 集成

- Layout Plugin 可以重构整个 Public Shell DOM，但必须保留唯一 `CorePageOutlet`。
- Layout 的组件入口必须进入当前 Build 的静态注册表；不能在 SSR 请求中按字符串路径动态执行。
- Theme 通过 `[data-site-theme]` 作用域注入 Tokens/CSS，不得污染 Admin App 或其他站点。
- Layout 决定结构和定位；Theme 决定视觉 Tokens；二者在 Snapshot 中固定版本。
- Layout/Theme 切换通过候选 Snapshot 预览、校验、原子激活；失败恢复旧 Snapshot。

## 7. Admin App 边界

Admin App 作为 SPA 管理界面：
- 通过 Core Plugin Runtime API 管理插件安装、授权、启用、禁用、升级和卸载。
- 通过 Page Service 保存草稿、发布和回滚页面 Revision。
- Page Builder 只维护 Editor Store；不得直接写数据库。
- Widget 属性面板由 Widget Config Schema 生成。
- Layout/Theme/Template 管理器只能调用各自 Service，不得直接修改 Registry 内部数据。
- Admin App 的权限隐藏只改善交互，后端 API 必须再次授权。

## 8. 信任与执行边界

- Core 自有、审核通过的前端代码可进入受控构建产物。
- 未审核第三方前端代码不得默认进入主应用同一 JavaScript Realm。
- 不可信 UI 扩展应采用 iframe + 独立 Origin + 严格 postMessage 协议；P0 可不支持。
- 不可信后端 JAR 不得加载进 Core 主 JVM；高风险扩展使用独立进程/容器或远程服务。
- Page Schema、Template 数据、Widget Config 均为不可信输入，必须校验，不能执行其中的代码。

## 9. 构建、激活与回滚

插件代码变更采用候选构建流程：

1. 锁定目标插件版本与包摘要。
2. 校验 Manifest、依赖、权限、SDK/API 兼容性。
3. 构建 Admin/Public 产物。
4. 生成静态 Registry Manifest 和 Build ID。
5. 在隔离环境运行静态检查、SSR smoke test、Hydration test。
6. 生成候选 Runtime Snapshot。
7. 健康检查通过后原子切换 Build/Snapshot 活动指针。
8. 失败则保持旧 Build/Snapshot 不变。
9. 保留旧产物直到回滚窗口结束。

禁止先覆盖生产文件，再尝试修复构建失败。

## 10. 缓存与隔离

- 缓存键必须包含 Build ID、Snapshot ID、Page Revision ID、Layout/Theme 版本和必要的站点维度。
- 不能只用 URL 缓存跨站点、跨主题或跨插件版本的 SSR 输出。
- 请求级上下文使用 Nuxt 请求上下文/显式参数传递；不得使用进程级可变单例保存当前用户或站点。
- 插件级缓存必须命名空间隔离，并定义 TTL、失效事件和最大容量。

## 11. 错误与降级

- Widget 缺失或不兼容：使用 Missing Widget 规则；已发布页面是否允许占位由 Page 发布策略决定。
- Layout 缺失：回退 Core Default Layout，并保留原活动配置供恢复。
- Theme 缺失：回退 Core Default Theme。
- Snapshot 不完整或摘要不匹配：拒绝激活，继续使用旧 Snapshot。
- Hydration Snapshot 不匹配：不得强行 Hydrate，记录错误并触发受控客户端恢复。

## 12. P0 / P1 与待验证项

P0：独立 Public/Admin App；Nuxt 4 SSR；Build-time Registration；不可变 Runtime Snapshot；SSR/Hydration 同 Snapshot；唯一 CorePageOutlet；默认 Layout/Theme 回退；构建失败不影响当前生产版本。

P1：iframe 第三方插件 SDK；灰度构建；更细粒度 SSR 缓存；经验证的动态远程模块加载。

编码前必须用真实 Nuxt 4 工程验证：
- 服务端与客户端 Registry 生成一致性；
- `client-only` Widget 的 Hydration 行为；
- Layout 组件入口和 CSS 资源在 SSR/客户端的加载顺序；
- Runtime Snapshot 的请求级隔离；
- Build/Snapshot 原子切换和回滚。

## 13. 编码防跑偏红线

1. 不得在 SSR 请求中动态下载和执行未知插件代码。
2. 不得让 SSR 与 Hydration 各自读取不同的活动插件版本。
3. 不得将请求级状态写入进程级共享变量。
4. 不得让 Layout 替换或重复渲染 `CorePageOutlet`。
5. 不得让 Theme CSS 影响 Admin App 或其他站点。
6. 不得让 Page Runtime 读取草稿。
7. 不得将任意 JS、Vue 组件实例或函数写入 Schema/Config。
8. 不得在候选构建未通过验证前切换生产 Build/Snapshot。

---

**最终约束：Public App 的执行代码由受控 Build 决定，页面与站点配置由不可变 Runtime Snapshot 决定；SSR 和 Hydration 必须消费同一份运行时事实。**
