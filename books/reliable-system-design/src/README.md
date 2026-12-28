# 可靠系统设计与电商架构

本书面向有后端经验的工程师、技术负责人和架构师，围绕权威事实、职责边界、失败恢复与工程验证展开。全书连续编排为 20 章，将系统设计方法、生产治理与业务案例贯通，并以电商链路连接商品供给、交易准备与订单履约。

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
 C --> O[可靠异步处理 9]
 O --> K[商品详情缓存 10]
 K --> L[短链接系统 11]
 L --> D[搜索与在线计算 12 至 13]
 D --> J[秒杀系统设计 14]
 J --> H[配置管理与受控发布 15]
 H --> I[安全与访问控制 16]
 I --> M[Feed 流系统 17]
 M --> N[即时通讯系统 18]
 N --> F[营销与计价 19]
 F --> G[发现与交易准备 20]
```

| 章节 | 阅读目标 |
|---|---|
| [第 1 章 系统设计与架构：建模、决策与演进](chapters/01-system-design-guide-methodology.md) | 从业务约束推导领域边界、架构决策与演进路径 |
| [第 2 章 编码、重构与 Code Review：让架构意图落到代码](chapters/02-coding-principles-design-patterns.md) | 让职责、依赖、事务与评审进入代码 |
| [第 3 章 生产系统治理：可靠性保障、韧性设计与持续演进](chapters/03-production-resilience-safeguards.md) | 建立可靠性、故障响应和持续演进闭环 |
| [第 4 章 常用数据建模：表的职责、结构选择与案例组合](chapters/04-data-modeling-evolution.md) | 先认识表的职责，再组合商品、订单、库存、任务与 MySQL 扩容五个案例 |
| [第 5 章 库存系统设计：并发预占、流水记账与库存准确性](chapters/05-inventory-system-reliable-write-invariants.md) | 以库存贯通可靠写入、容量选型、架构演进与实现恢复 |
| [第 6 章 订单系统设计：从跨域协作到订单状态收敛](chapters/06-order-system-cross-domain-transaction-orchestration.md) | 以订单案例贯通持久创单、支付、履约、售后与故障收敛 |
| [第 7 章 业务生命周期设计：状态迁移、持久化等待与故障恢复](chapters/07-long-lifecycle-business-process.md) | 管理业务轮次、持久等待、人工节点和定义演进 |
| [第 8 章 任务调度与可靠执行：条件领取、租约隔离与检查点恢复](chapters/08-task-scheduling-reliable-execution.md) | 实现条件领取、租约隔离、检查点和结果交付 |
| [第 9 章 可靠异步处理：通用方法与三个业务案例](chapters/09-reliable-async-processing.md) | 从 Outbox / Inbox 和事务边界进入订单事件、库存账本与多渠道通知三个案例 |
| [第 10 章 商品详情缓存系统设计：从多级缓存到热点保护与一致性控制](chapters/10-product-detail-cache-system.md) | 以商品详情贯通多级缓存、热点保护、更新传播与故障恢复 |
| [第 11 章 短链接系统设计：唯一身份、海量映射与可控跳转](chapters/11-short-link-system-design.md) | 贯通短码身份、幂等创建、海量映射、热点跳转与紧急禁用 |
| [第 12 章 搜索系统设计：从更新可见到查询优化与索引重建](chapters/12-data-flow-complex-read.md) | 贯通事实传播、投影、在线查询与受控重建 |
| [第 13 章 准实时统计系统设计：销量榜、广告指标与海量行为处理](chapters/13-near-real-time-statistics.md) | 比较销量排名、多窗口指标、UV 与精确集合处理的链路及恢复方式 |
| [第 14 章 秒杀系统设计：从网关限流到排队削峰与受控创单](chapters/14-high-concurrency-hotspot-governance.md) | 以秒杀案例贯通网关限流、热点治理、可靠排队与受控创单 |
| [第 15 章 配置管理：从内容版本到受控生效与可靠恢复](chapters/15-configuration-management.md) | 区分配置内容、生产目标与应用证据，理解受控发布和可靠恢复 |
| [第 16 章 安全与访问控制：身份认证、授权裁决与资源隔离](chapters/16-security-access-control-resource-isolation.md) | 建立主体、裁决与隔离边界，验证权限撤销和异步导出 |
| [第 17 章 Feed 流系统设计：推拉混合、连续分页与权限收敛](chapters/17-feed-timeline-system.md) | 用 500 个普通作者与 10 个大 V 贯通发布、读取、断线翻页和权限变化 |
| [第 18 章 即时通讯系统设计：弱网、多端与万人群下的消息可靠性](chapters/18-instant-messaging-system-design.md) | 用会话账本、发送去重、设备游标与群扩散贯通发送、补拉和故障恢复 |
| [第 19 章 营销与计价系统：权益约束、价格承诺与资损控制](chapters/19-marketing-pricing-system.md) | 协调权益、计价、价格承诺与部分退款 |
| [第 20 章 商品发现与交易准备：搜索、详情、购物车与结算](chapters/20-ecommerce-discovery-checkout.md) | 把展示与购买意愿转换成有期限的结算凭证 |

全书正文按第 1–20 章连续组织，每章对应 `chapters/` 下一个 Markdown 文件。前言、导航与附录 A–C 单独维护，不计入 20 个正文章节。历史库存专章已合并到第 5 章，第 7 章包含订单与商品生命周期设计案例，第 9 章统一讲解可靠异步处理。

## 阅读路线

```mermaid
flowchart LR
 A[设计入口 1] --> B[数据与写入 4 至 6]
 B --> H[访问控制与隔离 16]
 H --> I[Feed 流 17]
 I --> N[即时通讯 18]
 N --> C[电商实战 19 至 20]
 D[生产治理 3] --> E[流程任务 7 至 8]
 E --> O[可靠异步处理 9]
 O --> F[缓存、短链与容量治理 10 至 14]
 F --> G[配置管理与受控发布 15]
 G --> H
```

顺序阅读可按第 1–20 章推进，也可按当前问题选择以下路线。处理库存或资金问题时，先读可靠写入与跨域协调，再对照库存、营销和订单案例；处理异步工作时，先区分业务流程与任务执行，再读[第 9 章](chapters/09-reliable-async-processing.md#async-methods)的 Outbox / Inbox 与三个案例；处理跨租户、客服代操作或报表导出时，先读第 16 章，明确主体、数据范围与撤销边界；处理搜索与热点时，先明确展示与承诺边界；设计关注流时，沿第 17 章的 510 个关注作者案例检查候选、翻页与权限边界；设计即时通讯时，从第 18 章的会话账本、发送去重、设备游标与群扩散入手；设计短链接时，从第 11 章的身份、创建、跳转、禁用与统计承诺入手。

后端工程师可按[本地事务（5.2）](chapters/05-inventory-system-reliable-write-invariants.md#inventory-mysql-baseline) → [最小创单闭环（6.2）](chapters/06-order-system-cross-domain-transaction-orchestration.md#62-一个最小订单闭环持久受理与资源承诺) → [订单与支付裁决（6.4）](chapters/06-order-system-cross-domain-transaction-orchestration.md#64-最终案例的架构与订单数据模型)阅读，逐层扩大事实边界。用同一笔超时请求检验：每一层留下什么记录，下一位处理者凭什么继续，以及何时允许释放资源。

技术负责人可按[设计决策与评审（1.3）](chapters/01-system-design-guide-methodology.md#design-views) → [可靠性目标与预算（3.1）](chapters/03-production-resilience-safeguards.md#31-可靠性目标预算与容量约束) → [部署演进（1.4）](chapters/01-system-design-guide-methodology.md#design-evolution)阅读，再根据当前风险进入[MySQL 不停机扩容（4.7）](chapters/04-data-modeling-evolution.md#mysql-online-expansion-practice)、[流程守卫与等待（7.2）](chapters/07-long-lifecycle-business-process.md#714-持久化等待定时器与人工任务)、[租约与检查点（8.1）](chapters/08-task-scheduling-reliable-execution.md#82-租约权限分片恢复与检查点证据)或[架构演进与隔离（14.1.5）](chapters/14-high-concurrency-hotspot-governance.md#seckill-evolution)。评审时选一项已接受风险，核对观测证据和重新决策条件。

理解异步消息的初学者可先读[Outbox（9.2.1）](chapters/09-reliable-async-processing.md#async-outbox)和[Inbox（9.2.2）](chapters/09-reliable-async-processing.md#async-inbox)，用同一订单解释两个本地事务，再进入[订单事件（9.3）](chapters/09-reliable-async-processing.md#async-order-events)、[库存账本（9.4）](chapters/09-reliable-async-processing.md#async-inventory-ledger)和[通知系统（9.5）](chapters/09-reliable-async-processing.md#async-notifications)。

新人入门可按[设计问题与约束（1.1）](chapters/01-system-design-guide-methodology.md#design-constraints) → [权威事实与契约（1.2）](chapters/01-system-design-guide-methodology.md#design-domain-facts) → [表的职责（4.1）](chapters/04-data-modeling-evolution.md#table-types)和[商品版本与快照发布（4.3）](chapters/04-data-modeling-evolution.md#product-publication) → [幂等身份（5.2）](chapters/05-inventory-system-reliable-write-invariants.md#521-三张表和稳定业务身份)和[事务裁决（5.2）](chapters/05-inventory-system-reliable-write-invariants.md#inventory-mysql-baseline)阅读，再进入跨域协调。最低阅读任务是标出一笔下单的权威记录、受理与成功的区别，以及超时之后的查询身份；不必先读完所有选型表。若还不能解释事务提交和唯一约束，应先补充数据库基础。

面试准备可按[设计案例与验证（1.4）](chapters/01-system-design-guide-methodology.md#14-多渠道订单案例验证与持续演进) → [库存实现与恢复（5.5）](chapters/05-inventory-system-reliable-write-invariants.md#inventory-implementation)和[订单恢复案例（6.5）](chapters/06-order-system-cross-domain-transaction-orchestration.md#65-最终案例的实现恢复与扩展) → [秒杀链路与故障恢复（14.6）](chapters/14-high-concurrency-hotspot-governance.md#seckill-verification)练习。先在纸上写出假设、候选方案和失败分支，再对照案例中的状态、责任与证据；至少要说明一项主动牺牲的能力及重新评审条件。归档题库继续作为历史材料保存，不进入本路线。

## 使用方法与参考入口

```mermaid
flowchart LR
 A[明确事实所有者] --> B[检查合法迁移]
 B --> C[推演正常与失败]
 C --> D[核对恢复证据]
 D --> E[验证取舍并复议]
```

阅读每章时尝试回答：成功代表哪项事实、谁能改变它、未知结果如何查询、修复是否可能重复、如何验证不变量。术语见[附录 A](appendix/glossary.md)，来源与版本手册见[附录 B](appendix/references.md)，构建与维护见[附录 C](appendix/tooling.md)。归档题库不属于活动书稿。
