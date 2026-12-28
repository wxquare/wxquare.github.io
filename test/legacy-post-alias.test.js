'use strict';

const assert = require('assert').strict;
const path = require('path');
const test = require('node:test');

const aliasScript = path.join(__dirname, '..', 'scripts/legacy-post-alias.js');

const existingPostAliases = [
  ['/2025/05/15/system-design/14-system-reliability/', 'system-design/06-system-reliability-engineering'],
  ['/2026/04/03/00-vibe-coding-vs-spec-coding/', 'AI/01-vibe-coding-vs-spec-coding'],
  ['/2026/04/05/AI/04-karpathy-evolving-knowledge-base/', 'AI/04-karpathy-evolving-knowledge-base'],
  ['/2020/08/13/AI/初始OpenCL及在的移动端的一些测试数据/', 'AI/06-opencl-mobile-performance-testing'],
  ['/2026/09/22/AI/tensorflow-model-optimization/', 'AI/07-tensorflow-model-optimization'],
  ['/2026/09/22/AI/tvm-operator-optimization-practice/', 'AI/08-tvm-operator-optimization-practice'],
  ['/2026/09/24/AI/2026-09-24-superpowers-source-workflow-practice/', 'AI/03-superpowers-source-workflow-practice'],
  ['/2020/08/13/AI/video-object-tracking/', 'AI/05-video-object-tracking-practice'],
  ['/2024/03/01/1-os-fundamentals/', 'fundamentals/01-operating-system-fundamentals'],
  ['/2024/03/02/2-network-fundamentals/', 'fundamentals/02-computer-network-fundamentals'],
  ['/2024/03/03/3-bash-shell/', 'fundamentals/03-bash-shell-practice'],
  ['/2024/03/04/4-python-practice/', 'fundamentals/04-python-practice'],
  ['/2024/03/05/5-cpp-practice/', 'fundamentals/05-cpp-practice'],
  ['/2024/03/06/6-golang-practice/', 'fundamentals/06-go-practice'],
  ['/2024/03/04/01-middleware-mysql/', 'fundamentals/07-mysql-database-practice'],
  ['/2024/03/06/02-middleware-redis/', 'fundamentals/08-redis-principles-and-practice'],
  ['/2024/03/10/03-middleware-kafka/', 'fundamentals/09-kafka-messaging-practice'],
  ['/2024/03/07/04-middleware-elasticsearch/', 'fundamentals/10-elasticsearch-search-practice'],
  ['/2024/12/20/05-infrastructure-k8s-docker/', 'fundamentals/11-docker-kubernetes-practice'],
  ['/fundamentals/1-os-fundamentals/', 'fundamentals/01-operating-system-fundamentals'],
  ['/fundamentals/2-network-fundamentals/', 'fundamentals/02-computer-network-fundamentals'],
  ['/fundamentals/3-bash-shell/', 'fundamentals/03-bash-shell-practice'],
  ['/fundamentals/4-python-practice/', 'fundamentals/04-python-practice'],
  ['/fundamentals/5-cpp-practice/', 'fundamentals/05-cpp-practice'],
  ['/fundamentals/6-golang-practice/', 'fundamentals/06-go-practice'],
  ['/fundamentals/01-middleware-mysql/', 'fundamentals/07-mysql-database-practice'],
  ['/fundamentals/02-middleware-redis/', 'fundamentals/08-redis-principles-and-practice'],
  ['/fundamentals/03-middleware-kafka/', 'fundamentals/09-kafka-messaging-practice'],
  ['/fundamentals/04-middleware-elasticsearch/', 'fundamentals/10-elasticsearch-search-practice'],
  ['/fundamentals/05-infrastructure-k8s-docker/', 'fundamentals/11-docker-kubernetes-practice'],
  ['/system-design/02-middleware-redis/', 'fundamentals/08-redis-principles-and-practice'],
  ['/system-design/03-middleware-kafka/', 'fundamentals/09-kafka-messaging-practice'],
  ['/system-design/04-middleware-elasticsearch/', 'fundamentals/10-elasticsearch-search-practice'],
  ['/system-design/07-system-reliability-engineering/', 'system-design/06-system-reliability-engineering'],
  ['/system-design/41-acc-clean-arch-ddd-cqrs/', 'system-design/02-clean-architecture-ddd-cqrs'],
  ['/system-design/42-acc-clean-code/', 'system-design/03-clean-code-practice'],
  ['/system-design/44-acc-code-review/', 'system-design/05-architecture-code-review-checklist']
];

const retiredPostSlugs = new Set([
  'AI/01-vibe-coding-vs-spec-coding',
  'AI/02-ai-agent-workflow-practice',
  'AI/04-karpathy-evolving-knowledge-base',
  'AI/05-video-object-tracking-practice',
  'AI/06-opencl-mobile-performance-testing',
  'AI/07-tensorflow-model-optimization',
  'AI/08-tvm-operator-optimization-practice',
  'fundamentals/07-mysql-database-practice',
  'fundamentals/08-redis-principles-and-practice',
  'fundamentals/09-kafka-messaging-practice',
  'fundamentals/10-elasticsearch-search-practice',
  'fundamentals/11-docker-kubernetes-practice',
  'other/01-hexo-github-pages-blog-setup',
  'other/02-ai-video-production-workflow',
  'other/03-ecommerce-agent-research-report',
  'system-design/01-system-design-methodology',
  'system-design/02-clean-architecture-ddd-cqrs',
  'system-design/03-clean-code-practice',
  'system-design/05-architecture-code-review-checklist',
  'system-design/06-system-reliability-engineering',
  'system-design/07-engineering-diagrams-ai-workflow'
]);
const expectedAliases = existingPostAliases.filter(([, slug]) => !retiredPostSlugs.has(slug));
const retiredPostAliases = existingPostAliases.filter(([, slug]) => retiredPostSlugs.has(slug));

const expectedUnavailableAliases = [
  ['/2026/04/02/01-claude-code-practices/', '/archives/'],
  ['/2026/04/03/02-agent-system-design-guid/', '/archives/'],
  ['/2026/04/03/03-dod-agent-design/', '/archives/']
];

const retiredDddRoutes = [
  'system-design/25-ecommerce-pricing-ddd/index.html',
  'system-design/43-acc-ddd-notes/index.html',
  '2026/09/23/system-design/45-ddd-principles-and-pricing-practice/index.html'
];

const expectedBookAliases = [
  ['/system-design/00-system-design-overview/', '/reliable-system-design/'],
  ['/2025/06/25/system-design/08-system-design-interview/', '/reliable-system-design/'],
  ['/system-design/34-ecommerce-long-transactions/', '/reliable-system-design/chapters/06-order-system-cross-domain-transaction-orchestration.html'],
  ['/2026/06/09/system-design/34-ecommerce-long-transactions/', '/reliable-system-design/chapters/06-order-system-cross-domain-transaction-orchestration.html'],
  ['/system-design/30-ecommerce-product-lifecycle-management/', '/reliable-system-design/chapters/07-long-lifecycle-business-process.html'],
  ['/2026/04/10/system-design/30-ecommerce-product-lifecycle-management/', '/reliable-system-design/chapters/07-long-lifecycle-business-process.html'],
  ['/system-design/29-ecommerce-b-side-ops/', '/reliable-system-design/chapters/07-long-lifecycle-business-process.html'],
  ['/2025/09/04/system-design/29-ecommerce-b-side-ops/', '/reliable-system-design/chapters/07-long-lifecycle-business-process.html'],
  ['/system-design/28-ecommerce-listing/', '/reliable-system-design/chapters/07-long-lifecycle-business-process.html'],
  ['/2025/08/21/system-design/28-ecommerce-listing/', '/reliable-system-design/chapters/07-long-lifecycle-business-process.html'],
  ['/2026/04/07/system-design/21-ecommerce-product-center/', '/reliable-system-design/chapters/07-long-lifecycle-business-process.html'],
  ['/2026/04/07/system-design/26-ecommerce-order-system/', '/reliable-system-design/chapters/06-order-system-cross-domain-transaction-orchestration.html'],
  ['/system-design/13-e-commerce/', '/reliable-system-design/chapters/01-system-design-guide-methodology.html'],
  ['/system-design/18-inventory-system-design/', '/reliable-system-design/chapters/05-inventory-system-reliable-write-invariants.html'],
  ['/system-design/20-ecommerce-overview/', '/reliable-system-design/chapters/01-system-design-guide-methodology.html'],
  ['/system-design/21-ecommerce-product-center/', '/reliable-system-design/chapters/07-long-lifecycle-business-process.html'],
  ['/system-design/22-ecommerce-inventory/', '/reliable-system-design/chapters/05-inventory-system-reliable-write-invariants.html'],
  ['/system-design/23-ecommerce-marketing-system/', '/reliable-system-design/chapters/19-marketing-pricing-system.html'],
  ['/system-design/24-ecommerce-pricing-engine/', '/reliable-system-design/chapters/19-marketing-pricing-system.html'],
  ['/system-design/26-ecommerce-order-system/', '/reliable-system-design/chapters/06-order-system-cross-domain-transaction-orchestration.html'],
  ['/system-design/27-ecommerce-payment-system/', '/reliable-system-design/chapters/06-order-system-cross-domain-transaction-orchestration.html'],
  ['/system-design/31-ecommerce-search-discovery/', '/reliable-system-design/chapters/20-ecommerce-discovery-checkout.html'],
  ['/system-design/32-ecommerce-cart-checkout/', '/reliable-system-design/chapters/20-ecommerce-discovery-checkout.html']
];

const retiredArchivedTvmAliases = [
  ['/2020/08/13/AI/tvm/TVM-GEMM-CPU/', '/2026/09/22/AI/05-tvm-operator-optimization-practice/'],
  ['/2020/08/13/AI/tvm/TVM-Graph-optimization/', '/2026/09/22/AI/05-tvm-operator-optimization-practice/'],
  ['/2020/08/13/AI/tvm/TVM-code-generation/', '/2026/09/22/AI/05-tvm-operator-optimization-practice/'],
  ['/2020/08/13/AI/tvm/TVM-hello/', '/2026/09/22/AI/05-tvm-operator-optimization-practice/'],
  ['/2020/08/13/AI/tvm/TVM-quantization/', '/2026/09/22/AI/05-tvm-operator-optimization-practice/'],
  ['/2020/08/13/AI/tvm/TVM-tutorial/', '/2026/09/22/AI/05-tvm-operator-optimization-practice/']
];

const retiredArchivedTrackingAliases = [
  ['/2020/08/13/AI/computer-vision/video-object-tracking/', '/2020/08/13/AI/06-video-object-tracking/'],
  ['/2020/08/13/AI/computer-vision/初始OpenCL及在的移动端的一些测试数据/', '/2020/08/13/AI/03-opencl-mobile-performance-testing/'],
  ['/2020/08/13/AI/computer-vision/DaSiamRPN/', '/2020/08/13/AI/06-video-object-tracking/'],
  ['/2020/08/13/AI/computer-vision/visp-template-tracker/', '/2020/08/13/AI/06-video-object-tracking/']
];

function mockConfig() {
  return {
    url: 'https://example.test',
    root: '/',
    relative_link: false,
    pretty_urls: { trailing_index: true, trailing_html: true }
  };
}

test('legacy post alias generator emits all compatibility redirects', () => {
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
    assert.equal(registrations[0].name, 'legacy-post-alias');

    const currentPostPaths = new Map([
      ['AI/04-karpathy-evolving-knowledge-base', '2026/04/05/AI/02-karpathy-evolving-knowledge-base/'],
      ['AI/06-opencl-mobile-performance-testing', '2020/08/13/AI/03-opencl-mobile-performance-testing/'],
      ['AI/07-tensorflow-model-optimization', '2026/09/22/AI/04-tensorflow-model-optimization/'],
      ['AI/08-tvm-operator-optimization-practice', '2026/09/22/AI/05-tvm-operator-optimization-practice/'],
      ['AI/03-superpowers-source-workflow-practice', '2026/09/24/AI/03-superpowers-source-workflow-practice/'],
      ['AI/05-video-object-tracking-practice', '2020/08/13/AI/06-video-object-tracking/']
    ]);
    const posts = existingPostAliases.map(([, slug]) => ({
      slug,
      path: currentPostPaths.get(slug) || `2026/04/01/${slug}/`
    }));
    const context = {
      config: mockConfig(),
      locals: { get: (name) => name === 'posts' ? posts : undefined }
    };
    const generated = registrations[0].fn.call(context);

    for (const route of retiredDddRoutes) {
      assert.ok(!generated.some((item) => item.path === route), `retired DDD redirect still generated: ${route}`);
    }

    for (const [route] of [...retiredPostAliases, ...retiredArchivedTvmAliases, ...retiredArchivedTrackingAliases]) {
      assert.ok(
        !generated.some((item) => item.path === `${route.slice(1)}index.html`),
        `retired post redirect still generated: ${route}`
      );
    }

    assert.equal(
      generated.length,
      expectedAliases.length + expectedUnavailableAliases.length + expectedBookAliases.length
    );
    assert.deepEqual(
      generated.map((item) => item.path).sort(),
      [...expectedAliases, ...expectedUnavailableAliases, ...expectedBookAliases]
        .map(([route]) => `${route.slice(1)}index.html`)
        .sort()
    );

    const redirect = generated.find((item) => item.path === 'system-design/13-e-commerce/index.html');
    assert.match(redirect.data, /rel="canonical"/);
    assert.match(redirect.data, /\/reliable-system-design\/chapters\/01-system-design-guide-methodology\.html/);
    assert.match(redirect.data, /location\.replace/);

    const interviewRedirect = generated.find((item) =>
      item.path === '2025/06/25/system-design/08-system-design-interview/index.html');
    assert.match(interviewRedirect.data, /href="\/reliable-system-design\/"/);
    assert.doesNotMatch(interviewRedirect.data, /system-design-interview-50\.html/);
  } finally {
    delete require.cache[aliasScript];
    if (previousHexo === undefined) delete global.hexo;
    else global.hexo = previousHexo;
  }
});

test('legacy post alias generator fails when a target post is missing', () => {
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

    const posts = existingPostAliases.filter(([, slug]) => slug !== 'AI/03-superpowers-source-workflow-practice').map(([, slug]) => ({
      slug,
      path: `2026/04/01/${slug}/`
    }));
    const context = {
      config: mockConfig(),
      locals: { get: () => posts }
    };

    assert.throws(
      () => registrations[0].fn.call(context),
      /Missing post for legacy alias: AI\/03-superpowers-source-workflow-practice/
    );
  } finally {
    delete require.cache[aliasScript];
    if (previousHexo === undefined) delete global.hexo;
    else global.hexo = previousHexo;
  }
});
