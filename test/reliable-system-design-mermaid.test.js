'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { test } = require('node:test');
const { JSDOM } = require('jsdom');

const source = fs.readFileSync(path.join(__dirname,
  '../books/reliable-system-design/mermaid-init.js'), 'utf8');

function initialize(theme) {
  // mdBook 0.5 uses prefixed button IDs; rendering must not depend on them.
  const dom = new JSDOM(`<html class="${theme}"><body>
    <button id="mdbook-theme-light"></button>
    <button id="mdbook-theme-navy"></button>
  </body></html>`);
  const configurations = [];
  let reloads = 0;
  vm.runInNewContext(source, {
    document: dom.window.document,
    MutationObserver: dom.window.MutationObserver,
    mermaid: { initialize: configuration => configurations.push(configuration) },
    window: { location: { reload: () => { reloads += 1; } } }
  });
  return { dom, configurations, reloads: () => reloads };
}

test('Mermaid initializes against the mdBook 0.5 theme markup', () => {
  for (const [theme, expected] of [['light', 'default'], ['navy', 'dark']]) {
    const instance = initialize(theme);
    assert.equal(instance.configurations.length, 1);
    assert.equal(instance.configurations[0].theme, expected);
    instance.dom.window.close();
  }
});

test('theme class changes rerender only when the Mermaid color family changes', async () => {
  for (const [from, to, reloads] of [
    ['light', 'navy', 1], ['coal', 'light', 1],
    ['light', 'rust', 0], ['navy', 'ayu', 0]
  ]) {
    const instance = initialize(from);
    instance.dom.window.document.documentElement.className = to;
    await new Promise(resolve => setImmediate(resolve));
    assert.equal(instance.reloads(), reloads, `${from} to ${to}`);
    instance.dom.window.close();
  }
});
