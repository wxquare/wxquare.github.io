# 可靠系统设计与电商架构

[前言与使用说明](README.md)

---

# 第一部分：系统设计方法论

- [第 1 章 系统设计与架构：从业务问题到工程决策](part01/01-system-design-guide-methodology.md)
- [第 2 章 编码、重构与 Code Review：让架构意图落到代码](part01/02-coding-principles-design-patterns.md)
- [第 3 章 生产系统治理：可靠性保障、韧性设计与持续演进](part01/03-production-resilience-safeguards.md)
- [第 4 章 数据建模与演进：字段归属、版本快照与兼容迁移](part01/04-data-modeling-evolution.md)
- [第 5 章 库存系统设计：并发预占、流水记账与库存准确性](part01/05-reliable-write-invariants.md)
- [第 6 章 跨域事务与副作用协调：部分成功、结果未知与补偿收敛](part01/06-cross-domain-transaction-orchestration.md)
- [第 7 章 长生命周期业务流程：状态迁移、持久化等待与规则演进](part01/07-long-lifecycle-business-process.md)
- [第 8 章 任务调度与可靠执行：条件领取、租约隔离与检查点恢复](part01/08-task-scheduling-reliable-execution.md)
- [第 9 章 商品详情缓存系统设计：从多级缓存到热点保护与一致性控制](part01/09-product-detail-cache-system.md)
- [第 10 章 搜索系统设计：从更新可见到查询优化与索引重建](part01/10-data-flow-complex-read.md)
- [第 11 章 准实时统计系统设计：从电商销量榜单到广告画像](part01/11-near-real-time-statistics.md)
- [第 12 章 秒杀系统设计：从网关限流到排队削峰与受控创单](part01/12-high-concurrency-hotspot-governance.md)
- [第 13 章 配置管理：从内容版本到受控生效与可靠恢复](part01/13-configuration-management.md)
- [第 14 章 安全与访问控制：身份认证、授权裁决与资源隔离](part01/14-security-access-control-resource-isolation.md)

---

# 第二部分：电商系统设计实战

- [第 15 章 电商系统全景：领域边界、事实归属与核心链路](part02/15-ecommerce-overview.md)
- [第 16 章 商品中心与供给治理：多源建模、审核发布与生命周期](part02/16-product-center-supply-governance.md)
- [第 17 章 营销与计价系统：权益约束、价格承诺与资损控制](part02/17-marketing-pricing-system.md)
- [第 18 章 商品发现与交易准备：搜索、详情、购物车与结算](part02/18-ecommerce-discovery-checkout.md)
- [第 19 章 订单与履约全生命周期：创单、支付、交付与售后](part02/19-ecommerce-order-fulfillment.md)

---

# 附录

- [附录 A 术语表](appendix/glossary.md)
- [附录 B 参考文献与外链](appendix/references.md)
- [附录 C 工具与构建说明](appendix/tooling.md)
