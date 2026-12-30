# AGENTS.md - Personal Brain Bootstrap

这个仓库是个人 brain/meta library。它提供跨项目的身份、沟通规则、决策公理、skills 和长期记忆，不替代目标项目自己的代码规范。

## 每次 Session

新建、恢复或压缩后丢失常驻上下文的会话，在回答或执行任务前先读取本文件和以下入口。
全局接入由 `integrations/install.ps1` 管理，覆盖 pi、Copilot CLI、VS Code、Claude Code 和 Codex；
新增 AI 工具必须接入其原生用户指令入口，不能假设它自动认识本仓库。
所有相对路径以本仓库为根。必要入口不可读时先报告路径或权限问题，暂停任务，
直到恢复访问或用户明确允许无上下文继续。运行时高优先级指令始终优先。

只加载以下常驻入口：

1. `rules/SOUL.md`
2. `rules/USER.md`
3. `rules/COMMUNICATION.md`
4. `rules/WORKSPACE.md`
5. `rules/skills/INDEX.md`

这是常驻层。不要预加载全部 skills 或 axioms。

## Lazy Loading

- 任务命中 `rules/skills/INDEX.md` 中的触发场景后，再读取对应 skill。
- Copilot 原生入口是 `personal-brain` skill；索引中的 Markdown 是按需参考文件，
  不代表每个工具已安装或已授权。迁移到外部 repo 的链接不是本地实现。
- 所有参考文件中的工具名、平台命令、模型路由以当前运行时为准。不要调用旧 OpenCode
  agent 名、Unix-only 命令或不存在的工具；不因参考文件声称某模型零留存就外发数据。
- 战略、架构、验证、长期记忆或用户认知相关任务，先读 `rules/axioms/INDEX.md`，再按触发词读取相关 axiom。
- `archive/` 默认不搜索、不加载；历史归档内容以 Git 历史回溯。
- 目标项目有自己的 `AGENTS.md` 或 `.github/copilot-instructions.md` 时，两者同时生效；目标项目规则负责代码与工程约束，本仓库负责跨项目偏好和方法论。

## 文件路由

先查 `rules/WORKSPACE.md`。目标项目的代码和文档仍写入目标项目；只有跨项目知识、记忆和 brain 资产写入本仓库。

## 长期记忆与任务恢复

- 采集前读 `contexts/memory/INBOX.md`，使用事务 CLI；不要追加或编辑生成的视图。
- 只记录明确非敏感的工作流偏好和已验证工程方法，不保存用户画像、身份、履历、
  财务、健康、关系、法律或其他敏感数据，也不保存源码、凭据和原始会话。
- 每日整理候选；每周综合审阅并按既有授权将验证过的非敏感方法归位到 rules（涉及敏感边界、权限扩大或实质性新决策仍须用户确认）。
- 新会话需要记忆或任务结束准备采集时运行 `tools/brain/memory.py status`，
  查看 `pi_loop_schedule.node.expected_cron`（新设备未配置 `.local/node.json` 时自动分配 `23:15`–`23:45` 错峰槽位，主/副节点可按需配 `priority`）与 `in_sync`；有失败、待审稿、本机定时任务未按 `periodic_jobs/ai_heartbeat/pi_loop_schedule.json` 注册/漂移或语义搜索门槛提示时告知用户，不反复提醒相同的已知问题。
- 长任务/中断恢复先读 `rules/skills/engineering/long_task_recovery.md`；项目检查点留在
  目标项目获准的本地 artifact 目录，不把任务状态塞进中央长期记忆。

## Multi-Agent

调用 sub-agent 或独立审阅载体前，先读 `rules/skills/agent_ops/parallel_subagents.md`。
工程实现默认主线程完成；独立 code/privacy/design review 可使用 fresh context，但先核对
当前用户及运行时的委派授权，不因任务复杂或参考文件建议而自动启动。单点任务不要为了并行而并行。
同批就绪的已授权任务使用运行时支持的统一编排；原生异步完成走通知，不另建轮询。

## Safety

- 不外泄私人数据。
- 不执行未经确认的破坏性或外发操作。
- 技术执行自主推进；真正影响产品方向、成本、隐私或不可逆结果的决定才询问用户。
