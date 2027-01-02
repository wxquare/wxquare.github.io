# wxquare.github.io

> 一个长期维护的技术博客与知识库，重点关注系统设计与后端架构，以及 AI Engineering 与 Agent 系统工程。

## 核心入口

| 入口 | 说明 |
|------|------|
| [在线博客](https://wxquare.github.io) | 浏览完整博客内容与专题导航 |
| [公开参考资料库](./source/library/index.md) | 浏览公开且适合公开保存的第三方技术资料及原始来源 |
| [AI Engineering：大模型与智能体系统工程](https://wxquare.github.io/ai-engineering/) | 从模型原理、基础设施到 Agent 应用与生产治理的系统化专题 |
| [AGENTS.md](./AGENTS.md) | 仓库内 Agent 内容开发、维护边界与人机协作规范 |
| [文章审查与质量评分标准](./docs/review-checklist.md) | Review checklist、发布门槛、六维评分与统一评审报告 |
| [CONTRIBUTING.md](./CONTRIBUTING.md) | 开源贡献流程与改动边界 |
| [系统设计方法与案例分析](https://wxquare.github.io/reliable-system-design/) | 系统设计方法、业务建模、架构取舍与案例分析 |

## 精选内容

- [AI Agent 工作流工程实践](./source/_posts/AI/02-ai-agent-workflow-practice.md)
- [Agent Harness 学习与实践](./source/_posts/AI/09-agent-harness-study.md)
- [订单技术方案写作与设计评审](./source/_posts/system-design/01-system-design-methodology.md)
- [系统可靠性工程](./source/_posts/system-design/06-system-reliability-engineering.md)
- [计价领域的 DDD 实战](./source/_posts/system-design/04-ddd-pricing-practice.md)
- [搜索系统设计与容量推导](https://wxquare.github.io/reliable-system-design/02-ecommerce/09-search.html)

## 内容地图

### 系统设计与后端架构

围绕业务边界、系统拆分、数据一致性、可靠性工程和架构治理展开，覆盖 MySQL、Redis、Kafka、Elasticsearch、Kubernetes，以及商品、库存、计价、订单、支付等核心系统。

### AI 与 Agent 工程实践

关注大模型能力边界、Prompt Engineering、Context Engineering、Harness Engineering，以及 Tool Calling、MCP、RAG、Memory、Evals、Guardrails 和 Agent 平台化落地。

### 电商架构与性能优化

以电商链路为高密度样本，讨论首页、搜索、详情、购物车、计价、订单、支付、供应商同步与 B2B2C 平台演进，沉淀可公开复用的技术案例与架构实践。

### 计算机基础

补充操作系统、网络、Shell、Python、C++、Go 等基础能力，帮助把系统设计、工程实现和编码实践串起来。

### 公开资料库

`source/library/` 是统一资料根目录，按 books、papers、slides、presentations、other 组织内容：`slides/` 保存第三方演示资料，`presentations/` 保存本人创作或确认可公开的第一方演示资料。每条记录都包含来源、再分发说明和本地路径；无法确认重新托管边界的资料只保留原始链接。Other 只接收经批准且类型边界明确的补充资料。`source/booklist/` 是已阻塞的只读遗留目录，`source/pdf/` 不含活动源文件；旧 `/presentations/`、`/pdf/k8s-network.pdf` 和 `/ecommerce-book/` URL 由构建期 alias 兼容，其中 `/ecommerce-book/` 跳转到 `/booklist/`。博客与资料库只介绍或引用实验，不存放实验源码。

## 本地运行

### 环境要求

- Node.js 20（`.nvmrc`）
- npm >= 10
如果使用 nvm，可在仓库根目录执行以下命令切换到项目要求的 Node.js 版本：

```bash
nvm use
```

### 常用命令

```bash
# 安装依赖
npm install

# 启动本地预览服务器
npm run server

# 生成静态文件
npm run build

# 构建完整发布树并启动本地预览（端口 3000）
npm run server:site

# 清理缓存
npm run clean
```

Hexo 输出到 `public/`。运行 `npm run clean && npm run build` 构建完整博客。
两本书稿已分别独立，旧 `/ai-book/` 与 `/reliable-system-design/` 地址仅由构建期生成兼容跳转。

`npm run server` 访问博客：

```text
http://localhost:4000
```

`npm run server:site` 访问完整博客发布树：

```text
http://localhost:3000
```

### GitHub Actions 部署

`.github/workflows/deploy-site.yml` 在 `hexo` 推送或手动触发时执行站点测试、Hexo 构建和链接检查，然后发布已验证的 `public/`。不再构建或发布书稿正文。

旧书稿首页与章节入口分别跳转到 [AI Engineering](https://wxquare.github.io/ai-engineering/) 和 [可靠系统设计](https://wxquare.github.io/reliable-system-design/)，两个独立项目各自维护自动部署。

## 仓库结构

```text
.
├── source/
│   ├── _posts/                  # 博客文章
│   ├── about/                   # 联系页（仅邮箱）
│   ├── diagrams/                # 图表源文件
│   ├── library/                 # 公开参考资料与演示资料目录
│   │   ├── books/
│   │   ├── papers/
│   │   ├── slides/
│   │   ├── presentations/
│   │   ├── other/
│   │   └── index.md
├── scripts/                     # 共用构建、校验与预处理脚本
├── docs/                        # 规划、设计与过程文档
├── _config.yml                  # Hexo 配置
└── package.json                 # 项目依赖与脚本
```

### 共用脚本

根目录 `scripts/` 下的脚本用于仓库级构建和校验，不承担博客业务逻辑：

- `tools/pre-commit-check.sh`：检查暂存 Markdown，并验证 Hexo 构建，避免错误内容进入提交。

注意：Hexo 会递归加载 `scripts/` 下的文件，因此非 Hexo 插件脚本统一放在根目录 `tools/`，并通过 npm 显式调用。

## 写作与维护约定

### Front Matter

每篇文章必须包含：

```yaml
---
title: 文章标题
date: YYYY-MM-DD
categories:
  - 分类1
  - 分类2
tags:
  - tag1
  - tag2
---
```

### 基本规范

- 分类层级最多 2 层。
- 标签使用小写，多个词用连字符连接，如 `deep-learning`。
- 中文文章使用中文标点，英文文章使用英文标点。
- 代码块必须指定语言。
- 中英文之间保留空格。
- 图片使用相对路径，不要使用绝对路径。

### 常见陷阱

1. 修改 `_config.yml` 后必须重启本地服务。
2. 新增文章后建议先运行 `npm run clean`。
3. 提交前运行 `npm test`、`npm run build` 和 `npm run check:links`，确认博客与旧入口跳转正常。
4. Front Matter 中 `date` 必须是字符串，不能写成对象。

### 相关说明

- Hexo 配置与博客搭建记录见 [使用 Hexo 与 GitHub Pages 搭建博客：双分支部署与日常维护](./source/_posts/other/01-hexo-github-pages-blog-setup.md)。

## 许可证

本项目采用 MIT 许可证。详见 `LICENSE`。
