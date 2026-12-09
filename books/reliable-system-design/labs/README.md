## 运行范围

样例唯一来源为 `../src/` 的活动 Markdown。验证程序在 `../scripts/verify_examples.py`，通过仓库根目录的 npm 命令运行，不复制正文代码到 labs。

```bash
python3 -I books/reliable-system-design/scripts/test_verify_examples.py
npm run check:reliable-system-design:examples
```

第一条验证提取和失败处理；第二条严格解析全书完整 JSON，并检查库存章六个完整 DDL 和唯一 Lua 围栏。缺少或重复目标 DDL、缺少 Lua、未闭合目标围栏及非法 JSON 均失败。所有非 Mermaid 代码围栏仍由书稿检查器检查语言标识。

## 隔离实例

集成模式只允许专用测试实例。它以 root 创建随机 `rsd_examples_*` 数据库并在 finally 删除；Redis 只操作带随机 hash tag 的三个自有键并在 finally 删除，不运行 FLUSHDB。进程被强制中断时需销毁该次专用实例，不能连接共享服务或生产环境。

```bash
RSD_EXAMPLE_SERVICES=isolated \
RSD_MYSQL_PORT=33369 RSD_REDIS_PORT=16389 \
npm run check:reliable-system-design:examples -- --integration
```

MySQL 和 Redis 必须已在指定回环端口启动；命令不会替用户启动服务。可用 `RSD_MYSQL_BIN`、`RSD_REDIS_CLI` 指定客户端，或用 `RSD_MYSQL_SOCKET`、`RSD_REDIS_SOCKET` 指定专用 Unix socket。MySQL 使用专用实例的无密码 root；不提供生产凭证接口。缺客户端、连不上或行为不符会失败，不静默跳过。

CI validate 使用 `mysql:8.0.44`、`redis:7.0.8` 服务；本地已实测 MySQL 8.0.24 与 Redis 7.0.8。MySQL 要求 8.0.16+ 或 8.4，确保 CHECK 约束实际执行。固定镜像版本的托管结果以对应工作流为准。

## 行为覆盖及边界

- MySQL：六个DDL建表，无日期业务键和同日期业务键拒绝重复、不同日期可共存，六个库存桶均拒绝负数，合法预占迁移保持数量。总量守恒由该迁移用例验证，不宣称已有数据库守恒 CHECK。
- Redis：SCRIPT LOAD、首次预占、同操作重放、参数冲突、到期索引及无TTL标记；库存不足、旧epoch、冻结单元、损坏计数器、非法数量或操作身份拒绝时不创建标记及索引、不改变数量。
- JSON：语法及标准数字校验，不等同于业务 Schema 验证。

SQL片段、Go用例骨架和伪代码需要应用上下文，不属于本轮可独立运行集合。单实例用例不模拟Cluster跨槽、主从切换、Redis/MySQL跨系统提交、网络故障或性能指标。
