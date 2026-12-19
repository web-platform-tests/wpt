// META: global=window
// META: script=resources/helpers.js
// META: script=resources/automation-helpers.js
//
// The worker variants run through dedicatedworker.tentative.https.html and
// sharedworker.tentative.https.html, whose window runs the Cross-Origin
// Storage automation commands for the worker (see `cosServeAutomation()`).
//
// COS's "verify and store" steps run whenever a FileSystemWritableFileStream
// addressing a COS entry closes, regardless of how its final byte sequence
// was assembled: multiple writes, seeks, truncates, or a piped stream all
// close the same way. https://wicg.github.io/cross-origin-storage/#creating-and-writing-files

'use strict';

promise_test(async t => {
  // The final bytes, not the naive concatenation of write() calls in call
  // order, must be what gets hashed: write forward, then seek back and
  // overwrite part of what was already written.
  await cosSetup(t);
  const finalContent = 'AAAAABBBBB';
  const value = await cosSha256Hex(finalContent);
  const hash = cosHash(value);
  const handle = await navigator.crossOriginStorage.getFileHandle(
    hash, {create: true});
  const writable = await handle.createWritable();
  await writable.write('AAAAAXXXXX');
  await writable.seek(5);
  await writable.write('BBBBB');
  await writable.close();
  assert_equals(await cosReadText(hash), finalContent);
}, 'verify and store hashes the final file contents after a seek-and-overwrite, not the write-call order');

promise_test(async t => {
  // Write more than intended, then truncate down to the bytes that actually
  // hash to the requested value.
  await cosSetup(t);
  const finalContent = 'kept-bytes';
  const value = await cosSha256Hex(finalContent);
  const hash = cosHash(value);
  const handle = await navigator.crossOriginStorage.getFileHandle(
    hash, {create: true});
  const writable = await handle.createWritable();
  await writable.write(finalContent + '-discarded-tail');
  await writable.truncate(finalContent.length);
  await writable.close();
  assert_equals(await cosReadText(hash), finalContent);
}, 'verify and store hashes the file contents after a truncate()');

promise_test(async t => {
  // A ReadableStream piped into the writable also closes it (by default),
  // which must trigger the same verify-and-store behavior as an explicit
  // close() call.
  await cosSetup(t);
  const content = cosUniqueContent('piped-close');
  const value = await cosSha256Hex(content);
  const hash = cosHash(value);
  const handle = await navigator.crossOriginStorage.getFileHandle(
    hash, {create: true});
  const writable = await handle.createWritable();
  const readable = new Blob([content]).stream();
  await readable.pipeTo(writable);
  assert_equals(await cosReadText(hash), content);
}, 'piping a ReadableStream to completion runs verify and store, same as an explicit close()');

promise_test(async t => {
  // A piped stream whose final bytes don't hash to the requested value must
  // surface the same DataError as an explicit mismatched write().
  await cosSetup(t);
  const hash = cosMissingHash();
  const handle = await navigator.crossOriginStorage.getFileHandle(
    hash, {create: true});
  const writable = await handle.createWritable();
  const readable = new Blob(['definitely not the right bytes']).stream();
  await promise_rejects_dom(t, 'DataError', readable.pipeTo(writable));
}, 'a piped stream with mismatched final bytes rejects the pipe with DataError');

promise_test(async t => {
  // "verify and store" runs when the stream is closed. An aborted stream is
  // never closed, so even the correct bytes, written and then aborted, store
  // nothing, and the handle stays unreadable.
  await cosSetup(t);
  const content = cosUniqueContent('aborted-writable');
  const hash = cosHash(await cosSha256Hex(content));
  const handle = await navigator.crossOriginStorage.getFileHandle(
    hash, {create: true});
  const writable = await handle.createWritable();
  await writable.write(new Blob([content]));
  await writable.abort();
  await promise_rejects_dom(t, 'NotFoundError',
    navigator.crossOriginStorage.getFileHandle(hash));
  await promise_rejects_dom(t, 'NotAllowedError', handle.getFile());
}, 'aborting a writable after writing the correct bytes stores nothing');
