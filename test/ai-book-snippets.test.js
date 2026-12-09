'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { spawnSync } = require('node:child_process');
const { test } = require('node:test');
const { collectFences, checkSnippet, checkBook } = require('../tools/check-ai-book-snippets');
const script = path.resolve(__dirname, '../tools/check-ai-book-snippets.js');

const block = (language, code, extra = {}) => ({ file: 'example.md', line: 7, language, code, skipReason: null, ...extra });

function rootFixture(t, content) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'ai-book-snippets-'));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  for (const [name, text] of Object.entries(content)) {
    const file = path.join(root, name);
    fs.mkdirSync(path.dirname(file), { recursive: true });
    fs.writeFileSync(file, text);
  }
  return root;
}

for (const [language, code] of [['json', '{"ok":true}'], ['jsonl', '{"a":1}\n{"a":2}'], ['yaml', 'items:\n  - one\n  - two'], ['python', 'def add(a, b):\n    return a + b']]) {
  test(`accepts a complete ${language} example`, () => {
    assert.equal(checkSnippet(block(language, code)).status, 'passed');
  });
}

test('independent JSON objects require JSONL rather than a JSON waiver', () => {
  const sample = block('json', '{"a":1}\n{"a":2}');
  assert.equal(checkSnippet(sample).status, 'failed');
  assert.equal(checkSnippet({ ...sample, language: 'jsonl' }).status, 'passed');
});

test('JSONL validates every nonempty line and reports its actual source line', () => {
  const result = checkSnippet(block('jsonl', '{"ok":1}\n\n{"bad":}'));
  assert.equal(result.status, 'failed');
  assert.equal(result.line, 10);
  assert.match(result.diagnostic, /example\.md:10/);
});

test('rejects malformed JSON rather than silently ignoring it', () => {
  assert.equal(checkSnippet(block('json', '{"x":}')).status, 'failed');
});

test('YAML rejects duplicate keys and malformed collections', () => {
  assert.equal(checkSnippet(block('yaml', 'a: 1\na: 2')).status, 'failed');
  assert.equal(checkSnippet(block('yaml', 'a: [unclosed')).status, 'failed');
});

test('Python syntax diagnostics retain source file and line', () => {
  const result = checkSnippet(block('python', 'x = 1\ndef broken(:\n    pass'));
  assert.equal(result.status, 'failed');
  assert.equal(result.line, 9);
  assert.match(result.diagnostic, /example\.md:9/);
});

test('Python examples are parsed without executing imports or file operations', t => {
  const root = rootFixture(t, {});
  const marker = path.join(root, 'must-not-exist');
  const code = `from pathlib import Path\nPath(${JSON.stringify(marker)}).write_text('executed')\nraise RuntimeError('must not execute')`;
  assert.equal(checkSnippet(block('python', code)).status, 'passed');
  assert.equal(fs.existsSync(marker), false);
});

test('nested tilde fences preserve opening line, language and code', () => {
  const markdown = '- Example\n\n  ~~~json\n  {"ok":true}\n  ~~~\n';
  const fences = collectFences(markdown, 'nested.md');
  assert.equal(fences.length, 1);
  assert.equal(fences[0].line, 3);
  assert.equal(fences[0].language, 'json');
  assert.equal(checkSnippet(fences[0]).status, 'passed');
});

test('blockquote fences and longer closing markers are handled', () => {
  const fences = collectFences('> ```json\n> {"ok":1}\n> ````\n', 'quoted.md');
  assert.equal(fences.length, 1);
  assert.equal(checkSnippet(fences[0]).status, 'passed');
});

test('a closing fence is never treated as the opening language of following prose', () => {
  const fences = collectFences('```json\n{}\n```\n\nordinary prose\n', 'sample.md');
  assert.equal(fences.length, 1);
});

test('an unclosed fence is rejected even if its content parses', () => {
  const fences = collectFences('```json\n{}\n', 'open.md');
  assert.equal(checkSnippet(fences[0]).status, 'failed');
});

test('explicit exemptions require a nonempty reason and are reported', () => {
  const [sample] = collectFences('```python skip-check: 外层分支被省略\n    return value\n```\n', 'partial.md');
  assert.equal(sample.skipReason, '外层分支被省略');
  assert.equal(checkSnippet(sample).status, 'skipped');
  const [empty] = collectFences('```python skip-check:\n???\n```\n', 'bad-skip.md');
  assert.equal(checkSnippet(empty).status, 'failed');
});

test('text blocks require an explicit purpose rather than hiding malformed JSON', () => {
  const [text] = collectFences('```text\n{bad json\n```\n', 'text.md');
  assert.equal(checkSnippet(text).status, 'failed');
});

test('unsupported languages are not reported as syntax passes', () => {
  const result = checkSnippet(block('ts', 'const n: number = 1;'));
  assert.equal(result.status, 'skipped');
  assert.equal(result.unsupported, true);
});

test('book report distinguishes checked examples, exemptions and unsupported languages', t => {
  const root = rootFixture(t, { 'chapter.md': '```json\n{}\n```\n\n```text skip-check: 架构示意\na -> b\n```\n\n```ts\nconst a = 1\n```\n' });
  const result = checkBook(root);
  assert.equal(result.passed, 1);
  assert.equal(result.skipped, 1);
  assert.equal(result.unsupported, 1);
  assert.equal(result.failed, 0);
  assert.match(result.exemptions[0].reason, /架构示意/);
});

test('CLI exits nonzero for bad examples and emits machine-readable diagnostics', t => {
  const root = rootFixture(t, { 'bad.md': '```json\n{"bad":}\n```\n' });
  const result = spawnSync(process.execPath, [script, '--root', root, '--json'], { encoding: 'utf8' });
  assert.equal(result.status, 1, result.stderr);
  const report = JSON.parse(result.stdout);
  assert.equal(report.failed, 1);
  assert.match(report.diagnostics[0].diagnostic, /bad\.md:2/);
});

test('missing Python is a tool error, not a passing or exempt example', t => {
  const root = rootFixture(t, { 'python.md': '```python\nx = 1\n```\n' });
  const result = spawnSync(process.execPath, [script, '--root', root, '--json'], { encoding: 'utf8', env: { ...process.env, PATH: '' } });
  assert.equal(result.status, 2, result.stderr);
  assert.match(result.stderr, /python3/);
});

test('zero supported examples cannot produce a successful CLI gate', t => {
  const root = rootFixture(t, { 'empty.md': '```ts\nconst x = 1\n```\n' });
  assert.equal(spawnSync(process.execPath, [script, '--root', root], { encoding: 'utf8' }).status, 1);
});

test('invalid CLI options are invocation errors', () => {
  assert.equal(spawnSync(process.execPath, [script, '--unknown'], { encoding: 'utf8' }).status, 2);
});
