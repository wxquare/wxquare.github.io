# 附录 B：参考文献与延伸阅读

本附录提供按主题查找的来源入口，具体断言仍以各章相邻引用及章末条目为准。固定版书籍、规范与滚动更新的产品文档分开标注；“滚动文档”不代表任意版本都具有相同语义，落地时须选择部署版本。工程案例和模式说明按原文讨论的对象引用，业务示例的阈值与状态由各章交代。

<a id="系统设计与架构方法"></a>
<a id="代码与工程实践"></a>
## 系统设计方法与工程实践

| 作者或机构、资料 | 版本或年份 | 对应章节与用途 |
| --- | --- | --- |
| Martin Kleppmann：[Turning the database inside-out with Apache Samza](https://www.confluent.io/blog/turning-the-database-inside-out-with-apache-samza/) | 作者公开演讲稿 | 第 12、17、19、20 章：从日志构建物化视图与派生读模型 |
| Eric Evans：[Domain-Driven Design](https://www.domainlanguage.com/ddd/) | 2003 | 第 1、4、16 章：领域语言与模型边界 |
| Vaughn Vernon：[Implementing Domain-Driven Design](https://www.informit.com/store/implementing-domain-driven-design-9780321834577) | 2013 | 第 4、16、19 章：聚合和实现边界 |
| Sam Newman：[Building Microservices](https://samnewman.io/books/building_microservices_2nd_edition/) | 第 2 版，2021 | 第 6、16 章：服务边界与协作成本 |
| Martin Fowler：[Patterns of Enterprise Application Architecture](https://martinfowler.com/books/eaa.html) | 2002 | 第 2、4、5 章：领域逻辑与持久化模式 |
| Martin Fowler：[Microservices](https://martinfowler.com/articles/microservices.html) | 2014 | 第 6、16 章：分布式服务的取舍 |
| Martin Fowler：[CQRS](https://martinfowler.com/bliki/CQRS.html) | 2011 | 第 12 章：命令与查询模型分离 |
| Simon Brown：[C4 model](https://c4model.com/) | 滚动维护的网站 | 第 1、16 章：不同粒度的架构表达 |
| Go Team：[Language Specification](https://go.dev/ref/spec) | 滚动规范；部署时按 Go 工具链版本核对 | 第 2 章：可见性与零值语义 |
| John Ousterhout：[A Philosophy of Software Design](https://web.stanford.edu/~ouster/cgi-bin/book.php) | 第 2 版，2021 | 第 2 章：模块深度与复杂度 |
| Google：[The Standard of Code Review](https://google.github.io/eng-practices/review/reviewer/standard.html) | 滚动维护的工程指南 | 第 2 章：评审标准与可维护性 |
| Python：[Documentation](https://docs.python.org/3/) | Python 3；页面版本随发布更新 | 附录 C：校验器与构建工具 |
| cppreference：[C++ reference](https://en.cppreference.com/w/) | 按 C++ 标准版本查看 | 第 2 章：语言机制的补充查询 |
| GNU：[Bash manual](https://www.gnu.org/software/bash/manual/) | 页面版本随发布更新 | 附录 C：命令行环境 |
| Mermaid：[Documentation](https://mermaid.js.org/intro/) | 本书随附 12.6.0；在线文档持续更新 | 附录 C：图形语法与渲染 |

## 可靠性与生产治理

| 作者或机构、资料 | 版本或年份 | 对应章节与用途 |
| --- | --- | --- |
| Google：[Site Reliability Engineering](https://sre.google/sre-book/table-of-contents/) | 2016 | 第 3、13 章：SLO、过载与故障响应 |
| John Graham-Cumming（Cloudflare）：[Details of the Cloudflare outage on July 2, 2019](https://blog.cloudflare.com/details-of-the-cloudflare-outage-on-july-2-2019/) | 2019 年 7 月 12 日 | 第 3 章：7 月 2 日全球代理中断、控制面依赖与防护恢复 |
| Google：[The Site Reliability Workbook](https://sre.google/workbook/table-of-contents/) | 2018 | 第 3 章：可靠性治理实践 |
| AWS：[Reliability Pillar](https://docs.aws.amazon.com/wellarchitected/latest/reliability-pillar/welcome.html) | 滚动文档 | 第 3、16 章：可靠性评审与责任边界 |
| OpenTelemetry：[Documentation](https://opentelemetry.io/docs/) | 滚动文档；按 SDK/协议版本核对 | 第 3、8 章：指标、日志与追踪关联 |
| Prometheus：[Overview](https://prometheus.io/docs/introduction/overview/) | 滚动文档 | 第 3 章：指标采集与查询 |
| Grafana Labs：[Documentation](https://grafana.com/docs/) | 按产品选择文档版本 | 第 3 章：可视化与告警 |

| Saltzer、Schroeder：[The Protection of Information in Computer Systems](https://web.mit.edu/Saltzer/www/publications/protection/) | 1975 | 第 16 章：完整中介、默认拒绝、最小权限 |
| NIST：[Digital Identity Guidelines](https://pages.nist.gov/800-63-4/)、[ABAC 指南](https://csrc.nist.gov/pubs/sp/800/162/upd2/final) | SP 800-63 Revision 4（2025）；SP 800-162（2014，2019 更新） | 第 16 章：认证保证级别、属性来源和授权条件 |
| IETF：[OAuth 2.0 Security BCP](https://www.rfc-editor.org/rfc/rfc9700.html)、[Token Exchange](https://www.rfc-editor.org/rfc/rfc8693.html) | RFC 9700（2025）；RFC 8693（2020） | 第 16 章：令牌边界与委托主体 |
| Pang 等：[Zanzibar](https://www.usenix.org/conference/atc19/presentation/pang) | USENIX ATC 2019 | 第 16 章：关系授权与因果一致性；不作为本书案例的性能承诺 |
| PostgreSQL：[Row Security Policies](https://www.postgresql.org/docs/17/ddl-rowsecurity.html)、Kubernetes：[多租户](https://kubernetes.io/zh-cn/docs/concepts/security/multi-tenancy/) | PostgreSQL 17；Kubernetes 中文滚动文档 | 第 16 章：行级策略、连接上下文与 namespace 隔离边界 |
| Open Policy Agent：[Decision Logs](https://www.openpolicyagent.org/docs/management-decision-logs) | 滚动文档；2026-12-16 回读 | 第 16 章：决策日志、脱敏与丢弃语义 |

## 数据模型与基础设施

| 作者或机构、资料 | 版本或年份 | 对应章节与用途 |
| --- | --- | --- |
| Zhou 等：[FoundationDB](https://www.foundationdb.org/files/fdb-paper.pdf) | SIGMOD 2021；2026-12-28 回读摘要与引言 | 第 11 章：KV 与事务可以共存，具体事务范围需逐项核对 |
| IETF：[URI 语法](https://www.rfc-editor.org/rfc/rfc3986.html)、[HTTP 语义](https://www.rfc-editor.org/rfc/rfc9110.html)、[HTTP 缓存](https://www.rfc-editor.org/rfc/rfc9111.html) | RFC 3986（2005）、9110/9111（2022）；2026-12-28 回读相关小节 | 第 11 章：URL 规范化、重定向及缓存控制；完整核验范围见章末 |
| 照东：[Leaf——美团点评分布式ID生成系统](https://tech.meituan.com/2017/04/21/mt-leaf.html) | 2017-04-21；2026-12-28 回读号段与双 buffer | 第 11 章：批量号段与提前续领；不沿用来源性能数字 |
| [短链接章节来源入口](../chapters/11-short-link-system-design.md#116-参考资料) | 2026-12-28 回读；Kafka 固定为 4.1，其余滚动资料按章末说明 | 第 11 章：幂等 API、具体事务边界、URL 校验、控制传播与统计语义 |
| [即时通讯章节来源入口](../chapters/18-instant-messaging-system-design.md#186-参考资料) | 2026-12-28 回读；协议规范与滚动文档按章末版本 | 第 18 章：消息身份、确认时点、多端同步、群扩散与故障恢复 |
| Oracle：[InnoDB 锁定读](https://dev.mysql.com/doc/refman/8.4/en/innodb-locking-reads.html)、[事务隔离级别](https://dev.mysql.com/doc/refman/8.0/en/innodb-transaction-isolation-levels.html) | 锁定读取 8.4 §17.7.2.4；计价讨论的隔离级别取 8.0 §17.7.2.1 | 第 4、5、17–19、21 章：事务内的可见性、行锁与重试边界 |
| OpenAPI Initiative：[OpenAPI Specification](https://spec.openapis.org/oas/v3.1.0.html) | 3.1.0 固定版本 | 第 4 章：接口 Schema 和兼容契约 |
| JSON Schema Organization：[Specification](https://json-schema.org/specification) | 第 4 章使用 Draft 2020-12 | 第 4、17 章：扩展字段结构约束 |
| Redis：[Documentation](https://redis.io/docs/latest/) | 滚动文档；Lua 故障复现环境为 Redis 7.0.8 | 第 5、13、19 章：脚本隔离、计数器和热点边界 |
| Apache Kafka：[Design](https://kafka.apache.org/40/design/design/) | 4.0 固定版本 | 第 4、6、12 章：复制日志与传播语义 |
| Elastic：[Documentation](https://www.elastic.co/docs) | 按产品选择文档版本 | 第 12、20 章：索引与查询投影 |
| Kubernetes：[Documentation](https://kubernetes.io/docs/home/) | 按集群版本选择文档 | 第 3 章：部署、隔离与恢复 |
| Docker：[Documentation](https://docs.docker.com/) | 按 Engine/工具版本核对 | 第 3 章：容器运行与部署环境 |

## 分布式协调与一致性

[可靠异步处理的来源与三个案例](../chapters/09-reliable-async-processing.md#async-references)统一说明 Outbox / Inbox、本地事务、外部交付和容量恢复的引用范围；具体断言仍以第 9 章的相邻引用为准。

| 作者或机构、资料 | 版本或年份 | 对应章节与用途 |
| --- | --- | --- |
| Chris Richardson：[Microservices patterns](https://microservices.io/patterns/index.html) | 滚动维护的模式目录，非书籍版本 | 第 6、16 章：跨域协作模式 |
| Chris Richardson：[Saga](https://microservices.io/patterns/data/saga.html) | 滚动维护的模式说明 | 第 6、21 章：局部事务与补偿 |
| Chris Richardson：[Transactional Outbox](https://microservices.io/patterns/data/transactional-outbox.html) | 滚动维护的模式说明 | 第 6、12、17、18、19 章：事实与事件的可靠接缝 |
| Pat Helland：[Life beyond Distributed Transactions: an Apostate’s Opinion](https://www.cidrdb.org/cidr2007/papers/cidr07p15.pdf) | CIDR 2007 | 第 5、6、7 章：实体身份、活动与长期尝试 |
| Seth Gilbert、Nancy Lynch：[Brewer’s Conjecture and the Feasibility of Consistent, Available, Partition-Tolerant Web Services](https://groups.csail.mit.edu/tds/papers/Gilbert/Brewer2.pdf) | 2002 | 第 1、5 章：分区条件下的一致性与可用性 |

电商章节的商品、库存、价格和订单组合属于场景推导。领域责任、失败恢复和容量假设应结合品类与参与方契约验证，不能把本书业务抽象当成某个产品文档的直接结论。支付、退款与敏感数据规则以适用法规和渠道协议为准。

<a id="关键决策定位"></a>
## 决策、故障与案例定位

### 关键决策

本表用“章号／本地决策号或主题”定位，避免把不同章节的 ADR-01 当作同一条记录。决策全文和后续修订由对应章节维护；这里列出需要对照的候选，不另存第二份 ADR。

| 定位 | 决策与入口 | 对照的候选或取舍 |
| --- | --- | --- |
| 1／设计推演 | [1.4 多渠道订单平台](../chapters/01-system-design-guide-methodology.md#16-完整案例多渠道订单平台) | 先固定约束，分别比较部署边界和协作方式 |
| 2／渐进重构 | [2.3、2.4、2.5 创单用例与迁移](../chapters/02-coding-principles-design-patterns.md#24-渐进重构与行为保护) | 原实现加护栏、渐进替换、整体重写 |
| 3／债务偿还 | [3.5.4 事实源与投影](../chapters/03-production-resilience-safeguards.md#382-债务准入与偿还-adr) | 共享库、直接双写、可靠发布与投影、事件溯源 |
| 4／ADR-1 | [4.3.6 草稿放置](../chapters/04-data-modeling-evolution.md#product-model-decisions) | 供给侧保存、商品写侧保存、入口分别保存 |
| 4／ADR-2 | [4.3.6 冻结候选](../chapters/04-data-modeling-evolution.md#product-model-decisions) | 只有草稿、草稿加日志、冻结候选加正式版本 |
| 4／ADR-6 | [4.4.1 订单快照固化](../chapters/04-data-modeling-evolution.md#order-model-practice) | 当前商品引用与成交时本地快照的解释能力 |
| 5／单资源写入 | [5.5.5 库存本地事务](../chapters/05-inventory-system-reliable-write-invariants.md#inventory-architecture-adr) | 条件更新、集合事务、异步扣减、预分配份额 |
| 6／ADR-001 | [6.2.5 跨域提交](../chapters/06-order-system-cross-domain-transaction-orchestration.md#641-adr-001不把创单设计成跨系统-2pc--xa) | XA、同步调用加恢复、Saga、TCC 的适用边界 |
| 6／ADR-002 | [6.2.2 编排责任](../chapters/06-order-system-cross-domain-transaction-orchestration.md#642-adr-002交易主链路选择编排式-saga而不是纯协同式-saga) | 集中可见的编排与纯协同式事件驱动 |
| 6／ADR-003 | [6.2.4 Outbox 职责](../chapters/06-order-system-cross-domain-transaction-orchestration.md#643-adr-003outbox-只承担可靠事件桥接) | 可靠发布与跨域事务协调分别承担什么 |
| 7／执行形态 | [7.1.5 流程架构与执行方式选型](../chapters/07-long-lifecycle-business-process.md#753-adr一个订单履约流程的选择) | 代码状态机与持久化流程引擎的运行成本 |
| 10／短链决策 | [11.2.3 发号](../chapters/11-short-link-system-design.md#1123-adr选择号段发号接受哪些能力与代价)、[11.3.3 存储](../chapters/11-short-link-system-design.md#1133-adr持久-kv-的事务边界与存储取舍)、[11.4.6 禁用](../chapters/11-short-link-system-design.md#1146-adr禁用时限与故障期间可用性的取舍) | 分配唯一性、同分区提交及控制失联时的可用性代价 |
| 8／任务执行 | [8.1、8.3 执行架构与恢复](../chapters/08-task-scheduling-reliable-execution.md#85-调度架构配额与执行方案选型) | 执行形态、检查点与目标侧隔离的约束 |
| 11／商品发现 | [12.3.3 读模型组合](../chapters/12-data-flow-complex-read.md#952-示例-adr商品发现采用索引--物化详情--动态事实校验) | 实时查询、物化模型、索引与动态校验的组合 |
| 11／Fanout | [12.3.4 写扩散与读扩散](../chapters/12-data-flow-complex-read.md#953-fanout-的-adr-判断) | 将计算放在写入、读取或混合路径 |
| 13／秒杀与公平 | [14.1.4 方案决策](../chapters/14-high-concurrency-hotspot-governance.md#seckill-decisions)、[14.5.1 公平调度](../chapters/14-high-concurrency-hotspot-governance.md#seckill-fairness) | 资格准入、排队承诺、全局预算与活动公平 |
| 15／ADR 15-1 | [16.3.4 授权决策位置](../chapters/16-security-access-control-resource-isolation.md#authorization-placement) | 内嵌、集中与混合裁决的职责与可用性成本 |
| 15／ADR 15-2 | [16.3.5 缓存与撤销](../chapters/16-security-access-control-resource-isolation.md#authorization-freshness) | 固定 TTL、权限纪元、一致性令牌与风险分级 |
| 15／ADR 15-3 | [16.4.5 租户隔离升级](../chapters/16-security-access-control-resource-isolation.md#tenant-isolation-decision) | 共享池、桥接与独立实例的保证边界 |
| 16／Feed 决策 | [17.2.5 推拉取舍](../chapters/17-feed-timeline-system.md#1725-adr纯推纯拉与混合方案的取舍)、[17.4 连续翻页](../chapters/17-feed-timeline-system.md#174-完整案例第一页断线与连续翻页) | 写放大、读扩散、候选快照和迟到完整性的代价 |
| 17／IM 决策 | [18.2.6 确认与顺序](../chapters/18-instant-messaging-system-design.md#1826-adr-17-1确认时点与单会话顺序权威)、[18.3.6 推送与游标](../chapters/18-instant-messaging-system-design.md#1836-adr-17-2推送只负责低延迟游标负责正确性)、[18.4.6 群扩散](../chapters/18-instant-messaging-system-design.md#1846-adr-17-3共享群日志在线分层扩散与热点隔离) | 确认时点、推送与游标分工、万人群共享日志与热点隔离 |
| 18／部署演进 | [1.4 架构演进与重新评估条件](../chapters/01-system-design-guide-methodology.md#design-evolution) | 共享部署、先隔离高风险执行器、按证据拆域 |
| 19／ADR-5 | [7.3.6 批量供给与异常对账](../chapters/07-long-lifecycle-business-process.md#736-批量供给与异常对账) | 尽早过滤与保留原始输入、重放和治理能力 |
| 5／库存权威 | [5.3.6 库存架构与裁决边界](../chapters/05-inventory-system-reliable-write-invariants.md#inventory-architecture-adr) | 热点速度、持久事实、故障恢复和对账成本 |
| 19／ADR-01 | [19.1.4 营销与计价边界](../chapters/19-marketing-pricing-system.md#1414-设计目标与-adr-01) | 规则自治与跨域报价协作成本 |
| 19／ADR-02 | [19.3.5 价格快照](../chapters/19-marketing-pricing-system.md#1451-adr-02快照传递而不是重复重算) | 逐阶段重算、客户端金额、服务端快照传递 |
| 20／搜索 ADR | [20.5.2 索引与受控 Hydrate](../chapters/20-ecommerce-discovery-checkout.md#search-read-adr) | 全实时、全索引、异步骨架加动态校验 |
| 6／ADR-00 | [6.4.2 支付三级模型](../chapters/06-order-system-cross-domain-transaction-orchestration.md#1681-adr-00支付采用支付意图支付尝试渠道交易三级模型) | 订单绑渠道流水、单表支付、意图与尝试分层 |
| 6／ADR-01 | [6.5.5 订单与资源协作](../chapters/06-order-system-cross-domain-transaction-orchestration.md#1682-adr-01采用结算凭证--订单本地事务--异步补偿) | 在参与方协议限制下比较 XA、Saga、TCC |
| 6／ADR-02 | [6.4.1 不可变交易快照](../chapters/06-order-system-cross-domain-transaction-orchestration.md#1683-adr-02订单保存不可变交易快照) | 当前引用、外部快照引用、本地必要快照 |
| 6／ADR-03 | [6.4.4 订单主状态所有权](../chapters/06-order-system-cross-domain-transaction-orchestration.md#1684-adr-03状态机由订单域拥有支付与履约通过标准事实事件驱动) | 领域事实输入与外部直接改写主状态 |

<a id="故障与练习案例定位"></a>
### 故障与练习案例

未标注公开事件的条目都是用于推演的业务示例，不表示作者所在组织曾发生同类事故。表内只索引案例，事件事实、假设和来源在正文对应位置说明。

| 案例 | 定位 | 重点检查的证据 |
| --- | --- | --- |
| 公开事故：Cloudflare 防火墙规则影响全球代理 | [第 3 章 3.5.3](../chapters/03-production-resilience-safeguards.md#373-一条防火墙规则如何使全球代理中断) | 首次告警、禁用规则组件、代理流量恢复与重新启用防护的时刻 |
| 支付已成功、订单未更新；慢依赖恢复 | [第 3 章 3.5](../chapters/03-production-resilience-safeguards.md#37-完整案例依赖变慢后的恢复) | 支付权威、消费事务、未知结果与净清积压能力 |
| 并发编辑与发布快照 | [第 4 章 4.3](../chapters/04-data-modeling-evolution.md#product-model-practice) | 候选基线、发布意图、快照引用和清理窗口 |
| 并发预占与重复执行 | [第 5 章 5.5](../chapters/05-inventory-system-reliable-write-invariants.md#inventory-implementation) | 幂等身份、余额守卫、流水和互斥终态 |
| 创单部分成功与补偿 | [第 6 章 6.4–6.5](../chapters/06-order-system-cross-domain-transaction-orchestration.md#164-完整案例故障恢复与对账) | 已执行步骤、原命令身份、取消裁决和查单 |
| 审核驳回后重提、迟到回调 | [第 7 章 7.3–7.4](../chapters/07-long-lifecycle-business-process.md#732-草稿编辑审核驳回与版本重提) | 业务轮次、规则版本和当前状态 |
| 重叠导入轮次、租约过期、局部重试 | [第 8 章 8.2–8.3](../chapters/08-task-scheduling-reliable-execution.md#82-案例一excel-商品批量上传) | 当前授权轮次、目标隔离、检查点和旧轮报告 |
| 短链投放与紧急禁用 | [第 11 章 11.5](../chapters/11-short-link-system-design.md#115-完整案例统计协作与生产验收) | 创建固定结果、禁用收敛证据与统计完整性 |
| 店铺冻结与商品事件乱序 | [第 12 章 12.2、12.4–12.5](../chapters/12-data-flow-complex-read.md#93-数据准备传播版本与进度水位) | 各来源版本、删除规则与重建截点 |
| 热点恢复与订单未知 | [第 14 章 14.5–14.6](../chapters/14-high-concurrency-hotspot-governance.md#seckill-verification) | 派发份额、原请求查证、结果投影与恢复流量 |
| 跨租户报表导出与权限撤销 | [第 16 章 16.5](../chapters/16-security-access-control-resource-isolation.md#export-case) | 委托范围、分块复核、产物发布与下载证据 |
| 510 个关注作者到断线续读 | [第 17 章 17.4](../chapters/17-feed-timeline-system.md#174-完整案例第一页断线与连续翻页) | 普通作者推送、大 V 拉取、24 项出 20 条及撤权后的补扫 |
| 万人群发送、断线与多端补拉 | [第 18 章 18.5](../chapters/18-instant-messaging-system-design.md#185-完整案例故障治理与验收) | 发送身份、会话序号、ACK/游标、缺口解释、切主与保留边界 |
| 供应商输入到正式可售 | [第 7 章 7.3](../chapters/07-long-lifecycle-business-process.md#732-草稿编辑审核驳回与版本重提) | 原始批次、正式发布、库存就绪与投影进度 |
| 库存的日期与供应商扩展 | [第 5 章 5.5.6](../chapters/05-inventory-system-reliable-write-invariants.md#inventory-extensions) | 日期集合、外部资源与数量库存的假设差异及新增协议 |
| 结算到部分退款 | [第 19 章 19.4](../chapters/19-marketing-pricing-system.md#146-完整案例结算到部分退款) | 成交快照、分摊、权益恢复及在途状态 |
| 发现商品到提交结算 | [第 20 章 20.4](../chapters/20-ecommerce-discovery-checkout.md#156-完整案例发现商品到提交结算) | 展示值、报价凭证、逐份资源绑定 |
| 创单、支付、履约与售后 | [第 6 章 6.5](../chapters/06-order-system-cross-domain-transaction-orchestration.md#167-完整案例与故障对账治理) | 各域权威与迟到支付、部分履约、退款上限 |

## 来源核验与维护

2026-12-08 核对了 MySQL 8.0 的事务隔离级别、8.2 的锁定读和死锁处理。派生数据条目采用作者公开讨论事务日志与物化视图的演讲稿。Google SRE 的过载与监控案例、Outbox 的可靠发布边界、SRE Workbook 的请求预算与燃烧率、Cloudflare 事故的时间线分别对应各章的具体论点。

维护时逐项确认：来源是否直接支持相邻断言；版本、年份和标题是否对应；数字属于来源、测量还是教学假设；业务组合是否标为场景推导。新增来源不以条数为目标，删除来源前先检查对应论点是否仍有依据。

网页条目在实际回读后标注核验日期及支持范围。日期表示对该版本页面的检查时间，不代替文章发布日期、产品版本或实验日期。滚动文档应记录所依赖的API或功能语义；固定版规范保留明确版号。2026-12-09 补核了关键 Schema、OpenAPI、Redis、幂等请求、领域边界与Cloudflare事故页面；MySQL原站本次返回403，相关条目标明实际回读的Oracle官方同版手册入口。未回读的条目不统一填入新日期，书籍与论文继续以出版信息为主。
