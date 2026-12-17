# ADR-0001: Monorepo 目录布局与 Maven 聚合 POM（方案 A）

| 字段 | 内容 |
|---|---|
| 编号 | ADR-0001 |
| 状态 | Accepted |
| 日期 | 2026-12-17 |
| 决策者 | 项目负责人 |
| 实施批次 | 批次 A |

## 背景

Quest-CMS 目标为 Monorepo：`apps/public-web`（Nuxt 4）、`apps/admin-web`（Vue 3 + Vite + Element Plus）、`backend/server`（Spring Boot）、`packages/{shared,plugin-sdk,widget-sdk,protocol}`、`docs`、`scripts`、`config`。

初始仓库只有位于根目录的单个 Spring Boot 骨架（`pom.xml`、`src/`、`HELP.md`），而 `README.md`、`scripts/check-stack.mjs`、`scripts/run-local-checks.sh`、`config/dependency-policy.json` 与 CI 假设后端位于 `backend/`，导致多项检查空跑跳过。

## 考虑过的方案

- **方案 A（采用）**：将现有 Spring Boot 工程迁移至 `backend/server`，根目录改为 Maven 聚合 POM（`packaging=pom`，仅声明 modules），根目录保留唯一 Maven Wrapper。
- **方案 B（否决）**：保留根目录 Spring Boot 工程，其余工程放入 `apps/`。根目录同时承担应用与 Monorepo 根职责，后端路径与脚本/CI 假设不一致，未来多 Java 模块扩展成本更高。

## 决策

1. 采用方案 A：原 `pom.xml`、`src/`、`HELP.md` 通过 `git mv` 迁移到 `backend/server/`，保留 Git 历史。
2. 根目录 `pom.xml` 为极简聚合器（`com.cms:quest-cms-parent:0.0.1-SNAPSHOT`，`packaging=pom`），只声明 `<module>backend/server</module>`，不继承 `spring-boot-starter-parent`。
3. `backend/server/pom.xml` 保留 `spring-boot-starter-parent:4.2.0`、Java 17 与现有依赖；artifactId 调整为 `quest-cms-server`，不改变业务代码逻辑，不新增依赖。
4. 根目录 `mvnw` / `mvnw.cmd` / `.mvn/` 为唯一 Maven Wrapper，不向子模块复制；本地与 CI 统一从根执行。
5. Git 仓库继续保留 `master` 分支，不重命名远端分支。
6. 本次迁移不创建 `apps/`、`packages/` 工程，不引入 npm 依赖；前端 workspace 实施归批次 C。

## 后果

- 正面：目录边界清晰；Maven 反应堆可统一构建；脚本、策略与 CI 可真实检查后端；为后续 Java 模块与前端 workspace 留出标准位置。
- 负面/代价：根 POM 与 IDE 工程模型变化，需要重新导入；首次 Wrapper 运行可能下载 Maven 与依赖；批次 A 时 `backend/server/pom.xml` 尚未包含 `spring-boot-starter-web`、`mybatis-spring-boot-starter`、MySQL/Redis 依赖，完整技术栈检查尚未满足——因此后续将 `check-stack.mjs` 拆分为 `foundation`（当前基础阶段）与 `full`（批次 C 后完整锁定栈）两个 Profile；`foundation` 通过不代表完整技术栈已验证。
- 协议影响：无。未修改任何 SDK 协议、JSON Schema、权限/生命周期/Registry 语义。

## 参考

- `docs/migrations/batch-a-monorepo-migration.md`
- `config/dependency-policy.json`
