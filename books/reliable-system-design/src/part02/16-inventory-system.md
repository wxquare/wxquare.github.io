<a id="第-13-章-库存系统资源建模并发预占与账实一致"></a>
# 第 16 章 库存系统：资源建模、并发预占与账实一致

> **本章结论**：库存预占要绑定资源、数量、意图和期限。权威操作记录、余额与流水共同解释承诺；缓存或供应商响应丢失时沿原操作查询，必要时冻结有争议的资源。

阅读提示：首次设计库存时，先读[库存账与权威事实](#132-库存账余额与权威事实)和[预占协议](#133-预占确认释放与过期)，再选择[并发控制路径](#134-并发控制热点与吞吐边界)。排障可从[日期库存案例](#136-完整案例日期库存的交易闭环)进入[对账恢复](#137-对账调账与故障恢复)，涉及供应商未知结果时再核对[外部库存协作](#135-外部库存与供应商协作)；查询与补偿仍须遵守原操作身份及世代边界。

<a id="131-约束资源身份与库存事实"></a>
## 16.1 约束、资源身份与库存事实

<a id="131-问题定义与资源约束"></a>
<a id="132-库存账余额与权威事实"></a>

<a id="1211-库存不是一个数字而是一项承诺"></a>


图 15-1：资源关联预占、动作、流水和授权余额。

```mermaid
erDiagram
 RESOURCE ||--o{ RESERVATION : holds
 RESOURCE ||--o{ LEDGER_ENTRY : records
 RESOURCE ||--|| AUTH_BALANCE : authorizes
 RESERVATION ||--o{ ACTION : transitions
```

<a id="1241-documentledgerbalancereservationoutbox"></a>

库存约束先限定可承诺对象与范围，再决定事实如何落库。规模估算只有与桶模型和写入不变量相连，才能说明一个条件更新保护了哪项业务承诺；缓存加速观察，不能扩大承诺边界。

<a id="1311-可承诺资源职责与边界"></a>
### 16.1.1 可承诺资源、职责与边界

<a id="1311-可承诺资源与场景边界"></a>

<a id="1311-库存不是一个数字而是一项承诺"></a>
在最简单的例子里，库存似乎就是商品表上的一个整数：某个 SKU 有 100 件，用户买走 1 件之后变成 99 件。这种理解只在单仓库、单渠道、单时间窗口、没有预占、没有供应商、没有营销隔离的练习题里成立。真实交易系统需要回答的句子更接近下面这样：

```text
对于 inventory_unit = 商品 + 规格 + 范围 + 时间窗口 + 批次，
在当前售卖资格、渠道、供应商和履约约束下，
平台还能够向一个新的订单承诺多少资源？
```

这里至少包含五个隐含条件。

第一，库存有对象。实物商品的最小对象可能是 SKU，酒店库存可能是“房型 + 日期”，服务库存可能是“门店 + 时段”，票务库存可能是“场次 + 座位”，券码库存则是一个具体的唯一字符串。对象不同，能够安全扣减的最小粒度不同。

第二，库存有范围。同一个 SKU 在不同仓库、城市、渠道、活动或供应商下，未必可以互相替代。把所有数量合并成一个全局数字，等于默认任何资源都能被任何订单消费，最后会在配送、核销或供应商确认时暴露问题。

第三，库存有时间。日期型服务的 6 月 1 日和 6 月 2 日不是同一份库存；有有效期的券码在过期后不能继续承诺；一次短时预占则把“此刻可卖”变成“某个用户在短窗口内拥有的机会”。

第四，库存有事实来源。平台自管库存由平台的账本负责；供应商管理库存只能由外部系统最终确认；无限库存虽然没有数量桶，仍然可能受供应商配额、风控规则和履约能力限制。缓存、搜索索引和前端展示都只是观察或投影，不能自动变成权威。

第五，库存有不可逆动作。实物出库、券码展示、充值提交、出票和供应商预订一旦成功，不一定能通过“加回 1”恢复原状。释放预占是状态迁移，不是任意方向的算术操作；回滚失败时需要进入补偿和人工处理，而不是把数据库中的数字改回去。

因此，本章采用一个比“扣库存”更严格的定义：

> **库存系统管理的是可承诺供给能力，并负责把 Check、Reserve、Confirm、Release、Refund 这些意图转换为可验证的状态迁移。**

这一定义也解释了为什么库存设计经常和一致性、幂等、过载保护、对账及履约安全交织在一起。经典 Saga 将长事务拆成可交错执行的子事务，失败时通过补偿处理已提交的步骤。[[1]](#ref-1) Helland 描述了实体各自提交事务、以消息协调实体间状态的模型。[[2]](#ref-2) 本章据此给库存、订单和供应商分别记录局部事实与恢复进度。

<a id="1212-场景范围"></a>

<a id="1312-场景范围"></a>
库存的具体表现形式很多，但可以用“管理方式、库存单元、范围、扣减时机”四个维度描述。下表只列出本章要覆盖的代表性场景，不是产品分类目录。

| 场景 | 最小库存单元 | 常见范围 | 主要不确定性 | 典型策略 |
|---|---|---|---|---|
| 实物商品 | SKU 数量、仓位或批次 | 仓库、门店、区域、渠道 | 配送范围、锁库、出库和退货 | 数量制 + 预占 + WMS/履约对接 |
| 到店服务 | 名额、时段或门店配额 | 门店、城市、日期、时段 | 核销能力和时间冲突 | 时间切片 + 预占/确认 |
| 券码或礼品卡 | 唯一 code | 批次、面值、有效期、渠道 | 码的唯一归属、泄露和不可逆发放 | 码池状态机 + CAS |
| 充值或外部权益 | 供应商配额或请求额度 | 账户、地区、供应商 | 外部请求结果未知、重复充值 | 供应商预订 + 履约状态机 |
| 酒店或票务 | 房型/座位/舱位 | 日期、场次、供应商 | 实时可用性和二次确认 | 快照 + 实时查询 + booking |
| 无限库存商品 | 没有数量桶 | 用户、地区、渠道、风险等级 | 供应商限额和履约容量 | 资格检查 + 配额/审计 |
| 组合商品 | 多个子库存单元 | 子商品、批次、渠道 | 部分成功和补偿顺序 | Saga 编排 + 逆序释放 |

这些场景看起来差异很大，但它们都必须回答同一组问题：

1. 什么实体被承诺？
2. 这个实体在哪个范围、时间窗口和批次内有效？
3. 谁是当前事实来源？
4. 预占是否需要隔离其他请求？
5. 确认、释放和补偿分别意味着什么？
6. 如果请求超时但操作可能已经成功，系统如何查明结果？
7. 如果缓存、消息或外部供应商返回旧数据，哪些操作必须拒绝？

如果这些问题没有先被写入模型，工程实现通常会把差异堆积为 if category == xxx，再用不同表名、不同缓存 key 和不同定时任务掩盖概念重复。统一模型先约定描述资源、承诺与恢复责任的判断语言；各品类仍可采用符合自身约束的表结构。

<a id="1213-库存系统的职责边界"></a>


<a id="1312-职责目标与非目标"></a>

<a id="1313-库存系统的职责边界"></a>
库存系统的职责可以压缩为四类：

- 保存和解释库存能力：定义库存单元、范围、批次、有效期和可售状态；
- 执行资源状态迁移：处理 Reserve、Confirm、Release、Lock、Unlock、Adjust 和 Refund；
- 对外提供可审计的查询和命令：让调用方知道结果是成功、失败、处理中还是需要人工处理；
- 让派生视图最终收敛：维护热路径、消息、供应商快照和账本之间的对账及修复。

库存系统不应该拥有以下决定：

| 领域 | 归属系统 | 库存系统的协作方式 |
|---|---|---|
| 商品名称、规格和商品发布版本 | 商品中心 | 使用稳定的商品/规格标识和发布版本 |
| 价格、优惠和税费 | 计价/营销系统 | 验证价格快照或优惠资格，不重新计算金额 |
| 订单生命周期 | 订单系统 | 接受带幂等键的 Reserve/Confirm/Release 命令 |
| 支付授权和扣款 | 支付系统 | 只有达到支付资格的订单才能进入支付 |
| 供应商履约细节 | 供应商适配/履约系统 | 通过 provider booking、状态查询和补偿协作 |
| 运营调账原因和审批 | 运营/审计系统 | 接受带操作者、原因和审批号的 Adjustment |
| 用户展示文案 | 前端/交易编排 | 返回明确错误类别、状态和预计等待语义 |

边界不是为了把系统切得更碎，而是为了避免一个系统同时成为商品、订单、支付、营销和供应商的事实来源。跨域事务可以有编排者，但每个参与者仍然只提交自己的本地事实。Azure 的 Saga 设计资料也把每一步定义为本地事务，并强调失败后的补偿、不可逆步骤和可重试步骤必须被显式建模[[3]](#ref-3)。

<a id="1214-设计目标与非目标"></a>

<a id="1314-设计目标与非目标"></a>
本章按失败类型说明可重试条件、观测证据与修复入口。超时和部分失败仍会发生，系统需要保留沿原操作身份继续裁决的能力。

| 目标 | 可验证含义 | 非目标 |
|---|---|---|
| 不超卖 | 在权威库存单元内，成功确认量不违反不变量 | 不保证外部供应商永远有货 |
| 不重复扣减 | 相同业务操作重试只能得到同一结果或同一处理中状态 | 不保证消息只投递一次 |
| 可释放 | 预占最终进入 Confirm、Release 或人工处理终态 | 不保证延时队列永不丢失 |
| 可恢复 | 热视图丢失后能够依据事实重建 | 不把所有异常都自动修成成功 |
| 可解释 | 每次变化都能追溯到请求、订单、操作者或供应商事件 | 不依赖前端展示数字作为审计 |
| 可扩展 | 现有服务可通过策略和适配器接入新品类 | 不强迫所有品类使用 Redis |
| 可控降级 | 依赖故障时返回明确结果并阻止风险扩散 | 不为了成功率静默放行未知库存 |

这组目标之间存在取舍。提高并发通常需要把一部分写操作放到内存热路径，降低同步等待又会扩大暂态不一致窗口；提高用户体验可能要求支付前增加一次权威确认，导致延迟和数据库热点上升。选择热路径和确认时机时，需要同时考虑业务能接受多长的不一致窗口，以及支付前能承担多少等待。

<a id="1215-库存问题的五种根因"></a>


<a id="1312-失效根因与事实对象"></a>
### 16.1.2 失效根因与事实对象

<a id="1313-失效根因与正确性判据"></a>

<a id="1315-库存问题的五种根因"></a>
线上看到“库存不对”时，不应马上把问题归类为超卖。相同的表象可能来自五种完全不同的根因：

1. **并发安全失败**：两个不同 operation_id 同时满足了可售条件，导致确认量超过 available。
2. **重复执行失败**：同一个 operation_id 因超时被执行两次，产生两个 Reservation、两条发码记录或两次供应商预订。
3. **投影漂移**：事实库已经释放或确认，Redis、搜索或报表仍停留在旧版本。
4. **边界语义失败**：平台把“请求已发送”解释成“外部已预订”，把“支付成功”解释成“资源已确认”，或把“缓存有值”解释成“事实可售”。
5. **治理失败**：日志不含操作号、没有对账阈值、没有冻结门闩，故障发生后无法判断哪些订单已经改变事实。

不同根因对应不同修复：

| 根因 | 不能解决它的办法 | 应优先验证 |
| --- | --- | --- |
| 并发安全 | 只增加缓存副本 | 条件更新、锁范围、热点分布 |
| 重复执行 | 只提高超时时间 | 唯一键、操作表、参数摘要 |
| 投影漂移 | 直接修改一个缓存数字 | watermark、epoch、重建任务 |
| 边界语义 | 继续增加重试次数 | 状态映射、提交点、API 文案 |
| 治理失败 | 只做事后人工统计 | 审计字段、对账、告警和演练 |

因此，“库存系统是否正确”至少要拆成安全性、活性和可解释性三类问题。安全性要求不能超卖、不能重复确认；活性要求有效预占最终不会永久卡住；可解释性要求能够说明某个结果依据哪个事实、版本和操作。安全性往往需要同步条件，活性通常依赖扫描与补偿，可解释性依赖不可变记录与观测。三者缺一不可。

组件选型应依据这些不变量。锁限制并发，缓存脚本裁决局部原子动作，消息保存待交接事件；跨组件事实仍由状态机和对账确认。

<a id="1221-先写假设再讨论组件"></a>


<a id="1321-事实记录与核心对象"></a>

<a id="1321-documentledgerbalancereservationoutbox"></a>
一个能恢复的库存系统通常需要把五类数据分开：

| 数据 | 解决的问题 | 能否作为最终恢复依据 |
|---|---|---|
| InventoryDocument | 用户或系统发起了什么命令，当前命令处于什么状态 | 可以作为业务意图依据，但要结合状态和流水 |
| StockLedger | 某次状态迁移改变了什么，前后值是什么 | 是不可变审计和重放依据 |
| StockBalance | 当前数量桶和版本是多少 | 是快速查询和 CAS 目标，不是孤立事实 |
| Reservation | 哪个订单占用了哪个单元、数量和过期时间 | 是释放、确认和对账的关联事实 |
| OutboxEvent | 哪些已经提交的变化还需要向外发送 | 是可靠发布依据，不是库存余额 |

这些数据的职责可以用一条链表示：

```text
Command
  -> InventoryDocument
  -> local transaction
       -> Reservation / StockLedger / StockBalance
       -> OutboxEvent
  -> Outbox Relay
       -> message broker / downstream projector
  -> Redis / query view / supplier worker
```

这里的关键不是表的数量，而是写入边界。一次需要对外传播的本地状态变化，应该在关系型数据库本地事务中同时写入业务状态和 Outbox。AWS 对 Transactional Outbox 的定义正是为了解决数据库写入与消息发送之间的双写窗口：业务表和 Outbox 同事务提交，Relay 再至少一次发送，消费者必须幂等[[4]](#ref-4)。

<a id="1242-核心表模型"></a>


<a id="1313-规模容量与错误预算"></a>
### 16.1.3 规模、容量与错误预算

<a id="1314-规模假设约束与服务目标"></a>

<a id="1316-先写假设再讨论组件"></a>
库存方案的容量数字必须先标明是测量值还是设计假设。下面给出一个只用于说明方法的假设：

- 平均每日订单量：100 万单；
- 日内峰值是日均的 12 倍；
- 峰值持续 10 分钟；
- 每个订单平均包含 1.4 个库存明细；
- 进入交易页的查询流量是创单流量的 20 倍；
- 峰值时 70% 的请求集中在 2% 的库存单元；
- 预占有效期为 15 分钟；
- 账本异步投影允许的正常延迟为 5 秒。

由此可以做一个粗略的量级估算。日均创单率约为：

```text
1,000,000 / 86,400 ≈ 12.6 order/s
峰值创单率 ≈ 12.6 × 12 ≈ 139 order/s
峰值库存明细写入 ≈ 139 × 1.4 ≈ 195 operation/s
峰值交易页查询率 ≈ 139 × 20 ≈ 2,780 query/s
```

这里的 139、195 和 2,780 都是假设，不是通用阈值。更重要的是，“订单 QPS”和“库存操作 QPS”不是同一个指标；一个组合订单可能同时预占多个库存单元，一个批量查询也可能放大读请求。过载时不应只看平均 QPS，因为不同请求的资源成本可能相差很大。Google SRE 对过载处理的讨论特别强调，单纯用 QPS 作为容量代理会掩盖请求成本差异，系统应结合拒绝、降级、流量分配和资源余量管理[[5]](#ref-5)。

容量估算至少要拆成五个平面：

1. 用户同步平面：Reserve、Confirm、Release 的延迟和成功率；
2. 热路径平面：Redis 脚本执行、热 key、分片和连接池；
3. 事实写入平面：数据库行锁、CAS 冲突、流水追加和 Outbox；
4. 异步平面：消息积压、投影水位、补偿任务和供应商轮询；
5. 运维平面：对账扫描、重建任务、审计查询和人工处理队列。

任何一个平面出现瓶颈，用户都会看到“库存不足”或“下单失败”，但根因可能完全不同。把这些错误混成一个状态，会导致产品文案、告警和排障都失去方向。

<a id="1222-约束表和-slo"></a>

<a id="1317-约束表和-slo"></a>
| 约束 | 假设 | 设计后果 | 不保证什么 | 验证指标 |
|---|---|---|---|---|
| 热点集中 | 2% 单元承接大部分请求 | Redis Lua、分段库存、排队或限流 | 任意单 key 无限扩展 | key QPS、脚本耗时、排队长度 |
| 支付不希望事后退款 | 支付入口前需确认库存资格 | 主库 CAS 或授权后扣款 | 支付之后绝不发生任何异常 | 支付前库存失败率、退款率 |
| 供应商只支持查询 | 本地不能取得外部锁 | 快照 + 短时有效期 + 重新确认 | 本地可售等于供应商最终确认 | 过期快照命中率、二次确认失败率 |
| 消息至少一次 | 可能重复、延迟和乱序 | event_id、版本、幂等消费者 | 消息物理 exactly-once | 重复消费率、死信量 |
| Redis 可丢失 | 热视图可重建 | 账本/Document/流水保留事实 | Redis 恢复后瞬间无延迟 | 重建时长、重建差异 |
| 预占可过期 | 用户可能不付款 | TTL、延时任务、Sweep | 延时任务单独保证最终释放 | 过期待释放年龄、释放成功率 |
| 业务操作不可逆 | 发码、出票、充值可能不能回滚 | Confirm 前后分开建模 | 所有操作都有对称反向动作 | 人工处理量、不可逆失败率 |

接口可用率无法说明一次预占是否生效、何时释放。建议至少定义以下库存 SLO：

- Reserve P99 延迟和业务成功率；
- 可售查询的最大数据新鲜度窗口；
- Confirm/Release 终态收敛时间；
- 最老 Outbox、最老投影和最老补偿任务年龄；
- 账本不变量破坏次数，目标必须为 0；
- 供应商未知结果和人工处理队列的上限；
- Redis 重建期间的冻结时间和恢复成功率。

可观测性不是在系统完成后才加的面板。OpenTelemetry 对可观测性的定义强调，系统应通过 traces、metrics 和 logs 让操作者能够从外部追问“为什么发生”，并让 SLI/SLO 连接到用户期望[[6]](#ref-6)。对库存而言，“库存接口返回 200”远远不够；还要知道它是否返回了过期快照、是否产生了预占、是否在等待投影和是否进入人工处理。

<a id="1223-库存桶操作语义与不变量"></a>


<a id="1316-承诺容量与错误预算"></a>

<a id="13110-容量估算从承诺速率而不是页面流量开始"></a>
估算库存容量时，应分别计算展示读取和实际改变库存的业务动作。一个商品详情页可能被反复刷新、被搜索爬虫读取或被推荐系统批量预热；真正改变库存的 Reserve、Confirm、Release 通常只是其中很小的一部分。反过来，一次批量导入或供应商同步虽然 QPS 不高，却可能一次改变数百万条券码。

可以先定义以下变量：

| 符号 | 含义 | 示例假设 |
| --- | --- | --- |
| V | 日活跃商品或库存单元数 | 1,000,000 |
| R | 每个单元日均展示读取次数 | 100 |
| q | 读取请求中需要精确可售判断的比例 | 20% |
| U | 日均有效 Reserve 次数 | 2,000,000 |
| p | 峰值系数，峰值分钟量 / 日均分钟量 | 20 |
| k | 一次操作触及的事实与投影写入数 | 3–8 |

用于规划的假设值应注明用途，避免读者把估算结果当成系统已经承诺的容量。读请求的日均规模可以近似为 V × R，精确判断流量为 V × R × q；峰值分钟的 Reserve 量约为 U ÷ 1440 × p（次/分钟）。再除以 60 得到该分钟内的平均每秒请求数；秒级突发与单个热点的流量仍需分别测量。若 1% 的库存单元承载 50% 的 Reserve，就不能只用全局平均值评估数据库锁竞争。

容量估算至少要拆成四条线：

1. **在线读取线**：Check、商品展示和搜索过滤，关注缓存命中、p99 延迟、热点 key 和回源比例。
2. **在线承诺线**：Reserve、Confirm、Release，关注单实体串行化、事务时间和失败重试。
3. **异步变更线**：Outbox、投影、供应商同步和清理任务，关注积压年龄、批次大小和重放速度。
4. **治理线**：对账、审计和重建，关注扫描范围、锁影响、读放大和恢复窗口。

例如，Reserve 峰值为 5,000 次每秒，并不意味着数据库需要稳定承受 5,000 次每秒的随机更新。如果其中 80% 集中在 100 个热点库存单元上，每个单元的有效更新实际上接近串行队列；此时增加数据库副本只能改善读，不能消除写热点。可行的办法包括按库存单元排队、提前分桶、分散券码池、限制单用户并发或把热点商品切成多个独立的库存分区，但每一种方法都会改变分配、审计或公平性语义。

数据规模也需要估算保留周期。台账条数大致为：

```text
daily_ledger_rows =
    daily_reserve
  + daily_confirm
  + daily_release
  + daily_adjustment
  + daily_reconciliation
```

如果每个操作平均追加多条事件，保留三年后，台账规模会明显大于当前库存余额表。可以采用冷热分层、按月分区和归档索引，但归档不能让审计链断裂；旧操作至少应能通过操作号、库存单元和时间范围查询到摘要、原始位置与校验和。

容量估算的结论只能在假设成立时使用。上线前需要用热点分布、批量导入、消费者积压、数据库故障和缓存重建进行压测；上线后要用真实指标校正 p、k 和集中度。Google 的上线实践指出，系统的过载行为难以靠预估确定，需要用负载测试观察实际反应。[[7]](#ref-7) Redis 的 cache-aside 示例说明 TTL 与回源重建怎样影响读负载。[[8]](#ref-8) 在此基础上，本例将展示缓存、持久扣减和异步传播分别压测，记录各路径上可能产生不可逆承诺的操作。

<a id="1226-slo-分解与错误预算"></a>

<a id="13111-slo-分解与错误预算"></a>
库存系统不应只设置一个“接口 p99 小于多少毫秒”的总 SLO，因为 Check、Reserve、Confirm 和 Release 的业务重要性不同。可以把 SLO 分解为：

| 能力 | 可用性目标 | 延迟目标 | 允许的失败形态 |
| --- | --- | --- | --- |
| Check | 高 | 最低 | 返回有界陈旧或确认中 |
| Reserve | 高但需保护热点 | 中 | 明确拒绝、排队或未知 |
| Confirm | 高 | 中 | 可查询、可重试、不可重复 |
| Release | 重点保证收敛 | 可异步 | 进入释放中或对账 |
| Reconcile | 持续运行 | 不要求在线低延迟 | 延迟但不能静默丢失 |

例如，Check 即使有少量陈旧，只要明确 freshness，就可能不违反用户承诺；Reserve 如果返回成功但事实无法证明，则是安全性事故；Release 延迟几分钟可能影响可售量，但如果有明确的 RELEASE_PENDING 和补偿，通常可以通过活性指标治理。SLO 应与错误预算绑定：预算消耗过快时，优先关闭非关键展示、降低新 Reserve 或冻结高风险库存，而不是继续追求所有接口的表面成功率。

错误预算还要按商品和租户隔离。一个低价值、低热度商品的投影延迟不应消耗高价值限量资源的全部预算；一个租户的错误重试不能拖垮其他租户。多维 SLO 会增加监控和运营成本，但它更接近库存风险的实际分布。

SLO 的分母也必须定义清楚。Reserve 成功率应以收到有效命令为分母，还是以通过资格校验的命令为分母；未知结果算失败、处理中还是单独统计；供应商超时是否归平台失败。若分母含义不固定，团队可能通过改变错误分类来“改善”指标，却没有改善实际可靠性。所有业务指标都应保留原始 outcome，派生报表只负责聚合。


<a id="1314-不变量与本地事实约束"></a>
### 16.1.4 不变量与本地事实约束

<a id="1315-库存桶不变量与一致性分层"></a>

<a id="1318-库存桶操作语义与不变量"></a>
对于数量制库存，可以用几个状态桶表示生命周期：

```text
total = available + booking + locked + sold + damaged_or_invalid
sellable = available
```

其中：

- total 是当前库存基线，不等于永远可售；
- available 是在当前范围、时间窗口和业务规则下可以被新订单预占的量；
- booking 是已经被 Reservation 占用但还没有最终确认的量；
- locked 是被活动、风控、运营或异常处理暂时隔离的量；
- sold 是已经确认成交、出库、发码或进入不可逆履约的量；
- damaged_or_invalid 是损坏、失效、作废或质量检查不通过的量，不应重新进入可售池。

所有桶不得出现不符合领域规则的负数。对于供应商库存，平台的 supplier_stock 可能只是最近一次观察值，不能在没有 provider booking 的情况下被宣称为平台已经锁定的资源。对于无限库存，total 不参与数量恒等式，但系统仍然需要记录资格、限流、配额、履约和审计状态。

操作语义必须比字段名更强：

| 操作 | 它承诺什么 | 它不承诺什么 | 典型幂等键 |
|---|---|---|---|
| Check | 在某一时刻观察到可能可售 | 不为调用方保留资源 | 查询条件或版本 |
| Reserve | 以原子条件把可售变成预占 | 不代表已经支付或履约 | reservation_id |
| Confirm | 把预占推进到成交/履约确认 | 不代表下游所有副作用完成 | confirm_operation_id |
| Release | 使仍可释放的预占归还可售或进入终态 | 不允许旧世代盲目加库存 | release_operation_id |
| Lock | 将一部分可售隔离 | 不等于订单预占 | lock_operation_id |
| Refund | 按售后规则处理已确认资源 | 不必然恢复原码、原座位或原供应商资源 | refund_id |
| Adjust | 由授权人员修改基线并留下理由 | 不可绕过不变量和审批 | adjustment_id |

Check 和 Reserve 的差异是库存系统最常被忽略的边界。两个请求都先 Check 到“还有 1”，再分别执行普通更新，便产生典型的 Check-Then-Act 竞态。中文工程资料也用库存超发案例说明，读取和扣减分离会让两个并发请求同时看到充足库存，最终把数量扣成负数[[9]](#ref-9)。所以商品详情页的库存展示可以调用 Check，但创单必须以 Reserve 的原子结果为准。

<a id="1224-一致性分层"></a>

<a id="1319-一致性分层"></a>
库存系统不应该笼统地说“最终一致”或“强一致”，而应按操作回答：

| 层级 | 需要的保证 | 例子 | 允许延迟 |
|---|---|---|---|
| 单库存单元的并发安全 | 不能两个请求同时成功占用最后一份资源 | Reserve、Code CAS | 同步返回 |
| 同一请求的重试一致 | 重试不会生成第二个预占或第二条确认 | 网络超时后重复 Reserve | 同一操作窗口 |
| 跨系统业务收敛 | 订单、支付、库存最终进入可解释状态 | 订单取消触发 Release | 秒到分钟 |
| 查询模型新鲜度 | 展示数据不会超过声明的陈旧窗口 | 商品页可售数量 | 由 SLO 定义 |
| 账本可恢复 | 热视图丢失后可以重建 | Redis 重启 | 允许冻结一段时间 |

“强一致”只适用于明确的边界，例如在一个数据库事务中更新同一个 inventory_unit 的可售桶和 Reservation；它不能自动覆盖 Redis、供应商、支付和消息系统。分布式系统的正确设计不是把所有东西都宣称为强一致，而是把安全性要求放到最小的同步边界，把可恢复性和可追踪性放到异步边界。

<a id="1225-容量估算从承诺速率而不是页面流量开始"></a>


<a id="1322-核心表与约束"></a>

<a id="1322-核心表模型"></a>
下面的表名和字段是公开示例，不对应任何内部系统。此例以 MySQL 8.x 为前提，使用生成列为日期维度建立唯一键：有日期时保存 MySQL 对 DATE 的规范字符串表示，没有日期时保存 `NO_DATE`。MySQL DATE 的规范字符串是 `YYYY-MM-DD`，因此不会与 `NO_DATE` 冲突。

```sql
CREATE TABLE inventory_unit (
  inventory_unit_id BIGINT PRIMARY KEY,
  product_id        BIGINT NOT NULL,
  sku_id            BIGINT NOT NULL,
  scope_type        VARCHAR(32) NOT NULL,
  scope_id          VARCHAR(64) NOT NULL,
  unit_type         VARCHAR(32) NOT NULL,
  management_type   VARCHAR(32) NOT NULL,
  deduct_timing     VARCHAR(32) NOT NULL,
  supplier_id       BIGINT NOT NULL DEFAULT 0,
  batch_id          BIGINT NOT NULL DEFAULT 0,
  calendar_date     DATE NULL,
  calendar_date_key VARCHAR(10) GENERATED ALWAYS AS (
    COALESCE(CAST(calendar_date AS CHAR), 'NO_DATE')
  ) STORED,
  status            VARCHAR(32) NOT NULL,
  inventory_epoch   BIGINT NOT NULL DEFAULT 1,
  created_at        DATETIME NOT NULL,
  updated_at        DATETIME NOT NULL,
  UNIQUE KEY uk_unit_scope (
    product_id, sku_id, scope_type, scope_id,
    batch_id, calendar_date_key, supplier_id
  )
) ENGINE = InnoDB;
```

这样一来，同一组业务维度下的无日期库存都使用唯一键值 `NO_DATE`；有日期库存按规范日期字符串区分，不依赖 MySQL 唯一索引对 NULL 的行为，也不占用任何合法 DATE 值。`inventory_epoch` 是库存单元的世代号。活动重置、全量重建或灾备切换时递增它，任何旧预占、旧释放和旧投影都必须带上旧 epoch；写入新世代时直接拒绝。它解决的是“旧操作写入新库存”的问题，不等价于数据库行版本。

```sql
CREATE TABLE stock_balance (
  inventory_unit_id BIGINT PRIMARY KEY,
  total_qty        BIGINT NOT NULL DEFAULT 0,
  available_qty    BIGINT NOT NULL DEFAULT 0,
  booking_qty      BIGINT NOT NULL DEFAULT 0,
  locked_qty       BIGINT NOT NULL DEFAULT 0,
  sold_qty         BIGINT NOT NULL DEFAULT 0,
  invalid_qty      BIGINT NOT NULL DEFAULT 0,
  balance_version  BIGINT NOT NULL DEFAULT 0,
  inventory_epoch  BIGINT NOT NULL,
  projection_watermark BIGINT NOT NULL DEFAULT 0,
  updated_at       DATETIME NOT NULL,
  CONSTRAINT ck_non_negative
    CHECK (
      total_qty >= 0 AND available_qty >= 0
      AND booking_qty >= 0 AND locked_qty >= 0
      AND sold_qty >= 0 AND invalid_qty >= 0
    )
) ENGINE = InnoDB;
```

生产环境还应在应用层验证：

```text
total_qty =
  available_qty
  + booking_qty
  + locked_qty
  + sold_qty
  + invalid_qty
```

数据库 CHECK 约束是最后一道保护，不能替代领域服务对状态迁移的校验。每次迁移都应记录桶的 delta，例如 Reserve 是 available=-2, booking=+2，而不是写一条没有来源的“库存减 2”。

```sql
CREATE TABLE inventory_reservation (
  reservation_id    VARCHAR(64) PRIMARY KEY,
  inventory_unit_id BIGINT NOT NULL,
  order_intent_id   VARCHAR(64) NOT NULL,
  demand_line_id    VARCHAR(64) NOT NULL,
  business_generation BIGINT NOT NULL DEFAULT 1,
  order_id          VARCHAR(64) NULL,
  quantity          BIGINT NOT NULL,
  inventory_epoch   BIGINT NOT NULL,
  status            VARCHAR(32) NOT NULL,
  version           BIGINT NOT NULL DEFAULT 0,
  reserve_expire_at DATETIME(6) NULL,
  window_closed_at  DATETIME(6) NULL,
  reserve_operation_id VARCHAR(64) NULL,
  confirm_operation_id VARCHAR(64) NULL,
  release_operation_id VARCHAR(64) NULL,
  lease_owner       VARCHAR(64) NULL,
  lease_epoch       BIGINT NOT NULL DEFAULT 0,
  lease_expire_at   DATETIME(6) NULL,
  request_hash      CHAR(64) NOT NULL,
  created_at        DATETIME(6) NOT NULL,
  updated_at        DATETIME(6) NOT NULL,
  UNIQUE KEY uk_intent_demand_generation (
    order_intent_id, demand_line_id, inventory_unit_id, business_generation
  ),
  KEY idx_order_unit (order_id, inventory_unit_id),
  KEY idx_expire (status, reserve_expire_at),
  KEY idx_recovery (status, lease_expire_at),
  CONSTRAINT ck_reservation_quantity CHECK (quantity > 0),
  CONSTRAINT ck_reservation_generation CHECK (business_generation > 0)
) ENGINE = InnoDB;
```

预占在创单前归属 `order_intent_id`，Bind 后补 `order_id`；不以订单是否存在判定预占能否建行。此例在一个数据库路由内以意图、需求行、库存单元、授权业务轮次唯一；多租户部署须先把租户纳入意图作用域。相同内容可以属于不同意图，`request_hash` 只比较同身份的参数，不全局唯一。相同需求的网络重试与 Worker 接管复用轮次，新的购买授权才分配下一轮并保留旧终态；拆出的资源槽使用稳定子需求行号，不能只靠 `order_id + unit` 把多行合并。

Redis 路径先把预占行写为 `RESERVE_PENDING` 并保存原操作号、参数和恢复租约；Lua 之后再完成事实提交。Confirm 也先保存 `confirm_operation_id` 和 `CONFIRMING` 意图，再调用 Redis。SQL 直写路径不经过这两个远程待定阶段。`RELEASING` 必须保存释放操作号、已获准的关闭依据和租约；这些字段使进程退出后仍能发现未完成操作，不表示外部动作已成功。

```sql
-- rsd-example: bind-sql
UPDATE inventory_reservation
SET order_id = :order_id, version = version + 1, updated_at = CURRENT_TIMESTAMP(6)
WHERE reservation_id = :reservation_id
  AND order_intent_id = :order_intent_id
  AND order_id IS NULL AND status = 'RESERVED'
  AND window_closed_at IS NULL
  AND reserve_expire_at > CURRENT_TIMESTAMP(6);
```

Bind 零行时从主库读取原行：归属意图和订单都一致则返回第一次结果，不再递增版本；已绑定他单、已关闭或失效则报告业务冲突。绑定只更新预占行；若同事务还改余额，也必须服从下述锁序。

```sql
CREATE TABLE stock_ledger (
  ledger_id       BIGINT PRIMARY KEY AUTO_INCREMENT,
  operation_id    VARCHAR(64) NOT NULL,
  inventory_unit_id BIGINT NOT NULL,
  reservation_id  VARCHAR(64) NULL,
  aggregate_version BIGINT NOT NULL,
  change_type     VARCHAR(32) NOT NULL,
  inventory_epoch BIGINT NOT NULL,
  total_delta     BIGINT NOT NULL DEFAULT 0,
  invalid_delta   BIGINT NOT NULL DEFAULT 0,
  available_delta BIGINT NOT NULL DEFAULT 0,
  booking_delta   BIGINT NOT NULL DEFAULT 0,
  locked_delta    BIGINT NOT NULL DEFAULT 0,
  sold_delta      BIGINT NOT NULL DEFAULT 0,
  before_payload  JSON NOT NULL,
  after_payload   JSON NOT NULL,
  reason          VARCHAR(256) NOT NULL,
  operator_type   VARCHAR(32) NOT NULL,
  created_at      DATETIME NOT NULL,
  UNIQUE KEY uk_operation (operation_id),
  UNIQUE KEY uk_unit_version (inventory_unit_id, aggregate_version),
  KEY idx_reservation (reservation_id, created_at)
) ENGINE = InnoDB;
```

stock_ledger 只允许追加，不允许通过 UPDATE 把过去的错误覆盖掉。纠正错误要追加冲正或修复流水，记录原因、操作者和关联任务。这样对账才能区分原始事实、补偿事实和人工调整。 六个 delta 覆盖 total、available、booking、locked、sold、invalid；before/after_payload 同时保存版本化完整桶快照用于复核，不能以未定义 JSON 推断恢复正确。

```text
桶序(total,available,booking,locked,sold,invalid)，初始(10,10,0,0,0,0)
Reserve 2: (0,-2,+2,0,0,0)
Confirm 1: (0,0,-1,0,+1,0)
Release 1: (0,+1,-1,0,0,0)
Invalid 1: (0,-1,0,0,0,+1)
Adjust +3: (+3,+3,0,0,0,0)
结果(13,11,0,0,1,1)，各存量桶之和=13
```

```sql
CREATE TABLE inventory_outbox (
  event_id        VARCHAR(64) PRIMARY KEY,
  aggregate_id    VARCHAR(64) NOT NULL,
  aggregate_version BIGINT NOT NULL,
  event_type      VARCHAR(64) NOT NULL,
  payload         JSON NOT NULL,
  status          VARCHAR(16) NOT NULL,
  retry_count     INT NOT NULL DEFAULT 0,
  next_retry_at   DATETIME NULL,
  lease_owner     VARCHAR(64) NULL,
  lease_expire_at DATETIME NULL,
  last_error      VARCHAR(512) NULL,
  created_at      DATETIME NOT NULL,
  sent_at         DATETIME NULL,
  UNIQUE KEY uk_aggregate_event (
    aggregate_id, aggregate_version, event_type
  ),
  KEY idx_dispatch (status, next_retry_at, lease_expire_at)
) ENGINE = InnoDB;
```

Outbox 的 event_id 必须稳定。Relay 发送成功但还没来得及标记 SENT 时，重启可能再次发送同一事件；这不是 Outbox 失败，而是至少一次投递下的正常窗口。消费者要按 event_id 或 aggregate_id + aggregate_version 去重。Kafka 官方文档也提醒，at-least-once 允许重复，exactly-once 需要同时说明发布和消费两端的边界，不能只看一句产品宣传[[10]](#ref-10)。

<a id="1243-mysql-cas锁定读和批量投影"></a>


<a id="1323-本地并发控制与批量投影"></a>

<a id="1323-mysql-cas锁定读和批量投影"></a>
对于不需要 Redis 热路径的数量库存，先校验数量为有上界的正整数。以下为 Reserve 本地事务内的 SQL 片段。冻结、开放和预占采用同一锁序：先锁 `inventory_unit`，核验当前状态为 ACTIVE 且世代相同，再更新 `stock_balance`。冻结须持有同一单元锁才能改变状态。

```sql
-- rsd-example: reserve-sql
SELECT status, inventory_epoch FROM inventory_unit
WHERE inventory_unit_id = :unit_id FOR UPDATE;
-- 在同一事务内更新；所有余额写者先持有单元锁。
UPDATE stock_balance AS b
JOIN inventory_unit AS u ON u.inventory_unit_id = b.inventory_unit_id
SET b.available_qty = b.available_qty - :qty,
    b.booking_qty = b.booking_qty + :qty,
    b.balance_version = b.balance_version + 1,
    b.updated_at = CURRENT_TIMESTAMP
WHERE b.inventory_unit_id = :unit_id
  AND u.status = 'ACTIVE'
  AND u.inventory_epoch = :epoch AND b.inventory_epoch = :epoch
  AND :qty > 0 AND b.available_qty >= :qty;
```

冻结在单元锁内返回；余额更新影响一行后，同事务写入预占、流水和 Outbox，提交才是成功。零行更新须区分余额不足、冻结或世代冲突。这里的正常预占已由同一单元锁串行裁决，不再使用锁前取得的客户端余额版本误拒合法请求；管理调账仍可要求显式 expected_version。所有余额写者必须服从同一锁序：单元、余额、预占、操作/流水；跨单元按 ID 升序。若有写者不能遵守此协议，应另给锁内读取版本的 CAS 变体与冲突重试，不能混用前提。

SQL 直写单元的终结片段如下。调用方先在同一事务按单元、余额、预占顺序锁定三行；取得全部锁后，另起一条 `SELECT CURRENT_TIMESTAMP(6)` 取得 `:decision_at`，再绑定下面的命名参数。不要把可能先等锁的 UPDATE 自身的 NOW 当成获锁时刻。应用核验调用主体、原意图、订单归属、数量和授权关闭依据；Release 必须已持久化不可逆的关闭凭据，不能因远程查询一次未付款就签发。以下片段为普通当前世代路径，旧世代按恢复协议隔离处理。

```sql
-- rsd-example: confirm-sql
UPDATE stock_balance AS b
JOIN inventory_reservation AS r ON r.inventory_unit_id = b.inventory_unit_id
SET b.booking_qty = b.booking_qty - r.quantity,
    b.sold_qty = b.sold_qty + r.quantity,
    b.balance_version = b.balance_version + 1,
    r.status = 'CONFIRMED', r.version = r.version + 1,
    r.confirm_operation_id = :operation_id,
    b.updated_at = :decision_at, r.updated_at = :decision_at
WHERE r.reservation_id = :reservation_id AND r.order_id = :order_id
  AND r.status = 'RESERVED' AND r.version = :expected_version
  AND r.window_closed_at IS NULL AND r.reserve_expire_at > :decision_at
  AND r.inventory_epoch = :epoch AND b.inventory_epoch = :epoch
  AND b.booking_qty >= r.quantity;
```

```sql
-- rsd-example: release-sql
UPDATE stock_balance AS b
JOIN inventory_reservation AS r ON r.inventory_unit_id = b.inventory_unit_id
SET b.booking_qty = b.booking_qty - r.quantity,
    b.available_qty = b.available_qty + r.quantity,
    b.balance_version = b.balance_version + 1,
    r.status = 'RELEASED', r.version = r.version + 1,
    r.release_operation_id = :operation_id,
    b.updated_at = :decision_at, r.updated_at = :decision_at
WHERE r.reservation_id = :reservation_id
  AND r.status IN ('RESERVED', 'RELEASING') AND r.version = :expected_version
  AND (r.status = 'RESERVED' OR (r.lease_owner = :lease_owner
       AND r.lease_epoch = :lease_epoch AND r.lease_expire_at > :decision_at))
  AND r.window_closed_at IS NOT NULL
  AND r.inventory_epoch = :epoch AND b.inventory_epoch = :epoch
  AND b.booking_qty >= r.quantity;
```

多表 UPDATE 的成功受影响行数按本例连接器语义为两行（余额与预占各一行），零行后锁下重读原终态；相同操作已完成返回历史结果，否则区分冲突与待查。同事务追加对应 Ledger 与 Outbox 后才提交，任一步失败整体回滚。Confirm 与 Release 共享预占状态和版本，一方提交后另一方不能再迁移原版本。已确认后的退款另写逆向流水，不把原预占从 CONFIRMED 改回可确认状态。

如果一次事务需要先读取再更新相关行，可以使用 SELECT ... FOR UPDATE 或 FOR SHARE 这样的锁定读。MySQL 文档明确指出，普通 SELECT 在同一事务中并不自动阻止其他事务修改刚刚读到的行，锁定读提供了额外保护[[11]](#ref-11)；同时，默认隔离级别下的一致性读与锁定读使用不同语义，设计者不能把二者混成一个“读到最新值”的承诺[[12]](#ref-12)。

批量投影要避免长事务：

1. 用状态和租约批量领取一小批 Outbox 或 Document；
2. 在本地事务中更新连续版本；
3. 快速提交；
4. 提交后发送外部消息或更新 Redis；
5. 结果未知时保留原 operation_id，不新建一条可能重复的操作。

投影消费者应记录 projection_watermark。只有当某个库存单元的 Balance 已处理到目标事件版本，才可以把它与 Redis 快照比较；拿旧 Balance 和新 Redis 直接比较，会把正常的投影延迟误判成库存泄露。

<a id="1244-redis-热视图和库存世代"></a>


<a id="1315-热视图券码权威与世代"></a>
### 16.1.5 热视图、券码权威与世代

<a id="1324-热视图与库存世代"></a>

<a id="1324-redis-热视图和库存世代"></a>
Redis 适合承接高并发读写，但它的定位应是热路径执行层和查询投影。一个数量库存的示例 key 可以是：

```text
rsd-contract: redis-keys
inventory:{inventory_unit_id}:qty
inventory:{inventory_unit_id}:reservation:{reservation_id}
inventory:{inventory_unit_id}:reservation_due
```

三个键的首对大括号都是同一库存单元的 Redis Cluster hash tag，预占标识只作为第二个键的普通后缀。`rsd-contract` 首行是样例提取标记，不是 Redis key。单元状态与 epoch 保存在主 Hash，不再维护另一套独立 guard/epoch 键。到期索引为 ZSET，只发现候选，不自动释放。

主库存 Hash 至少包含：

```text
available
booking
locked
sold
status
epoch
balance_version
```

Reservation 记录至少包含：

```text
operation_id
quantity
epoch
status
reserve_expires_at
```

预占 ID 与单元 ID 编码在键中；脚本写入的五个字段如上，归属意图、绑定订单、版本与终结证据由持久预占保存。`balance_version` 服务于已提交投影水位，Lua 不把它递增当作数据库提交。

酒店房晚在 Redis 的准入检查要同时核对资源世代与重复操作；即使脚本成功，也要查询持久预占是否已经提交，才能向结算证明可支付。Redis 脚本语义和短脚本约束见官方说明[[13]](#ref-13)；分层依据见[快速预处理与最终事实](../part01/11-high-concurrency-hotspot-governance.md#933-快速预处理层不是最终事实源)。

<a id="1245-券码池的权威性"></a>


<a id="1325-券码池的权威性"></a>

券码池必须支持从事实重建热队列。示例结构如下：

```sql
CREATE TABLE inventory_code_00 (
  code_id          BIGINT PRIMARY KEY,
  batch_id         BIGINT NOT NULL,
  inventory_unit_id BIGINT NOT NULL,
  code_cipher      VARBINARY(1024) NOT NULL,
  code_hash        CHAR(64) NOT NULL,
  status           VARCHAR(32) NOT NULL,
  reservation_id   VARCHAR(64) NULL,
  allocation_slot  BIGINT NULL,
  order_id         VARCHAR(64) NULL,
  inventory_epoch  BIGINT NOT NULL,
  version          BIGINT NOT NULL DEFAULT 0,
  expire_at        DATETIME NULL,
  created_at       DATETIME NOT NULL,
  updated_at       DATETIME NOT NULL,
  UNIQUE KEY uk_batch_hash (batch_id, code_hash),
  KEY idx_pool (batch_id, status, code_id),
  UNIQUE KEY uk_reservation_slot (reservation_id, allocation_slot),
  KEY idx_order (order_id)
) ENGINE = InnoDB;
```

Redis List 只保存 code_id，不保存明文 code_cipher。预占前先按 `reservation_id + allocation_slot` 查已提交归属并核对请求指纹；同一数量预占的各码位使用稳定槽号 1..quantity。该预占的所有码位路由到同一事实分片，由唯一约束裁决重复并发；若允许跨分片，则必须增加权威分配目录，不能宣称局部唯一约束覆盖全局。不存在原分配时，才从队列弹候选并执行条件更新：

```sql
-- rsd-example: code-reserve-sql
UPDATE inventory_code_00
SET status = 'BOOKING',
    reservation_id = :reservation_id,
    allocation_slot = :allocation_slot,
    order_id = :order_id,
    version = version + 1,
    updated_at = CURRENT_TIMESTAMP
WHERE code_id = :code_id
  AND inventory_unit_id = :unit_id
  AND status = 'AVAILABLE'
  AND inventory_epoch = :epoch;
```

更新成功并提交才算该码位锁定。唯一键竞争失败先回滚并锁定读原码位，不能继续锁第二个码。每轮候选最多尝试 32 次（本例的治理参数，不是通用性能结论），耗尽后持久化未完成槽位并返回待重建/重试，不丢失已锁码的责任。陈旧候选进入有界修复记录；世代不一致停止该批次准入并启动重建，而不是弹光整个队列。Redis 丢失后，Worker 可以按批次和状态索引扫描 AVAILABLE 码重新填充热队列。

<a id="1246-台账余额和投影的恢复关系"></a>


<a id="1316-恢复依赖与存储演进"></a>
### 16.1.6 恢复依赖与存储演进

<a id="1326-恢复依赖与存储演进"></a>

<a id="1326-台账余额和投影的恢复关系"></a>
Balance 表适合快速判断当前数量，但它的单行数值不一定能解释“为什么是这个数”。Ledger 适合解释变化，却不一定适合承担每次在线读。Reservation 连接了库存事实和订单意图，Outbox 连接了本地提交和外部传播。四者的恢复关系可以概括为：

```text
initial_balance
  + sum(committed unique ledger deltas including reversals)
  = reconstructed balance

reconstructed balance
  + active reservation allocation
  + projection watermark
  = query model at a known version
```

公式只是概念模型，不能直接把所有流水相加。Ledger 需要区分授权调账、预占、确认、释放、退款和无效事件；同一个 operation_id 的重复事件只计一次；被拒绝的命令不能改变余额；不同 epoch 的投影事件不能跨世代相加。对账程序应明确事件过滤规则，并输出“使用了哪些版本、忽略了哪些事件、是否存在缺口”。

调账是最容易破坏恢复能力的操作。系统不应提供“把 available 改成 100”这种没有上下文的管理接口，而应要求：

- adjustment_id 和审批人；
- 调整前快照及其版本；
- 增量或目标值的业务原因；
- 关联工单、批次、供应商或盘点证据；
- 调整后的 Ledger 事件；
- 对投影、订单和报表的影响范围。

库存校正命令指定目标绝对值和 expected_version。本例先比较版本，匹配才写入；不匹配则读取当前状态，由管理员重新确认。执行前还要逐项检查 Redis 接口条件。对多个关联键操作时，先用相同 hash tag 确保它们落在同一槽。[[14]](#ref-14) pipeline 可以连续发出多条命令而无需逐条等待响应，因此可用来缩短往返时间；版本比较与写入仍须作为一次条件更新执行。[[15]](#ref-15) 如果用 HINCRBY 调整差额，要在写入前核对原值、增量和结果是否位于 64 位有符号整数范围。[[16]](#ref-16) 恢复记录分别保存脚本版本、数据版本和运行环境，以便复核操作当时采用的约束。

归档须保留按业务身份查原结果的索引、不可变载荷校验和与恢复版本边界。先验证归档可读取并核对摘要，再清理在线副本；券码、供应商凭证和用户信息按权限加密脱敏，不能以审计名义扩大敏感数据副本。

世代切换先冻结新 Reserve，再核查全部未决动作。旧世代已付款/已确认与仍有效预占逐笔保留归属，不批量改成新世代；只有已证明可用的额度和 AVAILABLE 码可按迁移记录转入新世代。旧命令不得修改新余额，旧 Confirm/Release 由原世代恢复账裁决，无法履约则移交退款/核查。恢复守恒后才开放新世代。

查询投影与热路径执行 Hash 分开：普通事件只能更新查询键，不能把旧绝对余额写回承接 Lua 的 Hash。执行 Hash 仅在冻结、清空待定意图并取同一权威版本后安装，重放仍校验 epoch/连续版本。第 11 章预处理只是准入，不是第二次权威扣减。

<a id="1247-索引分片与批量导入"></a>

<a id="1327-索引分片与批量导入"></a>
设计库存表索引时，应先梳理状态迁移和治理任务各自用哪些字段定位记录。在线 Reserve 通常按 inventory_unit_id 读取并条件更新；过期清理按 state、expires_at 和租约字段扫描；对账按 aggregate_id、epoch、version 读取；券码导入按 batch_id、code_hash 和 status 批量处理。索引列顺序应匹配最常用的过滤条件，否则所谓“有索引”仍可能扫描大量无关记录。

本章 DDL/Lua 是单库存单元示例；分段属于另一个变体，需要显式 segment 身份、额度转移账与跨段路由，不由当前 uk_unit_scope 自动提供。热点库存的分片有三种常见语义：

| 分片方式 | 优点 | 代价 |
| --- | --- | --- |
| 按 inventory_unit_id | 语义简单，单资源易串行化 | 单一热点商品仍可能集中 |
| 按资源桶或码段 | 分散写竞争，可并行处理 | 需要跨桶汇总和公平分配 |
| 按租户、渠道或区域 | 隔离流量和配额 | 跨范围调拨与组合预占复杂 |

分片键一旦进入 operation_id、事件分区和缓存 key，就会影响长期演进。不能只根据当前热点选择一个随机 hash；如果未来需要按渠道冻结、按区域对账或按批次回收，分片键必须保留这些维度，或提供从聚合 ID 到分片位置的稳定目录。

批量导入也应走状态机。文件上传成功只表示原始材料已保存；解析完成、字段校验通过、重复码检查完成、写入事实库、投影预热和发布资格分别对应不同阶段。批量任务需要 batch_operation_id、行号、错误原因、成功数量、失败数量和可重试位置。重试从断点继续时，已经成功的行必须按 code_hash 或行级 operation_id 去重。

大批量写入不能长时间占用在线扣减需要的锁。可以先导入到 staging 表，再分批转入正式表；每批提交后发布版本事件；最后经过数量、校验和与抽样读取校验才把批次置为 ACTIVE。批次半成品不应进入可售投影。若导入中途取消，已写入的码进入 INVALID 或 CANCELED，并保留导入文件摘要，不能简单删除后让审计记录看起来像从未发生。

分区和归档还会改变查询语义。跨分区的“当前可售总量”可能需要读取多个版本，不能把不同时间的分片结果直接相加；重建任务应先确定快照边界，再在同一个边界内读取各分片。容量、索引和分片选择应通过真实热点和批量恢复压测确认，不应只凭单表基准推导整个库存系统的 SLO。


<a id="132-预占确认与终结协议"></a>
## 16.2 预占、确认与终结协议

<a id="133-预占确认释放与过期"></a>

图 15-2：预占确认和释放互斥；确认后的回补另记逆向事实。

```mermaid
flowchart TD
    A["可用"] -->|预占| R["已预占"]
    R -->|确认| C["已确认 · 原预占终态"]
    R -->|主动释放| L["已释放 · 原预占终态"]
    R -->|到期并通过核验| L
    X["符合回补规则的退款"] --> Y["独立回补动作"]
    Y --> Z["回补流水 · 引用原确认记录"]
```

<a id="1231-库存单元的组合键"></a>

资源身份确定后，需要证明正常迁移与超时、过期和确认竞争共同保留不变量。参与方给出的明确状态，是协调者继续交易或执行补偿的依据。

<a id="1321-资源身份管理方式与扣减时机"></a>
### 16.2.1 资源身份、管理方式与扣减时机

<a id="1331-资源身份管理方式与扣减时机"></a>

<a id="1331-库存单元的组合键"></a>
库存对象的真正主键通常不是单一 sku_id，而是多个维度的组合：

```text
inventory_unit_id =
  product_id
  + sku_id
  + scope_type / scope_id
  + channel_id
  + calendar_date / time_slot
  + batch_id
  + supplier_id
```

示例 DDL 用 scope_type/scope_id 表达仓库或渠道配额；若渠道与仓库必须同时独立计量，应增加组合范围目录及唯一维度，不宣称现有单 scope 同时表示两者。不是每个品类都需要所有字段，但字段含义必须先存在于模型中。没有 scope 的数量制模型，接入仓库和渠道隔离时只能新增特判；没有 batch 的券码模型，无法解释码的有效期、来源和导入批次；没有 supplier_id 的外部库存模型，无法在多个供应商之间区分确认结果。

建议把库存单元拆成以下实体：

| 实体 | 作用 | 权威字段 | 主要写入者 |
|---|---|---|---|
| InventoryUnit | 定义承诺对象和策略 | 单元 ID、范围、单位类型、管理方式 | 库存创建/运营 |
| InventoryBatch | 表达批次、有效期和来源 | 批次状态、开始/结束时间、来源、版本 | 批次管理/导入 |
| StockBalance | 当前数量投影 | 各状态桶、版本、epoch | 事务或投影消费者 |
| Reservation | 一次订单占用 | reservation、订单、数量、过期时间、状态 | Reserve/Confirm/Release |
| StockLedger | 不可变变化流水 | operation、前后值、delta、原因、操作者 | 每次有效迁移 |
| InventoryDocument | 业务命令和意图 | 命令类型、业务参数、聚合版本 | 命令入口 |
| InventoryCode | 唯一券码的事实归属 | code hash、密文、状态、订单 | 码池/履约 |
| SupplierBooking | 外部预订和确认映射 | provider request、状态、重试信息 | 供应商适配器 |
| OutboxEvent | 可靠事件发送意图 | event ID、聚合版本、payload、发送状态 | 业务本地事务 |

这些实体可以物理上放在同一个数据库，也可以分库分表，但职责不能混淆。StockBalance 能快速回答“当前投影是多少”，却不能替代 StockLedger 解释“为什么变成这样”；InventoryDocument 能驱动恢复，却不应被当成已经成功扣减的证据，除非它对应的状态迁移和流水已经提交。

<a id="1232-管理方式单元类型与扣减时机"></a>

<a id="1332-管理方式单元类型与扣减时机"></a>
把品类差异拆成正交维度，比按品类复制服务更容易演进。

```text
ManagementType:
  SELF_MANAGED       平台自管数量和流水
  SUPPLIER_MANAGED   平台保存观察/预订映射，供应商负责外部事实
  UNLIMITED          不维护有限数量，但维护资格、配额和审计

UnitType:
  QUANTITY           整数数量
  CODE               唯一券码或卡密
  TIME_SLOT          日期/时段名额
  SEAT               场次 + 座位/舱位
  BUNDLE             多个子单元组合

DeductTiming:
  ON_RESERVE         下单时预占
  ON_PAYMENT         支付成功后确认
  ON_FULFILLMENT     出库、发码或出票时确认
  ON_SUPPLIER_CONFIRM 外部供应商确认后确认
```

策略可以表示为：

```text
InventoryStrategy =
  ManagementType
  + UnitType
  + Scope
  + DeductTiming
  + Reversibility
```

例如：

- SELF_MANAGED + QUANTITY + GLOBAL + ON_RESERVE：数据库 CAS 或 Redis Lua 数量预占；
- SELF_MANAGED + CODE + BATCH + ON_RESERVE：Redis 只取 code_id，数据库完成码状态 CAS；
- SUPPLIER_MANAGED + TIME_SLOT + DATE + ON_SUPPLIER_CONFIRM：本地快照、实时刷新和 provider booking；
- UNLIMITED + NONE + REGION + ON_FULFILLMENT：不扣库存数量，但检查地区、供应商额度和履约状态；
- BUNDLE + MULTI_UNIT + CHANNEL + ON_RESERVE：按稳定顺序预占多个单元，失败后逆序补偿。

<a id="1233-库存状态机"></a>


<a id="1322-状态迁移与前后置不变量"></a>
### 16.2.2 状态迁移与前后置不变量

<a id="1332-状态迁移与前后置不变量"></a>

状态名只有在迁移条件明确时才有约束力。下面把资源状态与每次命令的前后置条件合并检查，避免凭一次读取到的状态作出并发决定。

<a id="1333-库存状态机"></a>
数量库存的状态应说明库存单元能否接受新预占，也应记录每笔预占的处理进度。释放明确成功时记为 RELEASED，释放结果未知或发生世代冲突时转入 RECONCILE_REQUIRED，由对账确定结果。

图 15-3：库存单元须满足资格才能启用，冻结后需校验事实与投影才能恢复。启用期间，预占可确认或释放，释放未决时由对账裁决，售后回补另受规则约束。

库存单元生命周期：

```mermaid
stateDiagram-v2
    [*] --> CREATED
    CREATED --> READY: 创建与校验完成
    READY --> ACTIVE: 上线资格满足
    ACTIVE --> FROZEN: 差异或运维门闩
    FROZEN --> REBUILDING: 领取重建租约
    REBUILDING --> ACTIVE: 事实与投影校验通过
    ACTIVE --> RETIRED: 停止新预占
```

单笔预占生命周期（单元冻结不抹掉既有预占）：

```mermaid
stateDiagram-v2
    [*] --> RESERVE_PENDING: Redis路径持久意图
    RESERVE_PENDING --> RESERVED: 热路径与事实确认
    [*] --> RESERVED: SQL路径Reserve
    RESERVED --> CONFIRMING: 持久确认意图
    CONFIRMING --> CONFIRMED: 事实提交
    RESERVED --> CONFIRMED: SQL路径Confirm
    RESERVED --> RELEASING: 获授权关闭
    RELEASING --> RELEASED: 释放明确成功
    RELEASING --> RECONCILE_REQUIRED: 结果未知
    CONFIRMING --> RECONCILE_REQUIRED: 核查原确认
    RECONCILE_REQUIRED --> RELEASED: 释放证据
    RECONCILE_REQUIRED --> CONFIRMED: 确认证据
    CONFIRMED --> [*]
    RELEASED --> [*]
```


FROZEN 不是失败的同义词，而是系统拒绝继续扩大风险的保护状态。冻结期间可以允许查询和对账，但不应继续接受新 Reserve、普通调账或没有证据的 Release。RELEASING 也不能直接解释为“已经加回库存”；它表示释放意图已产生但最终结果尚未确认。

<a id="1234-批次有效期和券码状态"></a>

<a id="1337-状态迁移的前置条件与后置不变量"></a>
状态机应为每条迁移列出前置条件、需要提交的事实与后置不变量，评审者据此判断命令能否执行以及结果是否完整。以数量库存为例，Reserve 的前置条件不仅是 available_qty >= quantity，还包括库存单元处于 ACTIVE、epoch 一致、调用方具备资格、operation_id 未被其他参数占用、预占数量不超过单次上限。后置条件则是 available 减少、booking 增加、Reservation 进入 RESERVED、版本递增、Outbox 已生成。

可以为每个命令写出三元组：

| 命令 | 前置条件 | 后置不变量 |
| --- | --- | --- |
| Reserve | ACTIVE、数量足够、版本匹配、操作未完成 | available + booking + locked + sold = total - invalid |
| Confirm | Reservation=RESERVED、订单归属正确、确认窗口未关闭且锁内裁决时刻严格早于截止 | booking 减少、sold/committed 增加、同一资源不能再次确认 |
| Renew | RESERVED、窗口未关闭、锁内未到期，订单有授权续占依据 | 原操作号去重，版本与新截止同事务提交；不重开已关闭轮次 |
| Release | Reservation=RESERVED 或 RELEASING、释放权限正确 | 释放数量最多回到对应 epoch 的 available |
| Adjust | 有审批、expected_version 匹配、原因完整 | 调整前后差异有 Ledger，不能绕过负数和上限 |
| Freeze | 发现漂移或人工门闩打开 | 新 Reserve 被拒绝，查询和恢复路径仍可用 |

不变量还需要考虑并发快照。Confirm 读取到 RESERVED 并不等于它可以直接写 CONFIRMED；它必须用状态和版本一起作为条件。Release 也不能只看 expires_at，因为订单可能已经在另一个事务中完成 Confirm。两个命令都使用 state = RESERVED AND version = expected_version，只有一个能够推进，另一个重新读取终态。

跨库存单元的组合操作需要额外的不变量。例如套餐包含 1 个券码和 1 个服务名额，系统可能允许一段时间内只有券码已预占，但最终进入 CONFIRMED 前两者必须都绑定同一 order_id。Saga 的中间状态要能被查询；如果在超时后只看到一个子 Reservation，没有编排记录就无法知道应当释放它还是等待另一个步骤。

状态机应禁止“万能更新接口”。允许任意状态互相转换的管理脚本会让所有线上证明失效。即使为了应急，也应提供有限的人工命令，例如 ForceRelease、FreezeUnit、RebuildProjection，并在命令中保存理由、审批和前置版本。这些人工命令属于模型中显式定义的高权限分支，仍须遵守各自的状态守卫与审计要求。

<a id="1251-端到端架构"></a>


<a id="1323-批次券码与组合资源差异"></a>
### 16.2.3 批次、券码与组合资源差异

<a id="1333-批次券码与组合资源差异"></a>

<a id="1334-批次有效期和券码状态"></a>
批次是多个具有共同属性的库存资源的集合，例如生产日期、供应商批次、面值、有效期规则、导入来源或加密密钥版本。批次状态可以定义为：

```text
CREATED -> IMPORTING -> ACTIVE -> EXPIRED
                         |
                         +-> INVALID / CANCELED
```

只有批次属性有效、商品售卖窗口有效、码导入完成且可售数量大于 0 时，批次才可以进入 ACTIVE。已经产生销售事实的批次不应直接篡改属性；如果有效期或供应商来源发生变化，应创建新版本或新批次，并通过新的命令留下关系。

券码的状态比数量桶更细：

图 15-4：券码按唯一身份预占，取消或超时且尚未展示时才可回到可用池。发放后的券码走核销或作废路径。

```mermaid
stateDiagram-v2
    [*] --> AVAILABLE
    AVAILABLE --> BOOKING: 唯一预占
    BOOKING --> SOLD: Confirm/发放
    BOOKING --> AVAILABLE: 超时/取消且未展示
    AVAILABLE --> LOCKED: 质量/运营/供应商锁定
    AVAILABLE --> EXPIRED: 到期
    AVAILABLE --> INVALID: 校验失败
    SOLD --> REDEEMED: 核销
    SOLD --> VOIDED: 作废/售后
```

SOLD 之后不能凭退款把原码放回 AVAILABLE。数字资源一旦被用户看到或交给下游，回滚数量并不等于回滚资源；后续动作应是作废、补发、退款或人工核损。Redis List 中的元素只能是 code_id，不能把明文码放进热队列，因为内存、监控、日志和排障链路都可能成为泄露面。

<a id="1235-营销库存渠道库存和组合库存"></a>

<a id="1335-营销库存渠道库存和组合库存"></a>
营销库存经常被误解成另一份完全独立的商品库存。更准确的模型是：营销规则拥有“谁有资格使用”和“活动限额”，库存系统负责把活动配额、普通库存和订单占用作为多个可验证的资源协调起来。

例如一个限量优惠包含普通库存 100 个、活动配额 20 个和渠道配额 5 个。一次活动预占至少有两种实现：

1. 先锁定活动配额，再从普通库存预占；某步明确拒绝且意图终止，按原身份逆序释放已知占用；未决先查询；
2. 预先把活动配额从普通可售中切出，活动期间只在一个活动库存单元上扣减。

第一种灵活但跨资源补偿复杂；第二种路径简单但需要在活动变更时重新计算可售边界。两者都必须保存来源：这 1 个预占来自哪一个活动锁定、哪一个订单和哪一个库存世代。不能只根据 SKU 和数量猜测释放对象。

组合库存也一样。例如“套餐 = 1 张券 + 1 个服务名额 + 1 个供应商配额”，应先建立统一的 reservation_id，再按确定顺序完成子预占。明确无法完成且意图终止时，释放已知成功的可逆子资源，未决操作先查原身份；如果某个子资源不可逆，则 Saga 进入人工或向前恢复，而不是伪造“全局回滚成功”。Seata 的中文 Saga 文档特别强调，正向和补偿服务都需要业务开发者实现，补偿还要处理空补偿和防悬挂[[17]](#ref-17)。

<a id="1236-四种库存类型的共同模型与差异"></a>

<a id="1336-四种库存类型的共同模型与差异"></a>
数量、券码、供应商和无限库存之所以可以放进一个领域模型，不是因为它们都能用同一个表，而是因为它们都能回答同一组问题：资源的权威事实是什么、一次 Reserve 产生哪一种承诺、Confirm 是否可逆、Release 需要哪些证据、事实如何映射到可售投影。

| 维度 | 数量库存 | 券码库存 | 供应商库存 | 无限库存 |
| --- | --- | --- | --- | --- |
| 资源单位 | 数量桶 | 单个码或码段 | 外部批次或配额 | 资格规则 |
| Reserve 事实 | 数量从 available 移到 reserved | 码状态从 AVAILABLE 到 RESERVED | 外部预留号或本地待确认 | 记录资格占用或直接通过 |
| Confirm 事实 | RESERVED 到 CONFIRMED | 码绑定订单并进入 SOLD；兑换另记核销事实 | 外部确认号 | 订单或权益事实 |
| Release 难点 | 版本与数量不能错加 | 原码是否可再次使用 | 外部释放是否成功 | 防止滥用和重复权益 |
| 主要失败 | 并发扣减、负数 | 重复分配、敏感信息泄露 | 超时、漂移、供应商限流 | 资格绕过、规则不一致 |
| 可售投影 | available - safety_buffer | AVAILABLE 码数量 | 最近一次确认的可售上限 | 规则计算结果 |

统一接口并不意味着统一实现。数量库存可以用 CAS，券码需要唯一状态迁移，供应商库存需要外部状态查询，无限库存需要规则评估。若把券码当成数量直接扣减，可能出现数量正确但实际分配相同码；若把供应商库存当成本地余额，可能把供应商暂时未知误报为零或无限；若把无限库存完全跳过 Reservation，又可能失去防重复领取和审计能力。

统一模型还应保留策略版本。例如 inventory_unit 的 strategy_type 从 QUANTITY 改成 CODE，不应直接覆盖历史记录；应创建新的策略版本或新库存单元，并将老单元置为 RETIRED。这样，历史订单可以按当时的策略解释，重放任务也不会用今天的实现解释昨天的事实。策略版本和数据世代是两个概念：策略版本回答“用什么规则处理”，epoch 回答“这一组投影属于哪一轮事实”。

<a id="1237-状态迁移的前置条件与后置不变量"></a>


<a id="1324-发布资源初始化与交易链路"></a>
### 16.2.4 发布、资源初始化与交易链路

<a id="1334-发布资源初始化与交易链路"></a>

资源类型先决定可承诺对象，发布链路再决定何时允许承诺。只有初始化已就绪的资源才进入正常交易，发布成功而库存未知的商品仍需要停留在不可预订状态。

<a id="1338-端到端架构"></a>
库存服务可以按以下方式组织。同步路径只承担必须立即知道的结果，异步路径负责传播、投影、重试、对账和恢复。

图 15-5：库存 API 分别接入关系型事实库、Redis 热路径和供应商适配器。Outbox 驱动投影更新，扫描与对账覆盖事实库、热视图和供应商侧。

```mermaid
flowchart LR
    U[用户/订单编排] --> API[Inventory API]
    API --> V[资格/版本校验]
    V --> CMD[Document Command]
    CMD --> DB[(Relational Fact Store)]
    API --> HOT[Redis Lua Hot Path]
    HOT --> RES[Reservation Record]
    DB --> OUT[Transactional Outbox]
    OUT --> RELAY[Outbox Relay]
    RELAY --> MQ[Message Broker]
    MQ --> PROJ[Balance/Query Projector]
    PROJ --> DB
    PROJ --> HOT
    API --> SUP[Supplier Adapter]
    SUP --> EXT[External Supplier]
    SWEEP[TTL/Delay/Sweep/Reconcile] --> DB
    SWEEP --> HOT
    SWEEP --> SUP
    DB --> AUDIT[Ledger and Audit]
    AUDIT --> OBS[Metrics/Trace/Alert]
```

图中的关系型事实库保存命令状态、预占关联、不可变流水和 Outbox；Redis 保存当前热视图和幂等执行记录；消息系统负责至少一次传播；Supplier Adapter 隔离外部协议、超时、熔断和结果查询。任何一个投影都应该能够被删除后重建，任何一个外部调用都应该有明确的未知结果状态。

<a id="1252-创建库存与商品发布"></a>

<a id="1339-创建库存与商品发布"></a>
库存创建不是在商品保存时随手插入一行数字，而是一条可重试的命令：

```text
CreateInventory
  -> 校验 product/sellable 版本和库存策略
  -> 生成 inventory_unit_id、batch_id、inventory_epoch
  -> 创建 Document
  -> 初始化 Balance / code pool / supplier snapshot
  -> 写 Ledger（如果有初始数量）
  -> 写 Outbox: InventoryInitialized / InventoryInitFailed
  -> 异步预热 Redis、导入券码或启动供应商同步
```

创建结果应区分：

- CREATED：命令已接受，尚未完成初始化；
- READY：本地事实和必要投影已完成，可进入上线可售判断；
- ACTIVE：商品、库存、价格、履约和供应商资格都满足；
- PARTIAL：部分批次或码导入完成，需要异步继续；
- FAILED_RETRYABLE：外部或基础设施错误，可以用同一命令重试；
- FAILED_MANUAL：输入或数据冲突，需要人工处理。

商品发布成功不等于库存可以售卖。例如码批次尚未导入、供应商尚未确认、渠道库存未分配或可售时间尚未开始时，库存仍应返回不可售原因。把所有条件合成一个 sellable_projection 可以改善交易体验，但这个投影必须携带版本和失效时间，不能成为新的无来源事实。

<a id="1253-数量制的正常交易链路"></a>

<a id="13310-数量制的正常交易链路"></a>
以一个需要支付前锁定的数量制库存为例：

图 15-6：订单编排先按稳定操作号持久化 PENDING 意图，库存再更新 Redis 热视图。预占记录、流水和 Outbox 持久提交后，订单编排才可创建支付单。

```mermaid
sequenceDiagram
    participant C as Client
    participant O as Order Orchestrator
    participant I as Inventory
    participant R as Redis
    participant D as Fact Store
    participant P as Payment
    participant W as Sweep

    C->>O: Submit(idempotency_key)
    O->>D: persist PENDING intent + stable operation_id
    O->>I: Reserve(reservation_id, unit, qty)
    I->>R: Lua check + move available -> booking
    R-->>I: RESERVED or known duplicate
    I->>D: commit Reservation + Ledger + Outbox
    D-->>I: 可支付资格 after durable RESERVED confirmation
    I-->>O: reserve success
    O->>P: Create payment after eligibility
    P-->>O: paid callback (may repeat)
    O->>I: Confirm(confirm_operation_id)
    I->>R: Lua booking -> sold
    I->>D: Confirm Ledger + Outbox
    D-->>I: CONFIRMED
    Note over W,D: Due index / Delay / DB Sweep，TTL does not release stock
```

真正的 Reserve 不是“检查一下 Redis 还有没有”，而是一次具备幂等性的状态迁移。应用层可以先创建 reservation_id，但不能在 Redis 失败后生成新的 ID 重新扣减；否则第一次请求可能已经成功，第二个 ID 会造成重复占用。

Redis 与 MySQL 之间没有共同事务：先在事实库以稳定 `operation_id` 保存 PENDING 意图，再调用 Redis，最后由 MySQL 提交 Reservation、流水和 Outbox。此后才允许创建支付单。超时沿用原 reservation_id、operation_id、数量和 epoch；操作标记不可因 TTL 丢失。状态丢失时冻结单元，处理全部待定意图后按事实重建，详见[部分执行决策表](#1371-投影漂移对账与重建)。

支付回调也必须以状态机为准。第一次回调推动 RESERVED -> CONFIRMING -> CONFIRMED；同一回调重试返回第一次的结果；如果 Reservation 已经 RELEASED，则返回业务冲突并触发订单/支付人工策略，不能因为回调晚到而重新增加 sold。

<a id="1254-支付前的最终库存资格"></a>


<a id="1325-支付资格过期与取消裁决"></a>
### 16.2.5 支付资格、过期与取消裁决

<a id="1335-支付资格过期与取消裁决"></a>

支付资格与过期释放会竞争同一预占。裁决必须由库存所有者根据状态和版本完成；结算只能查询和请求迁移，不能依据页面时间直接判定资源已经释放。

<a id="13311-支付前的最终库存资格"></a>
商品页展示的库存和支付页的 Check 都有时间窗口竞态。若业务不能接受“支付成功后才发现库存不足”，就必须把最终库存资格确认放在创建支付单之前：

```text
提交订单
  -> 价格/营销/风控校验
  -> 创建 INIT Document 和 reservation_id
  -> Redis 快速预占（可选）
  -> 关系型主库 CAS 确认 available >= qty
  -> 同事务写 Reservation + Reserve Ledger + Outbox
  -> 提交成功后才创建支付单
  -> 支付回调只负责 Confirm
```

这个流程的代价是一次额外的数据库往返和热点行竞争。可以用分段库存、固定分片、批量 CAS、支付授权后 capture 或排队模式缓解，但不能通过“先让用户付款，再异步看库存”把风险转给用户。Amazon 对幂等 API 的工程经验也强调，重试只有在操作副作用可以被安全识别和去重时才有意义[[18]](#ref-18)；支付和库存都属于不能依靠猜测修复的副作用。

<a id="1255-超时取消和释放"></a>

<a id="13312-超时取消和释放"></a>
释放是最常见也最容易被低估的库存操作。至少应有三道触发：

1. Redis 到期索引或扫描，尽快发现过期；Reservation 操作标记不得因 TTL 自动删除；
2. 延时任务，在订单进入待支付时安排一次低延迟触发；
3. 数据库 Sweep，周期扫描所有 RESERVED 且 reserve_expire_at < now 的记录，作为完整性后盾。

延时任务可以丢失、重复或延迟，所以它不能作为唯一事实来源。Redis 中的 `reserve_expires_at` 只用于到期发现，不设置会自动删除幂等标记的 TTL；操作标记至少保留到数据库已记录终态且超过约定的重试保留期，清理时仍以数据库状态为依据。超过保留期的客户端重试必须先按 `operation_id` 查询数据库终态，不能绕过事实库直接再次调用 Reserve。Sweep 只发现候选，订单/编排所有者先按支付意图与在途尝试制定停止成交、续占或继续等待的决定，再以预占版本向资源域申请。一次“未付款”查询不能与下一秒的扣款原子互斥。关闭决定持久化后写不可逆窗口标记；普通 Confirm 不能绕过它，迟到资金成功由订单安排退款/核查。已过截止不能新建续占来复活旧轮次。

```text
RESERVED + 已授权关闭凭据
  -> CAS 写 RELEASING、release_operation_id、lease_owner/epoch/expire_at
  -> 查询同一 epoch 的 Redis 预占
  -> RESERVED：执行同操作号的幂等 Release
  -> RELEASED：核对归属后补齐事实
  -> CONFIRMED：不得加回，转 RECONCILE_REQUIRED 查原确认意图
  -> KEY_MISSING / EPOCH_MISMATCH / timeout：RECONCILE_REQUIRED
```

扫描还必须领取租约过期的 RESERVE_PENDING、CONFIRMING、RELEASING；接管递增 lease_epoch，所有结果提交都校验 owner、世代与版本，旧工作者不得结转。Redis 已 Confirm 而数据库未完成时，先恢复原确认事实，不能以 Sweep 把 booking 再释放。核查预算耗尽后登记负责人、下一次检查时点和升级时限；人工态不是删除未决责任。SQL 直写单元直接执行本章释放片段，无需等待 Redis。
只有 Redis 明确返回释放成功，或者冻结重建已经把该 Reservation 计入权威结果，才能写 RELEASED Ledger。没有证据证明“从未扣减”时，不能直接忽略；没有证据证明“已经扣减”时，也不能再执行一次扣减。结果未知首先是状态，不是失败码。

<a id="1256-降级模式"></a>


<a id="1326-降级异步边界与用户承诺"></a>
### 16.2.6 降级、异步边界与用户承诺

<a id="1336-降级异步边界与用户承诺"></a>

<a id="13313-降级模式"></a>
降级策略必须按风险排序：

| 故障 | 严格模式 | 有条件模式 | 禁止行为 |
|---|---|---|---|
| Redis 不可用 | 切到数据库 CAS 或拒绝 Reserve | 仅冷门库存使用数据库路径 | 先返回成功再等恢复 |
| 主库不可用 | 不创建支付资格 | 只提供陈旧查询 | 使用旧快照放行新订单 |
| 消息堆积 | 同步事实仍可处理，限制新流量 | 降低非关键事件频率 | 无限重试和无限扩容 |
| 供应商超时 | 返回确认中或失败 | 查原预订；有幂等保证才按原键重试 | 把超时当作无货或有货 |
| 对账发现偏差 | 冻结单元并重建 | 无风险的查询继续 | 直接加减差值 |

Google SRE 对过载的建议是，系统应在无法提供完整结果时考虑更低成本的降级结果，极端情况下快速返回错误也比继续放大负载更安全[[5]](#ref-5)。库存系统的“降级结果”不能是一个未经确认的成功；它可以是“库存确认中”“请稍后重试”或“该供应商暂时不可用”。

<a id="1257-正常路径与异常路径的同一张状态表"></a>

<a id="13314-正常路径与异常路径的同一张状态表"></a>
系统设计文档如果只画正常时序图，评审者很难判断异常时的责任归属。可以把关键阶段压缩成一张状态表，要求每个状态都有进入条件、允许动作和终态证据：

| 阶段 | 进入条件 | 允许动作 | 终态证据 | 失败后的归宿 |
| --- | --- | --- | --- | --- |
| INIT | 客户端提交有效命令 | 校验、取消 | Document 已记录 | 参数错误或可重试 |
| RESERVE_PENDING | 开始分配资源 | 原子预占、超时 | Reservation + Ledger | 未知、释放或人工 |
| RESERVED | 资源已隔离 | Confirm、Cancel、查询 | 预占版本与过期时间 | Confirm 或 Release |
| CONFIRMING | 下游结果已到达 | 验证归属、提交 | Confirm Ledger | 重试或人工 |
| CONFIRMED | 承诺已完成 | 履约、售后、审计 | 订单与资源绑定 | 按售后规则处理 |
| RELEASING | 释放意图成立 | 状态 CAS、恢复投影 | Release Ledger | 对账或冻结 |
| RECONCILE_REQUIRED | 结果无法判断 | 查询、重放、人工 | 对账证据 | RELEASED、CONFIRMED 或拒绝 |

这张表还有一个用途：识别“不可达状态”。例如，如果 RESERVE_PENDING 没有超时处理，Redis 超时后它会永久占用在线操作；如果 CONFIRMING 没有查询接口，支付重复回调只能靠人工猜测；如果 RECONCILE_REQUIRED 能被普通重试直接跳过，系统就可能绕过对账保护。

每个状态的 API 返回也要与状态机一致。RESERVED 不应返回“已购买”，CONFIRMING 不应返回“已发码”，RELEASING 不应返回“库存已恢复”。如果前端为了简化只显示三种颜色，后台仍要保留完整状态，因为客服、对账和恢复任务需要更细的证据。

跨系统时序图还应标出提交点。请求发送到 Redis 不等于事实提交；数据库提交后 Outbox 生成才表示本地事实已接管异步传播；下游确认事件被事实库接收后，才表示外部副作用达到业务要求。把这些点画出来，可以在评审时直接讨论网络断开发生在哪一条箭头上，以及对应的查询和补偿是谁负责。

<a id="1258-同步路径异步路径与用户承诺"></a>

<a id="13315-同步路径异步路径与用户承诺"></a>
同步路径的每一个步骤都会增加请求延迟，但也会减少用户看到“未知”的概率；异步路径可以提高吞吐，却要求系统长期维护处理中状态、查询接口和补偿队列。设计时可以把动作分成三类：

| 动作 | 适合同步完成的部分 | 适合异步完成的部分 |
| --- | --- | --- |
| Reserve | 资格判断、资源隔离、操作结果 | 搜索更新、统计、通知 |
| Confirm | 预占状态推进、订单归属校验 | 履约通知、报表、外部回执 |
| Release | 释放意图和状态 CAS | 缓存修复、历史归档、对账 |
| Provider booking | 幂等请求提交或已有结果读取 | 轮询、超时查询、人工升级 |
| Adjust | 审批和本地事实写入 | 多级投影、报表刷新 |

“同步完成”也不能只按 HTTP 返回判断。一次 Reserve 返回成功，至少要说明成功的是哪一层：是本地事实已提交、Redis 已扣减、外部供应商已锁定，还是仅仅接收了一个异步命令。API 可以用 outcome、state、resource_id、version 和 next_action 字段把这些含义表达出来：

```json
{
  "outcome": "ACCEPTED",
  "state": "RESERVE_PENDING",
  "reservation_id": "res_30001",
  "source_version": 42,
  "next_action": "POLL_STATUS",
  "status_url": "/inventory/operations/op_50001"
}
```

如果调用方只接受 SUCCESS/FAILURE 两个枚举，服务会被迫把 ACCEPTED、UNKNOWN、RETRYABLE_FAILURE 和 BUSINESS_REJECT 混成一个值，最终导致调用方错误重试或错误展示。将结果类型扩展为 ACCEPTED、COMMITTED、REJECTED、UNKNOWN、MANUAL_REQUIRED，可以让订单、支付和客服分别采取正确动作。

异步消费者也要有优先级。释放、取消和风险冻结通常比展示统计重要；一个消费者组长时间处理推荐刷新，不应阻塞库存状态收敛。可以为事件设置 category、priority、deadline 和 retry_class，并把不同类别放入不同队列或分区。队列拆分会增加运维成本，但它把“核心恢复”和“非关键刷新”从同一条拥塞链路中分开。

排队本身也会改变公平性。按用户排队可以防止单个用户占满线程，按商品排队可以保护热点资源，按租户排队可以隔离大客户；但队列过长时必须返回预计等待或明确拒绝，不能让请求无限悬挂。排队记录仍然要带 operation_id，消费者重启后不能因为重新入队生成新的业务意图。

对于高价值、不可逆的资源，宁愿把用户留在“确认中”，也不应在缺少事实证据时返回已确认。对于可补充、低风险的资源，可以在容量允许时使用异步履约，但仍需保留最终失败和人工补发路径。同步/异步的选择由资源可逆性、用户等待容忍度、下游协议和补偿能力共同决定，而不是由“微服务都应该异步”这种口号决定。


<a id="133-并发裁决热点与外部供给"></a>
## 16.3 并发裁决、热点与外部供给

<a id="134-并发控制热点与吞吐边界"></a>
<a id="135-外部库存与供应商协作"></a>

图 15-7：权威预占形成持久凭证，供订单确认或释放。

```mermaid
flowchart LR
    N0["入口保护"]
    N1["权威条件预占"]
    N2["持久凭证"]
    N3["订单引用"]
    N4["确认或释放"]
    N0 --> N1
    N1 --> N2
    N2 --> N3
    N3 --> N4
```

<a id="1261-数量制热点库存"></a>


图 15-8：供应商未知按原请求号查询并交接人工恢复。

```mermaid
flowchart LR
    N0["供应商请求"]
    N1["外部受理状态"]
    N2["按请求号查询"]
    N3["本地事实与时限"]
    N4["对账或人工"]
    N0 --> N1
    N1 --> N2
    N2 --> N3
    N3 --> N4
```

<a id="1271-command-api-的共同字段"></a>

并发策略的代价随资源类型而变化。下面先讨论本地操作裁决，再将同一身份带到外部查询、事件交接和多资源补偿；热点优化必须保留未知结果的解释路径。

<a id="1331-热点原子操作与命令身份"></a>
### 16.3.1 热点原子操作与命令身份

<a id="1341-数量制热点与原子操作"></a>

<a id="1341-数量制热点库存"></a>
数量制最容易实现，但也是最容易因为热点而失控的类型。基础 Redis Lua 脚本至少应完成以下操作：

1. 检查库存单元处于 ACTIVE；
2. 检查请求 epoch 与 key epoch 一致；
3. 检查 Reservation 是否已存在；
4. 检查可售量是否足够；
5. 移动 available -> booking；
6. 保存 Reservation 数量、操作 ID、epoch 和过期时间；
7. 返回明确结果码。

下面的脚本演示 Redis 热视图中的 Reserve 原子迁移。调用方必须先在事实库持久化 PENDING 意图，且只有 MySQL 随后确认 Reservation、流水和 Outbox 后才可把结果作为支付资格。Redis 中的库存 Hash 由事实库投影初始化，`status` 必须是 `ACTIVE`。操作标记不设置自动过期；超时重试复用同一组参数，Redis 状态重建前冻结该单元并处理完所有待定意图。

```lua
-- KEYS[1]: inventory:{inventory_unit_id}:qty
-- KEYS[2]: inventory:{inventory_unit_id}:reservation:{reservation_id}
-- KEYS[3]: inventory:{inventory_unit_id}:reservation_due
-- ARGV[1]: quantity
-- ARGV[2]: expected_epoch
-- ARGV[3]: reserve_expires_at (Unix timestamp; for due scanning)
-- ARGV[4]: operation_id
local stock_key = KEYS[1]
local reservation_key = KEYS[2]
local due_key = KEYS[3]
local qty = tonumber(ARGV[1])
local expected_epoch = ARGV[2]
local reserve_expires_at = tonumber(ARGV[3])
local operation_id = ARGV[4]

if not qty or qty <= 0 or qty % 1 ~= 0 then
  return {-2, 'INVALID_QUANTITY'}
end
local max_exact_integer = 9007199254740991
if qty > max_exact_integer then
  return {-2, 'INVALID_QUANTITY'}
end
if not operation_id or operation_id == '' then
  return {-5, 'INVALID_OPERATION_ID'}
end
if not reserve_expires_at or reserve_expires_at <= 0 then
  return {-6, 'INVALID_EXPIRY'}
end
if reserve_expires_at % 1 ~= 0 then
  return {-6, 'INVALID_EXPIRY'}
end

local stock_type = redis.call('TYPE', stock_key).ok
local reservation_type = redis.call('TYPE', reservation_key).ok
local due_type = redis.call('TYPE', due_key).ok
if stock_type ~= 'hash' then
  return {-9, 'INVALID_STOCK_KEY'}
end
if reservation_type ~= 'none' and reservation_type ~= 'hash' then
  return {-7, 'CORRUPT_RESERVATION'}
end
if due_type ~= 'none' and due_type ~= 'zset' then
  return {-10, 'INVALID_DUE_INDEX'}
end

if redis.call('EXISTS', reservation_key) == 1 then
  local existing_operation_id =
    redis.call('HGET', reservation_key, 'operation_id')
  local existing_quantity =
    tonumber(redis.call('HGET', reservation_key, 'quantity') or '')
  local existing_epoch = redis.call('HGET', reservation_key, 'epoch')
  local existing_expiry =
    tonumber(redis.call('HGET', reservation_key, 'reserve_expires_at') or '')
  if not existing_operation_id then
    return {-7, 'CORRUPT_RESERVATION'}
  end
  if existing_operation_id == operation_id
    and existing_quantity == qty
    and existing_epoch == expected_epoch
    and existing_expiry == reserve_expires_at then
    return {1, redis.call('HGET', reservation_key, 'status') or 'UNKNOWN'}
  end
  return {-3, 'RESERVATION_CONFLICT'}
end

local status = redis.call('HGET', stock_key, 'status')
if status ~= 'ACTIVE' then
  return {-8, 'INVENTORY_NOT_ACTIVE'}
end

local epoch = redis.call('HGET', stock_key, 'epoch')
if not epoch or epoch ~= expected_epoch then
  return {-4, 'EPOCH_MISMATCH'}
end

local function parse_counter(raw)
  if not raw or not string.match(raw, '^%d+$') then return nil end
  if #raw > 1 and string.sub(raw, 1, 1) == '0' then return nil end
  local value = tonumber(raw)
  if not value or value > max_exact_integer then return nil end
  return value
end

local available = parse_counter(redis.call('HGET', stock_key, 'available'))
local booking = parse_counter(redis.call('HGET', stock_key, 'booking'))
if not available or available < 0 or available % 1 ~= 0
  or available > max_exact_integer
  or not booking or booking < 0 or booking % 1 ~= 0
  or booking > max_exact_integer - qty then
  return {-11, 'CORRUPT_STOCK_BUCKET'}
end
if available < qty then
  return {-1, 'INSUFFICIENT'}
end

redis.call('HINCRBY', stock_key, 'available', -qty)
redis.call('HINCRBY', stock_key, 'booking', qty)
redis.call('HSET', reservation_key,
  'operation_id', operation_id,
  'quantity', qty,
  'epoch', epoch,
  'reserve_expires_at', tostring(reserve_expires_at),
  'status', 'RESERVED')
redis.call('ZADD', due_key, reserve_expires_at, reservation_key)
return {0, 'RESERVED'}
```

三个 Redis 键使用相同的 {inventory_unit_id} 作为 hash tag。官方文档说明，Lua 脚本运行期间其他命令不能插入。[[13]](#ref-13) 本书于 2026-12-08 用独立 Redis 7.0.8 实例对比两个脚本。令 available 为 10、booking 为字符串 `"0.0"`，尝试预占 3：只用 tonumber 检查的脚本先把 available 减到 7，随后 HINCRBY 在 booking 上报整数错误。读取两字段仍得到 7 和 `"0.0"`，先前的扣减没有撤销。本节所列脚本在首次写入前检查字段类型和值的规范表示，同一输入返回 `-11 CORRUPT_STOCK_BUCKET`，available 保持 10。改用有效计数后首次预占得到 7 和 3，同一操作重放返回已预占结果。该实验只覆盖单实例脚本行为。

`reservation_due` 只发现到期项；Confirm、Release 进入终态时须同时移除索引。执行异常不能当作明确未扣减，应转入未知结果恢复。上述校验不能消除全部运行故障，也不提供与 MySQL 的原子提交。Redis Cluster 对多键操作有同槽约束。[[14]](#ref-14) 热路径的阻塞成本则应在实际数据量下测量，不能按脚本行数估算。

某段耗尽时，展示缓存里的全局余量不能授权 Reserve。库存服务先按原操作 ID 查询预占归属；若结果待定，保持原段绑定，避免换段后重复占用。搬迁或回收额度时，要按转移记录核对来源段扣减、在途数量和目标段入账。重建热视图也要核对这三项，在途额度单列，待目标段确认入账才能重新分配。库存 ADR 据此记录各段耗尽的差异、搬迁与回收的对账成本。入口策略和分段公平性见[第 11.3.2 节](../part01/11-high-concurrency-hotspot-governance.md#1043-最终事实和展示结果分离)。

<a id="1262-券码制库存"></a>


<a id="1351-command-api-的共同字段"></a>

写接口不应暴露“给某字段加 1”这样的底层语义，而应使用强语义命令。以 Reserve 为例：

```json
{
  "request_id": "req_20260921_0001",
  "idempotency_key": "reserve_order_10001_unit_20001",
  "reservation_id": "res_30001",
  "order_id": "order_10001",
  "inventory_unit_id": "unit_20001",
  "quantity": 1,
  "expected_epoch": 7,
  "expire_at": "2026-09-21T12:15:00+08:00",
  "caller": "order-orchestrator",
  "deadline_ms": 500,
  "trace_id": "trace_40001"
}
```

接口实现需要检查：

1. idempotency_key 是否已经处理，若已处理则返回首次结果；
2. 请求参数 hash 是否与第一次一致，防止同一 key 被复用为不同操作；
3. Reservation 是否属于同一订单、库存单元和 epoch；
4. 数量是否为正且不超过调用方权限；
5. deadline 是否已经不足以执行可靠操作；
6. 调用方是否有权使用该渠道、批次和供应商。

Confirm 和 Release 必须引用原 Reservation。仅凭 SKU 和数量，释放请求无法定位预占所属的批次、活动锁定和 epoch。

<a id="1272-query-api-与错误分类"></a>

<a id="1332-券码隔离与资格凭证"></a>
### 16.3.2 券码隔离与资格凭证

<a id="1342-券码领取与隔离"></a>

<a id="1342-券码制库存"></a>
券码库存的扣减单位不是整数，而是一个可以被用户领取、展示、核销或发送给供应商的唯一资源。推荐链路如下：

```text
批量导入/生成
  -> code_cipher 加密存储
  -> code_hash 唯一去重
  -> AVAILABLE 码池
  -> Redis 预热 code_id
  -> Reserve 弹出候选 code_id
  -> MySQL CAS: AVAILABLE -> BOOKING
  -> Confirm: BOOKING -> SOLD
  -> 履约: SOLD -> REDEEMED / VOIDED
```

Redis 弹出和数据库 CAS 之间存在一个窗口：Redis 可以已经删除候选，但数据库更新失败。这个候选不能立刻视为丢失；对账任务可以根据 AVAILABLE 状态重新回填，或者在短时租约到期后恢复。相反，如果数据库 CAS 成功而回填 Redis 失败，码仍然属于 BOOKING，不能因为 Redis 看不到就再次分配。

券码的安全规则至少包括：

1. 热队列只存内部 code_id；
2. 原文只在受控履约边界解密；
3. code_hash 用于去重和排查，不用于恢复明文；
4. 导入任务有批次、操作者、来源和校验摘要；
5. SOLD、REDEEMED 和 VOIDED 不得直接转回 AVAILABLE；
6. 发码接口使用订单/履约幂等键，重复请求返回相同的展示结果或已处理状态；
7. 日志、Trace、监控和客服工具默认不打印明文。

<a id="1263-供应商管理库存"></a>


<a id="1346-资格凭证与敏感数据"></a>

<a id="1347-券码资格凭证与敏感数据"></a>
券码库存的正确性和安全性相互关联。只要明文码被写入日志、缓存、消息或测试数据，攻击者就可能在库存状态正确的情况下提前消耗资源。券码表建议只保存加密密文和不可逆摘要，热队列只保存 code_id；读取明文时在最靠近核销或发放的边界解密，并把访问主体、原因和订单关联到审计记录。

导入、展示和发放应使用不同权限：

| 操作 | 允许读取 | 必须留下的证据 |
| --- | --- | --- |
| 导入 | 原始文件或流式解析内容 | 文件摘要、批次、操作者、行数 |
| Check | 数量和资格状态 | 查询时间、版本和 freshness |
| Reserve | code_id 及不可逆摘要 | reservation_id、订单、epoch |
| Confirm | 单次明文或兑换凭证 | 发放时间、调用者、核销结果 |
| 对账 | 摘要、状态和批次 | 差异原因和修复工单 |

日志、指标和消息中不能直接包含明文码、完整支付信息或供应商密钥。测试环境应使用不可生产兑换的伪造码，并阻止生产快照直接流入开发环境。数据保留期结束后要安全删除密文、密钥引用和临时导出文件；删除操作本身保留摘要和审批记录，以便证明曾经执行过合规清理。

同一个码在状态上只能有一个有效归属，但“码被发放”与“用户已核销”可能是两个不同事实。发放失败后是否可回收、用户复制后是否可撤销、供应商是否允许重新生成，都应由领域规则决定。不要因为数据库里 status 可以改回 AVAILABLE，就默认业务上可以重新销售。


<a id="1333-供应商未知结果与状态映射"></a>
### 16.3.3 供应商未知结果与状态映射

<a id="1343-供应商未知结果与重试边界"></a>

<a id="1343-供应商管理库存"></a>
平台无法把外部供应商的数据库行锁到自己的事务里，所以供应商管理库存必须区分快照、查询和预订三种语义。

| 模式 | 本地保存什么 | 可售依据 | 主要风险 | 失败处理 |
|---|---|---|---|---|
| 定时快照 | 数量、时间、供应商版本 | 未过期快照 | 窗口内库存已被他人消费 | 缩短 TTL、二次确认 |
| 实时查询 | 请求结果和短缓存 | 当前查询结果 | 延迟、限流、结果未知 | 超时标记 unknown，不能盲重试 |
| 供应商推送 | 变更事件和版本 | 最新已知版本 | 推送丢失、乱序、重复 | 版本校验、定期拉全量 |
| Provider booking | 本地映射和外部预订号 | 外部确认号 | 二次确认失败、取消规则差异 | 轮询、补偿、人工队列 |
| 混合模式 | 快照 + 实时 + booking | 按场景分级 | 状态定义复杂 | 文案标注确认等级 |

如果供应商只支持查询，本地 Reserve 只能表示平台暂时接受订单意图，不能宣称外部资源已经锁定；用户界面应显示“确认中”或在支付前完成 provider booking。若供应商保证同一幂等键在约定窗口内只产生一次预订，重试必须复用原键及原参数。若无此协议，保存请求流水、摘要和时间只能帮助查证。结果未知时按原操作查询，不能查证则进入人工核查；只有确认原请求未执行且以后也不会迟到生效，才可重新提交。

对外依赖的重试必须区分“明确未执行”和“可能已执行”。Azure 的 Retry 模式建议针对短暂错误设置有限次数、延迟和退避，而不是把重试当作扩容手段[[19]](#ref-19)；其 Retry Storm 反模式进一步指出，无限或过于密集的重试会阻止故障服务恢复，并把局部故障放大成级联故障[[20]](#ref-20)。供应商库存尤其不能在超时后简单地重复创建预订。

<a id="1264-无限库存和组合库存"></a>


<a id="1345-供应商状态映射"></a>

<a id="1346-供应商协议与本地状态的映射"></a>
供应商接口的难点不只是网络不稳定，而是双方对状态的词义可能不同。平台的 RESERVED 可能只表示“已向供应商发起请求”，供应商的 RESERVED 才表示“外部资源已锁定”；平台的 CONFIRMED 可能表示订单已支付，供应商的 CONFIRMED 可能表示履约已完成。若不建立映射表，两个系统都返回成功时仍可能出现语义错位。

建议把供应商状态映射显式记录：

| 本地状态 | 供应商状态 | 本地允许动作 | 是否能向用户承诺 |
| --- | --- | --- | --- |
| PROVIDER_PENDING | 未知 | 查询、超时转人工 | 否 |
| PROVIDER_REQUESTED | 请求已接收 | 按原请求查询；未知转核查 | 否 |
| PROVIDER_RESERVED | 已预订 | 创建支付或确认 | 视协议而定 |
| PROVIDER_CONFIRMED | 已确认 | 继续履约 | 是，按协议 |
| PROVIDER_RELEASE_PENDING | 取消中 | 查询取消结果 | 否 |
| PROVIDER_RELEASED | 已释放 | 关闭本地预占 | 是，已释放 |
| PROVIDER_UNKNOWN | 超时或不一致 | 冻结新请求、对账 | 否 |

本地系统还要保存 provider_request_id、provider_version、provider_operation_id、请求摘要和最后一次查询时间。如果供应商没有幂等接口，本地不能通过更换 request_id 来“碰碰运气”；应该把一次未知请求放进查询队列，并在供应商规定的窗口内轮询。超过窗口仍未知时，进入人工队列或业务向前恢复。

供应商推送和主动查询可能同时到达。两者都应先比较外部版本或事件时间，再通过本地状态机推进；事件重复只返回已有结果，旧事件不能把已 CONFIRMED 的资源改回 REQUESTED。没有外部版本时，必须定义冲突裁决，例如以供应商查询的明确终态覆盖旧推送，或以人工核验为唯一入口。这个裁决要写进协议适配器，而不是分散在订单、库存和客服代码中。

合同、配额和限流也属于库存约束。供应商可能按租户、商品、时间窗或并发数限制调用；平台应为每个适配器维护本地令牌桶、超时、并发上限和熔断状态。限流时可以延迟非关键查询，但不能让 Release 永久饥饿。供应商 SLA 变化、字段版本变化和状态枚举增加，都应触发契约测试与重新评估，而不是等到线上出现大规模 UNKNOWN。

<a id="1267-券码资格凭证与敏感数据"></a>


<a id="1352-query-api-与错误分类"></a>

查询接口应返回状态来源和新鲜度：

```json
{
  "inventory_unit_id": "unit_20001",
  "sellable_quantity": 12,
  "availability": "AVAILABLE",
  "source": "REDIS_PROJECTION",
  "inventory_epoch": 7,
  "projection_watermark": 18342,
  "observed_at": "2026-09-21T11:59:58+08:00",
  "expires_at": "2026-09-21T12:00:03+08:00"
}
```

错误应按调用方可行动性分类：

| 类别 | 例子 | 调用方动作 |
|---|---|---|
| INSUFFICIENT | 已确认没有足够可售量 | 结束本次 Reserve，展示无货 |
| FROZEN | 单元正在对账/重建 | 不重试同一请求，等待或换资源 |
| STALE | 版本/epoch 已过期 | 重新获取最新版本 |
| SUPPLIER_UNKNOWN | 外部结果未知 | 查询状态，不直接创建新预订 |
| DUPLICATE | 同一幂等键已有结果 | 返回原结果 |
| CONFLICT | 同一 Reservation 参数冲突 | 进入业务错误或人工处理 |
| RETRYABLE | 短暂网络/锁冲突 | 在预算内退避重试 |
| MANUAL_REVIEW | 已发生不可逆或无法自动判断 | 创建人工任务并停止放大 |

Stripe API v1 在端点开始执行后保存首次状态码和响应体；同键重试返回已存结果，同键异参会报错。未通过参数验证或与其他执行冲突的请求不留幂等结果。[[21]](#ref-21) 库存接口可以借用参数绑定原则，并把保留期限设为覆盖订单与补偿窗口。

<a id="1273-系统职责矩阵"></a>

<a id="1334-组合资源选型与补偿边界"></a>
### 16.3.4 组合资源选型与补偿边界

<a id="1344-无限与组合库存的选型"></a>

<a id="1344-无限库存和组合库存"></a>
无限库存不是“不需要库存系统”。例如数字内容、软件授权或实时充值可能没有一个预先装入平台的数量，但仍然有：

- 用户级领取次数；
- 地区、渠道或活动配额；
- 供应商并发限制；
- 风控和反作弊策略；
- 履约请求幂等；
- 供应商回执和失败重试；
- 审计、退款和人工补发。

系统可以把数量扣减替换为资格凭证：

```text
Eligibility Check
  -> quota/risk/provider check
  -> issue fulfillment token
  -> submit provider request idempotently
  -> receive callback or query result
  -> fulfill / compensate / manual review
```

组合库存应把每个子库存作为独立聚合，Saga 编排只保存步骤状态和补偿顺序。不可逆步骤之后，不要用“回滚成功”描述一个实际无法撤销的动作；可以进入“履约完成但退款待处理”“部分成功待补发”等明确终态。

<a id="1265-类型选择表"></a>

<a id="1345-类型选择表"></a>
| 判断问题 | 数量制 | 券码制 | 供应商管理 | 无限库存 |
|---|---|---|---|---|
| 是否需要逐个资源唯一归属 | 否 | 是 | 取决于供应商 | 否 |
| 平台是否拥有最终数量事实 | 通常是 | 码池是 | 否，通常是观察/映射 | 不适用 |
| 热路径 | Lua/CAS/队列 | 取 ID + CAS | 快照/查询/booking | 资格/配额 |
| 主要安全风险 | 超卖和泄露 | 重复发码和明文泄露 | 过期和双重预订 | 履约重复和供应商限额 |
| 释放是否可逆 | 多数可逆 | 展示后可能不可逆 | 取决于供应商 | 取决于履约 |
| 恢复依据 | Ledger/Document | Code 状态 + Ledger | 外部确认 + 映射 | 履约审计/供应商回执 |

选择策略时，先判断“资源是否能被撤回”，再判断“是否需要高并发”。一个可撤回的数量库存可以优先保证吞吐；一个不可撤回的券码和充值请求，即使流量不高，也必须优先保证唯一归属和结果可查。

<a id="1266-供应商协议与本地状态的映射"></a>


<a id="1355-多资源-saga-与补偿边界"></a>

当一个订单同时需要商品库存、活动配额、供应商预订和履约 token 时，推荐用显式编排记录步骤：

```text
Saga:
  1. reserve activity allocation
  2. reserve platform quantity
  3. request supplier booking
  4. create payment eligibility
  5. confirm each successful step

On failure:
  - stop new forward steps
  - compensate completed reversible steps in reverse order
  - mark irreversible steps as manual/forward-recovery
```

补偿不是数据库回滚。它是一个新的业务动作，可能失败、延迟或受到当前状态限制。Saga 理论允许局部事务先提交，但也意味着隔离性不足、补偿可能无法完全撤销。Seata Saga 模式由业务实现正向和补偿服务，并明确说明 Saga 不保证隔离性。[[17]](#ref-17) 其概览同时区分 AT、TCC、Saga 与 XA。[[22]](#ref-22) 本例把补偿执行中和补偿待核查分别告知用户，保留当前已知事实。供应商支持按原请求号查单，仍不足以证明它能参与 TCC。选择协议时可对照[各类跨域协议对参与方的要求](../part01/06-cross-domain-transaction-orchestration.md#64-方案选型同步sagatcc-与-xa)，核实对方能否按约定预留、确认和撤销。

<a id="1276-接口演进兼容性与权限边界"></a>

<a id="1335-事实交接与幂等消费者"></a>
### 16.3.5 事实交接与幂等消费者

<a id="1353-系统职责矩阵"></a>

| 系统 | Owns | May call | Must not decide | 失败交接 |
|---|---|---|---|---|
| 商品中心 | 商品、SKU、发布版本 | Inventory Query/Create | 不决定是否成功预占 | 返回版本冲突 |
| 库存系统 | 可售能力、预占和流水 | 商品、订单、支付、供应商 | 不计算价格和优惠 | Reserve/Confirm/Release 结果 |
| 订单系统 | 订单状态和用户交易意图 | Inventory、Payment、Marketing | 不直接改库存数字 | 以 reservation_id 继续推进 |
| 支付系统 | 授权、扣款、退款 | Order、Inventory 状态查询 | 不决定库存是否充足 | 重复回调按 key 处理 |
| 营销系统 | 活动规则和活动配额 | Inventory、Pricing | 不绕过库存状态机 | 补偿锁定或返回资格失败 |
| 供应商适配器 | 外部协议、重试、回执 | Supplier、Inventory | 不把超时当成功 | Provider booking/unknown |
| 履约系统 | 出库、发码、出票、核销 | Inventory、Order | 不回写任意库存数量 | 以履约事件确认 |
| 消息系统 | 事件传递和保留 | Producers/Consumers | 不替代事实库 | 依靠重投和死信 |
| 对账系统 | 差异检测、冻结、重建建议 | Fact Store、Redis、Supplier | 不无证据修正数字 | 人工门闩和修复流水 |

<a id="1274-outbox事件和消费者幂等"></a>

<a id="1354-outbox事件和消费者幂等"></a>

一个安全的本地事务边界是：

```text
BEGIN
  update InventoryDocument
  update Reservation/Balance
  insert StockLedger
  insert OutboxEvent
COMMIT

Relay:
  claim pending event with lease
  publish the same event_id
  mark SENT only after broker acknowledgement
  on unknown result keep event_id and retry
```

Outbox 解决的是数据库和消息之间的双写丢失窗口，不解决 Redis 和数据库之间的跨系统原子性，也不让消费者获得 exactly-once。消息消费者应把“已处理事件”作为自己的本地事实，或使用聚合版本条件更新。重复 CONFIRMED 事件只能得到已确认结果，不能再次增加 sold；重复 RELEASED 事件只能 ACK，不能再次增加 available。核验生产者这一端，可对照[幂等记录、余额与流水如何在本地事务中提交](../part01/05-reliable-write-invariants.md#54-本地事务与并发控制)，检查任一写入失败时会留下哪些记录。

消息顺序也不是无条件保证。对同一库存单元可以使用稳定分区键和连续 aggregate_version，但消费者仍要拒绝旧版本、缓存未来版本或进入重放队列。Kafka 官方资料对 at-least-once、exactly-once 的讨论说明，发布、日志提交和消费处理是不同问题[[10]](#ref-10)；库存消费者仍然要在自身数据库里实现幂等。

<a id="1275-多资源-saga-与补偿边界"></a>

<a id="1336-兼容性权限与协议演进"></a>
### 16.3.6 兼容性、权限与协议演进

<a id="1356-接口演进兼容性与权限边界"></a>

库存 API 的字段一旦被订单、支付、客服、报表和供应商适配器使用，就会形成事实契约。新增字段通常比修改字段含义安全；把 RESERVED 改解释为 CONFIRMED，哪怕 JSON 结构没有变化，也会破坏消费者状态机。事件也应携带 schema_version、event_id、aggregate_version、occurred_at 和 producer，否则消费者无法判断一个字段缺失是旧版本兼容还是数据损坏。

写接口可以使用以下兼容策略：

| 变化 | 兼容方式 | 需要验证 |
| --- | --- | --- |
| 新增可选字段 | 保持旧默认值 | 老消费者忽略未知字段 |
| 新增状态 | 先扩展消费者，再发布生产者 | 老消费者遇到未知状态的安全降级 |
| 字段改名 | 并行输出一段时间 | 新旧字段是否保持同义 |
| 改变单位 | 新建字段或版本 | 数量、金额、时间单位是否一致 |
| 删除字段 | 先观测读取量，再延迟删除 | 重放历史事件是否仍可解析 |
| 改变失败码 | 保留旧码映射 | 调用方是否会错误重试 |

Reserve、Confirm、Release 需要不同的权限。普通调用方可以发起自己的 Reservation，但不能指定任意 reservation_id 修改他人资源；订单服务可以请求 Confirm，但不能绕过支付校验；运营人员可以冻结商品，但不能直接覆盖 Balance；对账服务可以提交修复建议，真正的 Adjust 需要审批。权限检查应同时验证主体、租户、资源范围、状态和 operation_id 归属。

接口响应还要防止泄露敏感事实。对外可以返回“库存不足”，不一定返回 exact available；券码接口不能把 code_cipher、批次内部编号和供应商凭证带到普通客户端；错误信息不能暴露 SQL、锁名、内部集群地址或脚本版本。内部诊断通过 trace_id、审计查询和受控后台提供。

版本兼容不是发布流程的最后一步，而是恢复能力的一部分。重放一年前的事件时，当前消费者可能已经删除旧字段；因此要么保存可独立解析的事件快照，要么维护版本转换器。若事件只保留“当前对象指针”，对象后来被覆盖，重放就失去历史语义。对不可变 Ledger 来说，事件载荷的可读性与校验和应比极致压缩更重要。

错误码也应拥有稳定契约。可以把错误分成参数错误、资格错误、资源不足、版本冲突、重复操作、处理中、依赖未知、限流和内部故障，并为每类定义是否安全重试、是否需要查询、是否展示给用户。示例：

| 错误码类别 | 调用方动作 | 是否进入告警 |
| --- | --- | --- |
| INVALID_ARGUMENT | 修正参数后重新发起新操作 | 否 |
| BUSINESS_REJECTED | 停止自动重试 | 按比例统计 |
| INSUFFICIENT_RESOURCE | 更新展示或更换资源 | 否 |
| VERSION_CONFLICT | 重新读取并在原操作上判断 | 观察热点 |
| DUPLICATE_OPERATION | 查询并返回原结果 | 否 |
| PROCESSING | 按 status_url 查询 | 超时才告警 |
| DEPENDENCY_UNKNOWN | 保留原 operation_id，进入补偿 | 是 |
| RATE_LIMITED | 退避并遵守 Retry-After | 观察峰值 |
| INTERNAL_ERROR | 不盲重试，联系治理流程 | 是 |

错误码不能把“库存不足”伪装成“系统异常”，也不能把“系统异常”伪装成“库存不足”。前者会让用户错误地放弃仍然可用的其他资源，后者会让运营误以为需求不足。错误响应应包含 trace_id、operation_id、可安全执行的 next_action 和必要的重试窗口，但不暴露内部实现细节。

<a id="136-完整案例日期库存的交易闭环"></a>


<a id="134-权益码与日期库存的交易闭环"></a>
## 16.4 权益码与日期库存的交易闭环

<a id="136-完整案例权益码与日期库存的交易闭环"></a>

<a id="1291-限量权益码的完整链路"></a>

<a id="1341-限量权益码的完整链路"></a>
### 16.4.1 限量权益码的完整链路

<a id="1361-限量权益码的完整链路"></a>

下面用一个经过抽象的“限量数字权益码”说明统一模型。它不对应任何特定公司、平台或内部项目名称。权益码总量有限，每个码只能被一个有效订单确认；部分码由外部供应商分批提供；展示页需要低延迟地显示“可兑换”或“已售罄”。

**创建与入库。** 管理员创建 inventory_id，选择 CODE 类型，配置渠道范围、有效期、总量和供应商批次。服务写入 InventoryDocument 与 CodeItem，不直接发布到前台。每条 CodeItem 保存可解密的密文及用于判重的不可逆摘要，状态为 AVAILABLE；原始码仅在获授权的兑换边界解密读取。导入任务通过 operation_id 防止同一文件重复导入，并对批次号、码值摘要和数量做唯一检查。

**发布与投影。** 商品域消费冻结候选并提交 ItemPublished，库存域随后初始化码池并写 InventoryInitialized；Item 本身不经过 DRAFT。Outbox 在同一事务中生成，消费者收到事件后建立可售投影。由于投影可能延迟，发布接口返回“已发布，展示正在同步”比假设所有读模型已经完成更准确。若投影没有在 SLO 内更新，告警和对账任务负责推进，而不是让运营重复点击发布。

**Check。** 用户打开页面时调用 Check。服务根据 audience、渠道、时间和资格规则查询可售投影；投影结果包含 source_version 和 snapshot_time。若缓存显示有库存但版本已落后超过阈值，服务返回“库存确认中”或进入事实库兜底查询；如果商品处于冻结状态，不再把旧的“可兑换”状态展示为确定承诺。

**Reserve。** 用户提交兑换请求，客户端生成 operation_id。服务先校验商品状态和资格，再执行代码池的原子取码或带版本的状态更新。成功后写入 Reservation，状态为 RESERVED，记录 reservation_id、code_item_id、expires_at、request_hash 和 source_version。这个动作必须能在同一个事实事务内重放：相同 operation_id 返回同一 reservation_id；不同 operation_id 竞争同一 code_item 时只有一个成功。

**支付或资格确认。** 如果需要支付，订单系统创建订单并把 inventory_id、reservation_id 和 operation_id 写入订单元数据。支付结果通过事件或查询回传。库存服务只接受已验证的订单状态，不信任客户端直接调用 Confirm。支付成功后，Confirm 检查预占仍未过期且订单归属一致，把 Reservation 从 RESERVED 转为 CONFIRMED，把 CodeItem 从 BOOKING 转为 SOLD，再发出兑换准备事件。若 Confirm 重复到达，读取已确认状态并返回同一个兑换结果。

**超时释放。** 单次渠道尝试失败不终止订单。订单合法关闭后发出取消；扫描发现到期时，先按预占归属查询订单及在途支付，依据本章约定的释放守卫裁决。释放动作带新的 operation_id，只有当 Reservation 仍是 RESERVED 时才把它改为 RELEASED，并把 CodeItem 恢复为 AVAILABLE。若 Confirm 与释放竞争，二者必须由同一事实状态机裁决：先提交 Confirm 的记录不能被后续释放覆盖；先提交 Release 的记录不能被旧的 Confirm 重新确认。

**供应商延迟。** 如果某个批次由供应商提供，供应商接口超时不能直接把数量记为 0，也不能把未确认的数量写入可售。系统为批次建立 SUPPLIER_PENDING 状态，保留请求和幂等键；后台查询供应商状态，收到明确结果后才转为 AVAILABLE 或 REJECTED。多次未知后，批次进入人工复核，前台只展示已确认数量。

**缓存未知与重建。** 如果 Redis 扣减成功后响应丢失，服务按 operation_id 查询 Reservation；若查不到，则比较事实版本和投影版本，再决定是重放相同动作还是把投影标记为待对账。不能根据 Redis 当前数量再执行一次“减一”。如果缓存被清空，重建任务按照 PUBLISHED、未过期、未被确认或有效预占的事实重算 available，递增 inventory_epoch 并按旧预占逐笔处置，并拒绝旧 epoch 事件。

这个案例说明，代码池、支付、供应商、缓存和消息并不需要共享一个全局事务，但每个跨边界动作都需要一个可查询的业务状态。用户看到的“成功”应对应已确认的事实；看到的“处理中”应对应可继续推进的状态；看到的“失败”应对应不会再产生有效承诺，或明确进入人工处理。


<a id="1342-日期型资源的额外约束"></a>
### 16.4.2 日期型资源的额外约束

<a id="1362-日期型资源的额外约束"></a>

沿用第 15 章的假设商品 `item-88421`，版本 3，用户预订两晚。库存所有者分别创建预占 `res-night-1` 与 `res-night-2`，每晚数量均为一，凭证有效期由库存服务返回。第二晚请求超时后，结算保存原幂等键并显示处理中，查询原预占记录；若查明成功且两晚预占仍有效，继续签发凭证，若确认失败或任一晚已过期，本轮失效，补偿仍有效的预占并重新确认。查询仍未知时保留第一晚至有效期，并由协调任务持续查询和处理，不能以新键盲目再占。

酒店库存以共享资源池、房型和日期构成权威资源键；商品、Rate Plan 和销售渠道通常是引用与分配策略维度，多个售卖方案仍竞争同一物理房晚。只有渠道确实拥有独立划拨且保持总量守恒的配额时，才将其配额身份纳入资源键，不能因商品或渠道不同复制可售量。一次跨多晚预占可能涉及多个日期资源，每一晚的数量、有效期和释放记录都必须可解释；是否要求全部日期同时成功由业务合同决定。如果资源不在同一本地事务，协调者应逐晚保存成功凭证，在局部拒绝后按凭证释放，未知结果先查询，不能以客户端超时推断未占用。


<a id="135-对账恢复选型与演进验证"></a>
## 16.5 对账恢复、选型与演进验证

<a id="137-对账调账与故障恢复"></a>
<a id="138-adr演进路线与方法论总结"></a>

图 15-9：对账以限定范围分类差异，授权修复后再核验。

```mermaid
flowchart LR
    N0["选择对账范围"]
    N1["比对流水与余额"]
    N2["分类差异"]
    N3["授权修复"]
    N4["再次核验"]
    N0 --> N1
    N1 --> N2
    N2 --> N3
    N3 --> N4
```

<a id="1283-投影漂移对账与重建"></a>


<a id="1292-adr为什么采用事实库可售投影与-outbox"></a>

恢复顺序取决于事实与投影的依赖。事实可追溯以后才能重建投影，恢复流量仍需服从在线预算。选型中的每项代价应通过迁移、回滚和故障复核验证。

<a id="1351-投影差异与受控重建"></a>
### 16.5.1 投影差异与受控重建

<a id="1371-投影漂移对账与重建"></a>

可售缓存与搜索属于投影，Reservation、流水与 Outbox 的权威记录由 MySQL 提交。Redis 保证 Lua 脚本执行期间不会与其他命令交错。[[13]](#ref-13) [第 16.3.1 节的 Redis 7.0.8 实验](#1341-数量制热点库存)显示，第二次字段增量报错时，脚本先前成功的写入仍然保留。Redis 对 MULTI/EXEC 单独规定，执行期某条命令失败时，其他已排队命令仍会执行，事务不提供回滚。[[23]](#ref-23) 本例的 Redis 与 MySQL 分别提交，因此按[第 16.2.4 节](#1334-发布资源初始化与交易链路)先持久化 PENDING，再经过 Redis 闸门并核对权威事实。MySQL 直写路径无需该闸门。

| 观察结果 | 权威证据 | 下一步与责任任务 | 支付资格 |
| --- | --- | --- | --- |
| Redis 接受，MySQL 尚未提交 | 原 operation_id 的 PENDING 与 Redis 标记 | 意图恢复任务查明原事务；确定回滚后，按归属和 epoch 释放或冻结重建 | 暂不签发 |
| Redis 本次拒绝，MySQL 已有原操作事实 | 原 Reservation、流水和当前状态 | 查单任务返回原结果；对账任务调查投影，不能用本次拒绝覆盖历史成功 | 按当前有效预占判断 |
| 两边完成，响应丢失 | 同键持久事实与预占状态 | 查单任务重放原结果，不再扣减 | 有效预占可签发 |
| Redis 超时，结果未知 | PENDING、原同槽标记与 epoch | 意图恢复任务用原参数查询或重试；无法证明连续性则冻结 | 暂不签发 |
| 主从切换丢失已应答 Redis 写 | MySQL 已提交事实、全部 PENDING | 重建任务冻结单元，以新 epoch 恢复数量及标记，逐笔处置待定意图后开放 | 恢复后按事实判断 |
| 脚本报错，可能已部分修改 | 原意图、脚本错误、相关 key 快照 | 对账任务隔离单元并查明写集合；无法确定则冻结重建，不猜测增减量 | 暂不签发 |

恢复顺序以[第 16.2.5 节](#1335-支付资格过期与取消裁决)的资格和释放守卫为准。重建期间停止新 Reserve，先解决 PENDING，再开放闸门；已提交事实也不能保证一个已释放或过期的预占仍有支付资格。

一个可恢复的投影系统至少需要以下字段：

| 字段 | 用途 |
| --- | --- |
| source_version | 标识事实库已经推进到哪个版本 |
| projection_version | 标识投影已经应用到哪个版本 |
| inventory_epoch | 区分库存世代，重建任务只引用此值，不另建一套资源世代 |
| watermark | 记录事件读取进度 |
| last_reconciled_at | 判断对账是否停滞 |
| checksum | 发现数量、范围或批次的差异 |

投影写入应带版本条件。例如，版本 105 的事实不能覆盖已经应用到 106 的投影；重建任务也不能把旧 epoch 的延迟消息重新写回新投影。伪代码如下：

```text
if event.epoch != projection.inventory_epoch:
    send_to_stale_event_queue(event)
elif event.version <= projection.source_version:
    ignore_as_duplicate(event)
elif event.version == projection.source_version + 1:
    apply(event)
    projection.source_version = event.version
else:
    pause_partition_and_repair_gap(event)
```

连续版本判断只适用于严格顺序的单实体流。乱序模型需改用去重、版本向量或可交换操作并重证不变量；事件总线的通常表现不能充当顺序合同。

对账不是每天把两个数字相减，而是先确定比较的语义。以下三种差异需要分别处理：

1. 数量差异：事实库中可售为 8，缓存投影为 10。
2. 范围差异：事实库的渠道范围已经下线，缓存仍然对该渠道开放。
3. 时间差异：事实库已经确认释放，投影尚未收到释放事件。

对账任务应按照版本和事件时间排序，记录差异原因，区分可自动修复与必须人工确认。自动修复优先采用“从权威事实重算目标投影”，而不是对缓存执行 delta 修补。直接执行 INCRBY(-2) 可能暂时得到正确数字，却丢失版本、批次、渠道和审计信息；下一次迟到事件仍可能再次覆盖结果。

当投影差异超过阈值时，应触发冻结策略：对高风险商品停止新的 Reserve，只允许查询、释放和人工审核；对低风险商品可以继续提供受限的 Check。Google SRE 将过载与级联故障视为需要在架构中主动处理的问题[[5]](#ref-5)[[24]](#ref-24)。库存冻结不是为了掩盖故障，而是把“继续制造不可逆承诺”的速度降到可控范围。

<a id="1285-过载降级与恢复顺序"></a>

<a id="1352-过载保护与恢复次序"></a>
### 16.5.2 过载保护与恢复次序

<a id="1372-过载降级与恢复顺序"></a>

沿用[第 11 章](../part01/11-high-concurrency-hotspot-governance.md)的准入和隔离方法，库存恢复须优先保证终结请求：

| 优先级 | 请求 | 过载时策略 |
| --- | --- | --- |
| P0 | 释放、对账、状态查询 | 尽量保留，保证可恢复性 |
| P1 | 已有预占的 Confirm 或 Cancel | 保留配额，快速完成或进入待处理 |
| P2 | 新建 Reserve | 限流、排队或返回稍后重试 |
| P3 | 非关键展示、推荐、预热 | 使用缓存、降级或关闭 |

展示可降级为“紧张”，供应商未知可展示“待确认”；都不能授权购买。过载时削减新预占，保留释放、对账和基本资格校验[[5]](#ref-5)。

恢复顺序建议为：先停止新预占并保留终结资源，再确认事实库和未决意图，随后核查原世代终态、重建投影和到期索引，最后通过守恒与抽样对账分批开放准入。

恢复受争议的券码池时，先冻结新领取，查清仍在途的发码与支付确认单。重建只纳入已经证明可发的实例；对已展示、已核销或仍依赖外部确认的码单独隔离。最后抽查原预占能否安全恢复，再按池放开交易。通用的放量依据见[准入与恢复阈值](../part01/11-high-concurrency-hotspot-governance.md#10711-从积压推导准入与恢复阈值)。


<a id="1353-事实库投影与outbox的决策"></a>
### 16.5.3 事实库、投影与Outbox的决策

<a id="1381-adr为什么采用事实库可售投影与-outbox"></a>

**背景与问题。** 库存既要求低延迟读，又要求扣减可解释、可恢复。单一存储很难同时满足高峰读取、复杂审计、异步通知和跨系统对账。当前设计需要支持数量、券码、供应商和无限库存四种策略，并允许投影重建。

**决策驱动因素。** 主要因素是超卖风险、数据可恢复性、峰值延迟、读写成本、团队运维能力、供应商不稳定、消息重复和未来策略扩展。由于库存扣减属于不可逆承诺，正确性优先级高于单纯的缓存吞吐；由于展示流量远高于扣减流量，读路径又不能强制所有请求访问事实库。

**候选方案。**

| 方案 | 一致性 | 延迟 | 吞吐 | 恢复 | 复杂度 | 主动牺牲 |
| --- | --- | --- | --- | --- | --- | --- |
| 仅关系数据库 CAS | 强事实一致性 | 写可接受，读成本上升 | 热点受限于锁和索引 | 台账与事务较好 | 中 | 牺牲峰值读吞吐 |
| 仅缓存原子扣减 | 单点操作强，跨系统弱 | 很低 | 高 | 重建和审计困难 | 中 | 牺牲事实可追溯 |
| 关系事实库 + 缓存投影 | 事实可追溯，读模型最终一致 | 读低、写可控 | 可按热点扩展 | 可对账重建 | 高 | 牺牲部分实时一致和运维简单度 |
| 事实库 + 投影 + Outbox | 在上一方案上保证事件接管 | 事件有延迟 | 可扩展 | 具备补发与积压治理 | 高 | 牺牲架构简洁 |

**最终决策。** 选择“关系事实库或可审计台账作为权威来源，缓存和搜索作为可重建投影，Outbox 作为事实到异步事件的可靠接缝”。数量热点可以使用 Redis 原子脚本承担快速闸门，但脚本结果必须映射到 operation_id、reservation_id 和事实版本；当脚本与事实库无法在同一边界内确认时，系统进入处理中或待对账，而不是无条件返回成功。

**获得的能力。** 预占事实和来源可追溯，缓存丢失后可重建，未知结果可查询。Outbox 让本地事实与发送意图一同提交，Relay 与消费者分别承担至少一次传播和幂等[[4]](#ref-4)。

**主动牺牲的能力。** 牺牲了“所有读请求都实时看到最新结果”的保证，牺牲了单一组件即可完成的简单部署，也牺牲了跨系统全局事务的即时性。搜索、推荐和展示允许短暂陈旧；支付和订单的最终结果通过状态查询与事件收敛。

**已接受的风险。** 投影漂移、事件积压、补偿失败和冻结重建都需要指标、死信与人工接管；缺少这些能力时不应增加缓存闸门。

**验证指标。** 以 p99 Check 延迟、Reserve p99 延迟、超卖数、投影漂移时长、Outbox 积压年龄、未知结果比例、重复操作命中率、对账自动修复率和恢复到可购买所需时间作为指标。指标需要按库存类型、商品热度、渠道和供应商拆分，避免平均值掩盖热点故障。

**重新评估条件。** 出现不可接受的超卖、投影漂移持续超过 SLO、Outbox 积压无法在峰值后恢复、数据库成为稳定瓶颈、供应商需要更强的预留协议，或团队无法维护重建和对账工具时，应重新评估方案。可以先收窄能力，例如关闭供应商库存或暂停新的 Reserve，而不是在故障中临时改变一致性语义。

Unmesh Joshi 的分布式系统模式目录列有 Idempotent Receiver。[[25]](#ref-25) 本例为接收方记录处理身份；本地发送意图则采用前述 Transactional Outbox。两处职责可独立定位，便于区分重复消费与遗漏发布。

<a id="1293-评审清单"></a>

<a id="1354-上线评审与验收证据"></a>
<a id="1354-上线评审清单与验收证据"></a>
### 16.5.4 上线评审清单与验收证据

<a id="1382-评审清单"></a>

进行库存系统设计评审时，可以逐项回答以下问题：

1. 是否定义了库存系统明确负责和明确不负责的边界？
2. 是否区分 Check、Reserve、Confirm、Release 的不同语义？
3. 是否说明了 available、reserved、committed、pending 的不变量？
4. 是否定义了每种库存类型的权威事实来源？
5. 是否把数量库存、券码库存、供应商库存和无限库存拆成策略，而非复制四套服务？
6. 是否为每个写操作设计了 operation_id 和请求参数摘要？
7. 是否能在超时后查询结果，而不是盲目重试？
8. 是否把投影版本、epoch 和 watermark 作为可治理状态？
9. 是否有从事实重建缓存的流程，并能隔离旧事件？
10. 是否定义了预占过期、清理、释放和 Confirm 竞争时的裁决规则？
11. 是否避免在持有数据库锁时调用外部服务？
12. 是否为重试设置退避、抖动、次数和总预算？
13. 是否区分业务拒绝、可恢复错误、未知结果和程序错误？
14. 是否保留 Outbox、死信、补偿和人工接管路径？
15. 是否能从 trace_id、operation_id 追踪到事实版本和投影版本？
16. 是否有超卖、漂移、积压、未知结果和恢复时间的告警？
17. 是否说明了过载时保留什么、削减什么、冻结什么？
18. 是否明确接受了哪些最终一致性、成本和运维复杂度？
19. 是否有演练：缓存清空、消息重复、数据库切换、供应商超时、消费者积压？
20. 出现哪些信号时，需要重新评估当前的库存方案？

**练习与故障演练。** 哪种证据允许签发支付资格？先按第 16.5.1 节逐格回答，再执行以下两类推演：

| 注入故障 | 预期状态 | 核对证据 |
| --- | --- | --- |
| booking 写成 `0.0` 后调用 Reserve | 拒绝损坏数据，所有 key 不变 | 数量桶、预占 Hash、到期索引的前后快照 |
| Redis 接受后 MySQL 提交结果未知 | 保留 PENDING，暂不签发资格 | 原操作事实、同槽标记、epoch 与恢复任务 |

若脚本直接报错，能否证明未扣减？结合第 16.3.1 节解释为何应保留未知并隔离核查，而不能换键重试。

<a id="1294-本章小结八条可迁移判断"></a>

<a id="1383-本章小结八条可迁移判断"></a>
评审应把承诺边界、并发守卫和恢复责任应用到具体资源与故障记录，检查证据是否完整，而不是仅逐项确认中间件已经部署。

<a id="1296-上线迁移与回滚"></a>

<a id="1355-迁移灰度与回滚"></a>
### 16.5.5 迁移、灰度与回滚

<a id="1384-上线迁移与回滚"></a>

库存系统的上线不能只发布服务代码。若已有系统把库存数字散落在订单、商品、营销和供应商适配器中，迁移首先要建立事实盘点：哪些字段是可售基线，哪些是展示缓存，哪些是预占，哪些已被订单确认；每个数字都要记录来源、时间和版本。无法确认来源的数量不能直接导入新系统成为可售，应进入 UNKNOWN 或人工盘点。

推荐先用双写校验核对新旧系统的库存事实，再分阶段切换流量：

1. 建立只读影子模型，消费旧系统事件并比较数量、状态和订单归属。
2. 对新旧系统执行离线对账，修复差异并确认差异类别。
3. 在低风险品类开启新系统 Reserve，但由旧系统继续提供展示，观察超卖和释放指标。
4. 扩大到热点、供应商和券码品类，每一步都保留冻结开关。
5. 完成读路径切换后，再切写路径；旧系统进入只读和历史查询。

回滚也要定义边界。若新系统已经向外部供应商或支付系统提交不可逆操作，不能简单把流量切回旧系统就宣称回滚完成；需要冻结新操作、查询未决状态、完成 Release 或人工向前恢复，并防止新旧系统同时接受同一 operation_id。数据库 schema 可以向前兼容，业务事实却可能无法向后兼容，所以发布前必须演练消息重复、旧消费者读取新事件和跨版本重放。

上线门闩应包括：投影新鲜度达标、未知结果低于阈值、对账积压可清空、Release worker 正常、Outbox 可补发、人工后台权限生效、关键告警已接收。只有运行团队能在演练中完成“冻结—确认事实—重建—逐步开放”，库存系统才真正具备生产可用性。

迁移完成后仍应保留一段观察期。观察期内按旧系统、新系统和对账结果三方比较，不只比较余额，还比较 Reservation 归属、释放时延、事件版本和供应商状态。观察期结束后再归档旧链路；归档不等于立刻删除，因为历史订单、争议处理和灾备演练仍可能需要旧系统的只读证据。

观察期的退出标准应事先写入发布计划，例如连续多个峰值窗口没有超卖、漂移和未知结果异常，所有关键指标都能追溯到操作记录，且回滚演练不再依赖临时脚本。代码发布后，团队还需对照这些标准判断观察期能否结束。

如果观察期出现差异，先冻结高风险写入并保留现场，再判断是旧系统错误、新系统错误还是两套系统语义不同；不要为了让报表相等而直接覆盖一方事实。

最终报告应同时保留差异清单、修复证据和未解决风险，供后续评审重新使用。

未解决风险不能被迁移报告隐藏；它们应进入下一阶段的治理清单，并绑定责任人、验证指标和截止时间。

关闭一项风险前，必须给出可以核实处理结果的证据。

只有证据闭环后，系统才算真正完成迁移。

迁移后的新事实、新投影和新治理流程必须继续接受同样的审计。

这也是库存系统长期可靠性的起点。

后续章节可以在此模型上继续展开订单、支付与履约。

读者应始终回到事实、边界和恢复证据。

这三项内容共同决定库存系统能否在压力和故障中守住承诺。


<a id="1356-反模式与故障复核"></a>
### 16.5.6 反模式与故障复核

<a id="1385-反模式与故障复核"></a>

1. 可售查询后直接无条件减库存，并发购买可能同时占用最后一份资源。让原子预占裁决资格。
2. 用键过期代替释放，计数桶仍可能被冻结。按原预占登记到期任务，检查状态后迁移。
3. 缓存丢失就把余额初始化为上架数量，会重新出售已承诺份额。冻结受影响单元，从持久记录重建。
4. 预订响应丢失就更换请求号，会让供应商接受多个订单。查询原预订并记录外部确认。
5. 仅凭退款成功把券码放回可售池，已交付或核销的实例可能再次售出。按实例状态和核销证据决定作废、恢复或人工审查。

**自检问题**

1. 两个买家同时看到最后一件，哪个写入决定归属？
2. 预占超时后能否重发，重发必须保留哪些身份？
3. 两晚房间只锁到一晚，谁保存未完成步骤和释放凭证？
4. 缓存主从切换后发现操作标记丢失，还能从哪里恢复承诺？
5. 支付迟到与释放任务并发时，依据什么确定能否继续履约？

<a id="1210-参考资料"></a>

<a id="136-参考资料"></a>
## 16.6 参考资料

<a id="139-参考资料"></a>

1. <a id="ref-1"></a> [Hector Garcia-Molina、Kenneth Salem，Sagas，ACM SIGMOD，1987，第 249–259 页（论文公开副本）](https://www.cs.cornell.edu/andru/cs711/2002fa/reading/sagas.pdf)。

2. <a id="ref-2"></a> Pat Helland, “Life beyond Distributed Transactions: an Apostate’s Opinion”, CIDR, 2007, [原始资料](https://www.cidrdb.org/cidr2007/papers/cidr07p15.pdf).

3. <a id="ref-3"></a> Microsoft, “Saga distributed transactions pattern”, Azure Architecture Center, [原始资料](https://learn.microsoft.com/en-us/azure/architecture/patterns/saga).

4. <a id="ref-4"></a> AWS Prescriptive Guidance, “Transactional outbox pattern”, Amazon Web Services, [原始资料](https://docs.aws.amazon.com/en_en/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html).

5. <a id="ref-5"></a> Betsy Beyer, Jennifer Petoff, Chris Jones, Niall Richard Murphy, eds., “Handling Overload”, *Site Reliability Engineering*, Google, [原始资料](https://sre.google/sre-book/handling-overload/).

6. <a id="ref-6"></a> OpenTelemetry, “Observability primer”, OpenTelemetry Documentation, [原始资料](https://opentelemetry.io/docs/concepts/observability-primer/).

7. <a id="ref-7"></a> [Google SRE，Reliable Product Launches at Scale](https://sre.google/sre-book/reliable-product-launches/)。

8. <a id="ref-8"></a> [Redis，Cache-aside](https://redis.io/docs/latest/develop/use-cases/cache-aside/)。

9. <a id="ref-9"></a> [性能与架构专栏，《高并发案例 - 库存超发问题》，腾讯云开发者社区，2019-03-07](https://developer.cloud.tencent.com/article/1399872)。

10. <a id="ref-10"></a> Apache Kafka, “Kafka Design: Message Delivery Guarantees”, Kafka Documentation, [原始资料](https://kafka.apache.org/40/design/design/).

11. <a id="ref-11"></a> Oracle, “InnoDB Locking Reads”, MySQL 8.4 Reference Manual, [原始资料](https://dev.mysql.com/doc/refman/8.4/en/innodb-locking-reads.html)（核验日期：2026-12-09；按[Oracle 官方同版手册](https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/innodb-locking-reads.html)核对）.

12. <a id="ref-12"></a> Oracle, “InnoDB Transaction Isolation Levels”, MySQL 8.4 Reference Manual, [原始资料](https://dev.mysql.com/doc/refman/8.4/en/innodb-transaction-isolation-levels.html)（核验日期：2026-12-09；按[Oracle 官方同版手册](https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/innodb-transaction-isolation-levels.html)核对）.

13. <a id="ref-13"></a> Redis, “Introduction to Redis programmability with Lua”, Redis Documentation, [原始资料](https://redis.io/docs/latest/develop/programmability/eval-intro/)（核验日期：2026-12-09；滚动文档；脚本执行隔离，运行期错误边界另见本书实验）.

14. <a id="ref-14"></a> [Redis，Redis Cluster specification，Hash tags](https://redis.io/docs/latest/operate/oss_and_stack/reference/cluster-spec/)（核验日期：2026-12-09；滚动文档；多键同槽与hash tag）。

15. <a id="ref-15"></a> [Redis，Redis pipelining](https://redis.io/docs/latest/develop/using-commands/pipelining/)。

16. <a id="ref-16"></a> [Redis，HINCRBY](https://redis.io/docs/latest/commands/hincrby/)（核验日期：2026-12-09；滚动文档；有符号64位整数范围）。

17. <a id="ref-17"></a> Apache Seata, “Saga 模式”, Apache Seata 中文文档, [原始资料](https://seata.apache.org/zh-cn/docs/user/mode/saga/).

18. <a id="ref-18"></a> AWS Builders’ Library, “Making retries safe with idempotent APIs”, Amazon Web Services, [原始资料](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/)（核验日期：2026-12-09；调用方稳定请求标识与重复请求语义）.

19. <a id="ref-19"></a> Microsoft, “Retry pattern”, Azure Architecture Center, [原始资料](https://learn.microsoft.com/en-us/azure/architecture/patterns/retry).

20. <a id="ref-20"></a> Microsoft, “Retry Storm antipattern”, Azure Architecture Center, [原始资料](https://learn.microsoft.com/en-us/azure/architecture/antipatterns/retry-storm/).

21. <a id="ref-21"></a> Stripe, “Idempotent requests”, Stripe API Documentation, [原始资料](https://docs.stripe.com/api/idempotent_requests)（核验日期：2026-12-09；滚动API文档；同键请求的参数一致性）.

22. <a id="ref-22"></a> Apache Seata, “Seata 是什么”, Apache Seata 中文文档, [原始资料](https://seata.apache.org/zh-cn/docs/overview/what-is-seata/).

23. <a id="ref-23"></a> [Redis，Transactions，Errors inside a transaction 与 What about rollbacks?](https://redis.io/docs/latest/develop/using-commands/transactions/)（核验日期：2026-12-09；滚动文档；执行期错误与不提供回滚）。

24. <a id="ref-24"></a> Betsy Beyer, Jennifer Petoff, Chris Jones, Niall Richard Murphy, eds., “Addressing Cascading Failures”, *Site Reliability Engineering*, Google, [原始资料](https://sre.google/sre-book/addressing-cascading-failures/).

25. <a id="ref-25"></a> [Unmesh Joshi，Catalog of Patterns of Distributed Systems](https://martinfowler.com/articles/patterns-of-distributed-systems/)。
