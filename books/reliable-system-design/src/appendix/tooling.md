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

`book.toml` 的 `[preprocessor.mermaid]` 调用 `python3 ../../tools/mermaid-preprocessor.py`，把 Mermaid 围栏转成 HTML 容器。`additional-js` 再加载书稿目录中的 `mermaid.min.js` 和 `mermaid-init.js`，由浏览器渲染。预处理命令的相对路径按书稿根目录解释。

mdBook 构建成功只能证明 HTML 生成成功，不能代替浏览器里的 Mermaid 验证。若页面显示原始 Mermaid 代码，检查 Python 和预处理器是否可用；若容器已生成但图为空，检查脚本加载、浏览器错误与图形语法。配置允许预处理器可选执行，因此不能忽略构建日志中的预处理警告。

修改校验器时执行：

```bash
python3 -I -m unittest discover -s tools -p 'test_check_reliable_system_design.py' -v
```

发布前还需按仓库 `AGENTS.md` 执行站点测试、两本书的构建与生成链接检查。书稿源码、图表与静态资源是构建输入，生成目录不作为另一份正文维护。
