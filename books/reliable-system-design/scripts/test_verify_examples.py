"""Regression tests for extracting executable examples from the manuscript."""

import importlib.util
import os
import subprocess
import sys
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location("verify_examples", Path(__file__).with_name("verify_examples.py"))
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class ExampleExtractionTest(unittest.TestCase):
    def test_extracts_backtick_and_tilde_blocks_ignoring_comments(self):
        text = '<!--\n```json\ninvalid\n```\n-->\n~~~json\n{"ok": true}\n~~~\n'
        self.assertEqual(MODULE.examples(text, "json"), [(6, '{"ok": true}\n')])

    def test_unclosed_executable_block_is_an_error(self):
        with self.assertRaisesRegex(ValueError, "未闭合"):
            MODULE.examples('```sql\nCREATE TABLE t (id INT);', "sql")

    def test_missing_or_duplicate_required_table_fails(self):
        with self.assertRaisesRegex(ValueError, "inventory_unit"):
            MODULE.inventory_ddl('```sql\nSELECT 1;\n```')
        text = '\n'.join(f'```sql\nCREATE TABLE {name} (id INT);\n```' for name in MODULE.TABLES)
        self.assertEqual(len(MODULE.inventory_ddl(text)), 6)
        with self.assertRaisesRegex(ValueError, "inventory_unit"):
            MODULE.inventory_ddl(text + '\n```sql\nCREATE TABLE inventory_unit (id INT);\n```')

    def test_json_reports_invalid_input_and_rejects_nonstandard_numbers(self):
        for text in ('{"quantity": }', '{"quantity": NaN}', '{"quantity": Infinity}'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                MODULE.check_json('```json\n' + text + '\n```')
        self.assertEqual(MODULE.check_json('```json\n{"quantity": 3}\n```'), 1)

    def test_required_lua_must_be_present_once(self):
        for text in ('', '```lua\nreturn 0\n```\n```lua\nreturn 1\n```'):
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, "Lua"):
                MODULE.inventory_lua(text)

    def test_redis_contract_drives_keys_and_rejects_mixed_hash_tags(self):
        text = "```text\nrsd-contract: redis-keys\ninventory:{inventory_unit_id}:qty\ninventory:{inventory_unit_id}:reservation:{reservation_id}\ninventory:{inventory_unit_id}:reservation_due\n```\n"
        self.assertEqual(MODULE.redis_keys(text, "unit7", "r1"), [
            "inventory:{unit7}:qty", "inventory:{unit7}:reservation:r1", "inventory:{unit7}:reservation_due"])
        old = text.replace("inventory:{inventory_unit_id}:reservation:{reservation_id}", "inventory:reservation:{reservation_id}")
        with self.assertRaisesRegex(ValueError, "hash tag"):
            MODULE.redis_keys(old, "unit7", "r1")
        for invalid in ("", text + text):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                MODULE.redis_keys(invalid, "unit7", "r1")

    def test_named_sql_requires_exactly_one_matching_fence(self):
        text = "```sql\n-- rsd-example: reserve-sql\nSELECT 1;\n```\n"
        self.assertIn("SELECT 1;", MODULE.named_sql(text, "reserve-sql"))
        for invalid in ("", text + text, text.replace("reserve-sql", "other")):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                MODULE.named_sql(invalid, "reserve-sql")

    def test_integration_cannot_silently_use_default_services(self):
        environment = os.environ.copy()
        environment.pop("RSD_EXAMPLE_SERVICES", None)
        result = subprocess.run([sys.executable, "-IB", str(Path(__file__).with_name("verify_examples.py")), "--integration"],
                                text=True, capture_output=True, env=environment)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("RSD_EXAMPLE_SERVICES=isolated", result.stderr)


if __name__ == "__main__":
    unittest.main()
