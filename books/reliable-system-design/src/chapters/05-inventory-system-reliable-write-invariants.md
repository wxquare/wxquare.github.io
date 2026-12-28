# 第 5 章 库存系统设计：并发预占、流水记账与库存准确性

> **本章结论**：共享有限资源的写入，先用稳定身份、条件迁移和互斥终态守住每一次授权，再讨论吞吐扩展。数据库事务满足容量时保持简单；缓存解决读取，排队吸收短峰，独立配额分散竞争。Redis 实时执行与 MySQL 异步数量账可以解除同步余额行等待，但业务成功仍需保存确定结果，凭证丢失时必须保护资源、查证并恢复。

本章将可靠写入、幂等、并发控制与对账放进一个库存案例。阅读顺序是问题、最小实现、容量与架构演进，最后进入完整方案。示例只管理单仓数量库存，一次可以买多件；多仓、日期、券码及供应商资源放在扩展边界中讨论。所有流量、容量预算、记录大小和治理时限均为教学假设，不代表线上系统或特定数据库的性能承诺。SQL 以 MySQL 8.4/InnoDB 为语义基线；Lua 使用普通 Redis 命令，不依赖新增扩展。官方资料的实际核验日期为 2026-12-27，文档回读与运行实验分别记录。

## 5.1 共享有限资源的可靠写入问题

### 5.1.1 从修改数字到分配资源

库存、名额、优惠额度和账户余额都有一个共同问题：多个请求竞争有限资源，某次成功会减少其他请求能够取得的数量。系统不能只记下用户想要什么，还必须判断是否有资格作出这次承诺，并留下其他请求能够识别的结果。一份资源被临时保留后，后续还可能确认消耗或归还；因此一次分配通常是一段生命周期，而不只是一次减法。

假设最后两件商品同时被两个订单购买，每单都要两件。若各自读取可售为二，再分别保存零，最终数字看起来没有负数，却已经授权了四件。问题不在减法，而在两次判断没有共享裁决点。加一个读缓存会让判断更快，却不会让两个判断互相排斥。正确的写入需要让“检查足够”和“占用数量”成为一个不可被其他成功操作穿透的动作。

第二个问题来自通信。库存已经预占两件，返回包丢失，订单服务只知道调用超时。它如果换号重做，库存可能再次占用；如果直接释放，也可能把一笔尚在确认的购买取消。调用方观察到的是信息不足，资源方发生的却可能已经是确定事实。可靠接口必须让原请求可查询、可重复识别，并区分确定拒绝与结果未知。

第三个问题来自终结竞争。支付成功通知与订单取消可能同时抵达，两边都读到已预占。确认把预占转成已售，释放把预占归还可售。如果两条路径各用自己的锁或记录，可能分别成功。同一资源生命周期必须有共同的状态守卫，原预占最终只进入一个有效终态，不能靠消息到达顺序或任务先后证明互斥。

这些问题在资格名额和资金冻结中也存在，但不能直接复用所有业务规则。座位需要唯一位置，账户需要币种和凭证约束，库存需要单位数量及供给范围。我们抽取的是稳定身份、合法迁移、共同裁决和可验证恢复，不是把它们硬塞进一个万能资源表。具体字段与提交协议应服务于当前对象，而不是先搭建通用平台再寻找用途。

### 5.1.2 成功、重复和未知是三个不同问题

接口成功必须说明已完成什么。收到申请、可靠入队、库存预占成功、订单待支付和资金到账是不同的事实。预占返回成功，意味着指定数量已归属原订单，其他订单不能再取得它；只返回受理，则允许稍后因库存不足而拒绝，但必须有持续处理和查证原申请的入口。更快返回受理不等于提高库存成功吞吐。

重复请求有两层身份。一层是业务意图，例如原订单的一行商品要求购买两件；另一层是一次网络尝试，例如某个节点第几次发送 RPC。重试可以换连接、节点和追踪号，不能把同一业务意图变成新的资源申请。同一键却把数量从二改成三，应拒绝参数冲突，而不是猜测用户想更新原单。AWS 的幂等接口资料讨论了调用方请求标识与重复意图的对应；本例将这一要求落实为原订单键与规范参数绑定。[[1]](#ref-1)

未知结果不是可以无限重试的技术错误。数据库提交前断连、提交后回包丢失、Redis 执行超时，都可能让调用方不知道事实。恢复先查原身份，再根据当前持久状态决定返回、补结果或继续原动作。查询不到记录，也要看读取是否来自主库、是否可能存在在途事务，以及执行凭证是否发生丢失；缺少这些前提，查无结果不能直接证明没有执行。

拒绝也需要合同。原请求因库存不足被稳定拒绝后，补货不能让同号重试突然成功，否则通信重放改变了业务结果。若产品允许重新购买，应创建新的业务意图或预占轮次。另一方面，临时限流、租约冲突和网络未知不能被保存成永久无货。只有资源方给出的确定业务结论，才能关闭这次原申请。

下表把接口返回与下一步动作固定下来，后面的事务和脚本都必须使用同一含义。客户端不应按 HTTP 成功码推导业务阶段，服务端也不应为了降低错误率把未知包装成确定失败。

| 返回类别 | 证明什么 | 调用方下一步 |
|---|---|---|
| 预占成功 | 原数量已占用且确定结果可查 | 原订单继续后续步骤 |
| 明确拒绝 | 这次原意图已被确定拒绝 | 展示原因；新的购买使用新意图 |
| 参数冲突 | 同一身份绑定了不同内容 | 修复请求，不自动换号重试 |
| 处理中或未知 | 尚未取得可返回的确定证据 | 沿原身份查询或安全重试 |
| 终态冲突 | 原预占已进入相反终态 | 按原订单事实处理，不加减抵消 |

### 5.1.3 授权事实、变更记录与展示视图

资源系统至少要回答三个不同的问题：现在还能授权多少、原操作发生了什么、用户此刻看到什么。三个答案可以来自不同记录，但不能混用。详情页显示还有十件，只是观察；库存写路径必须在本次裁决中重新检查。流水解释历史变化，异步汇总的余额可能尚未纳入最新事件，也不能被当成实时授权依据。

最简单的数据库实现可以让授权余额、预占记录和流水同事务提交，它们的变化在一个边界内生效。复杂实现可能把实时裁决放进 Redis，再把业务结果保存到 MySQL，随后异步记录数量账。后者不是前者的等价替换：它增加了跨存储部分完成状态，必须增加固定意图、执行凭证、查证与隔离。不能一面将数量账异步化，一面沿用“所有事实一同提交”的保证。

库存守恒与来源完整也不同。余额满足总量等于各桶之和，只能说明一条等式成立，不能证明预占归给了正确订单，也不能证明每条流水都有业务依据。修复时把两个数字强行调平可能破坏归属和历史。真正的对账需要核对同一范围、同一事实截点中的数量、预占、动作及来源，解释在途事件，再决定是否存在差异。

本章将可靠写入约束落实到资源分配中：决定资源消耗的入口要共享守卫，重复识别要与实际变化绑定，未知结果要查证，重建要有可证明的边界。资金账本的借贷平衡和部分核销不移植到库存模型，因为它们保护的是另一组不变量。读者应能从本章独立理解库存闭环，再把判断方法迁移到相近资源。

### 5.1.4 库存案例的边界和统一合同

案例先固定单仓、一个订单只含一个库存单元，渠道不拆库存池。商品初始可售十万件，一次预占数量为正整数。操作包括预占、确认、释放和独立管理调整；库存不计算价格，不判断支付渠道终局，也不记录履约或退款。订单协调方提供可信的支付成功或可释放依据，库存服务负责原预占与数量迁移。

正常模型只有总量、可售、预占和已售。已售表示本轮已确认的数量，不是仓库物理出库量；增加 WMS、调拨、损耗或退款后，需要另定义总量变更及对应流水，不能随意把已售减回可售。授权初始化和管理调整可以改变供给，普通交易不能改变总量。

```text
total = available + booking + sold
Reserve(q): available -= q; booking += q
Confirm(q): booking -= q; sold += q
Release(q): booking -= q; available += q
Adjust(d): total += d; available += d
```

主案例采用订单事实驱动终结。业务截止时间到达触发核查，不能仅凭库存本地倒计时释放，因为支付可能已经成功但通知尚未到达。库存自行拥有严格到期权的座位或名额是另一种合同，需明确到期后拒绝确认及持久关闭规则，不能混进当前支付场景。本章后文所有首次 Confirm 和 Release 都以可信依据及原预占守卫为前提。

全平台库存入口峰值为每秒五万次，单 SKU 合计限流每秒一千次，均含预占、确认、释放与重试。这是入口上限，不是保证一千次都成功的容量指标。单仓与单 SKU 用于说明正确性，多 SKU、配额和多仓是后续扩展。商品详情、秒杀资格与库存写路径分别计量；入口资格分桶不会自动拆开真实库存。

<a id="132-预占确认与终结协议"></a>
<a id="inventory-mysql-baseline"></a>

## 5.2 用一个 MySQL 事务实现库存闭环

### 5.2.1 三张表和稳定业务身份

先实现最小数据库方案，不引入 Redis 和 MQ。库存行保存本单元数量，预占行同时保存请求结果，流水只追加已生效的数量变化。三类记录处于同一 InnoDB 数据库，所有写入口使用同一事务协议。可售非负、状态互斥和原结果查询由这组写集合共同保护，不依赖应用进程内锁。

下面三张表属于独立的基线示例，与后文组合方案的四张表不是双写关系。示例将订单号作为幂等键，限定一个订单只有一个库存单元；这使重复请求即使改了目标商品，也能先撞原订单唯一键并被识别。扩展多明细时需换成稳定的订单明细及预占轮次，不能简单删除唯一约束。

```sql
CREATE TABLE baseline_stock (
  item_id BIGINT UNSIGNED PRIMARY KEY,
  total BIGINT NOT NULL,
  available BIGINT NOT NULL,
  booking BIGINT NOT NULL,
  sold BIGINT NOT NULL,
  version BIGINT UNSIGNED NOT NULL DEFAULT 0,
  CONSTRAINT bs_quantities CHECK (
    total >= 0 AND available >= 0 AND booking >= 0 AND sold >= 0
    AND total = available + booking + sold
  )
) ENGINE=InnoDB;
```

```sql
CREATE TABLE baseline_reservation (
  order_id VARCHAR(128) PRIMARY KEY,
  booking_id VARCHAR(128) NOT NULL,
  item_id BIGINT UNSIGNED NOT NULL,
  quantity BIGINT NOT NULL,
  request_hash CHAR(64) NOT NULL,
  status VARCHAR(16) NOT NULL,
  result_code VARCHAR(32) NOT NULL,
  UNIQUE KEY br_booking (booking_id),
  CONSTRAINT br_quantity CHECK (quantity > 0),
  CONSTRAINT br_status CHECK (status IN ('INIT','RESERVED','CONFIRMED','RELEASED','FAILED'))
) ENGINE=InnoDB;
```

```sql
CREATE TABLE baseline_ledger (
  event_id VARCHAR(192) PRIMARY KEY,
  order_id VARCHAR(128) NOT NULL,
  item_id BIGINT UNSIGNED NOT NULL,
  action VARCHAR(16) NOT NULL,
  quantity BIGINT NOT NULL,
  available_delta BIGINT NOT NULL,
  booking_delta BIGINT NOT NULL,
  sold_delta BIGINT NOT NULL,
  terminal_order VARCHAR(128) GENERATED ALWAYS AS
    (CASE WHEN action IN ('CONFIRM','RELEASE') THEN order_id ELSE NULL END) STORED,
  UNIQUE KEY bl_terminal (terminal_order),
  CONSTRAINT bl_action CHECK (action IN ('RESERVE','CONFIRM','RELEASE')),
  CONSTRAINT bl_delta CHECK (quantity > 0 AND available_delta + booking_delta + sold_delta = 0)
) ENGINE=InnoDB;
```

预占表的 INIT 只在尚未提交的事务内部出现，正常事务不会单独提交 INIT 再等待外部调用。拒绝可以提交 FAILED 和原因，但不写数量流水。流水终态唯一约束只覆盖 Confirm/Release；若对全部流水直接唯一约束订单号，会错误地阻止先预占后确认。生成列的非终态值为 NULL，使预占与唯一终态可以同时存在。

请求摘要由服务端规范化商品、数量与渠道后生成，用于检测内容变化，不替代业务键。原业务截止由首次请求固定，但不以重试时重新计算的期限修改原申请。对同键异参的判断要逐字段解释，不能只相信客户端传来的摘要；摘要相同也不能代替访问权限和订单归属校验。

### 5.2.2 Reserve 的事务与拒绝结果

下面为应用驱动 SQL 模板，冒号参数由驱动绑定；注释中的分支、影响行数判断与回滚必须由服务代码执行，不能把整个代码块作为无条件脚本。连接使用 REPEATABLE READ，重复键、死锁和提交未知分别分类。事务内不调用支付、订单或其他远程服务，避免持锁等待外部结果。

```sql
-- rsd-example: baseline-reserve
START TRANSACTION;
INSERT INTO baseline_reservation
  (order_id,booking_id,item_id,quantity,request_hash,status,result_code)
VALUES (:order_id,:booking_id,:item_id,:quantity,:request_hash,'INIT','PENDING');
-- 唯一键冲突：ROLLBACK；新事务读取原订单，核验参数并返回原结果。
UPDATE baseline_stock
SET available=available-:quantity, booking=booking+:quantity, version=version+1
WHERE item_id=:item_id AND available>=:quantity AND :quantity>0;
-- 命中0行：确认是已初始化单元的余量不足才走FAILED分支；缺行另行核查。
-- FAILED分支只更新原预占为FAILED/INSUFFICIENT后COMMIT，不执行以下成功分支。
INSERT INTO baseline_ledger
  (event_id,order_id,item_id,action,quantity,available_delta,booking_delta,sold_delta)
VALUES (:event_id,:order_id,:item_id,'RESERVE',:quantity,-:quantity,:quantity,0);
UPDATE baseline_reservation SET status='RESERVED',result_code='OK'
WHERE order_id=:order_id AND status='INIT';
COMMIT;
```

当条件更新为零、应用已确认库存单元存在且确属余量不足时，在同一尚未结束的事务中执行下面分支，随后结束本次请求，不再执行成功分支的流水和状态更新。缺行、死锁、提交未知都不能进入这条拒绝分支。

```sql
-- rsd-example: baseline-rejection
UPDATE baseline_reservation SET status='FAILED',result_code='INSUFFICIENT'
WHERE order_id=:order_id AND status='INIT';
-- 要求1行；失败则ROLLBACK。拒绝不产生数量流水。
COMMIT;
```

条件更新命中一行才形成数量迁移。即使两个请求都先看到有十件，数据库获得写入权时仍需满足当前余量条件。预占记录、数量和流水在提交前都不对外宣布成功；任何后续写入失败都回滚前面的扣减。反复执行时，原订单唯一键让第二次尝试进入查结果路径，而不是再次判断目前是否有货。

余量不足要与库存单元不存在区分。前者可以形成稳定业务拒绝，后者可能是初始化错误、路由错误或数据丢失，不能一律当作无货。成功路径每笔有两条 INSERT、两条 UPDATE，其中第二条是保存预占结果；如果用最终态 INSERT 的不同实现减少一次更新，必须重新证明如何在事务中先争用稳定身份。容量表要跟随实际代码，而不是选择最有利的抽象次数。

这里选择先插未提交 INIT 再条件扣减，因此成功 Reserve 的 UPDATE 比常见两 INSERT、一 UPDATE 的最小写法多一次。它换取明确的意图争用点和可持久拒绝结果，不是一条可以在容量估算中忽略的注释。若另加入口结果映射、审计表或 Outbox，也需要补计对应写入。

假设订单甲先预占七件，订单乙要求五件，总量十件。甲先提交后可售三、预占七，乙被稳定拒绝。甲后来释放，乙的同号重试仍返回原拒绝。允许乙再次购买，需要创建新的业务意图；否则一次丢包重试可能在补货后突然成功，与用户第一次看到的结果不同。

### 5.2.3 Confirm 与 Release 争用同一预占

终结操作先读取可信的业务依据，再进入短事务锁定原预占。确认依据支付成功及其归属，释放依据订单已稳定取消、支付意图已关闭且不会再成功，或其他明确允许归还的合同。远程依据查询在事务外完成，事务内重新核对原预占和当前状态；仅有订单页面显示取消，不足以证明所有在途支付都已终结。

```sql
-- rsd-example: baseline-terminal
START TRANSACTION;
SELECT booking_id,item_id,quantity,status,request_hash
FROM baseline_reservation WHERE order_id=:order_id FOR UPDATE;
-- 应用核对原booking、归属和可信业务依据。
-- 同一终态：核对原流水后返回；相反终态：ROLLBACK并返回冲突。
-- 只有RESERVED才继续，quantity取原记录，不接受本次任意数量。
UPDATE baseline_stock
SET booking=booking-:quantity,
    sold=sold+:sold_add,
    available=available+:available_add,
    version=version+1
WHERE item_id=:item_id AND booking>=:quantity;
-- CONFIRM: sold_add=q, available_add=0；RELEASE相反；要求命中1行。
INSERT INTO baseline_ledger
  (event_id,order_id,item_id,action,quantity,available_delta,booking_delta,sold_delta)
VALUES (:event_id,:order_id,:item_id,:action,:quantity,:available_add,-:quantity,:sold_add);
UPDATE baseline_reservation SET status=:terminal_status,result_code='OK'
WHERE order_id=:order_id AND status='RESERVED';
-- 任一条件/唯一约束失败，ROLLBACK整个事务。
COMMIT;
```

Confirm 与 Release 即使使用不同动作号，也都需要持有同一预占的排他锁，从 RESERVED 迁移。先提交的一方改变状态，后获得锁的一方必须看到终态并按冲突处理。终态流水唯一约束是第二道防线，不能代替原预占守卫。锁定读的行为与普通快照读不同，MySQL 官方文档用于核对这里的取锁边界；具体终态协议是本案例的设计。[[2]](#ref-2)

所有事务统一锁顺序。基线 Reserve 先争用原预占，再更新库存行；终结也先预占再库存，不存在某条管理员路径反向锁库存、再等待同一预占的隐含流程。复杂批量操作按固定库存单元顺序取得锁，死锁仍可能发生，受害事务完整回滚并沿原身份重试。增加连接只会增加竞争，不能绕过这一共同写点。

预占期限不作为直接释放授权。订单若已经支付，支付消息稍晚抵达时，库存应沿原预占确认，而不是因为本地时间已过就先释放给别人。某些独立名额系统确实要求超过确认窗口一律拒绝，那就需要在权威裁决点持久关闭窗口并重新定义迟到付款处理。本章不混用这两种业务承诺。

### 5.2.4 提交未知、稳定拒绝与结果查询

客户端在 COMMIT 附近断连，应用可能不知道事务最终是否提交。它必须用原订单号查主库结果，并核验原参数。查到 RESERVED 或终态可返回原结果；查到 FAILED 返回原拒绝；暂时没有记录时，原事务可能尚在运行，重试也必须沿用原键，依赖唯一约束与事务结果继续竞争，不能换 booking 创建第二次分配。

REPEATABLE READ 的普通 SELECT 读取事务快照，不能在一个已经建立旧快照的事务中反复查不到记录，就认定并发事务没有提交。唯一键争用失败或 CAS 失败后，回滚并建立新事务，或使用经过验证的当前读流程。MySQL 对一致性读的说明支持这里的可见性区分，但不会自动替业务代码识别所有提交状态。[[3]](#ref-3)

读副本适合展示，不适合在复制落后时裁决原请求不存在。接口可以将历史成功结果与当前预占状态分开返回，例如原 Reserve 成功、当前已释放。不能因为当前已释放就否认历史成功，也不能把历史成功当作当前仍有支付资格。资源归属查询还必须校验调用方权限，稳定键不是绕过订单访问控制的秘密令牌。

业务拒绝的保留窗口要覆盖重试、消息重投和人工处理。清理掉拒绝结果后，同号请求可能被当成新申请；这会改变合同。可以归档完整记录并保留唯一墓碑或可靠定位索引，但要明确在线查询和恢复如何访问。仅保存一段时间日志，无法保证业务去重，因为日志通常不参与并发裁决。

请求内容摘要也需版本化。字段顺序、空值、整数表示和字符编码变化，会让同一业务含义产生不同摘要。服务端应先规范化，再按固定编码生成；升级时保留旧记录的验证方式，不能用新规则重算并覆盖旧请求。摘要用于内容绑定，事件号用于动作唯一，行版本用于并发更新，三者承担不同职责。

### 5.2.5 用同一截点验证闭环

数据库基线最容易复核：在同一个一致性快照内，库存行预占数等于所有 RESERVED 记录数量之和，已售数与有效确认流水相符，可售、预占、已售之和等于总量。初始化与正式调账也要有可追溯来源，否则从交易流水推算总量会把合法补货误报为差异。检查时不能从两个不同时刻分别读取数量和记录，再拼成不存在的状态。

表内 CHECK 可以防住一行非负与守恒，却不能验证跨表预占归属、流水完整和可信支付依据。官方 CHECK 文档说明的是表达式约束的执行范围；跨记录关系仍由事务协议和复核保证。[[4]](#ref-4) 守恒成立也可能是错误订单占了正确数量，因此检查必须同时覆盖身份与内容。

| 操作序列 | 预期结果 | 必须核对的证据 |
|---|---|---|
| 最后一件被并发申请 | 最多一个首次成功 | 库存行、原预占、唯一流水 |
| 成功提交后丢响应 | 原号重试不再改数 | 结果记录与动作号 |
| 数量修改后插流水失败 | 整个事务无变化 | 回滚后全部写集合 |
| 确认与释放交错 | 只产生一个终态 | 预占状态及终态唯一记录 |
| 拒绝后补货并重试 | 原号仍拒绝 | 原意图、参数和拒绝结果 |

可控并发比单纯大量压测更适合先验证这些边界。让两个连接在指定步骤暂停，观察另一个事务是否等待、是否重新检查，再验证最终提交内容。性能测试另测热点、混合读写、拒绝、重试与数据库故障；吞吐恢复不能抵消一条重复扣减。安全性指标按单笔违例调查，活性指标则观察未知结果和未终结预占的年龄。

复核还要区分“当前状态”和“曾经的动作结果”。一笔预占先成功后释放，当前预占量为零，但预占流水不能删除；原请求查询仍应说明曾经预占成功，当前已经释放。若只查询活动预占表，容易把这种历史解释为从未占用。建立对账查询时，先明确要核对余额、当前生命周期还是历史副作用，再选择对应记录，不能让一个布尔成功字段承担三种含义。

例如总量十，甲预占两件、乙预占三件、甲释放、乙确认，最终可售七、预占零、已售三。甲有预占和释放两条流水，乙有预占和确认两条流水。正确的汇总必须纳入四条增量，而不是只数仍存在的成功订单。若甲释放消息重复一百次，业务数量仍只增加两件；若某次消息内容变成三件，即使事件号相同也应报告冲突，而不是按重复直接吞掉。这样的序列同时检验数量守恒、动作去重和内容绑定。

### 5.2.6 基线适用范围与停止演进的条件

如果成功写入、热点锁等待、结果查询和故障恢复都能满足业务目标，数据库方案可以长期使用。它将事实和恢复证据集中，团队只需维护一个数量裁决边界；引入缓存或队列不应成为设计成熟的标志。先按库存单元分散普通写入，审查索引和短事务，再判断真正瓶颈是否来自单行。

基线每次成功 Reserve 有两 INSERT、两 UPDATE，首次终结有一 INSERT、两 UPDATE；重复请求主要读取，拒绝会保留预占结果。这个写入表决定下一节的容量比较。异步消息若只用于通知订单，增加 Outbox 不改变库存本地原子性，但会增加一条事件写入、投递回写和消费者成本；不能将这些成本算成免费。

业务范围扩展也可能比吞吐更早推翻基线。一笔预占跨多个仓、外部供应商不支持原号查询、库存单元需要迁移到其他库，都会改变同事务保护范围。此时应明确是收窄原子承诺、增加协调，还是选择更强事务机制。不要在原模型失效以后继续添加模糊的“最终一致”标签，等待对账替代授权。

本章接下来的演进始终保留这个参照：每新增一个组件，应指出它替哪一段等待或哪一种流量承担成本，以及失去本地原子提交后增加的恢复责任。若无法说出当前基线在哪个量化约束下不满足目标，就没有足够理由承担复杂方案。

## 5.3 从业务压力推导架构演进与选型

### 5.3.1 从入口调用算到成功写入

先固定统计边界，再比较方案。入口五万次操作包含成功、拒绝和重复，不能全部当成新订单，也不能把重复调用从资源预算中删除。一次购买多件通常只形成一条动作事件，商品件数与事件条数分别累计。正常成交至少经历 Reserve 和一个终态，失败重试还可能多次访问数据库或 Redis。

本节假设全平台每秒新预占两万、确认一万八千、释放两千、重复调用一万。对应单个热点 SKU 按同比例演算：四百次新预占、三百六十次确认、四十次释放、两百次重复。前三类暂按首次成功动作计算基础写入，拒绝、冲突和补偿另计；这种构成只用于规划，库存耗尽后成功比例会改变，不能假定十万件永远支持稳定销售。

| 演算预算 | 数值 | 使用限制 |
|---|---:|---|
| 单主实例 INSERT | 每秒 2000 条 | 联合负载下需重测，不是行业标准 |
| 单主实例 UPDATE | 每秒 300 条 | 包含业务结果、余额、租约及状态回写 |
| 单余额行更新护栏 | 每秒 100 次 | 热点争用预算，不是所有 MySQL 行的固定能力 |
| 普通二级索引 SELECT | 每秒 3000 条 | 不代表主键读或锁定读能力，扫描另算 |
| 日新增成功预占 | 100 万笔 | 每笔最终有一个确认或释放 |
| 在线留存 | 30 天 | 归档与幂等窗口另外约定 |

这些题设预算是独立的规划输入，不能默认四项最大值可以同时达到。存储布局、索引、日志落盘和复制会改变实际服务时间，因此容量上限要从联合压测获得。先用预算发现明显矛盾，再用实测确定安全工作区；单项操作基准不能直接代表完整事务的吞吐和尾延迟。

设每秒首次成功预占为 R，首次确认和释放合计为 T。按本章基线代码，INSERT 为两倍 R 加 T，UPDATE 为两倍 R 加两倍 T；原预占的结果状态更新也算一次。一个 SKU 每秒八百个成功动作至少更新同一余额行八百次，超过一百次护栏。即使多条余额行都低于护栏，同实例累计更新仍可能超过三百次预算。

| 基线场景 | INSERT/秒 | UPDATE/秒 | 余额行更新/秒 |
|---|---:|---:|---:|
| 单 SKU：预占 40、终结 40 | 120 | 160 | 80 |
| 两个 SKU 各为上一行 | 240 | 320 | 每行 80 |
| 热点 SKU：预占 400、终结 400 | 1200 | 1600 | 800 |

第二行说明行预算与实例预算是两个维度。多个 SKU 分散了行竞争，却仍共享日志和实例资源。只说按 SKU 分片，如果所有逻辑分片仍在同一主实例上，就没有增加总写能力。上线前应记录最热行、每实例 SQL 量、锁等待和提交延迟，分别验证是否满足目标。

### 5.3.2 读压力先用缓存分担

如果主要压力来自详情展示、轮询和无效请求，优先保持 MySQL 裁决，Redis 只缓存可接受陈旧的读取。写路径仍是条件更新、预占和流水同事务提交。缓存预检查可以快速过滤明显无货请求，但检查通过不等于扣减成功；缓存误判无货则可能少卖，需要决定是只作展示还是允许前置拒绝。

缓存更新也要与业务合同一致。可以在提交后失效展示缓存，由查询回源重建；旧值短时显示有货不应允许绕过库存写路径。缓存故障时是否回源取决于数据库备用能力，不能将全部请求直接放行。为已有预占的查询和终结保留资源，比让所有详情读取抢到最新数量更重要。

同一请求重复轮询可以合并查询，但原业务状态必须来自可信结果。历史终态可以缓存，INIT 或未知不宜被长时间缓存为失败。缓存键需要包含归属范围，避免一个订单请求查询命中另一个用户的结果。删除缓存只能改善观察，不撤销已经提交的预占。

这一步得到的是更低读成本和较少无效访问，增加的是失效、回源与新鲜度管理。它没有解除每次成功动作对数据库余额行的更新。因此若压测显示瓶颈正是成功写热点，继续提升缓存命中率可能改善平均延迟，却不能满足需要的成功操作速率。

### 5.3.3 短时洪峰用有限排队承接

当流入短时高于完成能力，而总工作量可留存、可恢复且业务允许等待，可以在资源裁决之前引入可靠排队。接口返回受理凭据，消费者按预算调用原库存协议；完成预占事务后才宣布资源成功。队列中的请求不占实际商品，除非业务另有预先划拨的协议。

排队与存储方案正交。纯 MySQL、缓存辅助和 Redis 实时执行都可以在入口前排队。不能把“有 MQ”误解为库存已经异步化，更不能在返回确定成功后才让消费者决定是否有货。用户承诺越强，同步证据要求越高；组件名称不能改变承诺边界。

积压增长量取决于到达率、服务率与持续时间。假设每秒进入八百个事件，消费八十个，峰值十秒，增加七千二百条。峰后流入为零，理想追平九十秒；若峰后仍每秒进入四十条，净消化四十，需一百八十秒。峰后流入不低于八十时，队列不会自然清空，扩大保留时间只能推迟暴露持续能力不足。

这些算式要求输入确实已经可靠产生，且单事件成本可近似。如果上游结果事务每秒只能提交三百个事件，就不能先假定稳定产生八百，再用数量队列掩盖同步瓶颈。依赖阻塞、重投、长事务和热点倾斜会拉长实际追平时间，监控最老事件年龄比只看条数更接近业务风险。

Google SRE 的过载资料提醒应根据实际资源成本治理负载；本例据此为新预占、已有确认、释放与查证分别分配预算。[[5]](#ref-5) 过载时优先减少新承诺，保留终结与恢复能力。队列达到上限时要明确拒绝新受理，已可靠接收的请求则必须继续解释，不能静默丢弃。

<a id="1341-数量制热点库存"></a>

### 5.3.4 Redis 实时执行解除哪一段等待

当成功写主要受同步余额行等待限制，且允许数量账短时落后，可以让 Redis Lua 负责实时数量迁移，MySQL 保存业务意图和确定结果，消费者异步更新 Ledger 与 Balance。称其为组合 B，缓存辅助称为组合 A。两者都使用 Redis 和 MySQL，但职责、成功点和恢复流程不同。

组合 B 的实时操作不等 Balance 更新才返回，不过仍需要两次 MySQL 阶段：新预占先建 INIT 固定身份，Redis 给出确定结果后，Document 和对应 Outbox 一起提交。确定成功要等结果提交，不能只拿到 Lua 成功就继续支付。数量账是异步的，业务结果不是可丢弃的异步日志。

| 阶段 | 首次 Reserve | 首次 Confirm/Release |
|---|---|---|
| 固定意图 | INSERT Document.INIT | 读取原 Document |
| 结果事务 | UPDATE Document、INSERT Outbox | UPDATE Document、INSERT Outbox |
| 数量入账 | UPDATE Balance、INSERT Ledger、UPDATE Outbox | 同左 |
| 基础总计 | 3 INSERT、3 UPDATE | 2 INSERT、3 UPDATE |

以热点 R 等于四百、T 等于四百计算，同步结果已有八百次 UPDATE，每秒 INIT 与 Outbox 合计一千二百 INSERT；异步另有八百 INSERT、一千六百 UPDATE。基础全生命周期是两千 INSERT、两千四百 UPDATE。每事件如果再发生一次 POSTED 回写，额外八百 UPDATE；租约领取、续租和补偿还没计入。

在三百 UPDATE 的题设预算下，单主实例连同步结果也不能承接八百，不能声称换 Redis 就实现热点目标。组合 B 的价值在于移出同步 Balance 等待，并允许短时平滑数量入账；代价是更多写入和恢复状态。同步结果不够时仍要限流、分片、优化经验证的协议，或改选更合适的实现。

Redis Lua 的执行期间不与其他命令交错，但这不等于故障时具备数据库回滚。官方脚本资料用于确认执行隔离，异常后的写集合仍需核查。[[6]](#ref-6) Redis 凭证一旦因切主或其他故障丢失，仅凭不存在 booking 不能断定未扣减。采用组合 B 的团队必须承担保护、证据收集和受控恢复，而不是把它当作普通缓存。

### 5.3.5 额度拆分、实例预算与留存成本

持续热点不能只靠积压。若每秒八百个数量事件需要持续追平，每行按一百次规划至少八个独立额度单元；按八十次留余量至少十个。所有额度初始之和等于十万，不能各复制十万。每笔预占第一次选定额度后固定路由，确认、释放和未知结果恢复都回原单元。

行数与实例数分别算。组合 B 基础两千四百 UPDATE，在每主三百的预算下至少八个主实例；若每事件多一次 POSTED 回写，三千二百 UPDATE 至少十一个。这只是总量下界，没有倾斜、故障、租约和余量，也不证明八行放在八库就自动达到目标。同步结果、异步数量账和后台扫描需要按同一实际路由检查。

全平台假设产生四万个首次成功动作，基础 INSERT 十万条/秒，UPDATE 十二万条/秒。按题设得到 INSERT 五十个主实例、UPDATE 四百个主实例的总量下界；每事件一次额外 POSTED 时，UPDATE 下界为五百三十四。这个结果用于暴露写放大与预算矛盾，不是采购建议。应重新比较限制有效准入、短峰削减、提高经实测验证的实例能力和协议优化的成本。

配额调拨需要独立身份及在途状态。来源先冻结数量，在途额度既不属于来源可售，也不属于目标可售，目标确认接收后才开放。发生未知按原调拨查证，不能在两边分别加库存。局部桶耗尽而其他桶有余量，意味着可能少卖；盲目跨桶重试则可能重复占用。公平性和余量利用率是拆分带来的真实代价。

存储按生命周期而不是当前余量估算。假设每日一百万成功预占，每笔最终两个交易事件，Document 一 KiB、Outbox 每条零点七五 KiB、Ledger 每条零点五 KiB，均为含索引演算值。三十天在线约一百点一 GiB/份；两倍空间规划约二百点三 GiB，一主两副本约六百点八 GiB。拒绝单、Balance、备份、日志和建索引临时空间另计，不能将副本和备份混成同一项。

十万件商品可以在取消后被反复预占，因此不限制历史记录总条数。Redis 内存由库存单元、未决 booking、终态到达速率乘保留时长、管理凭证、保护键及运行开销构成。终态凭证大小和 Hash 编码需实测；未决 Key 不得按普通缓存淘汰。保留越短节省内存，越可能与旧请求存续窗口冲突，容量和正确性要一起规划。

端到端延迟则分别量主库读取、INIT 提交、Lua、结果提交与网络。各段高分位不能简单相加当成真实整链路高分位。用同一订单在最外层计时，关联阶段耗时和锁等待，再确定连接池和在途上限。追求更高成功率若导致无限排队，会延长资源持有与结果未知，不一定改善用户体验。

额度拆分还会改变售罄判断。某一配额可售为零，只能证明该配额无法接受当前请求，不能证明全局已售罄。首次请求可以在建立固定意图前根据可信路由选择可用单元；一旦已固定身份并可能执行，就不能因超时或局部不足随意换单元。需要跨单元再次尝试时，先确定原意图已稳定拒绝且不可能迟到执行，再建立明确的新轮次。这是业务重新申请，不能藏在网络重试里。

实例故障余量也不能只看正常均匀分布。假设十个额度单元各按每秒八十次规划，某个主实例故障后将其全部负载临时转到其他实例，并不会自动转移原库的原子事实。路由切换需要复制和所有权条件，恢复期间可先限制新预占，保留原归属查询，不能通过复制一份可售数快速恢复服务。容量计划应列出故障时允许减少多少吞吐、哪些资源暂停，以及已接受请求如何继续处理。

<a id="1381-adr为什么采用事实库可售投影与-outbox"></a>
<a id="inventory-architecture-adr"></a>

### 5.3.6 ADR：选择详细案例并保留替代路线

**背景与问题。** 我们需要解释单资源的正确写入，也要展示高热点下如何将实时迁移与审计数量账解耦。业务允许账面暂时落后，预占成功后可继续订单流程，但不接受没有持久业务结果的成功响应。入口和成功动作必须按预算限制，不能承诺任意峰值都完成。

| 方案 | 裁决与成功边界 | 吞吐和延迟 | 恢复与团队负担 |
|---|---|---|---|
| 纯 MySQL | 数量、预占、流水事务提交 | 同步提交短，热点行受限 | 证据集中，组件较少 |
| 纯 Redis | 业务状态在 Redis，成功包含约定持久性条件 | 热路径短，单槽仍有限 | 内存、审计、复制与丢凭证恢复均需设计 |
| MySQL 权威、Redis 辅助 | MySQL 库存事务提交 | 读可扩展，成功写仍竞争余额 | 缓存失效和回源成本增加 |
| Redis 实时执行、MySQL 结果及数量账 | Redis 结果保存为 Document 与 Outbox 后成功 | 不等 Balance，但仍同步写结果 | 跨存储部分完成、积压和恢复复杂 |

**最终决策。** 后文选择第四种作为完整案例，第二节保留纯 MySQL 基线。决策驱动是热点迁移等待、结果可查、账面延迟可接受和团队具备恢复能力；不是因为所有库存都应使用 Redis。普通低负载业务可以停留在基线，也可以在基线上先拆额度。排队与配额都不是组合 B 专属能力。

**获得与牺牲。** 在延迟维度，获得不等待同步 Balance 行的迁移，牺牲单次本地提交的简单路径；吞吐维度，获得短峰与数量账解耦，未保证任意单 SKU 持续写入；恢复维度，获得持久结果和待发事件，牺牲单存储原子性并承担丢凭证查证；成本维度，增加 Redis、MQ、多个写阶段和运维负担。不存在用异步入账免费消除 MySQL 写入的收益。

**接受的风险与验证。** 数量账落后、Redis 故障回滚、Lua 部分写、结果提交未知和管理调整单边完成都需要可观测和可接管。用同步结果尾延迟、最老未入账年龄、未决预占年龄、重复冲突、恢复时长与资源违例验收。出现无法闭合的执行证据、持续追不平、负向调账风险不可接受或团队无法维护恢复工具时，重新评估裁决存储和成功合同。

Redis WAIT 的副本确认不使系统自动成为强一致存储，已确认写在某些故障切换中仍可能丢失。[[7]](#ref-7) 因此本文只在执行凭证可信和约定故障前提内证明重试安全，不宣称故障下自动无损恢复。若业务要求更强持久性，必须选择并验证相应执行日志、复制或强一致所有权协议，再重测容量。

## 5.4 最终案例的架构与数据模型

### 5.4.1 三段链路与两个本地提交边界

组合 B 分成实时执行、业务结果和数量入账三段。新预占先在 MySQL 建 INIT，固定原订单与 booking，然后调用 Redis。Redis 返回确定执行结果后，服务在一个 MySQL 事务中保存 Document 结果与对应 Outbox，确认提交后才响应业务成功。消费者之后完成数量账，不回调 Redis 重扣。

图 5-1：同步路径保存确定业务结果，异步路径只登记同一动作的数量账；未知进入原身份恢复。

```mermaid
flowchart TD
 O[订单协调方：稳定订单与业务依据] --> D[主库查原Document]
 D --> I[新预占建立INIT并固定booking]
 I --> R[Redis Lua：数量迁移与执行凭证]
 R --> T[MySQL结果事务：Document与Outbox]
 T --> S[确定业务响应]
 T --> P[Relay按原事件发布MQ]
 P --> C[消费者：核验原事件与前置依赖]
 C --> B[同事务：Balance CAS、Ledger、PROCESSED]
 R -.超时或部分完成.-> U[沿原身份查证与保护]
 T -.提交未知.-> U
 U --> D
```

这个架构没有 Redis/MySQL 全局事务。Document 是业务结果和恢复入口，不是每次都能单独授权数量的余额；Redis 是实时执行状态，不是随时可以淘汰的展示缓存；Balance 是已入账汇总，不保证此刻已包含所有成功动作。调用方要继续支付，检查的是已提交的有效预占结果，而不是去读 Balance 是否减少。

同一笔订单买两件，Redis 可售减二、预占加二，保存 RESERVED booking。结果事务把 Document 置 RESERVED 并创建原 RESERVE 事件，接口返回成功。消费者随后在 MySQL 可售减二、预占加二，记录这一次 Redis 动作的数量账。两个存储各自迁移两件，不表示业务扣了四件，它们处在不同职责层；不能将两个余额相加计算库存。

终结同理：Redis 将原 booking 转入一个终态，MySQL 保存该终态与事件，消费者再登记数量变化。同步成功不等待 RESERVE Ledger，但终态数量入账必须确认原 RESERVE 已存在；否则先释放可能使账面可售临时膨胀，随后错误授权。这里的防线是同一预占的因果依赖，不要求全平台所有订单严格顺序。

部署上同一库存单元的 Document、Outbox、Ledger、Balance 位于同一数据库分片，保证结果事务和数量事务分别本地提交。它们不必总在同一张物理表，但不能把消费者所需 Outbox 关单迁到另库后仍称为一个本地事务。跨分片扩展要先改变数据归属合同，再讨论中间件。

### 5.4.2 Document 固定意图、归属和结果

下面四张表是组合方案的完整教学 Schema，不与基线表同时驱动业务。时间列使用应用生成的 Unix 秒，数量选有符号 BIGINT，业务层将绝对值限制在一万亿以内，供 Lua 安全整数运算和累计检查使用；这是本示例边界，不是数据库能力上限。连接事务隔离统一为 REPEATABLE READ，调用外部系统前必须结束当前短事务。

```sql
CREATE TABLE inventory_document_tab (
  document_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
  idempotency_key VARCHAR(128) NOT NULL,
  booking_id VARCHAR(128) NOT NULL,
  order_id VARCHAR(128) NOT NULL,
  item_id BIGINT UNSIGNED NOT NULL,
  quantity BIGINT NOT NULL,
  reserve_request_hash CHAR(64) NOT NULL,
  payment_deadline_s BIGINT NOT NULL,
  status VARCHAR(16) NOT NULL DEFAULT 'INIT',
  ext JSON NOT NULL,
  version BIGINT UNSIGNED NOT NULL DEFAULT 0,
  retry_count INT UNSIGNED NOT NULL DEFAULT 0,
  last_retry_at BIGINT NULL,
  lock_owner VARCHAR(128) NULL,
  lock_expires_at BIGINT NULL,
  create_time BIGINT NOT NULL,
  update_time BIGINT NOT NULL,
  UNIQUE KEY id_order (idempotency_key),
  UNIQUE KEY id_booking (booking_id),
  KEY id_scan (status,last_retry_at,document_id),
  KEY id_item (item_id,status),
  CONSTRAINT id_qty CHECK (quantity > 0 AND quantity <= 1000000000000),
  CONSTRAINT id_state CHECK (status IN ('INIT','RESERVED','CONFIRMED','RELEASED','FAILED')),
  CONSTRAINT id_ext CHECK (JSON_TYPE(ext)='OBJECT'),
  CONSTRAINT id_lease CHECK ((lock_owner IS NULL AND lock_expires_at IS NULL)
    OR (lock_owner IS NOT NULL AND lock_expires_at IS NOT NULL))
) ENGINE=InnoDB;
```

外部幂等键取原订单号，Document 同时保存原订单号，服务层强制二者对应。booking 由库存后端首次创建时分配，唯一键竞争失败必须读取获胜记录并复用其 booking，不能继续使用失败尝试生成的另一编号。Document 的 INIT 可以单独提交，这是组合方案相对于基线的关键变化，它为外部执行未完成留下可恢复意图。

请求摘要绑定商品、数量和渠道，服务器按原 Document 重新构造 Redis 参数。业务截止在首次创建时固定，重复调用不能延长。终态动作摘要、支付或取消依据、原执行时间与执行结果放在 ext，状态变化与相应字段在同事务保存。DDL 只检查 ext 是对象，动作字段是否完整、内容是否对应由服务代码逐项核验，不把一个 JSON 列当成自动安全机制。

扫描索引按状态和重试时间筛选，document_id 用于稳定分页。last_retry_at 为 NULL 的首次任务与已经领取过的任务分别扫描，避免一个复杂 OR 使索引失效。候选扫描只是提示，领取时重新判断状态、重试到期和租约；不依赖扫描快照授予执行权。热点商品和长时间未决单应有独立可查询入口，不能只靠全表从头扫。

拒绝仅在取得可信的明确 Redis 拒绝凭证后写 FAILED，不创建数量 Outbox。保护中、缺失 balance、未知执行或提交错误都不是无货。FAILED 与终态长期保留原结果，便于凭证清理后仍返回；INIT 与 RESERVED 则必须始终存在负责推进或核查的恢复对象。

### 5.4.3 Outbox 固定事件内容和处理进度

```sql
CREATE TABLE inventory_outbox_tab (
  event_id VARCHAR(192) PRIMARY KEY,
  document_id BIGINT UNSIGNED NOT NULL,
  item_id BIGINT UNSIGNED NOT NULL,
  event_type VARCHAR(16) NOT NULL,
  event_content_hash CHAR(64) NOT NULL,
  event_payload JSON NOT NULL,
  status VARCHAR(16) NOT NULL DEFAULT 'PENDING',
  version BIGINT UNSIGNED NOT NULL DEFAULT 0,
  retry_count INT UNSIGNED NOT NULL DEFAULT 0,
  last_retry_at BIGINT NULL,
  lock_owner VARCHAR(128) NULL,
  lock_expires_at BIGINT NULL,
  posted_at BIGINT NULL,
  last_publish_at BIGINT NULL,
  processed_at BIGINT NULL,
  create_time BIGINT NOT NULL,
  update_time BIGINT NOT NULL,
  KEY io_scan (status,last_retry_at,event_id),
  KEY io_document (document_id),
  CONSTRAINT io_document FOREIGN KEY (document_id) REFERENCES inventory_document_tab(document_id),
  CONSTRAINT io_action CHECK (event_type IN ('RESERVE','CONFIRM','RELEASE')),
  CONSTRAINT io_state CHECK (status IN ('PENDING','POSTED','PROCESSED','DEAD')),
  CONSTRAINT io_payload CHECK (JSON_TYPE(event_payload)='OBJECT'),
  CONSTRAINT io_posted CHECK (status<>'POSTED' OR (posted_at IS NOT NULL AND last_publish_at IS NOT NULL)),
  CONSTRAINT io_processed CHECK ((status='PROCESSED' AND processed_at IS NOT NULL)
    OR (status<>'PROCESSED' AND processed_at IS NULL)),
  CONSTRAINT io_lease CHECK ((lock_owner IS NULL AND lock_expires_at IS NULL)
    OR (lock_owner IS NOT NULL AND lock_expires_at IS NOT NULL))
) ENGINE=InnoDB;
```

交易事件号由原 Document 和动作推导，例如 INV:501:RESERVE。重投复用原事件号、内容和发生时间，不用本次发送时间重建业务事件。Outbox 与 Document 结果一起提交，所以事件不会描述一个被回滚的结果；它不保证 Relay 只发送一次，也不保证消息先后到达符合业务因果。

事件摘要覆盖协议版本、事件号、动作、Document、booking、订单、库存单元、数量、各桶 delta、原动作摘要与首次执行时间。逐字段输出 UTF-8 字节长度、冒号和字段原字节，整数使用规范十进制，字段顺序固定；服务端计算 SHA-256 后存为小写十六进制。不能直接对任意 JSON 序列化结果求摘要，因为字段顺序和数字表示可能变化。

执行证据单独核验其来源与原身份，不因内容摘要一致就信任客户端伪造的支付依据。事件内容在创建后不可改，投递次数、租约、状态与入账前后余额不进入事件摘要。修改协议需保留旧消息的消费与查证能力，不能重算历史事件来掩盖不一致。摘要不是事件身份，更不是一次新的请求号。

例如下面是一份购买两件的完整事件示例，发生时间为固定演算值，摘要按前述字段顺序实际计算。这里的原请求摘要仅用重复字母作为输入样本；执行证据仍需根据可信来源核验，不能因 JSON 自洽就认定业务已执行。消费者读取数值后转为同一规范十进制再计算，字符串 ID 不做大小写转换。

```json
{
  "schema_version": 1,
  "event_id": "INV:501:RESERVE",
  "event_type": "RESERVE",
  "document_id": "501",
  "booking_id": "b501",
  "order_id": "o501",
  "item_id": 10001,
  "quantity": 2,
  "delta": {
    "total": 0,
    "available": -2,
    "booking": 2,
    "sold": 0
  },
  "request_hash": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "occurred_at": 1700000000,
  "event_content_hash": "fe85e37d810be1f37effcdd08b6b73f1d4c6007a0d49b62dbf578ddd7f60f16c",
  "execution": {
    "status": "RESERVED",
    "booking_id": "b501"
  }
}
```

接收消息时先检查必填字段和类型，再重算内容摘要，核对 Outbox 的原内容与数据库列。quantity 为二却把 booking 增量改为三，或者 Document 相同却换了订单，都应拒绝。只比较摘要列本身而不重新计算，无法发现消息字段被改但摘要没改的情况；只重算消息而不核对原 Outbox，也无法阻止一份自洽但不属于本系统已提交事件的内容。

| 状态 | 能证明什么 | 不能证明什么 |
|---|---|---|
| PENDING | 已提交待投递意图 | 从未发送到 MQ |
| POSTED | 已收到 MQ 的约定确认 | 消费者已经完成数量入账 |
| PROCESSED | 已完成数量账事务或核验后补关单 | 其他业务系统全部完成 |
| DEAD | 自动投递预算耗尽并转处置 | 已发消息不会再到达或从未执行 |

消费者可能在 Relay 保存 POSTED 前完成入账，PROCESSED 的 posted_at 因而可以为空。旧 Relay 回写必须校验 owner、version、租约与当前允许状态；消费者完成后递增 version，使旧回写失效。把状态按数字大小无条件覆盖不能表达这些证据关系。

### 5.4.4 Ledger 与 Balance 保存已入账数量

```sql
CREATE TABLE stock_balance_tab (
  item_id BIGINT UNSIGNED PRIMARY KEY,
  total_stock BIGINT NOT NULL,
  available_stock BIGINT NOT NULL,
  booking_stock BIGINT NOT NULL,
  sold_stock BIGINT NOT NULL,
  version BIGINT UNSIGNED NOT NULL DEFAULT 0,
  update_time BIGINT NOT NULL,
  CONSTRAINT sb_conservation CHECK
    (total_stock=available_stock+booking_stock+sold_stock)
) ENGINE=InnoDB;
```

```sql
CREATE TABLE stock_ledger_tab (
  ledger_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
  event_id VARCHAR(192) NOT NULL,
  document_id BIGINT UNSIGNED NULL,
  operation_id VARCHAR(128) NULL,
  item_id BIGINT UNSIGNED NOT NULL,
  order_id VARCHAR(128) NULL,
  change_type VARCHAR(16) NOT NULL,
  quantity BIGINT NOT NULL,
  total_delta BIGINT NOT NULL,
  available_delta BIGINT NOT NULL,
  booking_delta BIGINT NOT NULL,
  sold_delta BIGINT NOT NULL,
  available_before BIGINT NOT NULL,
  available_after BIGINT NOT NULL,
  booking_before BIGINT NOT NULL,
  booking_after BIGINT NOT NULL,
  sold_before BIGINT NOT NULL,
  sold_after BIGINT NOT NULL,
  content_hash CHAR(64) NOT NULL,
  create_time BIGINT NOT NULL,
  terminal_document BIGINT UNSIGNED GENERATED ALWAYS AS
    (CASE WHEN change_type IN ('CONFIRM','RELEASE') THEN document_id ELSE NULL END) STORED,
  UNIQUE KEY sl_event (event_id),
  UNIQUE KEY sl_operation (operation_id),
  UNIQUE KEY sl_terminal (terminal_document),
  KEY sl_item (item_id,ledger_id),
  CONSTRAINT sl_action CHECK (change_type IN ('RESERVE','CONFIRM','RELEASE','ADJUST')),
  CONSTRAINT sl_identity CHECK (
    (change_type='ADJUST' AND operation_id IS NOT NULL AND document_id IS NULL AND order_id IS NULL)
    OR (change_type<>'ADJUST' AND operation_id IS NULL AND document_id IS NOT NULL AND order_id IS NOT NULL)),
  CONSTRAINT sl_quantity CHECK (quantity>0 AND quantity<=1000000000000),
  CONSTRAINT sl_shape CHECK (
    (change_type='RESERVE' AND total_delta=0 AND available_delta=-quantity AND booking_delta=quantity AND sold_delta=0)
    OR (change_type='CONFIRM' AND total_delta=0 AND available_delta=0 AND booking_delta=-quantity AND sold_delta=quantity)
    OR (change_type='RELEASE' AND total_delta=0 AND available_delta=quantity AND booking_delta=-quantity AND sold_delta=0)
    OR (change_type='ADJUST' AND total_delta<>0 AND total_delta=available_delta
        AND quantity=ABS(total_delta) AND booking_delta=0 AND sold_delta=0)),
  CONSTRAINT sl_delta CHECK (total_delta=available_delta+booking_delta+sold_delta),
  CONSTRAINT sl_after CHECK (available_after=available_before+available_delta
    AND booking_after=booking_before+booking_delta AND sold_after=sold_before+sold_delta)
) ENGINE=InnoDB;
```

Ledger 记录每次实际入账的增量、入账前后数量与原事件身份，已提交流水不覆盖或删除。Balance 只允许通过与 Ledger 同事务的入口修改。version 是本地 CAS 版本，不是 Redis 执行序号，更不是全平台消息完整水位；不能因为 version 很大就宣布所有较早事件都已入账。

available 使用有符号列，避免将已核实缺口隐藏为零。正常供给和合法迁移应保持非负，故障导致真实超卖或调整单边完成时，数据应暴露真实状态并阻止继续透支，而不是让非负约束使审计事实无法记录。这个选择不授权正常业务随意产生负数，服务仍须检查动作 delta、数量范围和原依赖。

终态唯一列是本章增加的防线：同 Document 的确认和释放不能各产生一份有效数量流水。它与消费者检查相反动作、Redis 终态互斥共同工作，不能代替事件归属校验。管理调整没有 Document，独立 operation_id 唯一，不会占用交易终态约束。初始化同样通过一条可追溯调整建立总量，不允许先写十万非零余额却省略供给来源。

入账顺序可以不同于 Redis 跨订单的实际顺序。例如订单甲预占、乙预占、乙释放，数量账可以先处理乙的预占和释放，再处理甲。只要每笔终态依赖自己的预占，身份和 delta 合法，最终能收敛。Ledger before/after 解释的是 MySQL 入账轨迹，不声称还原一条不存在的全局实时顺序。

### 5.4.5 Redis 的数量、booking 与保护键

Redis 中余额 Hash 保存 total、available、booking、sold 和 status；每个 booking Hash 保存 document、订单、库存单元、数量、原预占摘要、业务截止、状态和动作结果。新增预占只在 ACTIVE 且未受保护时执行。未决 booking 不设 TTL，终态清理必须晚于确定结果保存，不把 Key 过期用作库存归还。

```text
rsd-contract: redis-keys
inv:balance:{item_id}
inv:booking:{item_id}:<booking_id>
inv:protect:{item_id}
```

模板中的 item_id 替换后仍保留花括号，例如 inv:balance:{10001}。三个键用相同 Hash Tag 进入同一槽，KEYS 由可信服务端根据原记录构造。Redis Cluster 的同槽约束用于保证这些键能被同一脚本访问；不同 Tag 并不保证落到不同主节点。[[8]](#ref-8) 扩配额时必须核对实际槽与主节点分布，不能只数逻辑桶。

保护键阻止新的实时写入，原结果只读查证仍可进行。它用于取证和恢复的短时协作，但不是所有权协议的全部：已经通过检查并排队的旧调用、绕过脚本的管理员写入、失联旧节点都需要隔离。保护失效后继续用旧样本重建，会把新写覆盖掉，必须重新获取证据和范围。

业务服务限制数量和累计桶值在安全范围，脚本写前检查类型、整数规范和桶守恒。单个 HINCRBY 支持的整数范围比 Lua double 精确运算范围更大，不能因为数据库使用 BIGINT 就允许脚本对全范围运算。异常计数如字符串小数不能在首次写后才发现；所有可能预检的错误尽量前置，但仍不能宣称避免了全部运行故障。

Redis 持久化、复制和淘汰策略是此模型的部署条件。未决凭证与余额不能被当成普通缓存自动逐出，内存不足时应收紧新预占并保护状态，而不是允许缺记录自动重建。脚本上线需要固定版本和兼容参数，旧请求最大存续窗口没有验证前，不能在滚动发布中随意删除旧状态字段。

可以把内存预算落实到一张实际采样表。记录活跃单元数、每单元余额与保护元数据字节、未决 booking 数及每条实际内存、终态每秒到达数和保留时长；再加复制缓冲、碎片与持久化过程峰值。拒绝凭证也占内存，不能只按成功预占估算。压测在目标编码阈值上下分别采样，因为一个 Hash 字段变长可能改变整体编码，单条 JSON 大小不等于 Redis 实际占用。

未决凭证增长同时是活性问题。若 Reserve 不断成功而订单无法终结，内存不会因为 TTL 自动下降，因为未决本来就不应过期。保护策略应先减少新预占、推动可信终结与查证，再评估扩容；对未决 Key 强制设置短 TTL 虽能降低内存，却会把可恢复状态变成无法判断的执行。内存告警因此要关联最老未决年龄和业务终结率，而不只是扩机器。

### 5.4.6 身份、时间与权限不能相互替代

| 字段或对象 | 本章用途 | 不能替代的东西 |
|---|---|---|
| 原订单键 | 定位同一业务意图 | 单次 RPC 的 trace |
| booking_id | 固定一次实际预占 | 同商品其他预占 |
| event_id | 唯一交易动作 | 本次投递消息编号 |
| request/content hash | 绑定规范内容 | 权限或动作身份 |
| Document/Outbox version | 并发状态更新 | 业务执行总顺序 |
| owner 与租约截止 | 某段时间内的推进权 | 下游动作是否已执行 |
| payment_deadline | 首次预占及业务核查边界 | booking 的清理 TTL |

服务端信任边界同样具体。订单服务可以发起经过鉴权的预占与终结，不能由浏览器传一个 paid 字段直接确认；管理员调账需要独立操作号、审批和范围校验；消费者必须核对原 Outbox，不接受任意外部 JSON 驱动数量变化。请求摘要检测内容一致，不提供来源认证。

首次 Reserve 的业务截止由 Redis TIME 判断，避免同一脚本用多个应用节点的当前时间作不同结论；MySQL 租约使用锁内重新生成的业务 Unix 秒，部署要求节点授时受控。若时钟可信度无法满足租约合同，就收紧可执行范围或换用经过验证的权威授时协议。这里没有凭空提供时钟误差上界，也不把时间戳当作事件全序。

期限与状态要一起解释。原业务截止后首次 Reserve 可以被明确拒绝，但已成功预占不能仅凭时间被删除。终态凭证 TTL 要覆盖已经读取过 Document 的旧调用从暂停到真正执行的最大存续时间；十分钟只能是待验证配置，不是通用安全值。不能证明旧调用上限时，应延长保留或增加可验证的旧写失效机制。

增加 epoch 也需要相应写端真实校验。若旧进程仍能用旧代码直接写 Redis，即使新余额里有世代字段，也无法阻止它破坏恢复快照。新世代的建立要以隔离旧写、处理在途身份和读取历史映射为前提；这些条件不足时保持暂停，不能把世代递增当作完成恢复的证明。

<a id="inventory-implementation"></a>

## 5.5 最终案例的实现、恢复与扩展

### 5.5.1 Reserve：固定原意图后执行数量迁移

预占服务先查主库原 Document，核验订单、商品、数量和摘要。已有确定结果就返回原结果与当前状态，未决则复用原 booking。只有真正的新请求才做 Redis 只读预检查，检查用于减少无效 INIT 写入，不形成稳定的业务拒绝；需要固定拒绝时仍进入原身份的执行与结果保存流程。不能把此刻看到无货写成此前某次未知请求的最终结论。

新请求在短事务插入 INIT，提交确认后才调用 Redis。唯一键竞争失败，结束本次事务并读取获胜者，放弃本次随机生成的 booking。若 INIT 提交未知，先查原订单键，不创建另一份意图。原 payment_deadline 首次固定，重试不刷新。这样 Redis 动作在执行前就有持久恢复对象，即使服务进程退出，后台仍能按原身份找回。

```sql
-- rsd-example: document-init
INSERT INTO inventory_document_tab
  (idempotency_key,booking_id,order_id,item_id,quantity,reserve_request_hash,
   payment_deadline_s,status,ext,create_time,update_time)
VALUES (:order_id,:booking_id,:order_id,:item_id,:quantity,:request_hash,
        :deadline,'INIT',JSON_OBJECT('channel',:channel),:now,:now);
-- 自动提交或显式短事务；冲突/提交未知后按原订单重读，未确认前不调用Redis。
```

下面脚本统一实现 Reserve、Confirm、Release，避免三份数量检查漂移。它是库存服务内部执行器，调用前需完成 Document、业务依据和权限核验，不直接暴露给客户端。所有数量先规范校验再写，运行期仍可能出现部分写，调用异常按未知处理。脚本只维护实时状态，不发送 MQ，也不证明 MySQL 结果已提交。

```lua
-- rsd-example: inventory-mutate
-- KEYS: balance, booking, protect，必须同item hash tag。
-- ARGV: action, document_id, booking_id, order_id, item_id, quantity,
--       reserve_hash, action_hash, payment_deadline_s。
local action, doc, bid, oid, item = ARGV[1],ARGV[2],ARGV[3],ARGV[4],ARGV[5]
local qraw, rh, ah, deadline = ARGV[6],ARGV[7],ARGV[8],ARGV[9]
local cap = 1000000000000
local function integer(raw, signed)
  if not raw then return nil end
  local pattern = signed and '^%-?%d+$' or '^%d+$'
  if not string.match(raw,pattern) then return nil end
  local n = tonumber(raw)
  if not n or math.abs(n)>cap or tostring(n)~=raw then return nil end
  return n
end
local function typ(key)
  local t=redis.call('TYPE',key)
  return type(t)=='table' and t.ok or t
end
local function digest(s)
  return s and #s==64 and string.match(s,'^[0-9a-f]+$')
end
if action~='RESERVE' and action~='CONFIRM' and action~='RELEASE' then
  return {'ERROR','ACTION'}
end
local q, due=integer(qraw,false),integer(deadline,false)
if not q or q<=0 or not due or due<=0 or not digest(rh) or not digest(ah) then
  return {'ERROR','PARAMETERS'}
end
for _,v in ipairs({doc,bid,oid,item}) do
  if not v or v=='' then return {'ERROR','IDENTITY'} end
end
if typ(KEYS[2])~='none' and typ(KEYS[2])~='hash' then
  return {'ERROR','BOOKING_TYPE'}
end
local exists=redis.call('EXISTS',KEYS[2])==1
local state=nil
if exists then
  local b=redis.call('HMGET',KEYS[2],'document_id','booking_id','order_id',
    'item_id','quantity','reserve_hash','deadline','status')
  if b[1]~=doc or b[2]~=bid or b[3]~=oid or b[4]~=item or b[5]~=qraw
    or b[6]~=rh or b[7]~=deadline then return {'CONFLICT','IDENTITY'} end
  state=b[8]
  if state~='RESERVED' and state~='CONFIRMED' and state~='RELEASED'
    and state~='REJECTED' then return {'ERROR','BOOKING_STATE'} end
  if action=='RESERVE' then
    if ah~=rh then return {'CONFLICT','HASH'} end
    if state=='REJECTED' then
      return {'REJECTED',redis.call('HGET',KEYS[2],'failure_code') or 'UNKNOWN'}
    end
    return {'REPLAY','RESERVED',state}
  end
  local terminal=action=='CONFIRM' and 'CONFIRMED' or 'RELEASED'
  if state==terminal then
    if redis.call('HGET',KEYS[2],'terminal_hash')~=ah then return {'CONFLICT','HASH'} end
    return {'REPLAY',state}
  end
  if state~='RESERVED' then return {'CONFLICT',state} end
elseif action~='RESERVE' then
  return {'UNKNOWN','BOOKING_MISSING'}
end
if redis.call('EXISTS',KEYS[3])==1 then return {'DEFER','PROTECTED'} end
if typ(KEYS[1])~='hash' then return {'UNKNOWN','BALANCE_MISSING_OR_TYPE'} end
local s=redis.call('HMGET',KEYS[1],'total','available','booking','sold','status')
local total,available,held,sold=integer(s[1],false),integer(s[2],true),
  integer(s[3],false),integer(s[4],false)
if not total or not available or not held or not sold
  or total~=available+held+sold then return {'ERROR','BALANCE'} end
if s[5]~='ACTIVE' then return {'DEFER','NOT_ACTIVE'} end
local now=redis.call('TIME')[1]
local function record(st,reason)
  redis.call('HSET',KEYS[2],'document_id',doc,'booking_id',bid,'order_id',oid,
    'item_id',item,'quantity',qraw,'reserve_hash',rh,'deadline',deadline,
    'status',st,'occurred_at',now,'failure_code',reason or '')
end
if action=='RESERVE' then
  if ah~=rh then return {'CONFLICT','HASH'} end
  if tonumber(now)>=due then record('REJECTED','DEADLINE'); return {'REJECTED','DEADLINE'} end
  if available<q then record('REJECTED','INSUFFICIENT'); return {'REJECTED','INSUFFICIENT'} end
  if held>cap-q then return {'ERROR','RANGE'} end
  redis.call('HSET',KEYS[1],'available',string.format('%.0f',available-q),
    'booking',string.format('%.0f',held+q))
  record('RESERVED','')
  return {'OK','RESERVED',now}
end
if held<q then return {'ERROR','HELD_UNDERFLOW'} end
local target=action=='CONFIRM' and 'CONFIRMED' or 'RELEASED'
if action=='CONFIRM' then
  if sold>cap-q then return {'ERROR','RANGE'} end
  redis.call('HSET',KEYS[1],'booking',string.format('%.0f',held-q),
    'sold',string.format('%.0f',sold+q))
else
  if available>cap-q then return {'ERROR','RANGE'} end
  redis.call('HSET',KEYS[1],'booking',string.format('%.0f',held-q),
    'available',string.format('%.0f',available+q))
end
redis.call('HSET',KEYS[2],'status',target,'terminal_hash',ah,'terminal_at',now)
return {'OK',target,now}
```

脚本优先核验已有 booking 并重放原结果，再检查保护和当前余额。这使曾经成功的请求不会因为现在无货而被改写为失败。Reserve 重放返回原预占成功及当前状态，服务不能把已释放状态重新保存为 RESERVED。终态动作只接受原预占数量；原凭证不存在返回未知，不新建 booking，更不直接给可售加数。

执行确定后，结果事务先锁原 Document，核对当前状态和原凭证。RESERVED 结果只能从 INIT 保存；已经有一致结果则核验应有 Outbox 并返回，不能插另一事件。FAILED 必须对应原明确拒绝，不产生数量事件。同步调用和后台恢复都走同一结果函数，只是后台额外验证领取权限。

```sql
-- rsd-example: document-result
START TRANSACTION;
SELECT status,booking_id,quantity,version FROM inventory_document_tab
WHERE document_id=:document_id FOR UPDATE;
-- 应用核验原Redis凭证、参数、前置状态；一致已完成走查证分支。
UPDATE inventory_document_tab
SET status=:new_status,ext=CAST(:result_json AS JSON),version=version+1,
    retry_count=0,last_retry_at=NULL,lock_owner=NULL,lock_expires_at=NULL,update_time=:now
WHERE document_id=:document_id AND version=:expected_version AND status=:old_status;
-- 要求1行；后台还须在锁内核对本轮owner、租约和version。
INSERT INTO inventory_outbox_tab
  (event_id,document_id,item_id,event_type,event_content_hash,event_payload,create_time,update_time)
VALUES (:event_id,:document_id,:item_id,:action,:content_hash,CAST(:payload AS JSON),:now,:now);
-- FAILED分支不执行INSERT；任一步失败整体回滚。
COMMIT;
```

Lua 成功而结果事务失败时，仍保留 INIT，不向外返回无货，也不能换号重新扣。恢复任务核对原 booking 已 RESERVED 后，只补结果和原 Outbox；若 Redis 回包丢失，先读原凭证或在可信状态下用原参数重放。任何超时都沿同一 Document 收敛，不能用释放两件来“抵消可能的预占”，因为原执行本身还没查明。

结果 JSON 保存原执行的确定字段，重复恢复必须复用首次发生时间和参数，不覆盖先前支付或取消依据。主服务在构造事件时使用该固定证据，不以本次恢复时间伪装业务执行时间。这让以后对账能够区分动作发生、结果持久化和数量入账三个时刻，而不是看到一个没有语义的更新时间。

<a id="133-预占确认释放与过期"></a>

### 5.5.2 Confirm 与 Release：依据原事实推进终态

确认先读 Document，查到相同终态核验原结果并返回；相反终态冲突。仍 RESERVED 时，订单服务提供支付成功依据，库存验证原订单和支付归属后，调用统一 Lua 的 CONFIRM。Redis 已在同 booking 上迁移过则返回原终态与摘要，不再重复移数。结果事务保存 CONFIRMED 和原 CONFIRM 事件，提交后才返回确定成功。

释放使用同样的原身份，但业务依据不同。主动取消必须证明原请求已经不能再继续成交，内部超时核查先查 booking，再查订单与支付权威状态。合法待支付继续等待，查询未知保持预占，支付成功执行确认；只有确定允许释放才执行 RELEASE。订单状态是输入依据，不是客户端可以任意指定的字符串。

图 5-2：同一 booking 的两个终态互斥，未知留在原身份查询路径。

```mermaid
stateDiagram-v2
 [*] --> INIT: 持久固定原意图
 INIT --> FAILED: 明确拒绝及原结果保存
 INIT --> RESERVED: 预占凭证及结果事务完成
 RESERVED --> CONFIRMED: 支付依据且原booking确认
 RESERVED --> RELEASED: 可释放依据且原booking释放
 CONFIRMED --> [*]
 RELEASED --> [*]
 FAILED --> [*]
```

图表示已持久化业务状态，不把跨存储中间组合画成更多业务状态。Redis 已 CONFIRMED、Document 仍 RESERVED 是一个恢复窗口，不能解释成预占尚未终结。此时另一 Release 调用必须先读取原 Redis 终态并返回冲突，后台只补确认结果。Document 落后不授权重复选择终态，Lua 落后或丢凭证也不能凭 Document 当前状态猜测数量。

Confirm 和 Release 的服务层都需在返回前确认结果事务已提交。若 COMMIT 未知，按原动作查 Document 与 Outbox；已终态却缺对应事件是异常，需要取证修复，不把这种组合当正常成功。事件号是原 Document 加动作，调用超时不能变成另一个确认事件。同终态异参也要拒绝，不能只看状态相同就掩盖归属冲突。

一个购买两件的正常序列是：初始可售十、预占零、已售零；Reserve 后为八、二、零；Confirm 后为八、零、二。另一笔两件预占若取消，则从八、二、零回到十、零、零。两种终点是替代历史，不能同时算在同一个 booking 上。预占已确认后的退款不是 Release，是否回补库存要按售后、资源是否可重新出售及独立业务动作建模。

跨服务回调晚到时，先查资金和订单事实，不用通知到达时间裁决谁赢。库存服务守住本资源终态，订单协调方处理已扣款但资源不可确认等业务后果，例如退款或人工处置。让库存自行发起退款，会让它成为第二个订单编排者，恢复权限和证据都难以解释。

### 5.5.3 Relay 与消费者：投递和入账分别证明

Outbox / Inbox 的概念、发送与消费事务边界，以及独立账本的完整案例统一见[第 9 章通用方法](09-reliable-async-processing.md#async-methods)与[库存事件与账本](09-reliable-async-processing.md#async-inventory-ledger)。AWS 中文事务发件箱资料用于核对本地交接边界。[[9]](#ref-9) 本节保留本库存实现的可执行样例：Document、Outbox、Ledger 与 Balance 同分片，消费者在数量事务中同时入账和关闭原 Outbox，使用唯一流水与 CAS 保护，不额外复制一份通用 Inbox 教程。

Relay 先短事务领取到期事件，提交领取后才调用 MQ，不持数据库锁等待网络。发送前按原 event_id 查询 Ledger，若已入账且内容一致，只补查账关单；不存在才发布原 payload。终态事件还检查原 RESERVE 入账依赖，缺失时等待前置恢复而不是生成另一条预占事件。

```sql
-- rsd-example: relay-claim
START TRANSACTION;
SELECT status,version,lock_owner,lock_expires_at,last_retry_at,retry_count
FROM inventory_outbox_tab WHERE event_id=:event_id FOR UPDATE;
-- 锁内生成now，验证重试到期、PENDING或消费等待超时的POSTED、租约可接管。
UPDATE inventory_outbox_tab
SET lock_owner=:owner,lock_expires_at=:lease_until,version=version+1,
    last_retry_at=:now,update_time=:now
WHERE event_id=:event_id AND version=:expected_version
  AND status IN ('PENDING','POSTED')
  AND (lock_expires_at IS NULL OR lock_expires_at<=:now);
COMMIT;
-- 确认领取提交后外呼；保存本轮新version，后续回写必须携带。
```

MQ 确认接收后，Relay 条件写 POSTED、首次发布时间和最近发布时间，失败或未知保留原身份并按预算继续。回写校验原 owner、新 version、有效租约和允许状态；消费者若已经 PROCESSED，这次更新应为零行，Relay 重读后结束，不把 PROCESSED 写回 POSTED。发布可能发生但回写失败，因此 PENDING 不证明没发送。

消费者先验证来源、协议、事件内容及摘要，再从 Balance 开始读取数量与 version，随后查原 Ledger、原 Outbox 和前置依赖。这个顺序统一用于所有数量入口，避免不同 RR 快照和锁顺序破坏 CAS 证明。CONFIRM/RELEASE 必须发现同 Document、同数量的 RESERVE Ledger，且相反终态不存在；缺前置回滚并可靠等待，不能 ACK 后遗忘。

```sql
-- rsd-example: quantity-posting
START TRANSACTION;
SELECT total_stock,available_stock,booking_stock,sold_stock,version
FROM stock_balance_tab WHERE item_id=:item_id;
SELECT * FROM stock_ledger_tab WHERE event_id=:event_id;
SELECT event_type,event_content_hash,status,event_payload
FROM inventory_outbox_tab WHERE event_id=:event_id;
-- 应用重算摘要并核验归属。已有一致Ledger跳过CAS和INSERT，仅核验/补关单。
SELECT event_id,change_type,quantity,document_id,item_id
FROM stock_ledger_tab WHERE event_id IN (:reserve_event,:confirm_event,:release_event);
-- 首次终态须有匹配RESERVE且无相反终态；RESERVE不要求自己的流水预先存在。
UPDATE stock_balance_tab
SET total_stock=:total_after,available_stock=:available_after,
    booking_stock=:booking_after,sold_stock=:sold_after,
    version=version+1,update_time=:now
WHERE item_id=:item_id AND version=:expected_version;
-- 要求1行，失败则ROLLBACK并在新事务重读所有前提。
INSERT INTO stock_ledger_tab
  (event_id,document_id,operation_id,item_id,order_id,change_type,quantity,
   total_delta,available_delta,booking_delta,sold_delta,
   available_before,available_after,booking_before,booking_after,sold_before,sold_after,
   content_hash,create_time)
VALUES (:event_id,:document_id,NULL,:item_id,:order_id,:action,:quantity,
        0,:available_delta,:booking_delta,:sold_delta,
        :available_before,:available_after,:booking_before,:booking_after,:sold_before,:sold_after,
        :content_hash,:now);
-- 唯一冲突、内容冲突或下方关单失败，都回滚Balance与流水。
UPDATE inventory_outbox_tab
SET status='PROCESSED',processed_at=:now,version=version+1,
    lock_owner=NULL,lock_expires_at=NULL,update_time=:now
WHERE event_id=:event_id AND document_id=:document_id
  AND item_id=:item_id AND event_type=:action AND event_content_hash=:content_hash
  AND status IN ('PENDING','POSTED','DEAD');
-- 要求1行；0行须核验是否已有一致PROCESSED，否则整体回滚。
COMMIT;
-- 提交确认后才ACK；提交未知先查原event，不换号再记账。
```

before/after 由本事务读取的 Balance 加原 delta 计算，不能复制 Redis 当前快照。CAS 命中说明读取后该行未被其他已提交数量入口推进；其他事务更新后，旧版本必须失败并在新事务重读。唯一键冲突也可能在 CAS 后出现，此时必须回滚整个事务，再查询原流水核验，禁止 INSERT IGNORE 后提交余额。

已有一致 Ledger 的重复消费不改数量，只核对原 Outbox。若已 PROCESSED，结束事务后 ACK；若遗留状态尚未关闭，补完成标记。这是历史异常或旧路径的恢复，不是新正常流程会产生的半提交。同一快照中 PROCESSED 缺 Ledger 也属于异常，不能直接当成首次事件重做。

DEAD 表示停止自动发布，不撤销在途消息。合法晚到消费者仍可按原事件入账并推进 PROCESSED，人工不能因为看见 DEAD 就另造 event_id 补一遍数量。事件内容冲突需隔离，不能用本次消息覆盖原 Outbox 或原流水。消息重投与业务动作只发生一次是不同层面的约束。

用两笔订单验证乱序入账：实时先有甲预占两件、乙预占三件，再甲释放、乙确认。消费者先处理乙的确认时，因缺乙的预占流水而回滚并保留消息；它可以先完成甲的预占和释放，再完成乙的预占和确认。最终数量仍为可售七、预占零、已售三。这个过程不要求恢复原实时顺序，却必须保住每笔终态对原预占的依赖。仅按消息时间排序，既不能证明完整，也不能替代原事件核验。

再注入两个数量消费者同时处理同一事件。两者读到相同 Balance 版本，都没查到 Ledger。第一个 CAS 成功后持有行锁并完成流水和关单；第二个等待后旧版本条件不满足，整个事务回滚。它在新事务读到原流水和完成状态，确认重复后 ACK。若把第二个事务的 CAS 失败忽略，继续插流水后只吞唯一冲突，就失去了统一回滚证明。验证用例必须检查余额和流水两边，而不仅是消费者没有抛异常。

不同事件也可能竞争同一余额版本。失败者重读并重新计算 after，不能在新版本上继续提交旧 before/after。流水唯一约束只防同事件重复，CAS 才保护同单元不同事件的数量序列；两道防线分别针对不同竞争。相反终态唯一约束再防同预占的两个终结动作，内容核验防同身份被替换参数，任何一层都不能被另外一层省略。

### 5.5.4 管理调整与终态凭证清理

ADJUST 改变业务供给，使用预先申请并持久保存的独立 operation_id。它不创建交易 Document，不经过交易 Outbox/MQ。管理端验证操作者、范围、审批及非零 delta 后，先在 MySQL 同事务更新 Balance 和插入 ADJUST Ledger，再按原操作号同步 Redis 的 total 与 available。两侧确认后才返回成功，单边失败保留已提交事实。

初始化是授权调整的特殊入口：空白 Balance 零行与初始 ADJUST 在同一事务创建，随后同步 Redis。普通交易或修复遇到缺行不能擅自填零，也不能绕过供给流水直接初始化十万。调整摘要绑定操作号、库存单元、delta 和原因，重试沿原摘要和原操作号，不把申请时间作为新的业务身份。

数量入账与普通消费者共用 Balance CAS 和 Ledger 原子提交规则，但 ADJUST 不检查交易 RESERVE、不更新 Outbox。流水的 document_id/order_id 为空，operation_id 非空；总量增量等于可售增量，预占和已售保持不变。冲突回滚后查原调整，一致则继续同步 Redis，不重复写账。

```sql
-- rsd-example: adjust-posting
START TRANSACTION;
SELECT total_stock,available_stock,booking_stock,sold_stock,version
FROM stock_balance_tab WHERE item_id=:item_id;
SELECT * FROM stock_ledger_tab WHERE operation_id=:operation_id OR event_id=:event_id;
-- 已有一致原调整只返回原账，随后查证Redis；新调整才继续。
UPDATE stock_balance_tab
SET total_stock=total_stock+:delta,available_stock=available_stock+:delta,
    version=version+1,update_time=:now
WHERE item_id=:item_id AND version=:expected_version;
-- 应用先验证after范围、total非负、审批与原摘要；要求命中1行。
INSERT INTO stock_ledger_tab
  (event_id,document_id,operation_id,item_id,order_id,change_type,quantity,
   total_delta,available_delta,booking_delta,sold_delta,
   available_before,available_after,booking_before,booking_after,sold_before,sold_after,
   content_hash,create_time)
VALUES (:event_id,NULL,:operation_id,:item_id,NULL,'ADJUST',:absolute_delta,
        :delta,:delta,0,0,:available_before,:available_after,
        :booking_before,:booking_before,:sold_before,:sold_before,:adjust_hash,:now);
COMMIT;
-- CAS、唯一冲突及提交未知均按原operation_id查证；禁止新建调整抵消未知。
```

管理事务和消费者要使用相同的 Balance 版本协议。后台正在入账时，管理员读到旧版本，更新失败后重读全部数量与原操作，不能把旧 after 强写到新版本。若另写一个管理脚本直接覆盖总量，即使数据库最后仍满足守恒，也可能删掉刚入账的预占或确认。审计需要记录操作人与审批依据，示例 Schema 只保留数量核心，正式管理接口应把这些依据保存在同事务审计记录或可靠引用中，并计入新增写入预算。

以下脚本只处理管理同步，业务服务先核验已提交的原调整流水。保护键可阻止写，调整凭证与余额同槽；凭证不自动清理，不能照搬 booking 的终态 TTL。示例仍受 Lua 非回滚、凭证丢失和旧写隔离边界约束。

```lua
-- rsd-example: inventory-adjust
-- KEYS: balance, adjust-proof, protect；ARGV: operation_id, delta, request_hash。
local op,raw,h=ARGV[1],ARGV[2],ARGV[3]
local cap=1000000000000
local function number(s)
  if not s or not string.match(s,'^%-?%d+$') then return nil end
  local n=tonumber(s)
  if not n or math.abs(n)>cap or tostring(n)~=s then return nil end
  return n
end
local function typ(k)
  local t=redis.call('TYPE',k);return type(t)=='table' and t.ok or t
end
local d=number(raw)
if not op or op=='' or not d or d==0 or not h or #h~=64
  or not string.match(h,'^[0-9a-f]+$') then return {'ERROR','PARAMETERS'} end
local p=typ(KEYS[2])
if p~='none' and p~='hash' then return {'ERROR','PROOF_TYPE'} end
if p=='hash' then
  local r=redis.call('HMGET',KEYS[2],'operation_id','delta','request_hash')
  if r[1]==op and r[2]==raw and r[3]==h then return {'REPLAY','ADJUSTED'} end
  return {'CONFLICT','PROOF'}
end
if redis.call('EXISTS',KEYS[3])==1 then return {'DEFER','PROTECTED'} end
if typ(KEYS[1])~='hash' then return {'UNKNOWN','BALANCE'} end
local r=redis.call('HMGET',KEYS[1],'total','available','booking','sold','status')
local t,a,b,s=number(r[1]),number(r[2]),number(r[3]),number(r[4])
if not t or not a or not b or not s or t<0 or b<0 or s<0
  or t~=a+b+s or r[5]~='ACTIVE' then return {'ERROR','BALANCE'} end
if t+d<0 or t+d>cap or math.abs(a+d)>cap then return {'ERROR','RANGE'} end
redis.call('HSET',KEYS[1],'total',string.format('%.0f',t+d),
  'available',string.format('%.0f',a+d))
redis.call('HSET',KEYS[2],'operation_id',op,'delta',raw,'request_hash',h)
return {'OK','ADJUSTED'}
```

正向调整先写数量账而 Redis 未更新，通常表现为少卖；负向调整先写账而 Redis 尚未收紧，会有继续出售已撤回供给的窗口。两者不能都称为可忽略的最终一致。当前流程如实保留这个风险；若不能接受，先冻结相关实时写入并设计恢复，或另设计先收紧可售、后完成数量账的协议，明确每个单边窗口。不能只交换调用顺序就宣称得到原子性。

对账发现调整差异，沿原 operation_id 查 Ledger 和 Redis 凭证，证据可信时续做原同步，证据不足则保护资源并显式修复。本文不虚构第四类自动调账扫描任务。调账改变业务供给，对账修复恢复已发生事实，二者不能互相替代；将差异通过新增补货调平可能掩盖真实丢失与重复执行。

booking 清理先确认 MySQL 已 FAILED/CONFIRMED/RELEASED，且应有 Outbox 已提交，再核验原 Redis 终态及摘要设置 TTL。清理失败保留 Key，不回滚业务终态；通过持久清理入口重试和告警处理。下面只展示终态核验与不续长窗口，不由 Redis 自行证明 MySQL 已提交。

```lua
-- rsd-example: booking-cleanup
-- KEYS[1]=booking；ARGV: document_id, booking_id, stored_state, hash, ttl_ms。
local state=ARGV[3]
if state~='REJECTED' and state~='CONFIRMED' and state~='RELEASED' then
  return {'ERROR','NOT_TERMINAL'}
end
local ttl=tonumber(ARGV[5])
if not ttl or ttl<=0 or ttl%1~=0 or ttl>86400000 then return {'ERROR','TTL'} end
local t=redis.call('TYPE',KEYS[1]);t=type(t)=='table' and t.ok or t
if t=='none' then return {'OK','MISSING'} end
if t~='hash' then return {'ERROR','TYPE'} end
local r=redis.call('HMGET',KEYS[1],'document_id','booking_id','status')
if r[1]~=ARGV[1] or r[2]~=ARGV[2] or r[3]~=state then return {'CONFLICT','IDENTITY'} end
local field=state=='REJECTED' and 'reserve_hash' or 'terminal_hash'
if redis.call('HGET',KEYS[1],field)~=ARGV[4] then return {'CONFLICT','HASH'} end
local current=redis.call('PTTL',KEYS[1])
if current==-1 or current>ttl then redis.call('PEXPIRE',KEYS[1],ttl) end
return {'OK','TTL_SET'}
```

示例限制 TTL 输入不超过一天只是参数防错，不证明一天足够安全；具体保留时长必须覆盖已通过主库检查的旧执行请求。清理后新请求从 MySQL 返回原终态，但清理前已经暂停的旧请求可能绕过这一读取，因此不能仅以“重试都先查库”证明安全。若无法限制旧调用存续，应增加可验证的世代栅栏或保留更久的终态墓碑。

### 5.5.5 三类补偿、租约与旧执行者

三类自动业务补偿分别负责 INIT、RESERVED 和 Outbox。它们复用正常业务函数，不能在后台另写一套扣减算法。扫描条件、重试策略和完成证据各不相同；正常消费者重试、对账、显式修复与 TTL 清理不算同一类补偿。将所有未决状态交给一个按 status 分支的大任务，会让依赖与重试预算难以核对。

| 任务 | 首先查什么 | 允许动作 | 完成条件 |
|---|---|---|---|
| INIT | 原 Document 与 booking 的执行凭证 | 补原预占结果；证据可信时重放原 Reserve | RESERVED及事件，或确定拒绝后的FAILED |
| RESERVED | 原 booking，再查订单及支付事实 | 补已有终态；首次合法Confirm/Release | 原终态及对应Outbox提交 |
| Outbox | 原 Ledger、内容和前置依赖 | 原事件重投或遗留查账关单 | 数量事务完成或转明确处置 |

INIT 不等于从未调用 Redis。若原 booking 已 RESERVED，只补 MySQL 结果；若已明确 REJECTED，只补 FAILED；若没有记录，只有在能证明执行状态连续可信、没有丢凭证的正常路径才允许原号重放。切主回滚、脚本异常和不明缺 Key 不能走自动首次扣减，保留 INIT 与证据并告警。

RESERVED 也不等于合法待支付。Redis 可能已经 CONFIRMED 或 RELEASED，而结果事务未完成，任务先补原终态，再考虑是否需要查询订单。Redis 与 Document 都 RESERVED 时，支付成功确认，稳定支付失败或窗口关闭且订单允许释放才释放，普通支付尝试失败但支付意图仍有效则继续等待。订单未知不能通过释放来缩短任务年龄。

Outbox 任务查到一致 Ledger 就不再发布数量动作，必要时补关单；查不到才按原 payload 重投。达到投递预算置 DEAD 并告警，停止自动反复发送。人工重启必须明确原事件身份、内容、范围和速率，不能换事件号绕过去重。MQ 已确认但长时间未入账，也要按消费者依赖与存活情况查证，不能无限快速重发。

领取使用短事务。先 FOR UPDATE 锁定目标，锁内生成当前时间，判断状态、到期与租约，再保存 owner、截止和新 version。事务提交后才外呼。last_retry_at 记录本阶段最近一次领取，续租与普通状态观察不刷新；退避由任务类别、次数和封顶策略计算，首次 NULL 单独处理。INIT 转 RESERVED 时重置本阶段重试信息，不沿用旧阶段的失败预算。

租约只证明谁有权推进本地状态，不撤销已发送到 Redis 或 MQ 的调用。旧 Worker 暂停后恢复，即使本地条件回写被拒绝，外部可能已经执行；接管者仍需按稳定身份查询。把租约代次加入 booking 或 event_id，会把恢复变成新的业务动作，所以执行身份与领取身份必须分开。

同步接口可以在后台持有租约时完成同一原结果，但提交要通过真实状态与身份校验并递增 version、清空租约。旧后台随后回写必须失败并重读，不得覆盖终态或 PROCESSED。同步与后台都锁原 Document，消费者与 Relay 在 Outbox 上也用版本隔离，避免“我曾经领取过”成为永久修改权限。

对外调用前后都应观察取消和保护范围，但不能把本地超时当成目标取消。后台预算与在线预算分开，故障恢复时减少新预占，为查单、确认、释放和补账保留连接。最老未决年龄持续上升时，先判断是缺业务依据、证据丢失还是处理能力不足，不用扩大重试次数掩盖无法自动解决的状态。

<a id="134-权益码与日期库存的交易闭环"></a>
<a id="136-完整案例日期库存的交易闭环"></a>
<a id="inventory-extensions"></a>

### 5.5.6 对账修复、故障验证与扩展边界

对账先取证和告警，显式配置修复才允许改变状态。按库存单元限定范围，收集 Redis 余额及 booking、Document、Outbox、Ledger 和 Balance，核对共同截点与在途窗口。正常异步差额由尚未入账事件解释，INIT 中可能执行但未存结果的动作单列未知；不能用一个当前 Redis 数字减一个旧 Balance 就自动调账。

```text
可解释的实时数量差额
  = 已形成确定执行结果、尚未数量入账的事件delta
  + 已查明但尚未保存结果的执行delta
  + 已明确识别的管理调整单边差额
未知执行单独列出，不猜测成0，也不当作可以继续出售的额度。
```

取证期间对相关实时写入设置短时保护，等待或隔离旧写，固定 MySQL 快照后读取完整范围。数量消费者可能继续推进，因此比较要使用同一数量账快照及其 Ledger/Outbox；不能分别读到入账前余额和入账后事件状态。保护丢失、分页未完成或归档证据缺失，本轮标记未完成，不能保存为对账通过。

账内复核可以独立从初始化与全部合法调整加交易流水重算，不在 Redis 短保护窗口内全量扫描多年历史。结果要分成账内不一致、正常传播延迟、业务结果缺失、未知执行与真实缺口。每类有不同责任人和修复入口，防止一个“自动调平”动作破坏所有原始证据。

修复只处理明确配置的库存单元、原事件和差异范围，重新取证后优先复用原函数：补结果、补原事件、原事件入账或受控重建。修复前保存原值、来源与审批，修复后核对证据再关闭异常。管理补货改变供给，不能用来替代修复缺失流水；已经真实超卖也不能将 available 截零让报表恢复绿色。

| 故障窗口 | 必须保留的证据 | 恢复动作与禁止事项 |
|---|---|---|
| INIT提交未知 | 原订单键、主库状态 | 查原记录，未确认前不换booking执行 |
| Lua成功，结果事务未完成 | INIT、原booking及执行时间 | 只补原结果和事件，不再扣数量 |
| 终态Lua成功，Document仍RESERVED | booking终态、原动作摘要 | 补原终态，不按本次扫描原因改写 |
| MQ接收但确认丢失 | 原Outbox及事件内容 | 查账或重投原事件，不能生成新event |
| 入账提交后ACK丢失 | Ledger与PROCESSED | 查原记录确认，不再应用delta |
| 终态事件先到 | 原RESERVE依赖 | 可靠等待前置，不提前ACK遗忘 |
| 旧Relay迟到回写 | 原owner、version与当前状态 | 条件更新失败后重读，不降级完成状态 |
| Redis切主丢booking | 节点/日志、全部未决和已提交结果 | 冻结查证，缺Key不等于未执行 |
| Lua中途异常 | 原参数、错误、各键快照 | 保护并核查部分写，不按失败重扣 |
| 负向调整单边提交 | 原调整Ledger与凭证 | 收紧写入并原号修复，不伪造已同步 |

Redis 重建最敏感的部分是未决执行。已入账 Ledger 并不覆盖所有实时成功，Document 已保存结果也可能尚未数量入账；有些 INIT 又可能已经执行。恢复先关闭相关新写，隔离旧执行者，确认已提交结果、待入账事件、调整与未知集合，再建立可证明的数量基线和凭证集合。证据不足时保持争议范围冻结，不能承诺“从账本重放即可无损重建”。

需要引入新世代时，旧 booking 的归属和结果仍可查，确认释放继续沿既定恢复协议，不让原订单因为新世代被当作新购买。新请求必须知道历史身份是否已占用；迁移只改路由目录，不重新分配原意图。直接更换取模规则会让重试跨库，原库唯一键也防不住新库再建一份预占。

扩展多 SKU 后，一订单一 item 的唯一键改为订单明细与预占轮次，订单协调方保存逐项成功、拒绝和未知。跨库部分成功时先查明未知，再可靠释放已知可释放项。库存只裁决自己的单元，不把多资源原子成功伪装成多次本地提交。Seata 中文 TCC 文档展示了业务方需要显式提供预留与终结操作；本例借用这一边界认识，并不声称已经接入完整 TCC 平台。[[10]](#ref-10)

| 扩展对象 | 原假设哪里不再成立 | 需要补充的协议 |
|---|---|---|
| 多仓 | 相同SKU数量不一定可相互履约 | 仓归属、路由、在途调拨及跨仓补偿 |
| <a id="1362-日期型资源的额外约束"></a>日期库存 | 一次购买需要多个日期资源 | 逐日身份、集合预占与部分成功恢复 |
| <a id="1347-券码资格凭证与敏感数据"></a>券码 | 数量足够不等于有同样可用的具体码 | 唯一码归属、资格凭证和不可逆发放边界 |
| 供应商库存 | 本地余额不拥有外部资源 | 原供应商请求号、查证、预订与确认合同 |
| 退款回补 | 已确认资源未必还能再次出售 | 独立售后动作、可回补条件及原交易关联 |

上线验证直接从活动 Markdown 提取 DDL 和 Lua，避免维护另一份待测代码。先跑建表、约束和 JSON 解析，再验证最后一件并发争抢、同号重放、异参冲突、终态互斥、CAS 失败、流水唯一冲突、关单失败与提交未知。SQL 模板中的分支由应用驱动，不能只检查语法就宣布整个协议正确；没有实现的订单查询与恢复控制面应明确作为前提。

本章样例于 2026-12-27 在专用 MySQL 8.4.13 与 Redis 7.0.15 上执行了从 Markdown 提取的行为用例。覆盖七张表建表、基线最后一件并发竞争、确认释放互斥、数量入账的流水冲突和关单失败回滚，以及原 Lua 的重放、参数拒绝、保护、调整与终态清理。它们证明这些限定路径的实际行为，不是吞吐压测，也没有模拟复制回滚、完整订单服务或自动灾难恢复；这些故障合同仍须在对应部署环境演练。

性能验证保持同一数据形态，分别测首次成功、稳定拒绝、重复读取、终结、投递与数量入账，随后叠加后台任务。改变热点占比而保持总 QPS，能够发现单行和单槽限制；注入消费者降速观察最老事件年龄，检验净追平预算。Redis 重启、复制回滚与旧 Worker 暂停恢复则用于检验故障边界，不能只在健康单实例中跑高吞吐。

上线分批使用未售卖库存单元，先验证路由、供给总量和事件协议，再给少量流量。迁移老单元时停止新增，处理或可靠接管未决，核对原库存与身份，隔离旧写后切换；失败回到暂停，不通过清空 booking 或重置余额回退。代码版本回退也不能撤销已经形成的业务结果，旧版本必须能读取已提交的新状态，否则只能暂停并继续修复。

监控应能沿订单、booking 和事件查到原证据，但聚合指标避免使用全部订单号作标签。按动作、库存单元热度与分片观察成功率、拒绝原因、提交未知、结果事务尾延迟、锁等待、重试放大、最老未决与入账年龄。守恒与双终态属于单笔安全违例，不能用平均成功率抵消；延迟与恢复时间则按业务允许窗口持续治理。

本章的停止条件也同样具体：如果纯 MySQL 已满足成功写、查询、恢复与成本目标，就不必继续升级；如果组合方案的凭证或结果无法闭合，就减少新承诺并查证；如果持续负载超过行和实例预算，就分配不重叠额度、增加资源或调整承诺。架构演进改变的是等待、存储与恢复责任，每一步都要能回到同一笔订单解释资源到底归谁。

验收时将故障注入点写成可重复步骤。例如在 Redis 迁移后、结果事务前暂停进程，客户端只能得到处理中；重启后原 Document 仍 INIT，原 booking 可证明 RESERVED，恢复只新增原 Outbox 并保存结果，Redis 可售不再减少。随后让 MQ 连续投递相同事件，MySQL 只产生一条数量流水。若测试只看最后库存相等，可能漏掉先多扣后错误加回的过程，因此同时比较原身份、流水条数和每个阶段的结果。

对结果事务的验证要在更新 Document 后、插入 Outbox 前制造失败。整个事务回滚后 Document 仍处于旧状态，原 Redis 执行凭证保留，恢复可以再次补交；不能留下终态无事件的半成品。对数量事务则在 Balance CAS 后、Ledger 插入后以及 Outbox 关单前分别注入失败，三类状态全部应回滚。提交成功但客户端超时属于另一条用例，须通过原事件查询确认已经完成，不能与确定回滚混为一谈。

保护与清理也应做交错验证。先让旧调用完成 Document 检查后暂停，再让另一调用完成终态与清理，最后恢复旧调用，确认保留窗口或实际栅栏能阻止首次扣减重现。只验证新请求会先查终态，不能覆盖这个旧请求窗口。保护锁过期后暂停修复任务，恢复时必须重新取得保护并重新取样，不能使用暂停前的余额覆盖期间的新变化。

管理员调整则同时检查账和实时执行。首次补货五件，MySQL 只追加一条调整流水，Redis 的总量与可售各加五；重复同号参数返回原结果，异参冲突。负向撤回供给时制造两侧同步间隙，记录仍可能被出售的数量和采取的保护动作，把已接受风险暴露出来。没有实现冻结或收紧协议之前，不把演进建议写进当前能力表。测试结果应能区分已验证机制、外部合同和仍待设计的保证。

## 5.6 参考资料

1. <a id="ref-1"></a> Malcolm Featonby，AWS Builders’ Library，[Making retries safe with idempotent APIs](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/)。用于稳定请求身份与重试意图；实际核验：2026-12-27。
2. <a id="ref-2"></a> Oracle，[MySQL 8.4 Reference Manual：Locking Reads](https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/innodb-locking-reads.html)。用于锁定读与并发裁决边界；实际核验：2026-12-27。
3. <a id="ref-3"></a> Oracle，[MySQL 8.4 Reference Manual：Consistent Nonlocking Reads](https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/innodb-consistent-read.html)。用于事务快照与可见性；实际核验：2026-12-27。
4. <a id="ref-4"></a> Oracle，[MySQL 8.4 Reference Manual：CHECK Constraints](https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/create-table-check-constraints.html)。用于行表达式约束；实际核验：2026-12-27。
5. <a id="ref-5"></a> Betsy Beyer、Chris Jones、Jennifer Petoff、Niall Richard Murphy 编，*Site Reliability Engineering*，O’Reilly，2016，[Handling Overload](https://sre.google/sre-book/handling-overload/)。用于过载成本与负载保护；实际核验：2026-12-27。
6. <a id="ref-6"></a> Redis，[Scripting with Lua](https://redis.io/docs/latest/develop/programmability/eval-intro/)。滚动官方文档，用于脚本执行边界；实际核验：2026-12-27。运行期失败仍需专门实验，不由健康执行结果外推。
7. <a id="ref-7"></a> Redis，[WAIT](https://redis.io/docs/latest/commands/wait/)。滚动官方文档，用于复制确认与故障切换保证边界；实际核验：2026-12-27。
8. <a id="ref-8"></a> Redis，[Redis Cluster specification](https://redis.io/docs/latest/operate/oss_and_stack/reference/cluster-spec/)。滚动官方文档，用于 Hash Tag 与同槽；实际核验：2026-12-27。
9. <a id="ref-9"></a> AWS 规范性指导，[事务发件箱模式](https://docs.aws.amazon.com/zh_cn/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html)。用于本地事实与事件意图共同提交；实际核验：2026-12-27。
10. <a id="ref-10"></a> Apache Seata，[TCC 模式](https://seata.apache.org/zh-cn/docs/user/mode/tcc/)，v2.6。用于业务预留、确认与取消的责任划分；实际核验：2026-12-27。
