# 第 4 章 常用数据建模：表的职责、结构选择与案例组合

建模从“一行代表什么”开始，再决定哪些事实共同提交、哪些内容冻结保存、谁可以推进状态，以及故障后凭什么恢复。本章先介绍不同类型表的作用，再选择宽表、子表、JSON、EAV 与约束，再通过商品、订单、库存、任务和 MySQL 不停机扩容五个独立案例组合这些模型，检验业务身份和执行证据在日常修改及物理位置变化后能否保持连续。

> **本章结论**：主表描述对象，明细和关联描述组成，版本与快照解释历史，审核与操作单保存决定，余额与流水记录资源变化，幂等、事件和任务记录支撑可靠执行。表名不是保证：唯一约束、事务边界、条件更新、执行侧防重和保留规则共同决定模型是否正确。先定义事实与不变量，再选择表结构和物理位置。

所有案例均为本书的教学设计。SQL 采用 MySQL 8.4 语法，字符标识默认区分大小写，ASCII 专用列另行声明；主要展示 Schema、约束和关键事务，省略生产中的部分权限、审计及运维字段；示例不是可直接部署的业务系统。命名参数由应用绑定，注释中的分支、影响行数判断和重试必须由应用执行。未进行实库验证的内容不视为已验证实现。文中规模、期限和性能数字若未另有说明，均为场景假设。

<a id="table-types"></a>
## 4.1 常用表的类型与职责

### 4.1.1 主表、明细表、关联表与扩展表

表的类型按业务职责划分，物理实现可以合并，但责任必须可以分别说明。主表的一行通常标识一个有稳定身份的业务对象，例如一笔订单或一个商品；明细的一行属于对象的一个组成项，例如订单的一条商品行；关联表的一行描述两个对象之间的一次关系，关系自身也可能有金额、角色、有效期和状态。不能因为两张表都包含订单号，就认为它们保存的是同一种事实。

Codd 的关系模型讨论了数据的逻辑表示、冗余与一致性，并强调表示方式变化不应迫使使用者理解底层组织细节。[[1]](#ref-1) 本章据此先讨论身份和依赖，再讨论物理库表；下文的电商对象划分属于场景推导，不是论文规定的业务模板。

| 类型 | 一行代表什么 | 常见身份与约束 | 主要修改方式 |
| --- | --- | --- | --- |
| 主表 | 一个长期存在的业务对象 | 平台对象 ID；外部身份另有命名空间 | 领域命令、版本或状态守卫 |
| 明细表 | 对象中的一个可识别组成项 | 主对象 ID + 稳定行号 | 随主对象提交，或明确独立生命周期 |
| 关联表 | 对象之间的一条关系 | 两端身份 + 业务关系维度 | 建立、终止或调整关系属性 |
| 扩展表 | 某类对象的专属事实 | 主对象 ID，或主对象 ID + 扩展身份 | 按领域规则修改，不覆盖其他子域 |

例如一笔订单含两件同款商品，是否需要两条明细，要看它们能否分别退款、履约或采用不同优惠。行号不能简单取 SKU：同一 SKU 可能因为价格计划、赠品关系或履约窗口不同而合法出现两行。支付与订单的关系也不能预设为一对一；合并支付、分次付款或分摊退款需要显式关系及金额约束。关系图要表达业务允许的基数，而不是照搬当前页面只有一笔支付的表现。

扩展表适合保存有独立类型、约束或更新节奏的内容，例如酒店入住属性。把主表的后半部分列机械搬到子表并不会自动降低耦合；若永远一起读写、没有独立约束，还会增加连接和一致性成本。判断拆分时先列共同变化的字段、事务需求、查询频率和权限，不以列数作为唯一标准。

### 4.1.2 草稿表、版本表、快照表与状态记录

草稿是可以继续修改的工作副本，版本是可被唯一指认的一次修订，快照是能够解释某次决定的冻结内容，状态记录则说明生命周期如何推进。它们可以使用相同字段，却不能共用含义模糊的“最新版”。需要明确编辑修订号、Schema 版本、正式发布版本和下游投影版本分别保护什么。

```mermaid
flowchart TD
    D["草稿：可编辑工作副本"] -->|冻结一次修订| V["版本：确定内容身份"]
    V --> S["快照：完整解释依据"]
    V --> A["审核：绑定确定候选"]
    A -->|通过且基线有效| P["发布决定"]
    P --> C["当前指针"]
    P --> H["历史引用：订单或审计"]
```

图 4-1：可变草稿经冻结形成候选，审核和发布都引用确定内容。

保存版本号而不保存内容或可恢复引用，不能还原历史。只保存差量时，还需要基线、顺序和解析器；保存完整快照则增加空间，但恢复不依赖一长串差量。二者可以组合，例如定期完整快照加中间修订，但保留和重建规则必须覆盖仍被引用的历史。快照不必物理独立成表：不可变版本行可以直接保存小载荷，大载荷可以保存经过验证的对象存储引用。

状态记录也不等于内容版本。订单支付成功推进状态，未必改变成交商品快照；商品修正标题形成编辑修订，未必立即发布。主表保存当前状态有利于裁决，迁移记录保留前后状态、操作身份、原因和依据；仅记录最终状态无法解释竞争和人工处置。状态历史用于追溯，合法迁移仍由当前权威状态与守卫裁决，不能让应用按历史日志最后一条的偶然排序选择当前事实。

### 4.1.3 业务操作单、审核表与审计记录

业务操作单代表“要办理一次什么动作”，例如一次支付、退款或库存预占；审核表代表“对什么确定输入作出了什么决定”；审计记录代表“谁在什么上下文通过哪个入口做了什么”。它们关注的时间、身份和恢复方式不同。支付渠道响应丢失后，系统需要原支付单继续查证；一条普通访问日志即使写了调用超时，也不能承担支付结果查询和并发防重。

| 记录 | 保存的核心事实 | 不能替代的内容 |
| --- | --- | --- |
| 操作单 | 稳定操作号、原始意图、执行参数、当前结果 | 不能只用订单当前状态推断每次操作结果 |
| 审核决定 | 候选身份、审核轮次、决定、依据、操作者 | 不授予对修改后候选的自动批准 |
| 状态迁移 | 原状态、目标状态、触发操作和原因 | 不包含每个外部执行的完整凭证 |
| 审计记录 | 调用主体、权限上下文、修改范围和证据引用 | 不天然具备业务唯一性和事务执行权 |

同一退款申请可以有多轮审核；审核驳回后重提应有新的候选或轮次，不能覆盖上次决定，造成看不出当时审核了什么。审核通过也不表示渠道已经退款，实际执行还需操作单和资金事实。若审核只绑定订单号，而申请金额后来变化，批准决定便可能被错误用于另一笔动作。

审计字段需要控制敏感载荷和访问权限。为恢复保存请求身份，不代表可以无限保存个人信息；删除或脱敏前，应确定仍需保留哪些合法证据。业务记录与审计是否同事务取决于合同，但不能把事务外尽力发送的日志宣称为每次决定都必有的证据。高风险操作应在权威事务内保存必要审计或可靠交接记录，并使人工修正也使用稳定操作号。

### 4.1.4 余额表、资源表与流水账本

余额表回答当前还有多少资源，流水回答哪些已经生效的变化使它变成现在这样。库存、用户余额、优惠额度和配额都可能使用这组模型，但各自的不变量和入账依据不同。库存的可售、预占、已售不是三个可以独立任意修改的数字；一次预占需要同时说明谁占用、占多少、什么情况下确认或归还，以及对应的变化记录。

```mermaid
erDiagram
    RESOURCE ||--|| BALANCE : "当前数量"
    RESOURCE ||--o{ OPERATION : "操作意图"
    OPERATION ||--o{ LEDGER_ENTRY : "已生效变化"
    BALANCE ||..o{ LEDGER_ENTRY : "同事务维护或显式异步入账"
```

图 4-2：操作身份解释变化归属，余额与流水需要声明一致性边界。

流水一旦确认生效，应保留原动作、数量、业务身份和依据。业务纠错通常产生关联原流水的冲正或补偿记录，不直接改写旧流水，使历史无法解释。初始化和管理调账也要有来源，否则从交易流水求和不能推出完整余额。金融资金账本还有借贷平衡、币种和清算等要求，不能把库存流水的简化样式直接当成完整会计模型。

余额与流水在同一事务中维护时，可以同时验证数量变更和凭证存在；流水异步生成时，必须说明哪个存储裁决实时数量、什么记录是异步入账依据，以及差异在哪个水位下比较。不能把异步账本的滞后误认为在线余额可以随意补齐。也不能因为总量守恒就认为正确：错误订单占用正确数量，同样需要按身份和原输入发现。

### 4.1.5 幂等请求表、Outbox 与 Inbox

三种记录分别回答：这个请求是否已经执行、这个已提交事实是否需要发布、这个消费者是否已经处理。它们常常协作，却不能合成一个跨系统的“成功”标志。同一事件可以由积分、优惠券和通知分别处理，各消费者有自己的完成凭证；源事件不因订阅者有三个就必须复制成三份事实。

| 记录 | 稳定身份 | 与什么一起提交 | 重复时怎么处理 |
| --- | --- | --- | --- |
| 幂等请求 | 认证作用域 + 操作类型 + 原请求号 | 本地业务结果；跨存储时另有恢复协议 | 同参取原结果，异参拒绝 |
| Outbox | 事件号及业务事件唯一键 | 产生该事实的业务修改 | 原事件号重投，载荷保持不变 |
| Inbox | 消费者名 + 事件号 | 本消费者的业务效果与完成证据 | 核对内容一致后复用原结果 |

同一业务操作还需要业务唯一约束，例如订单行的同一次库存扣减，不能仅因调用方错误更换请求号就再执行一遍。请求幂等保护请求重试，业务唯一性保护真实动作，两者作用域应在 Schema 中分别表达。参数摘要只帮助检测同键异参，不能替代业务身份或权限；摘要规范需要版本化，并排除接收时间、追踪号等非业务变化。

Outbox 保存已成立的事件事实，任务记录未来要做的工作，两者不是同一语义。事件可以触发多个任务，而任务重试也不应创造新的事实事件。接收 MQ 确认不能证明业务消费者已经完成；消费者提交成功后 ACK 丢失，允许再投递而不能重复生效。Kafka 的幂等生产与事务能力有其系统边界，不能直接推导外部数据库和渠道副作用恰好一次。[[2]](#ref-2)

### 4.1.6 任务表、执行记录、租约与检查点

任务表定义要处理的工作，执行记录保存某次尝试，任务项保存最小可核查输入与结果，租约授予临时推进权，检查点声明可靠完成到哪里。它们是逻辑职责，轻量任务可以合并字段；需要独立重试、并发领取或审计时，再拆分物理表。不能用一个任务状态同时表示输入是否冻结、哪个工作者负责，以及每个项目是否都成功。

以导入一批商品为例，任务身份在受理时固定，输入文件版本和映射规则被冻结；第一次执行崩溃，第二次尝试仍属于原任务。若任务分成多个分片，各分片分别领取和推进，任务整体完成依赖所有必需项均有可解释归宿，不是最后一个工作者返回成功。解析失败、确定业务拒绝和提交未知应分别记录，不能全部转成一个可无限重试的 FAILED。

租约到期只表示旧执行者不再有权提交受保护结果，不代表它已经停止运行或外部调用从未发生。租约身份、单调代次、截止时间和稳定业务操作号分别承担归属、隔离、期限与去重职责。检查点不得超过已可靠保存的逐项结果；有并行执行时，最高完成序号不等于连续完成前沿。任务案例会用两名执行者和一个缺口说明接管与恢复。

除这些核心类型，还会出现外部身份映射、查询投影、汇总、差异修复与归档索引。映射解决命名空间和历史定位，投影服务查询，差异台账保存待核查问题，修复单记录被授权的纠正动作，归档索引保留数据去向。它们可以成为任务的输入或结果，但不得反过来冒充权威业务事实。本章在查询和迁移案例中说明这些补充角色。

## 4.2 存储结构、约束与访问路径

### 4.2.1 主键、业务唯一键与关联约束

主键是记录身份，业务唯一键是“不允许再发生一次”的业务约束，二者未必相同。自增流水号只能区分两行，不能阻止同一操作插入两次；唯一请求号只有在命名空间明确时才足够。供应商商品编号常常只在供应商或租户内部唯一，关联必须保存完整作用域，不能把同名编号误认成同一对象。

建模时先写最短反例，再决定由哪一层阻止。例如两个并发请求都为同一订单创建支付单，唯一业务键保护受控支付意图；两条支付流水可能来自同一次渠道收款，渠道、商户与渠道交易身份构成另一组约束。重复键冲突只证明某个约束命中，不自动证明本次请求已成功；还要核对原业务身份、金额、币种和参数。

| 不变量 | 数据库结构可以保护的部分 | 仍需事务或业务验证的部分 |
| --- | --- | --- |
| 一次请求只有一个登记 | 非空、完整作用域唯一键 | 输入一致、认证归属和结果语义 |
| 明细属于订单 | 同库外键或受控逻辑引用 | 所属租户、商品快照和金额约束 |
| 库存数量非负 | 行级 CHECK 与条件更新 | 预占归属、跨行流水与可信终结依据 |
| 审核覆盖候选 | 候选身份与轮次引用 | 审核权限、内容绑定与发布基线 |
| 旧工作者不能推进 | 当前执行代次和条件更新 | 外部目标是否也执行去重或隔离 |

SQL 的 CHECK 适合单行表达式约束，不可把跨表求和、远端审核和外部支付证据都写进一个检查表达式；MySQL 官方文档列出了 CHECK 的表达式限制。[[3]](#ref-3) 跨表不变量要在本地事务中保护，并用同截点对账复核。外键保护引用存在，不证明业务允许当前状态迁移；应用逻辑引用则还需完整性检查和删除规则。

本章关系图统一表达业务引用和基数。实线表示归属或紧密关联，虚线表示引用、派生或异步关系；是否使用物理外键以 SQL 为准。示例在同库可使用外键，在跨服务、分片和归档边界通常保留稳定身份，由协议与校验保证引用完整。不能在图中画一根线，就宣称数据库已经提供跨库原子性。

### 4.2.2 宽表、子表与明细拆分

宽表适合一组稳定、共同变化且参与查询的字段。把商品类型的所有字段都放进去，初期读取直接，但酒店、课程、数字权益增长后会出现稀疏列、字段解释冲突和发布协调。拆成子表的依据应是独立约束、更新者、权限和生命周期；仅以“超过多少列”作为拆分阈值，没有说明业务成本。

```mermaid
flowchart TD
    Q["新增字段或对象关系"] --> C{"需要独立约束或生命周期？"}
    C -->|需要| S["领域子表或独立对象"]
    C -->|不需要| F{"稳定且参与核心查询？"}
    F -->|是| M["主表显式列"]
    F -->|否| J["受约束的 JSON 或属性模型"]
    S --> R["评估事务、关联与查询成本"]
    M --> R
    J --> R
```

图 4-3：先判断约束和共同变化，再选择字段的存储形态。

| 方式 | 得到什么 | 付出什么 | 适用边界 |
| --- | --- | --- | --- |
| 同一宽表 | 直接读取、显式类型与约束 | 稀疏列、不同领域发布耦合 | 共性稳定且共享生命周期 |
| 一对一子表 | 类型清晰、领域字段独立 | 额外连接与引用维护 | 专属字段有独立治理需求 |
| 一对多明细 | 每项有稳定身份，可独立操作 | 明细顺序、聚合与完整性成本 | 图片、商品行、规格选项 |
| 独立服务对象 | 权限与生命周期真正自治 | 远程查询、协作与恢复成本 | 独立领域事实，而非为了拆表 |

例如标题、品牌、类目可进入商品主表；酒店入住规则进入领域子表；图片列表是有排序和独立身份的明细；库存是独立权威资源，不能因为商品详情需要展示就变成商品扩展列。模型拆分与服务拆分也不是同一动作：同一服务内多表仍可共享事务，跨服务拆分后必须重新设计读取和提交契约。

字段所有权还应进入更新接口。供应商拥有面积，运营拥有标题时，整行覆盖容易让迟到同步擦掉人工编辑。服务端按受控变更集合更新，记录来源和基线；遇到共同约束则重新校验。多个来源只因都能连接数据库而拥有同样字段权限，会使结构拆分失去意义。

### 4.2.3 JSON 扩展字段与 Schema 治理

JSON 适合稀疏、非核心、随类型变化但仍可验证的字段。合法 JSON 只说明语法成立，不说明单位、缺省、权限和业务含义正确。MySQL 的 JSON 类型会验证输入 JSON，并以其内部表示保存；JSON 属性检索需要评估提取表达式、生成列或适用索引，不能假设整个文档天然具备所有字段的索引。[[4]](#ref-4)

```sql
-- Schema 片段：每个对象一份受控扩展，不与后面的商品案例重复建表。
CREATE TABLE object_extension (
    object_id BIGINT PRIMARY KEY,
    schema_version INT NOT NULL,
    ext JSON NOT NULL,
    revision BIGINT NOT NULL,
    CHECK (schema_version > 0),
    CHECK (JSON_TYPE(ext) = 'OBJECT')
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
```

Schema 版本、原始输入与规范存储要有对应关系。JSON Schema Draft 2020-12 可描述字段类型、必填和组合约束；OpenAPI 可描述调用契约；它们都不能代替领域不变量。[[5]](#ref-5)[[6]](#ref-6) 例如面积需先统一单位，取消规则需明确时间边界，不能把无法解释的来源文本放进 JSON 后直接用于交易。

缺字段、显式 null、空数组、零值和“不适用”是不同输入。新增必填字段时，新请求必须提供，不意味着可把历史空值统一回填为零；旧记录可能应标为待补充，限制发布或某类查询。旧客户端整对象保存时，未知字段若被丢弃会清除新约束，服务端应使用字段掩码或领域命令区分未修改与明确删除。

索引与扩展字段发布需要共同设计。一个低频详情属性变成核心筛选条件，应先规范类型与单位，确认存量覆盖，再构建索引或投影并灰度查询。模板发布通过而查询仍用旧字典，两个局部测试都成功也会给出错误排序。可用固定样本从来源、存储、发布到查询回读验证；差异按输入、转换、版本还是投影分类，不能让首批用户发现字段尚未准备好。

<a id="model-compatibility"></a>
字段或 JSON 结构演进时，兼容要按读者和写者分别验证。新增字段能被旧程序解析，不代表旧程序仍能作出合法交易决定；旧管理端整对象回写，还可能清除自己不认识的新字段。接口使用字段掩码或领域命令，区分缺省、显式空值、清空数组与未修改。规则、单位和枚举的语义变化要保存结构版本，历史事实按原解释读取，新命令按当前准入规则校验。

例如单个配送说明拆成分地区规则，应先扩展新结构和兼容入口，再按确定源版本回填，灰度验证读写后切换权威，最后退出旧字段。新写者不能在兼容期偷偷产生旧模型无法表达的规则，还承诺随时无损回退。审核和成交快照绑定确定内容，不通过当前商品指针解释历史。旧枚举的未知值应保持不可裁决，不默认归为已批准或成功。

兼容验证准备旧写新读、新写旧读、新旧写者先后更新同对象的矩阵，覆盖缺省、删除、单位、未知枚举与结构拆分。无法无损转换时限制新能力、关闭风险入口或明确前向修复边界，不静默挑选第一项规则充当转换结果。回填写入校验源版本与目标修订，冲突保留差异，不覆盖人工的新修改。

退出旧结构要核实在线调用、离线任务、应急脚本、历史重放和归档解析能力；仅按计划下线日期或短期没有请求不足以证明退出。物理扩容另见 4.7 节，那里先保持业务 Schema 语义不变，再迁移位置与写入权，降低同时改变多类变量的风险。

### 4.2.4 EAV 属性模型与混合建模

EAV 是 Entity–Attribute–Value，即实体、属性、值。它把可变属性定义成数据，例如一行定义“面积”的类型、单位和类目适用范围，另一行保存某商品的面积值。它不是把字段名和值全部变成字符串就完成建模，属性身份、类型、基数、枚举和解释版本仍然需要明确。

```mermaid
erDiagram
    ATTRIBUTE_DEF ||--o{ ATTRIBUTE_VALUE : "规定含义与类型"
    PRODUCT ||--o{ ATTRIBUTE_VALUE : "保存属性值"
    PRODUCT ||--o| PRODUCT_HOTEL : "专属领域约束"
```

图 4-4：动态属性由定义约束，领域专属事实仍可保留类型化子表。

```sql
-- 单值数值属性的最小 EAV 片段；文本、枚举、多值需明确扩展模型。
CREATE TABLE attribute_def (
    attribute_id BIGINT PRIMARY KEY,
    attribute_code VARCHAR(64) NOT NULL UNIQUE,
    value_type VARCHAR(16) NOT NULL,
    unit_code VARCHAR(16) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE attribute_value (
    product_id BIGINT NOT NULL,
    attribute_id BIGINT NOT NULL,
    numeric_value DECIMAL(18,4) NOT NULL,
    PRIMARY KEY (product_id, attribute_id),
    FOREIGN KEY (attribute_id) REFERENCES attribute_def(attribute_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
```

这里一行只保存一种数值，类型与类目适用性由写入协议验证。若要同一属性保存多个值，需要引入稳定值身份或序号，不能每次更新改变序号而让历史引用失效。若使用数值、文本、枚举多列存储，还要保证只填写正确类型对应的列；属性定义改变时，不可直接把历史长度值重新解释为重量。定义可版本化，或通过新的属性身份表达语义改变。

| 查询或变更 | EAV 的影响 | 设计动作 |
| --- | --- | --- |
| 单商品详情 | 多行装配成属性集合 | 按商品批量取值，固定属性定义版本 |
| 多属性组合筛选 | 多个属性条件需连接或聚合 | 评估候选量、索引与专用查询投影 |
| 数值范围与排序 | 必须统一类型和单位 | 不按文本比较数值，不混入未知值 |
| 属性变成核心交易约束 | 动态模型可能无法直接表达全部约束 | 提升为显式列或领域对象，版本化迁移 |

本章商品案例采用混合模型：主表放身份与通用状态，酒店子表放明确领域事实，JSON 放低频受控扩展，EAV 仅用于适合配置化管理的属性。获得弹性并不免费，代价包括装配、检索、字典与规则治理；如果属性稳定且少，用显式列更容易验证。选择取决于实际变更频率与查询负载，而不是统一规定所有商品必须 EAV。

<a id="model-concurrency"></a>
### 4.2.5 事务边界与并发控制

结构之后必须给出写集合。余额、流水和请求结果同库，可以在本地事务共同提交；商品大快照在对象存储，则需先写不可变对象并验证可读，再在数据库提交引用。订单、库存、渠道支付分属不同权威系统，不能用一段 BEGIN 包装普通 RPC 来宣称原子提交。对象存储孤儿可以回收，已发布引用缺少载荷则需要恢复并阻止依赖它的新承诺。

| 机制 | 主要保护什么 | 不能独立保证什么 |
| --- | --- | --- |
| 唯一约束 | 原身份只能登记一次 | 外部副作用一定只发生一次 |
| 条件更新 | 更新时仍满足数量、状态或版本条件 | 其他表已经同步更新 |
| 乐观修订号 | 基于旧内容的修改不会覆盖新修订 | 不冲突字段一定不能合并 |
| 锁定读与事务 | 一组本地读改写在受控顺序内提交 | 远端存储、消息与渠道一起回滚 |
| 租约与单调代次 | 只有当前授权者可推进受保护记录 | 旧工作者的已发网络请求被撤销 |

InnoDB 的锁定读与普通一致性读具有不同边界，不能先无保护地读取配置，再执行一次失去基线的写入。[[7]](#ref-7) 同一对象的版本条件可以表达冲突，影响行数为零后重新读取并判断，不应去掉条件重试。需要跨字段共同满足的约束，不能靠逐字段无条件补丁逐次提交。

事务统一访问顺序，减少长事务与网络等待，死锁时准备重新执行完整事务；MySQL 官方文档对短事务、一致访问顺序和死锁恢复提供了机制依据。[[8]](#ref-8) 隔离级别影响读取可见性与锁行为，同一会话旧快照查不到并发提交，不证明业务没有执行。[[9]](#ref-9) 唯一冲突、锁等待、死锁和提交未知要分类处理，具体业务结果从权威记录恢复。

### 4.2.6 查询索引、分页与专用读模型

Schema 应与访问路径一起评审。用户订单列表按用户和时间排序，客服按订单号查详情，运营跨商家筛选，三者不能用一条无界查询同时满足。先列输入条件、结果排序、范围、页大小和允许新鲜度，再选择索引、路由与投影。MySQL 多列索引的最左前缀规则解释了字段顺序的重要性，但不能单凭存在索引就保证某个 P99。[[10]](#ref-10)

主表的当前指针、订单成交快照、搜索投影和每日汇总都可能展示商品标题，但它们的权威性与恢复方式不同。专用读模型可以为查询复制字段，需保存来源身份、来源版本和处理进度；不能反向修改投影后把它当成业务纠错。投影丢失可以重建，已确认交易事实则必须有可恢复来源。

分页采用稳定排序键，例如 `(created_at, order_id)`，并限定时间窗口。游标携带查询条件与最后排序键，不绑定物理库表；跨页仍可能看到状态变化、删除与晚到记录，不能把普通游标当成固定数据库快照。严格一致导出另用冻结输入或快照任务，不能因页面多翻了几页就默认有同一历史视图。

派生索引和缓存也需保留删除语义。只重建仍存在的活跃对象，可能让已经删除的旧记录重新出现；墓碑、归档状态与访问权限都要进入刷新与恢复。查询成本要包括返回列、扫描量、排序、连接、回表以及更新时维护索引的代价。案例中的简图先帮助读者看懂关系，最终仍以真实数据分布和执行计划验证访问路径。
## 4.3 案例一：商品编辑、审核与正式发布

<a id="product-model-practice"></a>
### 4.3.1 商品主表、领域子表与扩展属性

假设平台同时销售实物商品和酒店产品，运营修改展示标题，供应商维护房型面积，交易需要确定退改规则。案例目标是保持稳定商品身份，允许不同来源编辑各自字段，审核确定内容后受控发布，并解释历史订单使用的商品版本。完整供给治理由[第 1 章](07-long-lifecycle-business-process.md#731-商品身份多源供给与字段归属)展开，本节聚焦表的组合。

```mermaid
erDiagram
    PRODUCT ||--o| PRODUCT_HOTEL : "酒店专属字段"
    PRODUCT ||--o{ PRODUCT_DRAFT : "编辑工作副本"
    PRODUCT_DRAFT ||--o{ PRODUCT_REVISION : "保存修订历史"
    PRODUCT ||--o{ PRODUCT_SNAPSHOT : "冻结候选内容"
    PRODUCT_SNAPSHOT ||--o{ PRODUCT_REVIEW : "审核确定候选"
    PRODUCT_SNAPSHOT ||--o{ PRODUCT_VERSION : "发布采用的内容"
    PRODUCT_REVIEW ||--o{ PRODUCT_VERSION : "提供批准依据"
    PRODUCT ||..o| PRODUCT_VERSION : "当前发布指针"
```

图 4-5：商品身份贯穿编辑、冻结、审核和发布，当前指针与历史记录分开。

```sql
CREATE TABLE product (
    product_id BIGINT PRIMARY KEY,
    category_code VARCHAR(32) NOT NULL,
    status VARCHAR(16) NOT NULL,
    current_version BIGINT NOT NULL DEFAULT 0
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE product_hotel (
    product_id BIGINT PRIMARY KEY,
    source_revision BIGINT NOT NULL,
    area_m2 DECIMAL(10,2) NOT NULL,
    schema_version INT NOT NULL,
    ext JSON NOT NULL,
    FOREIGN KEY (product_id) REFERENCES product(product_id),
    CHECK (area_m2 > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
```

这里 `product` 是稳定身份与发布指针，不把草稿标题误当成正式展示事实。`product_hotel` 是当前领域输入，正式版本引用下文的不可变快照；读者看到某个发布版本时，不能重新展开当前酒店子表拼成历史商品。标题、规则、图片清单和领域字段在冻结时装配成受审核的确定内容。实时库存归库存域，既不作为商品扩展的权威余额，也不冻结为永久可售承诺。

示例商品 P100 当前版本为 10，房型面积 28 平方米，运营准备改标题。供应商同步为面积 30 平方米时，来源修订先条件更新，再参与下一候选装配；运营的标题补丁不能整行覆盖供应商字段。来源外部编号以租户、供应商和命名空间识别，重新绑定来源需显式操作，不允许仅按相同名称合并身份。

| 字段 | 所有者 | 当前输入 | 发布或历史处理 |
| --- | --- | --- | --- |
| 标题与展示说明 | 运营 | 授权草稿补丁 | 发布快照固定所采用修订 |
| 面积与床型 | 供应商领域规则 | 类型化子表与来源修订 | 冻结确定值，保留规范单位 |
| 退改条件 | 规则所有者 | 规则身份与确定版本 | 快照保存合同字段或可恢复版本 |
| 实时可售数量 | 库存系统 | 独立权威查询 | 不冒充商品永久事实 |
| 当前发布版本 | 商品发布服务 | 条件推进的指针 | 指向完整可解释快照 |

这套结构获得不同事实的独立解释，代价是冻结时需要检查引用和输入版本。若酒店字段只是不可独立约束的临时展示标签，可以放受控 JSON；一旦参与交易或范围筛选，就需要稳定类型、单位与查询表示。Schema 中的 JSON 不代表可以绕过字段所有权。

### 4.3.2 草稿、编辑修订与并发保存

草稿表示正在办理的编辑，修订记录保存草稿每次明确提交的内容。允许同一商品存在多份草稿时，每份都要保存自己的基线正式版本；仅把草稿做成商品表的一个状态，容易使多个入口共享一份未定义归属的编辑内容。以下选择独立草稿和修订，以便同一商品多入口编辑、版本比较和恢复。

```sql
CREATE TABLE product_draft (
    draft_id BIGINT PRIMARY KEY,
    product_id BIGINT NOT NULL,
    base_publish_version BIGINT NOT NULL,
    edit_revision BIGINT NOT NULL,
    schema_version INT NOT NULL,
    payload JSON NOT NULL,
    status VARCHAR(16) NOT NULL,
    FOREIGN KEY (product_id) REFERENCES product(product_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE product_revision (
    draft_id BIGINT NOT NULL,
    revision_no BIGINT NOT NULL,
    schema_version INT NOT NULL,
    payload JSON NOT NULL,
    changed_by VARCHAR(64) NOT NULL,
    PRIMARY KEY (draft_id, revision_no),
    FOREIGN KEY (draft_id) REFERENCES product_draft(draft_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
```

编辑者读取 D1 的修订 3，提交时携带基线 3；服务在本地事务执行 `UPDATE product_draft SET payload=:payload, edit_revision=4 WHERE draft_id=:draft_id AND edit_revision=3 AND status='EDITING'`，要求一行，再插入修订 4 及其 Schema 版本。两人同时基于 3 保存，只有一个先推进；另一人重读差异，不得取消版本条件覆盖。旧修订不可更改，草稿当前载荷是便于继续编辑的工作副本。

若两次修改分别只影响标题和面积，可依据字段所有权及共同约束做三方合并：基线、自己的变更、最新内容共同生成新修订。涉及价格、退改和共同规则时，不因字段名不同就认定无冲突；条件间的组合也可能改变合同。自动合并后仍重新校验和送审，不沿用旧候选的审核决定。

假设 D1 基于正式 V10，保存修订 4 后，另一个草稿已经发布 V11。D1 不应直接把 `base_publish_version` 改成 11 而宣称内容兼容；先比较 V10、V11 和 D1 的差异，再创建可解释的新候选。对被替换的规则引用保留来源与旧版本，避免草稿界面显示成功，发布时却采用了从未被编辑者确认的当前规则。

草稿清理依据状态、持有期限和审核引用。被正式版本或仍有效审核引用的冻结内容不随草稿删除；编辑历史是否全部保留由恢复与审计要求决定。草稿与修订可以合并为版本表中的状态和指针，但必须能证明多份工作副本、冻结候选与历史修订仍不会互相覆盖。

### 4.3.3 冻结候选、审核决定与驳回重提

提交审核时固定草稿修订、参与装配的领域版本、规则版本和结构版本，生成不可变候选快照。审核不直接引用仍可编辑的 `product_draft.payload`。为简化展示，本例候选和正式发布复用同一不可变快照，是否正式生效由发布记录决定；快照存在不等于已经上线。

```sql
CREATE TABLE product_snapshot (
    snapshot_id BIGINT PRIMARY KEY,
    product_id BIGINT NOT NULL,
    draft_id BIGINT NOT NULL,
    revision_no BIGINT NOT NULL,
    schema_version INT NOT NULL,
    source_versions JSON NOT NULL,
    payload JSON NOT NULL,
    content_digest CHAR(64) NOT NULL,
    UNIQUE (product_id, snapshot_id),
    FOREIGN KEY (draft_id, revision_no)
        REFERENCES product_revision(draft_id, revision_no)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE product_review (
    review_id BIGINT PRIMARY KEY,
    snapshot_id BIGINT NOT NULL,
    review_round INT NOT NULL,
    decision VARCHAR(16) NOT NULL,
    policy_version VARCHAR(32) NOT NULL,
    reviewer_id VARCHAR(64) NOT NULL,
    reason VARCHAR(512) NOT NULL,
    UNIQUE (snapshot_id, review_round),
    FOREIGN KEY (snapshot_id) REFERENCES product_snapshot(snapshot_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
```

快照的一行代表一份确定解释输入，`source_versions` 固定领域、规则和字典版本。摘要前规范单位、空值、时间与编码，摘要用于核对内容一致，不证明内容已经获准。图片列表若影响审核，也要固定对象版本或内容身份；保存一个可被覆盖的图片地址，不能重现当时审核的材料。

审核决定逐轮保存，不能在一行中反复把 REJECTED 覆盖成 APPROVED 而丢失过程。重提同一未变候选可以生成新轮次；内容变化则冻结新快照。发布事务需要检查候选仍可用、审核属于该候选及有效轮次、规则与权限满足要求；晚到的旧审核回调不得替换较新轮次的拒绝或撤销决定。

| 时间 | 记录变化 | 能继续使用的依据 |
| --- | --- | --- |
| T1 | D1 修订 4 冻结为 S14 | S14 的内容与来源版本固定 |
| T2 | 审核 R21 批准 S14 | 只证明 S14 按该轮规则获准 |
| T3 | D1 修订 5 修改退改规则 | R21 不批准修订 5 |
| T4 | 修订 5 冻结为 S15 并送审 | 使用新的审核决定 |
| T5 | 另一发布推进当前正式版本 | 新发布前还须重新检查基线 |

审核记录也属于有权限的业务决定。审批角色、规则版本和操作者要可追溯，候选被撤销或合规规则改变后，不能只因历史记录里存在 APPROVED 就发布。对人工撤销、重复回调、并行审核和超时关闭，使用轮次或状态条件确保决定互斥；第 7 章继续讨论人工节点和长流程。

<a id="product-publication"></a>
### 4.3.4 版本、快照、发布记录与当前指针

正式版本记录表示平台采用了某份快照。它与内容快照可多对一：回滚到旧内容也可以形成一个新发布版本；版本号单调递增，历史内容不被覆盖。当前指针只告诉读取者现在使用哪次发布，不能承担全部历史。

```sql
CREATE TABLE product_version (
    product_id BIGINT NOT NULL,
    version_no BIGINT NOT NULL,
    snapshot_id BIGINT NOT NULL,
    review_id BIGINT NOT NULL,
    command_id VARCHAR(64) NOT NULL,
    published_at DATETIME(6) NOT NULL,
    PRIMARY KEY (product_id, version_no),
    UNIQUE (command_id),
    FOREIGN KEY (product_id, snapshot_id)
        REFERENCES product_snapshot(product_id, snapshot_id),
    FOREIGN KEY (review_id) REFERENCES product_review(review_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
```

`command_id` 在本例假定全局唯一；若只在调用方内部唯一，需要把作用域纳入唯一键。外键能保证审核行存在，但不能证明它审批的就是该快照，发布逻辑仍要核对 `review.snapshot_id`、决定与轮次。相同命令号必须绑定相同输入，事件和命令结果也要保留同参校验，不能只靠唯一键冲突返回任意旧版本。

发布可以在一个短事务中锁定当前商品、检查基线与审核，写入新版本、推进指针、保存命令结果和 Outbox。若当前版本不是请求声明的基线，整体回滚并返回冲突。事务提交后响应丢失，沿原命令查询已有发布结果，不生成新命令再创建另一版本。正式读取按 `(product_id,current_version)` 找发布记录，再取其快照，不拼接草稿或最新来源字段。

```text
BEGIN 商品库事务
  按原 command_id 查已提交结果，并核对参数
  锁定商品；要求 current_version = base_publish_version
  校验候选来源、审核轮次、权限与载荷保留状态
  插入 product_version(product_id, base+1, snapshot_id, review_id, command_id)
  条件推进 product.current_version，要求命中 1 行
  保存命令结果、必要审计与原事件号 Outbox
COMMIT
响应未知：按原命令号查询权威结果
```

快照包含对象存储载荷时，先上传不可变对象并核验，然后事务保存引用。清理者与发布者需要在权威登记中竞争引用资格：清理先将无引用、已过期候选变为不可引用，再事务外删除确定对象版本；发布先获得有效引用，则后续清理不得删除。单纯“查到当前没引用就异步删除”存在检查与删除间的竞争，可能删掉刚发布的正式材料。

归档也要保留解释依赖。快照字节仍在，但规则字典、单位解释或解析器已删除，历史仍可能无法还原。需要列出引用闭包并做恢复样本验证；业务删除与个人信息清理按保留规则执行，不以“可以重放”为由无限保存原始输入。

<a id="product-event-contract"></a>
### 4.3.5 发布事务、事件交接与失败恢复

商品发布成功证明正式事实和待发事件已经提交，不证明搜索、缓存、库存配置和销售资格都完成。事件需要聚合身份、正式版本、事件号和可恢复快照引用，消费者按自身合同维护进度。刷新命令要求做一件事，发布事件说明已经发生一件事；重放发布历史不能被当作再次创建商品或发放权益。

```mermaid
sequenceDiagram
    participant E as 编辑者
    participant P as 商品库
    participant Q as 发布器
    participant S as 查询投影
    E->>P: 原命令 K 发布 S15，基线 V10
    P->>P: 校验审核与基线，提交 V11、指针、Outbox
    P--xE: 提交响应丢失
    E->>P: 按 K 查询
    P-->>E: 原 V11 与快照 S15
    Q->>P: 领取原事件
    Q->>S: 发布 V11 的固定事件
    S->>S: 按事件身份和版本幂等投影
```

图 4-6：丢失响应通过原命令恢复，事件交接不改变已提交发布事实。

如果 V11 的规则有误，恢复者读取当前 V12，比较需要恢复的旧内容与 V12 已合法新增的修改，再形成纠正版本 V13。直接把当前指针倒拨到 V10，会丢失中间修改和单调历史。紧急读入口临时指向历史快照也应记录应急决定，并说明正式序列如何恢复，不与正式内容修订共用含糊的“回滚成功”。

| 故障或竞争 | 保护证据 | 恢复与停止条件 |
| --- | --- | --- |
| 两人同时保存草稿 | edit_revision 与字段所有权 | 冲突者重读、合并并重新验证 |
| 审核通过后内容变化 | 不可变 snapshot_id 与审核轮次 | 新内容重新冻结，旧批准不沿用 |
| 另一发布抢先提交 | 正式基线与条件推进 | 当前事务回滚，重建候选或人工选择 |
| 数据库提交后响应丢失 | 原命令及结果、版本记录 | 原号查询，不重复发布 |
| 发布成功但搜索落后 | 事件号、来源版本与投影水位 | 重放投影，不重做业务发布 |
| 清理与发布争用载荷 | 同一权威登记与引用资格 | 只允许一方获胜，已发布载荷不可消失 |

可售承诺若要求多个领域就绪，需另有明确就绪条件。不能把发布请求多等待几秒当成跨域一致性设计，也不能用搜索已经更新证明库存资源配置完成。每个消费者明确输入、完成证据和失败恢复，才能向用户区分已发布、传播中与已具备交易条件。

<a id="product-model-decisions"></a>
### 4.3.6 ADR、样例数据与验证

**ADR-1：草稿放在哪里。** 背景是供给任务与人工编辑共享正式商品约束，驱动因素是比较基线、冻结审核和保护在线查询。候选包括供给平台独立保存、商品写侧保存、各入口各自保存。本例选择商品写侧保存草稿和确定修订，供给平台保存来源、任务及审核执行。获得一致比较与历史恢复能力，牺牲商品写侧的存储与吞吐，接受批量写影响正式服务的风险，采用分批、配额和独立资源预算。观察冲突率、草稿写 P99、锁等待与正式查询影响；若生命周期确实自治且跨域约束减少，再评估独立写侧服务。

**ADR-2：冻结候选是否独立。** 只有可变草稿简单，但审核对象会漂移；草稿加操作日志可重建部分历史，但依赖完整重放；草稿加不可变候选与发布记录增加存储，却直接固定审核和发布内容。本例选择后者，以明确完整性和恢复换取额外空间与清理成本，接受孤儿候选积累风险。验证审核后修改不会改变旧候选、未引用候选可回收、正式引用始终可读；当所有入口变成无需人工审批的自动发布，仍保留确定版本，可重新评估中间对象数量。

| 样例 | 预期记录 | 需要验证的失败分支 |
| --- | --- | --- |
| D1 修订 4 → S14 → R21 → V11 | 草稿仍可编辑，S14 不变，V11 引用对应决定 | 回写修订 3 被拒绝 |
| 修订 5 改退改 → S15 | 新候选具有新的内容与来源证据 | R21 不能批准 S15 |
| 两命令都基于 V11 | 只有一条推进为 V12 | 失败命令无半条发布记录 |
| V12 出错恢复旧内容 | 新发布 V13 引用可解释内容 | 不删除 V12，不覆盖已成立订单 |

验证直接从本章 SQL 和样例构造，区分关系存在、业务条件和恢复证据。检查清单包括候选来源完整、审核权限有效、命令参数一致、指针指向完整版本、载荷引用安全及下游各自的生效进度。反模式是把审核通过写在可变商品行上、让旧管理端整对象覆盖未知字段，或只保存版本计数却无法恢复内容。
## 4.4 案例二：订单、支付与退款

<a id="order-model-practice"></a>
### 4.4.1 订单主表、商品明细与成交快照

假设用户一次购买两个商品行，允许合并支付、部分退款和分批履约。订单主表保存交易身份与整体状态，明细保存可独立退款和履约的组成项，成交快照解释用户实际确认的合同。库存数量由下一案例负责，本节只引用稳定的预占操作身份；跨服务创单和支付编排由[第 6 章](06-order-system-cross-domain-transaction-orchestration.md)深入展开。

```mermaid
erDiagram
    IDEMPOTENCY_REQUEST ||--o| ORDERS : "固定一次创单结果"
    ORDERS ||--|{ ORDER_LINE : "至少一个成交行"
    ORDER_LINE ||--|| ORDER_SNAPSHOT : "成交时合同"
    ORDERS ||--o{ PAYMENT_ALLOCATION : "支付分摊"
    PAYMENT ||--o{ PAYMENT_ALLOCATION : "可覆盖多订单"
    PAYMENT ||--o{ PAYMENT_ATTEMPT : "渠道执行尝试"
    ORDER_LINE ||--o{ REFUND_REQUEST : "退款申请"
```

图 4-7：订单合同、支付意图、渠道尝试与退款分别拥有身份和生命周期。

```sql
CREATE TABLE orders (
    order_id VARCHAR(128) PRIMARY KEY,
    idempotency_request_id CHAR(36) NOT NULL UNIQUE,
    bucket_id INT NOT NULL,
    user_id BIGINT NOT NULL,
    currency CHAR(3) NOT NULL,
    amount_cents BIGINT NOT NULL,
    status VARCHAR(16) NOT NULL,
    version BIGINT NOT NULL,
    created_at DATETIME(6) NOT NULL,
    CHECK (amount_cents >= 0),
    KEY ix_user_time (user_id, created_at, order_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE order_line (
    order_id VARCHAR(128) NOT NULL,
    line_no INT NOT NULL,
    product_id BIGINT NOT NULL,
    quantity BIGINT NOT NULL,
    payable_cents BIGINT NOT NULL,
    PRIMARY KEY (order_id, line_no),
    CHECK (quantity > 0 AND payable_cents >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE order_snapshot (
    order_id VARCHAR(128) NOT NULL,
    line_no INT NOT NULL,
    schema_version INT NOT NULL,
    product_version BIGINT NOT NULL,
    contract JSON NOT NULL,
    PRIMARY KEY (order_id, line_no)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
```

这些是同片表组中的精简 Schema，明细与快照的引用由事务校验；关系图不意味着这里声明了所有物理外键。`line_no` 创建后稳定，不因展示排序改变；`contract` 固定规格、价格组成、规则和履约依据，不能只存商品 ID 再读当前商品。若一行以后拆仓履约，另建履约关系与数量分配，不改成交时原行身份。

订单金额与行金额的相等关系不能靠一行 CHECK 验证，应在创单事务中检查币种、行数量、优惠分摊与总额。含运费、税费或订单级调整时，单独定义其分摊或收费项，不强行把所有差异归入商品单价。金额使用明确最小单位和币种，乘法、累计、舍入和零价商品按契约校验；精简 DDL 中的非负不代表金额语义已经完整。

| 样例记录 | 核心内容 | 后续修改边界 |
| --- | --- | --- |
| 订单 O9001 | 买家 U1，CNY，应付 30000 | 状态可推进，原成交合同不可随意覆盖 |
| 明细 1 | 商品 P100，数量 2，应付 20000 | 退款与履约按原行关联 |
| 明细 2 | 商品 P200，数量 1，应付 10000 | 同一商品也可因合同不同另占行号 |
| 两份快照 | 各自商品版本、规格、价格与规则 | 历史解释不读取当前商品替代 |

**ADR-6：订单快照何时固化。** 订单需要解释的是用户确认的实际合同，而非商品中心某次发布的全部内容。候选是仅保留商品引用、复制发布内容、在交易确认时保存本地合同快照。本例选择第三种，确认商品、报价、优惠和履约依据后，同订单事务固定必要字段。获得历史解释与恢复独立性，牺牲存储、兼容治理和写成本，接受快照字段遗漏风险；验证退款和客服能仅依赖订单事实复原合同，按缺失率和解释失败重新评估字段集。当前发布引用仅作来源证据，不能代替成交事实。

### 4.4.2 支付单、支付尝试与订单关联

支付单代表稳定的收款意图，渠道尝试代表执行过程，分摊表代表这笔款对应哪些订单以及各自金额。一个支付可以覆盖多个订单，一个订单也可能合法关联多笔款；只有业务明确禁止拆付与合并支付时才可以简化关系。不能给订单加一列 `payment_id` 就认为已覆盖所有支付模型。

```sql
CREATE TABLE payment (
    payment_id VARCHAR(64) PRIMARY KEY,
    merchant_id VARCHAR(64) NOT NULL,
    merchant_order_no VARCHAR(64) NOT NULL,
    amount_cents BIGINT NOT NULL,
    currency CHAR(3) NOT NULL,
    status VARCHAR(16) NOT NULL,
    version BIGINT NOT NULL,
    UNIQUE (merchant_id, merchant_order_no)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE payment_attempt (
    attempt_id VARCHAR(64) PRIMARY KEY,
    payment_id VARCHAR(64) NOT NULL,
    attempt_no INT NOT NULL,
    channel_code VARCHAR(32) NOT NULL,
    channel_request_id VARCHAR(64) NOT NULL,
    status VARCHAR(16) NOT NULL,
    UNIQUE (payment_id, attempt_no)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE payment_allocation (
    payment_id VARCHAR(64) NOT NULL,
    order_id VARCHAR(128) NOT NULL,
    allocated_cents BIGINT NOT NULL,
    PRIMARY KEY (payment_id, order_id),
    CHECK (allocated_cents > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
```

一次支付尝试超时后，原商户单号和渠道请求身份仍须保留并查证，不能每次重试生成新支付意图。执行尝试号可以变化，但对同一不确定扣款的请求仍复用渠道认可的幂等身份；只有渠道已确定关闭或业务允许另开意图时，才选择新身份。不能因为尝试表插入了新行，就证明重新扣款合法。

支付成功依据渠道可靠结果及资金事实推进，而非前端跳转或 HTTP 状态。回调、主动查单与同步响应可能同时到达，它们都映射到原支付单，并按当前状态、版本与资金事件唯一键处理。若渠道报告的金额、币种、商户或归属不同，先隔离核查，不更新为成功。渠道不提供可靠幂等与查证能力时，本地表不能独立保证外部不会重复扣款。

分摊金额总和与支付金额需要同一决定边界校验；支付与订单不在同库时，先明确哪个域拥有分摊事实，再用版本化确认同步订单。不能在两边各自更新一个已支付金额、忽略其中一边超时。关系行的存在只证明关联已登记，尚不能证明款项到账或订单已具备履约资格。

### 4.4.3 退款申请、审核决定与资金流水

退款申请是一项可被批准、拒绝、取消或执行的业务意图，不等于资金已经返还。审批决定绑定金额、币种、订单行及退款原因的确定修订；修改金额后重新审批。实际渠道退款有稳定商户退款号，确认发生后保存资金事实，订单当前状态和聚合已退金额由这些证据受控更新。

```sql
CREATE TABLE refund_request (
    refund_id VARCHAR(64) PRIMARY KEY,
    payment_id VARCHAR(64) NOT NULL,
    order_id VARCHAR(128) NOT NULL,
    line_no INT NOT NULL,
    amount_cents BIGINT NOT NULL,
    currency CHAR(3) NOT NULL,
    revision BIGINT NOT NULL,
    status VARCHAR(16) NOT NULL,
    CHECK (amount_cents > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE refund_review (
    review_id BIGINT PRIMARY KEY,
    refund_id VARCHAR(64) NOT NULL,
    request_revision BIGINT NOT NULL,
    review_round INT NOT NULL,
    decision VARCHAR(16) NOT NULL,
    reason VARCHAR(512) NOT NULL,
    UNIQUE (refund_id, request_revision, review_round)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE fund_entry (
    entry_id VARCHAR(64) PRIMARY KEY,
    payment_id VARCHAR(64) NOT NULL,
    refund_id VARCHAR(64) NULL,
    channel_code VARCHAR(32) NOT NULL,
    merchant_id VARCHAR(64) NOT NULL,
    channel_transaction_id VARCHAR(128) NOT NULL,
    entry_type VARCHAR(16) NOT NULL,
    amount_cents BIGINT NOT NULL,
    currency CHAR(3) NOT NULL,
    UNIQUE (channel_code, merchant_id, channel_transaction_id, entry_type),
    CHECK (amount_cents > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
```

本例资金流水仅说明已确认的收款或退款事实与去重，不是完整会计总账。渠道交易身份必须按渠道合同确认，若渠道一个交易号下有多条合法资金明细，就将稳定明细身份纳入唯一键，不能照搬示例导致合法记录相互冲突。退款币种与原支付一致性、累计退款上限和费用规则由权威支付域裁决。

```mermaid
flowchart TD
    R["退款申请与确定修订"] --> A["批准该修订"]
    A --> X["以原商户退款号执行"]
    X -->|明确成功| F["资金事实与退款结果"]
    X -->|结果未知| Q["原号查证"]
    Q -->|取得可信结果| F
    Q -->|仍未知| W["保留待确认并对账"]
    F --> E["可靠事件通知订单"]
```

图 4-8：审批授予执行资格，资金事实证明退款发生，未知不能换号重做。

同一订单行可能有多个合法部分退款申请，每个申请都应有自己的身份；同一申请的重复提交则复用原身份。累计额度可通过锁定权威退款额度或条件预留表达，不能先分别查询可退余额再各自执行。渠道调用在短事务之外，先持久化原操作，再查证和收敛；补偿不是把不确定扣款或退款直接反向操作一次。

订单已关闭但晚到支付成功，需要保存渠道成功证据，再按业务规则选择继续履约、退款或人工处置。删除支付流水让金额“看起来一致”会破坏事实；对账修正也使用独立修正号与资金唯一约束，与回调共用同一裁决规则。客服审计记录提供操作过程，资金流水提供发生凭证，二者都不替代原支付和退款操作单。

<a id="idempotency-table-practice"></a>
### 4.4.4 幂等创单、业务约束与事务提交

沿用每秒 2 万次调用的假设，同一创单意图可能在多个实例并发出现。目标是同一业务意图最多生效一次，同键同参返回原业务结果，同键异参拒绝；峰值为场景假设，不是已完成的压测结论。连接超时只说明没有取得响应，不能作为业务失败的证据。

AWS Builders’ Library 讨论了用调用方请求标识表达意图、原子保存标识与业务变更，以及同键异参校验；它也说明相同参数未必代表同一次操作。[[11]](#ref-11) 本例据此区分“我再查一次同一笔购买”和“我确实要再买一份”，表结构与确定拒绝的保存方式属于本书的场景设计。

客户端在一次提交意图开始时生成并保存请求号，重复点击和所有重试复用原号；也可以由上游已固化的业务单号或独立发号接口提供。业务请求到达服务端后才每次生成新号，无法识别重试。幂等范围使用 `tenant_id、caller_id、operation、request_id`，其中调用方必须来自认证上下文。知道请求号不代表有权查询结果。

本例约定：身份与基础参数校验通过、开始业务执行后，“库存不足”等确定业务拒绝也保存为终态；以后补货，原请求仍返回原拒绝，新尝试使用新意图。签名错误和格式非法发生在受理之前；死锁、连接中断属于技术错误，不能固化为库存不足。不同接口可以采用不同拒绝契约，但必须说明受理边界，不能把本例的约定当成所有库存实现的默认行为。

| 候选 | 请求事实与拒绝结果 | 原子性与恢复 | 成本与边界 |
| --- | --- | --- | --- |
| 独立幂等请求表 | 独立保存身份、输入与成功或拒绝结果 | 同库时与业务修改一起提交 | 多一次表写与结果保留，适合多类接口统一处理 |
| 订单或预占单兼任幂等记录 | 业务表须容纳请求生命周期及确定拒绝 | 同样需要唯一约束与执行事实关联 | 少一张表，但只保存成功业务单时不满足本例契约 |
| Redis 前置去重与结果缓存 | 可缓存终态、合并并发请求 | 不能与 MySQL 业务修改构成本地原子提交 | 降低重复流量，数据库约束仍需兜底 |

**决策。** 选择独立请求表，先以唯一键竞争登记，再将业务修改、业务流水、固定结果及必要 Outbox 放在同一事务提交。获得统一结果查询、确定拒绝留痕和同库恢复能力，牺牲事务吞吐、存储和清理简洁性；不保证任意外部副作用也随事务回滚。接受热点请求争用与结果保留成本，验证锁等待、重复流量下 P99、未知提交年龄与业务重复生效数。如果一次请求与业务单严格一一对应、业务表也能保存拒绝与恢复证据，再评估复用。

下面是 MySQL 8.4 的教学 DDL，尚未在数据库实例执行验证。标识使用区分大小写的 ASCII 编码，由入口校验字符集、长度及命名空间；时间按 UTC 写入。请求表与本例的业务表位于同一个支持事务的分片，不能把一张中心请求表与远端业务表称为本地事务。

```sql
CREATE TABLE idempotency_request (
    id                CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    tenant_id         VARCHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    caller_id         VARCHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    operation         VARCHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    request_id        VARCHAR(128) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    request_digest    CHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    digest_version    INT UNSIGNED NOT NULL,
    execution_snapshot JSON NULL,
    status            ENUM('PROCESSING', 'SUCCEEDED', 'REJECTED')
                      NOT NULL DEFAULT 'PROCESSING',
    business_id       VARCHAR(128) CHARACTER SET ascii COLLATE ascii_bin NULL,
    result_code       VARCHAR(64) CHARACTER SET ascii COLLATE ascii_bin NULL,
    result_schema_version INT UNSIGNED NOT NULL,
    result_payload    JSON NULL,
    created_at        DATETIME(6) NOT NULL,
    completed_at      DATETIME(6) NULL,
    retain_until      DATETIME(6) NOT NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uk_request_scope (tenant_id, caller_id, operation, request_id),
    KEY ix_retention (status, retain_until, id),
    CONSTRAINT ck_request_result CHECK (
        (status = 'PROCESSING' AND completed_at IS NULL
         AND result_code IS NULL AND result_payload IS NULL)
        OR
        (status IN ('SUCCEEDED', 'REJECTED') AND completed_at IS NOT NULL
         AND result_code IS NOT NULL AND result_payload IS NOT NULL)
    )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
```

`id` 是内部请求身份，`request_id` 是调用方复用的提交号，`business_id` 是首次执行后关联的订单或流水身份，三者不必相同。`request_digest` 比较规范化原始业务输入，例如商品、数量、报价身份和规则版本；排除 Trace ID、网络接收时间等重试会变化的字段。保存 `digest_version`，升级规则后仍用原版本比较旧请求，不能拿新算法生成的不同表示直接判为异参。

首次执行时固定的价格、规则及履约依据放入 `execution_snapshot` 或长期可恢复引用。重试比较原请求，不查询最新价格重新计算摘要；否则同一意图会被环境变化误判为不同输入。摘要用于差异检测，保留必要输入证据供核查，不能作为业务授权或请求身份的替代物。结果保存业务含义和 Schema 版本，例如订单号、扣减流水或 STOCK_INSUFFICIENT，而不是把某次连接超时缓存为终态。

| 请求记录示意 | 输入 | 状态与固定结果 | 再次请求 |
| --- | --- | --- | --- |
| T1 / AppA / CREATE_ORDER / R001 | 商品 S1、数量 2、报价 Q7 | SUCCEEDED，订单 O9001 | 同参返回 O9001，数量改为 3 则拒绝 |
| T1 / AppA / DEDUCT_STOCK / R002 | 库存 K1、数量 5 | REJECTED，库存不足 | 补货后原键仍拒绝，新尝试换新意图 |
| T1 / AppA / CREATE_ORDER / R003 | 商品 S1、数量 2、报价 Q7 | SUCCEEDED，订单 O9002 | 与 R001 参数相同，但属于另一笔合法购买 |

分库后，同一请求作用域必须始终到达同一权威分片。不能根据请求里可变化的商品或库存字段直接路由，否则同键异参可能落到另一库、绕过原唯一键。需使用稳定归属或预先登记并绑定目标的操作身份，入口先校验再执行。此处请求与订单事实同片；库存本地扣减另见 4.5 节。跨分片操作分别建立执行身份与恢复协议，不能依赖各库独立的请求唯一键拼出全局原子性。

创单的最小写集合是请求记录、订单、必要明细、固定结果，以及需要发出的业务事件。相关业务表另设约束，例如 `orders.idempotency_request_id` 唯一，防止同一已登记请求关联两张订单。下例为应用控制的事务模板，假定订单字段及约束已经建立，所有命名参数都由应用绑定。

```sql
START TRANSACTION;
INSERT INTO idempotency_request (
    id, tenant_id, caller_id, operation, request_id,
    request_digest, digest_version, status, result_schema_version,
    created_at, retain_until
) VALUES (
    :id, :tenant_id, :caller_id, 'CREATE_ORDER', :request_id,
    :request_digest, :digest_version, 'PROCESSING', 1,
    CURRENT_TIMESTAMP(6), :retain_until
);
-- 请求作用域唯一键冲突：显式 ROLLBACK，在新事务读取原记录并校验输入。
-- 以下仅为业务校验通过的成功分支。
INSERT INTO orders (order_id, idempotency_request_id, bucket_id, user_id, currency,
                    amount_cents, status, version, created_at)
VALUES (:order_id, :id, :bucket_id, :user_id, :currency, :amount_cents,
        'CREATED', 1, CURRENT_TIMESTAMP(6));
-- 同事务写明细、执行快照，以及 4.4.5 节定义的必要 Outbox 事件。
UPDATE idempotency_request
SET status = 'SUCCEEDED', business_id = :order_id,
    result_code = 'ORDER_CREATED', result_payload = :result_json,
    execution_snapshot = :snapshot_json,
    completed_at = CURRENT_TIMESTAMP(6)
WHERE id = :id AND status = 'PROCESSING';
-- 必须命中 1 行，且所有必要业务写均成功。
COMMIT;
```

本地短事务中，PROCESSING 占位尚未独立提交，其他实例不会先读到一个已提交的半成品。最终只有 SUCCEEDED 或 REJECTED 随业务事实一起可见；失败则整笔回滚，不能把 PROCESSING 先提交、再把同步逻辑当成无需恢复的普通函数调用。若要采用先提交受理记录的长流程，必须另外保存原执行身份与恢复证据，不能由普通请求表自动获得跨存储原子性。

请求表只固定一次请求的结果，不自动保证外部库存或支付已完成。订单主表、明细、快照、请求结果与创单事件在本地事务共同保存；远端参与方各自维护原操作身份和恢复证据。查询已有结果时仍核对当前权限，不能把幂等键当作取回他人订单的凭证。

同键异参必须先到达同一请求裁决位置，不能根据已被修改的商品字段把请求导向另一库。提交未知后沿原号查权威记录；唯一冲突先显式回滚，建立新读取上下文再判断。MySQL 文档说明重复键错误通常仅回滚当前语句，应用不能据此假定全部业务写都已撤销。[[12]](#ref-12)

<a id="outbox-event-table-practice"></a>
### 4.4.5 事件交接、回调并发与未知结果

数据库与 MQ 的双写窗口需要持久交接记录。AWS Transactional outbox 模式将业务修改与事件记录同事务保存，再独立发布；该模式支持交接恢复，重复投递仍由消费幂等吸收。[[13]](#ref-13) 以下状态机与完成回执是本案例的设计。

以下沿用同片事件表，采用 MySQL 8.4 的教学建表示例，使用单租户且生产者内操作号唯一的假设，尚未在数据库实例执行验证。标识字段采用 ASCII、区分大小写，并由入口校验长度与编码；多租户若只保证租户内唯一，所有身份、唯一键和查询都须补入租户维度。表与订单同分片部署，表名示意为 `outbox`。

```sql
CREATE TABLE outbox (
    event_id          VARCHAR(128) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    producer          VARCHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    operation_id      VARCHAR(128) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    event_type        VARCHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    event_ordinal     INT UNSIGNED NOT NULL DEFAULT 0,
    aggregate_id      VARCHAR(128) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    aggregate_version BIGINT UNSIGNED NULL,
    schema_version    INT UNSIGNED NOT NULL,
    payload           JSON NOT NULL,
    payload_digest    CHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    status            ENUM('PENDING', 'POSTED', 'PROCESSED', 'DEAD')
                      NOT NULL DEFAULT 'PENDING',
    next_attempt_at   DATETIME(6) NOT NULL,
    lease_token       BIGINT UNSIGNED NOT NULL DEFAULT 0,
    lease_until       DATETIME(6) NULL,
    attempts          INT UNSIGNED NOT NULL DEFAULT 0,
    last_error        TEXT NULL,
    created_at        DATETIME(6) NOT NULL,
    posted_at         DATETIME(6) NULL,
    last_publish_at   DATETIME(6) NULL,
    processed_at      DATETIME(6) NULL,
    PRIMARY KEY (event_id),
    UNIQUE KEY uk_business_event
        (producer, operation_id, event_type, event_ordinal),
    KEY ix_due (status, next_attempt_at, event_id),
    KEY ix_aggregate (producer, aggregate_id, created_at, event_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
```

首次插入显式填写 `created_at`、`next_attempt_at`、Schema 版本和固定载荷，时间按统一 UTC 约定写入。事件身份、类型、发生时事实、Schema 版本和载荷在提交后不可修改；`status`、租约、错误及投递时间属于可变进度。修正业务事实应生成关联原事件的新事件，不能在重投时修改原载荷。`payload_digest` 用于发现同身份异内容，输入规范需固定字段、单位、空值和序列化规则；它不替代业务唯一键或授权检查。`aggregate_version` 只有领域确有版本语义时才填写，不能用创建时间冒充连续业务版本。

| 约束或身份 | 本例取值 | 保护范围 |
| --- | --- | --- |
| `event_id` 主键 | 首次生成后持久保存的事件号 | 同一事件的发送、消费与人工重投保持一致 |
| 源端业务唯一键 | `order-service、创单操作号、OrderCreated、0` | 不同事件号不能重复描述同一项业务事实 |
| 库存事件业务唯一键 | `inventory、预占单号、RESERVE/CONFIRM/RELEASE、0` | 同一预占单的不同阶段可以各有一行 |
| 消费凭证唯一键 | `consumer_name、event_id` | 积分、优惠券各自去重，不互相挡住处理 |
| 权益或账本业务唯一键 | 活动、订单、权益类型；必要时补明细身份 | 不同事件号也不能导致同一业务效果重复提交 |

`event_ordinal` 仅在同一操作同一类型确实产生多条合法明细时使用确定序号，不能重试时递增以绕过唯一约束。唯一冲突先核对原身份与规范化内容，相同则复用原结果，不同则回滚并告警。只对 `aggregate_id` 唯一会错误阻止同一订单的后续事件。

下表是一个库存预占单 D123 的独立事件记录示意。业务对象已经 CONFIRMED，不代表它的 RESERVE 已经入账；账本仍需逐事件核对前置操作。

| event_id | operation_id | event_type | aggregate_version | status | 解释 |
| --- | --- | --- | --- | --- | --- |
| INV:D123:RESERVE | D123 | RESERVE | 1 | POSTED | MQ 已确认，数量账尚未确认完成 |
| INV:D123:CONFIRM | D123 | CONFIRM | 2 | PENDING | 后续事实已保存，不能覆盖上一行 |

业务事务先校验原请求幂等身份，再同时写订单、订单明细、业务结果与 Outbox，全部提交后返回。任一写入失败都回滚；提交响应丢失时用原操作号查询，不重建新的订单号或事件号。MQ RPC 放在事务外，避免网络等待占用订单锁。

| 状态 | 能确认的事实 | 不能确认的事实 |
| --- | --- | --- |
| PENDING | 事件已持久化，尚未记录 MQ 接收确认 | 不能断言从未发送，可能只是确认或回写丢失 |
| POSTED | 已收到约定的 MQ 持久接收确认 | 不表示积分、优惠券或账本已处理 |
| PROCESSED | 固定的必需下游集合均有一致业务完成证据 | 不代表外部短信已经送达，除非契约明确定义并核验 |
| DEAD | 自动发布暂停，等待核查和处置 | 不表示业务回滚，也不能证明消息从未送达 |

正常推进为 PENDING → POSTED → PROCESSED；消费者可能比发布回写更快，因此允许 PENDING 直接完成。DEAD 之后仍可能有在途消息合法完成，也允许核验后转为 PROCESSED。PROCESSED 不回退。发送中的执行权用租约表达，不另设可能与业务完成竞争的 SENDING 状态。

发布器先短事务领取，提交确认后才发送。以下 SQL 是单行领取及成功回写的应用模板，命名参数由应用绑定，状态检查、影响行数和互斥失败分支由程序控制，并非可直接整段执行的脚本。`SKIP LOCKED` 用于队列竞争，会跳过锁定行，不适合作为一般一致性读取。[[7]](#ref-7)

```sql
START TRANSACTION;
SELECT event_id, status, lease_token
FROM outbox
WHERE status IN ('PENDING', 'POSTED')
  AND next_attempt_at <= CURRENT_TIMESTAMP(6)
  AND (lease_until IS NULL OR lease_until <= CURRENT_TIMESTAMP(6))
ORDER BY next_attempt_at, event_id
LIMIT 1 FOR UPDATE SKIP LOCKED;

-- 无结果则结束；有结果时保存 old_token。
UPDATE outbox
SET lease_token = lease_token + 1,
    lease_until = DATE_ADD(CURRENT_TIMESTAMP(6), INTERVAL 30 SECOND)
WHERE event_id = :event_id
  AND status IN ('PENDING', 'POSTED')
  AND lease_token = :old_token;
COMMIT;

-- 仅在领取提交已确认后，使用 claimed_token = old_token + 1。
-- 事务外查业务完成证据、核对等待门槛与重试预算，再决定是否发送。
-- 仅当实际发送且 MQ 返回约定的持久接收确认，执行成功分支：
UPDATE outbox
SET status = 'POSTED',
    posted_at = COALESCE(posted_at, CURRENT_TIMESTAMP(6)),
    last_publish_at = CURRENT_TIMESTAMP(6),
    attempts = attempts + 1,
    next_attempt_at = :next_check_at,
    lease_until = NULL, last_error = NULL
WHERE event_id = :event_id
  AND status IN ('PENDING', 'POSTED')
  AND lease_token = :claimed_token
  AND lease_until > CURRENT_TIMESTAMP(6);
```

30 秒是示意租期，要按发送尾延迟、并行度和续租能力调整。生产中可按小批量领取，但不能让队尾反复在发送前过期。MQ 明确失败或结果未知时保留原状态与已有接收时间，用同样的代次及有效租约条件回写错误、释放租约并设置退避时间；不能把 POSTED 降回 PENDING。续租也校验原代次，回写未命中则重读；租约仅隔离数据库回写，无法撤回已经发出的网络消息，重复发送仍由消费端吸收。

POSTED 再领取时，先查完成证据，并按 `last_publish_at` 判断消费等待是否超时，不能每次扫描都立即重发。`next_attempt_at` 是下一次允许核查时间，不等于必须发送时间。只有确认未完成且仍有重试预算，才重投固定事件；查证失败则退避保留状态，不把未知当成失败。预算耗尽的事件仍需领取核查：查到结果就恢复完成标记，可靠确认未完成才条件转 DEAD 并告警。`attempts` 只在实际发布后记账，崩溃和回写丢失意味着它不是精确的物理发送计数。

Inbox 是消费者自己的完成凭证，和源 Outbox 分属不同数据库，不声明跨库外键。下面只保留去重身份、内容绑定和完成时间：

```sql
CREATE TABLE inbox (
    consumer_name VARCHAR(64) NOT NULL,
    event_id VARCHAR(128) NOT NULL,
    payload_digest CHAR(64) NOT NULL,
    completed_at DATETIME(6) NOT NULL,
    PRIMARY KEY (consumer_name, event_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
```

以积分消费者为例，先验证 Schema、归属和业务参数，再在积分库的同一事务中写 Inbox、权益流水和账户余额，提交后才 ACK。Inbox 的唯一键为 `(consumer_name, event_id)`，流水另有业务唯一键；两个约束分别保护同事件重投和不同事件重复描述同一奖励。伪代码明确提交边界：

```text
BEGIN 积分库事务
  插入 Inbox(消费者名, 原 event_id, 载荷摘要, 完成时间)
  插入权益流水(活动, 订单, 权益类型, 积分数)
  校验并更新账户余额；账户不存在或条件不满足则整体回滚
  写入待发送的业务完成回执
COMMIT
提交已确认后 ACK；提交未知则重查原事件与业务结果
```

Inbox 插入冲突时回滚本次事务，再读取已提交凭证，只有内容相同才确认已处理。若 Inbox 尚无该事件，但权益流水业务键冲突，应核对原订单、活动、积分和受益人：一致才在新事务内保存与既有结果关联的去重证据及回执；不一致则隔离。不能简单忽略流水冲突后继续增加账户余额。原事务失败时 Inbox 也必须回滚，否则会留下“已处理”却没有权益的凭证。

源库不跨服务直接更新积分库。积分服务的完成回执与本地结果同事务保存，由自己的可靠发布路径发送，或者由源端按稳定业务身份查询确认；源端将每个必需消费者的结果记在 `(event_id, consumer_name)` 进度中，再按冻结的订阅者集合汇总 PROCESSED。来源、身份和内容均须核验，回执重复不重复完成；新增一个分析订阅者不应悄悄改变旧事件的完成条件。

库存账本若与原 Outbox 同库，可以将账本流水、余额变化及该事件 PROCESSED 放在同一事务；跨库则仍需回执或查证。完整状态投影可以在明确版本语义下拒绝旧版本；积分增减和库存数量差量不能只保留最高版本，否则会丢掉中间合法变化。CONFIRM 先于 RESERVE 到达时按领域依赖等待、补查或隔离，不假定多个发布器天然保持聚合内顺序。涉及外部短信或渠道发券时，需要渠道幂等键和结果查询；本地 Inbox 不能单独保证外部调用只发生一次。

### 4.4.6 ADR、对账差异与恢复验证

**ADR-3：业务成功与下游完成分层。** 背景是创单后有积分、优惠券和通知多个消费者，驱动因素是本地提交延迟、可靠交接和独立恢复。候选包括同步等待全部服务、提交后内存回调、同库 Outbox 加独立发布。本例选择第三种，订单成功只确认本地合同与事件已持久化，权益完成由业务证据确认。获得故障恢复与服务解耦，牺牲跨域即时一致性和维护成本，接受事件积压与重复投递风险；以最老待发年龄、各消费者完成延迟、内容冲突和重复业务效果验证。如果权益必须到账才能成交，就重新设计成功边界，不用延长超时掩盖合同变化。

**ADR-4：订单状态与资金事实分开。** 订单状态便于流程裁决，支付和退款操作单负责未知结果恢复，资金流水保存渠道已确认变化，不能只在订单上增加一列渠道交易号。获得审计与多次支付退款的解释能力，牺牲额外关联、存储和对账成本；接受回调与状态短暂不同步，通过原支付身份查证。观察未决支付年龄、分摊差异和重复资金记录，业务明确只有单笔支付也仍保留足够的渠道证据。

| 样例与故障 | 需要核对的表 | 预期结果 |
| --- | --- | --- |
| 同键创单并发、提交响应丢失 | 请求、订单、明细、快照、Outbox | 一个原结果，其他请求返回相同订单 |
| 不同请求号错误重复同一动作 | 业务唯一记录与原请求映射 | 核对后拒绝重复业务，不重复产生资金或库存效果 |
| 支付调用超时、回调先到 | 支付、尝试、资金流水与订单投影 | 原商户单号收敛，不生成新扣款 |
| 退款批准后金额改变 | 退款修订与审核轮次 | 原批准失效，新修订重新审核 |
| 事件已发送但确认未回写 | 原 Outbox、各消费者 Inbox 和业务流水 | 可重发，同一权益只生效一次 |
| 消费事务提交后 ACK 丢失 | 消费凭证、业务结果与完成回执 | 复用已有结果，补发回执，不再修改余额 |

一条事件每秒两万条、三个订阅者分别处理，是源事件每秒两万条与合计六万次消费，不是生产者必须复制三份事实。若一个订阅者停机一小时，积压约七千二百万条，恢复能力每秒三万条、持续流入两万条，净追平每秒一万条，理想需要两小时；这是容量假设，还需计入限速、毒消息与重试。无法追平时暂停扩量并保护在线资源，不能用 MQ 接收率证明权益完成。

对账比较订单合同、支付分摊与已确认资金事件的同口径事实，区分正常在途、渠道未知、缺流水、事件未发布、下游未完成和已完成未回执。修复前保存差异范围、证据、修正身份与权限，修正后再核对。业务事实修正使用关联原记录的新动作，不修改历史流水。清理保留期覆盖重投、回执、人工恢复和备份恢复；Inbox 过早删除会使旧消息重新生效。

检查清单包括订单行与金额口径、原请求作用域、合同快照完整、支付与退款身份、资金唯一约束、发布与消费完成证据，以及每条外部调用的未知结果恢复路径。反模式是把当前商品作为旧订单解释、MQ 接收当作业务完成、渠道超时换新单号，以及清理唯一凭证后仍接受旧消息。
## 4.5 案例三：库存余额、预占与数量流水

<a id="inventory-model-practice"></a>
### 4.5.1 资源身份、库存维度与数量不变量

本案例独立解释三类表怎样共同保护有限资源：库存余额是当前数量，预占单是一次资源申请的生命周期，流水是已经发生的数量变化。订单仅以稳定订单行与操作号关联，不参与库存内部直接改数。库存的完整容量路线、Redis 执行和生产恢复见[第 5 章](05-inventory-system-reliable-write-invariants.md)，这里先用同一个 MySQL 事务建立能复核的基线。

假设库存单元 K1 表示 SKU、仓库、日期等维度已经确定的一组资源，本例总量十件，数量使用整数。真实维度按业务唯一约束定义，例如同一 SKU 不同仓或不同酒店日期不是同一个单元；不能只用展示商品号就合并数量。调用方提交的库存身份需要授权与归属校验，库存服务生成并固定原 booking 身份。

```mermaid
erDiagram
    STOCK_BALANCE ||--o{ STOCK_RESERVATION : "一个资源多次申请"
    STOCK_RESERVATION ||--o{ STOCK_LEDGER : "预占与一个终结动作"
    STOCK_RESERVATION ||..o{ OUTBOX : "同事务产生事件"
    STOCK_BALANCE ||..o{ STOCK_LEDGER : "同事务数量变化"
```

图 4-9：预占单连接请求与资源，流水记录已发生变化，事件交接不替代数量裁决。

| 不变量 | 本例定义 | 保护或复核位置 |
| --- | --- | --- |
| 数量守恒 | total = available + reserved + sold | 行级 CHECK、事务和同截点对账 |
| 数量非负 | 三个数量均不可小于零 | CHECK 与带条件的数量迁移 |
| 原申请不变 | 同请求号绑定同资源、数量与订单行 | 唯一键、摘要核对和原记录 |
| 终结互斥 | RESERVED 只可确认或释放一次 | 原预占行锁、状态条件、终态流水约束 |
| 变化有凭证 | 数量与对应流水共同提交 | 同一数据库事务 |
| 拒绝稳定 | 本例已受理的余量不足保存拒绝 | 原预占记录，不因补货重写结果 |

守恒不是只看总和，还要验证谁持有资源、流水是否完整和终结依据是否可信。数量刚好正确、归属却错了订单，也属于错误。预占期限可用于发现待处理对象，是否允许释放取决于领域裁决；支付仍可能成功时，不能仅因本地定时器到期就将库存再卖给别人。

### 4.5.2 库存余额表、预占单与流水表

为说明边界，本例一个稳定请求对应一张单库存单元预占单。`caller_id + request_id` 在库存域内唯一，真实多租户需补租户维度。同一订单行若允许多次合法预占，需要受控的业务预占身份，不能让客户端任意更换请求号绕过原动作唯一性。下列 Schema 独立于第 5 章实例，不要求同时部署两套库存表。

```sql
CREATE TABLE stock_balance (
    stock_id BIGINT PRIMARY KEY,
    total BIGINT NOT NULL,
    available BIGINT NOT NULL,
    reserved BIGINT NOT NULL,
    sold BIGINT NOT NULL,
    version BIGINT NOT NULL,
    CHECK (available >= 0 AND reserved >= 0 AND sold >= 0),
    CHECK (total = available + reserved + sold)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE stock_reservation (
    booking_id VARCHAR(64) PRIMARY KEY,
    caller_id VARCHAR(64) NOT NULL,
    request_id VARCHAR(64) NOT NULL,
    stock_id BIGINT NOT NULL,
    order_id VARCHAR(128) NOT NULL,
    line_no INT NOT NULL,
    quantity BIGINT NOT NULL,
    request_digest CHAR(64) NOT NULL,
    status VARCHAR(16) NOT NULL,
    result_code VARCHAR(32) NOT NULL,
    UNIQUE (caller_id, request_id),
    CHECK (quantity > 0),
    CHECK (status IN ('INIT','RESERVED','CONFIRMED','RELEASED','REJECTED'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE stock_ledger (
    event_id VARCHAR(128) PRIMARY KEY,
    booking_id VARCHAR(64) NOT NULL,
    stock_id BIGINT NOT NULL,
    action VARCHAR(16) NOT NULL,
    quantity BIGINT NOT NULL,
    available_delta BIGINT NOT NULL,
    reserved_delta BIGINT NOT NULL,
    sold_delta BIGINT NOT NULL,
    terminal_booking VARCHAR(64) GENERATED ALWAYS AS
        (CASE WHEN action IN ('CONFIRM','RELEASE') THEN booking_id ELSE NULL END) STORED,
    UNIQUE (booking_id, action),
    UNIQUE (terminal_booking),
    CHECK (action IN ('RESERVE','CONFIRM','RELEASE')),
    CHECK (quantity > 0 AND available_delta + reserved_delta + sold_delta = 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
```

`event_id` 在原动作首次确定后保持稳定，`booking_id + action` 防止同一预占重复发生同类变化，终态生成列唯一约束防止一张预占单同时出现确认与释放流水。非终态生成值为 NULL，使 RESERVE 仍能与一个终态共存。数量、原资源和流水参数从预占单读取并校验，不接受终结请求临时改数量。

CHECK 防止一行明显错误，但还需保证 RESERVE 的增量为 `(-q,+q,0)`、CONFIRM 为 `(0,-q,+q)`、RELEASE 为 `(+q,-q,0)`，以及数量修改与预占、流水一致。示例将这些动作映射放在受控写协议；所有管理入口也使用同一约束，不能通过无条件 UPDATE 绕过流水。

`stock_reservation` 在这里兼任请求幂等与业务操作单，因为一条申请对应一个确定生命周期，并能保存拒绝。它不能兼任所有事件的单一发送标志：同一预占先产生 RESERVE，再产生 CONFIRM 或 RELEASE，各自有独立事件与进度。是否增加独立幂等表取决于是否需要统一接口作用域与结果，不因章节前面介绍了幂等表就机械重复建一份。

### 4.5.3 预占事务：条件扣减、幂等与确定拒绝

先检查调用身份、库存归属、数量范围和原请求格式，再进入本地事务。首次争用请求登记，条件迁移数量，写流水，保存结果；这些步骤整体提交。下面是应用驱动模板，不包含远程订单与支付调用，注释中的互斥拒绝分支不能同成功分支一起执行。

```sql
START TRANSACTION;
INSERT INTO stock_reservation (
    booking_id, caller_id, request_id, stock_id, order_id, line_no,
    quantity, request_digest, status, result_code
) VALUES (
    :booking_id, :caller_id, :request_id, :stock_id, :order_id, :line_no,
    :quantity, :request_digest, 'INIT', 'PENDING'
);
-- 请求唯一键冲突：ROLLBACK，新事务读取赢家并核对原输入。
UPDATE stock_balance
SET available = available - :quantity,
    reserved = reserved + :quantity, version = version + 1
WHERE stock_id = :stock_id AND available >= :quantity AND :quantity > 0;
-- 命中0行：先区分缺失库存与明确余量不足。
-- 余量不足分支：写 REJECTED/INSUFFICIENT 后提交原申请并结束，不写以下流水。
INSERT INTO stock_ledger (
    event_id, booking_id, stock_id, action, quantity,
    available_delta, reserved_delta, sold_delta
) VALUES (
    :reserve_event_id, :booking_id, :stock_id, 'RESERVE', :quantity,
    -:quantity, :quantity, 0
);
UPDATE stock_reservation SET status = 'RESERVED', result_code = 'OK'
WHERE booking_id = :booking_id AND status = 'INIT';
-- 要求命中1行；需交接事件时，同事务插入原事件号 Outbox。
COMMIT;
```

本例 INIT 只在尚未提交事务内出现，正常成功路径不会独立提交 INIT 后等待另一个存储。已受理的明确不足可以只提交 REJECTED 与原结果，技术异常则回滚。库存行不存在可能是路由、初始化或数据损坏，不能一律保存库存不足。SQL 运行时错误不能按“影响零行”进入拒绝分支。

两名用户同时看到可售十件，分别申请七件和五件，条件 UPDATE 在实际获得写入权时重新检查当前数量。先成功七件的一方提交后，另一方不足，固定拒绝；后来七件释放，同号重试仍返回原拒绝。若希望再申请，是新的业务意图。结果合同必须在首次受理时确定，否则重复点击会在补货后意外变成一笔新预占。

库存热点集中在同一行时，唯一键与条件更新保护正确性，但不保证吞吐可以线性扩展。需要测量混合预占、释放、确认和重复流量的锁等待与成功率；把一个库存余额拆成多个子余额前，先定义额度分配、回收和全局缺货语义。第 5 章进一步讨论从本地事务到 Redis 实时执行的演进，不在本例同时改变原子边界。

### 4.5.4 确认与释放：状态竞争和重复执行

终结动作先取得可信业务依据，再在短事务锁定原预占，检查当前状态与原数量。同一终态重复返回原结果，相反终态返回冲突，只有 RESERVED 可以继续。预占锁与库存更新使用统一顺序，不允许某个后台路径先锁余额再无序等待预占。

```sql
START TRANSACTION;
SELECT stock_id, quantity, status FROM stock_reservation
WHERE booking_id = :booking_id FOR UPDATE;
-- 校验原订单归属与可信确认/取消依据；数量取原记录。
-- 同终态查原结果；相反终态拒绝；仅 RESERVED 继续。
UPDATE stock_balance
SET reserved = reserved - :quantity,
    sold = sold + :sold_add,
    available = available + :available_add,
    version = version + 1
WHERE stock_id = :stock_id AND reserved >= :quantity;
-- CONFIRM: sold_add=q, available_add=0；RELEASE: sold_add=0, available_add=q。
-- 要求命中1行，之后写同动作的唯一流水与必要 Outbox。
UPDATE stock_reservation SET status = :terminal_status, result_code = 'OK'
WHERE booking_id = :booking_id AND status = 'RESERVED';
-- 流水或任何条件失败，回滚整个事务，不提交半份数量变化。
COMMIT;
```

模板中流水 INSERT 沿用上一节的列与固定动作增量；这里省略重复列举以突出竞争边界，不能省略实际实现中的写入。确认与释放都依赖同一原预占行锁，先提交者改变状态，后来者读取新状态；终态流水唯一键作为第二道防线，不能替代状态裁决。单靠两种不同事件号去重，无法阻止各自执行一次确认和释放。

```mermaid
stateDiagram-v2
    [*] --> INIT
    INIT --> RESERVED: 数量与流水提交
    INIT --> REJECTED: 确定不足并固定结果
    RESERVED --> CONFIRMED: 可信成交依据
    RESERVED --> RELEASED: 可信释放依据
    CONFIRMED --> [*]
    RELEASED --> [*]
    REJECTED --> [*]
```

图 4-10：同一预占只选择一个终态，消息重投不创建新的数量迁移。

假设原预占成功后响应丢失，调用方以原作用域查权威库。查到 RESERVED 或终态，就返回原预占结果及当前状态；原 Reserve 成功与现在已经释放可以同时成立，不能把当前状态改写成原请求从未成功。查不到可靠事实时保留待确认，继续原键协调，不换 booking 再扣。普通只读副本可能落后，不能裁决请求不存在。

### 4.5.5 事件、账本、对账差异与受控修复

本例流水与余额同事务，Outbox 则用于把已提交变化交接给其他系统。事件固定 `booking_id、action、quantity、原增量与业务版本`，不能在发布时读取当前预占状态重新拼一个替代 RESERVE 的终态事件。消费者按原事件身份去重；数量差量不能只保留最高版本跳过中间变化。

| 操作序列 | available | reserved | sold | 必须存在的流水 |
| --- | --- | --- | --- | --- |
| 初始化十件 | 10 | 0 | 0 | 初始化来源另有凭证 |
| 甲预占两件 | 8 | 2 | 0 | 甲 RESERVE：-2、+2、0 |
| 乙预占三件 | 5 | 5 | 0 | 乙 RESERVE：-3、+3、0 |
| 甲释放两件 | 7 | 3 | 0 | 甲 RELEASE：+2、-2、0 |
| 乙确认三件 | 7 | 0 | 3 | 乙 CONFIRM：0、-3、+3 |

在同一个一致截点检查余额守恒、活动 RESERVED 之和、有效确认量、每张预占的合法流水和身份对应。不能从上午取余额、下午取流水后宣称严格差异。守恒正确但缺一条甲释放、多一条别人的释放，仍然是身份错误；金额和数量汇总可能抵消，逐动作证据不可省略。

发现差异先保存差异单，记录资源、比较水位、原业务身份、数量和来源，区分正常在途、缺事件、重复应用、错归属与数据损坏。修复单有稳定修正身份、授权和版本前提，先确认事实再执行；任务重跑不再次修正。管理补货与盘点也产生可追溯调账事实，不能直接改 total 和 available 让守恒重新成立而丢掉变化原因。

若演进为 Redis 裁决、MySQL 异步数量账，原子边界改变：先有持久操作意图与 Redis 执行凭证，再恢复 MySQL 结果和事件；账本是异步投影，在线裁决不得反向依赖尚未追平的数量账。Redis 凭证丢失时，“查不到”不证明没有执行。该路线的完整协议由第 5 章负责，本例只用对比说明表职责没有消失，保证方式发生了变化。

### 4.5.6 ADR、评审清单与反模式验证

**ADR-5：选择余额、预占和流水的同库基线。** 背景是先获得可解释、可验证的资源分配模型；驱动因素为单次事务完整性、原结果恢复与团队维护能力。候选包括只维护余额、余额加应用日志、余额与业务预占及流水同事务、外部实时存储加异步账。本例选择同库三类表，获得本地数量与凭证一致、稳定拒绝及终态互斥，牺牲热点写吞吐和多表写成本，接受行锁竞争与长期留存负担。验证数量违例为零、同号重试不改数、锁等待在预算内；压测证明热点超限或多地域要求改变后再评估分配粒度与执行存储，不因追求组件数量跳过基线。

| 可控故障 | 预期行为 | 需要保存的证据 |
| --- | --- | --- |
| 最后一件被两个首次请求争抢 | 最多一个成功 | 余额、原申请和唯一流水 |
| 数量更新后插流水失败 | 整个事务回滚 | 回滚后数量与记录均未生效 |
| 同一预占同时确认和释放 | 只有一个终态 | 预占锁、状态与终态流水 |
| 已提交事务丢响应 | 原号查询恢复结果 | 原请求摘要、booking 与业务流水 |
| 终态消息重复一百次 | 数量只变一次 | 原事件与业务动作唯一键 |
| 同事件号的数量由二改三 | 内容冲突并隔离 | 固定原参数与差异记录 |

测试应先用两条连接在指定边界暂停，验证等待、重新检查和回滚，再测性能。清理不能只删除活动表之外的预占：历史请求仍需查询原结果、流水仍需解释余额。归档可保留定位与唯一凭证，保留期覆盖重试、消息重投、售后和备份恢复。检查清单是数量、归属、动作、结果和事件同时闭合；反模式是可售数正确就算成功、补偿时无条件加回，以及用日志存在代替可参与裁决的业务凭证。
## 4.6 案例四：批量任务、租约接管与断点恢复

<a id="task-model-practice"></a>
### 4.6.1 任务定义、输入快照与业务身份

假设平台受理一批商品导入，需要后台处理、逐项报告、失败恢复和人工取消。任务的一次成功必须能说明哪些输入被接收、采用什么规则、每个必需项得到什么结果，而不只是某台机器执行到文件末尾。此处独立展示任务相关 Schema，分布式调度、资源配额与执行形态见[第 8 章](08-task-scheduling-reliable-execution.md)。

任务受理时固定原提交身份、不可变输入引用、映射规则版本和输入摘要。任务名或文件名不构成稳定身份，用户重新上传同名文件可能是不同内容。输入可按记录序号生成确定任务项身份；同一任务的接管复用原任务项，不因运行批次变化重新编号。输入冻结是业务快照，不是任意时刻重新读取“最新文件”。

```mermaid
erDiagram
    IMPORT_TASK ||--|{ TASK_SHARD : "拆为独立推进范围"
    TASK_SHARD ||--o{ TASK_RUN : "每次领取一次尝试"
    TASK_SHARD ||--o{ TASK_ITEM : "输入身份与逐项结果"
    TASK_ITEM ||..o| PRODUCT_DRAFT : "稳定操作号关联效果"
```

图 4-11：任务定义、分片、执行尝试和逐项结果各自保留身份。

```sql
CREATE TABLE import_task (
    task_id VARCHAR(64) PRIMARY KEY,
    caller_id VARCHAR(64) NOT NULL,
    request_id VARCHAR(64) NOT NULL,
    input_ref VARCHAR(512) NOT NULL,
    input_digest CHAR(64) NOT NULL,
    mapping_version INT NOT NULL,
    state VARCHAR(16) NOT NULL,
    UNIQUE (caller_id, request_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
```

调用方作用域来自认证信息，同键异内容拒绝。`input_ref` 指向可恢复版本，不能在任务运行中被覆盖；授权读取输入也要独立校验。映射规则升级后，原任务仍按受理时规则解释。若业务要求使用新规则重新处理，创建明确关联原任务的新任务或新受控版本，不能悄悄更换解析器后声称恢复原执行。

受理成功表示任务、输入引用和可靠调度意图已经保存，不表示导入已完成。任务状态可以为 READY、RUNNING、CANCELLING 和终态，但状态集合及合法迁移要明确。进度接口分开报告已受理数、已确定结果数、待确认数和错误分类，不把尝试次数当成已完成输入数量。

### 4.6.2 批次、分片、任务项与执行尝试

分片是可独立领取的稳定输入范围，执行尝试是某一工作者在某个代次获得推进权后的过程，任务项是最小可复核单位。批次可以是受理批次或一次调度选择，不能让“批次号”同时承担输入范围和执行身份。以下模型把租约与连续检查点放在分片行，省去单独租约表；需要通用执行平台时，也可独立存储，但仍要保持原子裁决。

```sql
CREATE TABLE task_shard (
    task_id VARCHAR(64) NOT NULL,
    shard_no INT NOT NULL,
    input_start BIGINT NOT NULL,
    input_end BIGINT NOT NULL,
    state VARCHAR(16) NOT NULL,
    owner_id VARCHAR(64) NULL,
    lease_token BIGINT NOT NULL DEFAULT 0,
    lease_until DATETIME(6) NULL,
    next_attempt_at DATETIME(6) NOT NULL,
    checkpoint BIGINT NOT NULL,
    PRIMARY KEY (task_id, shard_no),
    CHECK (input_start <= input_end)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE task_run (
    run_id VARCHAR(64) PRIMARY KEY,
    task_id VARCHAR(64) NOT NULL,
    shard_no INT NOT NULL,
    lease_token BIGINT NOT NULL,
    owner_id VARCHAR(64) NOT NULL,
    started_at DATETIME(6) NOT NULL,
    ended_at DATETIME(6) NULL,
    outcome VARCHAR(16) NULL,
    UNIQUE (task_id, shard_no, lease_token)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE task_item (
    task_id VARCHAR(64) NOT NULL,
    shard_no INT NOT NULL,
    item_no BIGINT NOT NULL,
    operation_id VARCHAR(128) NOT NULL UNIQUE,
    input_digest CHAR(64) NOT NULL,
    state VARCHAR(16) NOT NULL,
    result JSON NULL,
    PRIMARY KEY (task_id, shard_no, item_no)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
```

本例分片范围是闭区间，初始 checkpoint 设为 `input_start - 1`。定义这些边界后才能验证是否跳过首项、重复末项或跨分片覆盖。分片范围不随领取变化，任务项需在声明完成前全量枚举或有可证明覆盖的输入清单；不能只统计已经生成的行数就证明整个文件完成。

`task_run` 的行解释一次尝试，失败不删旧尝试。`task_item.operation_id` 由任务和输入身份确定并持久化，副作用使用它作为原操作身份，而不是使用 run_id；接管者有新 run，但继续查询同一业务操作。原输入摘要也固定，发现同任务项内容不同先隔离，不能把输入变了当作一次正常重试。

输入格式错误可以直接产生确定拒绝结果；某次 HTTP 超时则是执行未知，不应直接记录成用户数据非法。重试计数属于尝试治理，终态业务结果属于任务项，二者分开才能判断一个任务项多次失败后是否已经在目标系统成功。计数和百分比都不能替代逐项证据。

### 4.6.3 领取、续租与执行代次

工作者领取前，任务必须处于允许执行状态，分片要么待执行、到期可重试，要么租约已过期。扫描只发现候选，事务内重新裁决；采用数据库时间，避免各工作者时钟差异直接授予执行权。`SKIP LOCKED` 适合多个领取者争用队列行，未取到的行只在本轮跳过，不代表已经完成。

```sql
START TRANSACTION;
-- 单任务领取模板：共享锁验证任务仍允许执行；取消操作使用冲突锁。
SELECT state FROM import_task WHERE task_id = :task_id FOR SHARE;
-- 应用验证任务状态后继续。
SELECT task_id, shard_no, lease_token FROM task_shard
WHERE task_id = :task_id AND next_attempt_at <= CURRENT_TIMESTAMP(6)
  AND (state IN ('PENDING','RETRYABLE')
       OR (state = 'RUNNING' AND lease_until <= CURRENT_TIMESTAMP(6)))
ORDER BY next_attempt_at, task_id, shard_no
LIMIT 1 FOR UPDATE SKIP LOCKED;
-- 在取得的候选上重新校验任务状态和完整资格，再执行条件领取。
UPDATE task_shard
SET state = 'RUNNING', owner_id = :owner_id,
    lease_token = lease_token + 1,
    lease_until = DATE_ADD(CURRENT_TIMESTAMP(6), INTERVAL 30 SECOND)
WHERE task_id = :task_id AND shard_no = :shard_no
  AND lease_token = :old_token
  AND next_attempt_at <= CURRENT_TIMESTAMP(6)
  AND (state IN ('PENDING','RETRYABLE')
       OR (state = 'RUNNING' AND lease_until <= CURRENT_TIMESTAMP(6)));
-- 要求命中1行；同事务插入原分片、新代次对应的 task_run。
COMMIT;
```

候选扫描可在事务外进行，再按统一的任务→分片顺序锁定并重验；上面的领取模板限定单任务，不跨任务倒置锁序。生产索引要结合队列分区与状态分支设计，避免一个复杂 OR 扫描成为瓶颈；租期三十秒只是示意，按操作尾延迟和续租预算测量。

续租必须校验任务、分片、owner、原 token、RUNNING 与当前租约尚有效；过期工作者不自行续活，重新领取会得到更高 token。更换 owner_id 而不推进代次，可能让重启后复用同名工作者接受旧结果；代次不可在恢复、复制或任务重建时回退。

任务结果事务先按统一顺序取得任务和分片守卫，验证当前授权，再写入同库业务结果及证据。守卫锁持有到事务结束，使接管者等待该事务完成；不宣称一次读取截止时间就能隔离所有后续 SQL。若无锁读租约后执行无条件写，租约在间隙过期就会产生两个都认为自己合法的提交者。

### 4.6.4 逐项结果、检查点与副作用提交

检查点表示已经可靠确定结果的连续前沿。输入 1、2、4 已完成而 3 未知，最高完成序号是 4，但连续检查点只能为 2。任务项表保存离散结果，检查点帮助缩小扫描范围；一个整数无法同时表达并发中的所有缺口。成功、确定拒绝均可按合同算已处理，未知必须保留独立待查状态。

| item_no | 状态 | 稳定操作身份 | 是否推进连续前沿 |
| --- | --- | --- | --- |
| 1 | SUCCEEDED | task-A:item-1 | 可以 |
| 2 | REJECTED | task-A:item-2 | 业务允许拒绝计完成时可以 |
| 3 | UNKNOWN | task-A:item-3 | 不可以，需原号查证 |
| 4 | SUCCEEDED | task-A:item-4 | 保存结果，但不能越过 3 |

业务目标与任务记录同库时，可在持有任务与分片守卫的短事务内同时提交业务效果、任务项结果和连续检查点。任一失败整体回滚；事务外调用搜索、供应商接口或对象存储则不属于该本地提交。目标系统需要原 operation_id 的幂等与结果查询，任务库在取得可靠事实后保存证据，不能先跳过输入再祈望外部稍后成功。

```text
BEGIN 同库结果事务
  按统一锁序检查任务允许提交、分片 owner/token/有效租约
  以 task_item.operation_id 核对已有业务结果
  业务写与该项确定结果共同保存；异参隔离
  从当前 checkpoint 逐项检查连续确定结果
  条件推进 checkpoint，禁止跨过 UNKNOWN 或未枚举输入
COMMIT
远端执行：事务外沿原操作号执行/查证，再以同一授权协议保存结果
```

取消也需要明确提交边界。取消请求持久化后不再授予新的执行资格；已经发出的外部调用可能仍成功，需保存事实并按业务合同收敛。不能把任务改为 CANCELLED 就删除未知项，否则接管者无法知道外部是否发生。若产品承诺取消后不再接受新本地效果，取消事务必须与结果事务共享任务守卫，形成可裁决的顺序。

结果文件同样属于交付对象。先生成不可变结果、核验完整性，再保存引用与交付状态；响应丢失后按原任务查询已提交的结果，不创建新的执行任务。结果文件被清理或未包含错误项时，任务虽然标成功也不满足可核查交付，需恢复载荷或阻止清理。

### 4.6.5 失联接管、取消与旧执行者隔离

让工作者 A 取得 token 7，调用目标创建草稿后响应丢失并暂停；租约到期，B 领取 token 8。A 恢复时不能更新分片、提交检查点或写已完成状态。B 先查原操作号，再决定保存已成立结果或受控重试，不能因拿到新 run_id 就再创建一份草稿。

```mermaid
sequenceDiagram
    participant A as 工作者 A
    participant DB as 任务事实库
    participant P as 商品目标
    participant B as 工作者 B
    A->>DB: 领取分片，token 7
    A->>P: 原 operation_id 创建草稿
    P--xA: 响应丢失，A 暂停
    B->>DB: 租约过期后接管，token 8
    A->>DB: token 7 回写检查点
    DB-->>A: 拒绝旧代次
    B->>P: 查询原 operation_id
    P-->>B: 原草稿结果
    B->>DB: token 8 保存逐项证据与连续前沿
```

图 4-12：接管改变推进权限，已发生业务效果通过原操作身份恢复。

租约保护任务库，不自动撤回 A 已发出的远程写。目标系统能执行 fencing 时验证单调代次；否则至少按长期稳定操作号去重并查询结果。只传一个新 token 而目标不校验，没有隔离能力；只靠幂等也不能保证错误旧参数不会执行，目标要绑定原输入并满足业务状态条件。

任务可能先本地提交结果、后未确认调度消息，消息会再次唤醒；调度层只负责提示可执行工作，权威任务表决定是否仍有资格。到期扫描、消息和人工重试都走同一领取入口，不允许某个应急脚本绕过状态与代次。长时间 UNKNOWN 进入查证队列和告警，不因自动重试耗尽就伪装为没有副作用的失败。

对不同故障采用不同恢复粒度：解析错误定位到项，目标故障可暂停分片，规则缺陷可能暂停整任务，平台资源紧张则降低全局并发。范围重试沿用原任务项身份，业务重新执行需要明确新意图；不要把全部工作推回任务起点，既增加成本又放大重复副作用风险。

### 4.6.6 ADR、完成判定与恢复验证

**ADR-7：按稳定分片领取，逐项保存结果。** 背景是任务耗时超过单次进程生命周期，驱动因素为故障恢复范围、并发扩展与可审计结果。候选是一个任务只有一个状态、只保存最大游标、分片加执行尝试及逐项证据。本例选择第三种，获得局部接管和缺口解释，牺牲额外写入、存储和执行协调成本，接受任务库负载与检查点延迟风险。验证重复效果为零、旧代次提交被拒、前沿不越过未知、恢复无需重跑已确定项；当输入规模小、事务短且无外部副作用，可减少表的拆分，但保留同样证据职责。

| 演练 | 核验内容 | 完成条件 |
| --- | --- | --- |
| A 失联、B 接管、A 恢复 | owner、token、租约与目标操作号 | 旧回写拒绝，新执行恢复原结果 |
| 第3项未知、第4项成功 | 逐项结果与连续检查点 | 不越过缺口，不丢成功项证据 |
| 结果提交后消息重投 | 任务终态与业务唯一结果 | 不重复创建业务对象 |
| 取消与结果提交竞争 | 共同任务守卫及已发操作 | 顺序可解释，未知项不被删除 |
| 输入文件或映射规则改变 | 输入版本、摘要与规则版本 | 原任务拒绝变更，新意图显式受理 |
| 输出生成后交付响应丢失 | 不可变结果与引用 | 原任务查询返回同一份完整结果 |

任务终态基于冻结输入清单与每个必需项的归宿，而不是只统计当前已生成结果行。失败、拒绝、跳过和取消均需说明是否属于允许终态，以及哪些仍影响整体成功。观察最老可执行年龄、未知结果年龄、租约重领、检查点推进和实际交付延迟；百分之百进度不等于没有未查证的外部操作。

检查清单包括输入与结果可恢复、任务项身份稳定、各入口共用授权协议、检查点只声明可靠事实，以及日志、执行尝试和业务结果互相可追溯。反模式是租约过期就认定旧操作失败、最大成功序号直接作为检查点、取消即删除记录，以及重启重置代次。归档任务结果前同步评估原输入、执行证据与目标结果的保留期，不把未决操作随历史任务一并清理。
## 4.7 案例五：MySQL 不停机扩容——订单从 64 片迁至 128 片

<a id="mysql-online-expansion-practice"></a>
### 4.7.1 场景、容量与不停机边界

订单主记录已达 20 亿行，按用户分布在 64 个 MySQL 物理分片，创建峰值每秒 2 万单，另有支付、取消和履约更新。用户按本人查询列表，客服按订单号查详情，在线查询 P99 目标 100 ms。现在要扩为 128 片，允许派生数据秒级延迟，但不允许丢单、重复创单、金额改变或状态倒退；每批可验证、可暂停，切写后还要在约定故障与容量条件下五分钟内回滚。以上均为教学场景假设，不是生产规模实验结果。

一个物理分片是独立保存部分订单的 MySQL 主实例及其副本组，逻辑桶是固定的数据归属与迁移单位。目标分片可以是新增的 64 个实例及其高可用副本，也可以是既有目标容量，不需要先复制出一整套 128 片新集群。源端在复制阶段持续服务，不停机的含义是系统整体持续接收业务；单桶交接期间允许有界排队、幂等重试或明确的处理中响应，不承诺每条请求零等待。

| 约束 | 本例假设 | 对设计的影响 |
| --- | --- | --- |
| 存量 | 20 亿条订单主记录 | 明细、快照、幂等和事件另算，不能只统计主表 |
| 写峰值 | 每秒创建 2 万单，另有支付、取消、履约更新 | 按业务操作拆算行变更与索引维护成本 |
| 当前与目标 | 64 个物理分片扩至 128 个 | 本例一片对应一个独立 MySQL 主实例及其副本组 |
| 库内布局 | 每片一个订单逻辑库，16 组同构业务表 | 分表控制表与维护任务粒度，分库才增加实例资源 |
| 在线查询 | 用户订单列表、按订单号查详情，P99 目标 100 ms | 优先单片查询，限制时间范围与分页大小 |
| 正确性 | 不丢单、不重复创单、金额不变、业务版本不倒退 | 迁移单位必须包括相关业务事实和幂等状态 |
| 恢复承诺 | 切写后在约定故障模型内 5 分钟恢复旧端服务 | 旧端容量、反向增量和兼容性都要提前准备 |

**先算账，再判断分库还是分表。** 假设订单主记录平均 1 KiB，仅主记录就约为 `20 亿 × 1 KiB ≈ 1.86 TiB`。若索引与页空间暂按主记录的 1 倍预算，则主表及其索引约为 3.73 TiB；三副本合计约 11.18 TiB，尚未包含明细、快照、日志、备份、迁移双份空间和空闲余量。这一倍率需要用真实行宽、索引和页利用率修正。64 片平均每片 3125 万单，每组主表平均约 195 万单；扩为 128 片后，在完全均匀的假设下分别约为 1563 万和 98 万。平均值只帮助核算布局，验收仍看最重分片及其增长速度。

再假设平均每次创单写入一条主记录、三条明细、一条幂等记录和一条 Outbox，则创单峰值对应约 12 万次行插入/秒；均匀分到 64 片是每片约 1875 次行插入/秒，还没有计入状态更新、二级索引、复制和迁移回填。不能据此断言单片一定能承载，应使用真实事务比例、热点和副本配置压测。若主要问题是单个实例 CPU、IO 或日志吞吐，同实例内从 16 张表拆成 32 张表不会把这些资源翻倍；若问题是单表维护和归档窗口，分表才可能直接改善操作粒度。

本例已经按固定算法将用户划为 4096 个逻辑桶。每个桶同时只有一个权威业务写入方，订单号、原请求号、事件号和业务版本在迁移中保持稳定。迁移单位是订单及其明细、成交快照、幂等结果、必要事件与任务证据，不能只移动主表。案例不同时改造订单合同或启用旧模型不认识的新状态，兼容边界先在 4.2.3 节核验。

为走通一次完整交接，本批只迁移桶 105，假设包含 100 万条历史订单。其余桶不需要等它完成，其他批次也不必等全部 20 亿行搬完才切写。桶完成交接后再更新自己的路由，绝不把同一桶的写请求随机分给新旧两边。

<a id="order-sharding-practice"></a>
### 4.7.2 分片路由、查询路径与迁移控制表

**ADR-8：按用户确定逻辑桶，目录决定物理库表。** 决策背景是用户列表最频繁，客服和支付回调又常常只带订单号；驱动因素是查询局部性、扩容搬迁范围、历史定位和团队维护成本。

| 候选 | 查询局部性 | 扩容与恢复 | 运维复杂度 |
| --- | --- | --- | --- |
| 按创建月份分表 | 时间范围查询自然，用户历史跨月 | 新月份易分流，旧月份热点未必减轻 | 月份路由简单，跨月分页和旧单更新复杂 |
| 按订单号直接散列 | 详情易定位，用户列表跨片 | 修改物理取模规则需要迁移与切换协议 | 聚合查询与跨片归并负担较重 |
| 按用户分逻辑桶，再映射物理位置 | 用户列表通常访问一个位置，详情需定位桶 | 可逐桶搬迁与回退，保持业务身份 | 需要高可用目录、代次与写隔离协议 |

本例选择第三种：`bucket_id = stable_hash(user_id) % 4096`。哈希算法、输入编码与桶数构成固定路由契约，不能随客户端语言改变。4096 是本例迁移粒度选择，并非通用推荐值。目录保存 `bucket_id → shard_id、table_group、route_epoch、阶段`，初始均匀分配时每片 64 桶、每表组 4 桶；扩容后每片 32 桶、每表组 2 桶。目录可以按负载调整分配，因此请求不能再用一个固定物理取模公式绕过它。

例如用户 U 的桶为 105，目录当前指向 `shard_41.orders_03`，迁移目标是 `shard_105.orders_03`。订单明细、快照、幂等和 Outbox 使用对应的同位置表组，一笔订单的本地事务不跨实例。表名只能由受控目录和白名单生成，不能接受调用方传入的任意字符串。目录发布使用单调递增的代次，客户端缓存旧值时由写屏障拒绝，再刷新目录；缓存失效不授予客户端自行选择目标库的权力。

这个决策获得用户查询局部性和逐桶恢复能力，牺牲了全局查询的直接性，并增加目录与迁移控制的维护负担；目录故障、单用户热点和旧写绕过是接受后必须治理的风险。验证指标包括单片扫描行数、列表 P99、目录可用性、最重桶占比与切换恢复时间。如果商家查询成为主要负载，或少数用户足以压满一个桶，应重新评估路由与读模型，而不是继续假设用户均匀。

分库分表还要区分纵向与横向。按领域或数据类型拆库是垂直拆分，可隔离职责与资源，但跨域事务要重新设计；把同一逻辑表按行分散到多个位置是水平拆分，需保留路由、唯一性与聚合语义。单实例内分表主要改变表与维护任务粒度，不增加 CPU 和日志吞吐总量。物理实例增多也不自动拆散一个热用户或一行热库存。

| 分片依据 | 获得的局部性 | 主动承担的成本 | 演进关注点 |
| --- | --- | --- | --- |
| 用户或租户 | 本人列表与域内事务 | 大客户倾斜、其他维度查询分散 | 重桶迁移或受控子分桶 |
| 订单号 | 单订单详情与相关表组 | 用户列表需要投影或归并 | 稳定定位身份 |
| 时间 | 新数据写入与冷热管理 | 历史更新、跨期列表和迟到写 | 时间边界与归档路由 |
| 业务区域 | 区域资源与合规隔离 | 跨区域关系与搬迁 | 区域身份、权限与恢复 |

共同事务的订单、明细、快照、请求结果和 Outbox 应按同一业务归属共置。若目标模型拆开它们，原本一段本地事务就不再成立，必须重新声明原子边界。跨片业务唯一键不能仅由每库一份相同唯一索引保证；需要可证明的归属规则、权威登记或独立的唯一性协议，不能只增加一个全局 ID 字段就解决业务重复。

为便于演示，初始分配按 `bucket_id % 64` 规划，目标按 `bucket_id % 128` 规划。用户 U1 落桶 105、U2 落桶 169，初始都在分片 41；交接桶 105 后，U1 到新增分片 105，U2 仍在原分片 41。桶号和分片号属于不同编号空间，数值相同只是示例，线上请求始终查当前生效目录。不能把 `%64` 直接换成 `%128`：目标公式只规划最终布局，不授予尚未迁移桶的目标写入权。

```text
用户列表：user_id → 固定 hash 与编码 → bucket_id → 当前桶目录 → 权威库表组
客服详情：order_id → 稳定桶信息或旧号定位索引 → 当前桶目录 → 权威订单

桶 105：迁移前 shard_41.orders_03；交接后 shard_105.orders_03
桶 169：本批未迁移，继续由 shard_41 的原表组服务
```

相同桶数不保证相同流量，应按桶的容量、读写、热点与增长速度规划。若旧系统只有物理取模路由，先建立与历史归属兼容的桶映射和定位证据，再进入本案例。哈希算法、种子和用户 ID 编码固定，不能依赖会随语言或进程变化的默认哈希。

**订单号只标识订单，还需约定定位途径。** 新订单可使用带稳定逻辑桶前缀的展示号，例如示意格式 `O-0105-<唯一后缀>`；后缀必须由可靠的全局唯一分配机制生成，示意格式本身不提供唯一性保证。订单迁移后仍保留 0105，而不是把前缀改成目标物理库号。既有不含桶信息的订单号需要可恢复的订单定位索引；旧号若包含物理库号，只能作为历史定位线索。定位索引缺失或超时要限流补查，不能自动广播所有分片。定位与授权分别校验，知道一个订单号不意味着有权查看订单。

| 访问路径 | 路由与数据来源 | 失败或边界处理 |
| --- | --- | --- |
| 我的订单 | 用户身份确定桶，再查唯一权威表组 | 校验用户归属，游标不绑定物理库 |
| 客服详情 | 订单号解析桶，或查询旧号定位索引 | 独立鉴权；定位异常进入受控恢复 |
| 支付回调与超时关单 | 使用稳定订单身份定位，并携带原操作号 | 旧代次刷新后重试，未知提交先查结果 |
| 商家列表与运营筛选 | 以订单事件建立专用查询投影 | 显示投影水位，不能据此直接裁决退款 |
| 金额汇总与批量导出 | 独立分析系统或限速离线任务 | 固定统计口径与水位，不占用在线扫描预算 |

**把查询契约落实到索引。** 下面是 MySQL 8.4 的索引与查询片段，假定订单表已有相应字段；不构成完整 DDL，也没有声明已经通过数据库实测。索引从用户等值条件开始，再按不可变的创建时间和订单号稳定排序。MySQL 官方文档解释了多列索引及其最左前缀规则；能否满足本例的延迟目标，还要检查实际执行计划、扫描行数与混合负载。[[10]](#ref-10)

```sql
CREATE INDEX idx_orders_user_created_id
    ON orders_03 (user_id, created_at DESC, order_id DESC);

-- 后续页；命名参数由应用绑定，首屏查询不带游标条件。
SELECT order_id, created_at, status, amount_cents, version
FROM orders_03
WHERE user_id = :user_id
  AND created_at >= :window_start
  AND created_at < :window_end
  AND (created_at < :cursor_time
       OR (created_at = :cursor_time AND order_id < :cursor_order_id))
ORDER BY created_at DESC, order_id DESC
LIMIT 50;
```

游标保存用户、查询时间窗、过滤条件和最后一条记录的排序键，服务端校验其归属与完整性。不要保存旧物理表名，下一页仍通过当前目录定位；迁移后的目标必须包含该时间窗内的完整数据。相同创建时间靠订单号打破平局，翻页期间新插入的更晚订单不会挤动旧页，但这并不等于跨页数据库快照：状态筛选、删除和晚到记录仍会改变结果。需要严格一致导出时另建快照任务，不应把普通在线游标包装成固定历史视图。

若增加状态条件，应重新评估 `(user_id, status, created_at, order_id)` 是否值得维护，以及多个状态合并时的排序代价；不能为每个筛选组合都增加索引。详情页按唯一订单身份读取，明细与快照在同一权威位置取回，不能把源主表和目标明细临时拼接成一份未经验证的详情。

```mermaid
flowchart TD
    U["用户或稳定订单身份"] --> B["逻辑桶 105"]
    B --> R["带代次的路由目录"]
    R -->|迁移前权威| O["shard_41 / orders_03"]
    R -->|迁移后权威| N["shard_105 / orders_03"]
    O -.->|受控复制整组事实| N
```

图 4-13：业务身份映射稳定逻辑桶，改变目录的物理归属而不改变订单号。

控制表同样需要明确 Schema，位置和日志进度不能只存在某个迁移进程的内存中：

```sql
CREATE TABLE bucket_route (
    bucket_id INT PRIMARY KEY,
    owner_shard VARCHAR(64) NOT NULL,
    owner_table_group VARCHAR(64) NOT NULL,
    target_shard VARCHAR(64) NULL,
    target_table_group VARCHAR(64) NULL,
    route_epoch BIGINT NOT NULL,
    migration_state VARCHAR(32) NOT NULL,
    migration_batch VARCHAR(64) NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE migration_progress (
    migration_batch VARCHAR(64) NOT NULL,
    source_shard VARCHAR(64) NOT NULL,
    snapshot_ref VARCHAR(512) NOT NULL,
    captured_position VARCHAR(512) NOT NULL,
    applied_position VARCHAR(512) NOT NULL,
    verified_position VARCHAR(512) NOT NULL,
    PRIMARY KEY (migration_batch, source_shard)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
```

日志位置按工具的具体格式解释，不能将字符串字典序当作日志顺序；多条源流各自验证连续性。目录指出当前归属，完整迁移批次还需保留原位置、阶段转换和屏障证据，避免切换后覆盖目录就丢失恢复输入。

路由目录本身保存当前所有者、目标位置、代次、阶段与迁移批次，进度表另存快照标识、每条源流的位置和校验结果。它是控制事实，不能只存在进程配置中。目录缓存降低查询成本，缓存过期或超时不是广播所有库的许可；旧请求刷新目录后仍需原操作身份与权限校验。

桶目录是控制面位置，业务写还需要每个物理分片内的许可记录。下面本地表与 `orders_03`、幂等结果和 Outbox 处于同一 InnoDB 事务边界；目录用于寻址，本地许可用于拒绝旧写，两者职责不能互换。实例中的 `orders_03` 采用 4.4 节 `orders` 的业务列，并保留稳定 `bucket_id`。

```sql
CREATE TABLE bucket_ownership (
    bucket_id INT PRIMARY KEY,
    route_epoch BIGINT NOT NULL,
    writable BOOLEAN NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
```

本批开始时，源分片 41 的许可为 `(105, 7, true)`；目标分片 105 已建立桶 105 的记录但禁止业务写。复制账号有受限的数据应用权限，不是另一个业务写主。每个实例还可能保存其他桶的许可，关闭桶 105 不影响桶 169 的合法事务。

<a id="order-resharding-practice"></a>
### 4.7.3 全量复制、增量追平与同水位校验

本例采用“源端唯一业务写 + 全量与 CDC + 逐桶切换 + 回滚窗口内反向同步”。以下是本书的协议推导，不是某款工具的默认保证。落地应优先评估成熟迁移工具，但仍要验证它是否覆盖表组、任务和业务副作用。应用层向两库各执行一次 SQL，任何一端超时都可能形成不确定提交，不能用这种无协议双写代替迁移。

**先确定全量与增量衔接。** 对每个源实例取得一致快照及其匹配日志位置 L0，在复制表组时持续保留并捕获后续变更。Debezium MySQL 连接器文档描述了初始一致快照与后续 Binlog 流的衔接；这支持无缺口捕获的工具选择，目标应用、业务完整性和切换协议仍需另行实现。[[14]](#ref-14) 不同实例的 Binlog 位点不能直接比较，批次要记录每条源流自己的已捕获、已应用与已校验水位。

迁移单元包括订单主记录、明细、合同快照、原请求幂等结果、删除或归档事实，以及需要继续执行的事件和任务身份。对于本例，订单聚合每次业务修改都推进版本，目标在事务内应用完整聚合状态；先接收版本 9 的增量、后收到版本 7 的快照时，拒绝旧版本覆盖。同版本内容不同则隔离调查。如果输入只是字段差量，不能直接跳过缺失版本，必须按序应用或补取完整状态。CDC 日志位置回答流是否连续，业务版本回答同一订单是否倒退。

```mermaid
flowchart TD
    L["一致快照与匹配起点 L0"] --> S["目标初始化"]
    L --> C["连续捕获每条源流"]
    C --> A["按事务和业务身份应用"]
    S --> A
    A --> W["固定可比较水位"]
    W --> D["身份、字段、引用和删除校验"]
    D -->|证据齐全| G["准许进入切写准备"]
    D -->|未知差异或日志缺口| H["暂停该批次并恢复输入"]
```

图 4-14：复制完成必须同时具备连续日志和同水位校验，扫描结束不等于可切写。

校验先明确一对一、一对多或多对一映射。拆表导致总行数变化可以合法，但每个源身份都要有可解释去向，不能因目标记录数达到比例就忽略转换拒绝。按桶与主键范围比较身份覆盖、规范化字段、状态版本、金额币种、明细归属、幂等结果和删除事实；总数及金额总和相同只能初筛，误差可能互相抵消。

多表事务按事务边界或确定业务单元应用。主表已复制而快照未到达时，不向线上返回一份缺少合同的详情。完整状态版本可拒绝较旧快照，差量事件缺少中间版本则需等待、补读或重建，不能简单跳到最高版本。相同业务版本内容不同应生成冲突记录，不当作正常重复跳过。

| 差异类型 | 例子 | 推进决定 |
| --- | --- | --- |
| 表示差异 | 明确可逆的单位或编码转换 | 按已批准规则规范化后比较 |
| 正常复制在途 | 目标尚未应用约定源水位 | 等待追平，暂不裁决严格差异 |
| 关键事实差异 | 金额、币种、业务状态或原请求结果不一致 | 停止该范围切流并调查 |
| 解释依赖缺失 | 合同快照、规则版本或删除记录缺失 | 恢复依赖，不能用当前值替代 |
| 日志断档 | 位点早于已保留日志 | 重新取得一致快照，不能跳过区间 |

源端不断变化时，校验必须基于明确一致窗口或可复核水位，不能把两次任意时刻查询当成严格对账。多个源实例各自有水位向量，最大的时间戳或 Binlog 序号不能代表全部源已追平。校验任务保留范围、转换版本、输入与目标身份，差异修正沿原任务身份执行并在修正后重新比对。

把本批百万历史订单走一遍，正常时间线如下。表中阶段而非具体时长用于解释正确性，实际耗时由扫描预算、持续写入和目标应用能力决定。

| 阶段 | 桶 105 正在发生什么 | 必须留下的证据 |
| --- | --- | --- |
| 取基线 | 获取源分片一致快照与匹配起点 L0 | 快照身份、源日志位置、输入表组清单 |
| 全量复制 | 按主键范围搬迁该桶历史数据，源端继续写 | 批次检查点、未决差异与日志保留范围 |
| 并发付款 | 订单从待支付 v1 推进为已支付 v2 | 原业务身份、源提交位置与确定新版本 |
| 应用增量 | 目标应用 v2，晚到的全量 v1 不覆盖它 | 完整事务应用与版本冲突记录 |
| 关闭源写后追平 | 目标到达最终水位 W，校验该桶相关事实 | W、目标已应用水位与同截点校验结果 |
| 准备切写 | 目标数据可接管，业务许可尚未开放 | 幂等结果、快照、事件和任务接管证据 |

全量阶段只扫描桶内数据不意味着可以忽略源实例的完整日志顺序。捕获端按工具协议读取源流，应用端按桶筛选并保持所需事务关系；同一事务涉及多个迁移范围时，先定义一致单元与切换批次，不能将事务任意拆开后宣称原保证不变。分片其他桶的后续日志仍可产生，最终 W 是覆盖桶 105 全部旧业务提交的可靠源水位。

### 4.7.4 切写屏障：排空旧事务并交接所有权

**沿着桶 105 走完切写。** 假定其源代次为 7，目录记录目标位置与迁移批次。在源实例和目标实例分别保存桶所有权行，目标初始为禁止业务写。所有权检查应由所有写入必经的受控入口强制执行，旧服务、支付回调、关单任务、人工修复与 Outbox 投递状态更新都包含在内；仅依靠新 SDK 的自觉检查不构成隔离。

| 阶段 | 权威业务写者 | 推进所需证据 | 中断后的恢复动作 |
| --- | --- | --- | --- |
| 复制与追平 | 源，代次 7 | 快照完成，增量连续，相关表组覆盖 | 保留源服务，按检查点恢复复制 |
| 影子读与校验 | 源，代次 7 | 同水位字段对比、真实查询与延迟达标 | 停止扩大灰度，修复目标 |
| 关闭源写 | 暂无新业务写；排空源在途事务 | 源已持久禁止写，最后提交水位 W 已记录 | 保持目标关闭，由协调者恢复或取消切换 |
| 目标准备 | 无 | 目标应用至 W，幂等结果和引用完整 | 不满足条件就不开放目标 |
| 目标服务 | 目标，代次 8 | 目标授权、目录发布完成，旧代次被拒绝 | 进入反向追平与受控回切 |
| 回滚窗口结束 | 目标，代次 8 或更新 | 对账通过，无旧入口，恢复依赖可退出 | 按批次撤销旧权限并清理 |

一种可评审的写屏障是：业务事务先对本地桶所有权行做 `SELECT ... FOR SHARE`，验证 `writable=true` 和请求代次，再修改同桶订单并提交；切换者对同一行取得排他锁并关闭写入。InnoDB 的共享锁会保持到事务结束，排他更新需要等待冲突锁释放。[[7]](#ref-7) 由此，已进入的源写先结束，后来的源写读到关闭状态并被拒绝。该锁不应在每次业务写中升级为排他锁，否则会引入额外串行与死锁；锁等待和切换耗时仍需压测。

这里的保证依赖所有写都执行同一屏障。绕过受控入口直连数据库的旧脚本需要撤权或改造，异步任务不能成为例外。源关闭后，由迁移协调者固定一个覆盖关闭前全部业务提交的源日志水位 W；共享源实例上其他桶仍可写，但桶 105 不再有合法业务写。目标应用到 W 并完成必要校验后，才安装代次 8、发布目标路由并开放目标。全过程可能暂时没有业务写者，但不能同时存在两个业务写者。

协调者的阶段记录必须持久化并通过条件更新推进；控制权交接要拒绝旧协调者继续执行。源关闭后失联，目标不能凭超时自行升主；目标已开始服务后，也不能由另一个执行器直接重开源。各阶段重试先查实际屏障、日志和代次，再决定继续还是受控恢复。客户端在短暂拒绝期间使用原请求号退避重试，超过预算返回可查询的处理中状态。“不停机”表示业务持续可用的迁移目标，仍需公开短暂排队与重试边界。

以下是受控入口使用的 MySQL 8.4 事务模板，参数由驱动绑定，条件判断与回滚由应用或存储过程执行。所有步骤使用同一连接，检查许可后不能提前提交再修改订单。

```sql
START TRANSACTION;
SELECT route_epoch, writable
FROM bucket_ownership
WHERE bucket_id = :bucket_id
FOR SHARE;
-- 缺行、writable=false 或 route_epoch != request_epoch：ROLLBACK，返回 ROUTE_STALE。
-- bucket_id 由可信路由和订单归属确定，不能接受任意调用方桶号。
UPDATE orders_03
SET status = 'PAID', version = version + 1
WHERE order_id = :order_id AND bucket_id = :bucket_id
  AND status = 'CREATED' AND version = :expected_version;
-- 应用核验支付事实与影响行数；零行区分已执行、版本竞争和非法状态。
-- 必要的原请求结果、审计及 Outbox 与订单修改共同保存。
COMMIT;
```

切换者在源分片对同一许可行取得排他锁，验证当前代次与持久迁移阶段后关闸。若超时、死锁或提交未知，先回滚或查证原阶段，不能绕过许可推进目标。

```sql
START TRANSACTION;
SELECT route_epoch, writable FROM bucket_ownership
WHERE bucket_id = 105 FOR UPDATE;
-- 要求行存在、route_epoch=7 且协调者仍有该阶段推进权。
UPDATE bucket_ownership SET writable = false
WHERE bucket_id = 105 AND route_epoch = 7 AND writable = true;
-- 首次关闸要求命中1行；重试先查证许可和已提交的阶段记录。
COMMIT;
```

共享锁允许同桶不同订单并发执行，关闸的排他锁等待已有共享锁释放。支付先得共享锁，就先提交、被最终水位覆盖；关闸先得排他锁，后来的支付等锁后读到禁止写并回滚。这些锁保持到事务结束，锁定读不能换成旧快照普通读；机制依据 MySQL 锁定读文档，整体交接协议为本案例推导。[[7]](#ref-7)

```mermaid
sequenceDiagram
    participant W as 旧服务或后台任务
    participant O as 源 MySQL 分片 41
    participant C as 迁移协调者
    participant N as 目标 MySQL 分片 105
    W->>O: 共享锁许可，epoch 7，执行业务事务
    C->>O: 排他锁关桶 105 的写入许可
    O-->>C: 等待在途提交，关闸完成
    C->>N: 等待应用最终水位 W 并核验
    W->>O: 旧路由再次写 epoch 7
    O-->>W: 禁止业务写，要求刷新路由
    C->>N: 安装 epoch 8 并授权目标写
    C-->>W: 发布已确认的目标路由
    W->>N: 原请求号重试，由原幂等结果裁决
```

图 4-15：源事务先排空、目标再追平并获权，允许短暂无写主，不允许双写主。

目标完整应用 W、必要校验通过且源端关闸已确认后，协调者才在目标授权 epoch 8，再发布对应路由。以下模板假定目标许可初始为 `(105,7,false)`，并且协调者仍持有本批持久阶段的推进权：

```sql
-- 在目标分片105执行；前置证据不满足时不得开启事务授予业务写权。
START TRANSACTION;
SELECT route_epoch, writable FROM bucket_ownership
WHERE bucket_id = 105 FOR UPDATE;
UPDATE bucket_ownership SET route_epoch = 8, writable = true
WHERE bucket_id = 105 AND route_epoch = 7 AND writable = false;
-- 要求命中1行；确认本事务提交后，再条件发布控制面路由。
COMMIT;

-- 在控制面执行；不与前面的目标本地事务伪装为一个跨库事务。
UPDATE bucket_route
SET owner_shard = 'shard_105', owner_table_group = 'orders_03',
    route_epoch = 8, migration_state = 'TARGET_SERVING'
WHERE bucket_id = 105 AND owner_shard = 'shard_41' AND route_epoch = 7;
-- 未命中或提交未知，重读阶段、目标许可和目录后恢复，不重开源端。
```

本地许可与控制面目录之间没有天然原子提交。源端已经关闭是安全前提，阶段记录与单调代次约束重复执行；目标授权后路由尚未发布，客户端可以暂时等待或重取目录，但旧端不能因此恢复写入。回滚前先屏蔽目标并追平，旧协调者不能凭过期阶段把已经交回 epoch 9 的桶再次开放为 epoch 8。

许可表不会自动拦住任意直连 SQL。业务账号应仅通过封装完整事务的存储过程、统一写代理，或独占写权限的受控服务修改业务表；旧服务、回调、关单、人工修正与发布器都接入该协议，不能兼容的直写入口先退出。复制与反向恢复使用独立受限身份，复制记录不触发新的业务副作用。后台任务刷新路由后重读订单状态，不沿用迁移前缓存的待支付状态取消已付款订单。

新单 O 在源事务提交成功但响应丢失，随后桶切到目标：它的订单和幂等结果已经属于 W 的覆盖范围。客户端刷新路由后仍以原请求号查询，目标返回同一个订单。若未迁移幂等结果，两边各自的本地唯一键无法阻止跨库再创一单。订单号、事件号和任务操作号保持稳定；源任务不再投递业务副作用，目标接管未完成记录，已发送但未确认的事件仍可能重发，下游继续按稳定事件号去重。迁移副本不能被当成一次新的发券或扣款命令。

### 4.7.5 分桶灰度、反向同步与五分钟回滚

灰度单位是完成整组数据交接的桶，不是同一桶内随机百分比的写请求。先选择低风险桶，依次验证复制、查询、切写与反向恢复，再增加每批桶数；桶 169 仍由旧分片 41 服务，不必与桶 105 一起停写。影子读阶段源端仍是权威，目标不足以满足写后读要求时回源；正式切写后统一从新权威取得当前订单，不能无条件双读再拼接重复记录。

**切写后的回滚，是另一次数据迁移。** 在开放目标写之前，就建立目标日志的反向捕获起点，并准备源端受控复制身份；它只应用恢复数据，不获得源业务写权限。正反向同步用来源标记、过滤规则和检查点防止循环。回滚窗口内限制旧模型无法表示的新状态或字段，保留旧实例承载全量业务的容量；否则源端虽然存在，也不具备无损接管能力。

例如目标已经新增或更新 100 万条记录，发现路由转换错误，不能立即把目录改回源。先关闭目标业务写、排空在途并记录目标最终水位 R，确认反向流应用至 R，再核对相关订单、幂等和任务结果；最后以更高代次 9 开放源，拒绝目标的旧代次写。代次递增表达新的所有权授予，不因回滚退回 7。若源不可用、反向日志缺失或模型不兼容，则保持受影响写入受控，转入修复流程，不能用旧数据强行完成所谓回滚。

用一组假设预算检验“5 分钟”：检测与决策 30 秒、关闭目标并排空 10 秒、最终反向追平与校验 180 秒、路由生效及验证 40 秒，合计 260 秒，余量 40 秒。若积压仍为 100 万条，以假设可持续应用 1 万条/秒估算，单纯重放就约需 100 秒；这里的吞吐只是预算输入，必须在旧端业务、副本和校验并存时测量。反向追平估算超预算，应提前暂停扩量；不能把演练中过小的写入量外推为任何故障下都能恢复。

成熟工具可以帮助落实这些阶段。例如 Vitess v22 的 Resharding 指南展示了 VDiff、先切非主读、再切写与主读的流程；可借它检查是否遗漏验证和分阶段切流，不能据此认定本例自建目录具备同等保证。[[15]](#ref-15)

回切同样逐桶执行：源与目标都有数据并不意味着两个方向都能随时业务写。先停目标、记录其最终水位 R、反向应用与核对，再以新代次 9 交回原分片。回滚观察窗口内，原分片 41 必须同时承受仍驻留桶、已回切桶以及反向复制负载；只按扩容后平均每片负载保留容量，不足以兑现五分钟目标。

### 4.7.6 故障演练与旧副本退出

**把热点与故障做成可执行演练。** 单用户占据一个桶大部分负载时，搬桶可以隔离邻居，却不能把该用户的负载拆开。可以先将重桶放入专属实例；仍然超限时，再评估按时间段或用户子桶分散。后一选择会使用户列表访问多个位置，需要并发限制与统一排序归并，旧订单定位也要保留历史规则，因此应作为新的路由契约演进单独上线，避免与本次扩容同时改变过多变量。

| 演练输入或故障 | 执行动作 | 必须观察到的结果 |
| --- | --- | --- |
| 多单具有相同创建时间 | 连续翻页并在中间搬桶 | 相同排序键不重复、不遗漏；游标经目录访问当前完整副本 |
| 快照 v7 晚于完整状态 v9 到达 | 颠倒两次投影顺序 | 保持 v9；同版本不同内容生成差异记录 |
| 全量期间取消或归档订单 | 回放删除标记及相关状态 | 目标不复活订单，历史定位仍可解释 |
| 源事务提交后响应丢失 | 切桶后携原请求号重试 | 返回原订单及原结果，不产生第二张订单 |
| 暂停一个持旧路由的关单进程 | 目标开放后恢复进程 | 源写被屏障拒绝，刷新路由后仍由业务条件裁决 |
| 源关闭后协调者重启 | 从持久阶段恢复 | 目标证据不足时保持关闭，不出现双写者 |
| 目标开放后关闭反向同步 | 持续写入并计算恢复预算 | 触发停止扩量，报告尚未具备直接回切条件 |
| 切写后新增一批订单再回滚 | 排空目标、反向追平、代次 9 接管 | 新增订单和幂等结果都保留，无重复业务副作用 |
| 复制压满磁盘或拉高在线 P99 | 限速并暂停当前批次 | 源业务仍可服务，日志保留足以支持后续恢复 |

这些是需要执行并保存证据的演练项目，不代表已经在本书环境完成生产规模实验。校验在同水位下按桶和主键范围比对身份集合、金额及币种、状态与版本、明细和快照引用、幂等结果、删除事实；总数与金额总和相同只能作为初筛。字段差异、重复副作用或所有权分叉不能被正常复制延迟的阈值掩盖。

旧数据清理按已迁移桶逐批执行。桶 105 在新侧稳定、同水位校验通过、回滚观察期结束、所有旧入口退出且恢复证据可用后，才删除源端该桶的旧副本。原分片 41 仍保存桶 169，不能因此删除整个旧实例、撤销其他桶的合法权限或停止它们所需的日志与备份。先收回已迁移桶的旧业务资格，再按可验证范围清理，防止僵尸任务复活。

| 退出对象 | 放行条件 | 清理后的恢复依据 |
| --- | --- | --- |
| 桶 105 的旧订单表组行 | 已切写、对账通过、回滚窗口结束 | 新权威及可验证备份 |
| 原请求结果、事件和任务证据 | 重试、重投、执行接管与查询合同仍满足 | 新侧稳定身份与必要归档索引 |
| 本批正向和反向流 | 不再承担回滚，其他桶的流不受影响 | 源与目标位点、校验和批次审计 |
| 旧结构与解析器 | 旧读写者及历史查询已经退出或可恢复 | 版本化快照、字典与合规保留凭证 |

迁移治理还需记录扫描速率、源 IO 与锁等待、目标应用延迟、日志保留空间、在线 P99 和业务写成功率。复制吞吐必须高于持续变更才能追平；源负载越界、日志将断档、关键差异不明或反向恢复超预算时暂停扩量。先保护线上和恢复证据，再处理当前批次，不能为完成“128 片上线”继续扩大风险。

本案例验收是订单身份、合同内容、业务状态、已执行请求及副作用都连续，正常查询与写入达标，并在约定故障下实际完成一次回切演练。检查清单包括每桶唯一业务写者、所有入口共用屏障、每条源流的水位、关键字段及删除对账、原操作身份与执行代次不回退、以及分桶删除不伤及驻留数据。上述演练是待实施验证的项目，本文没有声称已经完成二十亿行生产迁移。

## 4.8 参考资料

1. <a id="ref-1"></a> E. F. Codd，*A Relational Model of Data for Large Shared Data Banks*，CACM，1970，[IBM Research 原始论文记录与摘要](https://research.ibm.com/publications/a-relational-model-of-data-for-large-shared-data-banks)（核验日期：2026-12-28；支撑逻辑关系、冗余与数据表示独立性的理论背景；五个业务案例为本书推导）。

2. <a id="ref-2"></a> Apache Software Foundation, *Apache Kafka Documentation 4.0*, “Design” and “Producer Configs”, [原始资料](https://kafka.apache.org/40/design/design/)；[原始资料](https://kafka.apache.org/40/configuration/producer-configs/)。

3. <a id="ref-3"></a> Oracle，*MySQL 8.4 Reference Manual*，“CHECK Constraints”，[行级检查表达式与适用限制](https://dev.mysql.com/doc/refman/8.4/en/create-table-check-constraints.html)（核验日期：2026-12-28；适用 MySQL 8.4；跨表与远端不变量由本文事务协议另行解释）。

4. <a id="ref-4"></a> Oracle，*MySQL 8.4 Reference Manual*，“The JSON Data Type”，[JSON 类型、属性访问与索引边界](https://dev.mysql.com/doc/refman/8.4/en/json.html)（核验日期：2026-12-28；适用 MySQL 8.4；类型与索引机制不等于业务语义校验）。

5. <a id="ref-5"></a> JSON Schema Organization，*JSON Schema Draft 2020-12*，[结构与验证词汇](https://json-schema.org/draft/2020-12/json-schema-validation)（核验日期：2026-12-28；采用 Draft 2020-12 验证文档；支撑字段结构约束，不替代业务不变量）。

6. <a id="ref-6"></a> OpenAPI Initiative, *OpenAPI Specification 3.1.0*, [原始资料](https://spec.openapis.org/oas/v3.1.0.html)（核验日期：2026-12-09；3.1.0固定版；响应对象与状态码定义）.

7. <a id="ref-7"></a> Oracle，*MySQL 8.4 Reference Manual*，“Locking Reads”，[共享锁与排他锁的事务边界](https://dev.mysql.com/doc/refman/8.4/en/innodb-locking-reads.html)（核验日期：2026-12-28；适用 MySQL 8.4；写屏障方案为本书基于锁语义的场景推导）。

8. <a id="ref-8"></a> Oracle, *MySQL 8.4 Reference Manual*, “How to Minimize and Handle Deadlocks”, [原始资料](https://dev.mysql.com/doc/refman/8.4/en/innodb-deadlocks-handling.html)（核验日期：2026-12-09；按[Oracle 官方同版手册](https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/innodb-deadlocks-handling.html)核对）。

9. <a id="ref-9"></a> [Oracle，MySQL 8.4 Reference Manual，Transaction Isolation Levels](https://dev.mysql.com/doc/refman/8.4/en/innodb-transaction-isolation-levels.html)（核验日期：2026-12-09；按[Oracle 官方同版手册](https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/innodb-transaction-isolation-levels.html)核对）。

10. <a id="ref-10"></a> Oracle，*MySQL 8.4 Reference Manual*，“Multiple-Column Indexes”，[多列索引与最左前缀](https://dev.mysql.com/doc/refman/8.4/en/multiple-column-indexes.html)（核验日期：2026-12-28；适用 MySQL 8.4；支撑索引机制，不提供本例容量与延迟保证）。

11. <a id="ref-11"></a> Amazon Web Services，*Amazon Builders’ Library*，“Making retries safe with idempotent APIs”，[稳定请求标识、原子记录与同键异参](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/)（核验日期：2026-12-28；支撑幂等意图与重试语义，本例拒绝持久化与表结构为场景推导）。

12. <a id="ref-12"></a> Oracle，*MySQL 8.4 Reference Manual*，“InnoDB Error Handling”，[重复键、死锁与事务回滚范围](https://dev.mysql.com/doc/refman/8.4/en/innodb-error-handling.html)（核验日期：2026-12-28；适用 MySQL 8.4；支撑显式结束事务与错误分类处理）。

13. <a id="ref-13"></a> Amazon Web Services，*AWS Prescriptive Guidance*，“Transactional outbox pattern”，[业务事务与事件发布的双写窗口](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html)（核验日期：2026-12-28；支撑业务修改与 Outbox 同事务及重复消费处理，本文表结构与完成回执为场景推导）。

14. <a id="ref-14"></a> Debezium，*Debezium 3.8 Documentation*，“Debezium connector for MySQL”，[初始快照与 Binlog 捕获](https://debezium.io/documentation/reference/3.8/connectors/mysql.html)（核验日期：2026-12-28；适用 3.8 文档；支撑快照与增量衔接，不代表目标应用及业务切换已实现）。

15. <a id="ref-15"></a> Vitess，*Vitess v22.0 Documentation*，“Resharding”，[分片迁移校验与分阶段切流](https://vitess.io/docs/archive/22.0/user-guides/configuration-advanced/resharding/)（核验日期：2026-12-28；采用 v22 归档版本说明迁移流程，不作为当前版本或自建协议的功能保证）。
