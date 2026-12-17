# AGENTS.md — CMS Monorepo 统一 AI 入口

开始任何任务前必须先阅读：
1. `AI_DEVELOPMENT_CONSTRAINTS.md`
2. `docs/protocols/README.md`
3. 与当前任务相关的 `docs/protocols/*SDK*.md`、`Page_Schema_v1.1.md`、`Cross_Plugin_Contracts_v1.0.md` 或 `Frontend_Runtime_Architecture_v1.0.md`
4. 对应 `docs/protocols/schemas/` 与 `docs/protocols/examples/`
5. 相关模块现有代码、类型、测试和锁文件

## 锁定技术栈
- Public：Nuxt 4 + Vue 3 + TypeScript + SSR + Pinia。
- Admin：Vue 3 + Vite + TypeScript + Element Plus + Vue Router + Pinia。
- Backend：Java + Spring Boot + MyBatis。
- DB：MySQL；Cache：Redis。

## 强制行为
- 不得擅自替换技术栈、安装未批准依赖、修改冻结协议或合并子系统职责。
- 不得绕过 Core Plugin Runtime、Registry、权限授权、Page Runtime 或 SDK。
- 不得将未知远程代码放入 SSR 请求执行；不得把不可信插件放进主 JVM。
- 先检查现有实现再修改；限制改动范围；不做无关重构。
- 发现冲突或协议未定义时，暂停冲突部分并向负责人报告，不得自行决定。
- 完成后执行适用检查，并如实报告实际执行结果。

本文件是 AI 工具的统一入口；若工具不会自动读取 `AGENTS.md`，应将本文件内容/路径配置到该工具的项目级规则入口。工具适配说明见 `docs/AI_TOOL_SETUP.md`。
