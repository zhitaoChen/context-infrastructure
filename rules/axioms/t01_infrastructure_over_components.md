---
id: axiom_infrastructure_over_components_2026
category: tech_decisions
created: 2026-02-23
updated: 2026-12-09
---

# T01. 基础设施优于组件

## 核心公理

系统吞吐量、可靠性或迭代速度受限时，根因通常在连接各环节的基础设施（上下文、记忆、部署、可观测性、编排），而不是单个模型、框架或 UI 组件。

## 应用判定

- **先查环境与链路摩擦。** 换更强模型或重写局部模块前，先核查上下文供给、配置一致性、依赖环境、日志可观测性和自动化入口。
- **工具组合服务于稳定链路。** 新增组件前评估它引入的维护与协调成本；优先消除高频重复摩擦，而非堆叠孤立功能。

相关原则：[X03 效率由瓶颈决定](x03_efficiency_determined_by_bottlenecks.md)、[T06 依赖拓扑](t06_dependency_topology.md)。
