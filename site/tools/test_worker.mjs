// Node 18+. No network access, package installation, or deployment.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {join} from 'node:path';
import {pathToFileURL} from 'node:url';

const [modulePath, sourceRoot, expectedSHA, pageFile] = process.argv.slice(2);
assert(modulePath && sourceRoot,
  'Usage: node test_worker.mjs worker.mjs ARGO-checkout [commit-SHA] [expected-page.html]');
const {default: worker} = await import(pathToFileURL(modulePath));
const origin = 'https://ncor-network.org';
const base = origin + '/argo/';
const ttl = await readFile(join(sourceRoot, 'Ontology', 'argo.ttl'));
const csv = await readFile(join(sourceRoot, 'Identifiers', 'registry.csv'));
const ids = [...csv.toString().matchAll(/https:\/\/ncor-network\.org\/argo\/(ARG_[0-9]{8})(?="?(?:,|\r?$))/gm)]
  .map(match => match[1]);
assert(ids.length >= 39 && new Set(ids).size === ids.length, 'Incomplete or duplicate ARGO terms');

let tested = 0, revision = expectedSHA, policy;
async function ask(path, accept, method, status, mime, location = null) {
  const request = new Request(origin + path, {method, headers: accept == null ? {} : {Accept: accept}});
  const result = await worker.fetch(request);
  const label = [method, path, accept].join(' ');
  const h = result.headers;
  assert.equal(result.status, status, label);
  assert.equal(h.get('Location'), location, label);
  assert.equal(h.get('Content-Type'), mime + '; charset=utf-8', label);
  assert.equal(h.get('Vary'), 'Accept', label);
  assert.equal(h.get('Cache-Control'), 'no-store', label);
  assert.equal(h.get('X-Content-Type-Options'), 'nosniff', label);
  assert.equal(h.get('Access-Control-Allow-Origin'), '*', label);
  assert.equal(h.get('Access-Control-Allow-Methods'), 'GET, HEAD, OPTIONS', label);
  if (status === 405) assert.equal(h.get('Allow'), 'GET, HEAD, OPTIONS', label);
  revision ??= h.get('X-ARGO-Revision');
  assert.match(revision, /^[0-9a-f]{40}$/, label);
  assert.equal(h.get('X-ARGO-Revision'), revision, label);
  policy ??= h.get('Content-Security-Policy');
  assert(policy && h.get('Content-Security-Policy') === policy, label);
  if (method === 'HEAD' || status === 204) assert.equal(result.body, null, label);
  const body = Buffer.from(await result.arrayBuffer());
  if (method === 'HEAD' || status === 204) assert.equal(body.length, 0, label);
  else assert(body.length > 0, label);
  tested++;
  return body;
}

async function both(path, accept, status, mime = 'text/plain', location = null) {
  const body = await ask(path, accept, 'GET', status, mime, location);
  await ask(path, accept, 'HEAD', status, mime, location);
  return body;
}

const html = 'text/html', turtle = 'text/turtle', rdf = 'application/rdf+xml';
const browser = 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8';
const reader = 'application/rdf+xml, application/xml;q=0.7, text/xml;q=0.6, text/plain;q=0.1, */*;q=0.09';
await both('/argo', '*/*', 308, 'text/plain', base);
const page = await both('/argo/', browser, 200, html);
const xml = await both('/argo/', reader, 200, rdf);
assert.match(xml.toString(), /<rdf:RDF\b/);
assert(xml.includes('rdf:about="' + base + '"'));
if (pageFile) assert(page.equals(await readFile(pageFile)), 'Rendered HTML bytes changed');
const bodies = new Map([[html, page], [turtle, ttl], [rdf, xml], ['text/csv', csv]]);
for (const [name, mime] of [['terms.html', html], ['argo.ttl', turtle], ['argo.rdf', rdf], ['registry.csv', 'text/csv']]) {
  for (const accept of ['*/*', 'application/json']) {
    const body = await both('/argo/' + name, accept, 200, mime);
    assert(body.equals(bodies.get(mime)), 'Wrong content for ' + name);
  }
}

// Script hashes must match exact inline contents after browser newline normalization.
const doc = page.toString().replace(/\r\n?/g, '\n');
const hashes = new Set();
for (const [, attrs, source] of doc.matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script\s*>/gi)) {
  assert(!/\bsrc\s*=/i.test(attrs), 'External scripts are prohibited');
  hashes.add("'sha256-" + createHash('sha256').update(source).digest('base64') + "'");
}
const rules = new Map(policy.split(';').map(rule => {
  const [key, ...args] = rule.trim().split(/\s+/);
  return [key, args];
}));
assert.deepEqual(new Set(rules.get('script-src')), hashes.size ? hashes : new Set(["'none'"]));
for (const key of ['default-src', 'base-uri', 'frame-ancestors', 'script-src-attr']) {
  assert.deepEqual(rules.get(key), ["'none'"], key);
}
assert.deepEqual(rules.get('style-src'), ["'unsafe-inline'"]);
for (const key of ['font-src', 'img-src']) assert.deepEqual(rules.get(key), ['data:']);
const markup = doc.replace(/<!--[\s\S]*?-->|<(script|style)\b[^>]*>[\s\S]*?<\/\1\s*>/gi, '');
const anchors = [...markup.matchAll(/\sid\s*=\s*["'](ARG_[0-9]{8})["']/gi)].map(match => match[1]);
assert.deepEqual(anchors.sort(), [...ids].sort(), 'Missing, duplicate or extra term anchors');
for (const [, key] of markup.matchAll(/\shref\s*=\s*["']#(ARG_[^"']*)["']/gi)) {
  assert(anchors.includes(key), 'Broken ARGO term link: ' + key);
}

assert.match(markup, /<section\b[^>]*\sid\s*=\s*["']displays["']/i, 'Missing argument displays section');
const expected = Array.from({length: 10}, (_, i) => 'figure-' + (i + 1));
const figurePattern = /<figure\b([^>]*)>([\s\S]*?)<\/figure\s*>/gi;
const index = markup.replace(figurePattern, '');
const links = new Set([...index.matchAll(/<a\b[^>]*\shref\s*=\s*["']#(figure-\d+)["']/gi)].map(m => m[1]));
const figures = [...markup.matchAll(figurePattern)];
const names = figures.map(([, attrs]) => attrs.match(/\sid\s*=\s*["']([^"']+)["']/i)?.[1]);
assert.deepEqual([...names].sort(), expected.sort(), 'Missing, duplicate or extra argument displays');
function hasText(content, tag, key) {
  const text = content.match(new RegExp('<' + tag + '\\b[^>]*>([\\s\\S]*?)</' + tag + '\\s*>', 'i'))?.[1];
  assert(text?.replace(/<[^>]*>/g, '').trim(), key + ' needs a nonempty ' + tag);
}
for (const [i, [, , content]] of figures.entries()) {
  const key = names[i];
  assert(links.has(key), 'Missing index link to ' + key);
  hasText(content, 'figcaption', key);
  const diagrams = [...content.matchAll(/<svg\b([^>]*)>([\s\S]*?)<\/svg\s*>/gi)]
    .filter(([, attrs]) => !/\saria-hidden\s*=\s*["']true["']/i.test(attrs));
  assert(diagrams.length === 1 || diagrams.length === 2, key + ' needs one or two SVG diagrams');
  for (const [, attrs, svg] of diagrams) {
    assert.match(attrs, /\srole\s*=\s*["']img["']/i, key + ' needs an SVG image role');
    hasText(svg, 'title', key);
    hasText(svg, 'desc', key);
  }
}

const formats = [
  [null, turtle], ['*/*', turtle], ['text/*', turtle], ['application/*', rdf],
  [html, html], [turtle, turtle], [rdf, rdf], [browser, html], [reader, rdf],
  ['TEXT/HTML; charset=UTF-8; Q=0.9, text/turtle; q = 0.1', html],
  ['text/html,application/rdf+xml,text/turtle', turtle],
  ['text/html,application/rdf+xml', rdf],
  ['text/turtle;q=0, text/html;q=0.6, */*;q=.1', html],
  ['text/*;q=0, */*;q=.5', rdf],
  ['text/turtle;q=0, */*;q=1', rdf],
  ['text/html;q=.2, text/*;q=.1, application/*;q=.3', rdf],
  ['text/html;q=.2, text/*;q=0, */*;q=.1', html],
  ['text/turtle;q=invalid, application/rdf+xml;q=1.1, text/html;q=.1', html],
];
for (const [accept, mime] of formats) {
  const doc = await both('/argo/', accept, 200, mime);
  assert(doc.equals(bodies.get(mime)), 'Incorrect negotiated body for ' + accept);
}
for (const accept of ['*/*;q=0', 'application/json', 'text/csv', 'text/*;q=0, application/*;q=0, */*']) {
  await both('/argo/', accept, 406);
  await both('/argo/' + ids[0], accept, 406);
}

for (const id of ids) {
  assert(xml.includes('rdf:about="' + base + id + '"'), 'Missing RDF/XML subject ' + id);
  const path = '/argo/' + id;
  for (const [accept, suffix] of [
    [html, 'terms.html#' + id], [turtle, 'argo.ttl'], [rdf, 'argo.rdf'], ['*/*', 'argo.ttl'],
    [browser, 'terms.html#' + id], ['text/*;q=0, */*;q=.5', 'argo.rdf'],
  ]) {
    await both(path, accept, 303, 'text/plain', base + suffix);
  }
  await both(path + '?rev=1', rdf, 303, 'text/plain', base + 'argo.rdf');
}
for (const path of [
  '/', '/argonaut', '/argo/ARG_99999999', '/argo/unknown-identifier', '/argo/ARG_00000001/',
  '/argo/__proto__', '/argo/constructor', '/argo/toString', '/argo/%2F', '/argo/terms.html/unknown'
]) await both(path, html, 404);
await both('/argo/unknown-identifier', 'application/json', 404);
for (const path of ['/argo/', '/argo/' + ids[0], '/argo/argo.ttl']) {
  await ask(path, html, 'OPTIONS', 204, 'text/plain');
  for (const method of ['POST', 'PUT', 'DELETE']) await ask(path, html, method, 405, 'text/plain');
}
console.log('PASS', revision, ids.length, 'identifiers,', tested, 'requests,', hashes.size, 'inline script hashes');
