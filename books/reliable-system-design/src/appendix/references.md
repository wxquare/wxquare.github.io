# 附录 B：参考文献与延伸阅读

本附录提供按主题查找的来源入口，具体断言仍以各章相邻引用及章末条目为准。固定版书籍、规范与滚动更新的产品文档分开标注；“滚动文档”不代表任意版本都具有相同语义，落地时须选择部署版本。版本或年份未核实时明确保留核验状态，不补造出版信息。

## 系统设计与架构方法

| 作者或机构、资料 | 版本或年份 | 对应章节与用途 |
| --- | --- | --- |
| Martin Kleppmann、Chris Riccomini：[Designing Data-Intensive Applications](https://dataintensive.net/) | 第 2 版；作者页本次访问超时，年份待核验 | 第 1、4、5、9 章：复制、事务与派生数据 |
| Eric Evans：[Domain-Driven Design](https://www.domainlanguage.com/ddd/) | 2003 | 第 1、4、11 章：领域语言与模型边界 |
| Vaughn Vernon：[Implementing Domain-Driven Design](https://www.informit.com/store/implementing-domain-driven-design-9780321834577) | 2013 | 第 4、11、12 章：聚合和实现边界 |
| Sam Newman：[Building Microservices](https://samnewman.io/books/building_microservices_2nd_edition/) | 第 2 版，2021 | 第 6、11 章：服务边界与协作成本 |
| Martin Fowler：[Patterns of Enterprise Application Architecture](https://martinfowler.com/books/eaa.html) | 2002 | 第 2、4、5 章：领域逻辑与持久化模式 |
| Martin Fowler：[Microservices](https://martinfowler.com/articles/microservices.html) | 2014 | 第 6、11 章：分布式服务的取舍 |
| Martin Fowler：[CQRS](https://martinfowler.com/bliki/CQRS.html) | 2011 | 第 9 章：命令与查询模型分离 |
| Simon Brown：[C4 model](https://c4model.com/) | 滚动维护的网站 | 第 1、11 章：不同粒度的架构表达 |

## 可靠性与生产治理

| 作者或机构、资料 | 版本或年份 | 对应章节与用途 |
| --- | --- | --- |
| Google：[Site Reliability Engineering](https://sre.google/sre-book/table-of-contents/) | 2016 | 第 3、10 章：SLO、过载与故障响应 |
| Google：[The Site Reliability Workbook](https://sre.google/workbook/table-of-contents/) | 2018 | 第 3 章：可靠性治理实践 |
| AWS：[Reliability Pillar](https://docs.aws.amazon.com/wellarchitected/latest/reliability-pillar/welcome.html) | 滚动文档 | 第 3、11 章：可靠性评审与责任边界 |
| OpenTelemetry：[Documentation](https://opentelemetry.io/docs/) | 滚动文档；按 SDK/协议版本核对 | 第 3、8 章：指标、日志与追踪关联 |
| Prometheus：[Overview](https://prometheus.io/docs/introduction/overview/) | 滚动文档 | 第 3 章：指标采集与查询 |
| Grafana Labs：[Documentation](https://grafana.com/docs/) | 按产品选择文档版本 | 第 3 章：可视化与告警 |

## 数据模型与基础设施

| 作者或机构、资料 | 版本或年份 | 对应章节与用途 |
| --- | --- | --- |
| Oracle：[MySQL Reference Manual](https://dev.mysql.com/doc/refman/8.4/en/) | 8.4；本次自动访问被站点拒绝，需人工核验 | 第 4、5、13 章：锁、隔离级别和条件更新 |
| OpenAPI Initiative：[OpenAPI Specification](https://spec.openapis.org/oas/v3.1.0.html) | 3.1.0 固定版本 | 第 4 章：接口 Schema 和兼容契约 |
| JSON Schema Organization：[Specification](https://json-schema.org/specification) | 第 4 章使用 Draft 2020-12 | 第 4、12 章：扩展字段结构约束 |
| Redis：[Documentation](https://redis.io/docs/latest/) | 滚动文档；Lua 故障复现环境为 Redis 7.0.8 | 第 5、10、13 章：脚本隔离、计数器和热点边界 |
| Apache Kafka：[Design](https://kafka.apache.org/40/design/design/) | 4.0 固定版本 | 第 4、6、9 章：复制日志与传播语义 |
| Elastic：[Documentation](https://www.elastic.co/docs) | 按产品选择文档版本 | 第 9、15 章：索引与查询投影 |
| Kubernetes：[Documentation](https://kubernetes.io/docs/home/) | 按集群版本选择文档 | 第 3 章：部署、隔离与恢复 |
| Docker：[Documentation](https://docs.docker.com/) | 按 Engine/工具版本核对 | 第 3 章：容器运行与部署环境 |

## 分布式协调与一致性

| 作者或机构、资料 | 版本或年份 | 对应章节与用途 |
| --- | --- | --- |
| Chris Richardson：[Microservices patterns](https://microservices.io/patterns/index.html) | 滚动维护的模式目录，非书籍版本 | 第 6、11 章：跨域协作模式 |
| Chris Richardson：[Saga](https://microservices.io/patterns/data/saga.html) | 滚动维护的模式说明 | 第 6、16 章：局部事务与补偿 |
| Chris Richardson：[Transactional Outbox](https://microservices.io/patterns/data/transactional-outbox.html) | 滚动维护的模式说明 | 第 6、9、13 章：事实与事件的可靠接缝 |
| Pat Helland：[Life beyond Distributed Transactions: an Apostate’s Opinion](https://www.cidrdb.org/cidr2007/papers/cidr07p15.pdf) | CIDR 2007 | 第 5、6、7 章：实体身份、活动与长期尝试 |
| Seth Gilbert、Nancy Lynch：[Brewer’s Conjecture and the Feasibility of Consistent, Available, Partition-Tolerant Web Services](https://groups.csail.mit.edu/tds/papers/Gilbert/Brewer2.pdf) | 2002 | 第 1、5 章：分区条件下的一致性与可用性 |

电商章节的商品、库存、价格和订单组合属于场景推导。领域责任、失败恢复和容量假设应结合品类与参与方契约验证，不能把本书业务抽象当成某个产品文档的直接结论。支付、退款与敏感数据规则以适用法规和渠道协议为准。

## 代码与工程实践

| 作者或机构、资料 | 版本或年份 | 对应章节与用途 |
| --- | --- | --- |
| Go Team：[Language Specification](https://go.dev/ref/spec) | 滚动规范；部署时按 Go 工具链版本核对 | 第 2 章：可见性与零值语义 |
| John Ousterhout：[A Philosophy of Software Design](https://web.stanford.edu/~ouster/cgi-bin/book.php) | 第 2 版，2021 | 第 2 章：模块深度与复杂度 |
| Google：[The Standard of Code Review](https://google.github.io/eng-practices/review/reviewer/standard.html) | 滚动维护的工程指南 | 第 2 章：评审标准与可维护性 |
| Python：[Documentation](https://docs.python.org/3/) | Python 3；页面版本随发布更新 | 附录 C：校验器与构建工具 |
| cppreference：[C++ reference](https://en.cppreference.com/w/) | 按 C++ 标准版本查看 | 第 2 章：语言机制的补充查询 |
| GNU：[Bash manual](https://www.gnu.org/software/bash/manual/) | 页面版本随发布更新 | 附录 C：命令行环境 |
| Mermaid：[Documentation](https://mermaid.js.org/intro/) | 本书随附 11.6.0；在线文档持续更新 | 附录 C：图形语法与渲染 |

## 来源核验与维护

2026-12-07 对本附录和第 2、4、11 章的主要入口进行了链接与页面标题检查。HTTP 成功不等于内容正确：曾指向其他书目的出版社链接已更换，固定版本规范不再指向 `latest`。MySQL 站点的 403 不作为失效证据；该来源仍待人工打开核对；DDIA 作者页本次超时，版次与年份需继续核验。本次检查不等于完成全书逐条论点审计。

维护时逐项确认：来源是否直接支持相邻断言；版本、年份和标题是否对应；数字属于来源、测量还是教学假设；业务组合是否标为场景推导。新增来源不以条数为目标，删除来源前先检查对应论点是否仍有依据。
