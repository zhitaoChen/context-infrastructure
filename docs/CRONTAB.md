# Pi 会话内维护与调度说明

## 当前运行方式：多节点 Pi 会话内单一持久任务

支持任意 N 台设备协同运行：每台机器运行各自的 Pi 会话内持久任务，每天北京时间 **23:00–23:45** 窗口错峰触发（主节点 `23:00`，副节点 `23:15`，未单独配置的新节点按主机名哈希自动落入 `23:15` / `23:30` / `23:45` 错峰槽位，零冲突接入）。

- **声明式任务清单**：`periodic_jobs/ai_heartbeat/pi_loop_schedule.json`
- **完整执行与选主规约**：`periodic_jobs/ai_heartbeat/prompts/pi_maintenance.md`
- **本机节点配置**：可选 `contexts/memory/.local/node.json`（Git 忽略，如主节点 `{"priority": 10}`、副节点 `{"priority": 20}`；不写时默认 `priority: 100` 自动加入）。
- **多机分工与自动接管**：
  - **每日**：各节点各自独立采集本机历史、跑 daily，并与在线同仓库 peers 互问非敏感摘要。
  - **周日（或补跑）**：由当前在线同仓库 peers 中 `priority` 最小者担任本周 Coordinator，汇聚各在线节点非敏感观察摘要后统一执行 weekly、规则落地、commit/push 及唯一一次全体广播；若主节点离线，次高在线节点在自身错峰槽位自动接管。
- **本机注册与查看**：`.pi-loop.json`（Git 忽略）与 `.pi-loop.config.json`（`recurringMaxAgeMs: 0`）。运行 `python tools/brain/memory.py status` 检查 `pi_loop_schedule.node.expected_cron` 与 `pi_loop_schedule.in_sync`。

## 采集与审阅边界

- **本地数据流**：仅按本机既有授权配置（`.local/history.json`、`.local/agent_history.json` 或 `.local/conversation_daily.json`）只读采集；不擅增来源或修改回补窗口。
- **审阅与影子分级**：程序先排除可核验的定时自动提示与精确重复，并按规则对真实对话做信号优先级排序（`high` / `shadow_low`，影子阶段不跳过审阅，用于验证零漏检）。分页大小只控制单次上下文，不是每日总量上限；敏感/不确定项保留 `needs_review`。
- **事务接口**：
  - 本地会话审阅 CLI：`python tools/brain/conversation_review.py prepare --days 1` / `show` / `commit`
  - 历史引用与记忆状态：`python tools/brain/history.py collect`、`python tools/brain/agent_history.py collect`、`python tools/brain/memory.py status` / `render`
  - 审阅决议记录：`python tools/brain/memory.py resolve-review --id '<review-id>' --decision applied|dismissed --note '<依据>' --confirmed`
- **隐私与发布**：SQLite 数据库、视图、审阅稿、日志与本机分流规则留在 Git 忽略的 `contexts/memory/.local/`。非敏感公开整理产物经测试与隐私核对后直接 commit/push（每次 push 前先 fetch）。

## 历史兼容说明

本仓库已退役 Windows Task Scheduler 后台脚本（Copilot `run.ps1` 与 headless Pi `pi_schedule.py`）以及旧 OpenCode 归档；统一通过 Pi 会话内持久任务执行维护，如需回溯旧实现可直接查 Git 历史。
