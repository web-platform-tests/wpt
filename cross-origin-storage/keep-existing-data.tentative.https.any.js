// META: global=window,dedicatedworker
// META: script=resources/helpers.js
//
// createWritable({keepExistingData: true}) on a COS entry, which is a
// disclosure question.
// https://wicg.github.io/cross-origin-storage/#creating-and-writing-files
//
// A create-request writable starts empty regardless of keepExistingData and
// regardless of the entry's state, because seeding it would be an
// availability-gating bypass.

'use strict';

promise_test(async t => {
  // The dangerous shape. A create request for a hash *another* origin already
  // wrote hands back a handle whose `may read` is false: the caller has not
  // supplied the bytes and has not passed availability gating, so it must
  // learn nothing about the entry.
  //
  // If keepExistingData seeded the writable with the entry's existing bytes,
  // closing it without writing anything would produce a matching hash. The
  // caller would become a storing origin, and so gain read access, for
  // bytes it never possessed, with `origins`, the Public Hash List and
  // GREASE'ing never consulted. That is an availability-gating bypass built
  // out of two operations that are each individually permitted.
  //
  // This test uses the same origin storing then re-creating, which is the
  // benign case. It pins the mechanism, which is what must not exist.
  //
  // The DataError below is specified: closing a writable whose bytes do not
  // hash to the requested value rejects with it. What this test adds
  // is that writing nothing must reach that path and fail with it. An
  // implementation that reports an I/O-flavored failure for the
  // zero-write case is hiding a verification result behind a disk error.
  const content = cosUniqueContent('keep-existing-data');
  const {hash} = await cosStore(content);

  const handle = await navigator.crossOriginStorage.getFileHandle(
    hash, {create: true});
  const writable = await handle.createWritable({keepExistingData: true});

  // Close having written nothing. If existing data had been carried over, the
  // hash would match and this would resolve.
  await promise_rejects_dom(t, 'DataError', writable.close());
}, 'createWritable({keepExistingData:true}) does not seed the writable with the entry bytes');

promise_test(async t => {
  // A writable seeded with the entry's bytes and then given only their first
  // half would still hold all of them, since a write at offset 0 overwrites
  // the start and leaves the rest. A writable that starts empty holds only the
  // half, which does not hash to the requested value.
  const content = cosUniqueContent('keep-existing-data-prefix');
  const {hash} = await cosStore(content);

  const handle = await navigator.crossOriginStorage.getFileHandle(
    hash, {create: true});
  const writable = await handle.createWritable({keepExistingData: true});
  await writable.write(new Blob([content.slice(0, content.length >> 1)]));
  await promise_rejects_dom(t, 'DataError', writable.close());
}, 'a keepExistingData writable given only a prefix of the entry bytes rejects with DataError');
