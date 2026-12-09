# AI 书稿：第 23–25 章图片来源清单

本清单覆盖 `src/images/deepseek-superagent/`、`src/images/dsh/`、`src/images/agent-open-source-components/` 的全部文件。章节正文为图文解释与技术证据的事实源；本清单只维护图片来源、发布许可和文件对应关系，不加入读者目录。

## 来源与公开许可

- 2026-12-08，作者明确确认：以上三组图片均为本人或本人授权的 AI 自绘，并允许随书公开；没有待确认的转载或截图。此记录是来源与发布许可依据，不推导额外的第三方许可。
- 类别统一为“自绘（作者本人或其授权 AI）”。SVG 文件本身是可编辑源；PNG 文件保留为作者确认的原始位图，目前仓库未附每张位图的可编辑工程或生成提示词，不虚构 SVG/Mermaid 源。
- 技术依据来自相应章节的源码、文档与媒体引用；自绘身份不提高技术证据等级。第 23 章固定提交为 `6337fc8`，第 24 章为 `ce7073d`；第 25 章保留 2026-11-11/12 HEAD 快照的限制。
- 本轮只调整图号、替代文字与文字引用，未改写图像内容，未重新验证图中技术判断。
- 配套 SVG 源用于编辑已展示的 PNG，保留两者以维护源文件与展示文件的对应关系；不把配套源计为第二张正文图。

## 文件清单

| 文件（源或原始位图） | 章 / 当前图号 | 描述（技术依据见对应章节正文与引用） | 来源 / 许可 | 首次入库提交 | SHA-256 |
| --- | --- | --- | --- | --- | --- |
| [dsh-superagent-architecture.png](src/images/deepseek-superagent/dsh-superagent-architecture.png) | 23 / 23-1 | Super-agent bundle 运行在 DSH 宿主中：Engine 组织事件与 Ticket，Router 和 Worker 使用 DSH Session 能力。图中省略部分反馈与恢复路径 | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `de692bb853e738c0fef7865e22327b26800623ab6a61bc04f52beb4c3b9a6cdb` |
| [dsh-superagent-architecture.svg](src/images/deepseek-superagent/dsh-superagent-architecture.svg) | 23 / 23-1（配套 SVG 源） | Super-agent bundle 运行在 DSH 宿主中：Engine 组织事件与 Ticket，Router 和 Worker 使用 DSH Session 能力。图中省略部分反馈与恢复路径 | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `7d1d6c52fdc3af955cff5742f54f2035a4a6940e44fc804cd89b6e57fa0e7556` |
| [fig-1-1.png](src/images/deepseek-superagent/fig-1-1.png) | 23 / 23-2 | 设计文章与原型实现的对应关系（绿色为已实现，黄色为部分近似，红色为未实现） | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `52bb15ca699a64be7b14351ed1daf251fe93952d4a542e0812f4aa8dea207184` |
| [fig-2-1.png](src/images/deepseek-superagent/fig-2-1.png) | 23 / 23-3 | 双层架构的信息流：主 Session 只路由与回话，执行器只干活并向 Engine 汇报 | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `8594d5e4963993092c7a1da71e6dfa095e7528b2782a2ea0808942a33c0d0ddf` |
| [fig-2-2.png](src/images/deepseek-superagent/fig-2-2.png) | 23 / 23-4 | 原型的组件关系：核心无 I/O，副作用全部经 Effects 出站 | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `9c71b059950acca7b6a5fd0e8d07f74cc1f325ab5b9ae1b5b106caaaa3abbb9b` |
| [fig-2-3.png](src/images/deepseek-superagent/fig-2-3.png) | 23 / 23-5 | 事件进入系统后的两级过滤与订阅直通 | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `fa8edacb16b1a5c17910ab68d22e48b6e3c7148ee42af84ce2682ce3a35015de` |
| [fig-2-4.png](src/images/deepseek-superagent/fig-2-4.png) | 23 / 23-6 | 文章设想与原型现状的差距 | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `67578b8ca1e43a44df0528a78cdb5b751eea9020fa42be2740efe24ea16e4e9c` |
| [fig-3-1.png](src/images/deepseek-superagent/fig-3-1.png) | 23 / 23-7 | 领域数据流（对应 docs/001-domain.md） | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `a34204c8d2b2868ed2fead70128a2a2d0173d8865341875f6ff6183b3826f366` |
| [fig-3-2.png](src/images/deepseek-superagent/fig-3-2.png) | 23 / 23-8 | Trigger、Thread 与去向记录（字段取自 src/core/model.ts） | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `d383a61331292cb25a1715daeaa142de8f2eb4f14828b74bd54af6b7a8706549` |
| [fig-3-3.png](src/images/deepseek-superagent/fig-3-3.png) | 23 / 23-9 | 核心对象关系：Eval 产生 Decision，Decision 产生 Mandate，Mandate 授权 Ticket | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `3eac30f0b1d0b3731b9b7b46d220c685a3ad7d9b6fe828c279a1955e94e74cd2` |
| [fig-3-4.png](src/images/deepseek-superagent/fig-3-4.png) | 23 / 23-10 | Ticket 及其附属对象 | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `7a799231adf899048d1e55687eb639d84e585df7bd1c2a035ea5db23b40ff673` |
| [fig-3-5.png](src/images/deepseek-superagent/fig-3-5.png) | 23 / 23-11 | Ticket 阶段状态机（含恢复路径） | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `7b7febfd5e92d13df4898462cfd92dfd169f596509d6b2a4ad2aa5ddf65e4010` |
| [fig-3-6.png](src/images/deepseek-superagent/fig-3-6.png) | 23 / 23-12 | 命令、事务、effect 队列与出站处理器 | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `3950722004ad36f36e0a2dff3149254f853cd3d6e8db9c819299bc8a01b1a2f8` |
| [fig-4-1.png](src/images/deepseek-superagent/fig-4-1.png) | 23 / 23-13 | 启动时序：先开 HTTP 路由再做 setup，通过后才启动后台循环 | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `f6f2678b5d5451fa701180c7bcb023474e2852dc0c4c5ee317c27322d296dee7` |
| [fig-4-2.png](src/images/deepseek-superagent/fig-4-2.png) | 23 / 23-14 | 配置的四个层次及各设置块 | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `d64cbeaddb03fbf676af12dded0e7d7665721536cb2d20c2451b5dcf3b25dbde` |
| [fig-4-3.png](src/images/deepseek-superagent/fig-4-3.png) | 23 / 23-15 | Setup 的检查与环境写入顺序 | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `561f671eb5dab352bdd83fdcf2e903f867d04c01d313ef5fdfb0daae500d377b` |
| [fig-4-4.png](src/images/deepseek-superagent/fig-4-4.png) | 23 / 23-16 | 两类 Session 的装配 | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `ac6a53040b76e839203ad3ebce850658a51f03a90b673dd25a9889cbd7cb5e66` |
| [fig-4-5.png](src/images/deepseek-superagent/fig-4-5.png) | 23 / 23-17 | 启动时对中断 Assignment 的恢复 | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `ab1424bd26508f1bbf053e8c500ca19082a9493b6106277ab4677f82f42bb8c7` |
| [fig-4-6.png](src/images/deepseek-superagent/fig-4-6.png) | 23 / 23-18 | 服务脚本、退出码与每小时检查 | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `0dbd6339b1dbfd9bbc1d5d7bd8a0b82368fc0e657fe21c6d8ab06a8e9974fa63` |
| [fig-5-1.png](src/images/deepseek-superagent/fig-5-1.png) | 23 / 23-19 | 一次显式请求的端到端时序 | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `5dd2890d09b6aa8429080b93fcd4938b944459f7548bf53c467152374a072500` |
| [fig-5-2.png](src/images/deepseek-superagent/fig-5-2.png) | 23 / 23-20 | Trigger 进入系统的完整判定 | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `54f6bb33aa67b9bf1473e7102b88c54f83de3174248695152af23cd27db967ae` |
| [fig-5-3.png](src/images/deepseek-superagent/fig-5-3.png) | 23 / 23-21 | Eval 的批处理、候选送达与决定 | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `8626b90cb8f4ab8cc487614c51d0f125abba175c6c99581587ac60d866e5eabd` |
| [fig-5-4.png](src/images/deepseek-superagent/fig-5-4.png) | 23 / 23-22 | 一个 Assignment 的启动 | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `a9e56f3fa57813834602500e49e6a53d70a41156621bbd6961bd0ee757c52510` |
| [fig-5-5.png](src/images/deepseek-superagent/fig-5-5.png) | 23 / 23-23 | 执行器的汇报与主 Session 的交付 | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `5e777ab6ea1ec2135de6b2ace07a2ecf8bc0f33795ec96f5a9f21d137f8a19ca` |
| [fig-5-6.png](src/images/deepseek-superagent/fig-5-6.png) | 23 / 23-24 | 人类跟进消息的归属与恢复 | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `3bf105dbd2fc4a338129e211a923699f0ac8a4fa50ebe490f8a490631c277454` |
| [fig-5-7.png](src/images/deepseek-superagent/fig-5-7.png) | 23 / 23-25 | 工单结束的几条路径 | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `68864a31b38d9401369250166ac995c608518ccadb07a63ce09de3584dadd107` |
| [fig-5-8.png](src/images/deepseek-superagent/fig-5-8.png) | 23 / 23-26 | 槽位分配规则 | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `70648be530c34b1926707457904a9ba70770c3a967dd9ef9540872c2b8eb2159` |
| [fig-6-1.png](src/images/deepseek-superagent/fig-6-1.png) | 23 / 23-27 | 信任边界：大部分强约束在主机层，执行层只有“默认值” | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `ced35a5f6cc375b3bdd3794c6ee3b2bfe16f78e114809b5487732202d3120fa5` |
| [fig-6-2.png](src/images/deepseek-superagent/fig-6-2.png) | 23 / 23-28 | Gate 的判定树（对应 src/policy.ts:191-211） | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `325e9105a2847c4ccab417bf3b356bb67e27642f0e42f8485c7416f072402d02` |
| [fig-6-3.png](src/images/deepseek-superagent/fig-6-3.png) | 23 / 23-29 | Mandate 的三种变更与校验 | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `8cbc057baa0003d82767edb371a021d9f2cbb00dde31abd3d9c9d179e36a61eb` |
| [fig-6-4.png](src/images/deepseek-superagent/fig-6-4.png) | 23 / 23-30 | 模型调用在主机侧经过的四道校验 | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `1c9884f64c9fe30b4e892d38364994ff1256dd706ed1c880070d7c0a3c169824` |
| [fig-6-5.png](src/images/deepseek-superagent/fig-6-5.png) | 23 / 23-31 | 执行层的三层：进程层无隔离，护栏是默认值，身份与权限才是上限 | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `c749007c0b6315f5c7dc731a020fcc2b444803a79364a417157e02386a4e28e4` |
| [fig-7-1.png](src/images/deepseek-superagent/fig-7-1.png) | 23 / 23-32 | 故障类别与对应的恢复机制 | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `2898186a77b0a92cb1ff0d972b9ea71eaf76428f2e1338be66a604ca6c6eef9c` |
| [fig-8-1.png](src/images/deepseek-superagent/fig-8-1.png) | 23 / 23-33 | 四个对象在“治理与调度、运行时、执行隔离”三层中的位置 | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `8eeaa26aa6d6a1bfd28f98863e24cc3e67ef8eebae4de2c1bc9c7c0b4c66816a` |
| [fig-8-2.png](src/images/deepseek-superagent/fig-8-2.png) | 23 / 23-34 | 四种形态：前端共享型、循环加云端触发型、网关加记忆型、事件加授权型 | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `d8aa305f36fba26f61b995569f18ad2fd3e951655a6fc866fcd2fcb707212566` |
| [fig-8-3.png](src/images/deepseek-superagent/fig-8-3.png) | 23 / 23-35 | 会话与任务的组织对象 | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `307f93ee5f8204f7139d74c449c4ecef18994a9e29c922a158587ec4d38de38a` |
| [fig-8-4.png](src/images/deepseek-superagent/fig-8-4.png) | 23 / 23-36 | 触发到会话的路径：只有 dsh-superagent 在触发处设置了独立的授权判断 | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `17cee5dbe9dc2e4990cd1cf5b65bf518b85dbd61d647fa6d279f65a5ae1a959f` |
| [fig-8-5.png](src/images/deepseek-superagent/fig-8-5.png) | 23 / 23-37 | 三种委派范式：并发的创造者分别是模型、工具调用与宿主 | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `70aed5e639c85773610c4b81f676afa03fadd5bd280b3985e2d4325c6106c3e7` |
| [fig-8-6.png](src/images/deepseek-superagent/fig-8-6.png) | 23 / 23-38 | 四个对象在“动作级”与“请求级”两轴上的重心（定性） | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `8e8f605f4c78bc54f6651cd8ed9ea572148979f41b4441ab8632f9510da1dda0` |
| [fig-8-7.png](src/images/deepseek-superagent/fig-8-7.png) | 23 / 23-39 | 重启与恢复语义的对比 | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `69d2321017a0d45c51db3ef68c76b6ef735206c656a60c69104ae4fe6623642e` |
| [fig-8-8.png](src/images/deepseek-superagent/fig-8-8.png) | 23 / 23-40 | 记忆、技能与上下文机制 | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `2513e762e6a4faa2910050dd1b8a60b32d596891b0ee51192b7213f67d3884c9` |
| [fig-9-1.png](src/images/deepseek-superagent/fig-9-1.png) | 23 / 23-41 | 建议的落地路线：先隔离，再窄起步，复盘后放权 | 自绘；作者确认可随书公开（2026-12-08） | `8053fe60` | `8ade9bfbe1a903b943214838447a5e457c49c2c9162d41952ea02d2265dd7326` |
| [fig-1-1.png](src/images/dsh/fig-1-1.png) | 24 / 24-1 | Harness 在 Agent 中的位置：模型之外的循环、工具、上下文、会话、权限都属于 Harness | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `b442bdf036a6964ee69f963374ab4f604a059483bd15ec9f50b493c69a5d3b4d` |
| [fig-1-2.png](src/images/dsh/fig-1-2.png) | 24 / 24-2 | 证据来源与使用规则 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `d75b816b66d238279ebd2e9c2b7d801b2eedd7a4c40fcbff9003bf014adfefab` |
| [fig-1-3.png](src/images/dsh/fig-1-3.png) | 24 / 24-3 | DSH 总览：各组成部分及其成熟度（绿色为稳定核心，黄色为可用但有明显限制，红色为实验或缺位） | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `4169996eaee08765f615f74e49db97efc8647e2c5651f880059e97d9be3fdd5c` |
| [fig-1-4.png](src/images/dsh/fig-1-4.png) | 24 / 24-4 | DSH 与 Super-agent 的层次关系：Super-agent bundle 运行在 DSH 宿主中 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `746e8e777e0c4104b961228b1ddbecb6212e098bef86e7e97bbfbaa6cf6cb595` |
| [fig-1-5.png](src/images/dsh/fig-1-5.png) | 24 / 24-5 | 容易混淆的三组概念：profile/bundle/preset、scope/isolate、turn/step/round | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `ef6e070caa8c2c0fe9abfa15df29ea9ee3d491ff360a839932267a5e9b5f574f` |
| [fig-10-1.png](src/images/dsh/fig-10-1.png) | 24 / 24-55 | 六个 Harness 在“核心可替换性”与“开箱功能”两个维度上的定性位置（非量化） | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `3e7ba1958a97e7c02e2f0bebf2ed04f4603fb220d614ac42055c36073190e8ac` |
| [fig-10-2.png](src/images/dsh/fig-10-2.png) | 24 / 24-56 | 六个对象的形态与主要入口 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `9378d172a9dcf5995d328a3f0829a6f834a2f67718315025cc68e23ae2f3d18a` |
| [fig-10-3.png](src/images/dsh/fig-10-3.png) | 24 / 24-57 | 扩展点的位置：在固定循环外围挂钩子，还是循环本身也可替换 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `28aa8a142ee12ea1b37e0e96800f181f3582567b05ae1f244fd3db5a853fe6a0` |
| [fig-10-4.png](src/images/dsh/fig-10-4.png) | 24 / 24-58 | 会话持久化的严格程度对比（定性） | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `b7a92109f2fb887c237f2f8854d699cebfd91d770e8d7ef8190ea14bf0a9bb2f` |
| [fig-10-5.png](src/images/dsh/fig-10-5.png) | 24 / 24-59 | 动作级隔离强度的定性示意（非量化评分） | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `d623c02e1a30a775ba45365756dc5c8e0cbd991cff02a9a0e4960c0e923e283d` |
| [fig-10-6.png](src/images/dsh/fig-10-6.png) | 24 / 24-60 | 委派范式对比：谁可以创建子代理、子代理能否续接、能否委派给外部产品 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `fbc33f40fbe258989860de18a0ea4ef8efe856b52c56939c72725b8502eb3043` |
| [fig-10-7.png](src/images/dsh/fig-10-7.png) | 24 / 24-61 | 选型决策树 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `46a540579b7c4fc8a1aaea588b6e1cc325f94dca25e96c75e48a9f70b179ba73` |
| [fig-11-1.png](src/images/dsh/fig-11-1.png) | 24 / 24-62 | 三类局限：成熟度、安全与行为质量 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `9240dd9cf2aaa2053824869d0eece569435d0942909c981c1bec654adfbe9e15` |
| [fig-11-2.png](src/images/dsh/fig-11-2.png) | 24 / 24-63 | 五个开放问题 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `2c3f0e31bb453d6add531e09cd09d492771503da22f2e853f42e0238f87faac1` |
| [fig-11-3.png](src/images/dsh/fig-11-3.png) | 24 / 24-64 | 三阶段落地路线 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `e3e26bb21d43e8ccff7d3a035d83ebf8a25a347da9773a952376c69a53b6edbf` |
| [fig-11-4.png](src/images/dsh/fig-11-4.png) | 24 / 24-65 | 结论：优势、风险与边界 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `13c5eb342edcfe2b46c21aa62645787ff16f6d427d2e0d4035aac14873653682` |
| [fig-2-1.png](src/images/dsh/fig-2-1.png) | 24 / 24-6 | DSH 的四条设计原则及其落地机制 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `b326b1d3aa763ad57c43dd9291b982a2ec293fac19afd16b26df0d5b531df3de` |
| [fig-2-2.png](src/images/dsh/fig-2-2.png) | 24 / 24-7 | Cordis 内核的五个概念及 DSH 的三个事件域 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `bef969868d61ff87ba26ec53ca4f0c257820c24e182b56830199981238f45487` |
| [fig-2-3.png](src/images/dsh/fig-2-3.png) | 24 / 24-8 | DSH 的三层结构：vendored Cordis、dsh-base 共享层与前端组合包 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `5ddce77ac5cf83f2535baf1ad876b068d2ff1e894a9cfaf30d206cb014f11a52` |
| [fig-2-4.png](src/images/dsh/fig-2-4.png) | 24 / 24-9 | 能力接缝：替换 subprocess 与 fs 提供方，Bash、PTY、LSP 随执行世界一起迁移 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `925570aee8a744b7ac976e631ce5f1279c4e1e3407c40cf0734a354b77fa41cc` |
| [fig-2-5.png](src/images/dsh/fig-2-5.png) | 24 / 24-10 | 模型适配层：路由、适配器约定与重试/压缩的分工 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `530edeb75e274817b725330d42470bbf91eb9292966453b773269278865ab143` |
| [fig-2-6.png](src/images/dsh/fig-2-6.png) | 24 / 24-11 | 工具注册表：作用域遮蔽、每步准入与执行器决定的两种呈现方式 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `dbdc2b3f631450094ba16ccab876ee29e3f9a22e11d8e645419539dddcee803d` |
| [fig-2-7.png](src/images/dsh/fig-2-7.png) | 24 / 24-12 | 会话日志与派生视图：模型历史、UI 投影、transcript、检索与遥测都从同一份日志计算 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `a9e68454fa7f69f9f3901756d64f22d08f10d8bbbf4fde67a462f860ac5eb1b8` |
| [fig-2-8.png](src/images/dsh/fig-2-8.png) | 24 / 24-13 | 一个启动器、五种入口：各前端共享 dsh-base，差异只在顶层组合包与传输 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `eeba789c20eecdeaccb9a599850757b3814abcb8314e13801967059ec44de509` |
| [fig-3-1.png](src/images/dsh/fig-3-1.png) | 24 / 24-14 | DSH 核心对象的数据流：从配置行到模型请求，日志是所有派生视图的唯一来源 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `aaa50dd62a4d68ca494176c3fe855c1755b9a90ab685385e22ee3dbfd094234f` |
| [fig-3-2.png](src/images/dsh/fig-3-2.png) | 24 / 24-15 | Cordis Fiber 状态机与“注册即副作用”：卸载时副作用按相反顺序撤销 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `0c32fb8731b1a9bb20e975f1176c876659f80a3ed77c472eb5a9611e20c6f1ef` |
| [fig-3-3.png](src/images/dsh/fig-3-3.png) | 24 / 24-16 | 配置层叠：自下而上依次应用，后应用的层覆盖同 id 的行；配置层叠：自下而上依次应用，后应用的层覆盖同 id 的行；sdk-minimal 绕过 base | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `e24da18db870bd4f262c5a6a99633885cee919002ef212e087ac15ecfad64113` |
| [fig-3-4.png](src/images/dsh/fig-3-4.png) | 24 / 24-17 | Agent 的结构：身份即 Session，inbox 的两条列表决定输入在轮次还是步骤边界被消费 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `a01fd8e00d43b1bd91524989ce78c3f46a463180c5e17e0cc8039cbfa7f3e6ad` |
| [fig-3-5.png](src/images/dsh/fig-3-5.png) | 24 / 24-18 | SessionEvent 的分类：5 种 surface 事件进入模型历史，57 种仅日志事件服务于恢复、审计与 UI | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `99b7fdd3c941bbf7544a10c64782fe8f10cbf0a118faaec7baae2e1c4c66eebc` |
| [fig-3-6.png](src/images/dsh/fig-3-6.png) | 24 / 24-19 | 四种 Agent Preset 共用宿主平面的注册表，各自在独立 isolate realm 中挂载能力 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `5dec261ecc60888e9643727450e31ecc910ce7418393b6ac4d16ce78f0d0dd20` |
| [fig-4-1.png](src/images/dsh/fig-4-1.png) | 24 / 24-20 | CLI 入口：参数解析只消费启动器自己的 flag，其余原样交给 profile 中的应用 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `1765c6059d40305a69a8a535c3965064148808fdcfdd5e9c7a39fa2c157f3e8a` |
| [fig-4-2.png](src/images/dsh/fig-4-2.png) | 24 / 24-21 | patch 的三种语义：按 id 整体替换、顶层追加、插入到 group 子列表 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `8339d1d926ffa0d839bc5f85dde3f5c33729af217a3ad259840a760f9d0ba27f` |
| [fig-4-3.png](src/images/dsh/fig-4-3.png) | 24 / 24-22 | 启动时序：从 bin.ts 到 appReady.commit()，必需条目审计失败则整体退出 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `7976b4dd056996834377bec915b07fd855f746a2795a301f7a5d9db598ecbf31` |
| [fig-4-4.png](src/images/dsh/fig-4-4.png) | 24 / 24-23 | 系统提示词的段序数轴：稳定内容靠前以利缓存，进程相关事实移入动态上下文 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `6cd77ba6da3b8c035d54ce87ceea847860d58c2e6a08f92e120495411f92ab29` |
| [fig-4-5.png](src/images/dsh/fig-4-5.png) | 24 / 24-24 | 启动失败策略与热重载：必需条目失败即退出，HMR 只重组 patch 层 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `dd3b01e2ec50ba5e73f6ae9848a257f4e977d9c4ed59b9d9ff1b649e52ea528f` |
| [fig-4-6.png](src/images/dsh/fig-4-6.png) | 24 / 24-25 | 三种宿主的启动路径：CLI、Desktop Host 与 Python SDK 最终都进入同一个 profile runner | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `6947f1fcf1c297c286e637c1c1465f05a42770bf00774dd3816c15b48549aa03` |
| [fig-5-1.png](src/images/dsh/fig-5-1.png) | 24 / 24-26 | 一个轮次的端到端时序：持久事件写入日志，实时帧推送到 UI | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `c20bd56d4ab04b8178c1dce0cf7fa5591cbfbdc7dad6812b51355bebdd3dfc9c` |
| [fig-5-2.png](src/images/dsh/fig-5-2.png) | 24 / 24-27 | pre-step 流程：领取、快照、准入、组装，再交给 waterfall 决定接纳或拒绝 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `e72c5e20a4c7f6957c9228b3d2a2d7b559881fa2e8042cb29923c781e51b1b45` |
| [fig-5-3.png](src/images/dsh/fig-5-3.png) | 24 / 24-28 | 一次尝试的请求构建与三种提交结果 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `d0fcfc82e3ea9a76217dda69f0187c6f7afedb23365b01edd611bff6fe9b9fd4` |
| [fig-5-4.png](src/images/dsh/fig-5-4.png) | 24 / 24-29 | 单次工具调用流水线：可扩展的策略层与只能收紧的守卫层 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `e737de7a15f22d28ee12791f89fdaa5794092ca0d2757452416a65aae8882a1f` |
| [fig-5-5.png](src/images/dsh/fig-5-5.png) | 24 / 24-30 | 批次调度示例：parallel 调用在滚动池内重叠执行，exclusive 调用作为屏障，结果按模型顺序提交 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `7482d60532a63e36ff8d97b33ecaf62b4ec62894778a4f42e05330f339542395` |
| [fig-5-6.png](src/images/dsh/fig-5-6.png) | 24 / 24-31 | PTC 架构：模型写程序，子调用逐个回到宿主的完整工具流水线，只有程序输出回到上下文 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `a053e72db0b2bda23175f65a651d0ab4f76f1b23a3f943705ef3ef1d2f14dce4` |
| [fig-5-7.png](src/images/dsh/fig-5-7.png) | 24 / 24-32 | 请求失败与上下文压力的处理：重试与压缩都经由 waterfall 监听器完成 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `8d3295d0fc841b40acd24543023be894e8dac51d7eab7992464bc2351bf0e3a2` |
| [fig-5-8.png](src/images/dsh/fig-5-8.png) | 24 / 24-33 | 子代理拓扑：本地可继续提供方与外部一次性提供方共用一个接缝，Workflow 与 Teams 构建其上 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `09b5ec6abd637e507db9a35fc1ee696db4eb0ecb6510a4da1f5b8846af09e589` |
| [fig-6-1.png](src/images/dsh/fig-6-1.png) | 24 / 24-34 | DSH 的信任边界：只有沙箱化子进程的写入受内核约束，插件、MCP 与 LSP 位于沙箱之外 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `9f5bb475fcae44e929d48d1d38efe193689db64eaf0d5091e19302504c2abdbc` |
| [fig-6-2.png](src/images/dsh/fig-6-2.png) | 24 / 24-35 | 审批决策树：审批只在越权时出现，任何异常路径都归结为拒绝 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `a812164b4a23e4760d071875f573a20865f92b0bac242219378e40e03a486b7b` |
| [fig-6-3.png](src/images/dsh/fig-6-3.png) | 24 / 24-36 | 分层隔离：每一层管什么、不管什么 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `0d4a582b38d7dbfaf722ac233ce22ad9e427708c7f79114f175be129d4672b5f` |
| [fig-6-4.png](src/images/dsh/fig-6-4.png) | 24 / 24-37 | 凭据流向：解析在宿主侧完成，但沙箱内进程仍可直接读取凭据文件 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `e92ab889b4e165653d4f2522d39fc8b12dfd4d2ccd113309d2715d68cfee2a7c` |
| [fig-6-5.png](src/images/dsh/fig-6-5.png) | 24 / 24-38 | 扩展的信任级别：同进程插件与未沙箱化子进程拥有宿主用户的全部权限 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `ecdcd36bd5c39d5d4ecbb1596f46aec56b2026098204c12e74d1206cc238a4f8` |
| [fig-6-6.png](src/images/dsh/fig-6-6.png) | 24 / 24-39 | Web 请求信任流水线：先做来源校验，再做身份认证，最后做非 owner 授权 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `43449652180b70e1a2eadb01961249919004ec58f9bdb54be8bf4f3f6f5b6b4a` |
| [fig-6-7.png](src/images/dsh/fig-6-7.png) | 24 / 24-40 | 本地会话日志的三条外发通道及其默认状态 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `aed491749d1c8fad50a45e28047d1a9952a075be7651d6d3748317a333e703b4` |
| [fig-6-8.png](src/images/dsh/fig-6-8.png) | 24 / 24-41 | 风险的可能性与影响定性示意（非量化评分） | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `a33434d587995914235bc8153a56428391ac4f43c05c28c8a3f143eab38bec14` |
| [fig-7-1.png](src/images/dsh/fig-7-1.png) | 24 / 24-42 | 写入路径：内存追加、200 毫秒批处理窗口与三个强制 flush 的语义检查点 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `ffd37d4e743f1f2ae4e01f66daf8f7518e0b7a29b0a72ee5ac435ec80831b604` |
| [fig-7-2.png](src/images/dsh/fig-7-2.png) | 24 / 24-43 | 崩溃恢复：物理层丢弃撕裂尾部，逻辑层由读方在写所有权下追加合成收尾事件 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `5c0fb9a58ca6997c81d5d54d43731837aa6f7607b42d393795f257b6aa3544e4` |
| [fig-7-3.png](src/images/dsh/fig-7-3.png) | 24 / 24-44 | 磁盘布局与代际迁移：旧代际不可变，写打开时经校验后以不覆盖方式发布后继 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `053f272ae05082b5878e7b4cf0cc966037cb57118dc8d581d21125b1929182b6` |
| [fig-7-4.png](src/images/dsh/fig-7-4.png) | 24 / 24-45 | Fork 种子结构与升级指南的版本分布 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `eaad418d58b2ff1f143d3c890b8a6d83339d4f11442eb628b073127cc3bacfe4` |
| [fig-7-5.png](src/images/dsh/fig-7-5.png) | 24 / 24-46 | 四次事故的根因与修复：单测全绿而真实组合路径失败 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `47ab52f2dbba22666e12af0cf389972ebfc1c03074c26dbd71c1382e5a699725` |
| [fig-8-1.png](src/images/dsh/fig-8-1.png) | 24 / 24-47 | 插件的生命周期：从 patch 插入、依赖等待到注册与自动撤销 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `cde8dc36ca75c1c5a30a3dd7827636f2199712c45f64a578b81541bcb2d72d28` |
| [fig-8-2.png](src/images/dsh/fig-8-2.png) | 24 / 24-48 | 三种定制粒度：一次性 overlay、持久 patch 与可分发的 bundle | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `20711ff95027f5a7fcc438893202ca409da08e59720bfd78843d492f75cb2bce` |
| [fig-8-3.png](src/images/dsh/fig-8-3.png) | 24 / 24-49 | 对外兼容的三个层次：作为子代理调用、兼容配置与共用目录约定 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `af1a34283994827d66b981d20b4cb098620ca15d491cb1b4d4f3c383bfdd15bf` |
| [fig-8-4.png](src/images/dsh/fig-8-4.png) | 24 / 24-50 | 可观测性的数据来源：所有视图都从会话日志派生，自有导出插件可挂在 session/event 上 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `76b539dec4b2e8ecaeffd883d39af4c9f40d3b076ed0b56778ba34fbf6f37f2c` |
| [fig-8-5.png](src/images/dsh/fig-8-5.png) | 24 / 24-51 | Super-agent bundle 与 DSH 的分工：DSH 提供会话与工具运行，bundle 自建事件、授权与工单 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `b26f47523a25d2bfb880cbfb5079ab2128aabe12fc102ba651c94c2619b2d6f6` |
| [fig-9-1.png](src/images/dsh/fig-9-1.png) | 24 / 24-52 | 测试分层与规模（文件数为按文件名的粗略统计） | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `c0e33651971e6157dcaa21dc9453541a0d39832ccd4cf8ae4c1a773c0aa49c9d` |
| [fig-9-2.png](src/images/dsh/fig-9-2.png) | 24 / 24-53 | 性能门禁覆盖的用户场景与预算机制 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `71987c7e0dc1e970c249b808eabb60fa46f6a6acccfbba5946fd0a7e5962ad8f` |
| [fig-9-3.png](src/images/dsh/fig-9-3.png) | 24 / 24-54 | 评测现状：仓库只提供运行入口，能力数据来自第三方，且需外部验收 | 自绘；作者确认可随书公开（2026-12-08） | `36fb0770` | `2bb411fbfb7a4fd5fb6aad07547b837b2754a50bb7e9b2f68c1784ff732c1876` |
| [fig-01.svg](src/images/agent-open-source-components/fig-01.svg) | 25 / 25-1 | 构建 agent 的开源组件分层，以及各项目覆盖的组件；构建 agent 的开源组件分层，以及各项目覆盖的组件。数据来源：第 25.3 至 25.8 节的源码与文档证据及各项目官方文档；灰色格表示该项目不覆盖、复用其他层，或本次调研未覆盖。 | 自绘；作者确认可随书公开（2026-12-08） | `74d76f7c` | `421f4a03956e5cb3dec3a27a5428f285010450ea373fedaca06fa920a233dc76` |
| [fig-02.svg](src/images/agent-open-source-components/fig-02.svg) | 25 / 25-2 | Claude Agent SDK 总体架构：SDK 是遥控器，loop 在子进程里；Claude Agent SDK 总体架构：SDK 是遥控器，loop 在子进程里。数据来源：Python 源码 `_internal/query.py` 与 `subprocess_cli.py`、TS 0.3.219 类型定义，以及官方托管文档。 | 自绘；作者确认可随书公开（2026-12-08） | `74d76f7c` | `32dd106916456cbe61fd1a58f3accc7e47c2934b7ed28e2bf9d841d472573ec6` |
| [fig-03.svg](src/images/agent-open-source-components/fig-03.svg) | 25 / 25-3 | 一次 query() 的生命周期（时序）；一次 query() 的生命周期（时序）。数据来源：Python 源码 `_internal/client.py`、`_internal/query.py` 与 TS 0.3.219 的 `sdk.mjs` 字符串检索；图中“约 2 秒宽限后 kill”为简化画法，详见 25.3.1 节“一次 query() 的完整过程”中的关闭步骤。 | 自绘；作者确认可随书公开（2026-12-08） | `74d76f7c` | `121cfb7ea0fceff2ae0e5ffb0ae2660450e506e905072a6c1230176c88e98832` |
| [fig-04.svg](src/images/agent-open-source-components/fig-04.svg) | 25 / 25-4 | CLI 反向请求 SDK 的三类接入点；CLI 反向请求 SDK 的三类接入点。数据来源：Python 源码 `_handle_control_request`、TS 0.3.219 的 `handleControlRequest` 字符串检索（`can_use_tool`、`hook_callback`、`mcp_message` 三个 subtype 均存在）。 | 自绘；作者确认可随书公开（2026-12-08） | `74d76f7c` | `715ecef93e1be5560fea4d58f07e1986b3c8f8da0a81ed5e63d147f9f5537ba9` |
| [fig-05.svg](src/images/agent-open-source-components/fig-05.svg) | 25 / 25-8 | 一次工具调用的六步权限判定；一次工具调用的六步权限判定。数据来源：官方权限文档  与 hooks 文档 ；0.3.219 的行为按 d.ts 与 CHANGELOG 核对，未做运行时验证。 | 自绘；作者确认可随书公开（2026-12-08） | `74d76f7c` | `53dff15e0b0b64bfaf531456099ea30a4a6b4eac4efd4efd2ba9275f616c59ce` |
| [fig-06.svg](src/images/agent-open-source-components/fig-06.svg) | 25 / 25-5 | 进程内 MCP 工具：CLI 把 JSON-RPC 经控制通道转给应用进程；进程内 MCP 工具：CLI 把 JSON-RPC 经控制通道转给应用进程。数据来源：Python 源码 `_internal/sdk_mcp_bridge.py` 的模块 docstring 与 `query.py` 的 `_handle_sdk_mcp_request`；TS 侧以 0.3.219 的 `mcp_message` 字符串检索核对，并参考自定义工具文档。 | 自绘；作者确认可随书公开（2026-12-08） | `74d76f7c` | `ce038fc35e3124c22acd55881b0160cac22ff352ba116d2471c36c7cb916e63a` |
| [fig-07.svg](src/images/agent-open-source-components/fig-07.svg) | 25 / 25-6 | SessionStore 双写与恢复路径；SessionStore 双写与恢复路径。数据来源：Python 源码 `transcript_mirror_batcher.py`、`session_resume.py`，TS 0.3.219 的 `sdk.d.ts`（`SessionStore` 类型与 `@alpha` 标注），以及官方 session-storage 文档。 | 自绘；作者确认可随书公开（2026-12-08） | `74d76f7c` | `b03e2418c74bcf9f494ca213480812b3d676c7d04ba7765f3effb45aeddf7c9c` |
| [fig-08.svg](src/images/agent-open-source-components/fig-08.svg) | 25 / 25-7 | 0.3.219 与 0.3.322 的类型面差距；0.3.219 与 0.3.322 的类型面差距。数据来源：两个 npm 包内的 sdk.d.ts 计数与 claude-agent-sdk-typescript 仓库 CHANGELOG.md 的版本条目统计 。 | 自绘；作者确认可随书公开（2026-12-08） | `74d76f7c` | `80ab7c1973bc58160d9f67a49c1ea07b022327d5b74bc06870fbc6252dfbd362` |
| [fig-09.svg](src/images/agent-open-source-components/fig-09.svg) | 25 / 25-9 | 升级决策树（0.3.219 到较新版本）；升级决策树（0.3.219 到较新版本）。数据来源：25.4.3 节的版本差异、缺陷与升级核对结果；决策阈值为本章的工程判断，非官方建议。 | 自绘；作者确认可随书公开（2026-12-08） | `74d76f7c` | `aff48c71de7c3fa9a52d130796ca5810dae119c3a6c22e215ed8dea26576118f` |
| [fig-10.svg](src/images/agent-open-source-components/fig-10.svg) | 25 / 25-11 | LangGraph Pregel 循环与中断恢复；LangGraph Pregel 循环与中断恢复。数据来源：LangGraph 文档  与 pregel/\_loop.py、main.py 的行号核对。 | 自绘；作者确认可随书公开（2026-12-08） | `74d76f7c` | `9db0fd8c3fad8b49a20d43e10719fcf6c09de8caafe6e709df4fe759311c01d4` |
| [fig-11.svg](src/images/agent-open-source-components/fig-11.svg) | 25 / 25-10 | create_agent 图结构与 middleware；create_agent 图结构与 middleware。数据来源：LangChain 文档  与 factory.py 的 add_node/add_edge 调用。 | 自绘；作者确认可随书公开（2026-12-08） | `74d76f7c` | `d9ce92bf4ee1d35e2888e9f8c976e00a92748ae0be71132cb038f563dcac6493` |
| [fig-12.svg](src/images/agent-open-source-components/fig-12.svg) | 25 / 25-13 | 从 AutoGen（已归档）到 MAF：概念演进映射；从 AutoGen（已归档）到 MAF：概念演进映射。数据来源：Microsoft Learn 迁移指南  与 microsoft/autogen README 。 | 自绘；作者确认可随书公开（2026-12-08） | `74d76f7c` | `aa3e8108b144c57e4e4a11e0e04afe5cb74d76f83ffff212cb6d2975d48a867f` |
| [fig-13.svg](src/images/agent-open-source-components/fig-13.svg) | 25 / 25-12 | MAF 分层；MAF 分层。数据来源：MAF Overview  与 agent-framework 仓库 Python 包目录 ；各层边界为示意。 | 自绘；作者确认可随书公开（2026-12-08） | `74d76f7c` | `da6195d108b272b0f8e89817fdac92c305d6282379aa87bf3c7e8e8baf54e6fb` |
| [fig-18.svg](src/images/agent-open-source-components/fig-18.svg) | 25 / 25-14 | 能力对照矩阵；能力对照矩阵。数据来源：第 25.3 至 25.8 节的源码、文档与 CHANGELOG 证据；评级为本章判断。 | 自绘；作者确认可随书公开（2026-12-08） | `74d76f7c` | `be8cb454afc8eb71d21b3d8351374ee941496172ebf14b42b4339af00ef21523` |
| [fig-19.svg](src/images/agent-open-source-components/fig-19.svg) | 25 / 25-15 | 推荐的组合架构：外层编排加 Claude Agent SDK 作执行单元；推荐的组合架构：外层编排加 Claude Agent SDK 作执行单元。该架构是设计建议，未做 PoC。 | 自绘；作者确认可随书公开（2026-12-08） | `74d76f7c` | `3c9b0d7936cfd5f86b28190b4c95e9ad85372bd28404fe88d15367311a95e0e1` |

## 覆盖统计

- 资产总数：122；来源确认：122；未知：0；转载待授权：0。
- 当前正文图数：第 23 章 41；第 24 章 65；第 25 章 15。
- 数量以当前仓库为准；原 spec 的第 23 章“43 个文件”与本基线实际 42 个不同，未为满足旧计数添加文件。
