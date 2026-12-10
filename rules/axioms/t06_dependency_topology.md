---
id: axiom_dependency_topology_2026
category: tech_decisions
created: 2026-02-23
updated: 2026-12-09
---

# T06. 依赖拓扑优于任务数量

## 核心公理

按依赖图（并行度、关键路径、耦合度）决定执行与架构，而不是按拆出的任务条数决定。串行强耦合的长链条上堆再多并行执行器也只会增加协调开销。

## 应用判定

- **先画清依赖再并行。** 识别真正无共享写冲突的独立分支并发执行；存在先后依赖或共享写入目标的步骤保持串行与单写者。
- **聚焦关键路径。** 优先压缩决定总耗时的关键路径，不把精力花在非关键路径的局部微调上。

执行方法见 [并行 Subagent](../skills/agent_ops/parallel_subagents.md)。相关原则：[T03 上下文隔离](t03_context_isolation.md)、[X03 效率由瓶颈决定](x03_efficiency_determined_by_bottlenecks.md)。
