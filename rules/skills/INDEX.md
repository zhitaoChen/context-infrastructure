# Skills Index

只加载索引；命中任务后再读取对应文件。工具参数、权限、平台命令与模型选择一律以当前运行时为准。

**原生入口**：
- Copilot：`personal-brain`（`integrations/copilot/skills/personal-brain/SKILL.md`）
- Pi：`ste-zh`（`integrations/pi/skills/ste-zh/SKILL.md`，对应 `rules/COMMUNICATION.md` 的汇报规范）

本页其余 Markdown 为按需参考工作流，按任务域分为四类（共 17 份）。

## 1. 工程与执行 (`engineering/`)

| 场景 | 参考文件 |
|---|---|
| AI 编程的需求、跨设备前端/浏览器 E2E 门禁、安全基线与验收 | [编程方法论](./engineering/ai_programming_mindset.md) |
| 分层 Prompt 架构、KV Cache 保护、多轮去重与工具 Schema 设计 | [Prompt 与上下文工程](./engineering/prompt_and_context_engineering.md) |
| 桌面+移动双端 Web UI、Canvas 交互、自动保存与重认证续接 | [交互式 Web 与双端 UI](./engineering/web_interactive_ui.md) |
| 私有数据加密、清单一致性、云端并发同步与轻量容器发布 | [私有数据与云端同步发布](./engineering/private_cloud_sync_deploy.md) |
| 开浏览器、带登录态网页操作、CDP/XHR 协议捕获与页面验证 | [浏览器自动化](./engineering/browser_automation.md) |
| 调试失败、验证假设、链路归因 | [调试诊断](./engineering/ai_debugging_diagnosis.md) |
| 风险隔离、测试与云端隔离、真实样本验收、分阶段处理 | [分阶段工作法](./engineering/staged_approach.md) |
| 长任务、context 丢失、中断恢复、检查点 | [长任务恢复](./engineering/long_task_recovery.md) |

## 2. 评测与实验 (`evaluation/`)

| 场景 | 参考文件 |
|---|---|
| 模型/Prompt/策略对照、LLM 评审指标、评分尺度、合成样本与复跑口径 | [AI 评测方法论](./evaluation/ai_evaluation.md) |

## 3. Agent 与运维 (`agent_ops/`)

| 场景 | 参考文件 |
|---|---|
| 新建或改写 skill | [Skill 写作指南](./agent_ops/skill_writing.md) |
| 可独立拆分的大任务、并行子 Agent | [并行工作流](./agent_ops/parallel_subagents.md) |
| 后台任务健康检查、防轮询、延时与定时执行边界 | [后台监控与调度](./agent_ops/background_ops.md) |

## 4. 调研、写作与知识沉淀 (`research_writing/`)

| 场景 | 参考文件 |
|---|---|
| 深度调研、独立交叉核验、证据缺口与有界检索 | [深度调研](./research_writing/deep_research_survey.md) |
| 长视频/录音/课程字幕批量转写、检查点精读与双层笔记综合 | [音视频与大语料综合](./research_writing/media_corpus_synthesis.md) |
| 报告、观点、调研结论、复盘、超过两段的 Markdown | [证据加权写作](./research_writing/evidence_weighted_writing.md) |
| 最新政策/数字/事实时效性验证 | [时间敏感信息验证](./research_writing/temporal_info_verification.md) |
| 经验沉淀、知识迭代 | [知识飞轮](./research_writing/knowledge_flywheel.md) |

---

## 说明与边界

- 外部独立 skill repo 目录见 [`docs/SKILL_ECOSYSTEM.md`](../../docs/SKILL_ECOSYSTEM.md)，仅在任务需要且获得授权时按需安装。
- 语义搜索暂不启用；本地文档计数达到 100 时提示，确认数据范围、服务及成本后再启用。
- 新增 skill 后同步更新本索引，不制造第二份路由表。
