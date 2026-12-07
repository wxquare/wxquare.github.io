import importlib.util
import tempfile
import unittest
from pathlib import Path


TOOLS_DIR = Path(__file__).resolve().parent
SCRIPT = TOOLS_DIR / "check-reliable-system-design.py"
SPEC = importlib.util.spec_from_file_location("check_system_design_primer", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
if SPEC.loader is None:
    raise RuntimeError("无法加载系统设计书稿校验器")
SPEC.loader.exec_module(MODULE)


class SystemDesignPrimerCheckerTest(unittest.TestCase):
    def test_parse_navigation_and_match_chapter_paths(self):
        summary = """# System Design Primer

- [第 1 章 方法论](part01/01-method.md)
- [第 13 章 营销与计价系统](part02/13-marketing-pricing-system.md)
- [第 14 章 商品发现](part02/14-discovery.md)
- [第 15 章 订单与履约](part02/15-fulfillment.md)
"""
        readme = """| [第 1 章](part01/01-method.md) | 方法论 |
| [第 13 章](part02/13-marketing-pricing-system.md) | 营销与计价 |
| [第 14 章](part02/14-discovery.md) | 商品发现 |
| [第 15 章](part02/15-fulfillment.md) | 订单与履约 |
"""

        self.assertEqual(
            MODULE.parse_summary(summary),
            {
                1: "part01/01-method.md",
                13: "part02/13-marketing-pricing-system.md",
                14: "part02/14-discovery.md",
                15: "part02/15-fulfillment.md",
            },
        )
        self.assertEqual(MODULE.parse_readme(readme), MODULE.parse_summary(summary))

    def test_heading_validation_rejects_wrong_h2_number_and_duplicate_h1(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "chapter.md"
            path.write_text(
                "# 第 4 章\n\n## 4.1 正确\n\n# 重复\n\n## 小结\n",
                encoding="utf-8",
            )

            errors = MODULE.validate_headings(path, 4)

        self.assertTrue(any("一级标题" in error for error in errors))
        self.assertTrue(any("二级标题" in error for error in errors))

    def test_h3_limits_at_six_seven_eight_and_nine(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "chapter.md"
            for count in (6, 7, 8, 9):
                with self.subTest(count=count):
                    path.write_text("# Chapter\n## 1.1 Section\n" +
                                    "### Detail\n" * count, encoding="utf-8")
                    errors, warnings = MODULE.validate_h3_limits(path)
                    self.assertEqual(bool(errors), count > 8)
                    self.assertEqual(bool(warnings), 6 < count <= 8)
                    if errors or warnings:
                        self.assertIn("1.1 Section", (errors + warnings)[0])
                        self.assertIn(str(count), (errors + warnings)[0])

    def test_h3_limits_reset_per_h2_and_ignore_hidden_headings(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "chapter.md"
            path.write_text("# Chapter\n## 1.1 First\n" + "### Detail\n" * 6 +
                            "```markdown\n" + "### Hidden\n" * 9 + "```\n" +
                            "<!--\n" + "### Comment\n" * 9 + "-->\n" +
                            "## 1.2 Second\n" + "### Detail\n" * 6,
                            encoding="utf-8")
            self.assertEqual(MODULE.validate_h3_limits(path), ([], []))

    def test_h4_does_not_reset_h3_count(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "chapter.md"
            path.write_text("# Chapter\n## 1.1 Section\n" + "### Detail\n" * 5 +
                            "#### Nested\n" + "### Detail\n" * 4, encoding="utf-8")
            errors, warnings = MODULE.validate_h3_limits(path)
            self.assertEqual(len(errors), 1)
            self.assertEqual(warnings, [])

    def test_hidden_anchor_attributes_do_not_count_but_visible_html_text_does(self):
        text = '正文<a id="历史中文锚点"></a><span>可见文字</span>'
        self.assertEqual(MODULE.count_core_chinese_chars(text), 6)

    def test_final_profile_keeps_sixteen_chapters_and_user_budgets(self):
        self.assertEqual(MODULE.EXPECTED_CHAPTERS, tuple(range(1, 17)))
        for number in range(4, 11):
            self.assertEqual(MODULE._length_limits(number), (20_000, 22_000))
        self.assertEqual(MODULE.CHAPTER_SPEC[16][0], 'part02/16-ecommerce-order-fulfillment.md')

    def test_core_count_excludes_code_urls_and_reference_section(self):
        text = """# 第 1 章

正文中文。

```python
代码中文不应计入
```

链接中的中文保留 [说明](https://example.com/中文)。

## 参考资料

[1] 参考资料中文不应计入。
"""

        stripped = MODULE.strip_non_core_content(text)

        self.assertIn("正文中文", stripped)
        self.assertNotIn("代码中文不应计入", stripped)
        self.assertNotIn("参考资料中文不应计入", stripped)
        self.assertEqual(MODULE.count_core_chinese_chars(text), 16)

    def test_citation_numbers_must_have_reference_entries(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "chapter.md"
            path.write_text(
                "# 第 1 章\n\n结论。[1][2]\n\n## 参考资料\n\n[1] 已知来源。\n",
                encoding="utf-8",
            )

            errors = MODULE.validate_citation_numbers(path)

        self.assertEqual(errors, [f"{path}: 正文引用 [2] 没有对应的参考资料条目"])


class DiagramAcceptanceTest(unittest.TestCase):
    def check(self, text, assets=()):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "chapter.md"
            path.write_text(text, encoding="utf-8")
            for asset in assets:
                (path.parent / asset).write_text("<svg/>", encoding="utf-8")
            return MODULE.validate_diagram_coverage(path)

    def inventory(self, text):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "chapter.md"
            path.write_text(text, encoding="utf-8")
            return MODULE.diagram_sections(path)

    def test_text_only_and_reference_sections_need_no_figure(self):
        text = "# 第9章\n## 9.1 准备\n```mermaid\nflowchart LR\nA[事实] --> B[投影]\n```\n## 9.2 查询\n|表|表|\n## 9.3 参考资料\n[1] 来源\n"
        errors = self.check(text)
        self.assertEqual(errors, [])

    def test_h3_figure_covers_only_its_parent(self):
        text = "## 8.1 执行\n### 细节\n```mermaid\nsequenceDiagram\n A->>B: 领取\n```\n## 8.2 恢复\n"
        self.assertEqual([len(section["figures"]) for section in self.inventory(text)], [1, 0])
        self.assertEqual(self.check(text), [])

    def test_nested_code_and_comments_are_not_figures_or_headings(self):
        text = "## 8.1 执行\n````markdown\n## 假标题\n```mermaid\nflowchart LR\nA --> B\n```\n````\n<!--\n## 注释\n![假图](fake.svg)\n-->\n"
        errors = self.check(text)
        self.assertEqual(errors, [])

    def test_empty_unclosed_and_unknown_diagrams_fail(self):
        for body in ("```mermaid\n```", "```mermaid\nflowchart LR\nA --> B", "```mermaid\nnot-a-diagram\nA --> B\n```", "```mermaid\nflowchart LR\n```"):
            with self.subTest(body=body):
                self.assertTrue(self.check("## 1.1 模型\n" + body))

    def test_placeholder_chain_is_rejected_but_specific_constraint_is_allowed(self):
        placeholder = '## 1.1 模型\n```mermaid\nflowchart LR\nA["库存的约束"] --> B["库存的机制"]\nB --> C["库存的验证"]\n```\n'
        self.assertTrue(any("占位" in e for e in self.check(placeholder)))
        meaningful = '## 1.1 模型\n```mermaid\nflowchart LR\nA["库存的约束"] --> B["可用量非负"]\nB --> C["条件更新"]\n```\n'
        self.assertEqual(self.check(meaningful), [])

    def test_placeholder_labels_in_comments_do_not_reject_a_real_graph(self):
        text = '## 1.1 模型\n```mermaid\nflowchart LR\nA --> B\n%% X["库存的约束"] Y["库存的机制"] Z["库存的验证"]\n```\n'
        self.assertEqual(self.check(text), [])

    def test_generic_caption_is_rejected_outside_code_only(self):
        self.assertTrue(any("图注" in e for e in self.check('## 1.1 模型\n图 1-1：库存的关键关系。\n')))
        self.assertEqual(self.check('## 1.1 模型\n```text\n图 1-1：库存的关键关系。\n```\n'), [])

    def test_tilde_and_long_fences_are_supported(self):
        for fence in ("~~~", "````"):
            text = f"## 1.1 模型\n{fence}mermaid\nflowchart LR\nA[来源] --> B[结果]\n{fence}\n"
            self.assertEqual(self.check(text), [])

    def test_missing_local_asset_fails_but_existing_asset_passes(self):
        self.assertTrue(self.check("## 1.1 模型\n![模型](model.svg)\n"))
        self.assertEqual(self.check("## 1.1 模型\n![模型](model.svg)\n", ["model.svg"]), [])

    def test_reusing_same_diagram_in_another_h2_fails(self):
        figure = "```mermaid\nflowchart LR\nA[事实] --> B[结果]\n```\n"
        self.assertTrue(self.check("## 1.1 模型\n" + figure + "## 1.2 总结\n" + figure))

    def test_mermaid_labels_count_and_code_bibliography_do_not(self):
        text = "正文\n```mermaid\nflowchart LR\nA[事实] --> B[投影]\n```\n```sql\nSELECT 中文代码;\n```\n## 参考资料\n[1] 中文来源\n"
        self.assertEqual(MODULE.count_core_chinese_chars(text), 6)

    def test_comment_frontmatter_and_navigation_are_not_core(self):
        text = "---\ntitle: 中文标题\n---\n正文\n<!-- 隐藏文字 -->\n<!-- cross-navigation:start -->\n跳转说明\n<!-- cross-navigation:end -->\n"
        self.assertEqual(MODULE.count_core_chinese_chars(text), 2)

    def test_ordinary_fences_hide_reference_like_headings(self):
        text = "正文\n````markdown\n## 参考资料\n```python\n假正文\n```\n````\n后文\n"
        self.assertEqual(MODULE.count_core_chinese_chars(text), 4)

    def test_linked_references_are_resolved_and_unused_detected(self):
        text = '# 第1章\n论点[[1]](#ref-1)。\n## 1.9 参考资料\n1. <a id="ref-1"></a> [来源](https://example.com/1)\n'
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "chapter.md"
            path.write_text(text)
            self.assertEqual(MODULE.validate_citation_numbers(path), [])
            path.write_text(text + '2. <a id="ref-2"></a> [未用](https://example.com/2)\n')
            self.assertTrue(any("未被正文" in e for e in MODULE.validate_citation_numbers(path)))

    def test_first_use_citation_order_ignores_repeats_and_code(self):
        bibliography = '\n## 1.9 参考资料\n' + ''.join(f'{n}. <a id="ref-{n}"></a> [来源](https://example.com/{n})\n' for n in (1, 2, 3))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'chapter.md'
            path.write_text('正文[[1]](#ref-1)[[3]](#ref-3)[[2]](#ref-2)' + bibliography)
            self.assertTrue(any('首次' in e for e in MODULE.validate_citation_numbers(path)))
            path.write_text('正文[[1]](#ref-1)[[2]](#ref-2)[[1]](#ref-1)[[3]](#ref-3)\n```text\n[[9]](#ref-9)\n```\n' + bibliography)
            self.assertEqual(MODULE.validate_citation_numbers(path), [])

    def test_reference_count_alone_does_not_warn(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'chapter.md'
            path.write_text('# 第1章\nADR\n|约束|方案|\n|---|---|\n|非负|守卫|\n')
            self.assertFalse(any('参考资料' in w for w in MODULE._chapter_warnings(path, path.read_text())))

    def test_duplicate_and_dangling_reference_anchors_fail(self):
        text = '# 第1章\n论点[[1]](#ref-7)。\n## 1.9 参考资料\n1. <a id="ref-1"></a> [来源](https://example.com/1)\n2. <a id="ref-1"></a> [重复](https://example.com/2)\n'
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "chapter.md"
            path.write_text(text)
            errors = MODULE.validate_citation_numbers(path)
            self.assertTrue(any("重复" in e for e in errors))
            self.assertTrue(any("ref-7" in e for e in errors))


class AcceptanceReviewRegressionTest(unittest.TestCase):
    check = DiagramAcceptanceTest.check
    def test_inline_code_and_unclosed_comment_cannot_supply_figure(self):
        for text in ('## 1.1 模型\n`![例子](model.svg)`\n', '## 1.1 模型\n<!-- ![例子](model.svg)\n'):
            with self.subTest(text=text):
                self.assertEqual(self.check(text, ['model.svg']), [])

    def test_invalid_graph_statement_cannot_supply_figure(self):
        self.assertTrue(self.check('## 1.1 模型\n```mermaid\nflowchart LR\n!!!\n```\n'))

    def test_indented_and_setext_h2_are_checked(self):
        errors=self.check('  ## 1.1 模型\n\n查询\n---\n')
        self.assertEqual(errors, [])

    def test_comment_cannot_disguise_duplicate_diagram(self):
        a='```mermaid\nflowchart LR\nA[事实] --> B[结果]\n'
        self.assertTrue(self.check('## 1.1 模型\n'+a+'```\n## 1.2 总结\n'+a+'%% 不同注释\n```\n'))

    def test_comments_and_hidden_node_identifiers_do_not_inflate_count(self):
        text='正文\n```mermaid\nflowchart LR\n隐藏标识[事实] --> B[结果]\n%% 不能算入正文\n```\n'
        self.assertEqual(MODULE.count_core_chinese_chars(text),6)

    def test_link_to_missing_anchor_fails_even_with_legacy_entry(self):
        text='# 第1章\n论点[[1]](#ref-1)。\n## 参考资料\n[1] 来源\n'
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'chapter.md';p.write_text(text)
            self.assertTrue(any('ref-1' in e for e in MODULE.validate_citation_numbers(p)))

    def test_bare_anchor_is_not_a_bibliography_entry(self):
        text='# 第1章\n论点[[1]](#ref-1)。\n## 参考资料\n<a id="ref-1"></a>\n'
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'chapter.md';p.write_text(text)
            self.assertTrue(MODULE.validate_citation_numbers(p))


class MarkdownBoundaryRegressionTest(unittest.TestCase):
    check = DiagramAcceptanceTest.check

    def test_indented_code_cannot_supply_a_diagram(self):
        self.assertEqual(self.check('## 1.1 模型\n\n    ![例子](model.svg)\n', ['model.svg']), [])

    def test_comment_literal_inside_code_cannot_hide_real_sections(self):
        text='## 1.1 模型\n```html\n<!--\n```\n## 1.2 结果\n'
        self.assertEqual(self.check(text), [])

    def test_same_named_id_does_not_remove_its_display_label(self):
        text='正文\n```mermaid\nflowchart LR\n订单[订单] --> 投影\n```\n'
        self.assertEqual(MODULE.count_core_chinese_chars(text),6)

    def test_legacy_entry_cannot_lend_validity_to_an_empty_anchor(self):
        text='# 第1章\n论点[[1]](#ref-1)。\n## 参考资料\n[1] 来源\n<a id="ref-1"></a>\n'
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'chapter.md';p.write_text(text)
            self.assertTrue(MODULE.validate_citation_numbers(p))


if __name__ == "__main__":
    unittest.main()
