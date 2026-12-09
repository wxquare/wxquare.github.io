#!/usr/bin/env python3
"""Validate examples extracted from the active manuscript, without copied code."""

import argparse
import concurrent.futures
import time
import importlib.util
import json
import os
import re
import subprocess
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "books/reliable-system-design/src"
INVENTORY = SOURCE / "part02/13-inventory-system.md"
SPEC = importlib.util.spec_from_file_location("book_checker", ROOT / "tools/check-reliable-system-design.py")
CHECKER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECKER)
TABLES = ("inventory_unit", "stock_balance", "inventory_reservation", "stock_ledger", "inventory_outbox", "inventory_code_00")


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


def inventory_lua(text):
    blocks = examples(text, "lua")
    if len(blocks) != 1:
        raise ValueError(f"库存 Lua 必须恰好出现一次，实际{len(blocks)}")
    return blocks[0][1]


def named_sql(text, name):
    marker = "-- rsd-example: " + name
    blocks = [content for _, content in examples(text, "sql")
              if marker in content.splitlines()]
    if len(blocks) != 1:
        raise ValueError(f"SQL样例{name}必须恰好出现一次，实际{len(blocks)}")
    return blocks[0]


def redis_keys(text, unit, reservation):
    blocks = [content for _, content in examples(text, "text")
              if content.splitlines() and content.splitlines()[0] == "rsd-contract: redis-keys"]
    if len(blocks) != 1:
        raise ValueError("Redis键契约必须恰好出现一次")
    templates = blocks[0].splitlines()[1:]
    if len(templates) != 3:
        raise ValueError("Redis键契约必须列出三个键")
    # Validate templates before substitution: reservation identity must never be a slot tag.
    if any(re.findall(r"\{([^{}]+)\}", key)[:1] != ["inventory_unit_id"] for key in templates):
        raise ValueError("Redis键必须使用同一inventory_unit_id作为hash tag")
    keys = [key.replace("{inventory_unit_id}", "{" + unit + "}")
            .replace("{reservation_id}", reservation) for key in templates]
    if len(set(keys)) != 3 or any(re.findall(r"\{([^{}]+)\}", key) != [unit] for key in keys):
        raise ValueError("Redis键冲突或hash tag不一致")
    return keys


def check_json(text):
    def invalid_constant(value):
        raise ValueError(f"JSON不允许{value}")

    blocks = examples(text, "json")
    for line, content in blocks:
        try:
            json.loads(content, parse_constant=invalid_constant)
        except ValueError as error:
            raise ValueError(f"第{line}行JSON无效：{error}") from error
    return len(blocks)


def run(command, content=None):
    return subprocess.run(command, input=content, text=True, capture_output=True, timeout=60)


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def verify_mysql(ddls, manuscript):
    command = [os.environ.get("RSD_MYSQL_BIN", "mysql"), "--no-defaults", "--batch", "--skip-column-names"]
    if os.environ.get("RSD_MYSQL_SOCKET"):
        command += ["--protocol=SOCKET", "--socket=" + os.environ["RSD_MYSQL_SOCKET"]]
    else:
        command += ["--protocol=TCP", "--host=127.0.0.1", "--port=" + os.environ.get("RSD_MYSQL_PORT", "3306")]
    command += ["--user=root", "--connect-timeout=5", "--init-command=SET SESSION innodb_lock_wait_timeout=10"]

    def sql(statement, database=None, error_code=None):
        result = run(command + ([database] if database else []), statement)
        if error_code:
            require(result.returncode != 0 and f"ERROR {error_code} " in result.stderr,
                    f"预期MySQL错误{error_code}，实际：{result.stdout} {result.stderr}")
        else:
            require(result.returncode == 0, f"MySQL失败：{result.stderr}")
        return result.stdout.strip()

    version = sql("SELECT VERSION();")
    require(re.match(r"8\.(?:0\.(?:1[6-9]|[2-9]\d)|4\.)", version), f"需要MySQL8.0.16+或8.4，实际{version}")
    database = "rsd_examples_" + uuid.uuid4().hex
    sql(f"CREATE DATABASE {database};")
    try:
        sql("\n".join(ddls), database)
        require(sql("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema=DATABASE();", database) == "6", "六张DDL未全部建表")
        fields = "inventory_unit_id,product_id,sku_id,scope_type,scope_id,unit_type,management_type,deduct_timing,status,created_at,updated_at,calendar_date"

        def unit(identity, date):
            return f"INSERT INTO inventory_unit ({fields}) VALUES ({identity},1,1,'SHOP','1','QUANTITY','LOCAL','RESERVE','ACTIVE',NOW(),NOW(),{date});"

        sql(unit(1, "NULL"), database)
        sql(unit(2, "NULL"), database, 1062)
        sql(unit(3, "'2026-12-09'"), database)
        sql(unit(4, "'2026-12-09'"), database, 1062)
        sql(unit(5, "'2026-12-10'"), database)
        require(sql("SELECT GROUP_CONCAT(calendar_date_key ORDER BY inventory_unit_id) FROM inventory_unit;", database) == "NO_DATE,2026-12-09,2026-12-10", "生成列未保持日期唯一性")
        sql("INSERT INTO stock_balance (inventory_unit_id,total_qty,available_qty,inventory_epoch,updated_at) VALUES (1,10,10,1,NOW());", database)
        for field in ("total_qty", "available_qty", "booking_qty", "locked_qty", "sold_qty", "invalid_qty"):
            sql(f"UPDATE stock_balance SET {field}=-1 WHERE inventory_unit_id=1;", database, 3819)
        require(sql("SELECT available_qty FROM stock_balance WHERE inventory_unit_id=1;", database) == "10", "CHECK失败后合法余额改变")
        sql("UPDATE stock_balance SET available_qty=7,booking_qty=3 WHERE inventory_unit_id=1;", database)
        require(sql("SELECT total_qty=available_qty+booking_qty+locked_qty+sold_qty+invalid_qty FROM stock_balance WHERE inventory_unit_id=1;", database) == "1", "合法桶迁移未保持总量")
        # These cases exercise the manuscript schema, not a copied corrected schema.
        def reservation(identity, intent, generation=1, order="NULL", fingerprint="same"):
            return ("INSERT INTO inventory_reservation "
                    "(reservation_id,inventory_unit_id,order_intent_id,demand_line_id,business_generation,"
                    "order_id,quantity,inventory_epoch,status,reserve_expire_at,request_hash,version,created_at,updated_at) "
                    f"VALUES ('{identity}',1,'{intent}','line1',{generation},{order},1,1,'RESERVED',"
                    f"'2099-01-01','{fingerprint}',1,NOW(),NOW());")

        sql(reservation("r1", "intent1"), database)
        sql(reservation("r2", "intent2"), database)  # Identical payload, different business identity.
        sql(reservation("r-collision", "intent1", fingerprint="different"), database, 1062)
        sql("UPDATE inventory_reservation SET status='RELEASED' WHERE reservation_id='r1';", database)
        sql(reservation("r3", "intent1", generation=2), database)
        require(sql("SELECT COUNT(*) FROM inventory_reservation WHERE order_id IS NULL;", database) == "3",
                "创单前预占或新授权轮次无法表示")

        def example(name, parameters):
            return re.sub(r":([a-z_]+)", lambda match: str(parameters[match[1]]), named_sql(manuscript, name))

        bind = example("bind-sql", {"reservation_id": "'r3'", "order_intent_id": "'intent1'", "order_id": "'o1'"})
        sql(bind, database)
        sql(bind, database)
        require(sql("SELECT order_id,version FROM inventory_reservation WHERE reservation_id='r3';", database) == "o1\t2",
                "Bind重放改变版本或丢失原结果")
        wrong = example("bind-sql", {"reservation_id": "'r3'", "order_intent_id": "'intent1'", "order_id": "'o2'"})
        require(sql(wrong + "SELECT ROW_COUNT();", database).splitlines()[-1] == "0", "Bind允许改绑其他订单")

        # A owns the unit lock. Observe B's actual InnoDB lock wait before releasing A.
        sql("DELETE FROM inventory_reservation; UPDATE stock_balance SET total_qty=2,available_qty=2,booking_qty=0;", database)
        reserve = example("reserve-sql", {"unit_id": 1, "epoch": 1, "qty": 1})
        holder = subprocess.Popen(command + ["--unbuffered", database], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, bufsize=1)
        pool = concurrent.futures.ThreadPoolExecutor(max_workers=1)
        try:
            holder.stdin.write("START TRANSACTION; SELECT inventory_unit_id FROM inventory_unit WHERE inventory_unit_id=1 FOR UPDATE; SELECT 'A_LOCKED';\n")
            holder.stdin.flush()
            require(holder.stdout.readline().strip() == "1" and holder.stdout.readline().strip() == "A_LOCKED", "未取得A锁证据")
            future = pool.submit(sql, "START TRANSACTION;" + reserve + reservation("rb", "ib") + "COMMIT;", database)
            deadline = time.monotonic() + 10
            waiting = False
            while time.monotonic() < deadline:
                if sql("SELECT COUNT(*) FROM performance_schema.data_lock_waits;", database) != "0":
                    waiting = True
                    break
                if future.done():
                    future.result()
                    break
                time.sleep(0.02)
            require(waiting, "未观察到B的真实锁等待，不能声称复现并发交错")
            out, err = holder.communicate(reserve + reservation("ra", "ia") + "COMMIT;\n", timeout=10)
            require(holder.returncode == 0, f"A预占失败：{err}")
            future.result(timeout=10)
            require(sql("SELECT available_qty,booking_qty FROM stock_balance;", database) == "0\t2", "两个合法请求未各成功一次")
            require(sql("SELECT COUNT(*) FROM inventory_reservation;", database) == "2", "并发预占身份丢失")
        finally:
            if holder.poll() is None:
                holder.kill()
                holder.communicate()
            pool.shutdown(wait=True, cancel_futures=True)
        # Terminal commands are extracted from the same chapter as the schema.
        def reset_terminal(closed=False, state="RESERVED"):
            sql("DELETE FROM inventory_reservation; UPDATE stock_balance SET total_qty=1,available_qty=0,booking_qty=1,sold_qty=0;" +
                reservation("rt", "it", order="'ot'") +
                ("UPDATE inventory_reservation SET window_closed_at=NOW(6);" if closed else "") +
                f"UPDATE inventory_reservation SET status='{state}';", database)

        def terminal(name, version=1):
            parameters = {"reservation_id": "'rt'", "order_id": "'ot'", "epoch": 1,
                          "expected_version": version, "operation_id": "'op-terminal'", "decision_at": "@decision_at",
                          "lease_owner": "'new-owner'", "lease_epoch": 2}
            return ("START TRANSACTION; SELECT inventory_unit_id FROM inventory_unit WHERE inventory_unit_id=1 FOR UPDATE;"
                    "SELECT inventory_unit_id FROM stock_balance WHERE inventory_unit_id=1 FOR UPDATE;"
                    "SELECT reservation_id FROM inventory_reservation WHERE reservation_id='rt' FOR UPDATE;"
                    "SET @decision_at=CURRENT_TIMESTAMP(6);" + example(name, parameters) + "SELECT ROW_COUNT(); COMMIT;")

        reset_terminal()
        require(sql(terminal("confirm-sql"), database).splitlines()[-1] == "2", "Confirm未迁移两行")
        sql(terminal("release-sql"), database)
        require(sql("SELECT available_qty,booking_qty,sold_qty FROM stock_balance;", database) == "0\t0\t1", "Confirm后Release重复回补")
        reset_terminal(closed=True)
        require(sql(terminal("release-sql"), database).splitlines()[-1] == "2", "Release未迁移两行")
        sql(terminal("confirm-sql"), database)
        require(sql("SELECT available_qty,booking_qty,sold_qty FROM stock_balance;", database) == "1\t0\t0", "Release后Confirm复活资源")
        reset_terminal(closed=True, state="RELEASING")
        sql("UPDATE inventory_reservation SET lease_owner='old-owner',lease_epoch=1,lease_expire_at=NOW(6)-INTERVAL 1 SECOND;", database)
        require(sql(terminal("release-sql"), database).splitlines()[-1] == "0", "未持有有效恢复租约仍可释放")
        sql("UPDATE inventory_reservation SET lease_owner='new-owner',lease_epoch=2,version=2,lease_expire_at=NOW(6)+INTERVAL 1 MINUTE;", database)
        require(sql(terminal("release-sql"), database).splitlines()[-1] == "0", "旧版本工作者仍可提交")
        require(sql(terminal("release-sql", version=2), database).splitlines()[-1] == "2", "新所有者无法接管释放")

        # A confirmation blocked before cutoff must obtain decision time AFTER its locks.
        reset_terminal()
        sql("UPDATE inventory_reservation SET reserve_expire_at=NOW(6)+INTERVAL 2 SECOND;", database)
        holder = subprocess.Popen(command + ["--unbuffered", database], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, bufsize=1)
        pool = concurrent.futures.ThreadPoolExecutor(max_workers=1)
        try:
            holder.stdin.write("START TRANSACTION; SELECT reservation_id FROM inventory_reservation WHERE reservation_id='rt' FOR UPDATE; SELECT 'DEADLINE_LOCKED';\n")
            holder.stdin.flush()
            require(holder.stdout.readline().strip() == "rt" and holder.stdout.readline().strip() == "DEADLINE_LOCKED", "截止测试未取得锁")
            future = pool.submit(sql, terminal("confirm-sql"), database)
            deadline = time.monotonic() + 10
            waiting = False
            while time.monotonic() < deadline:
                waiting = sql("SELECT COUNT(*) FROM performance_schema.data_lock_waits;", database) != "0" or waiting
                expired = sql("SELECT reserve_expire_at<=CURRENT_TIMESTAMP(6) FROM inventory_reservation;", database) == "1"
                if waiting and expired:
                    break
                if future.done():
                    future.result()
                    raise AssertionError("未等待截止锁就提交了确认")
                time.sleep(0.02)
            require(waiting and expired, "没有取得锁等待及数据库到期证据")
            holder.communicate("COMMIT;\n", timeout=10)
            require(future.result(timeout=10).splitlines()[-1] == "0", "等待锁越过截止仍被Confirm接受")
            require(sql("SELECT booking_qty,sold_qty FROM stock_balance;", database) == "1\t0", "到期拒绝改变了桶")
        finally:
            if holder.poll() is None:
                holder.kill()
                holder.communicate()
            pool.shutdown(wait=True, cancel_futures=True)

        # RR snapshot and duplicate insert use different visibility rules.
        # Verify recovery by ending the losing transaction before reading the winner.
        sql("DELETE FROM inventory_reservation;", database)
        loser = subprocess.Popen(command + ["--unbuffered", "--force", database], stdin=subprocess.PIPE,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, bufsize=1)
        try:
            loser.stdin.write("SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ; START TRANSACTION; SELECT COUNT(*) FROM inventory_reservation;\n")
            loser.stdin.flush()
            require(loser.stdout.readline().strip() == "0", "未建立RR旧快照")
            sql(reservation("winner", "same-intent"), database)
            out, err = loser.communicate(reservation("loser", "same-intent") +
                "SELECT COUNT(*) FROM inventory_reservation; ROLLBACK; SELECT COUNT(*) FROM inventory_reservation;\n", timeout=10)
            require("ERROR 1062 " in err and out.strip().splitlines() == ["0", "1"],
                    f"未复现旧快照/冲突后新事务可见性：{out} {err}")
        finally:
            if loser.poll() is None:
                loser.kill()
                loser.communicate()
        print("PASS lock-wait cutoff rejection and RR uniqueness-loser recovery", flush=True)

        # The actual code-allocation SQL and unique slot enforce retry identity.
        sql("INSERT INTO inventory_code_00 (code_id,batch_id,inventory_unit_id,code_cipher,code_hash,status,inventory_epoch,created_at,updated_at) "
            "VALUES (1,1,1,'encrypted','hash1','AVAILABLE',1,NOW(),NOW()),(2,1,1,'encrypted','hash2','AVAILABLE',1,NOW(),NOW());", database)
        params = {"code_id": 1, "unit_id": 1, "epoch": 1, "reservation_id": "'codes-r1'", "allocation_slot": 1, "order_id": "NULL"}
        sql(example("code-reserve-sql", params), database)
        require(sql("SELECT code_id FROM inventory_code_00 WHERE reservation_id='codes-r1' AND allocation_slot=1;", database) == "1", "响应丢失后无法查询原码位")
        params["code_id"] = 2
        sql(example("code-reserve-sql", params), database, 1062)
        require(sql("SELECT status FROM inventory_code_00 WHERE code_id=2;", database) == "AVAILABLE", "唯一键冲突锁住第二个码")
        params.update(reservation_id="'codes-r2'", epoch=2)
        require(sql(example("code-reserve-sql", params) + "SELECT ROW_COUNT();", database) == "0", "旧世代码进入新世代")

        # Six independent bucket deltas include invalidation and new stock.
        fields = ["total", "available", "booking", "locked", "sold", "invalid"]
        before = [10, 10, 0, 0, 0, 0]
        for number, delta in enumerate([(0,-2,2,0,0,0),(0,0,-1,0,1,0),(0,1,-1,0,0,0),(0,-1,0,0,0,1),(3,3,0,0,0,0)], 1):
            after = [a+b for a,b in zip(before, delta)]
            payload_before = json.dumps(dict(zip(fields, before)))
            payload_after = json.dumps(dict(zip(fields, after)))
            sql("INSERT INTO stock_ledger (operation_id,inventory_unit_id,aggregate_version,inventory_epoch,change_type," +
                ",".join(field + "_delta" for field in fields) + ",before_payload,after_payload,reason,operator_type,created_at) VALUES (" +
                f"'ledger-{number}',1,{number},1,'EXAMPLE'," + ",".join(map(str, delta)) +
                f",'{payload_before}','{payload_after}','isolated-test','TEST',NOW());", database)
            before = after
        require(sql("SELECT " + ",".join(f"SUM({field}_delta)+{initial}" for field,initial in zip(fields,[10,10,0,0,0,0])) + " FROM stock_ledger;", database) == "13\t11\t0\t0\t1\t1", "六桶恢复不守恒")
        print("PASS identity/Bind/new generation; lock-wait Reserve; terminal mutual exclusion/takeover; code slots/epoch; six-bucket replay", flush=True)
    finally:
        sql(f"DROP DATABASE {database};")
    print(f"PASS MySQL {version}: 6 DDL、日期唯一键、6桶负数约束、合法迁移", flush=True)


def verify_redis(script, manuscript):
    command = [os.environ.get("RSD_REDIS_CLI", "redis-cli"), "--raw"]
    if os.environ.get("RSD_REDIS_SOCKET"):
        command += ["-s", os.environ["RSD_REDIS_SOCKET"]]
    else:
        command += ["-h", "127.0.0.1", "-p", os.environ.get("RSD_REDIS_PORT", "6379")]

    def redis(*args, content=None):
        result = run(command + [str(a) for a in args], content)
        require(result.returncode == 0, f"Redis CLI失败：{result.stderr}")
        require(not re.match(r"^(?:ERR|WRONGTYPE|NOSCRIPT|BUSY|NOAUTH|OOM)\b", result.stdout), result.stdout)
        return result.stdout.strip()

    info = redis("INFO", "server")
    version = re.search(r"redis_version:([^\r\n]+)", info)[1]
    sha = redis("-x", "SCRIPT", "LOAD", content=script)
    require(re.fullmatch(r"[0-9a-f]{40}", sha), "Lua加载未返回SHA")
    tag = "rsd_examples_" + uuid.uuid4().hex
    keys = redis_keys(manuscript, tag, "r1")
    stock, reservation, due = keys

    def reset(available="10", booking="0", status="ACTIVE", epoch="1"):
        redis("DEL", *keys)
        redis("HSET", stock, "available", available, "booking", booking, "status", status, "epoch", epoch)

    def reserve(qty="3", epoch="1", expiry="2000000000", operation="op1"):
        return redis("EVALSHA", sha, 3, *keys, qty, epoch, expiry, operation).splitlines()

    def buckets():
        return redis("HMGET", stock, "available", "booking").splitlines()

    try:
        reset()
        require(reserve() == ["0", "RESERVED"], "首次预占失败")
        require(buckets() == ["7", "3"], "正常预占桶错误")
        require(redis("HGET", reservation, "operation_id") == "op1", "操作身份丢失")
        require(redis("ZSCORE", due, reservation) == "2000000000", "到期索引错误")
        require(redis("TTL", reservation) == "-1", "操作标记不得自动过期")
        require(reserve() == ["1", "RESERVED"] and buckets() == ["7", "3"], "重复预占再次扣减")
        require(reserve(qty="4") == ["-3", "RESERVATION_CONFLICT"] and buckets() == ["7", "3"], "冲突重试改变余额")
        for initial, args, expected in [
            ({"available": "2"}, {}, ["-1", "INSUFFICIENT"]),
            ({}, {"epoch": "0"}, ["-4", "EPOCH_MISMATCH"]),
            ({"status": "FROZEN"}, {}, ["-8", "INVENTORY_NOT_ACTIVE"]),
            ({"booking": "0.0"}, {}, ["-11", "CORRUPT_STOCK_BUCKET"]),
            ({"available": "01"}, {}, ["-11", "CORRUPT_STOCK_BUCKET"]),
            ({}, {"qty": "0"}, ["-2", "INVALID_QUANTITY"]),
            ({}, {"operation": ""}, ["-5", "INVALID_OPERATION_ID"]),
        ]:
            reset(**initial)
            before = buckets()
            require(reserve(**args) == expected, f"拒绝分支不符：{expected}")
            require(buckets() == before and redis("EXISTS", reservation, due) == "0", f"拒绝分支写入了状态：{expected}")
    finally:
        redis("DEL", *keys)
    print(f"PASS Redis {version}: Lua加载、预占、重放、冲突和7个拒绝分支", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--integration", action="store_true", help="在明确标记的专用MySQL/Redis实例执行库存例子")
    args = parser.parse_args()
    count = 0
    for chapter in CHECKER.discover_chapters(SOURCE).values():
        try:
            count += check_json(chapter.read_text(encoding="utf-8"))
        except ValueError as error:
            raise ValueError(f"{chapter.relative_to(ROOT)}: {error}") from error
    require(count > 0, "未发现JSON样例")
    text = INVENTORY.read_text(encoding="utf-8")
    ddls = inventory_ddl(text)
    lua = inventory_lua(text)
    redis_keys(text, "contract_check", "r1")
    for name in ("reserve-sql", "bind-sql", "confirm-sql", "release-sql", "code-reserve-sql"):
        named_sql(text, name)
    print(f"PASS JSON: {count} blocks; inventory: {len(ddls)} DDL + 1 Lua extracted", flush=True)
    if args.integration:
        require(os.environ.get("RSD_EXAMPLE_SERVICES") == "isolated", "仅允许专用隔离实例：设置RSD_EXAMPLE_SERVICES=isolated")
        verify_mysql(ddls, text)
        verify_redis(lua, text)


if __name__ == "__main__":
    main()
