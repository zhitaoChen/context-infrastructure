---
id: axiom_context_isolation_2026
category: tech_decisions
created: 2026-02-23
updated: 2026-12-09
---

# T03. 上下文隔离是多 Agent 的价值来源

## 核心公理

多 Agent 的杠杆来自信息域隔离（独立干净的上下文 + 文件化的显式交接），而不是模仿人类组织架构。隔离让规划、实现与独立审阅互不污染。

## 应用判定

- **按信息域而非角色名拆分。** 只有当子任务需要独立上下文（例如 fresh-context 独立审阅、互不耦合的调研分支）时才考虑拆分；单点任务不要为了并行而并行。
- **文件优先交接。** 子任务之间通过明确的产物路径和契约传递结果，避免把冗长的中间过程灌回主上下文。

执行方法见 [并行 Subagent](../skills/agent_ops/parallel_subagents.md)。相关原则：[T06 依赖拓扑](t06_dependency_topology.md)、[A05 文档即长期记忆](a05_docs_long_term_memory.md)。
