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
 C --> K[商品详情缓存 9]
 K --> D[搜索与在线计算 10 至 11]
 D --> J[秒杀系统设计 12]
 J --> H[配置管理与受控发布 13]
 H --> I[安全与访问控制 14]
 I --> E[电商全景与供给 15 至 16]
 E --> F[营销与计价 17]
 F --> G[发现结算与订单履约 18 至 19]
```

| 章节 | 阅读目标 |
|---|---|
| [第 1 章 系统设计与架构：从业务问题到工程决策](part01/01-system-design-guide-methodology.md) | 从问题和约束形成可评审的工程决策 |
| [第 2 章 编码、重构与 Code Review：让架构意图落到代码](part01/02-coding-principles-design-patterns.md) | 让职责、依赖、事务与评审进入代码 |
| [第 3 章 生产系统治理：可靠性保障、韧性设计与持续演进](part01/03-production-resilience-safeguards.md) | 建立可靠性、故障响应和持续演进闭环 |
| [第 4 章 数据建模与演进：字段归属、版本快照与兼容迁移](part01/04-data-modeling-evolution.md) | 定义身份、字段归属、快照与兼容迁移 |
| [第 5 章 库存系统设计：并发预占、流水记账与库存准确性](part01/05-reliable-write-invariants.md) | 以库存贯通可靠写入、容量选型、架构演进与实现恢复 |
| [第 6 章 跨域事务与副作用协调：部分成功、结果未知与补偿收敛](part01/06-cross-domain-transaction-orchestration.md) | 协调跨域部分成功、未知结果和补偿责任 |
| [第 7 章 长生命周期业务流程：状态迁移、持久化等待与规则演进](part01/07-long-lifecycle-business-process.md) | 管理业务轮次、持久等待、人工节点和定义演进 |
| [第 8 章 任务调度与可靠执行：条件领取、租约隔离与检查点恢复](part01/08-task-scheduling-reliable-execution.md) | 实现条件领取、租约隔离、检查点和结果交付 |
| [第 9 章 商品详情缓存系统设计：从多级缓存到热点保护与一致性控制](part01/09-product-detail-cache-system.md) | 以商品详情贯通多级缓存、热点保护、更新传播与故障恢复 |
| [第 10 章 搜索系统设计：从更新可见到查询优化与索引重建](part01/10-data-flow-complex-read.md) | 贯通事实传播、投影、在线查询与受控重建 |
| [第 11 章 准实时统计系统设计：从电商销量榜单到广告画像](part01/11-near-real-time-statistics.md) | 理解销量排名、多窗口计算、在线查询与可靠恢复 |
| [第 12 章 秒杀系统设计：从网关限流到排队削峰与受控创单](part01/12-high-concurrency-hotspot-governance.md) | 以秒杀案例贯通网关限流、热点治理、可靠排队与受控创单 |
| [第 13 章 配置管理：从内容版本到受控生效与可靠恢复](part01/13-configuration-management.md) | 区分配置内容、生产目标与应用证据，理解受控发布和可靠恢复 |
| [第 14 章 安全与访问控制：身份认证、授权裁决与资源隔离](part01/14-security-access-control-resource-isolation.md) | 建立主体、裁决与隔离边界，验证权限撤销和异步导出 |
| [第 15 章 电商系统全景：领域边界、事实归属与核心链路](part02/15-ecommerce-overview.md) | 识别电商领域、事实归属与依赖 |
| [第 16 章 商品中心与供给治理：多源建模、审核发布与生命周期](part02/16-product-center-supply-governance.md) | 组织多源供给、审核发布和下线治理 |
| [第 17 章 营销与计价系统：权益约束、价格承诺与资损控制](part02/17-marketing-pricing-system.md) | 协调权益、计价、价格承诺与部分退款 |
| [第 18 章 商品发现与交易准备：搜索、详情、购物车与结算](part02/18-ecommerce-discovery-checkout.md) | 把展示与购买意愿转换成有期限的结算凭证 |
| [第 19 章 订单与履约全生命周期：创单、支付、交付与售后](part02/19-ecommerce-order-fulfillment.md) | 保存交易合同并推进支付、交付和售后闭环 |

历史库存专章已合并到第 5 章；新增商品详情缓存章后，活动章节连续编号为第 1–19 章，第 16 章现为商品中心与供给治理。

## 阅读路线

```mermaid
flowchart LR
 A[设计入口 1] --> B[数据与写入 4 至 6]
 B --> H[访问控制与隔离 14]
 H --> C[领域实战 15 至 19]
 D[生产治理 3] --> E[流程任务 7 至 8]
 E --> F[缓存、数据与容量治理 9 至 12]
 F --> G[配置管理与受控发布 13]
 G --> H
```

顺序阅读可从第一部分进入第二部分。处理库存或资金问题时，先读可靠写入与跨域协调，再对照库存、营销和订单案例；处理异步工作时，先区分业务流程与任务执行；处理跨租户、客服代操作或报表导出时，先读第 14 章，明确主体、数据范围与撤销边界；处理搜索与热点时，先明确展示与承诺边界。

后端工程师可按[本地事务（5.2）](part01/05-reliable-write-invariants.md#inventory-mysql-baseline) → [未知结果与补偿（6.3）](part01/06-cross-domain-transaction-orchestration.md#63-未知结果补偿前提与并发收敛) → [订单与支付裁决（19.2）](part02/19-ecommerce-order-fulfillment.md#162-创单资源交接与支付裁决)阅读，逐层扩大事实边界。用同一笔超时请求检验：每一层留下什么记录，下一位处理者凭什么继续，以及何时允许释放资源。

技术负责人可按[设计决策与评审（1.3）](part01/01-system-design-guide-methodology.md#13-决策文档架构表达与方案评审) → [可靠性目标与预算（3.1）](part01/03-production-resilience-safeguards.md#31-可靠性目标预算与容量约束) → [部署演进（15.5）](part02/15-ecommerce-overview.md#115-部署演进与评审路线)阅读，再根据当前风险进入[发布与迁移（4.3）](part01/04-data-modeling-evolution.md#43-发布快照兼容演进与数据迁移)、[流程守卫与等待（7.2）](part01/07-long-lifecycle-business-process.md#72-迁移守卫持久等待与人工节点)、[租约与检查点（8.2）](part01/08-task-scheduling-reliable-execution.md#82-租约权限分片恢复与检查点证据)或[架构演进与隔离（12.1.5）](part01/12-high-concurrency-hotspot-governance.md#seckill-evolution)。评审时选一项已接受风险，核对观测证据和重新决策条件。

新人入门可按[设计问题与约束（1.1）](part01/01-system-design-guide-methodology.md#11-问题约束与容量预算) → [权威事实与契约（15.2）](part02/15-ecommerce-overview.md#112-权威事实与跨域契约) → [身份、字段与版本（4.1）](part01/04-data-modeling-evolution.md#41-身份字段主导权与版本模型)和[快照发布（4.3）](part01/04-data-modeling-evolution.md#43-发布快照兼容演进与数据迁移) → [幂等身份（5.2）](part01/05-reliable-write-invariants.md#521-三张表和稳定业务身份)和[事务裁决（5.2）](part01/05-reliable-write-invariants.md#inventory-mysql-baseline)阅读，再进入跨域协调。最低阅读任务是标出一笔下单的权威记录、受理与成功的区别，以及超时之后的查询身份；不必先读完所有选型表。若还不能解释事务提交和唯一约束，应先补充数据库基础。

面试准备可按[设计案例与验证（1.4）](part01/01-system-design-guide-methodology.md#14-多渠道订单案例验证与持续演进) → [库存实现与恢复（5.5）](part01/05-reliable-write-invariants.md#inventory-implementation)和[跨域失败案例（6.4）](part01/06-cross-domain-transaction-orchestration.md#64-完整案例创单异常与责任交接) → [秒杀链路与故障恢复（12.6）](part01/12-high-concurrency-hotspot-governance.md#seckill-verification) → [订单恢复案例（19.4）](part02/19-ecommerce-order-fulfillment.md#164-完整案例故障恢复与对账)练习。先在纸上写出假设、候选方案和失败分支，再对照案例中的状态、责任与证据；至少要说明一项主动牺牲的能力及重新评审条件。归档题库继续作为历史材料保存，不进入本路线。

## 使用方法与参考入口

```mermaid
flowchart LR
 A[明确事实所有者] --> B[检查合法迁移]
 B --> C[推演正常与失败]
 C --> D[核对恢复证据]
 D --> E[验证取舍并复议]
```

阅读每章时尝试回答：成功代表哪项事实、谁能改变它、未知结果如何查询、修复是否可能重复、如何验证不变量。术语见[附录 A](appendix/glossary.md)，来源与版本手册见[附录 B](appendix/references.md)，构建与维护见[附录 C](appendix/tooling.md)。归档题库不属于活动书稿。
