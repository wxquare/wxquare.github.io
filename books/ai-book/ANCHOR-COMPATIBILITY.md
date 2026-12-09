# AI 书稿：已发布锚点的兼容保留记录

## 保留边界

核对基线：`91db6d1760cfb6dda549d6e8343bc43f74de474c`（2026-12-09，已包含在当时的 `origin/hexo`）。以下手写非参考资料锚点均在本轮修订前已经发布。

- 站内引用不能覆盖浏览器书签、外部文章和题库的深链。站内未引用不足以证明一个已发布锚点可以安全删除。
- 本轮保持这些既有片段 URL，既有站内目标和外部兼容目标均保留；尚无足够证据可无损删除的未发布锚点。
- `ref-N` 参考资料锚点不在本表清理范围内。新增锚点应有明确用途，清理旧锚点须先查发布历史和调用方；已知深链应保留或提供经过验证的兼容目标。
- 本记录说明保留理由，不向正文添加人为引用，也不以重命名锚点伪装删除。

## 按文件统计

| 文件 | 非参考锚点数 | 当前正文未查到站内引用的数量 | 本轮处置 |
| --- | ---: | ---: | --- |
| `books/ai-book/src/part1/01-llm-foundations-transformer.md` | 19 | 19 | 保留已发布片段 URL，维护未知外部深链兼容性 |
| `books/ai-book/src/part1/02-pretraining-data-scaling.md` | 10 | 10 | 保留已发布片段 URL，维护未知外部深链兼容性 |
| `books/ai-book/src/part1/03-post-training-alignment.md` | 12 | 11 | 保留已发布片段 URL，维护未知外部深链兼容性 |
| `books/ai-book/src/part1/04-reasoning-generation-algorithms.md` | 29 | 28 | 保留已发布片段 URL，维护未知外部深链兼容性 |
| `books/ai-book/src/part1/05-train-llm-from-scratch.md` | 10 | 7 | 保留已发布片段 URL，维护未知外部深链兼容性 |
| `books/ai-book/src/part1/06-finetuning-compression-multimodal.md` | 10 | 10 | 保留已发布片段 URL，维护未知外部深链兼容性 |
| `books/ai-book/src/part1/07-world-models-embodied-ai.md` | 35 | 35 | 保留已发布片段 URL，维护未知外部深链兼容性 |
| `books/ai-book/src/part2/04-data-eval.md` | 1 | 0 | 保留已发布片段 URL，维护未知外部深链兼容性 |
| `books/ai-book/src/part3/01-llm-api-protocol.md` | 25 | 14 | 保留已发布片段 URL，维护未知外部深链兼容性 |
| `books/ai-book/src/part3/02-context-engineering.md` | 33 | 24 | 保留已发布片段 URL，维护未知外部深链兼容性 |
| `books/ai-book/src/part3/03-knowledge-retrieval.md` | 104 | 101 | 保留已发布片段 URL，维护未知外部深链兼容性 |
| `books/ai-book/src/part3/04-agent-runtime.md` | 200 | 151 | 保留已发布片段 URL，维护未知外部深链兼容性 |
| `books/ai-book/src/part3/05-skills-tools-mcp-connectors.md` | 209 | 184 | 保留已发布片段 URL，维护未知外部深链兼容性 |
| `books/ai-book/src/part3/06-agent-governance-optimization.md` | 58 | 43 | 保留已发布片段 URL，维护未知外部深链兼容性 |
| `books/ai-book/src/part4/01-coding-agent-systems.md` | 7 | 6 | 保留已发布片段 URL，维护未知外部深链兼容性 |
| `books/ai-book/src/part4/03-openclaw-architecture.md` | 1 | 1 | 保留已发布片段 URL，维护未知外部深链兼容性 |
| `books/ai-book/src/part4/04-hermes-agent-architecture.md` | 1 | 1 | 保留已发布片段 URL，维护未知外部深链兼容性 |

合计：764 个非参考资料锚点。未引用数量按实际片段引用统计；不通过给本清单添加片段链接来人为归零。


## 第 23、24 章六部分目录重组

2026-12-09，按作者批准的“正文最多六个二级标题、每组最多六个三级标题”重组两章。第 23 章原有 74 个、第 24 章原有 82 个标题片段（均含参考资料入口）全部保留：旧正文标题 ID 作为对应原文处的显式兼容锚点，参考资料标题继续生成原有 ID。它们保留的是已发布的标题链接，不是新增的技术论点或人为站内引用。

正文中的可见节号同步指向新目录，既有 href 的片段可继续通过别名到达原内容。原有 764 个手写非参考资料锚点不受本次重组影响。完整旧标题到新小节映射及逐段保留核对记录位于执行目录 `t6/mapping.json`。
