# 可靠系统设计与电商架构

[前言与使用说明](README.md)

---

# 第一部分：系统设计方法论

- [第 1 章 系统设计与架构：建模、决策与演进](part01/01-system-design-guide-methodology.md)
- [第 2 章 编码、重构与 Code Review：让架构意图落到代码](part01/02-coding-principles-design-patterns.md)
- [第 3 章 生产系统治理：可靠性保障、韧性设计与持续演进](part01/03-production-resilience-safeguards.md)
- [第 4 章 常用数据建模：表的职责、结构选择与案例组合](part01/04-data-modeling-evolution.md)
- [第 5 章 库存系统设计：并发预占、流水记账与库存准确性](part01/05-inventory-system-reliable-write-invariants.md)
- [第 6 章 订单系统设计：从跨域协作到订单状态收敛](part01/06-order-system-cross-domain-transaction-orchestration.md)
- [第 7 章 长生命周期业务流程：状态迁移、持久化等待与规则演进](part01/07-long-lifecycle-business-process.md)
- [第 8 章 任务调度与可靠执行：条件领取、租约隔离与检查点恢复](part01/08-task-scheduling-reliable-execution.md)
- [第 9 章 可靠异步处理：通用方法与三个业务案例](part01/09-reliable-async-processing.md)
- [第 10 章 商品详情缓存系统设计：从多级缓存到热点保护与一致性控制](part01/10-product-detail-cache-system.md)
- [第 11 章 短链接系统设计：唯一身份、海量映射与可控跳转](part01/11-short-link-system-design.md)
- [第 12 章 搜索系统设计：从更新可见到查询优化与索引重建](part01/12-data-flow-complex-read.md)
- [第 13 章 准实时统计系统设计：销量榜、广告指标与海量行为处理](part01/13-near-real-time-statistics.md)
- [第 14 章 秒杀系统设计：从网关限流到排队削峰与受控创单](part01/14-high-concurrency-hotspot-governance.md)
- [第 15 章 配置管理：从内容版本到受控生效与可靠恢复](part01/15-configuration-management.md)
- [第 16 章 安全与访问控制：身份认证、授权裁决与资源隔离](part01/16-security-access-control-resource-isolation.md)
- [第 17 章 Feed 流系统设计：推拉混合、连续分页与权限收敛](part01/17-feed-timeline-system.md)
- [第 18 章 即时通讯系统设计：弱网、多端与万人群下的消息可靠性](part01/18-instant-messaging-system-design.md)

---

# 第二部分：电商系统设计实战

- [第 19 章 营销与计价系统：权益约束、价格承诺与资损控制](part02/19-marketing-pricing-system.md)
- [第 20 章 商品发现与交易准备：搜索、详情、购物车与结算](part02/20-ecommerce-discovery-checkout.md)

---

# 附录

- [附录 A 术语表](appendix/glossary.md)
- [附录 B 参考文献与外链](appendix/references.md)
- [附录 C 工具与构建说明](appendix/tooling.md)
