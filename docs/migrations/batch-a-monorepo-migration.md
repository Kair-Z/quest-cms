# 批次 A 工程迁移记录：Monorepo 基础结构与工具链基线

- 日期：2026-12-17
- 批次：A（Monorepo 工程迁移、CI 与 Git Hook 修复）
- 基线提交：`6196e40e9fa839446e947409a242ef5d679a9e8f`（`master`，本地领先 `origin/master` 2 个提交）
- 状态：工作区已修改，**未提交、未推送**

## 1. 迁移前后目录对比

迁移前（根目录直接是 Spring Boot 工程）：

```text
quest-cms/
├── pom.xml
├── src/
│   ├── main/java/com/cms/questcms/QuestCmsApplication.java
│   ├── main/resources/application.yaml
│   └── test/java/com/cms/questcms/QuestCmsApplicationTests.java
├── HELP.md
├── mvnw / mvnw.cmd / .mvn/
├── config/dependency-policy.json
├── scripts/
├── .githooks/
└── .github/workflows/ci.yml
```

迁移后（批次 A 完成范围）：

```text
quest-cms/
├── pom.xml                     # Maven 聚合 POM（com.cms:quest-cms-parent，packaging=pom）
├── mvnw / mvnw.cmd / .mvn/     # 根目录唯一 Maven Wrapper
├── backend/
│   └── server/
│       ├── pom.xml             # com.cms:quest-cms-server（parent: spring-boot-starter-parent 4.2.0）
│       ├── HELP.md
│       └── src/
│           ├── main/java/com/cms/questcms/QuestCmsApplication.java
│           ├── main/resources/application.yaml
│           └── test/java/com/cms/questcms/QuestCmsApplicationTests.java
├── config/dependency-policy.json
├── docs/
│   ├── adr/ADR-0001..ADR-0003
│   ├── migrations/batch-a-monorepo-migration.md
│   └── protocols/              # 本批次未修改
├── scripts/
├── .githooks/
└── .github/workflows/ci.yml
```

## 2. 使用 `git mv` 的迁移记录

| 源路径 | 目标路径 |
|---|---|
| `pom.xml` | `backend/server/pom.xml` |
| `src/main/java/com/cms/questcms/QuestCmsApplication.java` | `backend/server/src/main/java/com/cms/questcms/QuestCmsApplication.java` |
| `src/main/resources/application.yaml` | `backend/server/src/main/resources/application.yaml` |
| `src/test/java/com/cms/questcms/QuestCmsApplicationTests.java` | `backend/server/src/test/java/com/cms/questcms/QuestCmsApplicationTests.java` |
| `HELP.md` | `backend/server/HELP.md` |

说明：`backend/server/pom.xml` 在迁移后仅修改 `artifactId`（`Quest-CMS` → `quest-cms-server`）与 `name`（`Quest-CMS` → `Quest-CMS Server`），未修改父 POM、Java 版本、插件与依赖。根目录 `mvnw` / `mvnw.cmd` / `.mvn/` 保持原位。

## 3. 本批次新增/修改/删除

- 新增：根 `pom.xml`（聚合 POM）
- 新增：`docs/adr/ADR-0001-monorepo-layout-and-maven-aggregator.md`
- 新增：`docs/adr/ADR-0002-ci-branch-and-toolchain-baseline.md`
- 新增：`docs/adr/ADR-0003-npm-workspaces.md`
- 新增：`docs/migrations/batch-a-monorepo-migration.md`（本文件）
- 修改：`backend/server/pom.xml`（仅坐标/名称）
- 修改：`config/dependency-policy.json`（`backend.pom` → `backend/server/pom.xml`）
- 修改：`scripts/run-local-checks.sh`（根路径、根 Wrapper、Python 探测、移除 Hook 每次 pip install、支持 `--guard-only`/`--skip-guard`、预留 npm workspace 检查）
- 修改：`.githooks/pre-commit`、`.githooks/pre-push`
- 修改：`.github/workflows/ci.yml`（触发分支 `master`；后端 Java 17；根目录 `bash ./mvnw -B verify`）
- 修改：`.gitattributes`（补充 `*.sh`、`.githooks/*` LF 规则）
- 修改：`README.md`（当前目录结构、后端路径、命令与批次说明）
- 修改：`SHA256SUMS.txt`（更新已变化守卫文件哈希）
- Git 索引模式修复：`mvnw`、`.githooks/pre-commit`、`.githooks/pre-push`、`scripts/*.sh`、`scripts/*.py`、`scripts/*.mjs` 设为 `100755`
- 删除：无（`src/` 与旧根 `pom.xml` 路径因迁移不再存在于原位置）

未修改：任何 SDK 协议文档、JSON Schema、示例文件；未创建 `apps/`、`packages/`；未修改业务代码逻辑；未新增 Maven/npm 依赖；未修改数据库；未提交/推送。

## 4. 实际执行结果（本批次）

环境：Windows 11 / Git Bash / Java 17.0.9 / Maven Wrapper 3.10.2 / Python 3.13.14 / Node 22.23.4。

| 检查项 | 命令 | 结果 |
|---|---|---|
| 协议校验 | `python scripts/validate_protocols.py` | 通过：6 schemas、6 examples、13 JSON fences |
| Maven Wrapper | `./mvnw -version` | Maven 3.10.2，Java 17.0.9 |
| 根聚合构建 | `./mvnw -B verify` | BUILD SUCCESS；`quest-cms-server` 测试 1/1 通过；根 `quest-cms-parent` 反应堆 SUCCESS；产物 `backend/server/target/quest-cms-server-0.0.1-SNAPSHOT.jar` |
| 技术栈策略 | `node scripts/check-stack.mjs` | 退出码 1：`[backend] checked` 后报告缺少 `spring-boot-starter-web` 与 `mybatis-spring-boot-starter`；`public`/`admin` 因 `apps/*` 尚未创建而 skipped。属批次 A 不新增 Maven 依赖约束下的预期失败，待批次 C 补齐后处理。 |
| pre-commit Hook | `bash .githooks/pre-commit` | 协议校验通过；随后 Stack policy 因上述缺少 artifact 失败（退出码 1） |
| pre-push Hook | `bash .githooks/pre-push` | 退出码 0：frontend 两项明确 SKIPPED（待批次 C）；根 Maven 聚合构建 SUCCESS |
| GitHub Actions | 未执行远端运行 | 未 push，仅在文件层面确认监听 `master`；分支保护需负责人在 GitHub 设置中配置 |

## 5. 回滚方式

当前未提交，可直接审查 Diff 后决定提交或丢弃：

- 放弃全部变更：`git checkout -- .`、`git clean -fd`（仅删除本次未跟踪的 `pom.xml`、`docs/adr/`、`docs/migrations/`、`backend/` 中新增路径；请先确认无其他未提交内容），或从基线 `6196e40` 重新检出。
- 已提交后回滚：`git revert <batch-a-commit>`。
- 说明：`git mv` 已在索引中形成重命名暂存；未生成任何数据库/数据变更。

## 6. 补充修订：分阶段技术栈 Profile

原报告中的 `check-stack.mjs` 因要求尚未加入的 Web/MyBatis artifact 而失败，导致 `pre-commit` 无法提交。按负责人批准，批次 A 内完成以下守卫修订（未新增依赖、未改协议/Schema、未改 Java/Spring Boot 版本）：

- `config/dependency-policy.json` 重构为 `profiles.foundation` 与 `profiles.full`：
  - `foundation`：检查根聚合 POM（`packaging=pom` 且包含 `backend/server`）、`backend/server/pom.xml`、`java.version=17`、`spring-boot-starter-parent=4.2.0`、根 `mvnw` 与 wrapper 属性、后端 `src/main`/`src/test` 基础结构、禁用 JPA/Hibernate artifact；不要求尚未批准的 Web/MyBatis/MySQL/Redis，不要求尚未创建的前端工程。
  - `full`：继承 foundation，严格要求 `apps/public-web`（Nuxt 4、Vue 3、Pinia、TypeScript）、`apps/admin-web`（Vue 3、Vite、Element Plus、Pinia、Vue Router、TypeScript）与后端 Web/MyBatis/MySQL/Redis 依赖；缺失工程或依赖直接报错，不静默跳过。
- `scripts/check-stack.mjs`：必须显式指定 `--profile foundation|full`；full 不再存在 skipped 通过路径；foundation 输出明确声明"仅部分守卫，未验证完整锁定栈"。
- `.githooks/pre-commit` 经由 `scripts/run-local-checks.sh --guard-only` 使用 `--profile foundation`；`.github/workflows/ci.yml` 的 protocol-and-stack job 使用 `--profile foundation`；`scripts/run-local-checks.sh` 同步；README 更新说明。
- 实际验证结果：
  - `python scripts/validate_protocols.py`：通过（6 schemas / 6 examples / 13 JSON fences）
  - `node scripts/check-stack.mjs --profile foundation`：通过（退出码 0；明确声明完整锁定栈未验证）
  - `node scripts/check-stack.mjs --profile full`：退出码 1，明确列出缺少 `apps/public-web/package.json`、`apps/admin-web/package.json` 及后端 `spring-boot-starter-web`、`mybatis-spring-boot-starter`、`mysql-connector-j`、`spring-boot-starter-data-redis`
  - `bash .githooks/pre-commit`：通过（退出码 0）
  - `bash .githooks/pre-push`：通过（退出码 0；frontend 明确标记待批次 C，Maven verify SUCCESS）
  - `./mvnw -B verify`：BUILD SUCCESS（测试 1/1）
  - `git diff --check`：无输出
