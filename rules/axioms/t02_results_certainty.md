---
id: axiom_results_certainty_2026
category: tech_decisions
created: 2026-02-23
updated: 2026-12-09
---

# T02. 结果确定性优于过程确定性

## 核心公理

先定义什么算「正确」并建立可验证的验收标准；不要试图用事无巨细的固定步骤去管死非确定性的 AI 执行过程。

## 应用判定

- **约束交付物与边界，不锁死路径。** 明确成功标准、输入输出契约、权限边界和失败条件；具体读哪些文件、怎么分步排查留给 Agent 动态决策。
- **防 SOP 膨胀。** 当某类错误反复出现时，补充清晰的验收条件或一对正反例，而不是堆叠更多脆弱的步骤禁令。
- **合并说明。** 原 `M09（AI 时代管理范式）` 与本条重叠，已合并。

执行方法见 [编程方法论](../skills/engineering/ai_programming_mindset.md)、[Skill 写作指南](../skills/agent_ops/skill_writing.md)。相关原则：[V02 可验证性](v02_verifiability.md)。
