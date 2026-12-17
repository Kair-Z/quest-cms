# CMS AI Guardrails v1.0 — GitHub Monorepo 接入包

本包提供 AI 项目规则入口、常见 AI 工具适配、Git Hook、GitHub Actions、协议校验脚本、技术栈依赖策略和接入说明。它是约束与检查的起点，不代替真实集成测试、安全测试或人工架构评审。

## 1. 目标 Monorepo 结构

默认配置假设：

```text
repo/
├── AGENTS.md
├── CLAUDE.md
├── AI_DEVELOPMENT_CONSTRAINTS.md
├── config/dependency-policy.json
├── docs/protocols/
│   ├── *.md
│   ├── schemas/*.schema.json
│   └── examples/*.json
├── apps/
│   ├── public-web/   # Nuxt 4
│   └── admin-web/    # Vue 3 + Vite + Element Plus
├── backend/          # Spring Boot + Maven
├── scripts/
├── .githooks/
└── .github/workflows/ci.yml
```

如果真实目录不同，先修改 `config/dependency-policy.json`、`.github/workflows/ci.yml` 和 `scripts/run-local-checks.sh` 中的路径，不要为了适配脚本盲目重排现有项目。

## 2. 接入步骤

### A. 合并文件

将本包内容合并到 CMS 仓库根目录。协议文件已放在 `docs/protocols/`。若仓库已有同名文件，先比较差异，不要直接覆盖已有定制内容。

### B. 调整路径与依赖管理器

当前脚本默认两个前端应用分别位于 `apps/public-web`、`apps/admin-web`，且各自有 `package-lock.json`，后端位于 `backend/` 并使用 Maven。若你采用 pnpm/yarn workspace、根目录统一 lockfile 或其他路径，必须同步修改 workflow 和本地脚本。不要混用多个包管理器的锁文件。

### C. 启用 Git Hook

在仓库根目录执行：

```bash
bash scripts/install-git-hooks.sh
```

提交前执行协议和技术栈检查；推送前执行可用的完整本地检查。Git Hook 可被开发者本地绕过，因此不能代替 GitHub Actions。

### D. 本地运行检查

```bash
python -m pip install -r scripts/requirements.txt
python scripts/validate_protocols.py
node scripts/check-stack.mjs
bash scripts/run-local-checks.sh
```

### E. 启用 GitHub Actions

将 `.github/workflows/ci.yml` 一并提交到 GitHub。创建 Pull Request 后检查 Actions 是否运行。首次接入时，尚未创建的 app/backend 会显示 skipped，而不是被误报为通过；项目骨架落地后，应移除相应跳过逻辑，确保必须执行。

### F. 配置分支保护

GitHub 仓库 → Settings → Rules → Rulesets（或 Branches → Branch protection rules）：

- 对 `main` 要求通过 Pull Request 合并。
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

本包能检查：JSON Schema 自身有效性、示例 JSON 与 Schema 匹配、Markdown JSON 代码块可解析、核心依赖存在及部分禁用依赖、构建/测试命令（在项目脚手架存在时）。

本包不能仅靠静态脚本证明：插件沙箱安全、权限无绕过、SSR/Hydration 正确、Layout 只渲染一次 CorePageOutlet、运行时 Registry 完整、业务行为正确。上述内容必须通过代码级测试、集成测试和人工安全评审验证。
