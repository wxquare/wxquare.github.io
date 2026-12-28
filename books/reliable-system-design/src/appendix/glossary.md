# 附录 A：术语表

本附录汇总全书高频术语，便于读者在阅读方法论、可靠性和电商实战章节时统一语义。

## 架构与建模

| 术语 | 英文 | 说明 | 首次出现章 |
| --- | --- | --- | --- |
| 系统设计 | System design | 围绕业务目标、容量、数据、边界、依赖、失败处理和演进路径做出的整体工程设计。 | [第 1 章](../chapters/01-system-design-guide-methodology.md) |
| 架构 | Architecture | 系统中最难回退的一组关键决策，包括职责边界、数据事实、集成方式、部署形态和治理机制。 | [第 1 章](../chapters/01-system-design-guide-methodology.md) |
| 限界上下文（Bounded Context） | Bounded context | DDD 中承载统一语言和模型边界的业务语义范围。上下文之间通过显式契约协作。 | [第 1 章](../chapters/01-system-design-guide-methodology.md) |
| 通用语言（Ubiquitous Language） | Ubiquitous language | 业务、产品、研发、测试和运营共同使用的一组稳定术语，用来减少沟通偏差。 | [第 1 章](../chapters/01-system-design-guide-methodology.md) |
| 聚合（Aggregate） | Aggregate | DDD 战术设计中的一致性边界，聚合内部维护不变量，聚合之间通过 ID、事件或服务协作。 | [第 1 章](../chapters/01-system-design-guide-methodology.md) |
| 防腐层（ACL） | Anti-corruption layer | 隔离外部系统、旧系统或第三方模型的转换层，避免外部语义污染核心领域模型。 | [第 1 章](../chapters/01-system-design-guide-methodology.md) |
| CQRS | Command Query Responsibility Segregation | 命令查询职责分离。写模型关注一致性和状态变更，读模型关注查询效率和展示体验。 | [第 1 章](../chapters/01-system-design-guide-methodology.md) |
| ADR | Architecture Decision Record | Architecture Decision Record，架构决策记录，用于记录关键取舍、备选方案和后续影响。 | [第 1 章](../chapters/01-system-design-guide-methodology.md) |

## 数据与一致性

| 术语 | 英文 | 说明 | 首次出现章 |
| --- | --- | --- | --- |
| 用户收件箱 | User inbox | 按读者预计算的帖子候选索引，只保存指针；删除与权限仍在读取时检查。 | [第 17 章](../chapters/17-feed-timeline-system.md) |
| 作者时间线 | Author timeline | 按作者组织的有序帖子索引，支持主页、读扩散与收件箱重建。 | [第 17 章](../chapters/17-feed-timeline-system.md) |
| Feed 候选快照 | Feed candidate snapshot | 固定一次浏览会话的候选身份和顺序，不冻结权限，也不自动证明迟到内容已经收齐。 | [第 17 章](../chapters/17-feed-timeline-system.md) |
| 会话账本 | Conversation ledger | 按会话保存消息、序号、幂等结果与待投递事件的权威记录；网关、推送和候选缓存不是事实来源。 | [第 18 章](../chapters/18-instant-messaging-system-design.md) |
| 会话序号 | Conversation sequence | 单个会话内由服务端提交顺序决定的排序键；用于排序、游标和补拉，不承诺跨会话全局顺序。 | [第 18 章](../chapters/18-instant-messaging-system-design.md) |
| 设备同步游标 | Device sync cursor | 某设备在某会话已持久保存或合法覆盖的位置；与用户已读水位分开，不能由另一台设备直接推进。 | [第 18 章](../chapters/18-instant-messaging-system-design.md) |
| 用户已读水位 | User read watermark | 用户在某会话已读到的位置，可跨端清未读，但不能代替设备本地消息补齐。 | [第 18 章](../chapters/18-instant-messaging-system-design.md) |
| 群可见区间 | Group visibility interval | 成员在群会话中可见的消息范围，由入群、退群和当前权限裁决共同约束。 | [第 18 章](../chapters/18-instant-messaging-system-design.md) |
| 投递放大 | Delivery amplification | 一条消息对应多个在线设备或接收者时，网络下行、Push 和回执成本随目标数增长。 | [第 18 章](../chapters/18-instant-messaging-system-design.md) |
| SSOT | Single Source of Truth | Single Source of Truth，权威数据源。系统设计中必须明确每类事实由谁负责。 | [第 1 章](../chapters/01-system-design-guide-methodology.md) |
| 最终一致性 | Eventual consistency | 允许暂时差异；在更新停止、传播和恢复条件满足后，相关副本或派生视图最终收敛。该语义本身不承诺固定时间内收敛。[[1]](#ref-1) | [第 3 章](../chapters/03-production-resilience-safeguards.md) |
| 有界陈旧读 | Bounded staleness | 在额外机制和前提下，将读取结果相对权威事实的滞后限制在约定范围内；不能由最终一致性这一名称直接推出。 | 见本附录概念对照 |
| 数据新鲜度 SLO | Freshness SLO | 衡量数据在目标窗口内更新到位的比例。新鲜度未达目标时，按预算消耗速度和用户影响决定告警与恢复升级，不表示系统已自动一致。 | 见本附录概念对照 |
| 幂等 | Idempotency | 同一业务请求重复执行多次，最终业务结果保持一致。支付、库存、消息消费和补偿任务必须重点设计。 | [第 1 章](../chapters/01-system-design-guide-methodology.md) |
| Outbox | Transactional outbox | 与本地业务事实同事务提交的待发事件记录；发布可恢复但仍可能重复。 | [第 9 章](../chapters/09-reliable-async-processing.md#async-outbox) |
| 消费处理凭证 | Inbox / processed messages | 消费者与本地业务效果同事务保存的去重凭证；不同于 Feed 用户收件箱，不覆盖外部短信 RPC。 | [第 9 章](../chapters/09-reliable-async-processing.md#async-inbox) |
| Saga | Saga | 长事务拆分为多个本地事务，为失败时需要撤销影响的已提交步骤定义业务补偿；不可逆步骤需单独安排后续恢复，常用于订单、库存、营销和支付协作。 | [第 1 章](../chapters/01-system-design-guide-methodology.md) |
| 对账 | Reconciliation | 比较两个或多个系统中的事实口径，发现差异并推动补偿、人工处理或风险拦截。 | [第 1 章](../chapters/01-system-design-guide-methodology.md) |
| 补偿 | Compensation | 通过新的业务动作抵消或修正已完成步骤的影响，例如释放已预占的库存。补偿本身可能失败，恢复后也未必回到原有状态。 | [第 1 章](../chapters/01-system-design-guide-methodology.md) |
| DLQ | Dead Letter Queue | Dead Letter Queue，死信队列。承载无法继续自动处理的失败消息，并进入可观测、可重放、可审计的恢复流程。 | [第 3 章](../chapters/03-production-resilience-safeguards.md) |

## 可靠性与治理

| 术语 | 英文 | 说明 | 首次出现章 |
| --- | --- | --- | --- |
| SLI | Service Level Indicator | Service Level Indicator，服务水平指标，例如成功率、P99 延迟、消息积压时间。 | [第 3 章](../chapters/03-production-resilience-safeguards.md) |
| SLO | Service Level Objective | Service Level Objective，服务水平目标，用来约束系统在一段时间内应达到的可靠性水平。 | [第 1 章](../chapters/01-system-design-guide-methodology.md) |
| SLA | Service Level Agreement | 服务提供方与使用方约定的服务水平协议，列明服务目标及未达标时的后果。 | [第 3 章](../chapters/03-production-resilience-safeguards.md) |
| 错误预算 | Error budget | SLO 允许的失败空间，用于平衡稳定性和发布速度。 | [第 3 章](../chapters/03-production-resilience-safeguards.md) |
| RTO | Recovery Time Objective | 恢复时间目标。自服务中断至服务恢复，组织可接受的最长时间。[[2]](#ref-2) | [第 3 章](../chapters/03-production-resilience-safeguards.md) |
| RPO | Recovery Point Objective | 恢复点目标。自最后一个可恢复的数据时点至服务中断，组织可接受的最长时间间隔。[[2]](#ref-2) | [第 3 章](../chapters/03-production-resilience-safeguards.md) |
| 限流 | Rate limiting | 控制入口或内部调用流量，防止系统被超过承载能力的请求打穿。 | [第 1 章](../chapters/01-system-design-guide-methodology.md) |
| 熔断 | Circuit breaker | 当下游持续异常时快速失败，保护调用方资源并避免故障扩散。 | [第 1 章](../chapters/01-system-design-guide-methodology.md) |
| 降级 | Graceful degradation | 在非核心能力异常时牺牲部分体验，优先保护核心业务成功率。 | [第 1 章](../chapters/01-system-design-guide-methodology.md) |
| 舱壁隔离 | Bulkhead isolation | 将线程池、连接池、队列或部署单元隔离，避免一个依赖拖垮整个系统。 | [第 3 章](../chapters/03-production-resilience-safeguards.md) |

| 认证 | Authentication | 验证请求主体身份及认证事件，不能直接推出资源访问许可。 | [第 16 章](../chapters/16-security-access-control-resource-isolation.md) |
| 授权 | Authorization | 根据主体、动作、资源、条件和当前权威事实裁决访问，并落实范围及义务。 | [第 16 章](../chapters/16-security-access-control-resource-isolation.md) |
| 策略决策点 | Policy Decision Point (PDP) | 评估策略与事实并返回裁决；其一致性与数据新鲜度需显式约定。 | [第 16 章](../chapters/16-security-access-control-resource-isolation.md) |
| 策略执行点 | Policy Enforcement Point (PEP) | 在资源访问路径落实裁决、数据范围与字段义务；不能只在界面检查。 | [第 16 章](../chapters/16-security-access-control-resource-isolation.md) |
| 属性访问控制 | Attribute-Based Access Control (ABAC) | 按主体、资源、动作和环境属性求值；属性来源及更新责任属于模型的一部分。 | [第 16 章](../chapters/16-security-access-control-resource-isolation.md) |
| 关系访问控制 | Relationship-Based Access Control (ReBAC) | 依据主体与对象之间的关系及继承路径求值；关系传播不等于业务数据事务。 | [第 16 章](../chapters/16-security-access-control-resource-isolation.md) |
| 工作负载身份 | Workload identity | 给运行中的服务或任务实例提供可验证身份；不替代用户委托授权。 | [第 16 章](../chapters/16-security-access-control-resource-isolation.md) |
| 权限撤销窗口 | Revocation window | 从权威撤销受理到各执行点阻止后续受保护动作的时间边界；不代表可追回已下载字节。 | [第 16 章](../chapters/16-security-access-control-resource-isolation.md) |
| 行级安全 | Row-Level Security (RLS) | 数据库行访问策略；需同时检查角色绕过、连接上下文和操作范围。 | [第 16 章](../chapters/16-security-access-control-resource-isolation.md) |
| 安全隔离 | Security isolation | 阻止未经许可的跨边界访问；与容量配额和故障舱壁的验证目标不同。 | [第 16 章](../chapters/16-security-access-control-resource-isolation.md) |

## 电商核心概念

| 术语 | 英文 | 说明 | 首次出现章 |
| --- | --- | --- | --- |
| SPU | Standard Product Unit | Standard Product Unit，标准商品单元，表达一组共同商品属性。 | [第 4 章](../chapters/04-data-modeling-evolution.md) |
| SKU | Stock Keeping Unit | Stock Keeping Unit，库存计量单元，通常对应可售规格、库存和价格粒度。 | [第 1 章](../chapters/01-system-design-guide-methodology.md) |
| Offer | Offer | 面向售卖的承诺，通常组合商品、价格、渠道、库存、履约和售后规则。 | [第 4 章](../chapters/04-data-modeling-evolution.md) |
| 商品快照 | Product snapshot | 下单时保存的商品关键事实，用于历史订单解释、纠纷处理、退款和对账。 | [第 4 章](../chapters/04-data-modeling-evolution.md) |
| 可售量 | Available-to-promise quantity | 当前可对外承诺售卖的数量，通常由库存事实、预占、冻结、渠道和安全库存共同决定。 | [第 2 章](../chapters/02-coding-principles-design-patterns.md) |
| 预占 | Reservation | 在订单或结算阶段临时锁定库存、权益或资源，后续根据支付和订单结果确认或释放。 | [第 1 章](../chapters/01-system-design-guide-methodology.md) |
| 计价 | Pricing | 将基础价、营销、会员权益、运费、税费和抵扣合成为可解释、可追溯的应付金额。 | [第 2 章](../chapters/02-coding-principles-design-patterns.md) |
| 资损 | Asset loss | 因系统设计、实现、配置、运营或外部依赖问题导致平台、商家、用户或资金方产生资产损失。 | [第 2 章](../chapters/02-coding-principles-design-patterns.md) |
| 供给治理 | Supply governance | 围绕商品创建、导入、审核、发布、同步、补偿、审计和质量巡检建立的运营侧治理能力。 | [第 1 章](../chapters/01-system-design-guide-methodology.md) |
| 供应商同步 | Supplier synchronization | 将外部供应商的资源、价格、库存、上下架和履约状态转化为平台可治理数据的链路。 | [第 3 章](../chapters/03-production-resilience-safeguards.md) |

本书要求最终一致的业务实现额外定义收敛目标、测量窗口、滞后告警、查询和修复责任，以及超时后的人工接管。业务流程可以收敛到成功、失败、取消或人工处理终态，不能把“最终一致”解释成每笔交易最终一定成功。具体时限属于业务目标或额外保证，不属于该术语无条件承诺的能力。


## 写入、流程与执行的概念与协议

<a id="写入流程与执行中的易混概念"></a>
### 概念边界对照

下表只解释书中已经使用的契约。概念入口便于回查相关术语，主讲位置用于查找完整协议及反例。术语的名称不能替代协议前提，例如“租约”不自动隔离旧执行者，“快照”不自动意味着可重现所有外部事实。

| 术语 | 英文 | 边界与易混点 | 概念入口 | 主讲位置 |
| --- | --- | --- | --- | --- |
| 业务不变量 | Business invariant | 任何允许提交的状态都必须满足的约束；不是事后监控指标。 | [第 2 章](../chapters/02-coding-principles-design-patterns.md) | [第 5 章](../chapters/05-inventory-system-reliable-write-invariants.md) |
| 权威事实 | Authoritative fact | 指定所有者按契约提交的业务记录；缓存和搜索命中不构成同等证明。 | [第 1 章](../chapters/01-system-design-guide-methodology.md) | [第 4 章](../chapters/04-data-modeling-evolution.md) |
| 幂等作用域 | Idempotency scope | 在租户、动作和业务身份内判重；相同键不同载荷应报告冲突。 | [第 1 章](../chapters/01-system-design-guide-methodology.md) | [第 5 章](../chapters/05-inventory-system-reliable-write-invariants.md) |
| 参数指纹 | Payload fingerprint | 对规范化业务输入的摘要；帮助识别同键异义，不证明请求已经完成。 | [第 4 章](../chapters/04-data-modeling-evolution.md) | [第 5 章](../chapters/05-inventory-system-reliable-write-invariants.md) |
| 结果未知 | Unknown outcome | 调用方不能证明对端成功或失败；超时、断连均可能导致，须沿原身份查询。 | [第 1 章](../chapters/01-system-design-guide-methodology.md) | [第 6 章](../chapters/06-order-system-cross-domain-transaction-orchestration.md) |
| 持久化意图 | Durable intent | 在远程副作用前保存的操作身份和恢复入口；记录存在不代表远程动作已完成。 | [第 19 章](../chapters/19-marketing-pricing-system.md) | [第 6 章](../chapters/06-order-system-cross-domain-transaction-orchestration.md) |
| 受理结果 | Acceptance result | 系统已可靠接管工作并承诺查询与处理；不等于订单创建或支付成功。 | [第 1 章](../chapters/01-system-design-guide-methodology.md) | [第 1 章](../chapters/01-system-design-guide-methodology.md) |
| 提交结果 | Commit outcome | 在约定事实边界内已提交的结果；不能从 HTTP 响应是否送达直接推断。 | [第 2 章](../chapters/02-coding-principles-design-patterns.md) | [第 5 章](../chapters/05-inventory-system-reliable-write-invariants.md) |
| 释放与核销 | Release / consumption | 前者撤销尚可撤销的承诺，后者完成约定消耗；退款不必然允许原样回补资源。 | [第 5 章](../chapters/05-inventory-system-reliable-write-invariants.md) | [第 5 章](../chapters/05-inventory-system-reliable-write-invariants.md) |
| 互斥分支 | Mutually exclusive outcomes | 确认与释放等竞争动作由事实所有者按状态裁决，不能各自独立记成功。 | [第 5 章](../chapters/05-inventory-system-reliable-write-invariants.md) | [第 5 章](../chapters/05-inventory-system-reliable-write-invariants.md) |
| 事务性发件箱投递器 | Outbox relay | 扫描已提交发布意图并投递；发送成功但确认丢失时可能重复发送。 | [第 9 章](../chapters/09-reliable-async-processing.md#async-methods) | [第 6 章](../chapters/06-order-system-cross-domain-transaction-orchestration.md) |
| 前向修复 | Forward repair | 保留已经发生的事实，通过新动作使业务收敛；不同于恢复旧代码或覆盖旧备份。 | [第 3 章](../chapters/03-production-resilience-safeguards.md) | [第 6 章](../chapters/06-order-system-cross-domain-transaction-orchestration.md) |
| 流程实例 | Process instance | 承载一项业务的长期推进、等待与人工节点；不同于某次执行尝试。 | [第 7 章](../chapters/07-long-lifecycle-business-process.md) | [第 7 章](../chapters/07-long-lifecycle-business-process.md) |
| 执行轮次 | Run | 某项任务的一轮受控执行，绑定输入和规则版本；重跑不能抹除原轮次的外部事实。 | [第 8 章](../chapters/08-task-scheduling-reliable-execution.md) | [第 8 章](../chapters/08-task-scheduling-reliable-execution.md) |
| 租约 | Lease | 在约定时间与世代内允许执行者推进的授权；进程暂停后仍可能携旧请求返回。 | [第 2 章](../chapters/02-coding-principles-design-patterns.md) | [第 8 章](../chapters/08-task-scheduling-reliable-execution.md) |
| 隔离令牌 | Fencing token | 目标提交边界用于拒绝旧世代写入的令牌；仅调用方自查不足以隔离在途旧请求。 | [第 8 章](../chapters/08-task-scheduling-reliable-execution.md) | [第 8 章](../chapters/08-task-scheduling-reliable-execution.md) |
| 检查点 | Checkpoint | 对已确认完成范围的持久记录；不能跳过未收敛副作用推进游标。 | [第 1 章](../chapters/01-system-design-guide-methodology.md) | [第 8 章](../chapters/08-task-scheduling-reliable-execution.md) |
| 投影 | Projection | 由权威事实派生、面向查询的数据结构；可重建不代表没有恢复成本。 | [第 1 章](../chapters/01-system-design-guide-methodology.md) | [第 12 章](../chapters/12-data-flow-complex-read.md) |
| 水位 | Watermark | 约定范围和时间口径下的处理进度；单个分区的最大位点不能代表全体完成。 | [第 1 章](../chapters/01-system-design-guide-methodology.md) | [第 12 章](../chapters/12-data-flow-complex-read.md) |
| 删除墓碑 | Tombstone | 带身份与版本的删除事实，用于阻止旧事件复活数据；保留期要覆盖重放窗口。 | [第 12 章](../chapters/12-data-flow-complex-read.md) | [第 12 章](../chapters/12-data-flow-complex-read.md) |
| 来源版本与文档修订 | Source version / document revision | 前者在来源自己的序列内比较；合成文档修订须由统一合成者裁决。 | [第 12 章](../chapters/12-data-flow-complex-read.md) | [第 12 章](../chapters/12-data-flow-complex-read.md) |
| 准入与背压 | Admission control / backpressure | 准入决定是否接管新工作，背压把处理不足反馈给上游；无界排队会把问题延后。 | [第 14 章](../chapters/14-high-concurrency-hotspot-governance.md) | [第 14 章](../chapters/14-high-concurrency-hotspot-governance.md) |
| 热点与总量 | Hot-key contention / aggregate load | 单对象串行冲突和总体容量不足需要不同措施，不能只用增加实例应对。 | [第 14 章](../chapters/14-high-concurrency-hotspot-governance.md) | [第 14 章](../chapters/14-high-concurrency-hotspot-governance.md) |
| 结算凭证 | Checkout credential | 有作用域、版本、有效期及绑定条件的交易准备结果；展示价格不具备同等承诺。 | [第 1 章](../chapters/01-system-design-guide-methodology.md) | [第 20 章](../chapters/20-ecommerce-discovery-checkout.md) |
| 支付意图与支付尝试 | Payment intent / payment attempt | 前者表示业务收款目标，后者表示一次渠道交互；未知尝试未收敛时不能任意换渠道扣款。 | [第 6 章](../chapters/06-order-system-cross-domain-transaction-orchestration.md) | [第 6 章](../chapters/06-order-system-cross-domain-transaction-orchestration.md) |
| 退款在途占款 | Pending-refund allocation | 已受理但未确证终结的退款仍占用可退额度；未知不是释放额度的依据。 | [第 6 章](../chapters/06-order-system-cross-domain-transaction-orchestration.md) | [第 6 章](../chapters/06-order-system-cross-domain-transaction-orchestration.md) |
| 报价分摊 | Price allocation | 将成交优惠按约定规则分配到订单行和单位，退款沿历史分摊解释，不能重新试算替代。 | [第 1 章](../chapters/01-system-design-guide-methodology.md) | [第 19 章](../chapters/19-marketing-pricing-system.md) |

### 跨章协议的权威位置

| 对象 | 完整协议 | 阅读时需要区分的边界 |
| --- | --- | --- |
| 交易意图、创单与绑定 | [第 6 章交易协议](../chapters/06-order-system-cross-domain-transaction-orchestration.md#transaction-contract) | 受理不等于创单，创单不等于资源绑定或可支付 |
| 预占、终结与截止 | [第 5 章可靠写入](../chapters/05-inventory-system-reliable-write-invariants.md)、[第 5 章库存](../chapters/05-inventory-system-reliable-write-invariants.md) | 资源单元、预占、券码分别有状态；重试尝试号不是业务轮次 |
| 商品发布与读模型 | [第 7 章版本化投影](../chapters/07-long-lifecycle-business-process.md#734-库存就绪与下游投影协作) | 发布内容、生命周期与库存就绪在各自来源版本内比较 |
| 调度任务与执行 | [第 8 章执行契约](../chapters/08-task-scheduling-reliable-execution.md) | Task、Run、Shard、Item 分别拥有状态，修复 Run 不重建已成功副作用 |
| 报价与退款额度 | [第 19 章计价](../chapters/19-marketing-pricing-system.md)、[第 6 章退款](../chapters/06-order-system-cross-domain-transaction-orchestration.md#1529-退款状态与逆向交易) | 报价准入有效期、订单合同金额、商品/费用退款额度分别定义 |

## 参考资料

<a id="ref-1"></a>[1] Werner Vogels，[Eventually Consistent - Revisited](https://www.allthingsdistributed.com/2008/12/eventually_consistent.html)，2008。用于最终一致性与不一致窗口的概念边界；本书的告警、修复和人工接管要求是工程推导。

<a id="ref-2"></a>[2] Amazon Web Services，[Disaster recovery (DR) objectives](https://docs.aws.amazon.com/wellarchitected/latest/reliability-pillar/disaster-recovery-dr-objectives.html)，AWS Well-Architected Framework，Reliability Pillar。用于区分恢复服务的时限和数据恢复点允许的时间间隔。
