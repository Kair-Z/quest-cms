# ADR-0003: 前端包管理采用 npm Workspaces

| 字段 | 内容 |
|---|---|
| 编号 | ADR-0003 |
| 状态 | Accepted（批次 C 已实施） |
| 日期 | 2026-12-17 |
| 决策者 | 项目负责人 |
| 实施批次 | 批次 C |

## 背景

目标 Monorepo 包含 `apps/public-web`、`apps/admin-web` 与 `packages/{shared,plugin-sdk,widget-sdk,protocol}`，需要可复现的依赖安装与 workspace 内共享包引用。现有仓库尚无任何 `package.json` 或锁文件；批次 A 禁止新增 npm 依赖或创建前端工程。

## 决策

1. 前端包管理统一采用 **npm Workspaces**；禁止混用 pnpm、yarn 或其他包管理器锁文件。
2. 批次 C 在仓库根目录创建唯一 `package.json`（`private: true`）与唯一 `package-lock.json`，`workspaces` 配置覆盖 `apps/*`、`packages/*`。
3. 各 workspace 使用 `@quest-cms/*` 命名；内部依赖使用与 workspace 版本匹配的 semver 范围（npm 不支持 `workspace:*` 协议）。
4. 根 `package.json` 提供统一的 `typecheck` / `lint` / `build` 等聚合脚本，CI 在根目录执行 `npm ci` 后按 workspace 运行。
5. 具体依赖包、版本与锁文件在批次 C 执行前单独列出清单并等待负责人批准，不得擅自安装。

## 后果

- 正面：单一锁文件保证可复现；共享包可通过 workspace 链接复用；CI 与本地命令统一。
- 负面/代价：首次 `npm install` 需网络；根锁文件变更影响所有 workspace，PR Review 需关注；`npm run --workspaces` 不保证依赖拓扑顺序，构建顺序需在批次 C 验证。
- 协议影响：无。
- 实施记录（2026-12-17，批次 C）：已创建根 `package.json`（`workspaces: ["apps/*","packages/*"]`）与唯一根 `package-lock.json`；初始化 `apps/public-web`、`apps/admin-web`、`packages/{shared,plugin-sdk,widget-sdk,protocol}`；在根目录执行 `npm ci` 后可复现安装并运行 workspace 脚本。

## 参考

- 批次 C 方案
- `README.md`
