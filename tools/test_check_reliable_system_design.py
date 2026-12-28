import importlib.util
import tempfile
import io
import json
from contextlib import redirect_stdout
from unittest.mock import patch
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
    def test_all_chapters_use_fifty_thousand_character_upper_limit(self):
        self.assertEqual(MODULE._length_limits(13), (35000, 50000))
        self.assertEqual(MODULE._length_limits(10), (20000, 50000))
        self.assertEqual(MODULE._length_limits(14), (25000, 50000))
        self.assertEqual(MODULE._length_limits(6), (40000, 50000))

    def test_new_security_chapter_and_current_commerce_references(self):
        self.assertEqual(MODULE.CHAPTER_SPEC[16],
                         ('chapters/16-security-access-control-resource-isolation.md', 20000, 50000))
        for text in ('第 22 章商品发现', '第 6 章订单履约'):
            self.assertFalse(any('旧章节结构' in warning for warning in
                                 MODULE._chapter_warnings(Path('example.md'), text)))
        self.assertTrue(any('旧章节结构' in warning for warning in
                            MODULE._chapter_warnings(Path('example.md'), '第三部分实战')))

    def test_missing_opening_or_fence_language_is_a_cli_error(self):
        relative = "chapters/01-example.md"
        with tempfile.TemporaryDirectory() as tmp, patch.object(MODULE, "EXPECTED_CHAPTERS", (1,)), patch.dict(
                MODULE.CHAPTER_SPEC, {1: (relative, 100, 2000)}):
            root = Path(tmp)
            src = root / MODULE.SOURCE_RELATIVE_ROOT
            chapter = src / relative
            chapter.parent.mkdir(parents=True)
            for nav in ("README.md", "SUMMARY.md"):
                (src / nav).write_text(f"- [第 1 章]({relative})", encoding="utf-8")
            for opening, fence, expected_error in [
                ("", "```text\n示例\n```", "开篇结论"),
                ("> **本章结论**：先保存意图。", "```\n示例\n```", "语言标识"),
                ("> **一页结论**：\n> 先保存意图。", "~~~text\n示例\n~~~", None),
            ]:
                with self.subTest(expected_error=expected_error):
                    text = "# 1 示例\n" + opening + "\n## 1.1 正文\n" + "字" * 600 + "\n" + fence
                    chapter.write_text(text, encoding="utf-8")
                    with redirect_stdout(io.StringIO()) as output:
                        status = MODULE.main(["--root", str(root), "--json"])
                    result = json.loads(output.getvalue())
                    self.assertEqual(status, 1 if expected_error else 0, result)
                    if expected_error:
                        self.assertTrue(any(expected_error in e for e in result["errors"]))
                    self.assertTrue(any("清单" in w for w in result["warnings"]))

    def test_opening_conclusion_requires_visible_content_before_first_section(self):
        for opening, missing in [
            ("> **本章结论**：持久化后才能确认。", False),
            ("> **一页结论**：\n> 先保存意图。", False),
            ("> **本章结论**： <!-- 待补 -->", True),
            ('> **本章结论**：<a id="anchor"></a>', True),
            ("> **本章结论**：\n\n正文另起一段。", True),
            ("> **本章结论**：[](https://example.org)", True),
            ("> **本章结论**：https://example.org", True),
            ("> **本章结论**：\n> ### 后续标题", True),
            ("> **本章结论**：[先保存意图](https://example.org)。", False),
            ("正文谈及本章结论。", True),
            ("## 1.1 起点\n> **本章结论**：出现太晚。", True),
        ]:
            with self.subTest(opening=opening):
                errors = MODULE._chapter_format_errors(Path("example.md"), opening)
                self.assertEqual(any("开篇结论" in e for e in errors), missing)

    def test_editorial_headings_and_fence_languages_use_visible_blocks(self):
        text = ("正文提及检查清单和反模式。\n<!-- ### 反模式 -->\n"
                "```md\n### 检查清单\n```\n~~~\n示例\n~~~\n")
        warnings = MODULE._chapter_warnings(Path("example.md"), text)
        for expected in ("检查清单", "反模式"):
            self.assertTrue(any(expected in w for w in warnings), expected)
        self.assertTrue(any("example.md:6" in e for e in MODULE._chapter_format_errors(Path("example.md"), text)))
        fixed = text.replace("~~~\n示例", "~~~text\n示例") + "### 评审清单\n### 常见反模式\n"
        warnings = MODULE._chapter_warnings(Path("example.md"), fixed)
        self.assertFalse(any(any(key in w for key in ("清单", "反模式", "围栏")) for w in warnings))
        self.assertFalse(any("围栏" in e for e in MODULE._chapter_format_errors(Path("example.md"), fixed)))

    def test_preformatted_headings_do_not_satisfy_editorial_warnings(self):
        text = "<pre>\n### 检查清单\n### 反模式\n</pre>\n"
        warnings = MODULE._chapter_warnings(Path("example.md"), text)
        for expected in ("检查清单", "反模式"):
            self.assertTrue(any(expected in warning for warning in warnings), expected)

    def test_margin_remains_cli_warning_at_499_and_not_500(self):
        relative = "chapters/01-example.md"
        with tempfile.TemporaryDirectory() as tmp, patch.object(MODULE, "EXPECTED_CHAPTERS", (1,)), patch.dict(
                MODULE.CHAPTER_SPEC, {1: (relative, 100, 1000)}):
            root = Path(tmp)
            src = root / MODULE.SOURCE_RELATIVE_ROOT
            chapter = src / relative
            chapter.parent.mkdir(parents=True)
            for nav in ("README.md", "SUMMARY.md"):
                (src / nav).write_text(f"- [第 1 章]({relative})", encoding="utf-8")
            for margin in (499, 500):
                text = "# 1\n> **本章结论**：先保存意图。\n## 1.1 S\n### 检查清单\n### 常见反模式\n| 约束 | 选择 |\n| --- | --- |\n| 场景 | ADR |\n"
                text += "字" * (100 + margin - MODULE.count_core_chinese_chars(text))
                self.assertEqual(MODULE.count_core_chinese_chars(text), 100 + margin)
                chapter.write_text(text, encoding="utf-8")
                with redirect_stdout(io.StringIO()) as output:
                    status = MODULE.main(["--root", str(root), "--json"])
                result = json.loads(output.getvalue())
                self.assertEqual(status, 0, result["errors"])
                self.assertEqual(set(result), {"errors", "warnings", "counts", "reference_counts"})
                self.assertEqual(result["errors"], [])
                self.assertEqual(len(result["warnings"]), int(margin < 500))
                self.assertEqual(any("余量" in w for w in result["warnings"]), margin < 500)

    def test_parse_navigation_and_match_chapter_paths(self):
        summary = """# System Design Primer

- [第 1 章 方法论](chapters/01-method.md)
- [第 13 章 营销与计价系统](chapters/13-marketing-pricing-system.md)
- [第 14 章 商品发现](chapters/14-discovery.md)
- [第 15 章 订单与履约](chapters/15-fulfillment.md)
"""
        readme = """| [第 1 章](chapters/01-method.md) | 方法论 |
| [第 13 章](chapters/13-marketing-pricing-system.md) | 营销与计价 |
| [第 14 章](chapters/14-discovery.md) | 商品发现 |
| [第 15 章](chapters/15-fulfillment.md) | 订单与履约 |
"""

        self.assertEqual(
            MODULE.parse_summary(summary),
            {
                1: "chapters/01-method.md",
                13: "chapters/13-marketing-pricing-system.md",
                14: "chapters/14-discovery.md",
                15: "chapters/15-fulfillment.md",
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

    def test_chapter_discovery_rejects_stray_sources_instead_of_ignoring_them(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp)
            chapter = source / "chapters/01-example.md"
            chapter.parent.mkdir()
            chapter.write_text("# 第 1 章 示例", encoding="utf-8")
            (source / "README.md").write_text("# 入口", encoding="utf-8")
            self.assertEqual(MODULE.discover_chapters(source), {1: chapter})
            for stray in ("part01/02-old.md", "chapters/nested/02-extra.md",
                          "chapters/draft.md", "02-extra.md", "chapters/01-duplicate.md"):
                with self.subTest(stray=stray):
                    path = source / stray
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text("# 示例", encoding="utf-8")
                    with self.assertRaises(ValueError):
                        MODULE.discover_chapters(source)
                    path.unlink()

    def test_h3_limits_at_six_seven_eight_and_nine(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "chapter.md"
            for count in (6, 7, 8, 9):
                with self.subTest(count=count):
                    path.write_text("# Chapter\n## 1.1 Section\n" +
                                    "### Detail\n" * count, encoding="utf-8")
                    errors, warnings = MODULE.validate_h3_limits(path)
                    self.assertEqual(bool(errors), count > 6)
                    self.assertEqual(warnings, [])
                    if errors or warnings:
                        self.assertIn("1.1 Section", (errors + warnings)[0])
                        self.assertIn(str(count), (errors + warnings)[0])

    def test_h2_limits_share_visible_inventory(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "chapter.md"
            for count in (6, 7):
                for setext in (False, True):
                    with self.subTest(count=count, setext=setext):
                        headings = "".join(f"1.{i} Section\n---\n" if setext else
                                           f"  ## 1.{i} Section\n" for i in range(1, count + 1))
                        path.write_text("---\ntitle: metadata\n---\n# Chapter\n" + headings +
                                        "```md\n## Hidden\n```\n<!-- ## Hidden -->\n", encoding="utf-8")
                        errors = MODULE.validate_headings(path, 1)
                        self.assertEqual(bool(errors), count > 6, errors)

    def test_chapter_h2_exceptions_are_bounded_and_chapter_specific(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "chapter.md"
            for chapter in (*range(1, 23), None):
                limit = 8 if chapter == 4 else 7 if chapter == 14 else 6
                for count in (6, 7, 8, 9):
                    with self.subTest(chapter=chapter, count=count):
                        number = chapter or 1
                        path.write_text("# Chapter\n" + "".join(
                            f"## {number}.{i} Section\n" for i in range(1, count + 1)),
                            encoding="utf-8")
                        errors = MODULE.validate_headings(path, chapter)
                        self.assertEqual(bool(errors), count > limit, errors)

    def test_support_document_heading_limits_reach_cli(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(MODULE, "EXPECTED_CHAPTERS", ()), patch.object(
                MODULE, "validate_navigation", side_effect=lambda root: []):
            root = Path(tmp)
            src = root / MODULE.SOURCE_RELATIVE_ROOT
            (src / "appendix").mkdir(parents=True)
            for name in ("README.md", "appendix/glossary.md"):
                for count in (6, 7):
                    with self.subTest(name=name, count=count):
                        path = src / name
                        path.write_text("# Guide\n" + "## Topic\n" * count, encoding="utf-8")
                        with redirect_stdout(io.StringIO()) as output:
                            status = MODULE.main(["--root", str(root), "--json"])
                        result = json.loads(output.getvalue())
                        self.assertEqual(status, int(count > 6), result)
                        path.unlink()

    def test_navigation_and_metadata_do_not_add_headings(self):
        text = ("---\ntitle: Metadata\n---\n# Chapter\n"
                "<!-- cross-navigation:start -->\n## Navigation\n"
                "### Hidden\n<!-- cross-navigation:end -->\n"
                "  ## 1.1 Visible\n  ### Detail\n")
        self.assertEqual(list(MODULE.heading_inventory(text)),
                         [(1, "Chapter", 4), (2, "1.1 Visible", 9), (3, "Detail", 10)])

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

    def test_final_profile_adds_short_links_feed_and_im_preserving_existing_limits(self):
        self.assertEqual(MODULE.EXPECTED_CHAPTERS, tuple(range(1, 21)))
        for number in [*range(2, 6), *range(8, 11), 12, 15, 16, 18, 20]:
            self.assertEqual(MODULE._length_limits(number), (20_000, 50_000))
        self.assertEqual(MODULE._length_limits(11), (10_000, 50_000))
        self.assertEqual(MODULE._length_limits(17), (10_000, 50_000))
        self.assertEqual(MODULE._length_limits(6), (40_000, 50_000))
        self.assertEqual(MODULE._length_limits(13), (35_000, 50_000))
        self.assertEqual(MODULE._length_limits(7), (30_000, 50_000))
        self.assertEqual(MODULE._length_limits(1), (33_000, 50_000))
        for number in (14, 19):
            self.assertEqual(MODULE._length_limits(number), (25_000, 50_000))
        self.assertEqual(MODULE.CHAPTER_SPEC[9][0], 'chapters/09-reliable-async-processing.md')
        self.assertEqual(MODULE.CHAPTER_SPEC[11][0], 'chapters/11-short-link-system-design.md')
        self.assertEqual(MODULE.CHAPTER_SPEC[15][0], 'chapters/15-configuration-management.md')
        self.assertEqual(MODULE.CHAPTER_SPEC[17][0], 'chapters/17-feed-timeline-system.md')
        self.assertEqual(MODULE.CHAPTER_SPEC[18][0], 'chapters/18-instant-messaging-system-design.md')
        self.assertEqual(MODULE.CHAPTER_SPEC[6][0], 'chapters/06-order-system-cross-domain-transaction-orchestration.md')
        self.assertEqual(MODULE._length_limits(22), (None, None))
        self.assertNotIn(22, MODULE.CHAPTER_SPEC)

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
