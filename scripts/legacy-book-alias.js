'use strict';

const bookRedirects = {
  ...require('../.agents/config/retired-system-design-urls.json'),
  ...require('../.agents/config/retired-ai-book-urls.json')
};

function escapeAttribute(value) {
  return value
    .replaceAll('&', '&amp;')
    .replaceAll('"', '&quot;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;');
}

function redirectHtml(targetUrl) {
  const escapedUrl = escapeAttribute(targetUrl);
  const javascriptUrl = JSON.stringify(targetUrl);

  return `<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <link rel="canonical" href="${escapedUrl}">
  <meta http-equiv="refresh" content="0; url=${escapedUrl}">
  <title>页面已迁移</title>
</head>
<body>
  <p>页面已迁移到 <a href="${escapedUrl}">${escapedUrl}</a>。</p>
  <script>const target = new URL(${javascriptUrl}, location.href); if (location.search) target.search = location.search; if (location.hash) target.hash = location.hash; location.replace(target.href);</script>
</body>
</html>
`;
}

function registerLegacyBookAlias(hexoContext) {
  hexoContext.extend.generator.register('legacy-book-alias', () => [
    {
      path: 'ecommerce-book/index.html',
      data: redirectHtml('/booklist/')
    },
    ...Object.entries(bookRedirects).filter(([oldPath]) => !['/reliable-system-design/index.html', '/ai-book/index.html'].includes(oldPath)).map(([oldPath, target]) => ({
      path: oldPath.endsWith('/') ? oldPath.slice(1) + 'index.html' : oldPath.slice(1),
      data: redirectHtml(target)
    }))
  ]);
}

if (typeof hexo !== 'undefined') registerLegacyBookAlias(hexo);

module.exports = { redirectHtml, registerLegacyBookAlias };
