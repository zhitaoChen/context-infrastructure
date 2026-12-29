# Pi 会话内维护与调度说明

## 当前运行方式：Pi 会话内单一持久任务

本机使用单一持久 Pi 会话任务，每天北京时间 **23:00** 触发；周日在同一流程内先跑 daily、再串行跑 weekly，完成后向当前 Pi `agent-network` 所有在线 peers 广播周度通告（无论本周有无公开规则/skill 变更均广播）。若周日因关机或 Pi 未运行而漏跑，下次维护核对数据库 `runs` 后自动补跑。

- **声明式任务清单**：`periodic_jobs/ai_heartbeat/pi_loop_schedule.json`
- **完整执行规约**：`periodic_jobs/ai_heartbeat/prompts/pi_maintenance.md`
- **本机注册与配置**：`.pi-loop.json`（Git 忽略，存本机任务状态）与 `.pi-loop.config.json`（`recurringMaxAgeMs: 0` 关闭 7 天过期）。
- **查看方式**：在 Pi 会话中运行 `/loop-list` 或 `cron_list`；使用 `python tools/brain/memory.py status` 检查 `pi_loop_schedule.all_registered` 与 `recent_runs`。

## 采集与审阅边界

- **本地数据流**：仅按本机既有授权配置（`.local/history.json`、`.local/agent_history.json` 或 `.local/conversation_daily.json`）只读采集；不擅增来源或修改回补窗口。
- **审阅与影子分级**：程序先排除可核验的定时自动提示与精确重复，并按规则对真实对话做信号优先级排序（`high` / `shadow_low`，影子阶段不跳过审阅，用于验证零漏检）。分页大小只控制单次上下文，不是每日总量上限；敏感/不确定项保留 `needs_review`。
- **事务接口**：
  - 本地会话审阅 CLI：`python tools/brain/conversation_review.py prepare --days 1` / `show` / `commit`
  - 历史引用与记忆状态：`python tools/brain/history.py collect`、`python tools/brain/agent_history.py collect`、`python tools/brain/memory.py status` / `render`
  - 审阅决议记录：`python tools/brain/memory.py resolve-review --id '<review-id>' --decision applied|dismissed --note '<依据>' --confirmed`
- **隐私与发布**：SQLite 数据库、视图、审阅稿、日志与本机分流规则留在 Git 忽略的 `contexts/memory/.local/`。非敏感公开整理产物经测试与隐私核对后直接 commit/push（每次 push 前先 fetch）。

## 历史兼容方案（本机已停用）

仓库仍保留 Windows Task Scheduler 后台脚本（`periodic_jobs/ai_heartbeat/install_pi.ps1`、`install.ps1`、`run.ps1`）供无常驻 Pi 会话的机器按需启用，但**不要与 Pi 会话内任务同时启用**，避免重复处理。旧 OpenCode 归档留在 `periodic_jobs/ai_heartbeat/archive/`，不参与默认运行。
