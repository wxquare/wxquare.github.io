#!/usr/bin/env python3
"""检查 System Design Primer 的活动章节结构、篇幅和引用编号。"""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
BOOK_RELATIVE_ROOT = Path("books/reliable-system-design")
SOURCE_RELATIVE_ROOT = BOOK_RELATIVE_ROOT / "src"
EXPECTED_CHAPTERS = tuple(range(1, 21))
CHAPTER_SPEC = {
    1: ('chapters/01-system-design-guide-methodology.md', 33000, 50000),
    2: ('chapters/02-coding-principles-design-patterns.md', 20000, 50000),
    3: ('chapters/03-production-resilience-safeguards.md', 20000, 50000),
    4: ('chapters/04-data-modeling-evolution.md', 20000, 50000),
    5: ('chapters/05-inventory-system-reliable-write-invariants.md', 20000, 50000),
    6: ('chapters/06-order-system-cross-domain-transaction-orchestration.md', 40000, 50000),
    7: ('chapters/07-long-lifecycle-business-process.md', 30000, 50000),
    8: ('chapters/08-task-scheduling-reliable-execution.md', 20000, 50000),
    9: ('chapters/09-reliable-async-processing.md', 20000, 50000),
    10: ('chapters/10-product-detail-cache-system.md', 20000, 50000),
    # User-requested initial draft; see AGENTS.md section 10.7.
    11: ('chapters/11-short-link-system-design.md', 10000, 50000),
    12: ('chapters/12-data-flow-complex-read.md', 20000, 50000),
    13: ('chapters/13-near-real-time-statistics.md', 35000, 50000),
    14: ('chapters/14-high-concurrency-hotspot-governance.md', 25000, 50000),
    15: ('chapters/15-configuration-management.md', 20000, 50000),
    16: ('chapters/16-security-access-control-resource-isolation.md', 20000, 50000),
    # User-requested approximately 10,000-character Feed initial draft.
    17: ('chapters/17-feed-timeline-system.md', 10000, 50000),
    18: ('chapters/18-instant-messaging-system-design.md', 20000, 50000),
    19: ('chapters/19-marketing-pricing-system.md', 25000, 50000),
    20: ('chapters/20-ecommerce-discovery-checkout.md', 20000, 50000),
}
CHAPTER_LINK_RE = re.compile(
    r"\[第\s*(\d+)\s*章[^\]]*\]\((chapters/[^/)]+\.md)\)"
)
CHAPTER_FILE_RE = re.compile(r"^(\d+)-[^/]+\.md$")
H1_RE = re.compile(r"^#\s+(.+?)\s*$")
H2_RE = re.compile(r"^ {0,3}##\s+(.+?)\s*$")
REFERENCE_HEADING_RE = re.compile(r"^#{1,6}\s+.*(?:参考资料|参考文献|延伸阅读).*$")
REFERENCE_ENTRY_RE = re.compile(r"^\s*\[(\d+)\]\s+")
URL_RE = re.compile(r"https?://[^\s)>]+")
INLINE_CODE_RE = re.compile(r"`[^`\n]*`")


def parse_chapter_links(markdown: str) -> List[Tuple[int, str]]:
    """Return active chapter links in source order."""

    return [(int(number), relative_path) for number, relative_path in CHAPTER_LINK_RE.findall(markdown)]


def parse_summary(markdown: str) -> Dict[int, str]:
    """Return the chapter mapping declared by SUMMARY.md."""

    return {number: relative_path for number, relative_path in parse_chapter_links(markdown)}


def parse_readme(markdown: str) -> Dict[int, str]:
    """Return the chapter mapping declared by the reader-facing README."""

    return {number: relative_path for number, relative_path in parse_chapter_links(markdown)}


def discover_chapters(source_root: Path) -> Dict[int, Path]:
    """Find canonical chapters and reject stray or unnumbered chapter sources."""

    chapters: Dict[int, Path] = {}
    chapter_root = source_root / "chapters"
    for path in sorted(source_root.rglob("*.md")):
        match = CHAPTER_FILE_RE.match(path.name)
        if match is None:
            if chapter_root in path.parents:
                raise ValueError(f"章节文件必须使用编号文件名：{path}")
            continue
        if path.parent != chapter_root:
            raise ValueError(f"活动章节必须直接位于 chapters/：{path}")
        number = int(match.group(1))
        if number in chapters:
            raise ValueError(
                f"章节文件编号重复：{chapters[number]} 与 {path} 都是第 {number} 章"
            )
        chapters[number] = path
    return chapters


def validate_navigation(root: Path) -> List[str]:
    """Validate SUMMARY, README, and active source chapter mappings."""

    source_root = root / SOURCE_RELATIVE_ROOT
    summary_path = source_root / "SUMMARY.md"
    readme_path = source_root / "README.md"
    errors: List[str] = []

    try:
        summary_text = summary_path.read_text(encoding="utf-8")
        readme_text = readme_path.read_text(encoding="utf-8")
    except OSError as error:
        return [f"无法读取书稿导航文件：{error}"]

    summary_entries = parse_chapter_links(summary_text)
    readme_entries = parse_chapter_links(readme_text)

    for label, entries in (("SUMMARY.md", summary_entries), ("README.md", readme_entries)):
        numbers = [number for number, _ in entries]
        if numbers != list(EXPECTED_CHAPTERS):
            errors.append(
                f"{label} 必须按顺序各包含活动章节 {list(EXPECTED_CHAPTERS)} 一次，实际章节编号为：{numbers}"
            )

    summary_map = parse_summary(summary_text)
    readme_map = parse_readme(readme_text)
    if summary_map != readme_map:
        errors.append("README.md 与 SUMMARY.md 的活动章节路径不一致")

    try:
        source_chapters = discover_chapters(source_root)
    except ValueError as error:
        errors.append(str(error))
        source_chapters = {}

    source_numbers = sorted(source_chapters)
    if source_numbers != list(EXPECTED_CHAPTERS):
        errors.append(
            f"活动章节源码必须覆盖 {list(EXPECTED_CHAPTERS)} 各一次，实际源码编号为：{source_numbers}"
        )

    for number in EXPECTED_CHAPTERS:
        relative_path = summary_map.get(number)
        if relative_path is None:
            continue
        chapter_path = source_root / relative_path
        if not chapter_path.is_file():
            errors.append(f"SUMMARY.md 的第 {number} 章路径不存在：{relative_path}")
        source_path = source_chapters.get(number)
        if source_path is not None and source_path.relative_to(source_root).as_posix() != relative_path:
            errors.append(
                f"第 {number} 章导航路径与源码文件不一致：{relative_path} != "
                f"{source_path.relative_to(source_root).as_posix()}"
            )

    return errors


def _visible_markdown(text: str) -> str:
    """Remove metadata/comments while preserving source line numbers."""
    def blank(match):
        return "\n" * match.group(0).count("\n")
    text = re.sub(r"\A---\s*\n.*?\n---\s*(?:\n|$)", blank, text, flags=re.S)
    text = re.sub(r"<!--\s*cross-navigation:start\s*-->.*?<!--\s*cross-navigation:end\s*-->", blank, text, flags=re.S)
    return text


def markdown_blocks(text: str):
    """Parse fences before HTML comments so code literals cannot hide headings."""
    lines = _visible_markdown(text).splitlines(keepends=True)
    index = 0
    comment = False
    while index < len(lines):
        line = lines[index]
        opening = None if comment else re.match(r"^ {0,3}(`{3,}|~{3,})([^\n]*)", line)
        if opening:
            fence, info = opening.groups()
            language = info.strip().split()[0].lower() if info.strip() else ""
            first = index
            index += 1
            body = []
            closing = re.compile(r"^ {0,3}" + re.escape(fence[0]) + "{" + str(len(fence)) + r",}\s*$")
            while index < len(lines) and not closing.match(lines[index]):
                body.append(lines[index])
                index += 1
            closed = index < len(lines)
            yield "fence", language, "".join(body), first + 1, closed
            if closed:
                index += 1
            continue
        if not comment and re.match(r"^ {0,3}<pre(?:\s|>)", line, re.IGNORECASE):
            first = index
            while index < len(lines):
                index += 1
                if re.search(r"</pre\s*>", lines[index - 1], re.IGNORECASE):
                    break
            yield "html-pre", "", "".join(lines[first:index]), first + 1, True
            continue
        visible = []
        rest = line
        while rest:
            if comment:
                end = rest.find("-->")
                if end < 0:
                    break
                rest = rest[end + 3:]
                comment = False
            else:
                start = rest.find("<!--")
                if start < 0:
                    visible.append(rest)
                    break
                visible.append(rest[:start])
                rest = rest[start + 4:]
                comment = True
        clean = "".join(visible)
        if not clean.endswith("\n") and line.endswith("\n"):
            clean += "\n"
        kind = "indented-code" if re.match(r"^(?: {4}|\t)", clean) else "line"
        yield kind, "", clean, index + 1, True
        index += 1


def strip_fenced_code_blocks(text: str) -> str:
    """Hide all fences, including nested examples, retaining useful line positions."""
    return "".join(content if kind == "line" else "\n" * (content.count("\n") + 2)
                   for kind, _, content, _, _ in markdown_blocks(text))


def _mermaid_lines(content: str) -> List[str]:
    return [clean for row in content.splitlines()
            if (clean := row.split("%%", 1)[0].strip())]


def _substantive_mermaid(content: str, closed: bool = True) -> bool:
    lines = _mermaid_lines(content)
    known = r"^(?:flowchart|graph|sequenceDiagram|stateDiagram(?:-v2)?|erDiagram|classDiagram|gantt|journey|pie|mindmap|timeline|quadrantChart|xychart-beta|sankey-beta)\b"
    if not closed or len(lines) < 2 or not re.match(known, lines[0]):
        return False
    # This is a source-level guard, not a replacement for renderer validation.
    if re.match(r"^(?:flowchart|graph)\b", lines[0]):
        return any(re.search(r"--|==|\.\.|\[[^\]]+\]|\([^)]*\)|\{[^}]+\}", row)
                   for row in lines[1:])
    return any(re.search(r"[\w\u4e00-\u9fff]", row) for row in lines[1:])


def _diagram_label_content(content: str) -> str:
    visible = "\n".join(_mermaid_lines(content))
    # Remove only the definition identifier, never its displayed bracket label.
    return re.sub(r"(?<![\w])([\w\u4e00-\u9fff]+)(?=\s*[\[({])", "", visible)


def diagram_sections(path: Path) -> List[Dict[str, object]]:
    """Inventory figures strictly inside the owning H2 range."""
    sections = []
    current = None
    seen = set()
    blocks = list(markdown_blocks(path.read_text(encoding="utf-8")))
    for index, (kind, language, content, line, closed) in enumerate(blocks):
        if kind == "line":
            heading = H2_RE.match(content)
            setext = (content.strip() and not content.lstrip().startswith("#") and index + 1 < len(blocks)
                      and blocks[index + 1][0] == "line"
                      and re.match(r"^ {0,3}-{3,}\s*$", blocks[index + 1][2]))
            if heading or setext:
                current = {"heading": heading.group(1) if heading else content.strip(), "line": line, "figures": [], "issues": []}
                sections.append(current)
            if current is None:
                continue
            content = INLINE_CODE_RE.sub("", content)
            targets = re.findall(r"!\[[^\]]*\]\(([^\s)]+)(?:\s+[^)]*)?\)", content)
            targets += re.findall(r'<img\b[^>]*\bsrc=[\"\x27]([^\"\x27]+)[\"\x27]', content, re.I)
            for target in targets:
                from urllib.parse import unquote, urlsplit
                parts = urlsplit(target.strip("<>"))
                if parts.scheme or parts.netloc:
                    current["issues"].append(f"外部图片需本地可验证资源：{target}")
                    continue
                asset = path.parent / unquote(parts.path)
                if not asset.is_file():
                    current["issues"].append(f"图片不存在：{target}")
                    continue
                identity = "asset:" + str(asset.resolve())
                if identity in seen:
                    current["issues"].append(f"重复复用图片：{target}")
                else:
                    seen.add(identity)
                    current["figures"].append(identity)
        elif current is not None and language == "mermaid":
            if not _substantive_mermaid(content, closed):
                current["issues"].append("Mermaid 图为空、围栏未闭合或缺少有效图形语句")
                continue
            identity = "mermaid:" + re.sub(r"\s+", "", "\n".join(_mermaid_lines(content)))
            if identity in seen:
                current["issues"].append("重复复用 Mermaid 图")
            else:
                seen.add(identity)
                current["figures"].append(identity)
    return sections


def validate_diagram_coverage(path: Path) -> List[str]:
    """Validate existing figures without requiring decorative figures per H2."""
    errors = []
    for section in diagram_sections(path):
        label = f"{path}:{section['line']}: {section['heading']}"
        errors.extend(f"{label}：{issue}" for issue in section["issues"])
    for kind, language, content, line, _ in markdown_blocks(path.read_text(encoding="utf-8")):
        if kind == "line" and re.match(r"^图 \d+-\d+：[^\n]*的关键关系。\s*$", content):
            errors.append(f"{path}:{line}: 图注需说明机制或结论，不能只复述标题")
        if kind == "fence" and language == "mermaid":
            labels = re.findall(r'\["([^"\n]+)"\]', "\n".join(_mermaid_lines(content)))
            stems = [re.sub(r"的(?:约束|机制|验证)$", "", label) for label in labels]
            if (len(labels) == 3 and len(set(stems)) == 1
                    and [label[len(stems[0]):] for label in labels] == ["的约束", "的机制", "的验证"]):
                errors.append(f"{path}:{line}: Mermaid 占位链缺少具体信息")
    return errors


def _body_before_references(text: str) -> str:
    lines = text.splitlines(keepends=True)
    for index, line in enumerate(lines):
        if REFERENCE_HEADING_RE.match(line):
            return "".join(lines[:index])
    return text


def strip_non_core_content(text: str) -> str:
    """Count prose and diagram labels, not technical code or bibliography."""
    visible = []
    for kind, language, content, _, closed in markdown_blocks(text):
        if kind == "line":
            if REFERENCE_HEADING_RE.match(content):
                break
            visible.append(content)
        elif language == "mermaid" and _substantive_mermaid(content, closed):
            visible.append(_diagram_label_content(content))
    text = re.sub(r"</?[A-Za-z][^>]*>", "", "".join(visible))
    text = URL_RE.sub("", text)
    return INLINE_CODE_RE.sub("", text)


def is_basic_cjk(char: str) -> bool:
    return "\u4e00" <= char <= "\u9fff"


def count_core_chinese_chars(text: str) -> int:
    return sum(1 for char in strip_non_core_content(text) if is_basic_cjk(char))


def heading_inventory(text: str):
    """Return visible ATX/Setext headings as (level, title, source line)."""
    blocks = list(markdown_blocks(text))
    consumed = set()
    for index, (kind, _, content, line, _) in enumerate(blocks):
        if kind != "line" or index in consumed:
            continue
        atx = re.match(r"^ {0,3}(#{1,6})\s+(.+?)\s*#*\s*$", content)
        if atx:
            yield len(atx.group(1)), atx.group(2), line
        elif content.strip() and not re.match(r"^ {0,3}(?:[-=*]\s*){3,}$", content) and index + 1 < len(blocks):
            next_kind, _, underline, _, _ = blocks[index + 1]
            setext = re.match(r"^ {0,3}(=+|-+)\s*$", underline) if next_kind == "line" else None
            if setext:
                consumed.add(index + 1)
                yield (1 if setext.group(1)[0] == "=" else 2), content.strip(), line


def validate_headings(path: Path, chapter_number: Optional[int] = None) -> List[str]:
    """Validate numbering; chapters 4/14 permit eight/seven H2s, others six."""
    headings = list(heading_inventory(path.read_text(encoding="utf-8")))
    h1 = [item for item in headings if item[0] == 1]
    h2 = [item for item in headings if item[0] == 2]
    errors: List[str] = []
    if chapter_number is not None and len(h1) != 1:
        errors.append(f"{path}: 一级标题数量必须为 1，实际为 {len(h1)}")
    h2_limit = {4: 8, 14: 7}.get(chapter_number, 6)
    if len(h2) > h2_limit:
        errors.append(f"{path}: 二级标题数量不得超过 {h2_limit} 个，实际为 {len(h2)}")
    if chapter_number is not None:
        for _, title, line in h2:
            match = re.match(r"(\d+)\.(\d+)\b", title)
            if match is None or int(match.group(1)) != chapter_number:
                errors.append(f"{path}:{line}: 二级标题必须使用第 {chapter_number} 章编号：{title}")
    return errors


def validate_h3_limits(path: Path) -> Tuple[List[str], List[str]]:
    """Enforce a hard six-H3 cap independently inside each H2."""
    sections = []
    current = None
    for level, title, line in heading_inventory(path.read_text(encoding="utf-8")):
        if level == 2:
            current = {"title": title, "line": line, "count": 0}
            sections.append(current)
        elif level == 1:
            current = None
        elif level == 3 and current is not None:
            current["count"] += 1
    errors = [f"{path}:{section['line']}: {section['title']}: 三级标题数量不得超过 6 个，实际为 {section['count']}"
              for section in sections if section["count"] > 6]
    return errors, []


def _references(text: str):
    plain = strip_fenced_code_blocks(text)
    body = _body_before_references(plain)
    tail = plain[len(body):]
    legacy = {int(m.group(1)) for row in tail.splitlines() if (m := REFERENCE_ENTRY_RE.match(row))}
    anchors = re.findall(r'<a\b[^>]*\bid=[\"\x27](ref-\d+)[\"\x27]', tail)
    linked_entries = {int(m.group(1)) for row in tail.splitlines()
                      if (m := re.match(r"^\s*\d+\.\s+<a\b[^>]*\bid=[\"\x27]ref-(\d+)[\"\x27][^>]*></a>\s*(.+)$", row))
                      and re.sub(r"<[^>]+>", "", m.group(2)).strip()}
    numbers = legacy | linked_entries
    return body, numbers, anchors, linked_entries


def validate_citation_numbers(path: Path) -> List[str]:
    body, references, anchors, linked_entries = _references(path.read_text(encoding="utf-8"))
    body = INLINE_CODE_RE.sub("", body)
    cited = {int(n) for n in re.findall(r"\[(\d+)\]", body)}
    errors = [f"{path}: 正文引用 [{n}] 没有对应的参考资料条目" for n in sorted(cited - references)]
    explicit_links = re.findall(r"\[\[(\d+)\]\]\(#(ref-\d+)\)", body)
    first_uses = list(dict.fromkeys(int(number) for number, _ in explicit_links))
    if first_uses != sorted(first_uses):
        errors.append(f"{path}: 正文引用首次出现顺序必须递增，实际为 {first_uses}")
    for number, anchor in explicit_links:
        if anchor not in anchors or int(number) not in linked_entries or anchor != f"ref-{number}":
            errors.append(f"{path}: 正文引用锚点不存在或编号不匹配：{anchor}")
    if anchors:
        for anchor in sorted(set(anchors)):
            if anchors.count(anchor) > 1:
                errors.append(f"{path}: 参考锚点重复：{anchor}")
        linked_used = {int(n) for n, a in explicit_links if a in anchors and a == f"ref-{n}" and int(n) in linked_entries}
        errors.extend(f"{path}: 参考资料 [{n}] 未被正文引用" for n in sorted(references - linked_used))
    return errors


def _reference_count(path: Path) -> int:
    return len(_references(path.read_text(encoding="utf-8"))[1])


def _has_markdown_table(text: str) -> bool:
    return bool(re.search(r"^\s*\|?.+\|.+\|?\s*$", text, re.MULTILINE)) and bool(
        re.search(r"^\s*\|?\s*:?-{3,}", text, re.MULTILINE)
    )


def _chapter_format_errors(path: Path, text: str) -> List[str]:
    errors: List[str] = []
    opening_lines = []
    before_section = True
    for kind, language, content, line, _ in markdown_blocks(text):
        if kind == "fence" and not language:
            errors.append(f"{path}:{line}: 代码围栏缺少语言标识，纯文本可使用 text")
        if kind != "line":
            if before_section:
                opening_lines.append("")
            continue
        if H2_RE.match(content):
            before_section = False
        if before_section:
            opening_lines.append(content.rstrip("\n"))

    label = re.compile(r"^(?:\*\*)?(?:本章结论|一页结论)(?:\*\*)?[ \t]*[：:]")
    in_conclusion = False
    has_conclusion = False
    for row in opening_lines:
        quote = re.match(r"^ {0,3}>[ \t]*(.*)$", row)
        if not quote:
            in_conclusion = False
            continue
        body = quote.group(1)
        start = label.match(body)
        if start:
            in_conclusion = True
            body = body[start.end():].lstrip()
        if not in_conclusion:
            continue
        if re.match(r"^#{1,6}(?:\s|$)", body):
            in_conclusion = False
            continue
        body = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", body)
        body = re.sub(r"</?[A-Za-z][^>]*>|https?://[^\s<>]+", "", body)
        if re.search(r"[^\W_]", body):
            has_conclusion = True
            break
    if not has_conclusion:
        errors.append(f"{path}: 首个二级标题前缺少含正文的开篇结论引用块")
    return errors


def _chapter_warnings(path: Path, text: str) -> List[str]:
    warnings: List[str] = []
    headings = []
    for kind, language, content, line, _ in markdown_blocks(text):
        if kind == "line":
            heading = re.match(r"^ {0,3}#{2,6}[ \t]+(.+)", content)
            if heading:
                headings.append(heading.group(1))
    if not any("清单" in title for title in headings):
        warnings.append(f"{path}: 未发现检查清单标题，请确认读者可执行的检查项")
    if not any("反模式" in title for title in headings):
        warnings.append(f"{path}: 未发现反模式标题，请确认失败条件和替代方案")
    if not _has_markdown_table(text):
        warnings.append(f"{path}: 未发现明显的约束表或方案选型表，请人工确认")
    if not re.search(r"\bADR\b|决策记录|架构决策", text, re.IGNORECASE):
        warnings.append(f"{path}: 未发现明显 ADR 结构，请人工确认关键取舍是否已记录")
    if re.search(r"第三部分", text):
        warnings.append(f"{path}: 出现疑似旧章节结构引用，请人工确认是否为历史说明")
    return warnings


def _length_limits(chapter_number: int) -> Tuple[Optional[int], Optional[int]]:
    spec = CHAPTER_SPEC.get(chapter_number)
    return (spec[1], spec[2]) if spec else (None, None)


def validate_book(root: Path) -> Tuple[List[str], List[str], Dict[str, int]]:
    """Return errors, warnings, and core Chinese counts for the active chapters."""

    source_root = root / SOURCE_RELATIVE_ROOT
    errors = validate_navigation(root)
    warnings: List[str] = []
    counts: Dict[str, int] = {}

    try:
        chapters = discover_chapters(source_root)
    except ValueError:
        chapters = {}

    for chapter_number in EXPECTED_CHAPTERS:
        path = chapters.get(chapter_number)
        if path is None:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as error:
            errors.append(f"无法读取章节文件 {path}：{error}")
            continue

        if path.relative_to(source_root).as_posix() != CHAPTER_SPEC[chapter_number][0]:
            errors.append(f"{path}: 活动路径不符合章节定义")
        errors.extend(validate_headings(path, chapter_number))
        h3_errors, h3_warnings = validate_h3_limits(path)
        errors.extend(h3_errors)
        warnings.extend(h3_warnings)
        errors.extend(validate_diagram_coverage(path))
        errors.extend(validate_citation_numbers(path))
        errors.extend(_chapter_format_errors(path, text))
        warnings.extend(_chapter_warnings(path, text))

        count = count_core_chinese_chars(text)
        relative_path = path.relative_to(root).as_posix()
        counts[relative_path] = count
        minimum, maximum = _length_limits(chapter_number)
        if minimum is not None and count < minimum + 500:
            warnings.append(f"{path}: 核心正文为 {count} 字，距下限 {minimum} 的余量不足 500 字")
        if minimum is not None and count < minimum:
            errors.append(f"{path}: 核心正文中文汉字数为 {count}，低于下限 {minimum}")
        if maximum is not None and count > maximum:
            errors.append(f"{path}: 核心正文中文汉字数为 {count}，超过上限 {maximum}")

    for support in [source_root / "README.md", *sorted((source_root / "appendix").glob("*.md"))]:
        if not support.is_file():
            continue
        errors.extend(validate_headings(support))
        support_errors, support_warnings = validate_h3_limits(support)
        errors.extend(support_errors)
        warnings.extend(support_warnings)
        errors.extend(validate_diagram_coverage(support))
    return errors, warnings, counts


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="检查 System Design Primer 活动章节的结构与篇幅。")
    parser.add_argument(
        "--root",
        type=Path,
        default=REPOSITORY_ROOT,
        help=f"仓库根目录（默认：{REPOSITORY_ROOT}）",
    )
    parser.add_argument("--json", action="store_true", dest="as_json", help="以 JSON 输出结果。")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    root = args.root.expanduser().resolve()
    errors, warnings, counts = validate_book(root)

    reference_counts = {name: _reference_count(root / name) for name in counts}

    if args.as_json:
        print(
            json.dumps(
                {"errors": errors, "warnings": warnings, "counts": counts, "reference_counts": reference_counts},
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        for relative_path, count in sorted(counts.items()):
            print(f"📏 {relative_path}: {count} 个核心中文汉字")
        for relative_path, count in sorted(reference_counts.items()):
            print(f"📚 {relative_path}: {count} 条参考资料（信息项，来源质量另行审查）")
        for warning in warnings:
            print(f"⚠️  {warning}")
        for error in errors:
            print(f"❌ {error}")

    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
