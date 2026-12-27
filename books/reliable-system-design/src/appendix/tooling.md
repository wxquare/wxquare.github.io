# 附录 C：工具与构建说明

## 环境与依赖

书稿使用 **mdBook 0.5.2** 与 Python 3 标准库。CI 在 `.github/workflows/deploy-site.yml` 固定 mdBook 版本；Mermaid 使用仓库随附的 **11.6.0** 浏览器资源，不需要另装 `mdbook-mermaid`。升级时同时检查预处理器、静态脚本和图形渲染。

从仓库根目录检查环境并构建：

```bash
mdbook --version
python3 --version
python3 -I tools/check-reliable-system-design.py
mdbook build books/reliable-system-design
```

`mdbook --version` 应输出 `mdbook v0.5.2`。安装方式见 [mdBook 官方说明](https://rust-lang.github.io/mdBook/guide/installation.html)；使用预编译包时选择 0.5.2，已有 Rust 工具链也可执行 `cargo install mdbook --version 0.5.2 --locked`。Python 只调用标准库，无需安装 pip 依赖。

开发预览使用：

```bash
mdbook serve books/reliable-system-design
```

默认构建产物位于 `books/reliable-system-design/book/`。其中 `index.html` 是阅读入口，`print.html` 是全书打印页面，可用浏览器打印；专门的 PDF 排版和导出工具不属于当前构建链路。

## Mermaid 与构建验证

活动章节、读者入口和附录均由书稿校验器检查标题数量：通常每份文档最多 6 个二级标题，第 12 章“秒杀系统设计”单独允许 7 个；每个二级标题下仍最多 6 个三级标题；小结和参考资料计入，超限返回非零。代码块和注释中的示例标题不计入。结构通过后，仍需人工检查合并后的论证、故障路径和图文一致性。

`book.toml` 的 `[preprocessor.mermaid]` 调用 `python3 ../../tools/mermaid-preprocessor.py`，把 Mermaid 围栏转成 HTML 容器。`additional-js` 再加载书稿目录中的 `mermaid.min.js` 和 `mermaid-init.js`，由浏览器渲染。预处理命令的相对路径按书稿根目录解释。

mdBook 构建成功只能证明 HTML 生成成功，不能代替浏览器里的 Mermaid 验证。若页面显示原始 Mermaid 代码，检查 Python 和预处理器是否可用；若容器已生成但图为空，检查脚本加载、浏览器错误与图形语法。配置允许预处理器可选执行，因此不能忽略构建日志中的预处理警告。

章节检查器将两项确定格式作为错误：首个二级标题前缺少带可见正文的「本章结论」或「一页结论」引用块，以及代码围栏未标语言。引用块可写作 `> **本章结论**：先持久化业务事实，再确认处理结果。`，纯文本围栏使用 `text`。这些错误进入 JSON 的 `errors`，命令返回非零。清单、反模式、表格、ADR 的启发式检查，以及核心字数距下限不足 500 字的提示，仍进入 `warnings`，单独出现时返回 0；标题关键词不能证明内容可执行或技术判断正确。

修改校验器时执行：

```bash
python3 -I -m unittest discover -s tools -p 'test_check_reliable_system_design.py' -v
```

发布前还需按仓库 `AGENTS.md` 执行站点测试、两本书的构建与生成链接检查。书稿源码、图表与静态资源是构建输入，生成目录不作为另一份正文维护。

## 代码样例验证

第 12 章的令牌桶与精确滑动窗口脚本直接从正文提取，由 `npm run check:reliable-system-design:rate-limit -- --redis-server /path/to/redis-server` 验证。需要 Redis 7.0 或更高版本；验证器在 `.agents/work/` 创建只监听私有 Unix Socket 的临时实例，不连接现有业务 Redis，结束时关闭实例并清理临时文件。2026-12-27 在 Redis 7.0.15 上通过 29 项行为检查，覆盖并发上限、窗口边界、冻结不续期、逻辑请求重放、令牌补充、TTL、类型与参数校验和时钟回拨保护；不据此宣称完成 Cluster 故障切换或生产容量验证。

样例验证直接提取活动章节的代码围栏，不维护第二份 SQL 或 Lua。`npm run check:reliable-system-design:examples` 严格解析完整 JSON，并确认库存章待验证 DDL 和 Lua 存在；加 `-- --integration` 后，在专用 MySQL、Redis 实例执行建表、身份/绑定、并发预占、终结互斥/租约接管、券码槽位、六桶恢复及截止/可见性用例。具体环境配置和覆盖范围见仓库中的 `books/reliable-system-design/labs/README.md`。CI 使用 MySQL 8.0.44 与 Redis 7.0.8；2026-12-09 本地验证使用 MySQL 8.0.24（REPEATABLE READ）与 Redis 7.0.8，未把本地通过等同于已经完成托管运行。

测试区分完整代码与需要应用上下文的片段：DDL 验证建表、日期唯一性与负数约束；Lua 验证语法、正常预占、幂等重放及拒绝分支不写入。五个命名 SQL 片段由验证器提供固定参数、表和事务上下文执行；它们不是独立应用。Go 教学骨架和其他未命名事务片段不宣称已运行。单实例检查不能证明 Redis Cluster 故障恢复、跨系统原子提交或生产环境性能。
