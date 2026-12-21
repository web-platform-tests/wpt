// META: global=window
// META: script=resources/helpers.js
// META: script=resources/automation-helpers.js
//
// The worker variants run through dedicatedworker.tentative.https.html and
// sharedworker.tentative.https.html, whose window runs the Cross-Origin
// Storage automation commands for the worker (see `cosServeAutomation()`).
//
// createWritable({keepExistingData: true}) on a COS entry, which is a
// disclosure question.
// https://wicg.github.io/cross-origin-storage/#creating-and-writing-files
//
// A create-request writable starts empty regardless of keepExistingData and
// regardless of the entry's state, because seeding it would be an
// availability-gating bypass: a caller could become a storing origin, and so
// gain read access, for bytes it never possessed. That closing such a writable
// without writing fails for another origin's entry is covered in a window by
// create-handle-cross-origin.tentative.https.html. This file adds the prefix
// case, in a dedicated worker as well.

'use strict';

promise_test(async t => {
  // A writable seeded with the entry's bytes and then given only their first
  // half would still hold all of them, since a write at offset 0 overwrites
  // the start and leaves the rest. A writable that starts empty holds only the
  // half, which does not hash to the requested value.
  await cosSetup(t);
  const content = cosUniqueContent('keep-existing-data-prefix');
  const {hash} = await cosStore(content);

  const handle = await navigator.crossOriginStorage.getFileHandle(
    hash, {create: true});
  const writable = await handle.createWritable({keepExistingData: true});
  await writable.write(new Blob([content.slice(0, content.length >> 1)]));
  await promise_rejects_dom(t, 'DataError', writable.close());
}, 'a keepExistingData writable given only a prefix of the entry bytes rejects with DataError');
