---
id: axiom_isolation_processing_verification_2026
category: tech_decisions
created: 2026-02-23
updated: 2026-12-09
---

# T07. 隔离-处理-验证闭环

## 核心公理

对复杂、批量或高风险操作，强制三阶段闭环：只读采集事实 → 在隔离环境可重复处理 → 验证通过后再通过闸门发布。把非确定性限制在有界失败模式内。

## 应用判定

- **先小样本和 Dry Run，再全量。** 批量改动、数据转换或外部同步前，先用真实代表样本跑通链路并核对差异，再放量执行。
- **高风险副作用保留明确闸门。** 破坏性删除、对外发布、生产变更等不可逆操作，验证产物后再经授权执行。

执行方法见 [分阶段工作法](../skills/engineering/staged_approach.md)。相关原则：[V02 可验证性](v02_verifiability.md)、[M01 闭环校准](m01_closed_loop_calibration.md)。
