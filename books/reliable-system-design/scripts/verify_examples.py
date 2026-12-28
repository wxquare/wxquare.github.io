#!/usr/bin/env python3
"""Validate examples extracted from the active manuscript, without copied code.

Integration requires explicitly designated, disposable MySQL/Redis services.
The harness supplies application branches and assertions; business SQL/Lua is
always extracted from chapter 5 rather than maintained in a second source.
"""
import argparse
import concurrent.futures
import importlib.util
import hashlib
import json
import os
import re
import subprocess
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "books/reliable-system-design/src"
INVENTORY = SOURCE / "chapters/05-inventory-system-reliable-write-invariants.md"
SPEC = importlib.util.spec_from_file_location("book_checker", ROOT / "tools/check-reliable-system-design.py")
CHECKER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECKER)
TABLES = ("baseline_stock", "baseline_reservation", "baseline_ledger",
          "inventory_document_tab", "inventory_outbox_tab", "stock_balance_tab", "stock_ledger_tab")
SQL_NAMES = ("baseline-reserve", "baseline-rejection", "baseline-terminal", "document-init", "document-result",
             "relay-claim", "quantity-posting", "adjust-posting")
LUA_NAMES = ("inventory-mutate", "inventory-adjust", "booking-cleanup")


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def examples(text, language):
    result = []
    for kind, lang, content, line, closed in CHECKER.markdown_blocks(text):
        if kind == "fence" and lang == language:
            if not closed:
                raise ValueError(f"第{line}行 {language} 围栏未闭合")
            result.append((line, content))
    return result


def inventory_ddl(text):
    found = {name: [] for name in TABLES}
    for line, content in examples(text, "sql"):
        match = re.match(r"\s*CREATE\s+TABLE\s+(\w+)\s*\(", content, re.I)
        if match and match[1] in found:
            found[match[1]].append((line, content))
    for name, blocks in found.items():
        if len(blocks) != 1:
            raise ValueError(f"{name} DDL必须恰好出现一次，实际{len(blocks)}")
    return [found[name][0][1] for name in TABLES]


def named_example(text, language, name):
    marker = "-- rsd-example: " + name
    blocks = [content for _, content in examples(text, language) if marker in content.splitlines()]
    if len(blocks) != 1:
        raise ValueError(f"{language}样例{name}必须恰好出现一次，实际{len(blocks)}")
    return blocks[0]


def named_sql(text, name):
    return named_example(text, "sql", name)


def inventory_lua(text, name="inventory-mutate"):
    return named_example(text, "lua", name)


def redis_keys(text, unit, reservation):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", unit) or not re.fullmatch(r"[A-Za-z0-9_-]+", reservation):
        raise ValueError("Redis测试身份必须是安全的单段标识")
    blocks = [c for _, c in examples(text, "text")
              if c.splitlines() and c.splitlines()[0] == "rsd-contract: redis-keys"]
    if len(blocks) != 1:
        raise ValueError("Redis键契约必须恰好出现一次")
    templates = blocks[0].splitlines()[1:]
    if len(templates) != 3 or any(re.findall(r"\{([^{}]+)\}", k) != ["item_id"] for k in templates):
        raise ValueError("Redis键必须列出三个同item_id hash tag的键")
    keys = [k.replace("{item_id}", "{" + unit + "}").replace("<booking_id>", reservation) for k in templates]
    if len(set(keys)) != 3 or any(re.findall(r"\{([^{}]+)\}", k) != [unit] for k in keys):
        raise ValueError("Redis键冲突或hash tag不一致")
    return keys


def check_json(text):
    def invalid_constant(value):
        raise ValueError(f"JSON不允许{value}")

    def object_pairs(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError(f"JSON重复字段{key}")
            obj[key] = value
        return obj

    blocks = examples(text, "json")
    for line, content in blocks:
        try:
            json.loads(content, parse_constant=invalid_constant, object_pairs_hook=object_pairs)
        except ValueError as error:
            raise ValueError(f"第{line}行JSON无效：{error}") from error
    return len(blocks)


def check_inventory_events(text):
    count = 0
    for _, content in examples(text, "json"):
        event = json.loads(content)
        if "event_content_hash" not in event:
            continue
        fields = [event["schema_version"], event["event_id"], event["event_type"], event["document_id"],
                  event["booking_id"], event["order_id"], event["item_id"], event["quantity"],
                  *[event["delta"][key] for key in ("total", "available", "booking", "sold")],
                  event["request_hash"], event["occurred_at"]]
        values = [str(value).encode("utf-8") for value in fields]
        encoded = b"".join(str(len(value)).encode("ascii") + b":" + value for value in values)
        require(hashlib.sha256(encoded).hexdigest() == event["event_content_hash"], "库存事件示例摘要与正文合同不一致")
        count += 1
    require(count > 0, "库存章必须提供至少一个可核验的完整事件")
    return count


def run(command, content=None):
    return subprocess.run(command, input=content, text=True, capture_output=True, timeout=60)


def sql_literal(value):
    if value is None:
        return "NULL"
    if isinstance(value, int):
        return str(value)
    # ANSI single quote doubling; test fixtures never contain backslashes.
    require("\\" not in str(value), "测试绑定值不得含反斜线")
    return "'" + str(value).replace("'", "''") + "'"


def bind_sql(template, parameters):
    code = re.sub(r"--[^\n]*", "", template)
    return re.sub(r":([a-z_]+)", lambda m: sql_literal(parameters[m[1]]), code)


def verify_mysql(ddls, manuscript):
    command = [os.environ.get("RSD_MYSQL_BIN", "mysql"), "--no-defaults", "--batch", "--skip-column-names"]
    if os.environ.get("RSD_MYSQL_SOCKET"):
        command += ["--protocol=SOCKET", "--socket=" + os.environ["RSD_MYSQL_SOCKET"]]
    else:
        command += ["--protocol=TCP", "--host=127.0.0.1", "--port=" + os.environ.get("RSD_MYSQL_PORT", "3306")]
    command += ["--user=root", "--connect-timeout=5", "--init-command=SET SESSION innodb_lock_wait_timeout=10"]
    database = "rsd_inventory_" + uuid.uuid4().hex

    def sql(statement, expected_error=None, use_database=True):
        result = run(command + ([database] if use_database else []), statement)
        if expected_error is not None:
            require(result.returncode != 0 and f"ERROR {expected_error} " in result.stderr, result.stderr or result.stdout)
        else:
            require(result.returncode == 0, result.stderr)
        return result.stdout.strip()

    version = sql("SELECT VERSION();", use_database=False)
    require(re.match(r"8\.(?:0\.(?:1[6-9]|[2-9]\d)|4\.)", version), f"需要MySQL8.0.16+或8.4，实际{version}")
    sql(f"CREATE DATABASE `{database}`;", use_database=False)
    try:
        sql("\n".join(ddls))
        sql("INSERT INTO baseline_stock VALUES (1,1,1,0,0,0);")
        sql("UPDATE baseline_stock SET available=-1 WHERE item_id=1;", expected_error=3819)
        require(sql("SELECT available FROM baseline_stock WHERE item_id=1;") == "1", "非法更新改变了基线余额")

        def reserve(order):
            params = dict(order_id=order, booking_id="b" + order, item_id=1, quantity=1,
                          request_hash="a" * 64, event_id=order + ":RESERVE")
            code = bind_sql(named_sql(manuscript, "baseline-reserve"), params)
            # Application's RowsAffected==1 guard, before the next SQL statement.
            code = code.replace("INSERT INTO baseline_ledger", "INSERT INTO rsd_assert VALUES (ROW_COUNT());\nINSERT INTO baseline_ledger")
            return "CREATE TEMPORARY TABLE rsd_assert (ok INT CHECK(ok=1));\n" + code

        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda o: run(command + [database], reserve(o)), ("o1", "o2")))
        require(sum(r.returncode == 0 for r in results) == 1, "最后一件并发预占必须仅一方成功")
        require(all(r.returncode == 0 or "ERROR 3819 " in r.stderr for r in results), "失败方必须因应用余量守卫回滚")
        require(sql("SELECT CONCAT(available,',',booking,',',sold) FROM baseline_stock;") == "0,1,0", "预占数量错误")
        require(sql("SELECT COUNT(*) FROM baseline_reservation;") == "1", "失败事务留下了预占记录")
        winner = sql("SELECT order_id FROM baseline_reservation;")
        sql(reserve(winner), expected_error=1062)
        require(sql("SELECT COUNT(*) FROM baseline_ledger;") == "1", "重复预占新增流水")

        def terminal(action):
            params = dict(order_id=winner, item_id=1, quantity=1, action=action,
                          terminal_status="CONFIRMED" if action == "CONFIRM" else "RELEASED",
                          event_id=winner + ":" + action,
                          sold_add=int(action == "CONFIRM"), available_add=int(action == "RELEASE"))
            code = bind_sql(named_sql(manuscript, "baseline-terminal"), params)
            guard = ("INSERT INTO rsd_assert SELECT COUNT(*) FROM baseline_reservation "
                     "WHERE order_id=" + sql_literal(winner) + " AND status='RESERVED';\n")
            code = code.replace("UPDATE baseline_stock", guard + "UPDATE baseline_stock")
            return "CREATE TEMPORARY TABLE rsd_assert (ok INT CHECK(ok=1));\n" + code

        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(lambda a: run(command + [database], terminal(a)), ("CONFIRM", "RELEASE")))
        require(sum(r.returncode == 0 for r in outcomes) == 1, "确认释放必须互斥")
        require(all(r.returncode == 0 or "ERROR 3819 " in r.stderr for r in outcomes), "终态失败方未按守卫回滚")
        require(sql("SELECT COUNT(*) FROM baseline_ledger WHERE action<>'RESERVE';") == "1", "出现两个终态流水")

        denied = dict(order_id="denied", booking_id="b_denied", item_id=1, quantity=2,
                      request_hash="a" * 64, event_id="denied:RESERVE")
        prefix = bind_sql(named_sql(manuscript, "baseline-reserve"), denied).split("INSERT INTO baseline_ledger")[0]
        refusal = bind_sql(named_sql(manuscript, "baseline-rejection"), denied)
        sql("CREATE TEMPORARY TABLE rsd_assert(ok INT CHECK(ok=1));\n" + prefix +
            "INSERT INTO rsd_assert VALUES(IF(ROW_COUNT()=0,1,0));\n" + refusal)
        require(sql("SELECT status FROM baseline_reservation WHERE order_id='denied';") == "FAILED", "拒绝未持久化")
        require(sql("SELECT COUNT(*) FROM baseline_ledger WHERE order_id='denied';") == "0", "拒绝产生数量流水")

        # Full quantity transaction is executed from its active Markdown fence.
        sql("INSERT INTO stock_balance_tab VALUES(1,10,10,0,0,0,1);")
        init = dict(order_id="combo1", booking_id="combo_b1", item_id=1, quantity=2,
                    request_hash="a" * 64, deadline=2000000000, channel="TEST", now=1)
        sql(bind_sql(named_sql(manuscript, "document-init"), init))
        doc = int(sql("SELECT document_id FROM inventory_document_tab;"))
        event = f"INV:{doc}:RESERVE"
        result = dict(document_id=doc, new_status="RESERVED", old_status="INIT", result_json='{"state":"RESERVED"}',
                      expected_version=0, event_id=event, item_id=1, action="RESERVE", content_hash="b" * 64,
                      payload='{"quantity":2}', now=2)
        sql(bind_sql(named_sql(manuscript, "document-result"), result))
        posting = dict(document_id=doc, item_id=1, event_id=event, reserve_event=event,
                       confirm_event=f"INV:{doc}:CONFIRM", release_event=f"INV:{doc}:RELEASE",
                       total_after=10, available_before=10, available_after=8,
                       booking_before=0, booking_after=2, sold_before=0, sold_after=0,
                       expected_version=0, order_id="combo1", action="RESERVE", quantity=2,
                       available_delta=-2, booking_delta=2, sold_delta=0, content_hash="b" * 64, now=3)
        code = bind_sql(named_sql(manuscript, "quantity-posting"), posting)
        guarded = code.replace("INSERT INTO stock_ledger_tab", "INSERT INTO rsd_assert VALUES(ROW_COUNT());\nINSERT INTO stock_ledger_tab")
        # Break the event hash only for closing: updates + ledger must roll back.
        broken = guarded.replace("AND event_content_hash='" + "b" * 64 + "'", "AND event_content_hash='" + "c" * 64 + "'")
        broken = broken.replace("COMMIT;", "INSERT INTO rsd_assert VALUES(ROW_COUNT());\nCOMMIT;")
        sql("CREATE TEMPORARY TABLE rsd_assert(ok INT CHECK(ok=1));\n" + broken, expected_error=3819)
        require(sql("SELECT available_stock FROM stock_balance_tab;") == "10", "关单失败未回滚余额")
        require(sql("SELECT COUNT(*) FROM stock_ledger_tab;") == "0", "关单失败未回滚流水")
        sql("CREATE TEMPORARY TABLE rsd_assert(ok INT CHECK(ok=1));\n" + guarded)
        require(sql("SELECT status FROM inventory_outbox_tab;") == "PROCESSED", "完成状态未提交")
        require(sql("SELECT available_stock FROM stock_balance_tab;") == "8", "数量入账不正确")
        sql("CREATE TEMPORARY TABLE rsd_assert(ok INT CHECK(ok=1));\n" + guarded, expected_error=3819)
        require(sql("SELECT version FROM stock_balance_tab;") == "1", "旧CAS版本产生副作用")
        # Force a ledger conflict after a successful CAS; whole transaction rolls back.
        conflict = guarded.replace("version=0", "version=1")
        sql("CREATE TEMPORARY TABLE rsd_assert(ok INT CHECK(ok=1));\n" + conflict, expected_error=1062)
        require(sql("SELECT version FROM stock_balance_tab;") == "1", "流水冲突未回滚CAS")
        print(f"PASS MySQL {version}: 7 DDL、最后一件并发、终态竞争、CAS/流水/关单回滚", flush=True)
    finally:
        sql(f"DROP DATABASE `{database}`;", use_database=False)


def verify_redis(manuscript):
    command = [os.environ.get("RSD_REDIS_CLI", "redis-cli"), "--raw"]
    if os.environ.get("RSD_REDIS_SOCKET"):
        command += ["-s", os.environ["RSD_REDIS_SOCKET"]]
    else:
        command += ["-h", "127.0.0.1", "-p", os.environ.get("RSD_REDIS_PORT", "6379")]

    def redis(*args):
        result = run(command + list(map(str, args)))
        require(result.returncode == 0 and not re.match(r"^(?:ERR |WRONGTYPE |NOSCRIPT |OOM |MISCONF )", result.stdout), result.stdout + result.stderr)
        return result.stdout.rstrip("\n")

    token = "rsd_" + uuid.uuid4().hex
    stock, booking, protect = redis_keys(manuscript, token, "b1")
    keys = [stock, booking, protect, booking + "_adjust"]
    sha = {n: redis("SCRIPT", "LOAD", inventory_lua(manuscript, n)) for n in LUA_NAMES}
    digest = "a" * 64
    due = int(redis("TIME").splitlines()[0]) + 3600

    def reset():
        redis("DEL", *keys)
        redis("HSET", stock, "total", 10, "available", 10, "booking", 0, "sold", 0, "status", "ACTIVE")

    def mutate(action="RESERVE", qty="2", rh=digest, ah=digest, deadline=None):
        return redis("EVALSHA", sha["inventory-mutate"], 3, stock, booking, protect,
                     action, "1", "b1", "o1", token, qty, rh, ah, str(due if deadline is None else deadline)).splitlines()

    def buckets():
        return redis("HMGET", stock, "available", "booking", "sold").splitlines()

    try:
        reset()
        require(mutate()[:2] == ["OK", "RESERVED"], "首次预占失败")
        require(mutate()[:2] == ["REPLAY", "RESERVED"] and buckets() == ["8", "2", "0"], "重复预占重复扣减")
        require(mutate(qty="3")[0] == "CONFLICT", "同号异参未拒绝")
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(mutate, ("CONFIRM", "RELEASE")))
        require(sum(o[0] == "OK" for o in outcomes) == 1 and sum(o[0] == "CONFLICT" for o in outcomes) == 1,
                "终态未互斥")
        state = redis("HGET", booking, "status")
        action = "CONFIRM" if state == "CONFIRMED" else "RELEASE"
        require(mutate(action)[:2] == ["REPLAY", state], "终态重放失败")
        require(mutate()[:2] == ["REPLAY", "RESERVED"], "终态后原预占结果被覆盖")
        for qty in ("0", "-1", "1.5", "01", "1000000000001"):
            reset()
            require(mutate(qty=qty)[0] == "ERROR" and buckets() == ["10", "0", "0"], "非法数量产生副作用")
        reset()
        require(mutate(qty="11")[:2] == ["REJECTED", "INSUFFICIENT"], "无货未固定拒绝")
        redis("HSET", stock, "total", 20, "available", 20)
        require(mutate(qty="11")[:2] == ["REJECTED", "INSUFFICIENT"], "补货改变原拒绝")
        reset()
        require(mutate(deadline=1)[:2] == ["REJECTED", "DEADLINE"], "截止未拒绝")
        reset()
        require(mutate("CONFIRM")[0] == "UNKNOWN", "凭证缺失被当成未执行")
        redis("SET", protect, "guard")
        require(mutate()[:2] == ["DEFER", "PROTECTED"] and buckets() == ["10", "0", "0"], "保护未生效")
        redis("DEL", protect)
        redis("HSET", stock, "booking", "0.0")
        require(mutate()[0] == "ERROR" and redis("HGET", stock, "available") == "10", "写前校验失败")
        reset()
        require(redis("EVALSHA", sha["inventory-adjust"], 3, stock, keys[3], protect, "op1", 5, digest).splitlines()[0] == "OK", "调账失败")
        require(redis("EVALSHA", sha["inventory-adjust"], 3, stock, keys[3], protect, "op1", 5, digest).splitlines()[0] == "REPLAY", "调账重放失败")
        require(redis("HGET", stock, "available") == "15", "重复调账")
        reset()
        mutate()
        require(redis("EVALSHA", sha["booking-cleanup"], 1, booking, "1", "b1", "RESERVED", digest, 600000).splitlines()[0] == "ERROR", "未决凭证被清理")
        mutate("CONFIRM")
        require(redis("EVALSHA", sha["booking-cleanup"], 1, booking, "1", "b1", "CONFIRMED", digest, 600000).splitlines()[0] == "OK", "终态清理失败")
        ttl = int(redis("PTTL", booking))
        redis("EVALSHA", sha["booking-cleanup"], 1, booking, "1", "b1", "CONFIRMED", digest, 600000)
        require(0 < int(redis("PTTL", booking)) <= ttl, "终态重试刷新了TTL")
        print("PASS Redis: 原脚本加载、预占、重放、异参、终态竞争、拒绝、保护、调账与清理", flush=True)
    finally:
        redis("DEL", *keys)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--integration", action="store_true", help="在明确标记的专用MySQL/Redis实例运行行为验证")
    parser.add_argument("--redis-only", action="store_true", help="仅运行专用Redis行为验证")
    args = parser.parse_args()
    if args.integration or args.redis_only:
        require(os.environ.get("RSD_EXAMPLE_SERVICES") == "isolated", "仅允许专用隔离实例：设置RSD_EXAMPLE_SERVICES=isolated")
    count = sum(check_json(p.read_text(encoding="utf-8")) for p in CHECKER.discover_chapters(SOURCE).values())
    text = INVENTORY.read_text(encoding="utf-8")
    ddls = inventory_ddl(text)
    check_inventory_events(text)
    for name in SQL_NAMES:
        named_sql(text, name)
    for name in LUA_NAMES:
        inventory_lua(text, name)
    redis_keys(text, "contract_check", "r1")
    print(f"PASS JSON: {count} blocks; inventory: {len(ddls)} DDL + {len(SQL_NAMES)} SQL templates + {len(LUA_NAMES)} Lua extracted", flush=True)
    if args.integration:
        verify_mysql(ddls, text)
    if args.integration or args.redis_only:
        verify_redis(text)


if __name__ == "__main__":
    main()
