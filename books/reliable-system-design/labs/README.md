## 运行范围

样例唯一来源为 `../src/` 的活动 Markdown。验证程序在 `../scripts/verify_examples.py`，通过仓库根目录的 npm 命令运行，不复制正文代码到 labs。

```bash
python3 -I books/reliable-system-design/scripts/test_verify_examples.py
npm run check:reliable-system-design:examples
```

第一条验证提取和失败处理；第二条严格解析全书完整 JSON，并检查库存章六个完整 DDL 和唯一 Lua 围栏。缺少或重复目标 DDL、缺少 Lua、未闭合目标围栏及非法 JSON 均失败。Redis 键从正文命名契约提取并检查同一 hash tag；五个命名 SQL 围栏（Reserve、Bind、Confirm、Release、券码预占）缺失或重复也失败。所有非 Mermaid 代码围栏仍由书稿检查器检查语言标识。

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

- MySQL：六个 DDL 建表、日期业务键与六桶非负约束；创单前按意图预占、同内容不同意图、同身份异参唯一约束、Bind 重放/改绑冲突、释放后新授权轮次。两个会话先观察 InnoDB 实际锁等待，再执行正文 Reserve；确认/释放按两种顺序验证互斥，过期租约和旧版本不得释放，新所有者可接管；券码稳定槽位阻止重试锁第二个码，旧 epoch 不得取新码；六桶 Ledger 包含失效与调账恢复。总量守恒不宣称已有数据库 CHECK。
- MySQL 授时与可见性：确认等锁跨过截止，获锁后用新语句取时应拒绝；RR 旧快照可在唯一键冲突后仍查不到获胜行，结束原事务再读取可见。所有场景使用任务自有随机数据库，拒绝分支检查余额与状态。
- Redis：SCRIPT LOAD、首次预占、同操作重放、参数冲突、到期索引及无TTL标记；库存不足、旧epoch、冻结单元、损坏计数器、非法数量或操作身份拒绝时不创建标记及索引、不改变数量。
- JSON：语法及标准数字校验，不等同于业务 Schema 验证。

五个命名 SQL 片段由验证器绑定固定测试参数、准备表和必要事务上下文后执行；它们不是可独立部署的服务。其余 SQL、Go 骨架、发布流程与跨域伪代码仍需应用上下文，不宣称已执行。Redis 键同 tag 检查不能代替真实 Cluster 实验；单实例用例不模拟主从切换、Redis/MySQL 跨系统原子提交、渠道回调乱序或生产性能。关闭/迟到扣款、取消屏障、世代迁移、商品多源投影、购物车跨槽合并采用正文交错推演，不能把这些推演计为分布式故障注入通过。

2026-12-09 在任务专用 Unix socket 实例验证 MySQL 8.0.24（REPEATABLE READ）与 Redis 7.0.8；CI 仍固定 MySQL 8.0.44 / Redis 7.0.8，本地通过不表示对应提交的托管 CI 已运行。
