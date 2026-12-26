// META: global=window
// META: script=resources/helpers.js
// META: script=resources/automation-helpers.js
//
// The worker variants run through dedicatedworker.tentative.https.html and
// sharedworker.tentative.https.html, whose window runs the Cross-Origin
// Storage automation commands for the worker (see `cosServeAutomation()`).
//
// Tests the core create/write/read lifecycle:
// https://wicg.github.io/cross-origin-storage/#reading-files
// https://wicg.github.io/cross-origin-storage/#creating-and-writing-files

'use strict';

promise_test(async t => {
  await promise_rejects_dom(t, 'NotFoundError',
    navigator.crossOriginStorage.getFileHandle(cosMissingHash()));
  // `create` defaults to false, so a bare options object reads.
  await promise_rejects_dom(t, 'NotFoundError',
    navigator.crossOriginStorage.getFileHandle(cosMissingHash(), {}));
}, 'getFileHandle() without create, or with an options object that omits it, rejects with NotFoundError for a hash that was never stored');

promise_test(async t => {
  const value = await cosSha256Hex(cosUniqueContent('get-file-before-write'));
  const handle = await navigator.crossOriginStorage.getFileHandle(
    cosHash(value), {create: true});
  await promise_rejects_dom(t, 'NotAllowedError', handle.getFile());
}, 'getFile() on a freshly-created, not-yet-written handle rejects with NotAllowedError');

promise_test(async t => {
  // A create request registers nothing. An entry is added to the COS registry
  // only once a writer has supplied the complete bytes and the user agent has
  // verified them against the hash, so a read of a hash whose only write is in
  // flight finds no entry and rejects with an ordinary NotFoundError,
  // indistinguishable from a read of a hash nothing has ever written. That
  // holds for the writer's own origin too: a distinguishable answer would hand
  // any origin a noiseless bit about any hash, decided ahead of origins
  // scoping, the Public Hash List, and GREASE'ing.
  //
  // A handle that is never written through stays just as inert: it pins
  // nothing, so it cannot suppress later reads or block a later writer.
  // https://wicg.github.io/cross-origin-storage/#in-progress-writes
  await cosSetup(t);
  const content = cosUniqueContent('in-flight-and-abandoned-write');
  const hash = cosHash(await cosSha256Hex(content));

  // This handle is abandoned: createWritable() is never called on it.
  const abandonedHandle = await navigator.crossOriginStorage.getFileHandle(
    hash, {create: true});
  assert_true(abandonedHandle instanceof FileSystemFileHandle);

  // This handle's write is in flight until the stream closes.
  const handle = await navigator.crossOriginStorage.getFileHandle(
    hash, {create: true});
  const writable = await handle.createWritable();
  await writable.write(new Blob([content]));
  await promise_rejects_dom(t, 'NotFoundError',
    navigator.crossOriginStorage.getFileHandle(hash),
    'a read while the only writes are pending is a plain miss');

  await writable.close();
  assert_equals(await cosReadText(hash), content,
    'the hash becomes readable once the write completes');
}, 'a hash whose only write is in flight, or whose create handle was abandoned, reads as a plain miss and stays writable');

promise_test(async t => {
  // A hash-mismatched write has nothing to clean up: the create request
  // registered no entry, so "verify and store" rejects without ever touching
  // the COS registry.
  // https://wicg.github.io/cross-origin-storage/#verify-and-store
  // A subsequent plain read for that hash must therefore reject with an
  // ordinary NotFoundError, exactly as if the failed write had never
  // happened.
  await cosSetup(t);
  const content = cosUniqueContent('hash-mismatch-cleaned-up');
  const value = await cosSha256Hex(content);
  const hash = cosHash(value);
  const handle = await navigator.crossOriginStorage.getFileHandle(
    hash, {create: true});
  const writable = await handle.createWritable();
  await writable.write(new Blob(['wrong bytes entirely']));
  await promise_rejects_dom(t, 'DataError', writable.close());
  await promise_rejects_dom(t, 'NotFoundError',
    navigator.crossOriginStorage.getFileHandle(hash));
}, 'a hash-mismatched write leaves no entry behind: a subsequent plain read rejects with NotFoundError');

promise_test(async t => {
  // Because the failed write left nothing behind, a later create request for
  // the same hash starts fresh, with no stuck entry to recover, and succeeds
  // normally when it supplies the correct bytes.
  await cosSetup(t);
  const content = cosUniqueContent('hash-mismatch-then-recovered');
  const value = await cosSha256Hex(content);
  const hash = cosHash(value);

  const badHandle = await navigator.crossOriginStorage.getFileHandle(
    hash, {create: true});
  const badWritable = await badHandle.createWritable();
  await badWritable.write(new Blob(['wrong bytes entirely']));
  await promise_rejects_dom(t, 'DataError', badWritable.close());

  const goodHandle = await navigator.crossOriginStorage.getFileHandle(
    hash, {create: true});
  const goodWritable = await goodHandle.createWritable();
  await goodWritable.write(new Blob([content]));
  await goodWritable.close();

  assert_equals(await cosReadText(hash), content);
}, 'a hash left absent by a failed write is freely reusable by a later create request supplying the correct bytes');

promise_test(async t => {
  // A failed write must not disturb a concurrent writer for the same hash. A
  // failure removes nothing, because it registered nothing, so if two writers
  // race and one supplies wrong bytes while the other supplies correct bytes,
  // the success must be stored and readable afterward however the two closes
  // happen to interleave.
  await cosSetup(t);
  const content = cosUniqueContent('concurrent-fail-and-succeed');
  const value = await cosSha256Hex(content);
  const hash = cosHash(value);

  const handleA = await navigator.crossOriginStorage.getFileHandle(
    hash, {create: true});
  const handleB = await navigator.crossOriginStorage.getFileHandle(
    hash, {create: true});
  const writableA = await handleA.createWritable();
  const writableB = await handleB.createWritable();
  await writableA.write(new Blob(['wrong bytes entirely']));
  await writableB.write(new Blob([content]));

  const [resultA, resultB] = await Promise.allSettled([
    writableA.close(),
    writableB.close(),
  ]);
  assert_equals(resultA.status, 'rejected', 'A (wrong bytes) must fail');
  assert_equals(resultA.reason.name, 'DataError');
  assert_equals(resultB.status, 'fulfilled', 'B (correct bytes) must still succeed despite A\'s concurrent failure');

  assert_equals(await cosReadText(hash), content);
}, 'a failed write does not disrupt a concurrent, still-outstanding write for the same hash that succeeds');

promise_test(async t => {
  // Content-addressability: writing the exact same bytes under the same
  // hash a second time must succeed (not error as "already exists").
  await cosSetup(t);
  const content = cosUniqueContent('idempotent-rewrite');
  const {hash} = await cosStore(content);
  const handle2 = await navigator.crossOriginStorage.getFileHandle(
    hash, {create: true});
  const writable2 = await handle2.createWritable();
  await writable2.write(new Blob([content]));
  await writable2.close();
  const text = await cosReadText(hash);
  assert_equals(text, content);
}, 'writing identical bytes under an already-stored hash succeeds and reads back unchanged');

promise_test(async t => {
  await cosSetup(t);
  const content = cosUniqueContent('getFile-returns-File');
  const {hash} = await cosStore(content);
  const handle = await navigator.crossOriginStorage.getFileHandle(hash);
  const file = await handle.getFile();
  assert_true(file instanceof File);
  assert_equals(await file.text(), content);
  assert_equals(file.name, hash.value, 'the File is named after the hash value');
}, 'getFileHandle() read returns a handle whose getFile() resolves to a File with the stored bytes');

promise_test(async t => {
  // `may read` belongs to each handle. Writing through one create handle makes
  // that handle readable and leaves every other create handle for the same
  // hash unreadable until it is written through itself.
  // https://wicg.github.io/cross-origin-storage/#verify-and-store
  await cosSetup(t);
  const content = cosUniqueContent('may-read-is-per-handle');
  const hash = cosHash(await cosSha256Hex(content));
  const handleA = await navigator.crossOriginStorage.getFileHandle(hash, {create: true});
  const handleB = await navigator.crossOriginStorage.getFileHandle(hash, {create: true});

  const writable = await handleA.createWritable();
  await writable.write(new Blob([content]));
  await writable.close();

  assert_equals(await (await handleA.getFile()).text(), content,
    'the handle that was written through becomes readable');
  await promise_rejects_dom(t, 'NotAllowedError', handleB.getFile(),
    'another create handle for the same hash stays unreadable');
}, 'getFile() on a second, unwritten create handle rejects with NotAllowedError after another handle wrote the entry');

promise_test(async t => {
  // A create request for a hash that already has an entry returns a handle on
  // the same terms as for an absent hash, so `getFile()` through it must not
  // disclose the stored bytes before this handle supplies them.
  // https://wicg.github.io/cross-origin-storage/#cos-file-system
  await cosSetup(t);
  const content = cosUniqueContent('create-handle-on-existing-entry-unreadable');
  const {hash} = await cosStore(content);
  const handle = await navigator.crossOriginStorage.getFileHandle(hash, {create: true});
  await promise_rejects_dom(t, 'NotAllowedError', handle.getFile());
}, 'getFile() on a create handle for an already-stored hash rejects with NotAllowedError until it is written through');

promise_test(async t => {
  // "verify and store" sets `may read` only once the bytes verify. A handle
  // whose write failed verification stays unreadable.
  await cosSetup(t);
  const content = cosUniqueContent('may-read-after-data-error');
  const hash = cosHash(await cosSha256Hex(content));
  const handle = await navigator.crossOriginStorage.getFileHandle(hash, {create: true});
  const writable = await handle.createWritable();
  await writable.write(new Blob(['wrong bytes entirely']));
  await promise_rejects_dom(t, 'DataError', writable.close());
  await promise_rejects_dom(t, 'NotAllowedError', handle.getFile());
}, 'getFile() on a create handle whose write failed with DataError rejects with NotAllowedError');

promise_test(async t => {
  // The empty byte sequence is a valid entry when the requested hash is its
  // digest: closing a writable without writing anything stores it.
  await cosSetup(t);
  const emptyHash = cosHash(await cosSha256Hex(''));
  assert_equals(emptyHash.value,
    'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855');
  const handle = await navigator.crossOriginStorage.getFileHandle(emptyHash, {create: true});
  const writable = await handle.createWritable();
  await writable.close();
  const file = await (await navigator.crossOriginStorage.getFileHandle(emptyHash)).getFile();
  assert_equals(file.size, 0);
}, 'closing a writable with no writes stores the empty file when the hash is the digest of no bytes');

promise_test(async t => {
  // Only a create request yields a handle that can be written through.
  // `createWritable()` on a handle from a read request rejects.
  // https://wicg.github.io/cross-origin-storage/#cos-file-system
  await cosSetup(t);
  const content = cosUniqueContent('create-writable-on-read-handle');
  const {hash} = await cosStore(content);
  const handle = await navigator.crossOriginStorage.getFileHandle(hash);
  await promise_rejects_dom(t, 'NotAllowedError', handle.createWritable());
  await promise_rejects_dom(t, 'NotAllowedError',
    handle.createWritable({keepExistingData: true}));
  assert_equals(await cosReadText(hash), content, 'the entry is unchanged');
}, 'createWritable() on a handle obtained without create rejects with NotAllowedError');
