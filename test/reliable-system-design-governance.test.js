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
  return [...markdown.matchAll(/\[第\s*(\d+)\s*章[^\]]*\]\((part0[12]\/[^)]+\.md)\)/g)]
    .map((match) => ({ number: Number(match[1]), path: match[2] }));
}

test('active navigation exposes chapters 1 through 18 exactly once', () => {
  const summaryEntries = chapterEntries(read('SUMMARY.md'));
  const readmeEntries = chapterEntries(read('README.md'));

  assert.deepEqual(
    summaryEntries.map((entry) => entry.number),
    Array.from({ length: 18 }, (_, index) => index + 1)
  );
  assert.deepEqual(readmeEntries, summaryEntries);
  assert.equal(
    summaryEntries.find((entry) => entry.number === 11).path,
    'part01/11-configuration-management.md'
  );
  assert.equal(
    summaryEntries.find((entry) => entry.number === 16).path,
    'part02/16-marketing-pricing-system.md'
  );
  assert.equal(
    summaryEntries.find((entry) => entry.number === 17).path,
    'part02/17-ecommerce-discovery-checkout.md'
  );
  assert.equal(
    summaryEntries.find((entry) => entry.number === 18).path,
    'part02/18-ecommerce-order-fulfillment.md'
  );
  assert.doesNotMatch(read('SUMMARY.md'), /第三部分/);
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
  assert.match(agents, /第 17 章覆盖商品发现与交易准备，第 18 章覆盖创单、支付、履约与售后/);
  assert.doesNotMatch(agents, /第三部分实战章节/);
});

const commerceSlugs = ['ecommerce-overview', 'product-center-supply-governance',
  'inventory-system', 'marketing-pricing-system', 'ecommerce-discovery-checkout',
  'ecommerce-order-fulfillment'];

test('security chapter precedes commerce and superseded URLs point directly to final chapters', () => {
  const entries = chapterEntries(read('SUMMARY.md'));
  assert.equal(entries[11].path, 'part01/12-security-access-control-resource-isolation.md');
  const config = fs.readFileSync(path.join(bookRoot, 'book.toml'), 'utf8');
  const redirects = new Map([...config.matchAll(/^"([^"\n]+)" = "([^"\n]+)"$/gm)]
    .filter(match => match[1].startsWith('/')).map(match => [match[1], match[2]]));
  commerceSlugs.forEach((slug, index) => {
    const oldNumber = index + 12;
    const finalName = `${oldNumber + 1}-${slug}`;
    assert.equal(redirects.get(`/part02/${oldNumber}-${slug}.html`), `${finalName}.html`);
    assert.ok(fs.existsSync(path.join(sourceRoot, 'part02', `${finalName}.md`)));
    assert.ok(!fs.existsSync(path.join(sourceRoot, 'part02', `${oldNumber}-${slug}.md`)));
  });
  for (const [from, target] of redirects) {
    const resolved = path.posix.normalize(path.posix.join(path.posix.dirname(from), target));
    assert.ok(!redirects.has(resolved), `redirect chain: ${from} -> ${resolved}`);
    const source = resolved === '/index.html' ? 'README.md' : resolved.slice(1).replace(/\.html$/, '.md');
    assert.ok(fs.existsSync(path.join(sourceRoot, source)), `missing redirect destination: ${resolved}`);
  }
});
