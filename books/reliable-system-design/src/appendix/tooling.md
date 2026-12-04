# 附录 C：工具与构建说明

## mdBook

```mermaid
flowchart LR
 A1["mdBook的约束"] --> B1["mdBook的机制"]
 B1 --> C1["mdBook的验证"]
```


与仓库内其他 mdBook 相同：安装 [mdBook](https://github.com/rust-lang/mdBook)，可选安装 `mdbook-mermaid` 以渲染 Mermaid。

```bash
cd books/reliable-system-design
mdbook build
mdbook serve
```

## Mermaid

```mermaid
flowchart LR
 A2["Mermaid的约束"] --> B2["Mermaid的机制"]
 B2 --> C2["Mermaid的验证"]
```


`book.toml` 中 `additional-js` 指向与 `book.toml` 同目录下的 `mermaid.min.js` 与 `mermaid-init.js`；Mermaid 代码块由 `tools/mermaid-preprocessor.py` 统一预处理。若升级版本，请同步检查这两个静态文件。
