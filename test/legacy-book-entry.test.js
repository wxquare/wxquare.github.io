'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');

const root = path.resolve(__dirname, '..');
const aliasScript = path.join(root, 'scripts/legacy-book-alias.js');

test('canonical booklist page guides readers to both current books', () => {
  const bookList = fs.readFileSync(path.join(root, 'source/booklist/index.md'), 'utf8');
  const menuConfig = fs.readFileSync(path.join(root, 'themes/next/_config.yml'), 'utf8');
  const zhCN = fs.readFileSync(path.join(root, 'themes/next/languages/zh-CN.yml'), 'utf8');

  assert.match(bookList, /\/reliable-system-design\//);
  assert.match(bookList, /\/ai-book\//);
  assert.match(menuConfig, /^  book: \/booklist\/ \|\| fa fa-book$/m);
  assert.doesNotMatch(menuConfig, /^  categories: \/categories\/ \|\| fa fa-th$/m);
  assert.match(zhCN, /^  book: Books$/m);
  assert.doesNotMatch(bookList, /\/ecommerce-book\//);
  assert.equal(fs.existsSync(path.join(root, 'source/ecommerce-book/index.md')), false);
});

test('legacy ecommerce-book URL redirects to canonical booklist', () => {
  const registrations = [];
  const previousHexo = global.hexo;

  try {
    global.hexo = {
      extend: {
        generator: {
          register(name, fn) {
            registrations.push({ name, fn });
          }
        }
      }
    };

    delete require.cache[aliasScript];
    require(aliasScript);

    assert.equal(registrations.length, 1);
    assert.equal(registrations[0].name, 'legacy-book-alias');
    const routes = registrations[0].fn();

    assert.ok(routes.some(route => route.path === 'reliable-system-design/index.html'));
    assert.equal(new Set(routes.map(route => route.path)).size, routes.length);
    assert.match(routes[0].data, /rel="canonical"/);
    assert.match(routes[0].data, /url=\/booklist\//);
    assert.match(routes[0].data, /location\.replace/);
  } finally {
    delete require.cache[aliasScript];
    if (previousHexo === undefined) delete global.hexo;
    else global.hexo = previousHexo;
  }
});


test('retired system-design routes preserve destinations and incoming fragments', () => {
  const vm = require('node:vm');
  const redirects = require('../.agents/config/retired-system-design-urls.json');
  const { registerLegacyBookAlias } = require('../scripts/legacy-book-alias');
  let generator;
  registerLegacyBookAlias({ extend: { generator: { register(name, fn) { generator = fn; } } } });
  const routes = generator();
  assert.equal(fs.existsSync(path.join(root, 'books/reliable-system-design')), false);
  for (const [oldPath, target] of Object.entries(redirects)) {
    const route = oldPath.endsWith('/') ? oldPath.slice(1) + 'index.html' : oldPath.slice(1);
    const output = routes.find(item => item.path === route);
    assert.ok(output, oldPath);
    assert.ok(target.startsWith('https://wxquare.github.io/reliable-system-design/'));
    assert.ok(output.data.includes('href="' + target + '"'));
    const script = output.data.match(/<script>([\s\S]*?)<\/script>/)[1];
    let destination;
    vm.runInNewContext(script, { URL, location: {
      href: 'https://wxquare.github.io' + oldPath + '?from=bookmark#inventory-mysql-baseline',
      search: '?from=bookmark', hash: '#inventory-mysql-baseline',
      replace(value) { destination = value; }
    } });
    assert.equal(destination, target + '?from=bookmark#inventory-mysql-baseline');
  }
});


test('retired AI routes preserve current chapters and historical section targets', () => {
  const vm = require('node:vm');
  const redirects = require('../.agents/config/retired-ai-book-urls.json');
  const { registerLegacyBookAlias } = require('../scripts/legacy-book-alias');
  let generator;
  registerLegacyBookAlias({ extend: { generator: { register(name, fn) { generator = fn; } } } });
  const routes = generator();
  assert.equal(fs.existsSync(path.join(root, 'books/ai-book')), false);
  assert.equal(fs.existsSync(path.join(root, 'tools/stage-books.js')), false);
  assert.equal(fs.existsSync(path.join(root, 'tools/check-ai-book-snippets.js')), false);
  assert.equal(new Set(routes.map(route => route.path)).size, routes.length);
  assert.ok(redirects['/ai-book/']);
  assert.ok(redirects['/ai-book/part1/05-train-llm-from-scratch.html']);
  assert.ok(redirects['/ai-book/part4/07-open-source-agent-components.html']);
  assert.ok(redirects['/ai-book/part5/01-agent-frontier-research.html']);
  assert.ok(redirects['/ai-book/appendix/ai-agent-engineering.html']);
  assert.equal(redirects['/ai-book/part2/02-prompt-engineering.html'],
    'https://wxquare.github.io/ai-engineering/part3/02-context-engineering.html#task-protocol');
  for (const [oldPath, target] of Object.entries(redirects)) {
    const route = oldPath.endsWith('/') ? oldPath.slice(1) + 'index.html' : oldPath.slice(1);
    const output = routes.find(item => item.path === route);
    assert.ok(output, oldPath);
    assert.ok(target.startsWith('https://wxquare.github.io/ai-engineering/'));
    const script = output.data.match(/<script>([\s\S]*?)<\/script>/)[1];
    for (const [search, hash] of [['', ''], ['?from=bookmark', ''], ['?from=bookmark', '#knowledge']]) {
      let destination;
      vm.runInNewContext(script, { URL, location: {
        href: 'https://wxquare.github.io' + oldPath + search + hash, search, hash,
        replace(value) { destination = value; }
      } });
      const expected = new URL(target);
      if (search) expected.search = search;
      if (hash) expected.hash = hash;
      assert.equal(destination, expected.href, oldPath);
    }
  }
});
