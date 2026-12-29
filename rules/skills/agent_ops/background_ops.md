# 后台任务监控与延时调度

整合后台任务健康检查（Watchdog）与延时/定时执行边界，避免无效轮询与误用调度器。

## 1. 健康检查与防轮询

- **原生异步优先通知**：运行时异步子任务（如 Pi `subagent` async workflow）有自动完成通知，不使用定时 wake-up、`sleep` 或反复轮询日志绕过等待合同。
- **有界外部监督**：无自动通知的普通 CLI 或外部服务，派发前明确阶段、总 deadline、无进展预算、日志路径与部分产物留存。日志增长、CPU 活跃或 PID 存在本身不等于有效进展。
- **精确标识与安全停止**：有 `agent_id` / `shellId` / 确切 PID 时沿用该标识，不重复启动同目标任务。不凭“很久没输出”直接终止；停止前先排除正常长计算、保存可用检查点，并只操作确切 ID，不按进程名批量终止。
- **健康验收**：记忆系统通过 `python <brain-root>\tools\brain\memory.py status` 与数据库 `runs` 核对真实执行结果，不凭最后一句自然语言或调度器 `lastFiredAt` 判断成功。恢复流程见 [`../engineering/long_task_recovery.md`](../engineering/long_task_recovery.md)。

## 2. 延时与定时执行边界

先确认任务是否必须在关闭会话后继续运行：

| 需求 | 当前机制（Windows / Pi / Copilot） |
|---|---|
| 会话运行期间的周期任务/提醒 | Pi 持久定时任务（`cron_create` / `.pi-loop.json`，需保持对应会话运行） |
| 关闭 CLI 后仍需运行 | Windows Task Scheduler，调用非交互脚本并记录退出码 |
| 跨注销运行 | 另行配置系统凭据或服务账号，不在聊天索取密码 |

- 本仓库记忆维护的持久调度定义见 `periodic_jobs/ai_heartbeat/pi_loop_schedule.json` 与 `docs/CRONTAB.md`；不要与 Windows 后台计划任务同时启用，且不能借记忆调度入口执行任意发布、交易或删除命令。
- 其他独立定时任务须明确作用域、触发时间、时区、运行身份、并发锁、超时、日志和补跑行为；创建后读回配置并用安全输入实测一次。
- 不在 Windows 默认使用 `nohup`、`disown`、Unix cron 或旧 OpenCode 服务。
