# 附录C 工具、框架与版本导航

本附录提供候选入口和选型记录，具体机制以责任章和其章末来源为准。表中的“核验”指公开文档/源码所支持的限定范围，**没有运行兼容性、生产负载或价格测试**。“滚动文档”不是已安装包版本；落地时须另锁包版本、模型、端点、配置、权限和工作负载。未知表示没有足够证据，不等于不支持。

## 已有正文依据的分层目录

| 工具/协议 | 层次与已核验能力范围 | 版本/日期 | 原始来源 | 仍需验证的边界 |
| --- | --- | --- | --- | --- |
| OpenAI API / 模型 SDK | 模型请求与工具配置；应用仍需处理自定义工具执行与状态 | 滚动官方文档；2026-10-18 | [Using tools](https://developers.openai.com/api/docs/guides/tools)；[LLM API 协议](../part3/01-llm-api-protocol.md) | 具体模型/工具/区域/账户可用性、SDK 版本和费用未知 |
| Anthropic 模型 SDK | 消息、流和工具的供应商适配入口 | [LLM API 协议](../part3/01-llm-api-protocol.md)核验；2026-10-18 | [API 文档](https://docs.anthropic.com/en/api/overview) | 不由模型 SDK 推出持久任务、审批或业务幂等 |
| OpenAI Agents SDK | 代码式 Agent 循环、工具和交接 | [Agent Runtime](../part3/04-agent-runtime.md#runtime-components)说明执行职责；滚动文档，2026-10-17 | [官方 SDK 指南](https://developers.openai.com/api/docs/guides/agents/sdk) | 应用自己的状态、工具实现及部署保证需另验 |
| Claude Agent SDK | 嵌入 Coding 循环、工具与上下文能力 | Agent Runtime核验；滚动文档，2026-10-18 | [官方概览](https://code.claude.com/docs/en/agent-sdk/overview) | 进程、工作区、凭据与权限边界 |
| LangChain / LangGraph | 高层 Agent 抽象 / 显式状态图和 checkpoint 组合 | Agent Runtime核验；滚动文档，2026-10-17–18 | [LangChain](https://docs.langchain.com/oss/python/langchain/overview)、[Persistence](https://docs.langchain.com/oss/python/langgraph/persistence) | 内存 saver 不证明重启恢复；业务幂等由应用承担 |
| AutoGen Core / Microsoft Agent Framework | 异步消息执行 / Agent 与 Workflow 抽象 | Agent Runtime核验；stable/滚动文档，2026-10-18 | [Core](https://microsoft.github.io/autogen/stable/user-guide/core-user-guide/index.html)、[Framework](https://learn.microsoft.com/en-us/agent-framework/overview/) | 分布式存储、owner、取消和重复副作用 |
| MCP | Host/Client/Server 能力连接协议 | 固定版本、核验日期与迁移差异统一见[第 16 章版本边界](../part3/05-skills-tools-mcp-connectors.md#mcp-version-boundaries) | 该节及章末列出的版本化规范 | 不混用不同版本的发现、授权和传输语义；发现不等于授权 |
| A2A | 独立 Agent 的任务、消息与产物协议 | Agent Runtime；v0.3.0，非“最新版”承诺 | [版本化规范](https://a2a-protocol.org/v0.3.0/specification/) | 本书未实现或测试兼容；自建消息不是兼容证明 |
| vLLM | 推理执行、调度和 KV 管理参考 | [推理服务与资源调度](../part2/03-inference.md)核验；V1 缓存设计/滚动文档，2026-10-17 | [APC](https://docs.vllm.ai/en/latest/features/automatic_prefix_caching/)、[设计](https://docs.vllm.ai/en/latest/design/prefix_caching/) | 具体模型、量化、GPU 与 shape 的支持及收益 |
| Triton 语言 | GPU 计算程序与算子层 | [训练平台与数据管线](../part2/02-training.md)核验；main 文档，2026-10-17 | [语言介绍](https://triton-lang.org/main/programming-guide/chapter-1/introduction.html) | 生成 kernel 的正确性与性能未实测 |
| Triton Inference Server | 模型仓库、版本与服务生命周期 | 推理服务与资源调度核验；滚动文档，2026-10-17 | [Model Management](https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/model_management.html) | 不是 Triton 语言；模型后端能力分别核验 |
| Claude Code / Cursor / Codex | 终端、IDE、本地/云任务产品形态 | [Coding Agent 系统](../part4/01-coding-agent-systems.md)核验；滚动文档，2026-10-18 | 原始产品文档及限定论点见Coding Agent 系统参考资料 | 无永久优劣榜；功能、套餐与本机开关分别核验 |
| Codex CLI / Claude Code / OpenCode | Coding Agent 执行循环、上下文、工具、权限与证据边界 | [Coding Agent 系统](../part4/01-coding-agent-systems.md)；源码/官方滚动文档，2026-10-22 | 机制与来源映射见Coding Agent 系统参考资料；OpenCode 按 V2 核验 | Codex CLI 与 OpenCode 有公开源码；Claude Code 核心闭源；版本和入口需分别核验 |
| Pi | 终端 Runtime 与扩展 | 第 20 章固定快照；详见[版本总表](#case-version-register) | [固定源码](https://github.com/earendil-works/pi/tree/936e5f40aede9327b9142b63506ed2b68bc6b4ac) | 不外推旧命名空间 SDK 示例 |
| OpenClaw | Gateway 与自有 Runtime | 第 21 章固定快照；详见[版本总表](#case-version-register) | [固定源码](https://github.com/openclaw/openclaw/tree/ff7597025dd22b087b250a4df94caded50e798aa) | 不由 profile 推出隔离或恢复保证 |
| Hermes | 长期会话、Memory、Skill 与 Gateway | 第 22 章固定快照；详见[版本总表](#case-version-register) | [固定源码](https://github.com/NousResearch/hermes-agent/tree/907e3224c432647567cc4dd7aebcdf258971896a) | 可靠恢复和投递边界分别核验 |

<a id="case-version-register"></a>

## 第 19–25 章产品与版本总表

本表按责任章的证据快照登记，历史日期来自各章已有记录，不代表本次重新核验全部产品。相同产品在不同章节使用不同版本时分行记录；“未记录”表示缺少可定位的版本，“未核验”表示相关行为尚无核对结论。下次复核为维护建议，不是自动任务。

表格较宽，可横向滚动查看来源、复核建议与未验证边界。

<div class="case-version-register">

| 产品、协议或框架 | 责任章 | 版本、提交与快照范围 | 已记录的历史核验日期 | 原始来源入口 | 下次复核建议 | 未验证边界 |
| --- | --- | --- | --- | --- | --- | --- |
| Codex CLI / app-server | [19](../part4/01-coding-agent-systems.md) | `86e17e98c7f9` | 2026-10-22；策略 10-29、组件与恢复 10-30 补核 | [来源](https://github.com/openai/codex/tree/86e17e98c7f9) | 2027-01 或相关版本变更时 | 源码固定提交；补核不覆盖所有功能 |
| Claude Code | [19](../part4/01-coding-agent-systems.md) | 闭源核心；更新记录当日为 `2.1.308`，未固定安装 CLI | 2026-10-22 | [来源](https://code.claude.com/docs/en/overview) | 2027-01 或相关版本变更时 | 官方文档事实与本书推导分别记录 |
| OpenCode | [19](../part4/01-coding-agent-systems.md) | 2.x；提交 `c93aaae37157`；包版本 `2.1.2` | 2026-10-22 | [来源](https://github.com/anomalyco/opencode/tree/c93aaae37157) | 2027-01 或相关版本变更时 | 不把 2.x 的行为套用到其他版本 |
| Pi / pi-ai / pi-agent-core | [20](../part4/02-pi-agent-architecture.md) | `@earendil-works/pi-coding-agent@1.4.0`；`936e5f40aede9327b9142b63506ed2b68bc6b4ac` | 2026-10-23 | [来源](https://github.com/earendil-works/pi/tree/936e5f40aede9327b9142b63506ed2b68bc6b4ac) | 2027-01 或相关版本变更时 | 旧 badlogic/pi-mono 快照不能替代此版本 |
| OpenClaw | [21](../part4/03-openclaw-architecture.md) | `2026.10.6`；`ff7597025dd22b087b250a4df94caded50e798aa` | 2026-10-23 | [来源](https://github.com/openclaw/openclaw/tree/ff7597025dd22b087b250a4df94caded50e798aa) | 2027-01 或相关版本变更时 | 源码及对应 docs 固定；未动态验证 |
| Hermes Agent | [22](../part4/04-hermes-agent-architecture.md) | `907e3224c432647567cc4dd7aebcdf258971896a` | 2026-10-23 | [来源](https://github.com/NousResearch/hermes-agent/tree/907e3224c432647567cc4dd7aebcdf258971896a) | 2027-01 或相关版本变更时 | 文档与源码冲突保留在责任章；未运行 |
| DeepSeek Super-agent 原型 | [23](../part4/05-deepseek-superagent.md) | `6337fc8` | 2026-11-02 | [来源](https://github.com/deepseek-ai/dsh-superagent-prototype/tree/6337fc8) | 2027-01 或相关版本变更时 | 未运行；设计文章依据媒体转述 |
| DeepSeek Harness | [24](../part4/06-deepseek-harness.md) | `ce7073d`；根包 `0.2.2-alpha.2` | 2026-11-03 | [来源](https://github.com/deepseek-ai/deepseek-harness/tree/ce7073d) | 2027-01 或相关版本变更时 | 源码静态阅读；安全和性能未实测 |
| Claude Agent SDK（TypeScript） | [25](../part4/07-open-source-agent-components.md) | `@anthropic-ai/claude-agent-sdk@0.3.219`；对照 `0.3.322` | 2026-11-12 | [来源](https://www.npmjs.com/package/@anthropic-ai/claude-agent-sdk) | 2027-01 或相关版本变更时 | 压缩 bundle、类型与 CHANGELOG；没有运行回归 |
| Claude Agent SDK（Python） | [25](../part4/07-open-source-agent-components.md) | `0.2.180`；内置 CLI 常量 `2.1.322`；仓库提交未记录 | 2026-11-11 至 11-12 | [来源](https://github.com/anthropics/claude-agent-sdk-python) | 2027-01 或相关版本变更时 | 不能据此声称与 TS 0.3.219 逐项对等 |
| Claude Agent SDK（滚动文档） | [23](../part4/05-deepseek-superagent.md)、[24](../part4/06-deepseek-harness.md) | 当时官方文档；包版本未记录 | 23：2026-11-02；24：2026-11-03 | [来源](https://code.claude.com/docs/en/agent-sdk/overview) | 2027-01 或相关版本变更时 | 与第 25 章的固定 npm 包快照分开 |
| LangChain / langchain-core | [25](../part4/07-open-source-agent-components.md) | `langchain_v1 1.5.0`；`langchain 1.0.8`；`langchain-core 1.8.0` | 2026-11-11 至 11-12 | [来源](https://github.com/langchain-ai/langchain) | 2027-01 或相关版本变更时 | 责任章记录两条包线；未核实后续走向 |
| LangGraph（Python） | [25](../part4/07-open-source-agent-components.md) | `1.2.20`；仓库提交未记录 | 2026-11-11 至 11-12 | [来源](https://github.com/langchain-ai/langgraph) | 2027-01 或相关版本变更时 | 持久化与业务副作用保证需独立验证 |
| LangGraph.js | [25](../part4/07-open-source-agent-components.md) | `@langchain/langgraph@1.7.3`；仓库提交未记录 | 2026-11-12 | [来源](https://github.com/langchain-ai/langgraphjs) | 2027-01 或相关版本变更时 | 与 Python 的 strict resume、DeltaChannel 对等性未核验 |
| Microsoft Agent Framework / MAF | [25](../part4/07-open-source-agent-components.md) | `agent-framework-core 1.25.0` | 2026-11-11 至 11-12 | [来源](https://github.com/microsoft/agent-framework) | 2027-01 或相关版本变更时 | 部分集成包为预发布；未运行工作流 |
| MAF declarative / Claude 集成包 | [25](../part4/07-open-source-agent-components.md) | declarative `1.5.0`；Claude 集成包精确版本未记录 | 2026-11-12 | [来源](https://github.com/microsoft/agent-framework/tree/main/python/packages) | 2027-01 或相关版本变更时 | 稳定性与 SDK 兼容未核验；main 仅为入口 |
| AutoGen | [25](../part4/07-open-source-agent-components.md) | 前身与迁移对照；固定提交未记录 | 2026-11-12 | [来源](https://github.com/microsoft/autogen) | 2027-01 或相关版本变更时 | 归档状态为责任章历史记录，不外推当前状态 |
| DeepSeek Harness（较晚 HEAD） | [25](../part4/07-open-source-agent-components.md) | `0.2.2-rc.2`；提交未记录 | 2026-11-11/12 | [来源](https://github.com/deepseek-ai/deepseek-harness) | 2027-01 或相关版本变更时 | 与第 24 章 ce7073d 不是同一快照 |
| Super-agent（较晚 HEAD） | [25](../part4/07-open-source-agent-components.md) | `0.1.0`；提交未记录 | 2026-11-11/12 | [来源](https://github.com/deepseek-ai/dsh-superagent-prototype) | 2027-01 或相关版本变更时 | 与第 23 章 6337fc8 不是同一快照 |
| Cordis / vendored Cordis | [24](../part4/06-deepseek-harness.md)、[25](../part4/07-open-source-agent-components.md) | 24 随 `ce7073d`；25 为未记录提交的 HEAD | 24：2026-11-03；25：11-11/12 | [来源](https://github.com/cordiverse/cordis) | 2027-01 或相关版本变更时 | vendored 版本与独立仓库不能无条件互换 |
| Codex / Claude Code / OpenCode / Pi / Hermes（对比文档） | [23](../part4/05-deepseek-superagent.md)、[24](../part4/06-deepseek-harness.md) | 当时文档/README；除章内注明外未记录产品版本 | 23：2026-11-02；24：2026-11-03 | [来源](https://learn.chatgpt.com/docs/agent-approvals-security) | 2027-01 或相关版本变更时 | 责任章的比较快照，不覆盖第 19–22 章固定源码 |
| MCP（各产品的接入） | [19–25](../part4/01-coding-agent-systems.md) | 产品实际协议版本按各章证据；未给出的为未记录 | 按各责任章历史日期 | [来源](https://modelcontextprotocol.io/specification/2026-07-28) | 2027-01 或相关版本变更时 | 规范章 16 的版本不自动证明各产品兼容 |
| ACP / Agent Client Protocol | [19–24](../part4/01-coding-agent-systems.md) | 接入行为按各产品固定提交；独立规范版本未记录 | 按各责任章历史日期 | [来源](https://agentclientprotocol.com/) | 2027-01 或相关版本变更时 | 仅凭 stdio/JSON-RPC 形态不能证明协议兼容 |
| A2A / AG-UI | [22](../part4/04-hermes-agent-architecture.md)、[25](../part4/07-open-source-agent-components.md) | 集成包或传输入口；精确协议版本未记录 | 22：2026-10-23；25：2026-11-12 | [来源](https://a2a-protocol.org/) | 2027-01 或相关版本变更时 | 不由包名推导完整互操作保证 |
| OpenAI Responses / Chat Completions | [19–25](../part4/01-coding-agent-systems.md) | 滚动 API 文档；具体模型/端点按责任章记录 | 按各责任章历史日期 | [来源](https://developers.openai.com/api/docs/overview) | 2027-01 或相关版本变更时 | 产品适配与模型能力不是同一个版本维度 |
| Anthropic Messages / Claude 模型 | [19–25](../part4/01-coding-agent-systems.md) | 滚动 API 文档；模型快照按责任章记录 | 按各责任章历史日期 | [来源](https://docs.anthropic.com/en/api/messages) | 2027-01 或相关版本变更时 | 模型 API 与 Agent SDK/CLI 版本分别锁定 |
| DeepSeek API / 模型适配器 | [24](../part4/06-deepseek-harness.md)、[25](../part4/07-open-source-agent-components.md) | 24 随 ce7073d；25 随未记录提交的 HEAD | 24：2026-11-03；25：11-11/12 | [来源](https://api-docs.deepseek.com/) | 2027-01 或相关版本变更时 | 别名、协议适配、端点可用性不能由包版本外推 |
| OpenTelemetry | [24](../part4/06-deepseek-harness.md)、[25](../part4/07-open-source-agent-components.md) | 24 随运行时提交；25 MAF 依赖 `opentelemetry-api>=1.39.0,<2` | 24：2026-11-03；25：2026-11-12 | [来源](https://opentelemetry.io/docs/) | 2027-01 或相关版本变更时 | 依赖范围不是已经安装或实测的精确版本 |
| Node.js / pnpm / git / tmux / Python | [23](../part4/05-deepseek-superagent.md)、[24](../part4/06-deepseek-harness.md) | 23：Node ≥22.19、git ≥2.32、Python ≥3.8；24：Node ≥24.9；其他按项目配置 | 23：2026-11-02；24：2026-11-03 | [来源](https://github.com/deepseek-ai/dsh-superagent-prototype/tree/6337fc8) | 2027-01 或相关版本变更时 | 最低要求仅限相应历史快照，不是已验证兼容矩阵 |
| bubblewrap / Landlock / Seatbelt / Windows 隔离 | [19、21–25](../part4/01-coding-agent-systems.md) | 版本由 OS、内核、运行时配置共同决定；精确组合未记录 | 按各责任章历史日期 | [来源](https://github.com/deepseek-ai/deepseek-harness/tree/ce7073d) | 2027-01 或相关版本变更时 | 术语与配置存在不代表实际隔离已验证 |
| GitHub / 飞书 / lark-cli 等外部集成 | [20–25](../part4/02-pi-agent-architecture.md) | 23 的 lark-cli 文档测试版本 `1.0.90`；其他服务快照未记录 | 按各责任章历史日期 | [来源](https://github.com/deepseek-ai/dsh-superagent-prototype/tree/6337fc8) | 2027-01 或相关版本变更时 | 账号权限、API 配额、可达性需在部署环境另验 |

</div>

维护时先核对责任章的原始引用与实际版本，再同步本表；不得用表中的主站入口替代固定源码证据，也不得仅修改表中日期来制造“已复核”。

## AI Infra 组件状态表

本表服务第 7 章的分层地图。状态只表示 2026-10-25 打开官方页面时可观察到的事实，不承诺未来维护；许可证以仓库 LICENSE 为准，正式引入时必须锁定 release 或 commit 并再次核对依赖许可证。

| 组件 | 角色 | 版本/提交口径 | 许可证 | 维护状态 | 硬件/模型限制 | 原始来源 | 证据类型 |
|:---|:---|:---|:---|:---|:---|:---|:---|
| PyTorch FSDP | 训练参数、梯度和优化器状态分片 | 2.9 文档 | BSD-3-Clause | 官方文档可访问 | 后端、拓扑和预取策略需实测 | [FSDP 论文](https://arxiv.org/abs/2304.11277) | 论文+官方文档 |
| DeepSpeed | ZeRO、pipeline 与训练运行时 | 滚动仓库；引入时锁 commit | Apache-2.0 | 仓库可访问 | offload、并行组合和硬件收益需实测 | [DeepSpeed](https://github.com/microsoft/DeepSpeed) | 官方仓库 |
| Megatron-LM | 大模型张量/流水线/数据并行 | 滚动仓库；引入时锁 commit | 仓库 LICENSE | 仓库可访问 | 模型结构、拓扑和 checkpoint 格式需核验 | [Megatron-LM](https://github.com/NVIDIA/Megatron-LM) | 论文+官方仓库 |
| NCCL | GPU collective 通信 | 2.32.3 文档 | BSD-3-Clause | 官方文档可访问 | CUDA、GPU、网络与拓扑组合需核验 | [Collectives](https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/usage/collectives.html) | 官方版本化文档 |
| vLLM | 推理执行、continuous batching 与 KV 管理 | 滚动仓库；引入时锁 release | Apache-2.0 | 仓库可访问 | 模型、量化、GPU 与 shape 支持按 release 核对 | [vLLM](https://github.com/vllm-project/vllm) | 论文+官方仓库 |
| TGI | 推理服务实现参考 | 核验日 README/仓库元数据 | Apache-2.0 | README 表述为维护模式；不等同归档 | 后续功能、模型与硬件支持按固定 revision 核对 | [TGI](https://github.com/huggingface/text-generation-inference) | 官方仓库 |
| Triton Inference Server | 模型仓库与实例生命周期 | 滚动官方文档 | BSD-3-Clause | 官方文档可访问 | 后端能力和模型支持分别核验 | [Model Management](https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/model_management.html) | 官方文档 |
| FlashAttention | IO-aware attention kernel | 论文与仓库版本分别锁定 | BSD-3-Clause | 论文/仓库可访问 | GPU 代际、dtype、head dim 和 mask 支持按 release 核对 | [FlashAttention](https://github.com/Dao-AILab/flash-attention) | 论文+官方仓库 |
| DeepEP | MoE dispatch/combine 通信库 | 2026-10-25 仓库所见；锁 commit 后使用 | 仓库 LICENSE | 仓库可访问 | 硬件、NVSHMEM/网络和 API 边界按固定 commit 核对 | [DeepEP](https://github.com/deepseek-ai/DeepEP) | 官方仓库 |
| FlashMLA | MLA decode/prefill kernel | 2026-10-25 仓库所见；锁 commit 后使用 | 仓库 LICENSE | 仓库可访问 | 支持矩阵版本敏感，不在正文承诺永久硬件范围 | [FlashMLA](https://github.com/deepseek-ai/FlashMLA) | 官方仓库 |
| 3FS | 训练读取、checkpoint 与缓存存储 | 2026-10-25 仓库所见；锁 commit 后使用 | 仓库 LICENSE | 仓库可访问 | 部署拓扑、一致性和容量需独立验证 | [3FS](https://github.com/deepseek-ai/3FS) | 论文/README+官方仓库 |
| smallpond | 3FS 上的数据处理框架 | 2026-10-25 仓库所见；锁 commit 后使用 | 仓库 LICENSE | 仓库可访问 | 依赖 3FS 的部署与数据算子覆盖需核验 | [smallpond](https://github.com/deepseek-ai/smallpond) | 官方仓库 |

## 其他候选入口

以下承接原工具清单，**仅保留检索入口，没有在本批核验版本和功能支持**。各行版本、核验日期和兼容状态统一为未知；不得把分类当作配置建议、许可证结论或性能推荐。

| 调研目的 | 原始入口 | 需补的版本、日期与能力证据 |
| --- | --- | --- |
| 模型 API 与 Embedding | [Gemini](https://ai.google.dev/)、[Cohere](https://cohere.com/)、[Voyage AI](https://www.voyageai.com/)、[Sentence Transformers](https://www.sbert.net/) | 精确模型与 revision、维度、tokenizer、非对称编码、限额与定价：未知 |
| 本地模型工作台 | [Ollama](https://ollama.com/)、[LM Studio](https://lmstudio.ai/) | 版本、模型格式、工具协议与硬件组合：未知 |
| 数据/RAG 框架 | [LlamaIndex](https://docs.llamaindex.ai/)、[Semantic Kernel](https://learn.microsoft.com/en-us/semantic-kernel/)、[AutoGPT](https://github.com/Significant-Gravitas/AutoGPT) | 具体 API、持久性、权限和恢复边界：未知 |
| 向量检索存储 | [Chroma](https://www.trychroma.com/)、[Pinecone](https://www.pinecone.io/)、[Weaviate](https://weaviate.io/)、[Milvus](https://milvus.io/)、[Zilliz](https://zilliz.com/)、[Qdrant](https://qdrant.tech/)、[pgvector](https://github.com/pgvector/pgvector) | 索引、过滤、删除一致性、量级、HA 与费用：未知；按[知识检索与 RAG](../part3/03-knowledge-retrieval.md)及[Hermes Agent 系统](../part4/04-hermes-agent-architecture.md)的方法实验 |
| Coding 辅助产品 | [Copilot](https://github.com/features/copilot)、[Cline](https://github.com/cline/cline)、[Trae](https://www.trae.ai/) | 版本、权限、执行模式、工作区和价格：未知；不能套用其他产品结论 |
| 个人知识工作台 | [Obsidian](https://obsidian.md/)、[Notion](https://www.notion.so/)、[Logseq](https://logseq.com/) | 插件/同步/导出、ACL 与数据生命周期：未知；插件单独核验 |
| 观测与评估 | [LangSmith](https://docs.langchain.com/langsmith/)、[Helicone](https://www.helicone.ai/)、[Weights & Biases](https://wandb.ai/)、[Braintrust](https://www.braintrustdata.com/)、[Promptfoo](https://www.promptfoo.dev/) | 采样、脱敏、留存、数据驻留、评估与计费能力：未知 |
| 托管与执行平台 | [Replicate](https://replicate.com/)、[Modal](https://modal.com/)、[Together AI](https://www.together.ai/) | 镜像、GPU、扩缩容、数据路径、配额与费用：未知 |

## 一次选型的最小记录

先给出任务、质量底线、数据权限和故障模型，再选择所在层；不要按团队大小直接绑定某个产品。模型 SDK、Agent SDK、图运行时、IDE/CLI 产品与托管平台可以组合，但重试、状态、取消、预算和完成判定必须各有一个明确责任方。

记录产品/包/模型版本、官方来源与日期、已验证能力、未知项、权限范围、输入输出协议、依赖版本及固定回归集。运行时另测断线、重启、重复投递、撤权、部分输出与回滚；计费按当日模型和合同逐项核对输入、输出、缓存、工具、存储与失败重试，不沿用固定单价。只有文档支持而未运行的能力仍标为“文档核验”，实验数据另附环境与证据。
