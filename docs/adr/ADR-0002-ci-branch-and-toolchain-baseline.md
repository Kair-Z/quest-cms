# ADR-0002: CI、分支与工具链基线

| 字段 | 内容 |
|---|---|
| 编号 | ADR-0002 |
| 状态 | Accepted |
| 日期 | 2026-12-17 |
| 决策者 | 项目负责人 |
| 实施批次 | 批次 A |

## 背景

- 当前分支为 `master`（追踪 `origin/master`），而 `.github/workflows/ci.yml` 只监听 `main`、`develop`，CI 不会在现有分支运行。
- 本地 Java 为 17，根 `pom.xml` 的 `java.version=17`，CI 后端却使用 Java 21。
- CI 后端 job 只识别 `backend/mvnw` 或 `backend/pom.xml`，与批次 A 后的根聚合工程不一致。
- `.githooks/pre-commit` 与 `scripts/run-local-checks.sh` 硬编码 `python3`，并在每次运行时执行 `pip install`；Git 索引中脚本/`mvnw` 无执行位（100644）。
- `scripts/run-local-checks.sh` 与 `check-stack.mjs` 的前端检查在 `apps/` 未创建时会跳过。

## 决策

1. 保留 `master` 分支，不执行远端分支重命名；CI 的 `push`/`pull_request` 监听 `master`。GitHub 分支保护由负责人在仓库设置中配置（本仓库文件无法修改该外部设置）。
2. 保持 Java 17、现有 Spring Boot 版本，不升级；CI `setup-java` 使用 `java-version: '17'`。
3. 本地与 CI 后端构建统一使用根目录 Maven Wrapper：`bash ./mvnw -B verify`（CI）与 `./mvnw -B verify`（本地；脚本在无执行位时回退 `bash ./mvnw`）。
4. Python 解释器探测顺序（2026-12-17 修订，替代原 `python3 → python → py -3`）为 `python → py -3 → python3`；每个候选必须实际执行 `import jsonschema` 验证（Python 3），跳过 WindowsApps 执行别名，导入失败则继续尝试下一个，并输出最终选中的解释器路径与版本。Hook 与本地脚本不再每次联网执行 `pip install`，而是在 `jsonschema` 缺失时给出明确安装指令。
5. Hook 与 CI 分工：
   - `pre-commit`：执行 `scripts/run-local-checks.sh --guard-only`（协议校验 + 技术栈策略，快速）。
   - `pre-push`：执行 `scripts/run-local-checks.sh --skip-guard`（本地可用的前后端检查，不重复协议守卫）。
   - CI：权威全量守卫与构建检查；Hook 可被绕过，不替代 CI。
6. 修复 `.gitattributes` 与 Git 索引执行位；确保 Linux CI 可直接运行 `/mvnw` 与脚本。

## 后果

- 正面：CI 在现有分支可真实触发；本地/CI Java 与 Maven 入口一致；Hook 跨 Windows Git Bash 与 Linux 可用且不再隐式联网。
- 负面/代价：批次 A 时前端工程不存在，Frontend CI job 仍显示 skipped（批次 C 移除跳过逻辑）；后续补充（2026-12-17）：引入 `check-stack.mjs --profile foundation|full` 分阶段守卫——`foundation` 用于批次 A/B 的 Hook 与 CI 并通过，`full` 用于批次 C 完整锁定栈检查，当前会明确失败并列出未满足项，不静默跳过、不误报完整技术栈已验证。
- 协议影响：无。

## 参考

- `.github/workflows/ci.yml`
- `.githooks/pre-commit`、`.githooks/pre-push`
- `scripts/run-local-checks.sh`
