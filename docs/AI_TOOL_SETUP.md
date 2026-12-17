# AI 编码工具接入说明

本仓库以根目录 `AGENTS.md` 作为工具无关的规则入口，并提供常见工具适配文件。不同工具对规则文件的自动发现能力不同，不能假设所有工具都会自动读取 `AGENTS.md`。

| 工具 | 建议接入方式 |
|---|---|
| Codex / 支持 AGENTS.md 的工具 | 自动读取根目录 `AGENTS.md`；任务开始时仍要求阅读协议 |
| Claude Code | 根目录 `CLAUDE.md` 已提供入口，并指向 `AGENTS.md` |
| Cursor | `.cursor/rules/cms-project.mdc`，`alwaysApply: true` |
| GitHub Copilot | `.github/copilot-instructions.md` |
| 其他工具 | 在其项目级 Rules / Instructions / System Prompt 中粘贴 `AGENTS.md` 的要求，并明确要求先读取 `AI_DEVELOPMENT_CONSTRAINTS.md` |

## 多工具混用

所有工具必须以 `AI_DEVELOPMENT_CONSTRAINTS.md` 和 `docs/protocols/` 为共同事实来源。工具专属规则文件只做入口适配，不得各自维护不同的技术栈版本或架构决策。

## 每次任务推荐开场指令

> 先读取仓库根目录 AGENTS.md 和 AI_DEVELOPMENT_CONSTRAINTS.md，再阅读本任务涉及的协议、Schema、示例和现有实现。先汇报任务范围及潜在冲突，再实施。不得擅自改变技术栈、依赖、协议或模块边界。完成后运行适用检查并如实报告结果。
