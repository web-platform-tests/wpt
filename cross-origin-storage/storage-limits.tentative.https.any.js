// META: global=window,dedicatedworker
// META: script=resources/helpers.js
//
// Tests what is testable about storage management without knowing an
// implementation's actual, implementation-defined limits:
// https://wicg.github.io/cross-origin-storage/#storage-limits
//
// The per-origin byte quota and the maximum origins list length are both
// implementation-defined, and script has no way to query either. The write
// that trips QuotaExceededError, or the widening that gets capped, therefore
// can't be triggered deterministically here. Rewriting bytes an origin already
// stored is covered by write-limit.tentative.https.any.js, which exercises
// both the storage limit and the write limit exemption.

'use strict';

promise_test(async t => {
  // "upgrade resource visibility" drops an origin that would take the
  // entry's origins list past the maximum origins list length, and the write
  // that carried it still succeeds. Many separate widenings, each adding one
  // previously unlisted origin, must therefore never fail. Twenty may stay
  // below an implementation's maximum, so this test cannot show that the
  // capacity was reached; it only shows that no widening surfaces an error.
  //
  // Each requested origin only reaches the entry if the writing global's
  // `Cross-Origin-Storage-Allow-Origin` ceiling names it: "apply a COS scope
  // ceiling" drops every other origin, and an emptied list adds nothing at
  // all. storage-limits.tentative.https.any.js.headers therefore names all
  // twenty origins below. The header is served on every generated wrapper of
  // this file, and storage-limits-sharedworker.tentative.https.html.headers
  // repeats it for the hand-written shared worker page. That covers the
  // worker variants too: a worker's ceiling is that of the document that
  // created it.
  // https://wicg.github.io/cross-origin-storage/#allow-origin-header
  const content = cosUniqueContent('cumulative-origins-growth-never-errors');
  const value = await cosSha256Hex(content);
  const hash = cosHash(value);

  const initialHandle = await navigator.crossOriginStorage.getFileHandle(
    hash, {create: true});
  const initialWritable = await initialHandle.createWritable();
  await initialWritable.write(new Blob([content]));
  await initialWritable.close();

  for (let i = 0; i < 20; i++) {
    const handle = await navigator.crossOriginStorage.getFileHandle(
      hash, {create: true, origins: [`https://cos-quota-growth-${i}.example`]});
    const writable = await handle.createWritable();
    await writable.write(new Blob([content]));
    await writable.close();
  }

  // The storer must still be able to read its own resource throughout,
  // regardless of how many of the requested origins ended up actually
  // retained.
  assert_equals(await cosReadText(hash), content);
}, 'resource visibility upgrade: cumulative origins-list growth across many separate writes never fails the write itself, even once an implementation-defined capacity may have been exceeded');
