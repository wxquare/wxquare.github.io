# 可靠系统设计与电商架构

本书面向有后端经验的工程师、技术负责人和架构师，围绕权威事实、职责边界、失败恢复与工程验证展开。方法论篇给出可复用的判断工具，电商实战篇展示商品供给到订单履约的完整链路。

## 读者与前置知识

```mermaid
flowchart LR
 A[数据库与接口基础] --> B[业务约束与设计判断]
 B --> C[生产故障与持续演进]
```

建议具备数据库事务、服务接口和基本并发知识。每章先理解业务承诺，再检查状态、版本与责任；示意代码需要结合实际数据库、参与方协议和运行环境验证。

## 全书结构与逐章定位

```mermaid
flowchart TB
 A[设计与生产治理 1 至 3] --> B[建模与可靠写入 4 至 6]
 B --> C[流程与任务 7 至 8]
 C --> D[传播查询与热点 9 至 10]
 D --> E[电商全景与供给 11 至 12]
 E --> F[库存与营销计价 13 至 14]
 F --> G[发现结算与订单履约 15 至 16]
```

| 章节 | 阅读目标 |
|---|---|
| [第 1 章 系统设计与架构：从业务问题到工程决策](part01/01-system-design-guide-methodology.md) | 从问题和约束形成可评审的工程决策 |
| [第 2 章 编码、重构与 Code Review：让架构意图落到代码](part01/02-coding-principles-design-patterns.md) | 让职责、依赖、事务与评审进入代码 |
| [第 3 章 生产系统治理：可靠性保障、韧性设计与持续演进](part01/03-production-resilience-safeguards.md) | 建立可靠性、故障响应和持续演进闭环 |
| [第 4 章 数据建模与演进：字段归属、版本快照与兼容迁移](part01/04-data-modeling-evolution.md) | 定义身份、字段归属、快照与兼容迁移 |
| [第 5 章 可靠写入与业务不变量：幂等、并发控制与账本约束](part01/05-reliable-write-invariants.md) | 在资源所有者内部保护幂等与并发不变量 |
| [第 6 章 跨域事务与副作用协调：部分成功、结果未知与补偿收敛](part01/06-cross-domain-transaction-orchestration.md) | 协调跨域部分成功、未知结果和补偿责任 |
| [第 7 章 长生命周期业务流程：状态迁移、持久化等待与规则演进](part01/07-long-lifecycle-business-process.md) | 管理业务轮次、持久等待、人工节点和定义演进 |
| [第 8 章 任务调度与可靠执行：条件领取、租约隔离与检查点恢复](part01/08-task-scheduling-reliable-execution.md) | 实现条件领取、租约隔离、检查点和结果交付 |
| [第 9 章 数据流动与复杂读：投影一致性、延迟预算与受控重建](part01/09-data-flow-complex-read.md) | 贯通事实传播、投影、在线查询与受控重建 |
| [第 10 章 高并发与热点治理：准入削峰、资源隔离与容量验证](part01/10-high-concurrency-hotspot-governance.md) | 从容量与热点推导准入、隔离、背压和恢复 |
| [第 11 章 电商系统全景：领域边界、事实归属与核心链路](part02/11-ecommerce-overview.md) | 识别电商领域、事实归属与依赖 |
| [第 12 章 商品中心与供给治理：多源建模、审核发布与生命周期](part02/12-product-center-supply-governance.md) | 组织多源供给、审核发布和下线治理 |
| [第 13 章 库存系统：资源建模、并发预占与账实一致](part02/13-inventory-system.md) | 设计库存资源、预占确认与账实对账 |
| [第 14 章 营销与计价系统：权益约束、价格承诺与资损控制](part02/14-marketing-pricing-system.md) | 协调权益、计价、价格承诺与部分退款 |
| [第 15 章 商品发现与交易准备：搜索、详情、购物车与结算](part02/15-ecommerce-discovery-checkout.md) | 把展示与购买意愿转换成有期限的结算凭证 |
| [第 16 章 订单与履约全生命周期：创单、支付、交付与售后](part02/16-ecommerce-order-fulfillment.md) | 保存交易合同并推进支付、交付和售后闭环 |

## 阅读路线

```mermaid
flowchart LR
 A[设计入口 1] --> B[数据与写入 4 至 6]
 B --> C[领域实战 11 至 16]
 D[生产治理 3] --> E[流程任务 7 至 8]
 E --> F[数据与容量 9 至 10]
```

顺序阅读可从第一部分进入第二部分。处理库存或资金问题时，先读可靠写入与跨域协调，再对照库存、营销和订单案例；处理异步工作时，先区分业务流程与任务执行；处理搜索与热点时，先明确展示与承诺边界。

后端工程师可按[本地写入](part01/05-reliable-write-invariants.md) → [跨域协调](part01/06-cross-domain-transaction-orchestration.md) → [库存落地](part02/13-inventory-system.md) → [订单恢复](part02/16-ecommerce-order-fulfillment.md)阅读，逐层扩大事实边界。

技术负责人可按[设计判断](part01/01-system-design-guide-methodology.md) → [生产治理](part01/03-production-resilience-safeguards.md) → [电商全景](part02/11-ecommerce-overview.md)阅读，再根据当前风险进入[建模演进](part01/04-data-modeling-evolution.md)、[流程与任务](part01/07-long-lifecycle-business-process.md)或[容量治理](part01/10-high-concurrency-hotspot-governance.md)。

新人入门可按[设计问题与约束（1.1–1.2）](part01/01-system-design-guide-methodology.md) → [全景中的事实交接（11.3–11.6）](part02/11-ecommerce-overview.md) → [字段、快照与发布（4.2、4.5）](part01/04-data-modeling-evolution.md) → [本地可靠写（5.3–5.5）](part01/05-reliable-write-invariants.md)阅读，再进入跨域协调。最低阅读任务是标出一笔下单的权威记录、受理与成功的区别，以及超时之后的查询身份；不必先读完所有选型表。若还不能解释事务提交和唯一约束，应先补充数据库基础。

面试准备可按[设计推演（1.6）](part01/01-system-design-guide-methodology.md) → [并发写与跨域失败（5.7、6.6）](part01/05-reliable-write-invariants.md) → [热点取舍（10.6）](part01/10-high-concurrency-hotspot-governance.md) → [库存与订单案例（13.6、16.7）](part02/13-inventory-system.md)练习；其中[跨域案例](part01/06-cross-domain-transaction-orchestration.md)和[订单案例](part02/16-ecommerce-order-fulfillment.md)分别检验部分成功与资金终态。先在纸上写出假设、三种方案和失败分支，再用章末自测检验回答依据。能复述组件名不算完成练习；至少要说明一个方案主动牺牲的能力和重新评审条件。归档题库继续作为历史材料保存，不进入本路线。

## 使用方法与参考入口

```mermaid
flowchart LR
 A[明确事实所有者] --> B[检查合法迁移]
 B --> C[推演正常与失败]
 C --> D[核对恢复证据]
 D --> E[验证取舍并复议]
```

阅读每章时尝试回答：成功代表哪项事实、谁能改变它、未知结果如何查询、修复是否可能重复、如何验证不变量。术语见[附录 A](appendix/glossary.md)，来源与版本手册见[附录 B](appendix/references.md)，构建与维护见[附录 C](appendix/tooling.md)。归档题库不属于活动书稿。
