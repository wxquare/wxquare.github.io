#!/usr/bin/env python3
"""Run chapter 14's Lua directly from Markdown on a disposable Redis server."""

import argparse
import concurrent.futures
import importlib.util
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile
import time


ROOT = Path(__file__).resolve().parents[1]
CHAPTER = ROOT / "books/reliable-system-design/src/chapters/14-high-concurrency-hotspot-governance.md"
SPEC = importlib.util.spec_from_file_location("book_checker", ROOT / "tools/check-reliable-system-design.py")
CHECKER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECKER)


class Redis:
    """Minimal RESP2 client; each connection belongs to this private test server."""

    def __init__(self, path):
        self.socket = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.socket.settimeout(5)
        self.socket.connect(str(path))
        self.reader = self.socket.makefile("rb")

    def close(self):
        self.reader.close()
        self.socket.close()

    def read(self):
        tag = self.reader.read(1)
        line = self.reader.readline().rstrip(b"\r\n")
        if tag == b"+":
            return line
        if tag == b"-":
            raise RuntimeError(line.decode())
        if tag == b":":
            return int(line)
        if tag == b"$":
            length = int(line)
            if length == -1:
                return None
            data = self.reader.read(length)
            if self.reader.read(2) != b"\r\n":
                raise RuntimeError("Invalid RESP bulk reply")
            return data
        if tag == b"*":
            return [self.read() for _ in range(int(line))]
        raise RuntimeError("Invalid or closed RESP stream")

    def call(self, *args):
        values = [v if isinstance(v, bytes) else str(v).encode() for v in args]
        message = b"*%d\r\n" % len(values)
        message += b"".join(b"$%d\r\n" % len(v) + v + b"\r\n" for v in values)
        self.socket.sendall(message)
        return self.read()


def extract():
    scripts = {}
    for kind, language, code, line, closed in CHECKER.markdown_blocks(CHAPTER.read_text()):
        if kind != "fence" or language != "lua":
            continue
        for name in ("sliding-window", "token-bucket"):
            if f"-- rsd-rate-limit-example: {name}" in code.splitlines():
                if not closed or name in scripts:
                    raise ValueError(f"Invalid or duplicate {name} at line {line}")
                scripts[name] = code
    if len(scripts) != 2:
        raise ValueError("Both named Lua examples must exist in the active chapter")
    return scripts


def verify(redis, path, scripts):
    sha = {name: redis.call("SCRIPT", "LOAD", code) for name, code in scripts.items()}
    checks = []

    def check(name, condition):
        if not condition:
            raise AssertionError(name)
        checks.append(name)
        print(f"PASS {name}", flush=True)

    def now():
        sec, micro = redis.call("TIME")
        return int(sec) * 1000 + int(micro) // 1000

    def sw(label, rid, digest="body", client=None, options=(60000, 50, 5000, 300000)):
        prefix = "rl:{" + label + "}"
        keys = (prefix + ":window", prefix + ":state", prefix + ":receipt:" + rid)
        result = (client or redis).call("EVALSHA", sha["sliding-window"], 3, *keys,
                                        *options, rid, digest)
        return result, keys

    def seed_sw(label, clock, blocked=0, options=(60000, 50, 5000, 300000)):
        key = "rl:{" + label + "}:state"
        redis.call("HSET", key, "window", options[0], "limit", options[1],
                   "freeze", options[2], "retention", options[3],
                   "last", clock, "blocked", blocked)
        return key

    def tb(label, capacity=50, period=1200, client=None):
        key = "rl:{" + label + "}:bucket"
        return (client or redis).call("EVALSHA", sha["token-bucket"], 1,
                                      key, capacity, period), key

    def seed_tb(label, capacity, period, credit, last):
        key = "rl:{" + label + "}:bucket"
        redis.call("HSET", key, "capacity", capacity, "period", period,
                   "credit", credit, "last", last)
        return key

    def parallel(function, count=100):
        def work(index):
            client = Redis(path)
            try:
                return function(index, client)
            finally:
                client.close()
        with concurrent.futures.ThreadPoolExecutor(max_workers=16) as pool:
            return list(pool.map(work, range(count)))

    # Pin authoritative state slightly ahead of wall time to exercise exact
    # boundaries without injecting a test clock into the manuscript's Lua.
    future = now() + 20000
    seed_sw("parallel", future)
    results = parallel(lambda i, c: sw("parallel", f"r{i}", client=c)[0])
    check("sliding: 100 concurrent IDs admit exactly 50", sum(r[0] for r in results) == 50)
    check("sliding: exactly one rejection starts freezing",
          sum(r[1] == b"FREEZE_STARTED" for r in results) == 1)
    winner = next(i for i, result in enumerate(results) if result[0])
    before = redis.call("HGET", "rl:{parallel}:state", "blocked")
    repeat, keys = sw("parallel", f"r{winner}")
    ttl_before = redis.call("PTTL", keys[2])
    replay, _ = sw("parallel", f"r{winner}")
    check("sliding: admitted replay bypasses freezing without charging",
          repeat[1] == b"REPLAY" and replay == repeat
          and redis.call("ZCARD", keys[0]) == 50)
    check("sliding: replay does not renew receipt TTL",
          0 < redis.call("PTTL", keys[2]) <= ttl_before)
    saved = [redis.call("DUMP", key) for key in keys]
    conflict, _ = sw("parallel", f"r{winner}", "different-body")
    check("sliding: conflicting payload rejected without writes",
          conflict[1] == b"CONFLICT" and saved == [redis.call("DUMP", key) for key in keys])
    sw("parallel", "another")
    check("sliding: rejected traffic never extends freezing",
          redis.call("HGET", keys[1], "blocked") == before)

    # Freeze has ended, but all 50 previous admissions are still in the window.
    redis.call("HSET", keys[1], "blocked", future)
    restarted, _ = sw("parallel", "after-freeze")
    check("sliding: freeze expiry does not reset quota; a new freeze starts",
          restarted[1] == b"FREEZE_STARTED" and redis.call("ZCARD", keys[0]) == 50)

    edge = now() + 20000
    seed_sw("edge", edge, options=(60000, 2, 5000, 300000))
    redis.call("ZADD", "rl:{edge}:window", edge - 60000, "expired",
               edge - 59999, "inside")
    result, keys = sw("edge", "new", options=(60000, 2, 5000, 300000))
    check("sliding: left endpoint excluded, next millisecond retained",
          result[:3] == [1, b"ALLOWED", 0]
          and redis.call("ZSCORE", keys[0], "expired") is None
          and redis.call("ZSCORE", keys[0], "inside") is not None)

    first, keys = sw("receipt", "old")
    # Simulate natural expiration of window/state, while the longer receipt lives.
    redis.call("DEL", keys[0], keys[1])
    replay, _ = sw("receipt", "old")
    check("sliding: replay survives window expiration", replay[1] == b"REPLAY"
          and replay[4] == first[4] and redis.call("EXISTS", keys[0]) == 0)
    repeats = parallel(lambda i, c: sw("same-id", "same", client=c)[0], 40)
    check("sliding: concurrent same ID charges only once",
          sum(r[1] == b"ALLOWED" for r in repeats) == 1
          and sum(r[1] == b"REPLAY" for r in repeats) == 39)

    bad, keys = sw("bad", "r", options=(60000, 50, 5000, 100))
    check("sliding: invalid retention leaves no state", bad[1] == b"ERROR_ARGS"
          and redis.call("EXISTS", *keys) == 0)
    redis.call("SET", keys[2], "wrong-type")
    bad, _ = sw("bad", "r")
    check("sliding: wrong receipt type fails before writes", bad[1] == b"ERROR_TYPE"
          and redis.call("EXISTS", keys[0], keys[1]) == 0)
    _, keys = sw("config", "r")
    saved = [redis.call("DUMP", key) for key in keys]
    bad, _ = sw("config", "r", options=(60000, 51, 5000, 300000))
    check("sliding: live configuration cannot silently reset quota",
          bad[1] == b"ERROR_CONFIG" and saved == [redis.call("DUMP", key) for key in keys])
    seed_sw("clock", now() + 120000)
    bad, keys = sw("clock", "r")
    check("sliding: excessive clock rollback fails closed", bad[1] == b"ERROR_CLOCK"
          and redis.call("EXISTS", keys[0], keys[2]) == 0)
    check("sliding: small rollback keeps TTL beyond logical window",
          redis.call("PTTL", "rl:{edge}:window") > 60000)

    result, key = tb("initial")
    check("token: first request starts from a full bucket", result[:3] == [1, b"ALLOWED", 49])
    future = now() + 20000
    seed_tb("tb-concurrent", 7, 60000, 7 * 60000, future)
    results = parallel(lambda i, c: tb("tb-concurrent", 7, 60000, c)[0])
    check("token: concurrent requests never exceed available tokens", sum(r[0] for r in results) == 7)
    result, key = tb("tb-concurrent", 7, 60000)
    check("token: denial consumes no tokens and returns wait", result[1] == b"LIMITED"
          and result[3] > 0 and redis.call("HGET", key, "credit") == b"0")
    seed_tb("fraction", 2, 2000, 3000, now() + 20000)
    result, key = tb("fraction", 2, 2000)
    check("token: fractional token credit preserved after admission",
          result[:3] == [1, b"ALLOWED", 0] and redis.call("HGET", key, "credit") == b"1000")
    result, _ = tb("fraction", 2, 2000)
    check("token: denial preserves fractional progress", result[1] == b"LIMITED"
          and redis.call("HGET", key, "credit") == b"1000")
    seed_tb("refill", 2, 2000, 0, now() - 1100)
    result, key = tb("refill", 2, 2000)
    credit = int(redis.call("HGET", key, "credit"))
    check("token: lazy refill computes partial progress and retry",
          result[1] == b"LIMITED" and 1100 <= credit < 2000 and result[3] == 2000 - credit)
    seed_tb("exact", 2, 2000, 0, now() - 2000)
    result, _ = tb("exact", 2, 2000)
    check("token: one full refill interval permits a request", result[0] == 1)
    seed_tb("cap", 2, 2000, 0, now() - 100000)
    result, key = tb("cap", 2, 2000)
    check("token: long idle never accumulates above capacity", result[:3] == [1, b"ALLOWED", 1]
          and redis.call("HGET", key, "credit") == b"2000")
    seed_tb("ttl", 2, 2000, 0, now() + 20000)
    tb("ttl", 2, 2000)
    check("token: expiry cannot refill early during clock rollback",
          redis.call("PTTL", "rl:{ttl}:bucket") > 24000)
    saved = redis.call("DUMP", key)
    result, _ = tb("cap", 3, 2000)
    check("token: configuration mismatch does not mutate state",
          result[1] == b"ERROR_CONFIG" and redis.call("DUMP", key) == saved)
    result, key = tb("invalid", 0, 1200)
    check("token: invalid parameters leave no state", result[1] == b"ERROR_ARGS"
          and redis.call("EXISTS", key) == 0)
    redis.call("SET", key, "wrong-type")
    result, _ = tb("invalid")
    check("token: wrong key type fails closed", result[1] == b"ERROR_TYPE")
    seed_tb("corrupt", 2, 2000, 4001, now())
    result, _ = tb("corrupt", 2, 2000)
    check("token: corrupt credit rejected", result[1] == b"ERROR_STATE")
    seed_tb("tb-clock", 2, 2000, 0, now() + 120000)
    result, _ = tb("tb-clock", 2, 2000)
    check("token: excessive clock rollback fails closed", result[1] == b"ERROR_CLOCK")
    print(f"PASS {len(checks)} behavior checks; both scripts extracted unchanged from chapter 13")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--redis-server", default="redis-server", help="Redis 7.0+ executable")
    args = parser.parse_args()
    scripts = extract()
    binary = shutil.which(args.redis_server)
    if not binary:
        parser.error("Redis executable missing; pass --redis-server /absolute/path/to/redis-server")
    work = ROOT / ".agents/work"
    work.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="rl-", dir=work) as directory:
        path = Path(directory) / "r.sock"
        with (Path(directory) / "redis.log").open("wb") as log:
            server = subprocess.Popen([binary, "--port", "0", "--unixsocket", str(path),
                                       "--unixsocketperm", "700", "--save", "", "--appendonly", "no",
                                       "--dir", directory, "--maxmemory-policy", "noeviction"],
                                      stdout=log, stderr=subprocess.STDOUT)
            client = None
            try:
                deadline = time.monotonic() + 5
                while client is None:
                    try:
                        client = Redis(path)
                    except (FileNotFoundError, ConnectionRefusedError):
                        if time.monotonic() > deadline or server.poll() is not None:
                            raise RuntimeError((Path(directory) / "redis.log").read_text())
                        time.sleep(0.02)
                info = client.call("INFO", "server").decode()
                print(next(line for line in info.splitlines() if line.startswith("redis_version:")))
                verify(client, path, scripts)
            finally:
                if client:
                    client.close()
                server.terminate()
                try:
                    server.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait(timeout=5)


if __name__ == "__main__":
    main()
