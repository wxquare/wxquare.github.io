#!/usr/bin/env node
'use strict';

const fs = require('node:fs');
const path = require('node:path');
const { spawnSync } = require('node:child_process');
const MarkdownIt = require('markdown-it');
const yaml = require('js-yaml');

const markdown = new MarkdownIt();
const supported = new Set(['json', 'jsonl', 'ndjson', 'yaml', 'yml', 'python', 'py']);

function collectFences(content, file) {
  const lines = content.split(/\r?\n/);
  return markdown.parse(content, {}).filter(token => token.type === 'fence').map(token => {
    const info = token.info.trim();
    const skipRequested = /\bskip-check\b/.test(info);
    const reason = info.match(/\bskip-check:\s*(.+)$/)?.[1]?.trim() || null;
    const marker = token.markup[0] === '`' ? '`' : '~';
    const close = new RegExp('^[ \\t]*(?:>[ \\t]*)*' + marker + '{' + token.markup.length + ',}[ \\t]*$');
    return {
      file, line: token.map[0] + 1,
      language: info.split(/\s+/, 1)[0].toLowerCase(),
      code: token.content, skipReason: reason, skipRequested,
      closed: token.map[1] - token.map[0] > 1 && close.test(lines[token.map[1] - 1] || '')
    };
  });
}

function failure(block, message, relativeLine = 1, column = 1) {
  const line = block.line + relativeLine;
  return { status: 'failed', file: block.file, line, column, diagnostic: `${block.file}:${line}:${column}: ${block.language || 'unlabeled'}: ${message}` };
}

function checkSnippet(block) {
  if (block.closed === false) return failure(block, 'unclosed fenced example', 0);
  if (block.skipRequested && !block.skipReason) return failure(block, 'skip-check requires a nonempty reason', 0);
  if (block.skipReason) return { status: 'skipped', reason: block.skipReason };
  if (block.language === 'text' || block.language === 'plaintext') {
    return failure(block, 'text examples require an explicit skip-check: purpose', 0);
  }
  if (!supported.has(block.language)) {
    return { status: 'skipped', unsupported: true, reason: `No syntax validator for ${block.language || 'unlabeled'}` };
  }
  try {
    if (block.language === 'json') {
      JSON.parse(block.code);
    } else if (block.language === 'jsonl' || block.language === 'ndjson') {
      const lines = block.code.split(/\r?\n/);
      if (!lines.some(line => line.trim())) return failure(block, 'JSONL requires at least one JSON value');
      for (let index = 0; index < lines.length; index++) {
        if (!lines[index].trim()) continue;
        try { JSON.parse(lines[index]); }
        catch (error) { return failure(block, error.message, index + 1); }
      }
    } else if (block.language === 'yaml' || block.language === 'yml') {
      yaml.loadAll(block.code, null, { filename: block.file });
    } else {
      // Parse only. Never import, compile for execution, or execute example code.
      const parser = [
        'import ast, json, sys',
        'try:',
        '    ast.parse(sys.stdin.read())',
        'except SyntaxError as error:',
        '    print(json.dumps({"line": error.lineno, "column": error.offset, "message": error.msg}))',
        '    sys.exit(1)'
      ].join('\n');
      const result = spawnSync('python3', ['-I', '-c', parser], {
        input: block.code, encoding: 'utf8', timeout: 5000, maxBuffer: 1024 * 1024
      });
      if (result.error || result.signal || (result.status !== 0 && result.status !== 1)) {
        throw new ToolError(`python3 syntax parser unavailable: ${result.error?.message || result.signal || result.stderr}`);
      }
      if (result.status === 1) {
        let issue;
        try { issue = JSON.parse(result.stdout); }
        catch { throw new ToolError(`python3 did not return a syntax diagnostic: ${result.stderr}`); }
        return failure(block, issue.message, issue.line || 1, issue.column || 1);
      }
    }
  } catch (error) {
    if (error instanceof ToolError) throw error;
    const jsonLine = error.message.match(/\bline (\d+) column (\d+)/);
    const relativeLine = error.mark ? error.mark.line + 1 : Number(jsonLine?.[1] || 1);
    const column = error.mark ? error.mark.column + 1 : Number(jsonLine?.[2] || 1);
    return failure(block, error.reason || error.message, relativeLine, column);
  }
  return { status: 'passed' };
}

class ToolError extends Error {}

function checkBook(root) {
  if (!fs.statSync(root).isDirectory()) throw new ToolError(`Not a Markdown source directory: ${root}`);
  const files = [];
  function visit(dir) {
    for (const entry of fs.readdirSync(dir, { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name))) {
      if (['archive', 'node_modules', 'book', '.git'].includes(entry.name)) continue;
      const file = path.join(dir, entry.name);
      if (entry.isDirectory()) visit(file);
      else if (entry.isFile() && entry.name.endsWith('.md')) files.push(file);
    }
  }
  visit(root);
  const report = { files: files.length, passed: 0, skipped: 0, unsupported: 0, failed: 0, diagnostics: [], exemptions: [], unvalidated: [], languages: {} };
  for (const file of files) {
    for (const block of collectFences(fs.readFileSync(file, 'utf8'), file)) {
      const result = checkSnippet(block);
      report.languages[block.language || 'unlabeled'] = (report.languages[block.language || 'unlabeled'] || 0) + 1;
      if (result.unsupported) {
        report.unsupported++;
        report.unvalidated.push({ file, line: block.line, language: block.language, reason: result.reason });
      } else {
        report[result.status === 'failed' ? 'failed' : result.status === 'passed' ? 'passed' : 'skipped']++;
        if (result.status === 'failed') report.diagnostics.push(result);
        if (result.status === 'skipped') report.exemptions.push({ file, line: block.line, language: block.language, reason: result.reason });
      }
    }
  }
  return report;
}

function main(args) {
  let root = path.resolve(__dirname, '../books/ai-book/src');
  let json = false;
  for (let i = 0; i < args.length; i++) {
    if (args[i] === '--json') json = true;
    else if (args[i] === '--root' && args[i + 1] && !args[i + 1].startsWith('--')) root = path.resolve(args[++i]);
    else throw new ToolError('Usage: check-ai-book-snippets.js [--root PATH] [--json]');
  }
  const report = checkBook(root);
  if (json) process.stdout.write(JSON.stringify(report, null, 2) + '\n');
  else {
    console.log(`AI book snippets: ${report.files} files; ${report.passed} passed; ${report.skipped} exemptions; ${report.unsupported} unsupported; ${report.failed} failed.`);
    for (const issue of report.diagnostics) console.error(issue.diagnostic);
    for (const item of report.exemptions) console.log(`${item.file}:${item.line}: ${item.language} exempt: ${item.reason}`);
    for (const item of report.unvalidated) console.log(`${item.file}:${item.line}: unvalidated language ${item.language || '(unlabeled)'}`);
    if (report.passed === 0) console.error('No supported examples were validated.');
  }
  return report.failed || report.passed === 0 ? 1 : 0;
}

if (require.main === module) {
  try { process.exitCode = main(process.argv.slice(2)); }
  catch (error) { console.error(error.message); process.exitCode = 2; }
}
module.exports = { collectFences, checkSnippet, checkBook };
