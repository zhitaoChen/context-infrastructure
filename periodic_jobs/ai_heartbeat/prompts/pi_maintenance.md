# pi 会话内知识维护

此任务使用当前 pi 模型，不调用 Copilot CLI、gh 或独立模型进程。先读取仓库 README.md、AGENTS.md 与常驻入口、contexts/memory/INBOX.md、docs/CRONTAB.md，再检查 memory.py status。历史只使用本机已授权配置，不擅增来源或移动回补时间。

## 串行执行

1. fetch 并核对现有分支与上游，发现落后继续完成同步，不只报告。无本地提交时快进；重叠未提交修改先私有备份再三方恢复，双方都有提交则在原分支正常merge。自主合并可确定冲突并验证，语义取舍不明才报告具体问题。不创建新分支、不丢弃并发修改、不强推不变基；Git同步与可独立完成的私有整理分开验收。同步后检查 `memory.py status` 中的 `pi_loop_schedule`：若 `in_sync` 为 `false`（存在 `drifted_tasks` 或 `missing_tasks`），立即按最新 `periodic_jobs/ai_heartbeat/pi_loop_schedule.json` 调用 `cron_delete` 删除漂移旧任务并用 `cron_create` 重建本机持久任务，确保跨设备修改的任务定义自动对齐；若本轮同步更新了 `pi_maintenance.md`，同步后重读最新规约再继续后续步骤。
2. 核对本机授权配置，以北京时间当天00:00至本轮扫描截止时间的全部已落盘历史为每日目标，读取真实用户消息及对应助手正文，不只抽样。旧 history.json／agent_history.json 存在且启用时，分页collect直到当日范围扫描完成；conversation_daily.json 沿用已有授权，以 conversation_review.prepare --days 1 建立当日完整清单，局部placeholder脱敏，不调用独立模型。未配置旧采集器不等于没有授权；不新增来源或移动授权回补时间。最近两分钟活跃记录延后复核，报告截止时间；最后复扫新增记录，跨午夜仍以本轮目标日期为准。
3. 程序先按可核验特征排除定时自动提示，不让自动提示占用人工语义审阅额度；不能仅因用户提到定时或自检就排除真实请求。真实对话按原始问答内容及会话去重；相同问题且助手回复不同仍须审阅，敏感字段脱敏后相同不能视为原文相同。重复版本仅保留首次代表，代表审阅成功后才记其重复项已处理；保留独立会话证据与长文本各分块。使用 conversation_review.show（优先 `--group-by session --context-days 3` 按会话聚合查看当天及近3天前序脉络，兼顾信号排序）查看已脱敏用户及完整助手正文，通过 conversation_review.commit、validate_output、来源复核和 history.apply_resolution 事务提交当前会话判断；旧引用通过 history.get_turn／history.resolve。审阅时同时捕捉两类高价值信号：(a) 单轮纠偏、偏好与故障根因；(b) 跨多轮跑通的可复用正向工作流（即使仅在某类领域或单项目首次跑通，只要去项目参数后可迁移即可记入观察库待二次汇合，不直接当 not_durable 丢弃）。每条判断保留来源项目边界，其他项目的抽查、模型选择或版本参数不得覆盖本仓库逐条复核规则。分页大小只是控制上下文，不是每日总量上限。循环直到当日所有真实对话已审阅，敏感/不确定项保留 needs_review 并明确原因；失败或上下文不足应保存检查点并继续恢复，不把尚未审阅的内容记为完成。
4. 使用当前会话模型通过 memory.run_worker 执行 daily，严格采用 daily_decisions 验证。每轮32条只是事务分页，循环至本轮全部待分类候选处理完。禁止默认 call_copilot，不手改数据库或生成视图。无输入正常skipped；不能因为达到16条、8批或32条就将当日剩余工作留到次日。当天覆盖完成后再处理已授权的历史积压；近三周回审按日期记录覆盖，绝不把程序排除自动提示等同于真实内容已审阅。
4.5 **多节点动态协作与冗余接管（支持任意 N 台设备接入）**：
   - **节点角色与错峰自发现**：从本机 `contexts/memory/.local/node.json` 读取 `priority`（数字越小优先级越高，如主节点 `10`、副节点 `20`、新增节点缺省 `100`）；未配置时 `memory.py status` 的 `pi_loop_schedule.expected_cron` 会按 `priority` 或主机名哈希自动分配 `23:00`–`23:45` 的错峰槽位（主节点 `23:00`，其余节点按 15 分钟错峰），避免多机同秒竞争 Git 与广播。
   - **每日互问（仅传非敏感抽象）**：本地 daily 完成后，调用 `list_peers()` 发现同仓库在线 peers（地址以 `context-infrastructure@context-infrastructure` 结尾）；若有在线对端，可询问对方当日是否有新增的**已接受非敏感观察摘要**或**刚推送的公开规则变更**，用于互相补齐上下文（严禁传输原始对话、私有路径或 `.local` 明细）。
   - **周日选主与离线自动接管（防脑裂）**：周日（或漏跑补跑）执行 weekly 前，先 `git fetch origin` 并结合 `list_peers()` 判断当前在线的同仓库 peers 中谁的优先级最高（`priority` 最小；相同时按主机名升序）：
     - **若本机为当前在线最高优先级节点（Coordinator）**：先向其余在线同仓库 peers 请求「本周新接受的非敏感观察摘要（含脱敏来源标识）」，将双机/多机非敏感证据合并入本机观察库后统一执行步骤 5–8（weekly 综合、规则落地、commit/push 及唯一一次全体广播），并回复各在线对端“本周已由本机完成综合与发布”。
     - **若存在更高优先级的在线对端**：先询问其本周 weekly 是否已执行/正在执行；若对端已接管或已完成，则本机仅完成本地 daily 与 `git fetch/merge` 同步，**不重复跑 weekly、不重复推规则、不重复发广播**。
     - **若所有更高优先级节点均离线且本周尚未完成周综合**：本机在自身错峰槽位**自动接管为本周 Coordinator**，基于本机及当前可达在线 peers 的非敏感证据执行步骤 5–8；原主节点恢复上线后仅需正常 `fetch` 同步，不会覆盖已发布规则。
5. 北京时间周日，在 daily 后执行 weekly；其他日期若最近应执行的周日之后没有 weekly 成功或正常跳过记录，也补跑。检查 runs，而非仅检查调度 lastFiredAt。读取 weekly_reflector.md，使用 weekly_rows（1000条以内全量带入已接受观察做跨项目/跨会话历史配对，超出后按主题相关性与近期窗口召回）/weekly_proposals/run_worker，由当前 pi 综合已接受的非敏感证据；同时回顾近7天跨会话/跨项目重复出现的正向工作流（不要求100%全项目通用，只要跨项目或跨会话重复出现即可提炼为领域 Skill）。证据不足返回空提案，不凑技能或公理。每周输入ID和处理进度由事务接口记录，不手改。同轮周度复盘时顺带核查本周影子分级漏判数（`shadow_low_distilled`）：日审阶段只计数不自动改正则；周日集中检查漏判项是否反映通用新特征（通用词更新 `conversation_review.py`，个人口癖写入 `.local/triage_rules.json` 的 `high_signal_query_terms`/`high_signal_reply_terms` 并跑回归测试），连续两周零漏判且经用户确认后再决定是否启用低信号直接跳过。
6. 检查所有遗留待审提案及本轮新草稿，逐项比较既有规则，核验可公开性与适用性。重复内容合并，工具细节留在工具层；记录每项落地文件、已有等效规则或具体证据缺口。不能停在生成草稿后就宣称维护完成，也不生成按日公开总结来替代知识归位。用户已持续授权本仓库安全整理产物完成后直接应用、提交并推送，无需逐次询问。只对敏感性不确定、权限扩大或实质性新决策停止并明确提问；不自动改变安全边界。应用完成再调用 resolve-review --decision applied --confirmed，不能用标记代替实际修改。
7. 本轮可公开产物做必要验证后，以明确文件列表 commit；每次 push（包括失败重试）前再次 fetch，检查是否有新的远端更新，快进或在原分支正常merge远端更新，恢复本地改动并重新验证；只有无法确定的语义冲突才保留现场并报告，不盲目推送。然后 push origin/main；不使用 git add . 或 -A，不夹带原有/并发修改、未知未推送提交，不强推、不自动变基。私有 .local、原始历史、凭据、本机 .pi-loop.json 及锁文件排除。无公开变更不空提交。推送失败明确保留本地提交，不能声称同步成功。
8. 周日周综合及推送/同步流程完成后（包括非周日补跑缺失周综合时），向当前 Pi `agent-network` 中所有在线 peers（含跨机/远程 peers）广播一次周度知识更新通告（**无论本周是否有公开规则/skill 更新均广播**）：
   - 先调用 `list_peers()` 核对在线 peers；若无其他在线 peer，记录“无在线 peer，跳过广播”即可。
   - 若有在线 peer，汇总自上次周广播（记录在 `contexts/memory/.local/weekly_broadcast_state.json` 的 `last_broadcast_commit`；首次回溯近 7 天 `git log --since='7 days ago' -- rules/ docs/ integrations/`）以来的公开规则变更：
     - **有更新时**：列出实际变更的 `rules/skills/`、`rules/axioms/`、`rules/COMMUNICATION.md`、`rules/USER.md` 等文件与一句话要点，并附当前 `origin/main` 短哈希，提示其他会话执行 `git pull`（若在不同设备）或 `/reload` / 重读相关 skill 获取最新规则。
     - **无更新时**：明确告知“本周日知识维护已完成，本周无新增公开规则/skill 变更”及当前 `origin/main` 短哈希，便于各会话确认同步基线。
   - 通过 `agent_send({to: 'broadcast', body: ...})` 广播给全体在线 peers，正文仅包含非敏感公开规则摘要与同步提示，禁止携带对话原文、私有路径或 `.local` 细节。发送后将本次 `week_date`、`last_broadcast_commit`、`peer_count` 与 `has_updates` 写入 `contexts/memory/.local/weekly_broadcast_state.json`，避免同日重试重复广播。

完成本轮后清理待办列表中已完成、明确取消或确认过时的事项；未解决阻塞和仍有效任务必须保留。清理待办不是删除源码、报告、历史证据或停用定时任务的授权。

## 完成标准

同一触发只由一个维护流程串行完成日整理和到期周整理，不再依赖两个同秒 cron 相互等待。检查 .pi-loop.config.json 的 recurringMaxAgeMs 为0。分别报告目标日期与扫描截止时间、当日真实对话总数/已审阅/待审阅、程序排除的自动提示数、保留首条的重复数、提炼与待分类数、历史积压、weekly实际结果、Git提交/推送和周日peer广播结果（在线peer数、是否发送、摘要类型）；当天待审阅非零必须明确标为部分完成或阻塞，不能笼统说维护完成；输出具体哈希或失败原因，不把prompt已发送视作工作完成。

任务定义持久化在 `periodic_jobs/ai_heartbeat/pi_loop_schedule.json`；默认北京时间每天23:00。pi关闭时不执行；每台机器必须按清单安装/恢复其本地任务并确认时区，Git推送不等于另一台机器已经运行。
