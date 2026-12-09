#!/usr/bin/env python3
"""Validate examples extracted from the active manuscript, without copied code."""

import argparse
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


def verify_mysql(ddls):
    command = [os.environ.get("RSD_MYSQL_BIN", "mysql"), "--no-defaults", "--batch", "--skip-column-names"]
    if os.environ.get("RSD_MYSQL_SOCKET"):
        command += ["--protocol=SOCKET", "--socket=" + os.environ["RSD_MYSQL_SOCKET"]]
    else:
        command += ["--protocol=TCP", "--host=127.0.0.1", "--port=" + os.environ.get("RSD_MYSQL_PORT", "3306")]
    command += ["--user=root"]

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
    finally:
        sql(f"DROP DATABASE {database};")
    print(f"PASS MySQL {version}: 6 DDL、日期唯一键、6桶负数约束、合法迁移", flush=True)


def verify_redis(script):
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
    stock = f"inventory:{{{tag}}}:qty"
    reservation = f"inventory:{{{tag}}}:reservation:r1"
    due = f"inventory:{{{tag}}}:reservation_due"
    keys = [stock, reservation, due]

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
    print(f"PASS JSON: {count} blocks; inventory: {len(ddls)} DDL + 1 Lua extracted", flush=True)
    if args.integration:
        require(os.environ.get("RSD_EXAMPLE_SERVICES") == "isolated", "仅允许专用隔离实例：设置RSD_EXAMPLE_SERVICES=isolated")
        verify_mysql(ddls)
        verify_redis(lua)


if __name__ == "__main__":
    main()
