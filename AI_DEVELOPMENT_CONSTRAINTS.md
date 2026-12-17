# AI_DEVELOPMENT_CONSTRAINTS.md

**项目级强制约束｜版本 1.0｜适用整个 CMS Monorepo**

## 1. 权威顺序

1. 项目负责人明确批准的决策记录。
2. `docs/protocols/` 中当前有效的架构与 SDK 协议，以及对应 JSON Schema。
3. 本文件与 `AGENTS.md`。
4. 当前任务说明。
5. AI 自行判断。

若来源冲突、协议未定义或任务要求违反约束，停止冲突部分并报告，不得自行“合理化”修改。

## 2. 锁定技术栈

| 子项目 | 必须使用 | 不得擅自替换 |
|---|---|---|
| Public App | Nuxt 4、Vue 3、TypeScript、SSR、Pinia | React/Next.js、纯 Vue SPA、Vue 2 |
| Admin App | Vue 3、Vite、TypeScript、Element Plus、Vue Router、Pinia | React/Angular、Nuxt、Ant Design Vue、Naive UI、Arco Design |
| Backend | Java、Spring Boot、MyBatis | NestJS、Quarkus、Micronaut、JPA/Hibernate |
| Database | MySQL | PostgreSQL、MongoDB、SQLite 等替代方案 |
| Cache | Redis | 未经批准的替代缓存系统 |

具体版本以各子项目 `package.json`、锁文件、Maven `pom.xml` 和负责人批准的版本决策为准。不要擅自升级主框架或删除锁文件。额外依赖按 `config/dependency-policy.json` 执行。

## 3. 子系统边界

- **Core Plugin Runtime**：负责插件发现、安装、生命周期、依赖/权限校验、Registry 协调；插件不得绕过 Core。
- **Layout**：负责网站 Shell 结构。必须声明受保护的 `main` 逻辑区域，Layout Vue 树必须且只能渲染一次 `<CorePageOutlet />`；不得替代 Page Renderer。
- **Theme**：只负责视觉 Tokens 和主题样式；CSS 必须限定在 `[data-site-theme]` 范围，不得使用 `:root` 污染全局。
- **Widget**：通过 Widget SDK、WidgetContext 和 Registry 工作；不得直接访问数据库、其他插件私有状态或擅自控制全站 Router。
- **Page Schema / Page Runtime**：Schema 只保存结构、Widget 引用、配置和布局，不保存 Vue 实例、业务数据或任意可执行 JS。
- **Template**：是数据资产，不是可执行插件；复用 Page Schema；安装与应用分离；应用时重建 Page ID 和全部 Node ID；升级不得自动覆盖已生成页面。
- **Page Builder**：通过受控 Store 和 Page API 管理草稿，不直接写数据库；发布版本与草稿分离。

不得把 Layout、Theme、Template、Widget 合并为一个系统，也不得为了局部功能破坏上述边界。

## 4. Public SSR 约束

- SSR 与 Hydration 必须使用同一不可变 Runtime Snapshot。
- Snapshot 至少包含 Build ID、Page Revision、Layout/Theme 版本及插件清单。
- 不得在 SSR 请求期间执行未知远程插件代码。
- 必须区分 `ssr`、`client-only`、`ssr-required` 能力。
- 使用 `window`、`document` 等浏览器 API 时必须确保仅在客户端执行。
- 不得通过关闭 SSR 或隐藏 Hydration 错误来掩盖运行时不一致。

## 5. 插件安全与权限

- Manifest 中的权限声明不是授权结果；授权由平台完成。
- 插件身份、版本、依赖、权限、信任等级和执行环境必须经过 Core 校验。
- 不可信第三方前端代码不得仅靠 Vue 组件封装就宣称安全隔离；应采用 iframe/独立 Origin 等隔离策略。
- 不可信后端 JAR 不得直接加载进 Core 主 JVM；应采用独立进程/容器等隔离方案。
- 禁止未经批准使用 `eval`、`new Function` 执行插件代码。

## 6. 开发行为

每项任务开始前：
1. 阅读本文件和 `AGENTS.md`。
2. 阅读任务相关协议、Schema、示例及现有实现。
3. 确认工作区、目录、依赖管理器、锁文件和现有测试命令。
4. 列出预计修改范围；涉及协议、依赖、数据库、权限或模块边界时先提出方案。

开发中：
- 只修改任务所需文件；禁止无关重构。
- 优先复用现有 API、组件、类型和工具，不重复造轮子。
- 前后端字段与接口必须同步；不得用模拟数据冒充真实实现。
- 不得以 `any`、`@ts-ignore`、跳过测试或关闭规则掩盖问题。
- 不得擅自新增依赖、修改数据库核心结构、变更协议或技术栈。

任务结束时，真实执行适用的类型检查、Lint、构建、测试和 Schema 校验。未执行的检查必须明确标记为“未执行”，不得声称通过。

## 7. 冲突处理

发现协议缺失、代码与协议冲突、技术栈不兼容、需要新增核心依赖、修改数据库/权限/插件执行机制时：

1. 暂停冲突部分，不继续扩大修改。
2. 描述现有规定、冲突点、影响模块和风险。
3. 提供建议方案及迁移/回滚影响。
4. 等待负责人明确批准后再实施。

## 8. 交付报告

每次交付说明：完成内容、修改/新增/删除文件、依赖变化、API/数据库/协议变化、执行过的命令及真实结果、未执行检查、遗留问题和协议偏离。不得伪造测试结果。
