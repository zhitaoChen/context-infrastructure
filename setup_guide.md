# Setup Guide

本仓库提供跨工具、跨项目的个人 brain 启动协议、按需路由与知识沉淀维护。

## 核心入口

- `AGENTS.md`：常驻规则与 lazy-loading 边界（每次会话起点）。
- `rules/USER.md`：用户非敏感工作流偏好。
- `rules/skills/INDEX.md`：按四类任务域分组的按需工作流索引。
- `rules/axioms/INDEX.md`：13 条核心决策公理索引。
- `contexts/memory/INBOX.md`：事务采集与隐私边界规范。
- 原生 Skill 入口：`integrations/copilot/skills/personal-brain/SKILL.md`（Copilot）、`integrations/pi/skills/ste-zh/SKILL.md`（Pi 汇报规范）。

## 1. 安装全局会话入口（多工具统一安装）

```powershell
.\integrations\install.ps1 -WhatIf
.\integrations\install.ps1
# 可选：另注册 Copilot 原生 skill
.\integrations\copilot\install.ps1
```

安装器在各工具原生用户指令中维护带标记的 bootstrap（先读中央 `AGENTS.md` 与 5 个常驻入口，不复制整套知识库）；改动前自动备份 `.personal-brain.<id>.bak`，重复运行幂等：

| 工具 | 用户入口 |
|---|---|
| Pi | `~/.pi/agent/AGENTS.md`（存在 override 时更新生效文件；支持 `PI_CODING_AGENT_DIR`） |
| Copilot CLI / VS Code Copilot | `~/.copilot/copilot-instructions.md`（支持 `COPILOT_HOME`） |
| VS Code Local | `Code` / `Code Insiders` 用户目录及 profiles 下 `prompts/personal-brain.instructions.md` |
| Claude Code | `~/.claude/CLAUDE.md` |
| Codex | `~/.codex/AGENTS.md`（存在 override 时更新生效文件） |

安装后 Pi 当前会话可执行 `/reload`；其他工具重启或新建会话生效。跨仓库访问仍需按工具沙箱要求授予目录访问权限。

## 2. 启用本机历史授权与 Pi 每日维护

Git 只同步公开规则与脚本，不同步原始历史、认证、`.local` 数据库或本机定时任务注册状态。在新设备上按以下顺序启用：

1. 检查状态：`python tools/brain/memory.py status`（查看 `pi_loop_schedule.node.expected_cron` 自动分配的错峰槽位，确认 `.pi-loop.config.json` 的 `recurringMaxAgeMs` 为 `0`；如需指定为主/副节点，可在 `contexts/memory/.local/node.json` 写入 `{"priority": 10}` 或 `{"priority": 20}`，新机器不写也会自动以普通节点接入）。
2. 按需授权本机历史采集（仅选当前机器实际使用的来源，不自动扩大范围）：
   - 对话局部脱敏模式：`python tools/brain/conversation_daily.py configure --confirmed`
   - 或旧引用队列模式：`python tools/brain/history.py configure ... --confirmed` / `python tools/brain/agent_history.py configure --source pi --backfill-days 30 --confirmed`
3. 在仓库根目录打开 Pi 会话，读取 `periodic_jobs/ai_heartbeat/pi_loop_schedule.json`，按 `memory.py status` 给出的本机 `expected_cron` 调用 `cron_create` 注册持久任务（周日自动按在线最高优先级选主综合、离线自动接管并广播全体 peers）。
4. 不要同时启用 Windows 后台计划任务 `PersonalBrain-Pi-Daily` / `PersonalBrain-Pi-Weekly`，避免重复处理。

详细运行边界见 [`docs/CRONTAB.md`](docs/CRONTAB.md) 与 [`periodic_jobs/ai_heartbeat/prompts/pi_maintenance.md`](periodic_jobs/ai_heartbeat/prompts/pi_maintenance.md)。

## 3. 本地验证

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File integrations\test_install.ps1
python -m unittest discover -s tools\brain\tests -v
```
