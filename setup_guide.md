# Setup Guide

本仓库提供跨工具、跨项目的 brain 启动协议、按需路由与后台记忆整理；保留 pi 与 Copilot 安装方案。
完整阶段与验收见 [README](README.md#实际工作闭环每一步做什么)。
只启用通用方法；股票交易、跨境电商专属流程需要真实业务目标和验收标准，尚未内置。

## 本机入口

本次配置与演进的交接快照见
[Brain 建设与长会话交接（2026-10-13）](docs/SESSION_HANDOFF_2026_10_13.md)。
它记录关键任务、定时设置、状态边界与未完成项；实时运行状态仍以 CLI 和计划任务为准。

- `AGENTS.md`：常驻规则和 lazy-loading 边界。
- `rules/USER.md`：用户工作流偏好配置（仅保存非敏感、可公开偏好）。
- `rules/skills/INDEX.md`：参考工作流索引（按四类任务域二级分类），命中后再读具体文件。
- `integrations/copilot/skills/personal-brain/SKILL.md`：Copilot 原生 brain skill；`integrations/pi/skills/ste-zh/SKILL.md`：Pi 汇报规范 skill。
- `contexts/memory/INBOX.md`：事务采集方法，不是可追加的数据文件。

## 新机器安装

```powershell
.\integrations\install.ps1 -WhatIf
.\integrations\install.ps1
# 可选的 Copilot 原生 skill
.\integrations\copilot\install.ps1
copilot instruction list --json
copilot skill list --json
```

统一安装器在原生用户指令中维护带标记的 bootstrap，先读中央 `AGENTS.md`、身份、用户配置、
沟通、目录路由和 skill 索引，再执行项目任务。仅替换托管区块，保留其他内容；改动前生成
同目录 `.personal-brain.<id>.bak`，重复运行不重复追加。发现不完整标记时拒绝安装。

| 工具 | 用户入口 |
|---|---|
| pi | `~/.pi/agent/AGENTS.md`，存在更高优先级文件时更新实际生效文件；支持 `PI_CODING_AGENT_DIR` |
| Copilot CLI / VS Code Copilot harness | `~/.copilot/copilot-instructions.md`；支持 `COPILOT_HOME` |
| VS Code Local harness | 已存在的 Code / Code Insiders 用户目录及 profiles 下 `prompts/personal-brain.instructions.md`，`applyTo: '**'` |
| Claude Code | `~/.claude/CLAUDE.md`，保留既有 XAP 等指令 |
| Codex | `~/.codex/AGENTS.md`；存在 override 时更新 override，支持 `CODEX_HOME` |

用 `-Tools pi,copilot` 限定工具；用 `-UserHome <临时目录>` 隔离验证。其他支持指令文件的工具
可用 `-Tools @() -InstructionFile <其原生入口>` 接入，必须先确认该工具的发现机制。
VS Code 新建 profile、新装 Stable 或仓库移动后重新运行安装器。可选 Copilot 安装器另注册 skill。
Git clone 本身不会安装全局入口或系统任务。

pi 当前会话用 `/reload`；其他工具重启或新建会话。Copilot 的 `/skills reload` 只重载 skill，
不能当作全局指令已经重载的证明。跨仓库访问可能需要 `/add-dir <brain-root>` 或
`copilot --add-dir <brain-root>`；其他沙箱同样需要用户授予目录访问，安装器不放宽权限。
必要文件不可读时应暂停并报告，不能伪称已加载。

这是用户指令层接入，不是操作系统强制门禁。无法控制禁用指令的工具、自定义 SDK resource
loader、没有本地文件权限的聊天软件、远程容器、其他机器或 cloud agent；它们要单独安装和授权。
VS Code 行内补全不采用这些聊天指令。pi 自定义 agent directory 也需分别安装。
配置支持依据：[pi Configuration](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/configuration.md)、
[VS Code](https://code.visualstudio.com/docs/agent-customization/custom-instructions)、
[Copilot CLI](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-custom-instructions)、
[Claude Code](https://code.claude.com/docs/en/memory)、
[Codex](https://developers.openai.com/codex/guides/agents-md)。

## 后台记忆与新设备定时任务

从另一个仓库也可执行：

```powershell
python <brain-root>\tools\brain\memory.py status
```

本仓库的 Pi 会话内每日维护任务已持久化定义为 [`periodic_jobs/ai_heartbeat/pi_loop_schedule.json`](periodic_jobs/ai_heartbeat/pi_loop_schedule.json)（每天北京时间 `23:00`，周日串行执行周综合并向所有本机在线 Pi peers 发送更新状态，排除跨机远程 peer）。在新设备上启用步骤：
1. 在仓库根目录运行 `python tools/brain/memory.py status`，检查 `pi_loop_schedule.all_registered`（确认 `.pi-loop.config.json` 中 `recurringMaxAgeMs` 为 `0`）。
2. 如需开启本机历史提炼，先确认并运行 `python tools/brain/conversation_daily.py configure --confirmed`。
3. 在仓库根目录打开 Pi 会话，读取 `periodic_jobs/ai_heartbeat/pi_loop_schedule.json`，按其中字段调用 `cron_create` 注册本机持久任务（注册状态落在被 Git 忽略的 `.pi-loop.json`，不影响其他设备）。
4. 切勿与 Windows 后台任务 `PersonalBrain-Pi-Daily` / `PersonalBrain-Pi-Weekly` 同时启用。

采集有两个入口：Agent 主动提交已验证方法；或用户确认范围并启用 Observer 后，
由定时器只读扫描本地 Copilot、Claude Code 和 Codex 历史、筛选独立工作流请求，
再自动提炼非敏感方法。
Observer 复用现有 Copilot；疑似敏感、代码/链接等内容保留给本地交互审阅。
没有强制 session-end hook，不 dump 完整对话，不把助手或工具输出交给后台模型。
历史引用与长期记忆分开计数，未提炼的引用不会成为 daily 的模型输入。
实际数据、连接配置、日志、审阅稿在 `.local`，不提交到 Git。

历史来源除 Copilot 外，还可按授权接入 Claude Code、Codex 和 pi 的本地会话。
其他 Agent 的引用默认保留为待审，不等同于已自动提炼的方法；
来源目录、pi 树形节点与配置步骤见 [自动记忆计划](docs/CRONTAB.md)。

当前 Pi Windows 计划任务安装、运行身份和故障处理见 [自动记忆计划](docs/CRONTAB.md)：
每日北京时间 23:00 提炼并分类；周日 23:30 生成完整提案。
后续维护会话按既有授权比较、合并实际知识并验证，不以公开日报替代 skill／公理归位。
Windows 保持登录时，锁屏或关闭聊天都不影响；注销/关机后不运行，恢复后尝试补跑。

Core 不需要 `.env`；Pi 后台复用已配置模型认证，旧 Copilot 方案需要对应授权，均需可用网络。
语义搜索暂不启用，达到文档门槛只提示。

## 长任务与归档

长任务检查点保存在目标项目获准的本地目录，规范见
[长任务恢复](rules/skills/engineering/long_task_recovery.md)。这是可恢复性，不是保证永不丢上下文。

Apple/iOS、媒体、营销、邮件、发布及旧 OpenCode 代码已归档，不参与索引匹配。
外部 writing-skill 等迁移链接不等于安装完成；需要时确认依赖再安装。
恢复 archive 前修正移动后的相对路径、imports、平台与凭据配置。

## 本地验证

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File integrations\test_install.ps1
python -m unittest discover -s tools\brain\tests -v
```

## 多 Agent 用户级入口

`python tools/brain/bootstrap.py` 预览五个 Agent 的全局 brain 入口，
加 `--apply` 安装；保留既有指令与首次备份，不复制历史原文。
适用于本机相应 CLI 打开的各 Repo，不保证云端、IDE 扩展或自定义运行时覆盖。
Copilot 原生 skill 仍使用上文安装器单独注册。
