# CMS AI Guardrails v1.0 — GitHub Monorepo 接入包

本包提供 AI 项目规则入口、常见 AI 工具适配、Git Hook、GitHub Actions、协议校验脚本、技术栈依赖策略和接入说明。它是约束与检查的起点，不代替真实集成测试、安全测试或人工架构评审。

## 1. Monorepo 结构

当前已落地（批次 A）：

```text
repo/
├── AGENTS.md
├── CLAUDE.md
├── AI_DEVELOPMENT_CONSTRAINTS.md
├── README.md
├── pom.xml               # Maven 聚合 POM（仅 modules）
├── mvnw / mvnw.cmd / .mvn/
├── config/dependency-policy.json
├── docs/
│   ├── adr/              # 架构决策记录
│   ├── migrations/       # 工程迁移记录
│   └── protocols/
│       ├── *.md
│       ├── schemas/*.schema.json
│       └── examples/*.json
├── scripts/
├── .githooks/
└── .github/workflows/ci.yml
```

已迁移的后端工程位于 `backend/server/`（Spring Boot + Maven，保持 Java 17 与现有 Spring Boot 版本）。

后续批次（批次 C）计划创建：`apps/public-web`（Nuxt 4）、`apps/admin-web`（Vue 3 + Vite + Element Plus）、`packages/{shared,plugin-sdk,widget-sdk,protocol}`，前端统一采用 npm Workspaces（根 `package.json` + 根 `package-lock.json`）。

如果真实目录不同，先修改 `config/dependency-policy.json`、`.github/workflows/ci.yml` 和 `scripts/run-local-checks.sh` 中的路径，不要为了适配脚本盲目重排现有项目。

## 2. 接入步骤

### A. 合并文件

将本包内容合并到 CMS 仓库根目录。协议文件已放在 `docs/protocols/`。若仓库已有同名文件，先比较差异，不要直接覆盖已有定制内容。

### B. 路径与依赖管理器

后端 Spring Boot 工程位于 `backend/server/`，根目录 `pom.xml` 为 Maven 聚合 POM，根目录 `mvnw` 是唯一 Maven Wrapper；本地与 CI 均从根目录执行 `./mvnw -B verify`。前端工程在批次 C 创建后统一使用根目录 npm Workspaces 与唯一 `package-lock.json`；不要混用多个包管理器的锁文件。

### C. 启用 Git Hook

在仓库根目录执行：

```bash
bash scripts/install-git-hooks.sh
```

提交前执行协议和基础技术栈检查（`scripts/run-local-checks.sh --guard-only`，调用 `check-stack.mjs --profile foundation`）；推送前执行可用的本地构建与测试检查（`scripts/run-local-checks.sh --skip-guard`）。Hook 不会自动联网安装 Python 依赖，缺失时请先手动执行 `python -m pip install -r scripts/requirements.txt`。Git Hook 可被开发者本地绕过，因此不能代替 GitHub Actions。

### D. 本地运行检查

```bash
python -m pip install -r scripts/requirements.txt   # 首次或依赖缺失时手动执行一次
python scripts/validate_protocols.py
node scripts/check-stack.mjs --profile foundation   # 批次 A/B 基础守卫
node scripts/check-stack.mjs --profile full         # 批次 C 完整锁定技术栈守卫（当前预期未满足）
bash scripts/run-local-checks.sh
```

`check-stack.mjs` 必须显式指定 `--profile foundation|full`：
- `foundation`：检查根 Maven 聚合 POM、`backend/server/pom.xml`、Java 17 配置、当前 Spring Boot 版本、根 Maven Wrapper 与现有后端基础结构；不要求尚未加入的 Web/MyBatis/MySQL/Redis 依赖，也不会将前端工程视为已通过。
- `full`：严格要求 Public/Admin 工程与锁定依赖（Nuxt 4、Vue 3、Vite、Element Plus、Web/MyBatis、MySQL、Redis）；任何缺失都是错误，不静默跳过。批次 C 完成前该 Profile 预期失败。

`run-local-checks.sh` 支持 `--guard-only`（仅协议/基础策略）与 `--skip-guard`（跳过协议/策略）；脚本会自动探测 `python3`、`python`、`py -3`。

### E. 启用 GitHub Actions

GitHub Actions 监听 `master` 分支；当前阶段守卫 job 使用 `--profile foundation`。批次 A 阶段 `apps/public-web`、`apps/admin-web` 尚未创建，Frontend 检查会显示 skipped，待批次 C 脚手架落地后移除跳过逻辑并改为必须执行；同时将 CI 守卫切换到 `--profile full`。`foundation` 通过只代表基础工程守卫通过，不代表完整锁定技术栈已验证。

### F. 配置分支保护

GitHub 仓库 → Settings → Rules → Rulesets（或 Branches → Branch protection rules）：

- 对 `master` 要求通过 Pull Request 合并。
- 要求 `Protocol and stack policy`、两个 Frontend 检查和 Backend 检查通过。
- 禁止强制推送和删除主分支。
- 建议要求至少一名人工 Review；协议、权限、插件执行环境和数据库核心变更必须人工审核。

## 3. 依赖白名单策略

`config/dependency-policy.json` 初始采用 `protected-stack` 模式：

- 检查必须存在的核心框架依赖。
- 阻止已知错误框架或 ORM 被声明为直接依赖。
- 暂不强制所有第三方依赖都进入 allowlist，因为项目完整 package.json 尚未建立，过早启用会误伤合法依赖。

项目依赖基线稳定后：
1. 审核 Public、Admin、Backend 所有直接依赖。
2. 将批准的包名填入 `approvedDependencies` 对应数组。
3. 将 `enforceApprovedList` 改为 `true`。
4. 后续新增依赖必须先更新白名单并在 PR 说明用途。

当前检查不覆盖 npm/Maven 传递依赖、恶意包风险或许可证合规；后续可增加 Dependabot、OSV/SCA 扫描。

## 4. AI 工具规则入口

- 通用入口：`AGENTS.md`。
- Claude Code：`CLAUDE.md`。
- Cursor：`.cursor/rules/cms-project.mdc`。
- GitHub Copilot：`.github/copilot-instructions.md`。
- 其他工具：按 `docs/AI_TOOL_SETUP.md` 将 AGENTS 要求配置到工具项目级规则中。

规则文件只能减少跑偏概率；最终强制性由 CI、分支保护、测试和人工 Review 提供。

## 5. 验证边界

本包能检查：JSON Schema 自身有效性、示例 JSON 与 Schema 匹配、清单驱动的正反例夹具（预期错误路径/关键字）、Markdown JSON 代码块可解析、核心依赖存在及部分禁用依赖、构建/测试命令（在项目脚手架存在时）。

`SHA256SUMS.txt` 的校验范围仅覆盖**协议与守卫资产**（守卫配置、`docs/adr/`、`docs/migrations/`、`docs/protocols/` 含 `tests/manifest.json` 与全部测试夹具、`scripts/` 含校验器自测）；**不覆盖** `backend/server/**` 的 Java/Maven 工程、根 `mvnw`、构建产物、IDE/Git 元数据或运行数据；范围说明同时写在该文件头部注释中。`SHA256SUMS.txt` 自身无法包含自哈希，故不在清单条目内；该清单不代表覆盖整个仓库所有文件。

本包不能仅靠静态脚本证明：插件沙箱安全、权限无绕过、SSR/Hydration 正确、Layout 只渲染一次 CorePageOutlet、运行时 Registry 完整、Semantic Validator 运行时安全、Renderer CSS 执行边界或业务行为正确。上述内容必须通过代码级测试、集成测试和人工安全评审验证。
