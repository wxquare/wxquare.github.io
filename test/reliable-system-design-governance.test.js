'use strict';

const assert = require('node:assert/strict');
const { spawnSync } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const { test } = require('node:test');

const repoRoot = path.resolve(__dirname, '..');
const bookRoot = path.join(repoRoot, 'books', 'reliable-system-design');
const sourceRoot = path.join(bookRoot, 'src');
const checker = path.join(repoRoot, 'tools', 'check-reliable-system-design.py');
const agents = fs.readFileSync(path.join(repoRoot, 'AGENTS.md'), 'utf8');

function read(relativePath) {
  return fs.readFileSync(path.join(sourceRoot, relativePath), 'utf8');
}

function chapterEntries(markdown) {
  return [...markdown.matchAll(/\[第\s*(\d+)\s*章[^\]]*\]\((chapters\/[^)]+\.md)\)/g)]
    .map((match) => ({ number: Number(match[1]), path: match[2] }));
}

test('active navigation includes cache, short-link, Feed and IM chapters with continuous numbering', () => {
  const summaryEntries = chapterEntries(read('SUMMARY.md'));
  const readmeEntries = chapterEntries(read('README.md'));

  assert.deepEqual(
    summaryEntries.map((entry) => entry.number),
    Array.from({ length: 20 }, (_, index) => index + 1)
  );
  assert.deepEqual(readmeEntries, summaryEntries);
  assert.equal(summaryEntries.find(entry => entry.number === 9).path, 'chapters/09-reliable-async-processing.md');
  assert.equal(summaryEntries.find(entry => entry.number === 11).path,
    'chapters/11-short-link-system-design.md');
  assert.equal(summaryEntries.find(entry => entry.number === 17).path,
    'chapters/17-feed-timeline-system.md');
  assert.equal(summaryEntries.find(entry => entry.number === 18).path,
    'chapters/18-instant-messaging-system-design.md');
  for (const entry of summaryEntries) {
    assert.match(read(entry.path), new RegExp(`^# 第 ${entry.number} 章 `, 'm'));
  }
  assert.equal(
    summaryEntries.find((entry) => entry.number === 15).path,
    'chapters/15-configuration-management.md'
  );
  assert.equal(
    summaryEntries.find((entry) => entry.number === 19).path,
    'chapters/19-marketing-pricing-system.md'
  );
  assert.equal(
    summaryEntries.find((entry) => entry.number === 20).path,
    'chapters/20-ecommerce-discovery-checkout.md'
  );
  assert.equal(
    summaryEntries.find((entry) => entry.number === 6).path,
    'chapters/06-order-system-cross-domain-transaction-orchestration.md'
  );
  assert.ok(!fs.existsSync(path.join(sourceRoot, 'part02/19-ecommerce-order-fulfillment.md')));
  assert.doesNotMatch(read('SUMMARY.md'), /第三部分/);
});

test('the manuscript has exactly 20 chapter sources in one directory without Part grouping', () => {
  const entries = chapterEntries(read('SUMMARY.md'));
  const files = fs.readdirSync(path.join(sourceRoot, 'chapters')).sort();
  assert.equal(files.length, 20);
  assert.deepEqual(files, entries.map(entry => path.basename(entry.path)).sort());
  for (const part of ['part01', 'part02']) {
    assert.ok(!fs.existsSync(path.join(sourceRoot, part)));
  }
  assert.doesNotMatch(read('SUMMARY.md'), /^# 第[一二三四]部分/m);
  assert.doesNotMatch(read('README.md'), /第一部分|第二部分|方法论篇|电商实战篇/);
  for (const entry of entries) {
    const title = read(entry.path).match(/^# (.+)$/m)[1];
    for (const navigation of ['README.md', 'SUMMARY.md']) {
      assert.ok(read(navigation).includes(`[${title}](${entry.path})`), `${navigation}: ${title}`);
    }
  }
});

test('all 20 former active chapter URLs redirect directly to their canonical chapters', () => {
  const config = fs.readFileSync(path.join(bookRoot, 'book.toml'), 'utf8');
  const redirects = new Map([...config.matchAll(/^"(\/[^"\n]+)" = "([^"\n]+)"$/gm)]
    .map(match => [match[1], match[2]]));
  for (const entry of chapterEntries(read('SUMMARY.md'))) {
    const filename = path.basename(entry.path).replace(/\.md$/, '.html');
    const old = `/${entry.number <= 18 ? 'part01' : 'part02'}/${filename}`;
    const target = redirects.get(old);
    assert.ok(target, `missing former active URL: ${old}`);
    assert.equal(path.posix.normalize(path.posix.join(path.posix.dirname(old), target)),
      `/${entry.path.replace(/\.md$/, '.html')}`);
  }
});

test('numbered chapter link labels agree with the canonical target chapter', () => {
  const files = ['README.md', 'SUMMARY.md',
    ...chapterEntries(read('SUMMARY.md')).map(entry => entry.path),
    ...fs.readdirSync(path.join(sourceRoot, 'appendix')).filter(file => file.endsWith('.md'))
      .map(file => `appendix/${file}`)];
  for (const file of files) {
    for (const match of read(file).matchAll(/\[第\s*(\d+)\s*章[^\]]*\]\(([^)]+)\)/g)) {
      const number = match[2].match(/(?:^|\/)(\d{2})-[^/]*\.md(?:#.*)?$/)?.[1];
      if (number) assert.equal(Number(match[1]), Number(number), `${file}: ${match[0]}`);
    }
  }
});

test('inventory has one canonical chapter 5 source and chapter 7 covers product lifecycle', () => {
  const entries = chapterEntries(read('SUMMARY.md'));
  assert.equal(entries.find(entry => entry.number === 5).path, 'chapters/05-inventory-system-reliable-write-invariants.md');
  assert.equal(entries.find(entry => entry.number === 7).path, 'chapters/07-long-lifecycle-business-process.md');
  assert.match(read('chapters/07-long-lifecycle-business-process.md'), /^## 7\.3 商品生命周期设计/m);
  assert.equal(entries.find(entry => entry.number === 10).path, 'chapters/10-product-detail-cache-system.md');
  assert.ok(!fs.existsSync(path.join(sourceRoot, 'part02/16-inventory-system.md')));
  const chapter = read('chapters/05-inventory-system-reliable-write-invariants.md');
  assert.match(chapter, /^# 第 5 章 库存系统设计：并发预占、流水记账与库存准确性/m);
  assert.match(chapter, /CREATE TABLE inventory_document_tab/);
  assert.match(chapter, /-- rsd-example: inventory-mutate/);
  assert.doesNotMatch(chapter, /^#{1,3} (?:第 16 章|16\.)/m);
});

test('explicit chapter numbers are not contradicted by generated ordinal labels', () => {
  const config = fs.readFileSync(path.join(bookRoot, 'book.toml'), 'utf8');
  assert.match(config, /^no-section-label\s*=\s*true$/m);
});

test('reliable-system-design checker passes the repository source', () => {
  const result = spawnSync('python3', [checker], {
    cwd: repoRoot,
    encoding: 'utf8',
  });

  assert.equal(result.status, 0, `${result.stdout}\n${result.stderr}`);
});

test('AGENTS.md declares the system-design source boundary and generated output', () => {
  assert.match(agents, /books\/reliable-system-design\/src\//);
  assert.match(agents, /books\/reliable-system-design\/book\.toml/);
  assert.match(agents, /books\/reliable-system-design\/images\//);
  assert.match(agents, /books\/\*\/book\//);
  assert.match(agents, /第 18 章覆盖即时通讯的会话账本/);
  assert.match(agents, /第 20 章覆盖商品发现与交易准备/);
  assert.match(agents, /原第 19 章订单、支付、履约与售后内容已整合进第 6 章/);
  assert.doesNotMatch(agents, /第三部分实战章节/);
});

const commerceSlugs = ['ecommerce-overview', 'product-center-supply-governance',
  'inventory-system', 'marketing-pricing-system', 'ecommerce-discovery-checkout',
  'ecommerce-order-fulfillment'];

test('security, Feed and IM precede commerce and superseded URLs point directly to final chapters', () => {
  const entries = chapterEntries(read('SUMMARY.md'));
  assert.equal(entries[15].path, 'chapters/16-security-access-control-resource-isolation.md');
  assert.equal(entries[16].path, 'chapters/17-feed-timeline-system.md');
  assert.equal(entries[17].path, 'chapters/18-instant-messaging-system-design.md');
  const config = fs.readFileSync(path.join(bookRoot, 'book.toml'), 'utf8');
  const redirects = new Map([...config.matchAll(/^"([^"\n]+)" = "([^"\n]+)"$/gm)]
    .filter(match => match[1].startsWith('/')).map(match => [match[1], match[2]]));
  commerceSlugs.forEach((slug, index) => {
    const oldNumber = index + 12;
    const finalNumber = index < 2 ? oldNumber + 7 : oldNumber + 5;
    const finalName = `${finalNumber}-${slug}`;
    const canonicalSource = slug === 'inventory-system' ? 'chapters/05-inventory-system-reliable-write-invariants.md'
      : slug === 'ecommerce-order-fulfillment' ? 'chapters/06-order-system-cross-domain-transaction-orchestration.md'
        : slug === 'product-center-supply-governance' ? 'chapters/07-long-lifecycle-business-process.md'
          : slug === 'ecommerce-overview' ? 'chapters/01-system-design-guide-methodology.md'
            : slug === 'marketing-pricing-system' ? 'chapters/19-marketing-pricing-system.md'
              : 'chapters/20-ecommerce-discovery-checkout.md';
    const target = path.posix.relative('part02', canonicalSource).replace(/\.md$/, '.html');
    assert.equal(redirects.get(`/part02/${oldNumber}-${slug}.html`), target);
    assert.ok(fs.existsSync(path.join(sourceRoot, canonicalSource)));
    assert.ok(!fs.existsSync(path.join(sourceRoot, 'part02', `${oldNumber}-${slug}.md`)));
  });
  const previousActiveRedirects = {
    '/part02/17-ecommerce-overview.html': '../chapters/01-system-design-guide-methodology.html',
    '/part02/18-product-center-supply-governance.html': '../chapters/07-long-lifecycle-business-process.html',
  };
  for (const [from, target] of Object.entries(previousActiveRedirects)) {
    assert.equal(redirects.get(from), target);
  }
  for (const [from, target] of redirects) {
    const resolved = path.posix.normalize(path.posix.join(path.posix.dirname(from), target));
    assert.ok(!redirects.has(resolved), `redirect chain: ${from} -> ${resolved}`);
    const source = resolved === '/index.html' ? 'README.md' : resolved.slice(1).replace(/\.html$/, '.md');
    assert.ok(fs.existsSync(path.join(sourceRoot, source)), `missing redirect destination: ${resolved}`);
  }
});

test('chapter 1 combines design methods and the commerce case', () => {
  const chapter = read('chapters/01-system-design-guide-methodology.md');
  assert.match(chapter, /^# 第 1 章 系统设计与架构：建模、决策与演进$/m);
  const sections = [...chapter.matchAll(/^## (1\.\d+) .+$/gm)].map(match => match[1]);
  assert.deepEqual(sections, ['1.1', '1.2', '1.3', '1.4', '1.5', '1.6']);
  assert.ok(!fs.existsSync(path.join(sourceRoot, 'part02/19-ecommerce-overview.md')));
  const config = fs.readFileSync(path.join(bookRoot, 'book.toml'), 'utf8');
  assert.ok(config.includes('"/part02/19-ecommerce-overview.html" = "../chapters/01-system-design-guide-methodology.html"'));
});
