// META: global=window
// META: script=../resources/helpers.js
// META: script=../resources/automation-helpers.js
// META: script=../resources/integration-helpers.js
//
// https://github.com/WICG/cross-origin-storage#fetch-integration
// https://github.com/WICG/cross-origin-storage#open-design-questions
// https://github.com/whatwg/fetch/issues/1954
// https://wicg.github.io/cross-origin-storage/#integration-with-other-specifications
//
// What a Response synthesized from a COS hit looks like. This is the part of
// the fetch integration the three declarative forms never have to answer: an
// element, a module type, or a CSS property fixes the destination, and a bare
// fetch() has none. A COS entry stores bytes only, with no MIME type, status,
// or headers, because unverifiable metadata cannot be attributed to a hash.
//
// The specification states the expected shape: a hit has status 200, status
// message `OK`, and a body that streams the stored bytes. Its Content-Type is
// the MIME type the caller declares through the dictionary form of the member,
//   crossOriginStorage: {origins, contentType}
// where the string and array forms are shorthands for `{origins}`, and it
// carries no other headers, since no network fetch took place. The
// specification defines the Content-Type of a hit only. The explainer applies
// a declared `contentType` on a miss as well, which
// fetch-response-content-type.tentative.optional.https.html covers.
//
// fetch-response-dedicatedworker.tentative.https.html runs this file in a
// dedicated worker (see fetch.tentative.https.any.js for why the generated
// worker wrapper is not used).

'use strict';

const WASM_URL = '/wasm/incrementer.wasm';

// Stores `content` imperatively and returns a Response served from that
// entry, fetched from a URL that 404s so the bytes cannot have come from the
// network.
async function cosHitResponse(content, crossOriginStorage = '*') {
  await cosStore(content, {origins: '*'});
  const integrity = await cosSha256Integrity(content);
  return fetch(cosBrokenUrl(), {integrity, crossOriginStorage});
}

promise_test(async t => {
  await cosSetup(t);
  const content = cosUniqueContent('fetch-hit-bytes');
  const response = await cosHitResponse(content);

  assert_true(response.ok, 'a COS-served response is a successful response');
  assert_equals(response.status, 200, 'a hit reports status 200');
  assert_equals(response.statusText, 'OK', 'a hit reports the status message OK');

  const bytes = new Uint8Array(await response.arrayBuffer());
  const expected = new TextEncoder().encode(content);
  assert_array_equals(Array.from(bytes), Array.from(expected),
    'a hit delivers the stored bytes exactly, byte for byte');
}, 'fetch response: a COS hit is a 200 OK response carrying the stored bytes');

promise_test(async t => {
  await cosSetup(t);
  // The reason the integration exists at all: the hand-written miss path is
  // ~30 lines of tee()/pipeTo() to keep download and consumption overlapping.
  // Every Response body is a ReadableStream, so the check below only pins
  // down that a hit's body is readable chunk by chunk and yields the stored
  // bytes. It cannot show whether the user agent buffered them first.
  const content = cosUniqueContent('fetch-hit-stream');
  const response = await cosHitResponse(content);

  assert_true(response.body instanceof ReadableStream,
    'a COS-served response exposes a ReadableStream body');

  const reader = response.body.getReader();
  const chunks = [];
  let total = 0;
  for (;;) {
    const {done, value} = await reader.read();
    if (done) break;
    chunks.push(value);
    total += value.byteLength;
  }
  const joined = new Uint8Array(total);
  let offset = 0;
  for (const chunk of chunks) {
    joined.set(chunk, offset);
    offset += chunk.byteLength;
  }
  assert_array_equals(Array.from(joined), Array.from(new TextEncoder().encode(content)),
    'reading the stream incrementally yields the stored bytes');
}, 'fetch response: a COS hit delivers its body as a readable stream');

promise_test(async t => {
  await cosSetup(t);
  // No network fetch took place and the entry holds no headers to replay, so
  // without a declared contentType a hit carries no headers at all.
  const response = await cosHitResponse(cosUniqueContent('fetch-hit-no-headers'));
  await response.arrayBuffer();
  assert_array_equals([...response.headers.keys()], [],
    'a hit without a declared contentType carries no headers');
}, 'fetch response: a COS hit without a declared contentType carries no headers');

promise_test(async t => {
  await cosSetup(t);
  const response = await cosHitResponse(
    cosUniqueContent('fetch-hit-only-content-type'),
    {origins: '*', contentType: 'text/x-cos-test'});
  await response.arrayBuffer();
  assert_array_equals([...response.headers.keys()], ['content-type'],
    'a hit with a declared contentType carries exactly one header');
  assert_equals(response.headers.get('content-type'), 'text/x-cos-test');
}, 'fetch response: a COS hit with a declared contentType carries only Content-Type');

promise_test(async t => {
  await cosSetup(t);
  const content = cosUniqueContent('fetch-dict-store');
  const integrity = await cosSha256Integrity(content);

  const response = await fetch(cosResourceUrl(content), {
    integrity,
    crossOriginStorage: {origins: '*'},
  });
  assert_true(response.ok);
  assert_equals(await response.text(), content);

  assert_equals(await cosReadText(cosHash(await cosSha256Hex(content))), content,
    'the dictionary form stores the integrity-verified bytes like the string form does');
}, 'fetch, dictionary form: crossOriginStorage: {origins} stores an integrity-verified response in COS');

promise_test(async t => {
  await cosSetup(t);
  // `{}` has no `origins` member, which matches a write that omits `origins`
  // in getFileHandle(): the same-site default.
  const content = cosUniqueContent('fetch-dict-serve');
  await cosStore(content);
  const integrity = await cosSha256Integrity(content);

  const response = await fetch(cosBrokenUrl(), {integrity, crossOriginStorage: {}});
  assert_true(response.ok, 'a fetch of a URL that 404s can only succeed if it was served from COS');
  assert_equals(await response.text(), content);
}, 'fetch, dictionary form: crossOriginStorage: {} serves a stored entry');

promise_test(async t => {
  await cosSetup(t);
  // The dictionary form with `contentType` alone stores like the shorthands
  // on a miss, and a later hit reports the declared type. The resource is
  // served as text/plain, so a hit that replayed the network's type would
  // differ.
  const content = cosUniqueContent('fetch-dict-content-type');
  const integrity = await cosSha256Integrity(content);
  const init = {integrity, crossOriginStorage: {contentType: 'text/x-cos-test'}};

  const miss = await fetch(cosResourceUrl(content), init);
  assert_equals(await miss.text(), content, 'the miss is served from the network');
  const hit = await fetch(cosBrokenUrl(), init);
  assert_true(hit.ok, 'the second fetch can only succeed if it was served from COS');
  await hit.text();
  assert_equals(hit.headers.get('content-type'), 'text/x-cos-test',
    'a hit reports the declared contentType');
}, 'fetch, dictionary form: a hit reports the declared contentType of an entry a miss stored');

promise_test(async t => {
  await cosSetup(t);
  // The explainer's motivating example, end to end.
  //
  // WebAssembly.instantiateStreaming() refuses anything that is not
  // application/wasm. The stored bytes carry no type, so the explainer's
  // collapsed one-call form declares it with `contentType`.
  const bytes = new Uint8Array(await (await fetch(WASM_URL)).arrayBuffer());
  const integrity = await cosSha256Integrity(bytes);
  const init = () => ({
    integrity,
    crossOriginStorage: {origins: '*', contentType: 'application/wasm'},
  });

  // Warm the entry from the real URL, whichever way the first call resolves.
  await WebAssembly.instantiateStreaming(fetch(WASM_URL, init()), {});

  // Now a guaranteed hit: this URL 404s, so reaching an instance at all means
  // both that COS served the bytes and that the synthesized Response, with
  // its declared type, was acceptable to instantiateStreaming().
  const {instance} = await WebAssembly.instantiateStreaming(
    fetch(cosBrokenUrl('wasm'), init()), {});
  assert_equals(instance.exports.increment(1), 2,
    'the module instantiated from a COS-served Response actually runs');
}, 'fetch response: WebAssembly.instantiateStreaming() accepts a COS-served response with a declared contentType');
