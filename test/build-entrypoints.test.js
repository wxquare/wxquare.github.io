'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const { spawnSync } = require('node:child_process');
const path = require('node:path');
const os = require('node:os');
const { test } = require('node:test');
const yaml = require('js-yaml');

const repoRoot = path.resolve(__dirname, '..');
const packageJson = JSON.parse(
  fs.readFileSync(path.join(repoRoot, 'package.json'), 'utf8')
);
const workflowDir = path.join(repoRoot, '.github/workflows');

test('package exposes canonical Hexo and mdBook build entrypoints', () => {
  assert.equal(packageJson.scripts.build, 'hexo generate');
  assert.equal(packageJson.scripts['build:ai-book'], 'mdbook build books/ai-book');
  assert.equal(packageJson.scripts['check:ai-book'], 'ruby books/ai-book/scripts/verify-editorial-integrity.rb');
  assert.equal(packageJson.scripts['check:ai-book-snippets'], 'node tools/check-ai-book-snippets.js');
  assert.equal(
    packageJson.scripts['build:reliable-system-design'],
    'mdbook build books/reliable-system-design'
  );
  assert.equal(
    packageJson.scripts['build:books'],
    'npm run build:ai-book && npm run build:reliable-system-design'
  );
  assert.equal(packageJson.scripts['stage:books'], 'node tools/stage-books.js');
  assert.equal(
    packageJson.scripts['check:reliable-system-design'],
    'python3 tools/check-reliable-system-design.py'
  );
  assert.equal(
    packageJson.scripts['server:site'],
    'npm run clean && npm run build && npm run build:books && npm run stage:books && hexo server -p 3000'
  );
  assert.equal(packageJson.scripts['server:reliable-system-design'], 'npm run server:site');
});

test('one GitHub Actions workflow builds and publishes all site areas', () => {
  const workflowFiles = fs
    .readdirSync(workflowDir)
    .filter((file) => file.endsWith('.yml') || file.endsWith('.yaml'))
    .sort();

  assert.deepEqual(workflowFiles, ['deploy-site.yml']);

});

const workflow = yaml.load(fs.readFileSync(path.join(workflowDir, 'deploy-site.yml'), 'utf8'));
const publishCondition = "github.event_name == 'push' && github.ref == 'refs/heads/hexo'";

test('every hexo push can publish its full tree; PRs validate relevant paths', () => {
  assert.deepEqual(Object.keys(workflow.on).sort(), ['pull_request', 'push', 'workflow_dispatch']);
  assert.deepEqual(workflow.on.push, { branches: ['hexo'] },
    'a README-only follow-up must still validate a preceding unpublished site change');
  assert.deepEqual(workflow.on.pull_request.branches, ['hexo']);
  for (const input of [
    '.nvmrc', 'test/**', 'AGENTS.md', 'docs/review-checklist.md', '_config.yml',
    'source/**', 'themes/**', 'books/**', 'scripts/**', 'tools/**',
    'package.json', 'package-lock.json', '.github/workflows/deploy-site.yml'
  ]) {
    assert.ok(workflow.on.pull_request.paths.includes(input), `missing PR trigger for ${input}`);
  }
  assert.deepEqual(workflow.permissions, { contents: 'read' });
  assert.deepEqual(Object.keys(workflow.jobs).sort(), ['deploy', 'validate']);
  const { validate, deploy } = workflow.jobs;
  assert.equal(validate.if, undefined);
  assert.equal(validate.services.mysql.image, 'mysql:8.0.44');
  assert.equal(validate.services.redis.image, 'redis:7.0.8');
  assert.deepEqual(validate.permissions ?? workflow.permissions, { contents: 'read' });
  assert.deepEqual(deploy.permissions, { contents: 'write' });
  assert.equal(deploy.if, publishCondition);
  assert.equal(deploy.needs, 'validate');
  assert.equal(workflow.concurrency, undefined);
  assert.equal(deploy.concurrency.group, 'publish-master');
  assert.equal(deploy.concurrency['cancel-in-progress'], false);
});

test('late validation cannot evict the verified head behind a running publication', () => {
  const policy = workflow.jobs.deploy.concurrency;
  assert.equal(policy['cancel-in-progress'], false, 'A keeps the publishing lock');
  // GitHub.com keeps one replaceable waiter by default. With queue: max it
  // retains up to 100 waiters and cancels additional arrivals at capacity.
  function waitingAfter(validations) {
    if (policy.queue === undefined || policy.queue === 'single') {
      return validations.slice(-1);
    }
    assert.equal(policy.queue, 'max', 'use a documented GitHub concurrency policy');
    return validations.slice(0, 100);
  }

  // C is the current source head; the older B finishes validation after C.
  // Once A releases the lock, the existing SHA gate may publish only C.
  assert.deepEqual(waitingAfter(['C', 'B']), ['C', 'B']);
  const atCapacity = Array.from({ length: 100 }, (_, i) => `candidate-${i}`);
  assert.deepEqual(waitingAfter([...atCapacity, 'overflow']), atCapacity);
});

test('validation checks the complete public artifact before handing it to the publishing job', () => {
  const { validate, deploy } = workflow.jobs;
  const steps = validate.steps;
  const setup = steps.find(step => step.uses === 'actions/setup-node@v4');
  assert.equal(setup.with['node-version-file'], '.nvmrc');
  const rubyIndex = steps.findIndex(step => step.uses === 'ruby/setup-ruby@v1');
  const bookCheckIndex = steps.findIndex(step => step.run === 'npm run check:ai-book');
  assert.ok(rubyIndex >= 0 && rubyIndex < bookCheckIndex, 'Ruby must be installed before the mandatory AI book gate');
  assert.equal(steps[rubyIndex].with['ruby-version'], '3.3');
  assert.equal(steps.find(step => step.uses === 'peaceiris/actions-mdbook@v1').with['mdbook-version'], '0.5.2');
  const commands = steps.filter(step => step.run).map(step => step.run);
  assert.deepEqual(commands, [
    'npm ci', 'npm run check:ai-book', 'npm run check:ai-book-snippets',
    'ruby books/ai-book/scripts/test_verify_editorial_integrity.rb',
    'ruby books/ai-book/scripts/test_agent_editorial_contracts.rb',
    'python3 -I books/ai-book/scripts/test_governance_examples.py',
    'npm test', "python3 -I -m unittest discover -s tools -p 'test_check_reliable_system_design.py'",
    'npm run check:reliable-system-design',
    'sudo apt-get update && sudo apt-get install -y default-mysql-client redis-tools',
    'python3 -I books/reliable-system-design/scripts/test_verify_examples.py',
    'npm run check:reliable-system-design:examples -- --integration',
    'npm run clean && npm run build', 'npm run build:books',
    'npm run stage:books', 'npm run check:links'
  ]);
  for (const step of steps.filter(step => step.run)) {
    assert.equal(step.if, undefined, `all validation events must run ${step.run}`);
    assert.equal(step['continue-on-error'], undefined);
  }
  const upload = steps.at(-1);
  const examples = steps.find(step => step.run === 'npm run check:reliable-system-design:examples -- --integration');
  assert.equal(examples.env.RSD_EXAMPLE_SERVICES, 'isolated');
  assert.equal(upload.uses, 'actions/upload-artifact@v4');
  assert.equal(upload.if, publishCondition);
  assert.equal(upload.with.path, './public');
  assert.equal(upload.with['include-hidden-files'], true);
  assert.equal(upload.with['if-no-files-found'], 'error');
  const downloadIndex = deploy.steps.findIndex(step => step.uses === 'actions/download-artifact@v4');
  assert.ok(downloadIndex >= 0);
  const download = deploy.steps[downloadIndex];
  assert.equal(download.with.name, upload.with.name);
  assert.equal(download.with.path, './public');
  const gateIndex = deploy.steps.findIndex(step => step.id === 'source_head');
  assert.ok(gateIndex >= 0 && gateIndex < downloadIndex, 'check freshness under the publishing lock');
  assert.deepEqual(deploy.steps.filter(step => step.run), [deploy.steps[gateIndex]]);
  assert.equal(download.if, "steps.source_head.outputs.current == 'true'");
  const publish = deploy.steps.at(-1);
  assert.equal(publish.if, download.if);
  assert.equal(publish.uses, 'peaceiris/actions-gh-pages@v4');
  assert.ok(downloadIndex < deploy.steps.length - 1);
  assert.equal(publish.with.publish_dir, './public');
  assert.equal(publish.with.publish_branch, 'master');
  assert.equal(publish.with.destination_dir, undefined);
  assert.equal(publish.with.keep_files, undefined);
  assert.ok(!steps.some(step => step.uses?.includes('actions-gh-pages')));
});

test('publish gate accepts only the current source head and fails closed on lookup errors', (t) => {
  const gate = workflow.jobs.deploy.steps.find(step => step.id === 'source_head');
  assert.ok(gate, 'publishing needs a fresh source ref after acquiring the lock');
  assert.equal(gate['continue-on-error'], undefined);
  assert.equal(gate.env.GH_TOKEN, '${{ github.token }}');
  const sha = '1'.repeat(40);
  const remote = `gh() {
    [[ "$1" == api && "$2" == repos/acme/site/git/ref/heads/hexo ]] || return 23
    [[ "$REMOTE_HEAD" != unavailable ]] || return 17
    echo "$REMOTE_HEAD"
  }`;
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'publish-gate-'));
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  const outputFile = path.join(dir, 'output');
  for (const [head, expected] of [[sha, 'true'], ['2'.repeat(40), 'false'], ['unavailable', null]]) {
    fs.writeFileSync(outputFile, '');
    const result = spawnSync('/bin/bash', ['--noprofile', '--norc', '-euo', 'pipefail', '-c', remote + '\n' + gate.run], {
      encoding: 'utf8',
      env: { PATH: process.env.PATH, GITHUB_REPOSITORY: 'acme/site', GITHUB_SHA: sha,
        GITHUB_OUTPUT: outputFile, REMOTE_HEAD: head }
    });
    const output = fs.readFileSync(outputFile, 'utf8').trim();
    if (expected === null) {
      assert.notEqual(result.status, 0);
      assert.equal(output, '');
    } else {
      assert.equal(result.status, 0, result.stderr);
      assert.equal(output, `current=${expected}`);
    }
  }
});
